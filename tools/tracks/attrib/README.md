<a id="renderer-functional-attribution"></a>

# 渲染器函数归属分析

从仓库根目录运行，需 Python 3.9+ 及 Xcode 的 `objdump`/`c++filt`。所有二进制分析均为只读操作。将静态库的独立副本、反汇编清单、缓存及临时输出放在 `out/attrib/` 下，不要分析正在构建的库。

```sh
export REND_EVIDENCE_ROOT=/path/to/rend-track
mkdir -p out/attrib
ATTRIB_BUILD=out/build/attrib2  # completed build of this checkout's current sources
cp "$ATTRIB_BUILD/libbf2_renddx9_static.a" out/attrib/
python3 tools/tracks/attrib/extract.py
python3 tools/tracks/attrib/classify.py
python3 -m unittest discover -s tools/tracks/attrib -p 'test_*.py'
python3 tools/tracks/rend_ledger.py --attribution \
  --export "$REND_EVIDENCE_ROOT/out/rend-ghidra" \
  --ledger out/attrib/ledger.csv --summary out/attrib/ledger-summary.md
```

`extract.py --help` 说明如何覆盖路径。`REND_GAME_DIR` 指定另一份只读的原版安装目录。证据根目录提供 `out/rend-evidence/RendDX9.s` 及 `out/rend-ghidra/RendDX9/functions.tsv`，本地检出的仓库提供函数清单、调试构建匹配结果及当前源码。静态库快照必须与这些源码对应，工具会记录哈希及源码提交以供审核。分类过程无需下载软件包、连接在线反汇编器或修改源码。

第 10 轮需将**重建的** PE i386 RendDX9.dll 及其匹配的本地 MSVC PDB 导入独立的 Ghidra 12.1.4 项目。架构与原版相同，编译器不同。提供的构建使用 MSVC 2022，原版使用 VC7.1。

```sh
OUR_X86="$REND_EVIDENCE_ROOT/out/rend-evidence/our-x86"
GHIDRA="$GHIDRA_INSTALL_DIR/support/analyzeHeadless"
mkdir -p out/attrib/ghidra out/attrib/java-home
_JAVA_OPTIONS="-Duser.home=$PWD/out/attrib/java-home" "$GHIDRA" \
  out/attrib/ghidra attrib2 -import "$OUR_X86/RendDX9.dll" \
  -scriptPath tools/tracks/attrib \
  -preScript ImportPdb.java "$OUR_X86/RendDX9.pdb" \
  -postScript ExportPdb.java out/attrib/our-x86 -max-cpu 2 \
  -log out/attrib/ghidra.log -scriptlog out/attrib/scripts.log
python3 tools/tracks/attrib/x86_extract.py \
  --image "$OUR_X86/RendDX9.dll" --pdb "$OUR_X86/RendDX9.pdb"
python3 tools/tracks/attrib/classify.py --x86-features out/attrib/x86-features.json
python3 tools/tracks/attrib/x86_audit.py
```

导出内容包括函数名、原型、大小、函数体范围、导入符号别名及源码文件与行号的映射。`x86_extract.py` 与原版提取器一样，读取字符串、导入项、直接调用、浮点数、常量及表。要唯一确定仓库中的定义，需要同时具备 PDB 名称和 PDB 文件及行号证据。仅凭文件基本名和被内联函数的行号不能确定归属。折叠的别名及有歧义的重载继续保留为未解析。输入哈希将 x86 缓存绑定到基线特征、映像、PDB、反汇编清单及 Ghidra 导出结果。
只有当 Ghidra 将入口标为跳板且实际指令是直接跳转时，才解析增量链接的跳板。保留原始指令和解析映射，不猜测寄存器间接寻址的目标。已记录的源码文件拆分可解释与原翻译单元文件名的差异，但不作为判定函数身份的证据。
同样，若直接调用经过恰好只有一次跳转的 IAT 跳板，则将导入 API 记在调用者名下。两个映像在统计实际函数体所用 API 的唯一性时均排除跳板本身。不会通过任意辅助函数传播 API 信息。

