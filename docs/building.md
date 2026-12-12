<a id="building-the-engine-and-tools"></a>

# 构建引擎和工具

除非步骤另有说明，所有命令都在仓库根目录下执行。仓库中的[预设](../CMakePresets.json)
会选择 Ninja（macOS 使用 Unix Makefiles）和构建配置。Windows 预设要求先初始化 Visual Studio 开发环境，
不会自动把 x64 编译器切换到 x86 模式。在 IDE 中，请选择架构匹配的 Visual Studio 工具链。

<a id="incremental-builds"></a>

## 复用构建缓存

同一工作区最多保留一套构建缓存。首次配置默认用 `out/build/current`，下文示例中的构建目录按实际目录替换。缓存可用时，在原目录执行 `cmake --build <构建目录> --target <目标>`。没有可用缓存时，完整构建所需目标。切换不兼容的配置时替换旧缓存，保留已有运行文件和资源。Windows 客户端目标仍会按下文说明重建插件。

1. 核对 `CMakeCache.txt` 中的源码根目录、工具链、架构和配置，确认目标来自当前工作树。不要把源码快照的构建目录用于当前工作树。
2. 使用 MSVC 和 Ninja 时，在相同的开发者环境和代码页下配置、编译。用 `ninja -C <构建目录> -t deps` 检查已编译的引擎对象。强制包含的 `Core/BuildConfig.h` 应出现在依赖中。即使显示 `VALID`，这类对象的依赖数为零也说明缓存不可用。
3. 修改共享头文件后，先用 `ninja -C <构建目录> -n <目标>` 检查重编范围。若预演只列出重新配置步骤，先完成配置再检查。若依赖缺失，检查 `CMakeFiles/rules.ninja` 中的 `msvc_deps_prefix` 是否与编译器 `/showIncludes` 的输出一致。消除差异后重新生成受影响的对象和依赖记录，再验证新缓存。

<a id="targets-and-outputs"></a>

## 构建目标和输出

每次推送或提交拉取请求时，GitHub Actions 都会构建项目支持的 Windows、Linux 和 macOS 程序及动态库。
发布版本时会附上 `openbf2-windows-setup.exe`、`openbf2-windows.zip`、`openbf2-linux.zip`、
`openbf2-linux-x86_64-client.tar.gz` 和 `openbf2-macos.dmg`。
各平台的构建组合、归档内容、检查项和当前运行限制见 [CI 和发布包](ci-releases.md)。

下表中的路径都相对于选定的 CMake 构建目录。

| 预设 | 目标 | 输出 | 链接要求 |
| --- | --- | --- | --- |
| `msvc-x86` | `bf2_recovered` | 引擎静态库 | 仅检查编译 |
| `msvc-x86` | `bf2_w32ded` | `bin/bf2_w32ded.exe` | 严格链接 |
| `msvc-x64` | `bf2_w64ded` | `bin_w64ded/bf2_w64ded.exe` | 严格链接 |
| `linux-x64` | `bf2` | `bin_linux/bf2` | 严格链接 |
| `macos-x64` | `bf2` | `bin_macos/bf2` | 严格链接 |
| `macos-universal` | `bf2_client`、`bf2`、`bf2_aidll`、`dice_py`、`dice_py_check`、`bf2_aidll_loader_check` | `bin_macos/` | 严格链接，包含 arm64 和 x86_64 两个架构，渲染器需要原生特效库 |
| `linux-x64` / `macos-x64` | `bf2_aidll` | `bin_linux/libaidll.so` / `bin_macos/libaidll.dylib` | 严格链接，原生 AI 动态库 |
| `macos-x64` | `bf2_client` | `bin_macos/bf2_client` | 严格链接，不包含渲染器，无渲染器启动可进入主循环（S2.12） |
| `msvc-x86` | `bf2_client` | `bin_client/BF2.exe` | 严格链接 |
| `msvc-x86` | `bf2_editor` | `bin_editor/BF2Editor.exe` | 严格链接，语音依赖修复待虚拟机验证 |
| `msvc-x64` | `bf2_client` | `bin_client/BF2.exe` | 严格链接 |
| `msvc-x64` | `bf2_aidll` | `bin_client/aidll.dll`，同时复制到 `bin_w64ded/` | 严格链接，原生 AI 动态库，待 MSVC 验证 |
| `msvc-x64` | `bf2_editor` | `bin_editor/BF2Editor.exe` | 严格链接，语音依赖修复待虚拟机验证 |

