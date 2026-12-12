"""Deterministic per-row evidence and a reviewable functional coverage report."""
import bisect
import collections
import csv
import json
from pathlib import Path
import re
import tempfile

from classify import hx
from extract import REPO

CLASSES = ("cited", "matched", "inlined", "stl", "crt", "compiler", "editor", "missing")


def all_callers(runtime):
    """Keep callsites even where Ghidra never created the caller function."""
    starts = sorted(set(runtime.F) | set(runtime.static_initializers) | set(runtime.eh_handlers) |
                    set(runtime.eh_actions) | set(runtime.eh_catches))
    result = collections.defaultdict(list)
    function_instructions = {a: {site for site, _, _ in f["insns"]} for a, f in runtime.F.items()}
    for site, m, o in zip(runtime.A, runtime.M, runtime.O):
        if m not in ("call", "jmp") or not re.fullmatch(r"0x[0-9a-f]+", o):
            continue
        target = int(o, 16)
        i = bisect.bisect_right(starts, site) - 1
        owner = starts[i] if i >= 0 else None
        if owner in runtime.F:
            f = runtime.F[owner]
            if site not in function_instructions[owner]:
                owner = None
        if m == "jmp" and (target not in starts or target == owner):
            continue
        result[target].append(dict(site=hx(site), caller=hx(owner) if owner is not None else None,
                                   kind="call" if m == "call" else "tail-jump",
                                   caller_basis="function entry" if owner in runtime.F else
                                   "CRT/EH table entry" if owner is not None else "callsite only"))
    return result


def path_in_string(s):
    m = re.search(r"code[\\/]+bf2[\\/]+(.+)$", s, re.I)
    return "Code/BF2/" + re.sub(r"[\\/]+", "/", m[1]) if m else ""


def probable_file(a, f, ledger, rmap, callers):
    own = sorted({path_in_string(s) for s in f["strings"] if path_in_string(s)})
    if len(own) == 1:
        return own[0], "retail __FILE__ (may be an inlined header site)"
    r = rmap.get(a)
    if r and r["file"] and r["confidence"] == "high":
        return "Code/BF2/" + r["file"], ("high _r own __FILE__" if r["file_basis"] == "site" else
                                        "[INFERRED] high _r address neighbours")
    counts = collections.Counter()
    for c in callers.get(a, []):
        if c["caller"]:
            r = ledger.get(int(c["caller"], 16), {})
            if r.get("file") and r.get("file_inferred") == "0":
                counts[r["file"]] += 1
    if counts:
        ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        if len(ordered) == 1 or ordered[0][1] > ordered[1][1]:
            return ordered[0][0], "[INFERRED] plurality of cited callers' files"
    r = rmap.get(a)
    if r and r["file"]:
        return "Code/BF2/" + r["file"], "[INFERRED] %s _r %s" % (r["confidence"], r["file_basis"])
    r = ledger.get(a, {})
    if r.get("file"):
        return r["file"], "[INFERRED] input ledger citation/address neighbours"
    return "(unknown)", "no attested file or unique caller-file vote"


def frontier_index(matcher):
    import rend_ledger as rl
    funcs = {"RendDX9.dll": matcher.F, "BF2.exe": {}}
    result = collections.defaultdict(list)
    for d in matcher.sources:
        if d["stopping"]:
            cites = rl.addresses(d["comment"], funcs)
            if cites:
                result[cites[0][1]].append("%s:%d %s" % (d["file"], d["line"], d["name"]))
    return result


