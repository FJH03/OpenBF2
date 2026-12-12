<a id="c-arm64-client-the-renderer-on-macos-client-for-arm64"></a>

# c-arm64-client —— 启用渲染器的 arm64 版 macOS 客户端

本工作包在负责构建的 Intel Mac 上用 Apple clang 为 arm64 交叉编译启用渲染器的完整 macOS 客户端，并为项目所有者的 M2 制作运行包。所有改动均为标记了 `[CHOSEN, not recovered]` 的移植代码，置于平台 `#if` 条件编译分支中。未改动 MSVC x86 分支。此处的内容尚未在 Apple 芯片上运行，需要通过该运行包完成实机验证。渲染开发线的 A1 更新（见下文）基于该开发线最新提交重新构建，并加入脚本和手动游玩的回环测试。前几节记录原始工作包。

基于 `mac-metal` 9844a04，分支为 `mac/c-arm64-client`。工具链为 Apple clang 17.0.0（clang-1700.6.3.2）、macOS 15.7.7 SDK、Unix Makefiles、RelWithDebInfo、C++14。

<a id="build-steps-original-package"></a>

## 构建步骤（原始工作包）

当前流程见下文「A1 基于渲染开发线最新提交重新构建」。

没有独立预设。采用 S1a/S2.10 文档中记录的流程，使用 `macos-x64` 预设并覆盖目标架构。

```sh
cmake --preset macos-x64 -B out/build/c-arm64-client-arm64 \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DBUILD_TESTING=ON
cmake --build out/build/c-arm64-client-arm64 --target bf2_client bf2 bf2_aidll \
  dice_py_check bf2_aidll_loader_check macos_gfx_forward \
  bf2_native_vtable_check -j7
# Metal device harness (standalone project, G3/G3b)
cmake -S Code/Tests/macos_metal_device -B out/build/c-arm64-client-harness-arm64 \
  -G 'Unix Makefiles' -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_BUILD_TYPE=Debug
cmake --build out/build/c-arm64-client-harness-arm64 -j2
# M2 bundle (the fx cache is the S2 real-effect test cache)
bash Code/Tests/macos_c_arm64/package.sh out/build/c-arm64-client-arm64 \
  out/build/c-arm64-client-harness-arm64 \
  <s2-fx-runtime worktree>/out/m2/s2-fx-runtime/cache
```

所有目标均已构建并严格链接。打包的 12 个 Mach-O 文件全是 arm64 单架构文件，由链接器进行临时签名（`codesign -v` 通过）。`bf2_client` 为 25.3 MB，`bf2` 为 14.2 MB，`libaidll.dylib` 为 1.1 MB，`libdice_py.dylib` 为 1.8 MB。客户端唯一的非系统依赖为 `@rpath/libdice_py.dylib`（运行时搜索路径 `@loader_path`）。虚表审查使用 arm64 编译标志检查了 118 对接口和实现，失败数为 0。

<a id="fixes"></a>

## 修复项

| 提交 | 改动 | 原因 |
| --- | --- | --- |
| 05913a7 | `Menu/{BF2HudManager,BF2HudManagerChatInput,BfListBoxData,BfNewListBoxNode,HudQuestionManager}.cpp`、`Geom/ParticleSystem/ParticleSystemManager.cpp` 仅在 `_WIN32 && !_M_IX86` 下包含 `emmintrin.h`/`xmmintrin.h`（原为 `!_M_IX86`）。 | 只有 Windows x64 分支使用 SSE。arm64 上该头文件会触发 `#error`。首次失败的是虚表审查中的 ParticleSystemManager 探针。MSVC x86 和 x64 的预处理结果与原先相同。 |
| 05913a7 | `Menu/HudVehicleInformation.cpp` 的 POSIX 分支改用 `bf2x87::abs` 代替 `std::fabs` 处理 `bf2x87::Real`。 | arm64 上的 `Real` 为 `ExtendedFloat`，而 `std::fabs` 没有匹配的重载。在 Intel 上，`Real` 为 `long double`，`abs` 仍是同一个 `std::fabs`。 |
| 05913a7 | `CMakeLists.txt` 中的 `bf2_vtable_audit` 在 `CMAKE_HOST_SYSTEM_PROCESSOR` 不属于 `CMAKE_OSX_ARCHITECTURES` 时仅执行静态审查，不尝试运行 `bf2_native_vtable_check`。 | Intel 主机无法运行 arm64 二进制文件。每次 arm64 构建仍需通过静态检查。原生检查随 M2 运行包提供。原生和通用构建树不变。 |
| 4272ca6 | `Platform/X87Compat.h` 新增 `bf2x87::lowUInt32`（按 64 位截断，取低 32 位）。macOS 分支在 `ServerGameLogic.cpp`（`sgl_setParam` 的「tickets」）和 gameswf（`gameswf_action.h` 中的 `>>>`、`fromCharCode`、`textColor` ×2、`borderColor`、`backgroundColor`、TextFormat 的 `color`）中使用它。 | 负 `double` 转为 `unsigned` 时在 x86 上会回绕（PE 的 `_ftol2` 和 x86-64 的 `cvttsd2si` 都将 -1 转成 0xFFFFFFFF）。arm64 的 `fcvtzu` 会将其饱和到 0。这些位置接收未限制范围的脚本值。其他分支保持不变。 |
| e82fb62 | `X87Compat.h` 的 Intel 分支使用 `(std::isfinite)(value)`。 | gameswf 的 `base/tu_math.h` 定义了函数式宏 `isfinite`。新增加的 gameswf 头文件包含导致四个 Intel 翻译单元编译失败（在下文的布局比较中发现，已修复并复查）。 |
| 6baa94d | `Code/Tests/macos_c_arm64/{package.sh,run.sh,README.txt}` | M2 运行包。 |

