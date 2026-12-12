<a id="ai-reconstruction-tools"></a>

# AI 重建工具

| 工具 | 用途 |
| --- | --- |
| `build_ledger.py` | 生成 `docs/ai-reconstruct/ledger.csv`，libaidll.so 中每个函数占一行并记录状态。 |
| `gen_console_bindings.py` | 从 libaidll.so 生成控制台绑定（`AIModuleConsole.inc`）。 |
| `gen_static_init.py` | 核对静态初始化及清理代码的指令模式，还原匹配的源码定义，每次构建处理一个目录。 |
| `evidence.py` | 管理证据缓存、逐函数反汇编清单、反编译结果和虚表转储（见下文）。 |
| `ghidra/DecompList.java`, `ghidra/ImportInfo.java` | `evidence.py` 调用的 Ghidra 无界面脚本。 |

所有工具都仅依赖 Python 3 标准库，可在普通 shell 中运行。还需具备 `objdump` 和 `c++filt`（Xcode 随附的 LLVM 版本）。执行反编译命令必须在 `$GHIDRA_INSTALL_DIR` 安装 Ghidra。二进制文件默认从 `$BF2_LINUX_SERVER_DIR/bin/{ia-32,amd-64}/libaidll.so` 读取（Linux 1.5 服务器，可用 `--binary` 或 `EVIDENCE_BIN_DIR` 覆盖）。所有工具均无需 rea MCP。完整命令行参考见 `evidence.py` 的文档字符串（`python3 tools/ai-reconstruct/evidence.py -h`）。

<a id="ledger-source-discovery"></a>

## 清单的源码查找规则

`build_ledger.py` 扫描 aidll 源码清单、AI 头文件和 Math/Core/IO 下全部 `.cpp`、`.h`、`.inl` 文件，包括清单未列出的共享内联实现。地址注释中对特定映像的排除规则仍然有效，仅扫描文件不会将函数标为完成。遇到未匹配的记录（如 DangerObject 的初始化块）时，优先采用原始 ELF 的 FILE 符号和 GCC 翻译单元键的路径后缀，再考虑由相邻项推断。

代理审查时，可用下列命令避免改动协调人维护的清单。

    python3 tools/ai-reconstruct/build_ledger.py --ledger out/ledger.csv --summary out/ledger-summary.md --explain out/ledger.tsv
    python3 Code/Tests/test_ai_ledger.py

若指定的清单已存在，也会从中读取之前的提交值。要独立比较当前源码的扫描结果，不受已跟踪状态影响，请使用全新目标路径。`file` 指当前仓库中的位置，例如原来的 `VehicleOccupied.cpp` 现在对应 `AI/AIUtils/VehicleOccupancy.cpp`。重命名源码时必须同步更新各份构建清单。

<a id="console-binding-generation"></a>

## 生成控制台绑定

`gen_console_bindings.py` 生成 AIModule 翻译单元中全部 298 个控制台类。其中 17 个经手动检查的内联执行器必须满足指令哈希、注册签名、参数数量、具名字段声明均匹配，且基类子对象偏移为零。存在不匹配时会省略该绑定并注明原因。这些实现保留了取值后丢弃结果的 getter、无效的区域名 setter、未经检查的阵营索引和重复的状态写入。`AI.pause` 从原版 ia-32 引擎的 BFTimer 虚表及类型信息中解析两个虚调用目标，`--engine PATH` 可替换该映像。任何引擎虚函数槽都不会仅凭头文件推断。

用 `--verify-slots BUILD_DIR` 对照 clang 的原生布局检查生成的调用及所有可用的完整主虚表，包括导入的计时器虚表。`--check` 只核对重新生成的结果，不写文件。当受版本控制的清单由协调人维护时，以 `--ledger PATH` 读取本地清单快照。绑定生成器本身从不写入清单。各类的 JSON 包含内联指令哈希。生成和链接成功不能证明运行时分派正常或游戏通过验收。

<a id="evidence-cache"></a>

## 证据缓存

`out/ai-evidence/` 已由 Git 忽略，存放清单中所有 `todo`、`stop` 或 `skip-debug` 状态条目的证据（提交 26db6034 时共 2875 条）。`ADDR` 为 ia-32 ELF 地址，格式为 `0x%X`。