可选的 x86 分析保留早先的规则和排除项。先以有源码引用或第 9 轮确认的源码身份作为种子，再配对唯一的字面量或导入项，以及唯一的偏移/槽位/retn/常量签名，最后沿调用图和表传播结果。检查唯一性时也计入未关联源码的 x86 函数。栈偏移、带比例的索引和绝对地址不作为字段签名。偏移、槽位和返回时清理的栈空间算作一类证据，图上的观察结果算作另一类。高置信度需要两类相互独立且结论一致的证据，或两个不同且唯一的字面量或导入项。若有冲突或与源文件矛盾，则拒绝接受匹配。
返回时的栈清理量明确矛盾，或将原版叶函数误判成多次调用其他函数的函数体，也会否决配对。仅靠单个字面量时，还需要证据表明它属于完整函数体而非包装函数。第 9 轮的弱匹配保留原分类，但不作为新的调用图种子。有明确源码引用但存在上述指令矛盾的种子同样不采用。这些操作都不重写输入清单或以前的分类。
PDB 已确认身份但源码实现会中止或仍不完整的条目另行报告，不提升为完整匹配。此轮分析不对 ABI 或布局作出结论。
`x86_audit.py` 将排序后的源码锚点每五个留出一个，与这些已知身份比对预测，报告写入 `out/attrib/x86-holdout.json`。预测错误会使校准检查失败。允许锚点未解析，这项检查既不要求全面覆盖，也无法独立验证原始种子。
只有两个 PDB 函数体的指令和操作数完全相同且都没有直接调用时，才单独统计别名。审计中仍显示两个定义，避免默认为同一个 C++ 实体。
基线刷新后可用 `x86_extract.py --reuse-instructions` 更新源码关联，映像、PDB、反汇编清单及所有导出文件的哈希仍须一致。

特征缓存同时包含 PE i386 和 Mach-O x86_64 的精确字符串、具名导入及 API 调用、按顺序排列的直接调用、浮点和整数常量、间接跳转次数、PE 虚表和原生指针表。利用 Mach-O 重定位加数解析本地字面量引用，通过分支重定位识别被调用函数。包括 `__StaticInit` 在内的所有可执行节都参与分析。静态库中同名成员仍保留各自独立的身份。识别花括号层次的源码解析器将原生符号关联到定义，并识别主动中止或不完整的函数体。生成的控制台类取宏调用结束行的 `__LINE__`，并与实际源码核对。

显式按 MSVC 顺序排列的适配器数组使用已配对槽位。真正的 C++ 表要求已配对的所有者引用相应表、至少三个普通方法锚点一致、槽位差经实测且整张表长度相同。控制台类先通过唯一命令字面量、CRT 调用方及已安装的原生虚表确定关联，再利用至少四个精确匹配的原版元数据 getter 和原生 getter 名称独立测量槽位差。不预设析构函数造成了偏移。渲染器虚表引用宿主方法但其中未定义该方法时，须找到唯一且不会主动中止的源码定义。

PE 函数体大小取 Ghidra 统计的地址数量，不能用结束偏移代替。通过可达指令边界定出 getter 范围，并保留多返回点函数和已知的 switch 分支。线性反汇编清单中失去同步的入口会从准确地址重新解码。遇到未解析的间接跳转时，保留边界内的反汇编清单并在证据中标注。

CSV 地址集合与输入清单中 RendDX9 的 `todo` 地址严格相同。分类器不重写输入清单、状态或引擎源码。新检测到的源码引用记为 `cited`，已完整定义但没有引用的记为 `matched`。编译器、CRT、STL 规则优先于表面上的函数匹配，之后依次考虑完整定义、内联、编辑器范围和缺失。缺失项是保守列出的低置信度审查队列，无法证明函数体确实尚未编写。

完整证据的每个单元格都是 JSON，包含锚点、字符串、导入项、原始直接调用方的调用位置、被调用方及尾调用、间接调用及跳转、常量、`_r` 文件证据、文件归属的推断依据、不完整的源码候选和控制流图局限。报告给出数量和字节数，按可能归属的文件分组列出所有缺失地址，并列出最大的 50 项、源码中具名的未实现边界和统计分母中的缺口。发布整个映像的还原百分比前，必须核清仅出现在虚表中的额外条目、CRT 表和异常处理条目。
提交到仓库的 CSV 只保留 `anchors` 和 `probable_file`，完整证据写入 `out/attrib/attribution-evidence.csv`。

输入固定时，重复运行的结果确定不变。更换快照时删除 `native.s` 和旁边的 `.archive-sha256` 文件，快照不匹配时工具会拒绝继续。源码解析器按全部扫描源码的哈希使缓存失效。二进制证据及源码函数体仅缓存在 `out/` 下。源码、映像、反汇编清单、映射表或函数清单输入发生变化时，分类器拒绝处理。CSV 和报告借助 `out/attrib/` 下的临时文件原子发布。上例的清单命令另行指定输出路径，重新生成时不会改动原文档。省略 `--attribution` 时，状态判断逻辑和列均保持不变。