在 Intel 上检查了改动涉及的翻译单元。修复 1 涉及的全部七个翻译单元、`ServerGameLogic.cpp` 及四个 gameswf 翻译单元都能在 `out/build/c-arm64-client` 中面向 x86_64 编译（启用渲染器）。修复 `isfinite` 后，布局工具在 x86_64 上对全部 1,112 个翻译单元的检查失败数为 0。本工作包未对 x86_64 进行完整重新链接。

<a id="arm64-sizes"></a>

## arm64 下的大小

`tools/macos/layout_diff_arm64.py` 对编译数据库中 1,112 个互不重复的引擎、客户端、渲染器、Swiff、音频、AI 和 GameSpy 翻译单元各编译两次，分别面向 arm64 和 x86_64，并传入 `-fdump-record-layouts-simple`。工具比较两份输出共有的每个记录类型，共 290,012 个布局，比较项包括大小、对齐、字段偏移和基类偏移。排除 Python、zlib 和 Vorbis。

- **项目记录类型的差异数为 0。** BF2、RendDX9、Swiff、AI 和 GameSpy 的每个结构体及类在 arm64 和 x86_64 上都有相同的大小、对齐和偏移。因此，1,240 个大小或偏移断言中已测量的原生（LP64）分支可直接用于 arm64。没有断言需要单独增加 arm64 分支，也没有断言在 arm64 构建中触发。
- 仅 libc++ 内部有差异（22 个类型），涉及 `long double`（16 → 8 字节）、`chrono::duration<long double>` 系列、`__struct_double`、`aligned_storage<24>`（`max_align_t` 的对齐从 16 变为 8）、`std::function`（48 → 32 字节）及 `basic_string` 的字段偏移。arm64 上的 libc++ 采用另一种字符串布局，大小仍为 24 字节，内部顺序不同。项目记录类型中未嵌入任何大小发生变化的类型。源码树中没有读取字符串内部表示的代码，PR #55 已替换 vc71 容器。

<a id="static-checks-of-arm64-behavior"></a>

## arm64 行为的静态检查