Windows 发布包 `openbf2-windows.zip` 包含两个架构的 Windows 客户端（`x64\`、`x86\`）、
x86 专用服务器（`server\`）和 x86 编辑器（`editor\`）。后续计划提供 x64 编辑器包。

x86 预设使用 `Reconstruction` 配置和 `BUILD_TESTING=ON`。Windows x64 使用 `Release`，
Linux 使用 `RelWithDebInfo`，这两种配置均默认为 `BUILD_TESTING=OFF`。
Windows x86 和 x64 的客户端、编辑器均须显式指定构建目标，并需要
[2005 年 4 月版 DirectX SDK](#directx-sdk)。在 x86 配置下，可选目标 `bf2_aidll`
通过诊断链接生成 `bin/AIDLL_w32ded.dll`。
在 Windows x64 上，`bf2_client` 和 `bf2_w64ded` 都依赖严格链接的原生 `bf2_aidll`，
服务器构建时会将同一份 `aidll.dll` 复制到可执行文件旁。
这是[议题 #11](https://github.com/kr4uzi/OpenBF2/issues/11) 中确定的设计 `[CHOSEN, not recovered]`。

在 POSIX 上，构建 `bf2` 时也会使用同一套原生头文件和工具链构建 `bf2_aidll`。
请把生成的动态库放在可执行文件旁，严禁使用原版 32 位 `libaidll.so`。
AI 中仍有明确标记的未实现处，调用时会中止进程。可选目标 `bf2_aidll_loader_check`
只检查动态加载和导出符号查找，不初始化 AI，也不启动服务器。

严格链接通过后，该程序或动态库的符号均已解析，运行行为仍需验证。
`/FORCE` 链接可能生成含未解析调用的可执行文件，只能用作诊断。报告运行结果时请列出实际执行的路径。

<a id="windows-prerequisites"></a>

## Windows 环境准备

- 安装 MSVC C++ 工具和 Windows SDK，按需选择 x86 和 x64 组件。
- 客户端、编辑器及其渲染插件需要 2005 年 4 月版 DirectX SDK，详见 [DirectX SDK](#directx-sdk)。专用服务器无需安装。
- 将 CMake 3.21 或更高版本和 Ninja 加入 `PATH`。
- 自备已安装的 Battlefield 2 1.50，提供运行资源和参考二进制文件。编译静态库或运行不依赖引擎的检查时无需游戏资源。

C++ 代码使用 C++14 和 MSVC 宽松模式。项目将仓库内的 Python 2.3.4 源码构建为 `dice_py`，
无法用系统安装的 Python 替代。

批处理脚本通过 `Code\Build\vsdevcmd.cmd` 进入 MSVC 环境。脚本先从环境变量 `BF2_VSDEVCMD`
读取 `VsDevCmd.bat` 的完整路径。若未设置该变量，则通过 `vswhere` 自动查找带 x86/x64 VC 工具的安装。
每台机器只需设置一次 `BF2_VSDEVCMD`，无需修改脚本。两种方式都无法定位时，脚本会报错并停止。
CMake 编译使用当前终端中已启用的工具链。

<a id="windows-x86"></a>

## Windows x86

打开 x86 Visual Studio 开发者终端，先构建静态库并运行专项检查。

```powershell
cmake --preset msvc-x86 -B out/build/local-x86
cmake --build out/build/local-x86 --target bf2_recovered bf2_run_checks
```

构建专用服务器可执行文件时，先构建并检查对应架构的 Python 运行库，再重新配置项目，让 CMake
找到 DLL 并添加复制规则。

```powershell
cmd /c Code\Build\python\build_python.cmd x86
cmake --preset msvc-x86 -B out/build/local-x86 -DBF2_GAME_DIR="D:/Games/Battlefield 2"
cmake --build out/build/local-x86 --target bf2_w32ded
```

把示例中的游戏路径替换为实际安装目录。Python 默认输出
`Code/BF2/External/python-embedded/OBJ/python/release/dice_py.lib` 和 `dice_py.dll`。
CMake 会将 DLL 复制到可执行文件旁。

<a id="windows-x64"></a>

## Windows x64

另开一个 **x64** Visual Studio 开发者终端，并使用独立的构建目录。

```powershell
cmd /c Code\Build\python\build_python.cmd x64
cmake --preset msvc-x64 -B out/build/local-x64 -DBF2_GAME_DIR="D:/Games/Battlefield 2"
cmake --build out/build/local-x64 --target bf2_w64ded
```

x64 版 Python 的导入库和 DLL 默认输出到 `Code/BF2/External/python-embedded/OBJ/python/x64/release/`。
切勿复用 x86 的导入库或 DLL。此目标是原生专用服务器移植版，其对象布局不能用于验证原版 x86 的字段偏移。
相同配置也可构建原生 x64 客户端和编辑器，详见[客户端和插件](#client-and-plugins)。

如需单独指定 Python 构建目录，在调用 `build_python.cmd` 前设置 `BF2_PYTHON_OUT`，
随后配置 CMake 时传入 `-DBF2_DICE_PY_LIB=<output>/dice_py.lib` 和
`-DBF2_DICE_PY_DLL=<output>/dice_py.dll`。每种架构使用独立的绝对输出路径，
构建后清除该环境变量。脚本未收到架构参数时默认使用 x86，并会运行解释器检查。

<a id="linux-and-wsl"></a>

## Linux 和 WSL

原生 SDL3/DXVK 客户端及其专项检查见[原生 Linux Vulkan 客户端](linux-vulkan-client.md)。
发布构建和安装程序集成见 [Linux 客户端发行说明](linux-client-distribution.md)。
现有本地 Bot 实机对局记录覆盖 x86-64。Linux ARM64 的完整图形功能以及议题 #36 中其他平台的验收仍待完成。

本地构建客户端必须使用应用了仓库当前补丁的原生特效库。缺少 `vkd3d-src/.bf2-patches` 记录或
补丁集不匹配都会阻止构建 `bf2_client`，专用服务器相关目标（`bf2`、`bf2_aidll`、`dice_py`）仍可构建。
保留现有库，用本地未经修改的源码在新目录构建匹配的版本。

```bash
python3 tools/linux/build-nativefx.py --vkd3d-source /path/to/vkd3d-2.1 --mojo-source /path/to/mojoshader --output out/build/nativefx-linux-current
cmake --preset linux-client -DBF2_FX_NATIVE_DEPS="$PWD/out/build/nativefx-linux-current"
```

构建脚本会应用共享补丁并写入补丁记录。其他依赖见 Linux 客户端指南。

使用 Linux x86-64，安装 CMake 3.21 或更高版本、Ninja、GCC 或 Clang，以及 ncurses 开发头文件
（Debian 下为 `libncurses-dev`）。在仓库根目录执行以下命令。

```bash
cmake --preset linux-x64 -B ~/bf2-linux-local -DBF2_GAME_DIR="/path/to/Battlefield 2"
cmake --build ~/bf2-linux-local --target bf2 dice_py_check_run
```

使用 WSL 时，将构建目录放在 Linux 文件系统内。Linux 专用预设要求 CMake 本身在 Linux 下运行。
CMake 将 `libdice_py.so` 构建在 `bf2` 旁，可执行文件通过运行时搜索路径 `$ORIGIN` 找到它。
`dice_py_check` 构建检查程序，`dice_py_check_run` 构建并运行该程序。

`BF2_LINUX_STATIC_RUNTIME` 默认为 `ON`，静态链接 libstdc++ 和 libgcc。
glibc 和其他系统依赖仍采用动态链接。若需动态链接编译器运行库，传入
`-DBF2_LINUX_STATIC_RUNTIME=OFF`。

专用服务器默认构建会排除客户端专用目标 `bf2_gamespy_voice_objects`。
启用 Linux 客户端时，该目标使用 SDL3 Voice2 后端。Windows、macOS 客户端和语音测试会显式指定各自的平台后端。

<a id="macos"></a>

## macOS

macOS 专用服务器从 Linux 版原生移植而来，使用相同的 `bf2` 源码和 `[CHOSEN, not recovered]`
64 位布局，由 AppleClang 和 libc++ 构建。此移植由项目负责人提出。
与 Linux 的差异、客户端和 Metal 各阶段的待办事项见 [macOS 移植说明](macos-port.md)。

请安装 Xcode 命令行工具（Apple clang、macOS SDK 和 `make`）以及 CMake 3.21 或更高版本。
无需完整的 Xcode 和 Ninja。SDK 已提供 ncurses、pthreads 和 `dlopen`。

macOS 配置同时定义了客户端目标，要求提供原生特效依赖（[CHOSEN, not recovered]，项目负责人于 2026-11-01 决定）。
如果已有 x86_64 原生依赖包，可在仓库根目录执行以下命令，一次完成配置并构建启用渲染器的客户端和服务器。
`NATIVEFX_DIR` 指向通过 `sh tools/macos/nativefx/build.sh` 构建的依赖包目录。

```bash
cmake --preset macos-x64 -B out/build/local-macos -DBF2_FX_NATIVE_DEPS="$NATIVEFX_DIR" && cmake --build out/build/local-macos --target bf2_client bf2 -j4
```

`BF2_FX_NATIVE_DEPS` 指定的目录应包含 `vkd3d/.libs/libvkd3d-shader.a`、
`vkd3d/.libs/libvkd3d-common.a`、`vkd3d-src/include/vkd3d_shader.h`、
`mojo/libmojoshader.a` 和 `mojo-src/mojoshader.h`。各个库必须包含所请求的全部架构，
并用仓库当前的 vkd3d/MojoShader 补丁构建。补丁变更后需重新构建本地库。
若缺少 `vkd3d-src/.bf2-patches` 记录或补丁集不匹配，`bf2_client` 将无法构建。
CMake 通过 `lipo -verify_arch` 检查三个静态库。x86_64 的默认目录是 `out/build/nativefx`，
arm64 为 `out/build/nativefx-arm64`，双架构为 `out/build/nativefx-universal`。
若依赖缺失、不兼容或已过期，配置过程会打印处理说明，`bf2_client` 构建会在客户端编译前终止。
专用服务器相关目标（`bf2`、`bf2_aidll`、`dice_py`）仍可构建。

本仓库未附带这些依赖的源码。若本地已在 `out/third_party/vkd3d`（vkd3d 2.1）和
`out/third_party/mojoshader` 提供源码，可用 `sh tools/macos/nativefx/build.sh` 离线构建依赖。
这种可选的源码构建还需要 `build-vkd3d.sh` 要求的本机 autotools/libtool、flex、bison 和 MinGW widl 工具。
脚本不会下载或安装任何软件。正式 CMake 构建直接使用原生库，不调用 Wine、D3DX 或参考结果生成工具。
为 `build.sh` 传入 `arm64` 可交叉编译，传入 `universal` 则使用 `lipo` 合并两种架构。
无参数时沿用以往的 x86_64 输出。所有架构使用相同的补丁源码，默认设置为 `MACOSX_DEPLOYMENT_TARGET=11.0`。
交叉构建使用宿主机原生生成器，不会执行 arm64 测试程序。

重建依赖时请保留现有库。使用新工作树的 `out/` 目录和上述本地源码构建，再将 `BF2_FX_NATIVE_DEPS`
指向新生成的目录。切勿为旧静态库复制或伪造补丁记录。

客户端通过 vkd3d-shader、D3D9 汇编器、特效解析器和 MojoShader 将特效编译为 MSL，
缓存在 `@HOME@/FxNative`。安装和运行均无需 Wine、Windows DLL、离线预构建或标识文件。
详见[特效处理规则](macos-port.md)。
如需启用原有的参考结果和缓存检查，请设置 `-DBF2_FX_DEVELOPER_ORACLE=ON`。
默认构建不包含这些检查，客户端也不依赖它们。

原生依赖位于默认目录时，服务器构建命令保持不变。

```bash
cmake --preset macos-x64
cmake --build out/build/macos-x64 --target bf2 dice_py_check_run -j4
```

该预设使用 Unix Makefiles 生成器、`RelWithDebInfo` 配置和 `CMAKE_OSX_SYSROOT=macosx`。
显式指定 SDK 根目录可避免引入 `/usr/local/include` 下的 Homebrew 头文件。
输出文件为 `out/build/macos-x64/bin_macos/bf2`、`libdice_py.dylib` 和 `libaidll.dylib`。
`bf2` 通过运行时搜索路径 `@loader_path` 查找动态库，因此复制时应将三个文件放在一起。
`+ai 1` 启用 AI 连接。合作模式还需要地图包含对应的 AI 图层和导航文件。

`macos-x64` 显式选择 `CMAKE_OSX_ARCHITECTURES=x86_64`，Apple 芯片机型也一样。
`[CHOSEN, not recovered]` 预设 `macos-universal` 为服务器、客户端和插件选择
`CMAKE_OSX_ARCHITECTURES="arm64;x86_64"`。
准备好上述本地源码和生成工具后，可用一条命令构建原生依赖、Metal 客户端、专用服务器和 AI 库。

```bash
sh tools/macos/nativefx/build.sh universal && cmake --preset macos-universal -B out/build/local-universal && cmake --build out/build/local-universal --target bf2_client bf2 bf2_aidll -j4
lipo -archs out/build/local-universal/bin_macos/bf2
```

Python 的 Darwin 配置按各架构的编译器选用相应的 `va_list` 处理方式，其他配置的数据宽度相同。
无需宿主机 Python 或额外软件。若只想测量 arm64 编译情况，请使用单独的目录。

```bash
sh tools/macos/nativefx/build.sh arm64 && cmake --preset macos-x64 -B out/build/local-arm64 -DCMAKE_OSX_ARCHITECTURES=arm64 && cmake --build out/build/local-arm64 --target bf2_client bf2 bf2_aidll -j4
```

交叉编译和链接 arm64 版本后，还需在原生设备上验证运行行为。
项目负责人在 M2 上使用的程序包、离线沙箱、端口 16890 和仍阻碍客户端运行的问题见
[阶段 1a](macos-port.md#stage-1a-universal-build-and-m2-validation)。
上述构建命令不会启动客户端或服务器。Intel 主机会编译 arm64 虚表检查程序，实际执行检查留给 M2。
通用版的可执行程序检查使用宿主机对应的架构。

`bf2_client` 是 macOS 客户端目标（[CHOSEN, not recovered]，S2.0 包）。
渲染器（Metal）、影片和音频插件均为静态库，始终链接进可执行文件，没有单独的构建开关。
构建 `bf2_client` 需要前述原生特效依赖（`BF2_FX_NATIVE_DEPS`），缺失时此目标会停止构建并给出说明。
服务器目标（`bf2`、`bf2_aidll`）仍可正常配置和构建。

与 Linux 一样，服务器应在游戏资源根目录启动。`+config` 和 `+mapList` 务必使用**相对于资源根目录的路径**。
在 macOS 冒烟运行中，使用绝对 `+config` 路径导致服务器忽略配置文件，按默认设置启动，端口也回到了 16567。
无终端连接时使用 `+noStatusMonitor 1`。ncurses 状态监视器是唯一的控制台输入渠道，
因此要用 `quit` 正常退出，必须连接终端。服务器没有安装信号处理器，发送 `SIGTERM` 会跳过关机流程直接结束进程。

<a id="macos-client-options-that-are-not-retail"></a>

### macOS 客户端新增选项

下列选项是移植时新增的功能 `[CHOSEN, not recovered]`。除表中另有说明外，仅适用于 macOS 客户端。

| 选项 | 作用 |
|---|---|
| `+tutorialMessages 0` / `+tutorialMessages 1` | 在本次会话中隐藏或显示教学提示（默认显示），不改动个人档案设置。其他值会打印 `+tutorialMessages: expected 0 or 1` 并退出。适用于所有平台的客户端。选项 ID 为 78，替代原先的 `+help 0/1` 覆盖设置。`+help` 和 `+?` 恢复原版行为，始终打印用法。 |
| `+warmupLevel <level>` | 跳过菜单，在本地为 `<level>` 开房，登录 `+playerName` 指定的档案（未指定则使用默认用户）以应用视频设置，构建关卡加载过程中的全部着色器。随后通过 JOIN GAME 按钮本身的动作（`dice.bf2.Logic.readyToPlay`）进入游戏，让首个世界帧也构建所需特效，等后台特效构建结束后退出。无论 `+fullscreen` 如何设置都以窗口模式运行，因为全屏客户端在其他应用背后启动时会失去激活状态，主循环将停止绘制菜单和世界。若未登录档案，JOIN GAME 后加载的菜单会要求登出（renderMenu 类型 13），导致本地对局结束。预热时会丢弃结束对局的菜单事件（8、13、14、17），并打印 `warmup: menu event N dropped`。N 或 M 发生变化时，每秒最多打印一次 `warmup: effects N/M`，加载关卡时也会打印。选项 ID 为 74（截至 73 的 ID 属于原版）。安装助手针对每套着色器运行一次即可填充原生特效缓存。标准输出依次包含 `warmup: start`、`warmup: profile`、`warmup: effects N/M`、`warmup: level loaded`、`warmup: player joined`、`warmup: join game`、`warmup: world frame`、`warmup: done ...`。退出码 0 表示完成，2 表示启动失败，3 表示超时（`BF2_WARMUP_TIMEOUT`，默认 3600 秒），4 表示完成但存在原生构建失败。检查脚本为 `tools/macos/rendergate/warmup.sh`。 |

<a id="client-and-plugins"></a>

## 客户端和插件

原版 BF2 会自动调整游戏内 HUD 以适应显示器。自定义模组使用各自的布局。
署名、渲染器行为和验证方法见[宽屏 HUD](widescreen-hud.md)。

收到尾部截断、有效载荷为空或编解码帧不完整的 VoIP 数据包时，客户端会在播放或通知发送方前拒绝该包。
此项加固是有意引入的修改（`[CHOSEN, not recovered]`，[议题 #26](https://github.com/kr4uzi/OpenBF2/issues/26)）。
合法的传输格式、发送方处理和静音行为保持不变。macOS 的 `bf2_voip_client_check` 目标使用合成音频和模拟游戏对象，
检查异常长度、有效帧和 UDP 回环。真实端到端语音与游戏对局仍需单独验证。

使用上文的 x86 或 x64 配置及与之匹配的 Python 运行库。

```powershell
cmake --build out/build/local-x86 --target bf2_client
cmake --build out/build/local-x86 --target bf2_client_linkcheck
```

x64 配置使用相同的目标（`out/build/local-x64`）。架构差异见[原生 x64 客户端](#native-x64-client)。

`bf2_client` 会重新构建 `RendDX9.dll`、`SwiffPlayer.dll`、`BF2Audio.dll`
和 `TextureAtlasBuilder.dll`，将其复制到 `BF2.exe` 旁。x86 版还会在同一位置构建 `BF2VoipServer.dll`。
两种 Windows 架构的客户端都执行严格链接。
`bf2_client_linkcheck` 和 x86 服务器的 `bf2_w32ded_linkcheck` 是正式目标的兼容别名，
可以直接用于构建，不会额外生成可执行文件。x86 的语音和 AI 动态库各自保留独立的 `/FORCE` 诊断链接。

目前，同一架构的各个 CMake 构建目录共享客户端插件的输出目录。
x86 使用 `Code/Build/obj_*_native` 和 `Code/Build/bin_*_native`，
x64 使用 `Code/Build/obj_*_x64` 和 `Code/Build/bin_*_x64`。
**客户端构建必须串行执行。** 文件复制步骤使用固定路径，在 CMake 构建客户端期间重定向插件的 `BIN`
环境变量会导致它从错误的位置复制文件。

独立插件脚本面向重建版客户端。无参数或使用可选参数 `native` 时构建 x86 版，
传入 `x64` 时构建原生 x64 版，其他参数均会被拒绝。
渲染、影片和音频 DLL 与宿主共用动态 CRT，并要求 `_ITERATOR_DEBUG_LEVEL=0`。
按[议题 #7](https://github.com/B2BF/OpenBF2/issues/7) 的决定，项目已停止兼容原版可执行文件与重建版 DLL 交叉替换的用法。
游戏行为和内容兼容性仍须保留。

以下为 PowerShell 调用示例。

```powershell
cmd /c Code\Build\renddx9.cmd
cmd /c Code\Build\swiffplayer.cmd
cmd /c Code\Build\bf2audio.cmd
cmd /c Code\Build\textureatlasbuilder.cmd
cmd /c Code\Build\renddx9.cmd x64
```

默认 DLL 目录仍为 `Code/Build/bin_renddx9_native`、`bin_swiffplayer_native`、
`bin_bf2audio_native` 和 `bin_textureatlasbuilder_native`。
传入 `x64` 后，目录后缀会由 `_native` 改为 `_x64`。目标文件目录将前缀 `bin_` 换成 `obj_`。
脚本不会选用或删除已有的兼容版产物。独立构建时可用下列环境变量分别指定输出目录。

| 脚本 | 目标文件目录 | DLL 目录 |
| --- | --- | --- |
| `renddx9.cmd` | `BF2_RENDDX9_OUT` | `BF2_RENDDX9_BIN` |
| `swiffplayer.cmd` | `BF2_SWIFFPLAYER_OUT` | `BF2_SWIFFPLAYER_BIN` |
| `bf2audio.cmd` | `BF2_BF2AUDIO_OUT` | `BF2_BF2AUDIO_BIN` |
| `textureatlasbuilder.cmd` | `BF2_TEXTUREATLAS_OUT` | `BF2_TEXTUREATLAS_BIN` |
| `memory.cmd` | `BF2_MEMORY_OUT` | `BF2_MEMORY_BIN` |

TextureAtlasBuilder 使用自己的静态 CRT 和旧版浮点舍入规则，以保持 `.tai` 输出一致。
CRT 分配的内存不会跨 DLL 边界转移所有权，回调中的字符串引用只供借用。
重建版插件不依赖 `Memory.dll`、`msvcr71.dll` 或 `msvcp71.dll`。
`memory.cmd` 从 `Code/BF2/Memory` 构建还原的 `Memory.dll`，输出到 `bin_memory_native`
（x64 为 `bin_memory_x64`）。游戏的各个程序和动态库均不链接它。
渲染器和图集 DLL 使用下文所述的已安装 DirectX SDK 编译和链接，运行时需要匹配的 `d3dx9_25.dll`。
客户端的运行依赖还包括游戏自带的 Bink 组件、TextureAtlasBuilder 和用于音频的 OpenAL 提供程序。
与原版 DLL 一样，音频构建始终将仓库内的 Ogg/Vorbis 解码器编入 DLL。

CMake 的客户端目标会复制上述四个重建版 DLL。若配置时已找到 Python，还会一并复制 Python 运行库。
请在单独的目录中测试运行，保留原版二进制文件作为参考。
与原版二进制文件做差异对比的夹具仅用于隔离验证，不提供面向原版宿主的插件构建。

已适配原生 ABI 的渲染器和插件夹具现在只选择重建版 ABI。
旧入口 `light_manager_runtime.cmd`、`light_manager_shadowmaps_runtime.cmd`、
`swiffplayer_host/build.cmd` 和 `bf2audio_diff.cmd` 的观察器依赖原版宿主，因此会明确提示这些入口已经停用。
夹具源码仍保留，供将来移植到原生 ABI。请用原生专项夹具、`renddx9_host/build.cmd`、
`swiff_disconnect_runtime.cmd` 和 `bf2audio_smoke.cmd` 验证对应的重建模块。
完整对局仍需另行验证。目前渲染器注册测试宿主在未提供设备的情况下进入了依赖设备的 LightManager 构造流程。
使用移除兼容层前的 DLL 或仅提供原生 ABI 的 DLL 都会使该夹具崩溃，因此启动检查仍未通过。
须先恢复此宿主所需的服务，才能用它验证插件初始化。

<a id="native-x64-client"></a>

### 原生 x64 客户端

此移植属于[议题 #7](https://github.com/B2BF/OpenBF2/issues/7) 中的 `[CHOSEN, not recovered]` 设计。
x86 构建继续作为还原原版行为的参考。x64 程序和动态库采用适合原生指针宽度的独立布局，
沿用原版文件名，只写入 x64 构建目录，且只能搭配同一套原生 x64 组件使用。

- **PunkBuster** 仅提供 32 位 DLL（`pbcl.dll`、`pbsv.dll`），x64 进程无法加载。
  x64 客户端会进入 “PunkBuster Client Not Installed” 分支，**无法加入要求启用 PunkBuster 的服务器**。
  请改用 x86 客户端加入这类服务器。
- **影片** 所需的 `binkw32.dll` 仅提供 32 位版本，因此 x64 的 `RendDX9.dll` 不导入 Bink。
  每部影片均跳过，按影片名称各写一条日志（`Video::open(...): movie skipped`），
  返回值与 x86 渲染器缺少 `.bik` 时相同。
- **Novint Falcon** 已在所有平台归档（`Code/Archive/NovintFalcon`，
  [议题 #17](https://github.com/kr4uzi/OpenBF2/issues/17)）。所有程序和动态库都不再导入或复制
  `NovintHFX.dll`，游戏沿用原版未检测到 Falcon 时的处理流程。
- **音频** 默认提供程序会加载 `BF2OpenAL.dll`。游戏目录中的是 32 位版本，x64 进程无法加载。
  x64 客户端（`openbf2-windows.zip` 中的 `x64\`）在 `BF2.exe` 旁附带了编译为
  64 位 `BF2OpenAL.dll` 的 OpenAL Soft。加载时优先搜索程序目录，详见
  [Windows 客户端中的 OpenAL Soft](ci-releases.md#openal-soft-in-the-windows-clients)
  和 `Code/Build/build_openal_soft.py`。本地构建缺少此 DLL 时没有声音，并提示
  `Could not find BF2OpenAL.dll`。可运行上述脚本，也可安装 64 位 `OpenAL32.dll` 并选择
  **System OpenAL** 提供程序。
- **D3DX** 的 64 位 `d3dx9_25.dll` 由 DirectX End-User Runtime 安装到 `System32`，
  x64 渲染器和图集 DLL 都会导入它。游戏目录中的副本为 32 位。
  `[CHOSEN, not recovered]` 在 Windows x86 和 x64 上，这两个 DLL 均采用延迟加载
  （`renddx9.cmd` 和 `textureatlasbuilder.cmd` 中的 `/DELAYLOAD`）。
  `BF2Render::init` 会在创建窗口和初始化渲染器前加载它。若找不到，客户端只显示一次提示框
  （“The DirectX 9 runtime (d3dx9_25.dll, 64-bit) is missing; run the OpenBF2 installer or the Microsoft DirectX End-User Runtime”），
  然后以退出码 1 结束，避免在加载 `RendDX9.dll` 时触发系统错误。
- **AI** 原生 `aidll.dll` 随客户端和专用服务器构建，并打入两者的发布包。
  它与宿主共享原生 ABI，不能使用原版 x86 AI DLL。
  Windows 编译、符号导出、严格链接和 Bot 运行情况仍待项目协调人验证。
- **浮点运算** 在 x86 上保留已还原的 x87 内联汇编。x64 分支使用 SSE2，保持相同的运算顺序、
  舍入和 NaN 处理规则，以 `[PLATFORM] x64: SSE2 arithmetic` 标记。
  在 CRT 的 53 位精度下，结果与 x87 一致。未指定 `D3DCREATE_FPU_PRESERVE` 时，
  Direct3D 会为设备线程选择 24 位精度，此时结果与 x87 不同。

所有 x64 编译均将指针截断（C4311、C4312）视为错误。
客户端执行严格链接，`bf2_client_linkcheck` 构建同一目标。

**高 DPI 显示器（x86 和 x64）**　原版 `BF2.exe` 没有应用程序清单，也未声明 DPI 感知。
项目负责人于 2026-11-06 决定沿用原版行为，重建版同样如此。因此，在缩放比例高于 100% 的显示器上，
Windows 会对原版和重建版的游戏窗口进行位图缩放。
如果原版安装看起来未缩放，通常是因为启用了兼容性设置 *Override high DPI scaling behaviour: Application*
（替代高 DPI 缩放行为，由应用程序执行）。该设置按程序路径存储在
`HKCU\Software\Microsoft\Windows NT\CurrentVersion\AppCompatFlags\Layers` 下，值为 `~ HIGHDPIAWARE`。
要让重建版窗口按 1:1 显示，请为其 `BF2.exe` 路径设置相同的兼容层。
每一份放在不同路径下的程序都需要独立条目。进行像素对比时，所有参与比较的客户端必须采用相同设置。

<a id="directx-sdk"></a>

### DirectX SDK

`RendDX9.dll` 和 `TextureAtlasBuilder.dll` 使用本机安装的 **Microsoft DirectX 9.0 SDK（2005 年 4 月版）**
中的 D3DX9 头文件和导入库，`D3DX_SDK_VERSION` 为 25。
这个版本的 `d3dx9.lib` 绑定 `d3dx9_25.dll`，与两个原版 DLL 导入的 D3DX 一致，
因此重建版渲染器使用与原版相同的特效编译器和纹理加载器。该版本的 `DxErr9.lib` 为图集 DLL 提供 `DXGetErrorString9A`。
较新的 SDK 会绑定新版 `d3dx9_NN.dll`，其中的着色器编译器也有所变化。
例如 2010 年 6 月版 SDK 绑定 `d3dx9_43.dll`，默认拒绝 `ps_1_x` 目标。
构建脚本会拒绝这些 SDK，避免链接错误的版本。若没有 2005 年 4 月版 SDK，
可以使用 [D3DX 替代方案](#d3dx-without-the-directx-sdk)。

`Code\Build\dxsdk.cmd` 负责为所有相关脚本查找 SDK，包括 `renddx9.cmd`、`textureatlasbuilder.cmd`
（因此也涵盖 `bf2_client` 和 `bf2_editor` 的插件构建步骤）、`Code\Tests` 下的渲染器夹具和
`syntaxcheck.cmd` 的渲染器检查部分。它先检查 SDK 安装程序设置的 `DXSDK_DIR`，
再检查 `Program Files (x86)` 下的 SDK 默认目录。
仅当 `Include\d3dx9core.h` 声明版本 25 且 `Lib\<arch>` 包含 `d3dx9.lib` 和 `DxErr9.lib` 时才接受该目录。
请在 `vsdevcmd.cmd` 之后运行此脚本，因为它会把 SDK 的 `Include` 和 `Lib\<arch>` 目录分别*追加*到
`INCLUDE` 和 `LIB`。这样，`d3d9.h`、`dinput.h`、`dsound.h`、`strsafe.h`、`d3d9.lib`、
`dinput8.lib` 和 `dxguid.lib` 仍由 Windows SDK 提供，仅 D3DX 的头文件和库来自 DirectX SDK。
脚本还会设置 `BF2_DXSDK_DIR` 和 `BF2_DXSDK_LIB`。
找不到合适的 SDK 时，若调用方未启用下文的替代方案，脚本会指出缺失项并以失败结束。

可单独运行脚本检查安装情况。它会打印所选 SDK 或各个候选版本被拒绝的原因。

```powershell
cmd /c Code\Build\dxsdk.cmd x86
```

架构参数决定使用 `Lib\x86` 还是 `Lib\x64`。2005 年 4 月版 SDK 同时包含两者，
其中 x64 版 `d3dx9.lib` 绑定 64 位 `d3dx9_25.dll`。
渲染器源码通过 `Code/RendDX9Abi/D3dx9Sdk.h` 引入 D3DX，使用 SDK 定义的强类型接口
（如 `ID3DXEffect`），不手写函数原型或固定虚表偏移。x64 客户端、渲染器和编辑器链接 `Lib\x64` 下的库。
`D3dx9Sdk.h` 只能在 `BF2_IMAGE_RENDDX9` 或 `BF2_IMAGE_TEXTUREATLASBUILDER` 条件编译区内包含，
因为引擎本身在没有 DirectX SDK 的环境下也要能编译 `Code/BF2` 下的全部源码。

<a id="d3dx-without-the-directx-sdk"></a>

### 无 DirectX SDK 时构建 D3DX

`[CHOSEN, not recovered]` 微软已停止分发 2005 年 4 月版 SDK。
`renddx9.cmd`、`textureatlasbuilder.cmd` 和 `syntaxcheck.cmd` 的渲染器部分允许在缺少该 SDK 时构建。
替代方案仅改变声明和导入库的来源。重建版 DLL 仍按原有名称从同一份 `d3dx9_25.dll` 导入函数，
特效编译器和纹理加载器与原版一致。x86 和 x64 均可使用此方案。

这些脚本调用 `dxsdk.cmd <arch> fallback`，通过 `BF2_D3DX` 选择来源。

| `BF2_D3DX` | 行为 |
| --- | --- |
| `auto`（默认） | `dxsdk.cmd` 找到 2005 年 4 月版 SDK 时使用该版本，否则使用替代方案。 |
| `sdk` | 只使用 SDK，缺失时构建失败。 |
| `def` | 即使已安装 SDK，也使用替代方案。 |

调用时未传入 `fallback` 参数的脚本仍要求安装 SDK，包括 `Code\Tests` 下的渲染器夹具和
G2w 接口层构建（`BF2_GFX_SEAM=ON`）。`dxsdk.cmd` 会打印实际选择的来源。

替代方案的实现分为以下几部分。

- **导入库**　使用 `lib /def /machine:<arch>` 从 `Code/RendDX9Abi/D3dx9_25.def`
  生成 `d3dx9_25.lib`。`.def` 只列出重建版程序和动态库调用的 37 个名称，不列序号。
  x86 与 x64 DLL 导出的 323 个名称相同，但其中四个在 x64 上的序号不同。
  x86 的 D3DX 函数采用 `__stdcall`，调用方引用 `_Name@bytes`，DLL 则导出 `Name`。
  `lib.exe` 无法生成这种对应关系，因此 `Code/RendDX9Abi/D3dx9Fallback.h`
  通过 `/alternatename` 将各个修饰名映射到库中的普通名称。若参数字节数有误，链接就会失败。
- **声明**　`<d3dx9.h>` 解析到 `Code/RendDX9Abi/D3dxFallbackInclude/d3dx9.h`。
  该头文件在 Windows SDK 的 `<d3d9.h>` 基础上引入渲染器使用的 D3DX 子集
  （`Code/BF2/Platform/Gfx/D3DX9Subset.h`，与 macOS 构建共享）。
  该子集把 `D3DX_SDK_VERSION` 声明为 25，因此 `D3dx9Sdk.h` 无需改动。
- **错误文本**　`<dxerr9.h>` 也解析到替代目录。SDK 的 `DxErr9.lib` 原本提供
  `DXGetErrorDescription9A`（渲染器特效错误）和 `DXGetErrorString9A`（图集生成器错误）。
  缺少该库时，`Code/RendDX9Abi/DxErr9StandIn.cpp` 提供这两个函数，返回 `HRESULT 0x........`，
  省略错误名称或描述。由于 `Effect.cpp` 用 `#pragma` 请求链接该库，`renddx9.cmd`
  链接时会传入 `/NODEFAULTLIB:dxerr9.lib`。这一改动只影响诊断文本。
