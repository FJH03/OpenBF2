#!/usr/bin/env python3
"""Generate the S1 ledger and summary from metadata-only alignment output.

[CHOSEN, not recovered] bookkeeping, not an implementation or equivalence claim.
Run swf_align.py first; all seven contract columns precede analysis columns.
"""

import argparse
from collections import Counter, defaultdict
import csv
import importlib.util
import json
from pathlib import Path
import sys

SPEC = importlib.util.spec_from_file_location("swf_align", Path(__file__).with_name("swf_align.py"))
sa = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = sa
SPEC.loader.exec_module(sa)
FIELDS = ["image", "address", "size", "symbol", "file", "status", "commit",
          "base_rev", "match", "confidence", "anchor", "boundary", "reason",
          "csv_size", "ninstr", "file_inferred", "change_reason"]
CLASSES = ("unchanged", "changed", "new", "inline", "unknown")


def ledger_rows(aligned, static=()):
    rows = [{**r, "image": "SwiffPlayer.dll", "status": "todo", "commit": ""}
            for r in [*aligned, *static]]
    seen = set()
    for r in rows:
        a = int(r["address"], 16)
        if a in seen:
            raise ValueError("duplicate ledger address")
        seen.add(a)
        if r["match"] not in CLASSES:
            raise ValueError("invalid classification")
    return sorted(rows, key=lambda r: int(r["address"], 16))


def apply_completion_overrides(rows, path):
    """Apply reviewed S2 identifiers/status without changing S1 classifications."""
    if not path.exists():
        return rows
    indexed = {r["address"]: r for r in rows}
    seen = set()
    for override in sa.read_csv(path):
        address = override["address"]
        if address not in indexed or address in seen:
            raise ValueError("unknown or duplicate completion override address")
        seen.add(address)
        row = indexed[address]
        status = override["status"]
        if status not in ("done", "stop", "chosen", "unattributed") or not override["symbol"]:
            raise ValueError("completion override requires done/stop/chosen/unattributed and symbol")
        if status in ("done", "stop") and not override["file"]:
            raise ValueError("recovery/stop override requires a source file")
        if status in ("chosen", "unattributed") and not override.get("reason"):
            raise ValueError("non-recovery disposition requires a reason")
        if status == "unattributed" and any(override[k] != row[k] for k in ("symbol", "file")):
            raise ValueError("unattributed disposition must preserve existing attribution")
        row.update({k: override[k] for k in ("symbol", "file", "status")})
        if override.get("reason"):
            row["reason"] += ";" + override["reason"]
    return rows


def bucket(n):
    for limit, label in ((10, "1-10"), (30, "11-30"), (100, "31-100"),
                         (300, "101-300"), (1000, "301-1000")):
        if n <= limit:
            return label
    return ">1000"


def tu_runs(rows):
    """Contiguous runs, never a min/max envelope across unrelated translation units."""
    runs = []
    for r in rows:
        f = r["file"] or "(unplaced)"
        if runs and runs[-1][2] == f:
            runs[-1][1] = r["address"]
            runs[-1][3] += 1
        else:
            runs.append([r["address"], r["address"], f, 1])
    return runs