| 项目 | 结果 |
| --- | --- |
| `char` 的符号性 | 两者均为有符号类型（`__CHAR_UNSIGNED__` 在 `-arch arm64` 和 `-arch x86_64` 下都未定义）。`wchar_t` 在两者上均为 4 字节的有符号类型。没有差异。 |
| `long double` | arm64 为 8 字节、53 位尾数，x86_64 为 16 字节、64 位尾数。S2.10 中使用 `long double` 的全部 9 个文件都在 `__APPLE__` 下选择 `bf2x87::Real`。剩余的 `long double` 字样出现在非 Apple 分支或 X87Compat 中。没有 `strtold`、libm 的 `*l` 调用或 `%Lf`，项目结构体中也没有 `long double`（已做布局检查）。 |
| `__BIGGEST_ALIGNMENT__` | x86_64 上为 16，arm64 上为 8。只影响上述 libc++ 中使用 `max_align_t` 的位置。两者的 malloc 均按 16 字节对齐。 |
| 浮点转无符号整数 | 新的 AST 扫描（`tools/macos/float_to_unsigned_scan.py`）在项目代码中找到 49 处显式或隐式转换为 32/64 位无符号类型的 FloatingToIntegral 转换。其中 33 处是有范围限制的量化器（25 处网络或玩家编解码器），或对非负值、有范围限制的值进行的 Metal 或效果转换（8 处）。在这些位置，两种架构遇到 NaN 也都得到 0，因此没有差异。已修复脚本可触及且未限制范围的 8 处（4272ca6）。保留原样的 8 处为 `DestroyableObjectNetworkable.cpp:168`（生命值加残骸最大生命值，除非破坏装甲不变量，否则非负）、`SupplyDepot.cpp:241`（弹药量 ≥ 0，-1 已提前处理）、`ServerGameLogic.cpp:459/516/750` 和 `GameClient.cpp:1723` 中由设置控制的延时、`EndOfRoundInfo.cpp:244` 及 `CocoaHost.mm:27`。 |
| 浮点转有符号整数时越界 | 未逐处扫描。x86_64 得到 INT_MIN，arm64 饱和到边界值，遇到 NaN 得到 0。S2.10 的 41 个文件清单中，x87 转换已通过 `bf2x87::integer` 执行。其余对范围内数值直接转为 `int` 的操作结果相同。若发现相应位置，可将扫描器改为针对有符号类型。（原版 MSVC `_ftol2` 通过 64 位回绕，因此 x86_64 在这里也已与原版不同。此差异并非 arm64 特有。） |
| 非对齐访问 | BitStream 按字节操作并精确读取缓冲区（S2.10 线程工作）。ZIP 读取器是 minizip 的 `unzip.c`，通过 `unzlocal_getByte` 逐字节读取。`SWConnection` 使用 `memcpy`。网格和地形构建器（`StaticMeshMaterial`、`SkinnedMesh`、`QuadPatch`、`BundledMeshTemplate`、`LightmapGeneration`）对自身顶点和统计缓冲区做类型转换。ARMv8 允许对 Normal 内存进行普通的非对齐加载和存储，Metal 的共享或写合并缓冲区都属于 Normal 内存。只有独占或原子访问会发生异常。S2.10 已表明，原子操作的目标均不与紧凑布局数据或文件数据共用地址。无需修复。 |
| 内存顺序 | 已检查引擎的所有线程。`Core/Thread` 通过 `pthread_create`/`pthread_join` 发布和等待线程结束。NetServer、AutoRecorder、Music/Win32System 工作线程、GameSpy 和 Python 均采用 S2.10 的原子操作。`VoipServerInternalHookThread::m_stopFlag` 在共用互斥锁保护下读写。`CheckServerAliveThread::run` 是尚无实现的边界。Metal 桥接层没有完成处理程序，使用 `waitUntilCompleted` 同步等待。Cocoa/GameController 回调和处理它们的事件循环均在主线程运行。只有引擎线程调用 OpenAL。S2.10 清单之外没有无锁队列、通过 `volatile` 标志交接数据或使用屏障内建函数的情况。没有新问题。 |
| 调用约定与 ABI | NativeVtable 适配器和 `sr_getRandomCreditsName` 通过编译器提供的 sret 调用自由函数。AAPCS64（x8）和 SysV 对成员函数和自由函数的处理方式相同，因此静态槽位分发在 arm64 上有效。运行时需通过 M2 上的 `bf2_native_vtable_check` 验证。没有强制转换为可变参数函数指针的情况。引擎代码复用 `va_list`（在 arm64 上为 `char*`）时都使用了 `va_copy`，Python 也已有 `VA_LIST_IS_ARRAY` 覆盖。 |
| CPU 探测与计时器 | `__rdtsc`/CPUID 仅位于 `_WIN32` 分支。`System.cpp` 和 `RagDollTemplate.cpp` 在 `__aarch64__` 上读取 `cntvct_el0`。`VideoOptions` 使用 sysctl（S2.10）。注意，Apple 芯片上不存在 `hw.cpufrequency`，因此若执行画质检测，`cpuBenchmarkSpeed` 会停在 `macos-arm-quality-calibration` 边界。 |
| 页大小 | arm64 为 16 KB。使用 mmap/mprotect 时没有硬编码 4096 页大小。dlmalloc 使用 `sysconf`。 |
| Apple GPU 上的 Metal | 当 `depth24Stencil8PixelFormatSupported` 为 false 时，深度格式回退到 `Depth32Float_Stencil8`（在 Apple GPU 上该属性始终为 false）。通过 `supportsBCTextureCompression` 检查 BC。只使用共享和私有存储，没有托管资源。 |
| 整数除零 | x86 触发异常（SIGFPE），arm64 返回 0。潜在的除零问题在 M2 上不会引起崩溃。无法静态修复。此处列出是为了避免仅凭 M2 运行正常就过度解读。 |

排查时还发现两个与 arm64 无关的问题。`NetClient::startReceiveThread` 仅在 `_WIN32` 上创建线程，因此启用线程的 POSIX 客户端连接会记录「clientReceiveThread was not created successfully」。Python 2.3.4 的 `socketmodule.c:3027` 中，`inet_ntop` 存在 `memset` 多写一个字节的溢出（`sizeof(ip) + 1`，clang 已警告）。两者均留给各自负责人处理。

<a id="a1-rebuild-at-the-rend-track-head"></a>

## A1 基于渲染开发线最新提交重新构建

渲染开发线的里程碑 A1 使用 `rend/arm64` 分支，基于 rend-track 的 3ad79c51，在 Intel Mac 上构建（macOS 15.7.7、Apple clang 17.0.0、CMake 4.4.2）。仍然没有 `macos-arm64` 预设，采用 `macos-x64` 预设并覆盖架构。