- **检查**　如果 `d3dx9_25.dll` 的导入名带有 `@bytes` 修饰，`renddx9.cmd` 会报错退出。
  这种程序或动态库虽然能链接成功，但加载时会报 `ERROR_PROC_NOT_FOUND`。

子集中的 COM 接口必须按真实 `d3dx9_25.dll` 的虚表槽位顺序声明方法。
`tools/d3dx/check_d3dx9_25.py` 会对照两种架构进行检查。
请把 x86 和 x64 的 `d3dx9_25.dll`（装有 DirectX End-User Runtime 的系统中分别位于 SysWOW64 和 System32）
及其对应的微软公开符号文件全部复制到 `out/` 下。使用脚本的 `--pdb-urls` 选项可打印符号服务器的 URL。

| 检查项 | 核对依据 |
| --- | --- |
| D3DX 实现的接口 | 根据公开符号中的方法名，逐槽核对 `ID3DXBuffer`、`ID3DXEffectPool`、`ID3DXBaseEffect`、`ID3DXEffect`、`ID3DXEffectCompiler`、`ID3DXBaseMesh`、`ID3DXMesh`、`ID3DXRenderToSurface` 和 `ID3DXConstantTable`（后者仅在 Windows 的 `D3dx9Fallback.h` 中声明）与对应实现类的虚表。相同代码折叠后，部分占位槽会显示其他函数的名称。因此对于 `ID3DXBaseEffect`，只要 `CEffect` 或 `CEffectCompiler` 中任一实现给出了对应名称，就视为匹配。 |
| 引擎实现的接口 | `ID3DXEffectStateManager`（21 个槽位）应与 `CLoggableDevice` 各个设置函数调用的槽位一致。`ID3DXInclude` 的第 0 槽应为 `Open`，第 1 槽应为 `Close`，与 `CPPInclude` 的调用方式一致。 |
| 导出符号 | 两种架构的 DLL 都应导出 `.def` 中的全部名称。原版 `RendDX9.dll` 和 `TextureAtlasBuilder.dll` 分别从 `d3dx9_25` 导入 49 和 5 个符号，这些符号也应在两份 DLL 中全部导出（`--retail <game dir>`）。 |