- `ADDR.s` 为 Intel 语法的 ia-32 反汇编清单。已解析 GOT 槽位、相对 GOT 的数据、rodata 常量（按操作数宽度解码为 float、double 或 long double，另含字符串）、跳转表及调用目标，并还原符号名。每个 `call [reg+N]` 标有对应虚表槽位。
- `ADDR.c` 为 Ghidra 对 ia-32 的反编译结果。
- `ADDR.amd64.s` 和 `ADDR.amd64.c` 对应 x86-64 版本中的同一函数。先按修饰名查找。局部静态初始化名称通过所在翻译单元的 `_GLOBAL__I_` 匹配。仅在 `size_t`/`uint64` 写法上不同的名称，在统一两种类型后匹配。`index.csv` 的 `amd64_match` 列记录各行采用的匹配方法。
- `index.csv` 中每个缓存函数占一行，包含地址、符号、大小、文件、状态、类别（函数或静态初始化）、amd-64 的地址/大小/匹配方法、文件路径，以及各映像的反编译状态（`ok`、`fail: <message>`、`nofunc`、`missing`、`no-amd64-symbol`）。
- `vtables/<class>.txt` 中，ia-32 映像的每个 `vtable for` 符号对应一份文件。每行给出字偏移量、相对于虚表地址点的槽位（`vptr+0xNN [index]`）、目标地址和还原后的目标符号。次级虚表从其 typeinfo 字开始分组。`vtables/index.csv` 记录类到文件的映射。
- `ghidra/<image>/libaidll.gpr` 为独立的 Ghidra 项目。`ghidra/<image>/jobN/` 为每个并行反编译作业保留一份副本。

使用以下命令构建或刷新缓存。除非指定 `--force`，否则保留已有文件。`--only 0xA,0xB` 仅构建列出的条目。

    python3 tools/ai-reconstruct/evidence.py build                 # 反汇编、反编译及虚表
    python3 tools/ai-reconstruct/evidence.py build --no-decompile  # 反汇编及虚表，约 35 秒

在 8 核 Mac 上从零构建约需 20 分钟。首先将两个二进制文件分别导入全新的 Ghidra 项目（两个映像并行，约 7 分钟），然后写出反汇编清单（约 35 秒），再反编译 2875 个 ia-32 函数及 2826 个 amd-64 函数（约 10 分钟，同时运行三个无界面会话，每个会话约 200 个函数，大函数均匀分配）。已知失败包括 ia-32 下 113 KB 的 `AIModule.cpp` 静态初始化器（0x3EEE90）反编译超时，以及 6 个 amd-64 函数反编译失败。两类情况均列在 `index.csv`。

`evidence.py project [--from GPR] [--create]` 可单独创建或查找项目。首先复用 `out/ai-evidence/ghidra/<image>/`。否则，若 `$GHIDRA_PROJECTS_DIR`（已设置时）或 `--from` 指定的已有项目中包含同一二进制文件（按 MD5 匹配），就复制该项目，绝不写入原项目。最后才考虑导入二进制文件。Ghidra 的设置及临时文件写入 `out/ai-evidence/ghidra/{home,tmp}`，因此仅允许在工作树内写入的沙箱也可使用。清单变动后应重新构建，以便为新增的待处理条目生成文件。

<a id="using-it-as-a-recovery-agent"></a>

## 还原代码的代理如何使用

    python3 tools/ai-reconstruct/evidence.py fn 'BBIdle::waitForPickup'   # 反汇编清单及缓存路径
    python3 tools/ai-reconstruct/evidence.py fn 0x2156c0 --att            # AT&T 语法
    python3 tools/ai-reconstruct/evidence.py --image amd-64 fn 0x278e60   # x86-64 清单
    python3 tools/ai-reconstruct/evidence.py fn 0x2156c0 --decompile      # 未缓存时执行反编译
    python3 tools/ai-reconstruct/evidence.py vtable BAPAMoveTo            # 转储槽位
    python3 tools/ai-reconstruct/evidence.py calls out/ai-evidence/0x2156C0.s   # 调用及参数汇总
    python3 tools/ai-reconstruct/evidence.py strip-checkpointer out/ai-evidence/0x2156C0.c

