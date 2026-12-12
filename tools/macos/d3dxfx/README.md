<a id="d3dx9_25-shader-experiment"></a>

# D3DX9_25 着色器实验

**供开发人员对照，客户端不使用。** 这组可选的 Wine/D3DX 参考工具不参与客户端构建。客户端原生编译特效，见[构建指南](../../../docs/building.md#macos)。
`patches/` 存放共用的原生源码补丁。`patch-mojo.py` 将操作交给原生工具，不调用 Wine 或 D3DX。根 CMake 项目中的导出器和运行时检查要求设置 `-DBF2_FX_DEVELOPER_ORACLE=ON`，并显式指定构建目标。

[CHOSEN, not recovered] 这是应所有者要求开发的独立 macOS 移植工具，绝不链接到引擎映像中。

s1c 覆盖检查的实测结果为 269 次 D3DX 尝试中有 219 次通过（包括两个原始对照），全部 219 个特效均解析成功，982/982 个着色器翻译成功并编译成 Metal 库。
其余 50 次失败均是实际使用较低配置时的尝试，随后引擎走回退路径，因此保留这些记录。`STM1_4.fx` 是未启用的变体片段，已排除，不人为补造缺失的生成输入。
这些结果不代表运行时特效或绘制已通过验收。动态状态表达式的数据仍然保留，求值器仍是输出诊断后中止的未实现边界。

在仓库根目录执行以下命令，无需下载或安装。

```sh
tools/macos/d3dxfx/run-all.sh --controls --coverage-controls --metal --output out/d3dxfx-s1c
python3 Code/Tests/macos_d3dxfx/check-coverage.py
```

`run-all.sh` 构建工具并应用补丁，从源码与游戏内容推导引擎作业，整批只调用一次 Wine。指定 `--metal` 后接着运行 Metal 验证，并写出含失败分类的 `metal-summary.json`。
当前带 `--controls` 的默认配置共尝试 269 次，包括 39 个旧版候选、29 个直接使用的 Ra 特效、9 个生成的变体、6 种受支持的配置组合及两个对照。
低配置遭拒在预期之内。79 个逻辑分组见 `effect-groups.json`。编译器接受某项输入，并不能确定运行时第一个通过验证的 technique。
`--profiles sm2` 将尝试次数降至 79。`--all-permutations` 生成列出的所有变体及每种修饰项（含对照共 8,195 次尝试）。默认每个元数据文件抽取前三个基础变体。`--inputs empty` 恢复含对照的 s1 基线，共 120 个作业。
源码输入默认为同级 s0 工作树的 `out/fx-sample/src/`，可用 `--source DIR` 覆盖。所有生成的源码、复制的 DLL、编译出的二进制文件、MSL、哈希和诊断都保存在当前工作树的 `out/` 下。

Wine 加载器通过进程环境取得应用的只读 `Contents/Frameworks` 目录。Wine 前缀创建在 `out/wineprefix-s1-d3dx-wine/`。若已有前缀缺少标记，将拒绝使用。绝不使用游戏的前缀。编译器只加载自身可执行文件旁的 `d3dx9_25.dll`，动态解析编译器入口，无需 D3DX 导入库或 Direct3D 设备。Wine 的 HOME、临时文件和缓存均重定向到指定输出目录下。

可按需要单独执行以下步骤。

```sh
sh tools/macos/d3dxfx/build.sh
tools/macos/d3dxfx/run-all.sh --skip-build --prepare-only --controls
tools/macos/d3dxfx/run-all.sh --skip-build --stage2-only
python3 tools/macos/d3dxfx/check-controls.py
tools/macos/d3dxfx/metal-compile out/d3dxfx-controls/msl out/d3dxfx-controls/results.csv
```

`build.sh` 用 MinGW i686 构建 `fxcompile.exe`。在用 CMake 构建 MojoShader 之前，先复制本机已有的 MojoShader 源码（其版本头文件生成器会写入源码目录）。`effectparse` 用 Apple clang 和 Foundation 构建，`metal-compile` 用 Foundation 和 Metal 构建。构建目录为 `out/build/s1c-fx-coverage/tools/`，MojoShader 使用 Unix Makefiles。
可用 `MOJOSHADER_SOURCE` 和 `MINGW_CC` 选择本机已安装的输入。每次构建都应用 `patches/` 下采用 zlib 许可的本地补丁。应用过程幂等，禁止模糊匹配，源码错位会使构建失败。`patches.json` 记录补丁及源码的哈希。
`--coverage-controls` 增加三个独立的回归特效（八个库），单列 `regression` 汇总组。额外的原生对照检查还编译三个 SM1 库，测试引用更新和克隆所有权，拒绝异常引用及字节码，验证表达式的未实现边界，并检查原先通过的全部 751 份源码仍然相同且能通过 Metal 编译。

在 Win32 下直接使用时，传入 Wine 中的 Windows 路径。

```text
fxcompile SOURCE OUT.fxo ERRORS.log INCLUDE_ROOT [OPTIONS | NAME=VALUE | @DEFINES_FILE ...]
fxcompile --batch JOBS.tsv
```

TSV 各行依次填写源码、输出、错误日志和包含文件根目录的路径，之后每个制表符分隔字段可放一个宏定义或 `@DEFINES_FILE`。带空格的路径在 TSV 中无需引号。字段内禁止出现制表符或换行。宏定义文件每行一个 `NAME=VALUE`，跳过空行和以 `#` 开头的行。只写名称等价于 `NAME=1`。
路径和源码内容采用本地 ANSI/ASCII 样本集的字符范围，不提供通用的 Windows Unicode 接口。路径长度不得超过 Win32 的 `MAX_PATH` 限制。

可选参数有 `--flags=NUMBER`、`--include-mode=baseline|legacy|ra` 和 `--virtual-root=WINDOWS_PATH`。引擎作业与两个引擎回调一样，忽略包含类型和父文件。平铺的样本集将 `shaders/`、`mods/bf2/shaders/` 和 `mods/xpack/shaders/` 映射到同一份已解压的资源包。访问其他挂载路径会明确报错。
Ra 中已确认的两条 `RaDefines.fx` 虚拟路径读取生成的虚拟根目录，旧版使用实际文件。基线保留相对于父文件的旧查找方式。Wine 提供 Windows 不区分大小写的查找行为。该文件系统模型只挂载一个资源包，未实现通用的模组分层或文件变更监听。
保留解析和 `CompileEffect` 的两个诊断缓冲区，包括警告。引擎快照使用 `0x100`（禁用预着色器），基线和对照使用零。两次编译器调用都接收作业标志。每个作业写入 `.fxo.status`（`ok`/`fail` 和两个 HRESULT）。作业失败时删除此前的二进制文件。批处理退出码 1 表示至少有一个作业失败，其余作业仍会尝试。退出码 2 表示设置、用法或 I/O 出错。

原生解析器的调用方式如下。

```text
effectparse EFFECT.fxo OUTPUT_DIR
effectparse --shader ENTRY SHADER.bin OUTPUT_DIR
```

它沿用 s0 采集 BYTECODE、清点特效和翻译到 Metal 的方法。按对象保留字节码、MSL、着色器入口和寄存器元数据。各遍次状态中的对象索引把共享着色器与渲染遍次关联起来。它会翻译每个编译好的着色器对象，包括通过预着色器选择的对象，但不对预着色器求值，也不执行特效。`no_shaders` 与翻译成功分别统计。`--shader` 是独立的诊断模式，绕过特效解析。解析器未针对不可信 FX 二进制文件加固，使用子进程隔离，保留上游的陷阱行为。

`results.csv` 将 `effect` 阶段及后续追加的 `metal` 阶段分行记录。`ok`、`fail`、`not_run`、`no_shaders` 和 `unavailable` 区分结果。五个下游对照使用独立 CSV，并记作 `compile=provided_s0`，绝不计入 Microsoft 编译器的成功数。
`summary.json` 分别统计旧版、直接使用的 Ra、Ra 变体和对照（基线则使用空宏定义）。`engine-inputs.json` 记录配置、源码哈希、宏命名空间、配置档、包含关系图和各输入的用途。纯包含文件、片段、元数据和变体模板不参与独立特效通过率统计。依据旧版包含关系图选出的根文件标为 `[INFERRED]`，调用方在运行时仍可能请求其他内容特效。
着色器失败属于实测结果。采集完整时采集器返回 0，有未尝试的编译作业时返回 3，设置失败返回 2。需查看计数。`--stage2-only` 重写 CSV，`--metal` 随后追加新的 Metal 记录。多次运行 Metal 后，分类器对每个着色器只取最新一行。

要在没有 Wine 和 Metal 的环境中回归检查，可使用协调人保留的二进制文件。

```sh
python3 Code/Tests/macos_d3dxfx/check.py out/d3dxfx/results.csv
```

该命令重新运行原生翻译器，核查已报告的 18 处源码缺陷，并确认此前通过的 48 份源码均保持一致。它需要原始 s1 结果，无法验证 Metal 验收条件。

`metal-compile` 递归查找所有 `.metal` 文件并用 `newLibraryWithSource` 编译，核对已记录的入口，在各文件旁写入 `.metal.log` 诊断信息，并为每个文件追加一行 CSV。全部库及入口成功时才返回 0。编译失败或没有输入返回 1，设置失败返回 2，没有可用的 Metal 设备返回 3。它只测试库，不测试渲染管线、着色器链接、绘制或画面输出。

<a id="cpu-effect-cache"></a>

## CPU 特效缓存

独立库 `bf2_fx_runtime` 包含带版本的缓存、包含文件依赖闭包及键、参数存储、表达式求值器和 G4 回调约定。使用下列命令构建其离线导出器。

```sh
sh tools/macos/d3dxfx/build-runtime-tools.sh
python3 tools/macos/d3dxfx/build-cache.py --help
```

`build-cache.py --manifest ... --source ...` 为详细的 s1b/s1c 作业输入预热缓存。`--requests <cache>/requests.txt` 仅根据捕获的源码和包含文件快照，编译原生运行时未命中缓存的请求。工具在当前工作树中创建新的 Wine 前缀，拒绝编译器或翻译器与预期版本不一致的情况。编译或解析失败时不发布缓存条目。缓存构建器不会启动游戏或进行 Metal 渲染。

`enumerate_requests.py` 静态推导引擎的完整请求集，依据引擎源码、只读 Shaders 资源包、各画质配置和 Metal 设备能力。`prebuild.py` 只编译引擎实际会尝试的项，并执行 Metal 验证。`validate_requests.py` 依据 s1b/s1c 清单及 s2 加载器请求核对语法。有关语法、覆盖范围、大小、构建时间和策略，参见 [c-fx-permutations](../../../docs/macos-c-fx-permutations.md)。