每次修改子集或 `.def` 后，都要执行以下检查。

```bash
python3 tools/d3dx/check_d3dx9_25.py --dir out/win64/d3dx --retail "<Battlefield 2 dir>"
```

部分接口尾部还有未在子集中声明的方法，包括 `ID3DXEffect` 的 `GetStateManager`、参数块相关方法和
`CloneEffect`，以及 `ID3DXMesh::SetAttributeTable` 和 `ID3DXEffectCompiler::CompileShader`。
目前重建版代码未调用它们。今后使用前须按 DLL 中的顺序补齐声明。

<a id="editor"></a>

## 编辑器

编辑器使用与自身架构（x86 或 x64）相同的客户端引擎，拥有独立的程序入口。
仓库已附带 Dear ImGui 和 ImGuizmo。构建应用程序之前，先构建不依赖引擎的检查目标。

```powershell
cmake --build out/build/local-x86 --target bf2_editor_run_checks
cmake --build out/build/local-x86 --target bf2_editor
cmake --build out/build/local-x86 --target bf2_editor_linkcheck
```

`bf2_editor_run_checks` 无需加载引擎或游戏资源即可检查框架代码。
两个编辑器目标都要求解析全部符号。它们与客户端引擎共用语音服务器依赖。
x86 使用重建的 `BF2VoipServer.dll`（复制到 `BF2Editor.exe` 旁），x64 使用客户端的原生语音目标文件。
依赖修复和编辑器严格链接仍待在虚拟机中重新验证，原版编辑器的语音行为也尚未确认。
x86 语音 DLL 保留独立的诊断链接。
配置阶段会报告各编辑器目标使用的语音提供程序，缺失时会失败。
`bf2_editor_linkcheck` 是独立于 `bf2_editor` 的可执行文件。
指定 `bf2_editor` 目标会构建 `BF2Editor.exe`，并将其依赖的渲染器复制到位。
检查另一份工作副本时请使用新构建目录。排查未解析符号时应保留详细链接命令和 Ninja 响应文件。