```sh
sh tools/macos/nativefx/build.sh arm64                 # -> out/build/nativefx-arm64
cmake --preset macos-x64 -B out/build/rend-arm64 -DCMAKE_OSX_ARCHITECTURES=arm64 \
  -DBF2_FX_NATIVE_DEPS=$PWD/out/build/nativefx-arm64 \
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DBUILD_TESTING=ON
cmake --build out/build/rend-arm64 --target bf2_client bf2 bf2_aidll bf2_vtable_audit \
  dice_py_check bf2_aidll_loader_check macos_gfx_forward \
  bf2_native_vtable_check bf2_meme_dispatch_check -j3
F='-UBF2_MENU_FIXTURES -DBF2_MENU_FIXTURES=\"fixtures\"'
cmake -S Code/Tests/macos_metal_device -B out/build/rend-arm64-harness -G 'Unix Makefiles' \
  -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_BUILD_TYPE=Debug -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0 \
  -DBF2_FX_NATIVE_DEPS=$PWD/out/build/nativefx-arm64 "-DCMAKE_CXX_FLAGS=$F" "-DCMAKE_OBJCXX_FLAGS=$F"
cmake --build out/build/rend-arm64-harness -j3
BF2_INTEL_REFERENCE_RUN=<an Intel gate loopback run dir> \
  bash Code/Tests/macos_c_arm64/package.sh out/build/rend-arm64 out/build/rend-arm64-harness
```

上述命令有以下注意事项。

- 只有运行包中的检查程序需要 `BUILD_TESTING=ON`。
- Metal 测试程序将当前工作树中夹具目录的绝对路径（`BF2_MENU_FIXTURES`）编译进程序，默认的 GPU 测试从该目录读取菜单 JPEG 夹具。上面的参数将这个路径替换为相对路径 `fixtures`，`package.sh` 将夹具放入 `bin/fixtures`。如果测试程序仍引用工作树路径，`package.sh` 会拒绝打包。
- 运行包不再包含 `macos_fx_runtime`。在这一提交中，只有启用 `BF2_FX_DEVELOPER_ORACLE=ON` 才有该程序，而它读取的 S2 缓存属于已退出使用的 Wine 路径。Metal 测试程序和客户端每次运行都会使用生产版原生编译器。

以下结果仅涉及编译和链接。

| 目标 | 结果 | 大小（字节） |
| --- | --- | ---: |
| `nativefx-arm64`（vkd3d-shader、vkd3d-common、MojoShader、测试程序） | 已构建，均为单架构 arm64（`lipo -info`），耗时 1 分 42 秒 | |
| `bf2_client`（启用渲染器） | 已构建 | 27,630,952 |
| `bf2` | 已构建 | 14,344,608 |
| `bf2_aidll`（`libaidll.dylib`） | 已构建。本提交包含针对 arm64 的 `BotMain.cpp` 诊断补丁，未出现 AI 代码导致的失败 | 3,943,504 |
| `libdice_py.dylib` | 已构建 | 1,794,336 |
| `bf2_vtable_audit` | **0 个失败**。插件接口与实现共 135 对，AI 行为检查器检查 256 个类，0 个不匹配 | |
| `dice_py_check`、`bf2_aidll_loader_check`、`bf2_native_vtable_check`、`bf2_meme_dispatch_check`、`macos_gfx_forward`、`macos_metal_device` | 均已构建为 arm64 | |

在 Intel 主机上，arm64 审查覆盖下列内容。

- `tools/macos/vtable_audit.py` 使用 arm64 目标自身的标志编译所有静态插件探针，比较 clang 计算的 135 对接口与实现的槽位映射。
- `ai_behaviour_vtables.py` 对照 `libaidll.so` 的 ELF 清单检查 AI 行为类。

两者均为静态检查，能证明 arm64 编译器分配了相同的槽位。运行时能否正确分发调用仍需单独验证。`bf2_native_vtable_check` 和 `bf2_meme_dispatch_check` 无法在此处执行。检查程序会输出它们「run in the M2 bundle」，这是 `run.sh checks` 的第一步。

链接警告均为 r3 已知的问题。静态插件的预链接目标文件标记为 macOS 15.0，而链接目标为 11.0，且 `libbf2_fx_runtime.a` 出现两次。所有镜像均为 `minos 11.0`（SDK 26.2）。编译器警告也是已有类别（`-Wundefined-bool-conversion`、`-Wdeprecated-register` 等），没有 arm64 文件新增的警告。

构建过程中，另一会话发起的 Homebrew 升级移除了 `/usr/local/bin/cmake`。使用同一版本 CMake 4.4.2 的私有副本（`out/tools/cmake-4.4.2`）重新生成构建文件并完成构建。产物不依赖该副本。

<a id="m2-bundle"></a>

## M2 运行包