def summary(rows, reviews, boundaries, citations, audits=None):
    audits = audits or {}
    b = [r for r in rows if 0x1006DB10 <= int(r["address"], 16) <= 0x100AA56F]
    e = [r for r in rows if int(r["address"], 16) >= 0x100D0000]
    counts = Counter(r["match"] for r in b)
    named = sum(not r["symbol"].startswith("FUN_") for r in b)
    joint = sum(r["match"] != "unknown" and not r["symbol"].startswith("FUN_") for r in b)
    target = (85 * len(b) + 99) // 100
    sample = [r for r in reviews if r.get("spot_check") == "yes"]
    errors = sum(r.get("error") == "yes" for r in sample)
    lines = ["# SwiffPlayer S1 函数清单", "",
             "[CHOSEN, not recovered] 本分析工具采用自主设计。S1 分类独立于后续还原工作。"
             "经审查的 S2 完成状态覆盖项保留标识符和状态"
             f"（{sum(r['status'] == 'done' for r in rows)} 项为 done），提交字段留空。", "",
             "## 覆盖率和分类", "",
             f"**第二轮 85% 验收目标{'已达到' if joint >= target else '未达到'}。** "
             f"B 区至少要有 {target}/{len(b)} 项同时具备名称和分类。"
             f"目前有 {joint} 项（{100 * joint / len(b):.1f}%），"
             f"还差 {max(target - joint, 0)} 项。unknown 占比必须低于 15%。", "",
             "| 分类 | B 区行数 | 占比 |", "|---|---:|---:|"]
    lines += [f"| {k} | {counts[k]} | {100 * counts[k] / len(b):.1f}% |" for k in CLASSES]
    lines += ["", f"已命名 {named} 项，已分类 {len(b) - counts['unknown']} 项，"
              f"两者兼备 {joint} 项。另有 E 区 {len(e)} 行，单独统计。", "",
              "命名和函数体分类互相独立。unchanged 要求按发布配置明确比对源码和反编译结果的结构、调用和字面量，"
              "它无法证明构建产物一致。changed 记录观察到的差异及主要原因代码。"
              "new 表示 r586 中没有与所审查职责对应的函数。inline 包括编译出的模板、默认实现和编译器生成的转接代码。"
              "推断模板用途时保留类型实参未定的状态，也不据此断言行为未变。证据不足时保留 unknown。", "",
              "模板符号标明操作，并尽可能注明观察到的步长。模板实参和 DICE 原始符号拼写仍待还原。"
              "归入头文件只表明定义位置，原始翻译单元仍未确定。所有原始源文件路径归属都标为 [INFERRED]。"
              "base/ 大致对应 2004 年 5 月发布的版本。", "",
              "## 已审查样本", "",
              f"同一分析人员有针对性地选取了 {len(sample)} 项比对源码和反编译结果，"
              f"纠正了最初的 {errors} 项命名或分类错误"
              f"（{100 * errors / len(sample) if sample else 0:.1f}%）。"
              "本次为自查，未做独立随机抽样，也无法据此限定总体误差。"
              "第一轮发现两个错误锚点（String 构造函数和 ref_counted::drop_ref）。"
              "第二轮纠正了四个标反的 char/wchar_t 重载标签，并在改过的 character 根槽位区块中撤回六个缺乏依据的名称。"
              "仍无法判定的比对结果保留为 unknown。规则样例计入本次审查，自动推导的实例不计入人工审查。", "",
              "| 指令数区间 | B 区行数 | 审查数 | 未知数 |", "|---|---:|---:|---:|"]
    row_at = {r["address"]: r for r in b}
    for label in ("1-10", "11-30", "31-100", "101-300", "301-1000", ">1000"):
        group = [r for r in b if bucket(int(r["ninstr"])) == label]
        checked = sum(r["address"] in row_at and bucket(int(row_at[r["address"]]["ninstr"])) == label for r in sample)
        lines.append(f"| {label} | {len(group)} | {checked} | {sum(r['match'] == 'unknown' for r in group)} |")
    extra_reviews = [r['address'] for r in sample if r['address'] not in row_at]
    if extra_reviews:
        lines += ["", "额外审查的导出条目位于原始清单键范围之外，包括 "
                  + ", ".join(extra_reviews) + "。上表未将其计入任何区间。"]
    order = audits.get("order", [])
    seq = audits.get("sequences", [])
    slots = audits.get("slots", [])
    templates = audits.get("templates", [])
    structural = audits.get("structural", [])
    bindings = audits.get("bindings", [])
    lines += ["", "## 各方法的结果", "",
              f"链接顺序审计检查了 {len(order)} 对相邻的非内联锚点，"
              f"发现 {sum('inversion' in r['decision'] for r in order)} 处逆序。"
              f"允许空位的动态规划算法给出 {len(seq)} 个提案，"
              f"其中 {sum(r['decision'] == 'supported-name-proposal' for r in seq)} 个满足"
              "字面量或被调函数条件以及局部分差阈值，其余仍为候选。源码序列不含类体内的定义。"
              "原版中的空缺不能证明代码由 DICE 新增，源码中的空缺也不能证明发生内联。", "",
              f"已审查的虚表映射覆盖 {len({r['vtable'] for r in slots})} 张主表"
              f"和 {len(slots)} 个槽位，其中 {sum(r['decision'] == 'unresolved-slot' for r in slots)} 个"
              "明确保留为空缺。导出结果有 238 个候选，其中 73 个含 B 区条目。"
              "由于存在次级表、拆分表和 DICE 新增的槽位，不能只按数量确定所属类。"
              "vtwrites 提示可能存在构造或析构函数，无法据此区分两者。", "",
              f"形态精确匹配的模板审计检查了 {len(templates)} 对实例与规则，"
              f"其中 {sum(r['decision'] == 'rejected-variant' for r in templates)} 对未通过约束检查。"
              f"根据字段和控制流的结构约定，新增 {len(structural)} 个推断用途。"
              f"通过明确的原生值、键和成员设置三元组识别出 {len(bindings)} 项绑定。"
              "形态哈希和成员绑定都不足以说明函数体未变。", "",
              f"人工排查尚未完成，仍有 {sum(r['match'] == 'unknown' and int(r['ninstr']) > 30 for r in b)} "
              "个超过 30 条指令的未知条目。s1-open.csv 按大小排列剩余工作。"
              "不得为了达到 85% 的目标而仅凭顺序或大小命名。", "",
              "## 各翻译单元的归属和原版地址范围", "",
              "统计包含按邻近关系推断归属的条目。下表给出各条目起始地址的最小值和最大值，"
              "并不表示其中所有 COMDAT 均属于该翻译单元。内联头文件和未定位代码单列。"
              "s1-order.csv 记录每组已检查的连续锚点。", "",
              "| 文件 | B 区行数 | 已命名 | 未知 | 首地址 | 末地址 | 逆序数 |",
              "|---|---:|---:|---:|---|---|---:|"]
    groups = defaultdict(list)
    for r in b:
        groups[r["file"] or "(unplaced)"].append(r)
    for file, group in sorted(groups.items()):
        inversions = sum(r["file"] == file and 'inversion' in r["decision"] for r in order)
        lines.append(f"| {file} | {len(group)} | {sum(not r['symbol'].startswith('FUN_') for r in group)} | "
                     f"{sum(r['match'] == 'unknown' for r in group)} | {group[0]['address']} | "
                     f"{group[-1]['address']} | {inversions} |")
    lines += ["", "## DICE 新增函数簇", "",
              "下表只统计经审查的 new 条目。夹在其中的辅助函数和 unchanged、changed 函数不沿用簇的分类。"
              "两端地址分别取第一行和最后一行的起始地址。", "",
              "| 首地址 | 末地址 | 文件 | 新增行数 |", "|---|---|---|---:|"]
    clusters = []
    for r in (r for r in b if r["match"] == "new"):
        if clusters and clusters[-1][-1]["file"] == r["file"] and int(r["address"], 16) - int(clusters[-1][-1]["address"], 16) <= 0x1000:
            clusters[-1].append(r)
        else:
            clusters.append([r])
    for group in clusters:
        lines.append(f"| {group[0]['address']} | {group[-1]['address']} | {group[0]['file']} | {len(group)} |")
    lines += ["", "## 变更原因统计", "",
              "每个 changed 条目只统计一项观察到的主要原因，其他差异保留在 reason 字段。", "",
              "| 原因 | B 区行数 |", "|---|---:|"]
    reasons = Counter(r.get("change_reason", "") for r in b if r["match"] == "changed")
    lines += [f"| {reason} | {reasons[reason]} |" for reason in sa.sequence.CHANGE_REASONS]
    u, c, n, i, q = (counts[k] for k in CLASSES)
    known_cost = (u + i) / 400 + (c + n) / 150
    low, high = known_cost + q / 400, known_cost + q / 120
    lines += ["", "## 修订后的工作量估算（PROBE 第 5 节）", "",
              f"按探测报告中的速率和实测分类计算，({u} unchanged + {i} inline)/400 "
              f"+ ({c} changed + {n} new)/150 = {known_cost:.2f} 个代理工作日。"
              f"余下 {q} 个 unknown 按每天 400 个和 120 个分别估算，函数部分需要 **{low:.1f}-{high:.1f} "
              "个代理工作日**。再加上原估算中工具开发的 1-2 天和菜单验证的 2-3 天，"
              f"合计 **{low + 3:.1f}-{high + 5:.1f} 个代理工作日**。"
              "其中未包括 E 区尚未覆盖的工作及单独引入第三方源码的工作。内联函数也占用时间。", "",
              "按每个代理工作日 8 小时估算，unchanged/inline 每个函数 1.2 分钟，"
              "changed/new 每个 3.2 分钟，unknown 每个 1.2-4.0 分钟。"
              f"函数工作的加权平均值为 {low * 480 / len(b):.1f}-{high * 480 / len(b):.1f} 分钟。"
              "以上速率仅用于规划，未实测还原耗时。大型虚拟机、文本和形状处理函数可能耗时更长。"
              "S2 须校准这些数值。现有分布不足以按 65/35 外推。", "",
              "## 边界、来源与 S2", "",
              f"保留全部 2164 个 B 区清单键和 {len(e)} 行 E 区条目。"
              "有导出记录时，size 取导出的函数体大小。csv_size 为清单中含填充的大小，"
              "ninstr 保留 PROBE 的指令数。0x10095609 是解释器跳转表数据，在清单中按 unknown 保留。"
              "s1-boundaries.csv 保留 48 个跳转桩的判定和 Ghidra 额外识别的 28 个起始地址，"
              "这些地址不计作额外的 B 区键。", "",
              f"边界审计共 {len(boundaries)} 行，源码树引用共 {len(citations)} 处。"
              "引用入口检查和函数身份判定分别进行。导出数据含 2142 个 B 区起始地址，E 区仅有 79 个。"
              "s1-inputs.json 记录当前输入可用性、反编译文本、规则和工具的指纹。"
              "S1 名称对齐本身不说明实现已还原。S2 使用经验证的 Ghidra 工程只读副本。"
              "相关证据、已完成的子集和验证局限见 s2-progress.md。", "",
              "s2-scope.csv 包括 button 翻译单元（0x100A1BE0-0x100A3B70）、root/sprite/button "
              "虚调用目标、鼠标、事件和动作辅助函数、它们在 B 区的直接被调函数以及解释器。"
              "共享继承目标只列一次，附上纳入范围的全部理由。身份未明的槽位和函数体明确保留。"
              "间接分发和回调的影响仍需审查指令。这份试点清单尚未证明覆盖全程序调用图的完整闭包。", "",
              "原版 sprite 处理鼠标时先记录子项数量，再在迭代过程中重新读取显示列表存储区。"
              "S2 须检查回调引起的修改和退出对话框，禁止擅自加入空列表保护。尚未执行运行时路径。", "",
              "## 复现步骤", "", "```sh",
              "python3 -I tools/tracks/swf_align.py",
              "python3 -I tools/tracks/swf_ledger.py",
              "python3 -I tools/tracks/test_swf_ledger.py",
              "python3 -I tools/tracks/swf_ledger.py --require-coverage",
              "```", "",
              "同时完成命名和分类的条目不足 85% 时，可选的覆盖率检查会失败。"
              "单元测试仅验证工具约定，不能据此判定还原精度或游戏可玩性。"
              "未做 C++ 构建、游戏运行、安装、联网、提交或推送。正式代码中的未还原边界均保留。", ""]
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--alignment", type=Path, default=sa.REPO / "out/swf-align/align.csv")
    p.add_argument("--ledger", type=Path, default=sa.REPO / "docs/tracks/swf/ledger.csv")
    p.add_argument("--summary", type=Path, default=sa.REPO / "docs/tracks/swf/ledger-summary.md")
    p.add_argument("--require-coverage", action="store_true", help="fail unless 85%% of B rows are both named and classified")
    p.add_argument("--completion-overrides", type=Path, default=None,
                   help="one override file; default: every docs/tracks/swf/*-ledger-overrides.csv (per-tag files)")
    args = p.parse_args()
    directory = args.alignment.parent
    aligned = sa.read_csv(args.alignment)
    if len(aligned) != 2164:
        raise ValueError("expected 2164 part-B rows")
    static_path = sa.REPO / "docs/tracks/swf/s1-static.csv"
    rows = ledger_rows(aligned, sa.read_csv(static_path) if static_path.exists() else [])
    override_paths = ([args.completion_overrides] if args.completion_overrides else
                      sorted((sa.REPO / "docs/tracks/swf").glob("*-ledger-overrides.csv")))
    for override_path in override_paths:   # an address may appear in only one file (checked per file)
        rows = apply_completion_overrides(rows, override_path)
    sa.write_csv(args.ledger, FIELDS, rows)
    reviews = sa.read_csv(sa.REVIEWS) if sa.REVIEWS.exists() else []
    boundaries = sa.read_csv(directory / "boundaries.csv")
    citations = sa.read_csv(directory / "citations.csv")
    # These exports contain addresses/identifiers only and are safe to retain.
    sa.write_csv(sa.REPO / "docs/tracks/swf/s1-boundaries.csv", ["address", "decision"], boundaries)
    sa.write_csv(sa.REPO / "docs/tracks/swf/s1-citations.csv", ["address", "references", "entry", "aligned", "tree_candidates", "decision"], citations)
    vtables = sa.read_csv(directory / "vtables.csv")
    sa.write_csv(sa.REPO / "docs/tracks/swf/s1-vtables.csv", ["vtable", "class", "known_slots", "slots", "declared_virtuals", "writers", "decision"], vtables)
    inputs = json.loads((directory / "provenance.json").read_text())
    (sa.REPO / "docs/tracks/swf/s1-inputs.json").write_text(json.dumps(inputs, sort_keys=True, indent=2) + "\n")
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    audits = {}
    for name in ("sequences", "order", "slots", "templates", "structural", "bindings", "open", "s2-scope"):
        path = directory / (name + ".csv")
        audits[name] = sa.read_csv(path)
        target = "s2-scope.csv" if name == "s2-scope" else "s1-" + name + ".csv"
        with path.open(newline="") as f:
            fields = next(csv.reader(f))
        sa.write_csv(sa.REPO / "docs/tracks/swf" / target, fields, audits[name])
    args.summary.write_text(summary(rows, reviews, boundaries, citations, audits), encoding="utf-8")
    print(f"ledger={len(rows)} classifications={dict(Counter(r['match'] for r in rows))}")
    named_classified = sum(r["match"] != "unknown" and not r["symbol"].startswith("FUN_") for r in aligned)
    print(f"coverage={named_classified}/{len(aligned)} ({100 * named_classified / len(aligned):.1f}%) "
          f"target={'PASS' if named_classified >= 1840 else 'FAIL'} (1840 rows)")
    if args.require_coverage and named_classified < 1840:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