每次构建编辑器时，通常都会在 `<build>/editor_renddx9/` 下重新构建原生渲染器和 TextureAtlasBuilder，
再将它们复制到 `<build>/bin_editor/`。Python 运行库也会一同复制。
这些渲染器产物与客户端的共享插件目录相互独立。要重新构建，请保持 `BF2_EDITOR_KEEP_RENDDX9` 未设置。
将其设为 `1` 可保留之前生成的渲染器和图集 DLL。
编辑器当前禁用声音运行，不加载 SwiffPlayer。

手动启动编辑器时，将工作目录设为游戏安装目录，用绝对路径运行重建版可执行文件。
编辑器接受 `+loadMod bf2` 和 `+loadLevel <level>`，可通过自己的 `+help` 查看可用开关。
它不使用客户端的 `+modPath` 开关。编写编辑脚本前请阅读[编辑器架构](architecture.md#the-editor)
和[控制台命令](editor-console.md)。试玩时会启动本地服务器，需和其他服务器测试一样配置专用测试端口。

<a id="runtime-configuration-and-checks"></a>

## 运行配置和检查

`BF2_GAME_DIR` 是 CMake 缓存中的路径，用作各运行目标的工作目录。
仓库中的默认值指向一位开发者的安装目录，请显式设置。
游戏脚本、归档文件和 Python 模块均相对于该资源根目录解析。
请将重建版可执行文件及其匹配的 Python 运行库留在各自的构建输出目录中。

使用 `bf2_w32ded_run`、`bf2_w64ded_run` 或 `bf2_run` 之前，
请先准备专用的服务器设置文件和地图列表。`BF2_RUN_ARGS` 接受加引号的 CMake 分号分隔列表，
例如 `+modPath;mods/bf2;+config;<settings-file>;+mapList;<map-list-file>`。
初步测试可用回环地址和原版内容单独检查启动与加载。按测试场景选择游戏模式和 AI 设置。
务必显式指定未占用的游戏端口，**16567 保留给人工交互测试**。
服务器设置、测试程序的 `BF2_PORT` 和所有测试客户端的目标端口必须一致。
连接客户端前请遵循[开发验证规则](development.md#validation)。

正式可执行文件会持续运行直至正常关闭。`BF2_FRAMES` 等测试控制参数属于 `Code/Build/bootmain.cpp`，
不会限制正式运行目标。`bf2_client_run` 使用 `BF2_GAME_DIR` 和以分号分隔的 `BF2_CLIENT_RUN_ARGS` 列表。

<a id="online-services"></a>

### 在线服务

所有程序和动态库都按原版方式构造 GameSpy 服务名、URL 和 HTTP Host 请求头，
使用 `gamespy.com` 域名（菜单图片推送使用 `dice.se`）。
原服务已经停止运行，未经配置的客户端和服务器找不到可用的在线服务。
当这些域名无法解析时，登录会报告连接失败，互联网服务器列表为空，局域网游戏不受影响。
启用了 `sv.internet 1` 的服务器会在启动时报出致命错误 “cannot communicate with the required internet backends” 并停止。
原版 Windows 客户端一旦在 hosts 文件中查到 `BF2Web.gamespy.com` 就会结束游戏。
重建版跳过了这项检查，因此也可以通过 hosts 文件将这些域名指向替代服务。

| 服务 | 主机名 | `services` 键 |
|---|---|---|
| 可用性检查，UDP 27900 | `battlefield2.available.gamespy.com` | `available` |
| 服务器列表，TCP 28910（客户端） | `battlefield2.ms14.gamespy.com` | `ms14` |
| 心跳，UDP 27900，及 CD 密钥验证，UDP 29910（共用地址） | `battlefield2.master.gamespy.com` | `master` |
| 在线状态登录，TCP 29900（客户端） | `gpcm.gamespy.com` | `gpcm` |
| 在线状态搜索，TCP 29901（客户端） | `gpsp.gamespy.com` | `gpsp` |
| 游戏统计，TCP 29920 | `battlefield2.gamestats.gamespy.com` | `gamestats` |
| 统计网页请求（BFHQ），HTTP | `BF2Web.gamespy.com` | `BF2Web` |
| 玩家信息请求，HTTP | `stage-net.gamespy.com` | `stage-net` |
| 菜单图片，HTTP（客户端） | `eapusher.dice.se` | `eapusher` |
| NAT 协商，UDP 27901 | `battlefield2.natneg1.gamespy.com` 至 `natneg3` | `natneg1` 至 `natneg3` |

CD 密钥由心跳地址验证，因此程序不会查询 SDK 的独立 CD 密钥服务器 `key.gamespy.com`，
也没有为它设置配置键。专用服务器不链接服务器列表和在线状态代码，也不显示菜单，
因此不会查询标有“客户端”的主机名。

客户端的 RankManager 和 ClanManager 只提供生命周期管理和接口查找。
NewsManager 将描述信息转发给 AutoPatch。其原版 `checkForPatch` 始终返回 false，不联系补丁服务器。
Persistence 在构造时复制 SDK 共用的身份标识字符串，`connect` 仅检查当前是否有在线档案，
更新函数不做任何操作。专用服务器中没有这五个类，它们也未增加服务名查询或提供商配置键。
`bf2_online_services_check` 离线检查这些类的生命周期、转发和单例创建。
`Code/Tests/online_services_registration.py --build-dir <build> --server <bf2>`
检查客户端和专用服务器正式构建中的注册项，以及专用服务器的符号。

<a id="the-provider-file-onlineproviderconfig-path"></a>

#### 提供商配置文件 `+onlineProviderConfig <path>`

`[CHOSEN, not recovered]` 通过一个命令行选项选择在线服务提供商。该选项指定一个 JSON 文件，
只改变游戏进程内部解析各个原版域名时实际查询的名称。
游戏构造的名称、URL 和 Host 请求头仍与原版一致（`Host: BF2Web.gamespy.com`），
以满足会检查 Host 请求头的服务提供商的要求。具体实现见 `Code/BF2/Game/MatchMaking/OnlineProvider.h`。
本节同时定义了安装应用使用的接口。安装应用附带提供商配置文件，并将用户选中的那一份传给游戏。

命令行选项的使用规则如下。

- 客户端和专用服务器均注册了 `+onlineProviderConfig <path>`（选项 ID 为 91）。
  省略此项时不会安装重定向，所有查询均按 GameSpy SDK 自身的方式执行。
- 仅接受进程启动命令行中的选项。后续解析其他命令行（例如菜单提供的命令行）时会忽略该选项，
  并提示 `+onlineProviderConfig: ignored outside the process command line`。
  控制台命令和设置文件都不能设置此项。若启动命令行中出现两次，启动将终止并提示 `given more than once`。
- 只在启动解析命令行时读取一次配置文件，早于任何在线服务的启动。修改文件后，下次启动时生效。
- 路径原样传给 C 库的 `fopen`，传递时不修改或拒绝任何字符，反斜杠、盘符和冒号均会保留。
  绝对路径和相对路径均可使用。相对路径以进程启动时的工作目录为准。
  OpenBF2 在读取文件前不会更改工作目录。从 macOS 访达启动的应用以 `/` 为工作目录。建议传入绝对路径。
- 路径是紧跟选项的单个参数值。macOS 和 Linux 上，请将选项和路径分成两个参数传入。
  入口函数会拼接参数，遇到包含空格或制表符的参数时自动加双引号，例如
  `+onlineProviderConfig "/Users/Jane/Library/Application Support/OpenBF2/Setup/Provider-BF2Hub.json"`。
  Windows 专用服务器也按这种方式拼接参数。Windows 客户端直接接收原始命令行，
  因此当路径内含空白字符时，启动器必须给路径加上双引号，例如
  `+onlineProviderConfig "C:\Users\Jane Doe\AppData\Local\OpenBF2\Setup\Provider-BF2Hub.json"`。
  若将选项和路径合成一个参数传入，入口函数会将两者一起放入引号，导致解析器读到错误的路径。
- 负责读取所有选项值的命令行解析器有两项限制。路径内不能包含双引号，
  Windows 上的路径还必须能用系统 ANSI 代码页表示（客户端使用 ANSI 命令行）。
  解析器不限制路径长度，详见[原版问题修复](retail-fixes.md)中的“超过 255 个字符的选项值不再导致解析器缓冲区溢出”。
- 客户端为了启用模组而自行重启时，无论是否同时加入服务器，新命令行都会携带
  ` +onlineProviderConfig <path>`，保留原路径并在路径包含空白字符时加上双引号。
  重启后的客户端会重新读取配置文件，因此该文件必须仍然存在。

文件中只能有一个以 UTF-8 编码的 JSON 对象（RFC 8259）。下面是安装应用附带的 BF2Hub 配置。

```json
{
  "schema": 1,
  "provider": "BF2Hub",
  "services": { "*": "bf2hub.p.bf2.org" }
}
```

使用此配置时，`gpcm.gamespy.com` 会改查 `gpcm.bf2hub.p.bf2.org`，
`battlefield2.available.gamespy.com` 改查 `battlefield2.available.bf2hub.p.bf2.org`，
`BF2Web.gamespy.com` 改查 `BF2Web.bf2hub.p.bf2.org`，
`eapusher.dice.se` 改查 `eapusher.bf2hub.p.bf2.org`。
OpenSpy 的文件采用相同格式，只需改用 `"provider": "OpenSpy"` 和 `"*": "openspy.p.bf2.org"`。
若提供商域名下的某个名称无法解析，该次查询就会失败，不会再尝试原版域名。

配置文件须遵守以下规则。

- `"schema"` 必填，值必须是数字 `1`，且只能写成 `1`。其他值（如 `2`、`1.0`、`"1"`）
  会导致文件被拒绝，以免误读后续格式。
- `"provider"` 是可选的显示名称，仅用于日志。允许 ASCII 字母、数字、空格、`-` 和 `.`，
  最长 64 个字符，超长或使用其他字符会导致文件被拒绝。空字符串表示未指定名称。
- `"services"` 必填，必须是至少包含一项的对象。每个值都是字符串，
  内容为点分十进制 IPv4 地址，或由点号分隔各段的 DNS 名称。每段只能包含字母、数字和 `-`。
  不允许末尾点号、端口、URL 或空格。
  - `"*"` 为没有单独条目的名称指定默认规则，适用于包含 `gamespy` 或位于 `dice.se`
    域下的名称（比较时不区分大小写）。若值为 IPv4 地址，直接将这些名称解析到该地址。
    若值为不超过 230 个字符的域名，查询时用它替换原版域名（`gamespy.com` 或 `dice.se`）。
    例如 `gpcm.gamespy.com` 改查 `gpcm.<domain>`，`battlefield2.ms14.gamespy.com`
    改查 `battlefield2.ms14.<domain>`。若名称包含 `gamespy` 但不属于 `gamespy.com` 域，
    则按原名查询。
  - 其他键必须是上表中的某个标签，拼写和大小写必须完全一致。可用的键包括
    `available`、`ms14`、`master`、`gpcm`、`gpsp`、`gamestats`、`BF2Web`、
    `stage-net`、`natneg1`、`natneg2`、`natneg3` 和 `eapusher`。
    标签匹配紧邻原版域名之前的那一段主机名，比较主机名本身时不区分大小写。
    若值为 IPv4 地址，直接将匹配的名称解析到该地址。若值为不超过 253 个字符的主机名，则改查这个主机名。
  - 无论在文件中出现的顺序如何，单独的标签条目都优先于 `"*"`。没有任何条目匹配时按原名查询。
  - `"services"` 中出现其他键时，游戏会拒绝整个文件并在消息中指出该键。
    仅大小写不符的标签（如 `"bf2web"`）同样会被拒绝。
- 游戏会忽略 `"valid_to"` 和所有其他未定义的顶层键，无论其值是什么。
- 必须使用严格的 JSON 格式，文件最大为 64 KiB（65536 字节）。文件仅含一个对象，结束大括号之后只允许空白字符。
  禁止注释、尾随逗号、单引号和不带引号的键。UTF-8 编码和转义序列必须有效，文件开头可带 UTF-8 字节顺序标记。
  顶层或 `"services"` 内出现重复键会导致文件被拒绝。值的类型错误也会被拒绝，
  例如 `"schema": "1"`、`"provider": 5`、`"services": []`、`"gpcm": 10`。
- 所有条目对各个程序和动态库都生效。专用服务器与客户端同样遵循标签条目，只是专用服务器从不查询表中
  标有“客户端”的主机名，因此两者可以使用同一份文件。

若文件无法使用，启动过程会终止，标准错误流会输出一行包含选项、文件和失败原因的消息，
进程以退出码 42 结束。典型错误如下。

```text
+onlineProviderConfig "/path/Provider.json": cannot be opened (No such file or directory)
+onlineProviderConfig "/path/Provider.json": not valid JSON at line 3, column 5: expected ',' or '}'
+onlineProviderConfig "/path/Provider.json": "schema" must be the number 1, this file has 2
+onlineProviderConfig "/path/Provider.json": unknown key "bf2web" in "services" (the keys are ...)
+onlineProviderConfig "/path/Provider.json": services.gpcm: "gpcm.example.org:29900" is not an IPv4 address or host name
```

这样可以避免误将登录信息和心跳发送给用户未选择的服务提供商。

启动日志会列出提供商、配置文件和生效的条目。例如
`online services: provider BF2Hub, file /path/Provider.json; retail names; other names containing gamespy or under dice.se resolve with their retail domain replaced by bf2hub.p.bf2.org (services.*)`。
未指定选项时会打印 `online services: retail names, resolved unchanged`。
SDK 查询的每个名称都会在标准错误流中报告一次，格式为
`online services: redirecting <name> to <address or host> (services.<key>)` 或 `online services: forwarding <name>`。

启动时不预先解析域名。文件只通过 `gsiRedirectHostname`（见 `Code/BF2/External/GameSpy/LOCAL_CHANGES.md`）
为 GameSpy SDK 指定另一个待查询的名称，在每次查询时由 SDK 解析。
引擎对玩家手动输入的服务器地址、封禁列表及 PunkBuster 的查询不受重定向影响。
菜单中 `http://` URL 对应的图片通过 SDK 的 HTTP 代码下载，因此 `eapusher.dice.se` 会被重定向。

有些提供商的统计服务与登录和服务器列表服务由不同主机提供。下例展示了这种分开部署的配置，
其中使用示例主机名，尚未在实际在线服务中验证。

```json
{
  "schema": 1,
  "provider": "Example split",
  "services": {
    "*": "192.0.2.10",
    "gamestats": "stats.example.org",
    "BF2Web": "stats.example.org",
    "eapusher": "stats.example.org"
  }
}
```

**迁移旧配置**　原先的 `+gamespyRedirect <value>` 和 `+gamespyRedirect<label> <value>` 选项已经移除。
它们占用的选项 ID 77、79 至 90 保持空置，与更早的 `+gamespy <domain>` 所用的 ID 75 一样。
解析器会静默跳过未知选项，因此仍传入这些参数的启动器会让游戏按原版域名启动。
请将旧选项的值写入文件，把 `+gamespyRedirect <value>` 改为 `"*": "<value>"`，
把 `+gamespyRedirect<label> <value>` 改为 `"<label>": "<value>"`。
标签的拼写必须与上表一致，原选项名不区分大小写，配置键则区分。

BF2Hub 暂无法进行排名对局。它需要获得授权的战绩快照协议，且不接受标准的 `VerifyPlayer.aspx` 请求，
因此使用 BF2Hub 的服务器必须设置 `sv.ranked 0`。

连接服务器列表、在线状态管理器和统计网页服务时，超时时间为 5 秒
（`[CHOSEN, not recovered]`，见 `Code/BF2/External/GameSpy/LOCAL_CHANGES.md`）。
原版在域名解析到一个始终无响应的地址时，会一直等待操作系统的 TCP 超时。

macOS 可按需构建 `bf2_online_provider_check`，结合实际链接的 SDK 逐项检查以下内容。

- 原版状态和解析器选项，确认 `+gamespy`、`+gamespyRedirect` 和 `+gamespyRedirect<label>` 已从可用选项中移除。
- 提供商文件的全部规则，包括每种拒绝情形及对应原因、文件大小限制、字节顺序标记、忽略的键、
  区分大小写的标签，以及文件被拒绝时原有状态保持不变。
- 安装应用附带的两份文件。
- 路径形式，包括经入口函数拼接及模组重启时拆分的含空格 macOS 路径，
  以及在字符串层面检查含盘符和反斜杠的 Windows 路径。
- `"*"` 条目分别使用地址和域名的情况，检查每次查询都重新解析名称、重定向后的名称解析失败，
  以及每项服务和统计网页请求均携带原版 Host 请求头到达目标。
- 每个标签条目分别使用地址和主机名的情况，包括优先级、被拒绝的值、重启参数，以及所有服务是否到达相应标签指定的目标。
- 连接从不接受连接请求的回环监听器时能否按时超时。

该检查在测试进程内替换解析器，仅使用回环监听器，不访问其他机器。
所有文件都写入临时目录，检查完成后会删除这个目录。

x86 专项检查使用 `bf2_run_checks`。现有批处理检查仍可通过 `bf2_syntaxcheck` 和
`bf2_gap_report` 执行。后者会调用完整诊断构建。由于该脚本会清空输出目录，请将 `BF2_BUILD_OUT`
指向独立目录。切勿复用其他贡献者的输出或日志。

`bf2_runtime_pair` 与 `Code/Tests/runtime_pair.cmd` 使用相同的显式源文件清单，
链接时不使用 `/FORCE`。扩展此夹具时，须同步更新两份清单，确保 CI 使用的 CMake 检查与批处理检查链接相同的实现。

使用 `-B` 完成配置后，请按前文示例指定同一个目录进行构建。
构建预设会使用自身的默认目录（`out/build/<preset>`），不会使用通过 `-B` 指定的自定义路径。
目标定义以[根目录 CMake 文件](../CMakeLists.txt)和[编辑器 CMake 文件](../Code/Tools/BF2Editor/CMakeLists.txt)为准。