`package.sh` 写入目录 `out/arm64-bundle/openbf2-arm64/` 和旁边的归档文件 `out/arm64-bundle/openbf2-arm64-<hash>.tgz`。Git 忽略两者，二者均不包含游戏资源。运行包根目录代替仓库根目录，因此可直接在包内运行原有回环测试程序。

| 路径 | 内容 |
| --- | --- |
| `out/build/arm64/bin_macos/` | `bf2_client`、`bf2`、`libaidll.dylib`、`libdice_py.dylib`（符合 `loopback.py --build arm64` 预期的布局） |
| `tools/macos/loopback/` | `loopback.py`、`client.sb`、`server.sb`、`server.tcl`、`scripts/*.txt`。仅改动 `loopback.py` 中的一行（见下文），其余原样复制 |
| `bin/` | `dice_py_check`、`bf2_aidll_loader_check`、`bf2_native_vtable_check`、`bf2_meme_dispatch_check`、`macos_gfx_forward`、`macos_metal_device` 和对应的 `fixtures/`，另有两个 dylib 的副本 |
| `check-lib/` | 供 `dice_py_check` 使用的 `copy_reg.py` 和 `types.py` |
| `reference/` | Intel 验收运行触发的未实现边界集合、客户端结果及输入脚本行数，另有 `loopback.py.diff` 和包含构建主机路径字符串的镜像清单（调试信息和 `__FILE__`） |
| `run.sh`、`README.txt`、`artifacts.txt`、`MANIFEST.sha256` | 运行脚本、简短说明、各镜像的架构、SHA-256、非系统依赖及运行时搜索路径，以及每个文件的哈希值 |

对测试程序副本的唯一改动涉及运行锁。原版 `loopback.py` 从 `~/Library/Caches/OpenBF2-loopback/`（或 `BF2_LOOPBACK_LOCK`）获取整机共用的运行锁。副本改用运行包内的 `out/run/loopback.lock`，若设置了 `BF2_LOOPBACK_LOCK` 则使用其指定的位置。如果原来那行发生变化，`package.sh` 会拒绝打包。端口（16890、29911，禁止 16567）、沙箱配置、设置和脚本均不变。

`package.sh` 负责检查运行包，遇到下列任一情况会失败。

- 任一 Mach-O 文件不是 arm64 架构。
- 依赖项或运行时搜索路径指向 `@rpath`、`@loader_path`、`@executable_path`、`/usr/lib` 或 `/System/Library` 之外的位置。
- 文件在执行 `codesign --force --sign -` 后仍没有有效签名。

`run.sh [--content DIR] MODE [MINUTES] [-- loopback options]` 支持以下模式。

| 模式 | 操作 |
| --- | --- |
| `preflight` | 每种模式均先执行此步骤。拒绝非 arm64 主机和通过 Rosetta 运行的 shell。清除包内的 `com.apple.quarantine`，检查 `MANIFEST.sha256`，再用 `file` 和 `codesign -v` 检查每个镜像。若签名检查失败，重新进行临时签名。查找 Python 3.7 或更高版本（依次检查 `BF2_PYTHON`、包内的 `python/`、Command Line Tools 的 `/usr/bin/python3`、Homebrew 或 python.org），并查找 `expect`、`sandbox-exec`、`lsof`。检查资源文件夹，若位于不同卷则发出警告，因为此时克隆会变成完整复制。 |
| `checks` | 沿用旧运行包的检查，移除 `macos_fx_runtime` 并增加 `bf2_meme_dispatch_check`。每项均有时间限制和预期退出码。三个 Metal 未实现边界模式必须以 134 退出。 |
| `gate` | 按 `tools/tracks/rend_gate.sh` 的方式执行 `infantry-range`、`render-view-dalian`、`render-view-ocs`（`--scenario`），再运行 map2 重新加载测试。每次运行记录未实现边界触发次数、崩溃报告、脚本完成标志和与 `reference/baselines/` 对照的视图表，并为每个视图生成对比 PNG。超过 Intel 阈值只作提示。 |
| `smoke` | 在大连合作模式下执行该开发线的验收命令 `loopback.py --build arm64 --ai --bots 16 --ai-spawn-only --input-script play-combat --client-seconds 200`。通过（PASS）条件为 200 秒时客户端仍在运行、服务器正常退出、没有崩溃报告，且没有出现 Intel 验收时未触发的 `[FRONTIER]`。 |
| `smoke-ai` | 与上项相同，但每个逻辑帧均运行完整的机器人 AI，以测试负载下的 arm64 AI 镜像。机器人会移动，因此脚本瞄准可能落空。 |
| `play [MIN]` | 使用 `--ai --bots 16`，无输入脚本，指定 `--client-seconds MIN*60+300`。约每分钟保存一次呈现画面的 PNG（最多 20 张），每秒记录一次 `BF2_PLAY_TRACE` 的 `[PLAY]` 日志行。 |
| `collect` | 将 `results.txt`、`results/` 和 `out/loopback/run-*` 下的每次运行打包为 `results.tgz`。每次运行收集顶层日志和结果、崩溃报告、`present/` 和 `client-home/`，以及游戏在该次运行开始后写入资源克隆目录且小于 20 MB 的所有文件。每种模式最后都执行 `collect`。 |
| `all` | `checks`, `smoke`, `smoke-ai`. |