用 `grep` 在 `out/ai-evidence/index.csv` 中查找条目，先读 `.s`，再读 `.c`。要使用另一工作树中的缓存，设置 `EVIDENCE_OUT=<that worktree>/out/ai-evidence`。读取缓存不需要写权限，`--decompile` 和 `build` 会写入缓存。所有地址均为 ELF 地址。Ghidra 在 ia-32 上增加 0x10000，在 amd-64 上增加 0x100000，清单头部会同时输出两种地址。

<a id="limits"></a>

## 局限

- **以 ia-32 反汇编清单为准。** Ghidra 会遗漏 bool（字节）参数、合并 64 位掩码、在 sret 调用（通过隐藏指针返回结构体）后丢失栈信息，并误读 x87 寄存器栈和 `long double` 返回值。先借助 `.c` 理清结构，再到 `.s` 逐一核实参数、常量和偏移量。
- **amd-64 版本仅帮助理解函数体。** 寄存器参数反编译结果更清晰，但布局、偏移量、栈槽、虚表字节偏移和内联决策与 32 位原版映像不同。地址、布局和偏移量只能取自 ia-32。49 条记录没有对应的 amd-64 函数，例如 x86-64 上被内联的模板和名称不同的匿名命名空间符号。
- 清单按线性顺序跟踪寄存器，不区分控制流。`get_pc_thunk.bx` 设置 `ebx` 后，它始终被视为 GOT 基址。其他寄存器下次写入时会丢失已知值。`vcall?` 只表示观察到 `call [reg+N]`，接收者类型仍未知。
- 跳转表大小由前面最近的 `cmp idx, N` 决定。若找不到这样的比较（amd-64 上常见），只要目标仍在函数范围内就继续解码表项，并标注 `(bound not found)`。
- 反编译基于自动分析的程序，不含 rea 项目中标注的类型、名称或修正。

<a id="static-initialization"></a>

## 静态初始化

`gen_static_init.py` 读取清单中所有静态初始化、`_GLOBAL__I_` 和 `__tcf_` 条目，直接使用 `evidence.py` 的 ELF 读取器和反汇编清单，不写入证据缓存。JSON 报告包含每一行的地址、调用及引用符号、源码位置、已核实的对象顺序和构造参数，以及暂不支持的条目仍未处理的原因。

    python3 tools/ai-reconstruct/gen_static_init.py --report out/static-init.json
    python3 tools/ai-reconstruct/gen_static_init.py --apply --directory AIBotActionPlan
    cmake --build out/build/<tag> --target bf2_aidll bf2 bf2_vtable_audit -j2
    python3 Code/Tests/test_ai_static_init.py

一次只处理一个目录，应用并验证后再处理下一个。脚本排除 g2-static 任务中预留的文件。现有清单中的归属信息会与 `_GLOBAL__I_` 键和嵌入的源码路径交叉核对。原来的多个翻译单元映射到同一个现有文件、翻译单元缺失、类型未核实或指令模式无法识别时，均须人工审查。脚本不生成猜测的定义，绝不更改构建清单或函数清单。数据成员键也要对照命名空间作用域内的源码定义解析，因为函数清单中没有它们的条目，仅凭相邻关系可能会漏掉翻译单元合并的情况。先完成报告分析，再写入源码。源码或报告写入失败时，只还原生成器自己的改动。

支持的源码改动包括为已完整核实、仅涉及 iostream 的三元组引入 `<iostream>`，以及为已完整核实逆序销毁逻辑的 `std::string` 数组按顺序生成定义。字符串定义的命名空间、类型、长度和全部字面量均须匹配。仅在审慎搜索可能冲突的符号后才生成缺失的数组。Init 的包含语句置于源码定义之前。初始化和清理函数由编译器生成，不将 `__tcf_` 或 `_GLOBAL__I_` 函数体复制进 C++。

地址注释遵循 `build_ledger.py` 的 `// static init: ELF ...` 约定。报告识别出的模式或清单中已有的 `done` 状态均不代表额外的还原成果。脚本保留其他正式代码中的未实现边界。严格链接和虚表审计通过，只验证编译和符号解析，无法证明服务器启动、游戏流程或其余静态对象的行为正确。