def records(data, ledger, matcher, runtime, secondary):
    library = runtime.result
    xrefs, frontiers = all_callers(runtime), frontier_index(matcher)
    result = []
    for r in ledger:
        if r["image"] != "RendDX9.dll" or r["status"] != "todo":
            continue
        a = int(r["address"], 16)
        f, pair = matcher.F[a], matcher.pairs.get(a)
        record = dict(address=hx(a), classification="missing", confidence="low", our_definition="",
                      evidence=["no unambiguous complete definition, inlining or exclusion rule established"])
        # Runtime class comes first: outlined catch bodies and generated global
        # initialization may share literals with an ordinary native definition.
        if a in library:
            record.update(library[a])
        elif pair and not pair["seed"]:
            record.update(classification="cited" if any("own attached PE citation" in e for e in pair["evidence"])
                          else "matched", confidence=pair["confidence"],
                          our_definition=matcher.source_label(pair["native"]), evidence=pair["evidence"])
        elif a in secondary:
            record.update(secondary[a])
        path, basis = probable_file(a, f, matcher.L, matcher.rmap, xrefs)
        direct = set()
        for _, m, o in f["insns"]:
            if re.fullmatch(r"0x[0-9a-f]+", o):
                target = int(o, 16)
                if m == "call" or (m == "jmp" and target != a and target in matcher.F):
                    direct.add((target, "call" if m == "call" else "tail-jump"))
        indirect = [dict(site=hx(site), operand=o) for site, m, o in f["insns"]
                    if m == "call" and not re.fullmatch(r"0x[0-9a-f]+", o)]
        evidence = dict(anchors=record["evidence"], probable_file=path, file_basis=basis,
                        decode_basis=f.get("decode_basis", "linear listing"),
                        cfg_complete=f.get("cfg_complete"),
                        instruction_count=f["n"], float_constants=f["floats"],
                        integer_constants=f["consts"], indirect_jump_count=f["switches"],
                        retail_name=r["symbol"], size=int(r["size"]),
                        callers=xrefs.get(a, []), callees=[dict(address=hx(c), kind=kind,
                            ledger_symbol=matcher.L.get(c, {}).get("symbol", "")) for c, kind in sorted(direct)],
                        indirect_calls=indirect, imports=list(dict.fromkeys(f["imports"])),
                        indirect_jumps=[dict(site=hx(site), operand=o) for site, m, o in f["insns"] if m == "jmp" and
                                        not re.fullmatch(r"0x[0-9a-f]+", o)],
                        strings=f["strings"], rdebug=matcher.rmap.get(a))
        known_frontiers = frontiers.get(a, []) + record.get("frontier_definitions", [])
        if known_frontiers:
            evidence["known_source_frontiers"] = sorted(set(known_frontiers))
        if record["classification"] == "missing":
            candidates = []
            for (ad, group), votes in sorted(matcher.votes.items()):
                if ad == a:
                    b = min(matcher.native_groups[group])
                    candidates.append(dict(definition=matcher.source_label(b),
                                           anchors=[votes[k] for k in sorted(votes)],
                                           rejected=matcher.rejected.get((ad, group), "ambiguous/unaccepted")))
            if candidates:
                evidence["review_candidates"] = candidates
        record["evidence"] = evidence
        record["probable_file"], record["file_basis"] = path, basis
        record["size"] = int(r["size"])
        result.append(record)
    return sorted(result, key=lambda r: r["address"])


# The committed CSV keeps only the anchors and the probable file of each row; the full evidence cell
# (callers, callees, strings, imports, rdebug, ...) goes to out/attrib/attribution-evidence.csv.
COMMITTED_EVIDENCE_KEYS = ("anchors", "probable_file")


def _write_rows(path, records, keys):
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = REPO / "out/attrib"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", newline="", dir=scratch, prefix="attribution-", delete=False) as stream:
        staged = Path(stream.name)
        writer = csv.DictWriter(stream, fieldnames=["address", "class", "confidence", "our_definition", "evidence"],
                                lineterminator="\n")
        writer.writeheader()
        for r in records:
            evidence = r["evidence"]
            if keys is not None:
                evidence = {k: evidence[k] for k in keys if k in evidence}
            writer.writerow(dict(address=r["address"], **{"class": r["classification"]},
                                 confidence=r["confidence"], our_definition=r["our_definition"],
                                 evidence=json.dumps(evidence, sort_keys=True, separators=(",", ":"))))
    staged.chmod(0o644)
    staged.replace(path)