每次运行的摘要（`results/<mode>.summary.txt`，也追加到 `results.txt` 中）包含以下内容。

- 客户端和服务器结果。
- 与 Intel 运行记录对照的输入脚本行数。
- 触发的未实现边界，Intel 验收时未触发过的标为 `NEW`。
- 每份崩溃报告中触发崩溃的线程。
- 客户端和服务器日志中命中关注列表的行（`ExtendedFloat`、`bf2x87`、`SIGFPE`、`pure virtual`、`vtable`、`EXC_BAD`/`EXC_ARITH`）。

若通过 Ctrl-C 中断测试程序，`run.sh` 会按测试程序自身的方式停止服务器，并照常写出摘要和 `results.tgz`。

`package.sh` 还会打包 `tools/macos/loopback/{scenarios,pose,compare_views.py}` 和 Intel 基线（`BF2_BASELINES`，默认为 `<repo>/out/baselines`，放入 `reference/baselines/`）。在 Intel 上预演时，`BF2_BUNDLE_ARCH=x86_64 BF2_BUNDLE_SKIP_CHECKS=1 package.sh X86_64_BUILD - DEST` 会将 x86_64 构建放入 `out/build/x86_64`（记录在 `build-tag.txt` 中，由 `run.sh` 传给 `--build`），不包含检查工具。

`BF2_BUNDLE_DRYRUN=1` 只打印测试命令，不执行它们。`BF2_BUNDLE_REHEARSAL=1`（`[TEMP]`，仅供 Intel 预演）在架构错误或清单不匹配时报告问题并继续运行。

以下项目已在 Intel Mac 上验证（没有执行 arm64 代码）。

- **运行包与归档。** `out/arm64-bundle/openbf2-arm64-3ad79c51.tgz` 为 17 MB（解包后 59 MB）。全新解压后通过 `shasum -c MANIFEST.sha256`。
- **架构。** `lipo -archs` 对全部 12 个 Mach-O 文件都报告 `arm64`。
- **签名。** 所有文件均通过 `codesign -v`，且全部为临时签名。
- **依赖项。** `otool -L` 仅列出 `@rpath/libdice_py.dylib`、`@rpath/libaidll.dylib`（dylib 的 ID）以及 `/usr/lib` 和 `/System/Library`，运行时搜索路径为 `@loader_path`。没有指向构建树或 Homebrew 的路径。12 个镜像中仅有调试信息和 `__FILE__` 字符串包含这台 Mac 上的源码路径（`reference/build-path-strings.txt`）。重新构建夹具后，不再残留构建机上的运行时文件路径。
- **最低系统版本。** 所有镜像均为 `minos 11.0`。
- **脚本语法。** `bash -n` 对 `run.sh` 和 `package.sh` 的检查均通过，`run.sh` 可在 `/bin/bash` 3.2 下运行。
- **预检。** 两个有意设置 `com.apple.quarantine` 属性的文件均已清除该属性。脚本重新签名未签名的镜像并报告，资源文件夹不存在时拒绝运行并列出尝试的路径。
- **空运行。** `BF2_BUNDLE_DRYRUN=1` 打印 `smoke`、`smoke-ai` 和 `play` 对应的准确测试命令，包括在 `--` 之后提供的额外选项。
- **在 Intel 上运行 `checks`。** 使用 arm64 二进制文件时，每一步都发起了执行，均按预期因「Bad CPU type」记为 FAIL，并收录到 `results.tgz`。
- **完整预演。** 在临时副本中，用当前提交（`rend-track`）的 x86_64 构建替换四个游戏镜像，通过 `BF2_LOOPBACK_LOCK` 使用整机共享锁。在包内用 `BF2_BUNDLE_REHEARSAL=1 ./run.sh smoke -- --client-seconds 90` 运行真实测试程序。服务器在 7.9 秒时进入对局状态。客户端加入、出生并运行脚本至 90 秒上限，产生 19 行报告和 17 张 PNG，场上有 16 个机器人（`players t1 8/8 t2 9/9`）。服务器正常退出（`EXIT ... 0 0`），未写入崩溃报告。
  - 此次运行触及了与 Intel 验收相同的三个未实现边界（SwiffRender 字体 ×2和 `ModuleGeomMisc::init`），没有触发 Intel 运行时未触及的其他边界。结论为 PASS。
  - `results.tgz` 大小为 12 MB，包含日志、PNG 和档案，不含由游戏资源生成的着色器缓存或 `.pyc` 文件。

<a id="owner-instructions-m2-milestone-a2"></a>

## 项目所有者操作说明（M2，里程碑 A2）

开始前请确认以下条件。

- M2 需要已登录的桌面会话和「终端」，游戏所在卷上还需约 2 GB 可用空间。每次运行都会克隆游戏文件夹，克隆占用空间很少。
- 测试程序需要 Python 3.7 或更高版本。使用 `BF2_BUNDLE_PYTHON`（package.sh）制作的运行包在 `python/` 中自带便携版 CPython（python-build-standalone），无需 Xcode 或 Command Line Tools。macOS 自带的 `/usr/bin/python3` 只是提示下载工具的占位程序。若包内没有 `python/`，请安装 Command Line Tools（`xcode-select --install`），或将 `BF2_PYTHON` 指向其他 `python3`。只运行检查项时无需 Python。
- 运行期间，M2 上不能有其他程序使用 UDP 端口 16890 或 29911。测试程序最多等待 10 分钟，之后拒绝启动。从不使用端口 16567。
- 若 macOS 询问是否允许 `bf2` 接收入站网络连接，两种选择都可以。运行时仅使用回环网络。

操作步骤如下。

1. 将 `openbf2-arm64-<hash>.tgz` 复制到 M2（通过隔空投送、U 盘或 `scp`）。
2. 解压到与游戏相同的卷，放在游戏文件夹及 Desktop/Documents/Downloads 之外。
   ```sh
   mkdir -p ~/OpenBF2-m2 && tar -xzf ~/Downloads/openbf2-arm64-*.tgz -C ~/OpenBF2-m2
   xattr -dr com.apple.quarantine ~/OpenBF2-m2/openbf2-arm64
   cd ~/OpenBF2-m2/openbf2-arm64
   ```
   如只需快捷运行渲染器验收（与 Intel 验收机上的 `tools/tracks/rend_gate.sh` 执行相同的标准测试），解包后执行下列命令。缺少 `python/` 的运行包还需安装 Command Line Tools，见上文。
   ```sh
   /usr/bin/arch -arm64 /bin/bash ./run.sh --content "<Battlefield 2 folder>" gate
   ```
   然后通过隔空投送将运行包目录中的 `results.tgz` 传回。运行期间不要操作鼠标或键盘（约 15 分钟，四个游戏窗口会依次打开）。`gate` 通过 `loopback.py --scenario` 运行 `infantry-range`、`render-view-dalian` 和 `render-view-ocs`，然后执行 map2 重载测试（从 Dalian 开始，第 120 秒执行 `admin.runNextLevel` 切换到 operation_clean_sweep，总时长 300 秒）。`results.txt` 中每次运行的条目均给出 `[FRONTIER]` 行数、崩溃报告及场景脚本是否完成。两个 render-view 场景还会对照 `reference/baselines/<scenario>/` 中的 Intel 参考视图，列出逐视图比较表（`compare_views.py --all-pngs`）。参考视图是 `out/baselines` 中已验收的 Intel 截图（`package.sh` 也能从 `BF2_BASELINES` 取得其他文件夹）。M2 使用不同的 GPU，某视图超出 Intel 阈值时只作提示，不会导致验收失败。只有触发未实现边界、出现崩溃报告或脚本未完成时，才给出 `CHECK` 结论。每个视图都会在 `results/compare/<scenario>/` 下生成并排对照和热图 PNG。`results.tgz` 包含 `results.txt`、这些 PNG、每次运行的视图截图（`present/`）、客户端和服务器日志及崩溃报告，不含游戏资源。
3. 执行预检，约需几秒。
   ```sh
   /usr/bin/arch -arm64 /bin/bash ./run.sh preflight
   ```
   必须输出 `preflight OK` 及找到的资源文件夹。如果游戏不在 `~/Applications/Battlefield 2.app/Contents/drive_c/Battlefield 2`，在本条及后续每条命令中加上 `--content '/path/to/Battlefield 2'`。该文件夹应包含 `mods/`、`python/` 和 `pylib-2.3.4.zip`。若拒绝运行，程序会明确列出缺失项。
4. 运行检查及两次脚本测试，约需 15 分钟。首次运行会编译所有效果。
   ```sh
   /usr/bin/arch -arm64 /bin/bash ./run.sh all
   ```
   脚本运行期间不要操作鼠标或键盘。游戏会打开一个 800x600 窗口，自动加入、出生、瞄准、开火、死亡并重生。每一步都会输出 `== PASS` 或 `== FAIL`，每次运行都会打印摘要。
   - 如果 `native_vtable_check` 或 `meme_dispatch_check` 失败，即视为发现虚表问题。请就此停止并回传 `results.tgz`。
5. 按下方清单手动游玩约 10 分钟。
   ```sh
   /usr/bin/arch -arm64 /bin/bash ./run.sh play 10
   ```
   服务器加载完 Dalian 后窗口就会打开。遇到异常请记下当时的实际钟表时间。结束时使用 Esc > Quit，或等时间耗尽。运行期间不要关闭「终端」。