def write_csv(path, records):
    _write_rows(path, records, COMMITTED_EVIDENCE_KEYS)
    _write_rows(REPO / "out/attrib/attribution-evidence.csv", records, None)


def md(s):
    return str(s).replace("|", "\\|").replace("\n", " ").replace("`", "'")


def write_report(path, csv_path, records, data, matcher, runtime, console_tables=()):
    counts, sizes, confidence = collections.Counter(), collections.Counter(), collections.Counter()
    for r in records:
        kind = r["classification"]
        counts[kind] += 1
        sizes[kind] += r["size"]
        confidence[(kind, r["confidence"])] += 1
    missing = [r for r in records if r["classification"] == "missing"]
    extra_init = sorted(set(runtime.static_initializers) - set(matcher.L))
    extra_vt = sorted(set(data["retail"]["vtable_only"]) - set(matcher.L))
    all_rows = list(matcher.L.values())
    cited = [r for r in all_rows if r["status"] in ("done", "chosen", "stop")]
    skipped = [r for r in all_rows if r["status"] == "skip"]
    L = ["# RendDX9.dll 功能归属", "",
         "由 `tools/tracks/attrib/classify.py` 生成。"
         "重新运行的步骤见[工具说明](../../../tools/tracks/attrib/README.md)。未改动引擎源码和输入清单。", "",
         "## 范围与结果", "",
         "输入清单有 %d 行 RendDX9 记录，其中 %d 行已有引用（`done`/`chosen`/`stop`），%d 行已跳过，"
         "另有 %d 行为 `todo`。[attribution.csv](attribution.csv) 恰好收录这 %d 个 todo 地址，"
         "各出现一次。本次工作不涉及 BF2.exe 条目。" % (len(all_rows), len(cited), len(skipped), len(records), len(records)), "",
         "**`missing` 是按保守标准保留的待审查队列，其数量不能直接当作尚未编写的引擎函数体数量。"
         "** 低置信度表示本轮分析无法可靠配对或排除。这些条目可能包含未识别的模板、自动生成的包装函数、内联辅助函数、上游库代码，"
         "以及缺少可靠跨架构锚点的现有实现。审查所记录的证据前，不得据此计算还原百分比或列出待重写函数体。", "",
         "| 分类（仅输入中的 todo 条目） | 行数 | 字节数 | 高 | 中 | 低 / 待审查 |",
         "|---|---:|---:|---:|---:|---:|"]
    for kind in CLASSES:
        L.append("| %s | %d | %d | %d | %d | %d |" % (kind, counts[kind], sizes[kind],
                 confidence[(kind, "high")], confidence[(kind, "medium")], confidence[(kind, "low")]))
    L.extend(["| 合计 | %d | %d | | | |" % (len(records), sum(r["size"] for r in records)), "",
              "字节数取自输入的 Ghidra 函数体大小，未按实际执行的字节去重。已有源码引用仅用于清单分类，无法证明还原完成、"
              "游戏行为正确或未还原边界已消除。", "",
              "## 方法与置信度", "",
              "1. 固定一份带符号的 Mach-O x86_64 静态库私有副本。核实原始 DLL 为基址 0x10000000 的 PE i386。"
              "在 `__text` 和 `__StaticInit` 中提取精确字符串、导入项或 API 名称、按顺序排列的直接调用、字面常量、"
              "间接跳转、PE 虚表和原生指针表重定位。归档中同名的成员单独处理。沿可达指令的控制流跟踪，"
              "不能把 Ghidra 累计的函数体大小当作结束地址，虚表中的叶函数以自身返回为终点。线性反汇编失去同步时从入口重新开始。"
              "对未解析的间接跳转保留限定范围的指令列表，并在 CSV 中标明控制流图不完整。",
              "2. 将原生符号与按花括号解析出的定义关联。对于 ConsoleClass<__LINE__> 符号，要求翻译单元、"
              "源码中的实际宏和 Clang 按宏结束行展开的结果一致。从已有引用的定义开始，排除大小严重矛盾的候选，"
              "以及误认成大型引擎方法的微小导入辅助函数。输入清单早于当前源码新增的自身地址注释，因此这些注释归为 `cited`。",
              "3. 先对唯一的共享字面量和 D3D/D3DX API 配对，再通过显式 MSVC 顺序适配表（三个已配对槽位一致且全表等长）、"
              "两侧有锚点的被调函数空缺、唯一且有序的已配对被调函数列表，以及已配对调用方集合一致且只余一个未匹配调用方的情况传播。"
              "显式适配表分析排除 Itanium 虚表。单独的 C++ 表分析要求已配对的所属对象同时具备原版表引用和原生重定位，三个普通方法身份一致，"
              "槽位差为同一实测值，全表长度相同。析构位置一律不作锚点。候选投票冲突、共享字面量互不相交、高置信度 `_r` 自身文件位置矛盾、"
              "源码函数体中止或不完整，均会阻止接受配对。",
              "4. 沿实际的 `__CxxFrameHandler` 跳板读取异常处理的 FuncInfo/TryBlockMap 表。"
              "将独立提取的 catch 函数和精确匹配的 this 调整、删除析构包装函数归入编译器生成代码。"
              "读取 CRT `_initterm` 的范围参数和实际初始化函数指针。仅对这些初始化函数注册的短小全局对象析构跳板分类。"
              "只调用 `std::string` 不足以确认 STL 函数。还须满足以下条件之一，"
              "在有界且无业务字符串或虚调用的核心代码中同时发现容器诊断和抛出异常、识别出 STL 符号，"
              "或完整匹配已检查的 `_Tree` 旋转指令形态。",
              "通过完整的可达指令签名还能识别子树删除、迭代器区间删除和 vector 批量插入的核心实现。哨兵与释放操作、"
              "诊断与容量增长等相应锚点必须一致。不得把分类任意传递给被调函数。即使 Ghidra 漏掉初始化入口，也要跟踪初始化函数注册的析构包装函数。",
              "5. 自动生成的控制台构造函数须有唯一的命令字面量、原版 CRT 初始化函数的实际调用、当前源码中的宏调用，"
              "以及 `__StaticInit` 对相应原生类虚表的安装。这些构造函数内联在原生翻译单元的初始化函数中。"
              "每个控制台类都要分别用至少四个精确匹配的原版元数据读取函数体和原生读取函数的符号名推导普通槽位映射。所有位置差和全表长度均须吻合，"
              "不得假定析构函数造成的位移。共 %d 张控制台表通过检查。删除析构函数的位置不参与普通槽位分析。" % len(console_tables),
              "6. 对其他 `inlined` 辅助函数，要求原版直接调用方已与完整的原生函数体配对，"
              "且辅助函数唯一的字面量或 API 重定位出现在该原生调用方中。归入编辑器范围需要原版保留的文件位置、"
              "高置信度 `_r` 自身文件位置或具名 TerrainEditable 接口声明。不能仅凭邻近关系推测就排除游戏代码。", "",
              "分类按以下优先级判定，依次为编译器/CRT/STL、已引用或已匹配的完整定义、内联、编辑器范围和缺失。"
              "因此已实现的编辑器函数仍归入 cited/matched，独立提取的 catch 代码也不会仅因共用一条消息就误配为某个方法。", "",
              "`high` 需要两个相互独立且一致的锚点，例如两个不同的唯一字面量、表引用和相符的编译器模式，或 STL 诊断和对应异常路径。"
              "`medium` 具备一个已接受的身份或范围锚点。`low` 仅供审查。文件邻近关系和调用方文件投票一律标为 `[INFERRED]`。"
              "候选冲突会保留在 CSV 证据中。", "",
              "配对用于识别源码定义和编译器生成代码的作用，不代表新还原了原型或布局。原生签名、自定的辅助函数名和推断的文件都无法证明原始 PE ABI。"
              "后续还原代码前须检查调用方指令、参数准备和返回值用法。", "",
              "提交的 CSV 证据只保留锚点和 probable_file。"
              "完整证据见 `out/attrib/attribution-evidence.csv`，包括所有保留的字符串、直接被调函数、导入项、"
              "间接调用操作数、调用方原始调用位置、`_r` 匹配与文件证据及文件归属推断依据。对于 Ghidra 未划入函数的代码，仍保留调用位置。"
              "由 CRT 或异常处理表推导的调用方会明确标注来源。不得虚构虚调用可达性或寄存器间接调用目标。", "",
              "## 统计基数的缺口", "",
              "输入清单原本就未覆盖 %d 个仅在虚表中出现的条目。"
              "CRT 初始化函数表还引用了清单外的 %d 个条目（其中 %d 个与上述虚表条目重合）。这些条目尽可能参与证据提取，"
              "但不会在所要求的 CSV 中另加行。另有 %d 个已发现的帧处理跳板及其他未列出的异常处理片段，"
              "因此不能仅用 Ghidra 的函数计数作为整个映像的统计基数。统计原版整体百分比前须先核对这些集合。" %
              (len(extra_vt), len(extra_init), len(set(extra_vt) & set(extra_init)), len(runtime.eh_handlers)), "",
              "## 复现与验证", "",
              "```sh",
              "export REND_EVIDENCE_ROOT=/path/to/rend-track",
              "python3 tools/tracks/attrib/extract.py",
              "python3 tools/tracks/attrib/classify.py",
              "python3 -m unittest discover -s tools/tracks/attrib -p 'test_*.py'",
              "python3 tools/tracks/rend_ledger.py --attribution \\",
              "  --export \"$REND_EVIDENCE_ROOT/out/rend-ghidra\" \\",
              "  --ledger out/attrib/ledger.csv --summary out/attrib/ledger-summary.md",
              "```", "",
              "上述输出路径覆盖选项将新生成的清单和汇总放在输入文档之外。比较带开关与不带开关的两次运行，状态列和定义列必须一致。"
              "`--attribution` 只增加分类列和分类汇总表。" +
              ("未改动 Code 或 CMake，无需运行 C++ 构建检查。" if "x86_image_sha256" not in data["inputs"]
               else "所需的 macOS 构建、审计和工具验证结果见 [attrib2 进度](codex/attrib2-progress.md)。"
                    "未修改引擎源码。") +
              "运行时验证由协调者负责。本任务未改变渲染器行为，也未要求运行测试程序。", "",
              "输入文件指纹如下。", ""])
    for key, value in sorted(data["inputs"].items()):
        L.append("- `%s`: `%s`" % (key, value))
    x86_rows = [r for r in records if r["evidence"].get("x86_pair")]
    if "x86_image_sha256" in data["inputs"]:
        L.extend(["", "## 依托 PDB 的 x86 分析（第 10 轮）", "",
                  "按 SOURCE.txt 的记录，重建的 RendDX9.dll 使用 MSVC 2022 x86 和 /Zi、/DEBUG，"
                  "原版使用 VC7.1 x86 和 /O2、/GL。不能假定优化级别等价。本轮在相同架构下判定功能归属，不要求编译器相同或字节匹配。"
                  "Ghidra 12.1.4 在私有工程中导入本地 PDB。借助文件行号映射和符号别名，将指令关联到当前定义。"
                  "折叠后有歧义的地址与重载保留待审。单凭 PDB 源码路径不为原版函数配对。", "",
                  "现有分析流程和分类优先级保持不变。新增一轮以已有引用和第 9 轮识别的源码身份为起点，先匹配唯一字面量和导入项，再匹配唯一的位移、"
                  "虚表槽位、返回清栈和常量签名。通过两侧有锚点的调用空缺、唯一而有序的已配对被调函数序列和三个槽位一致的等长表传播。"
                  "字段签名排除栈位移及带下标的数组。候选冲突、共享字面量互不相交或高置信度自身文件位置矛盾都会阻止接受配对。布局、"
                  "槽位和 retn 观察合为一类证据，图关系观察合为另一类。高置信度需有相互独立且一致的两类证据，或两个不同且唯一的字面量或导入项。"
                  "中止或不完整的实现列在下文，不计入完整匹配。", "",
                  "返回清栈存在明确矛盾，或把叶函数误认作包含多次调用的方法，都会否决 x86 配对。如果只共享一个字面量，必须有整个函数体佐证，"
                  "不能只出现在外层包装函数中。第 9 轮的弱配对和证据矛盾的已有引用不作为本轮传播起点，之前的分类不变。"
                  "明确的源文件拆分说明用于解释原始翻译单元的文件名差异，不作为身份投票依据。PDB 构建说明和上文的当前源码哈希分别标识不同快照。"
                  "源码名称及文件行号映射需重新关联到当前按花括号解析出的定义。审计时每五个合格起点中留出一个，另行保留未解析的条目，"
                  "以及指令完全相同且不含调用的别名。", "",
                  "%d 个 todo 条目有 x86 配对（含此前的锚点），其中 %d 个条目以有 PDB 支持的定义为分类依据。完整 PDB 映射、别名、"
                  "配对和被拒绝的投票保存在 `out/attrib/` 下。" % (len(x86_rows), sum("[PDB " in r["our_definition"] for r in records)), "",
                  "基线提取后，按工具 README 中的无界面导入和 x86 提取命令重新运行，"
                  "再执行 `python3 tools/tracks/attrib/classify.py --x86-features out/attrib/x86-features.json`。"
                  "上文输入哈希锁定两个映像和 PDB。"])
        summary = data.get("x86_summary", {})
        if "exported_functions" in summary:
            L.extend(["", "Ghidra 导出 %d 个函数入口和 %d 条源码行映射。解析链接跳板后，缓存有 %d 个函数、"
                          "%d 项唯一源码关联和 %d 项有歧义的关联。共解析了 %d 个直接跳转链接跳板及 %d 次经单次跳转 IAT 跳板的调用。"
                          "两侧统计业务函数体中的 API 唯一性时均排除 API 跳板本身。API 不通过普通辅助函数传播。" % tuple(summary[k] for k in ("exported_functions", "source_maps",
                          "functions", "source_associations", "ambiguous_associations", "link_thunks",
                          "resolved_import_calls")), ""])
        L.extend(["", "x86 图从 %d 个符合条件的源码锚点出发。下列排除项用于保守地控制传播，原先的已有引用及第 9 轮分类保持不变。"
                      "地址和理由随完整配对证据保存。" %
                  summary.get("seeds", 0), ""])
        for reason, count in sorted(summary.get("seed_rejections", {}).items()):
            L.append("- %s: %d" % (reason, count))
    L.extend(["", "## 源码中剩余的未还原边界", "",
              "输入清单的 %d 个 `stop` 条目原样保留，未纳入此 CSV。下表记录输入时的状态，无法保证这些条目在较新源码中仍会中止。"
              "正常重新生成清单即可获得当前源码状态。以下 todo 条目在按花括号解析的源码中有中止或不完整的定义，"
              "带有自身地址引用或获认可的 x86 身份，未计为完整匹配。" % sum(r["status"] == "stop" for r in all_rows), ""])
    frontier_rows = [r for r in records if r["evidence"].get("known_source_frontiers")]
    for r in frontier_rows:
        L.append("- `%s` (%s): %s" % (r["address"], r["classification"], "; ".join(
            md(v) for v in r["evidence"]["known_source_frontiers"])))
    if not frontier_rows:
        L.append("- 源码解析器未识别出新的此类项。仅有声明或签名未知的边界仍可能在 missing 队列中。")
    L.extend(["", "以下为输入清单中保留原分类的中止项。", "",
              "| 地址 | 输入源码符号 | 文件 |", "|---|---|---|"])
    for r in sorted((r for r in all_rows if r["status"] == "stop"), key=lambda r: r["address"]):
        L.append("| `%s` | %s | %s |" % (r["address"], md(r["symbol"]), md(r["file"])))
    L.extend(["", "## 体积最大的 50 个 missing 函数", "",
              "以下条目仅表示调查优先级，是否需要还原仍待确认。特别是 0x1005F380/0x1007102E 附近的两个 DXErr 查找表，"
              "可能来自上游 DirectX 辅助代码，无法证明渲染算法缺失。未在缺乏依据时为其新增分类。", "",
              "| 地址 | 字节数 | 推测文件 | 保留的字符串 / 已知符号 |", "|---|---:|---|---|"])
    for r in sorted(missing, key=lambda r: (-r["size"], r["address"]))[:50]:
        strings = r["evidence"]["strings"]
        hint = "; ".join(strings[:2])[:160] if strings else r["evidence"]["retail_name"]
        L.append("| `%s` | %d | %s | %s |" % (r["address"], r["size"], md(r["probable_file"]), md(hint)))
    L.extend(["", "## 按推测文件分组的 missing 队列", "",
              "下文列出所有 missing 地址，括号内为 Ghidra 给出的大小。按文件分组仅提示可能的位置。证据字段会区分自身所在位置、"
              "旧版构建匹配或按调用方及邻近关系推断的位置。`(unknown)` 为有意保留的值。"])
    groups = collections.defaultdict(list)
    for r in missing:
        groups[r["probable_file"]].append(r)
    basis_labels = {
        "no attested file or unique caller-file vote": "无文件实证，调用方文件投票也无唯一结果",
        "retail __FILE__ (may be an inlined header site)": "原版 __FILE__（可能指向内联头文件）",
        "[INFERRED] input ledger citation/address neighbours": "[INFERRED] 输入清单的引用或相邻地址",
        "[INFERRED] plurality of cited callers' files": "[INFERRED] 已引用调用方中票数最多的文件",
        "[INFERRED] high _r address neighbours": "[INFERRED] 高置信度 _r 相邻地址",
        "[INFERRED] low _r neighbour": "[INFERRED] 低置信度 _r 邻近项",
        "[INFERRED] medium _r neighbour": "[INFERRED] 中置信度 _r 邻近项",
        "[INFERRED] medium _r site": "[INFERRED] 中置信度 _r 位置",
        "high _r own __FILE__": "高置信度 _r 自身 __FILE__",
        "[INFERRED] low _r site": "[INFERRED] 低置信度 _r 位置",
    }
    for file, group in sorted(groups.items()):
        L.extend(["", "### %s" % md(file), "",
                  "%d 个函数，共 %d 字节。归属依据为 %s。" % (len(group), sum(r["size"] for r in group),
                  "、".join("%s (%d)" % (basis_labels.get(basis, basis), n) for basis, n in sorted(
                      collections.Counter(r["file_basis"] for r in group).items()))), ""])
        for i in range(0, len(group), 6):
            L.append("- " + ", ".join("`%s` (%d)" % (r["address"], r["size"]) for r in group[i:i + 6]))
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=REPO / "out/attrib", prefix="attribution-report-", delete=False) as stream:
        stream.write("\n".join(L) + "\n")
        staged = Path(stream.name)
    staged.chmod(0o644)
    staged.replace(path)