6. 传回 `~/OpenBF2-m2/openbf2-arm64/results.tgz` 及你的记录。每种模式都会将截至当时收集到的全部内容重新写入该文件。

使用 `play` 模式时按下列清单手动检查。

1. 从出现窗口到出生界面花了多长时间？加载画面和菜单显示是否正常？
2. 分别使用两种装备包出生。步行、冲刺、蹲伏、卧倒、跳跃并用鼠标环顾四周。移动是否流畅？是否有输入延迟或按键卡住？
3. 开火、装填并切换武器。投掷手榴弹，观察游戏中的爆炸表现（粒子、物理和声音）。
4. 击杀一个机器人，也让自己被击杀。换一个出生点重生。
5. 在基地附近选择一辆载具（吉普车、装甲运兵车或坦克），驾驶、使用炮塔并下车。如果附近有直升机，也试着驾驶。
6. 打开计分板（Tab）、通讯轮盘（Q）和游戏内菜单（Esc），发送一条聊天消息。
7. 检查 HUD 中的弹药、生命值、增援票数、小地图和击杀消息。记录任何为 0、负数或明显有误的值。
8. 观察远处与地面的地形、阴影、水面和纹理，指出与 Intel Mac 的所有差异。
   - 近地面过暗是已知问题（B3），请记录，但不要当作新问题上报。
9. 检查武器、载具和语音的声音，以及 3D 方向感。
10. 观察复杂场景的帧率。最初几分钟因编译效果产生的卡顿属预期现象，之后的卡顿则不正常。
11. 通过 Esc > Quit 退出，检查游戏是否正常关闭。

在 arm64 上重点关注以下问题。

- **x87 和 `ExtendedFloat`。** 在 Intel 上，`bf2x87::Real` 是硬件支持的 `long double`（64 位尾数）。在 arm64 上，它是软件实现的 `ExtendedFloat`。下列现象可能表明存在问题。
  - 崩溃调用栈中有 `bf2x87` 或 `ExtendedFloat` 栈帧。
  - 物理表现与 Intel 不同（弹道下坠、载具操控或布娃娃效果）。
  - 计时器或 HUD 数字出现漂移或数值错误。
- **虚表检查。** `bf2_native_vtable_check` 和 `bf2_meme_dispatch_check` 将首次在 arm64 上运行（Intel 主机只运行静态审查）。这些检查失败，或菜单和 HUD 中的虚函数调用崩溃（接近较小地址的 `EXC_BAD_ACCESS`、`pure virtual method called`），都属于 ABI 问题。
- **除零。** 整数除零在 x86 上触发异常（SIGFPE、`EXC_ARITH`），在 arm64 上返回 0。如果同一会话在 Intel Mac 上因 `EXC_ARITH` 崩溃，在 M2 上却能运行，应记录为问题，不能判为通过。只有 M2 上出现的零值（百分比、进度条、增援票数）也应记录。
- **浮点转无符号整数。** arm64 将负数饱和到 0，x86 则发生回绕。脚本可以触及的八处位置均使用 `bf2x87::lowUInt32`。若颜色或计数器只在 M2 上读出 0，则说明扫描可能漏掉了某处（见上表）。
- 摘要中标为 `NEW` 的任何项目、任何崩溃报告，以及检查结果中的任意 `FAIL`。

<a id="questions-for-the-owner"></a>

## 待项目所有者确认的问题

- M2 上的《战地 2》1.50 资源存在哪里？默认假设使用与 Intel Mac 相同的 Wine 封装路径 `~/Applications/Battlefield 2.app/Contents/drive_c/Battlefield 2`。资源必须与运行包位于同一卷，才能使用克隆。
- 两台 Mac 之间采用哪种方式传输文件，是隔空投送、共享文件夹、`scp` 还是 U 盘？运行包为 17 MB（解包后 59 MB），`results.tgz` 约为 10 至 30 MB，主要是截图。
- 测试程序需要 Python 3.7 或更高版本，当前运行包已自带（`python/`），无需安装 Command Line Tools。

<a id="open-items"></a>

## 待办事项

- 尚未在 M2 上运行。上文所有 arm64 结论均仅涉及编译、链接或静态检查。A1 运行包已准备好，供项目所有者执行 A2（操作说明见上文）。
- `run.sh` 的关注列表采用文本过滤，可在日志中找出指定症状。仍需阅读摘要和崩溃调用栈。
- 本分支未完整重新链接 x86_64（仅为 x86_64 编译了涉及改动的翻译单元）。协调者在合并检查时应重新构建 x86_64 版 `bf2_client` 和 `bf2`。
- 尚未清点浮点转有符号整数时越界的位置（见上表）。
- 本次未检查 MSVC x86/x64 和 Linux。改动均位于 `__APPLE__` 内、macOS 或交叉构建的 CMake 分支内，或受 `_WIN32 && !_M_IX86` 保护的头文件包含处（MSVC 上结果相同）。
