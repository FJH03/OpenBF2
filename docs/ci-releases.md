<a id="ci-and-release-packages"></a>

# CI 和发布包

推送到 `main`、更新拉取请求和手动触发都会启动 [CI](../.github/workflows/ci.yml)。
同一事件和引用有新的运行时，先前的运行会取消。来自派生仓库的拉取请求只需只读权限，无需密钥。
仓库设置可能要求维护者先批准首次贡献者的工作流运行。

若只改动 Linux 打包，可在手动触发时选用 `linux_only`。它只执行 Linux 服务器和客户端构建矩阵及 Linux 打包任务，
不会重新构建 Windows 或 macOS。同理，`windows_only` 只执行 Windows 构建矩阵、Windows 安装程序和 Windows 打包任务。
在 `v*` 标签上手动触发时，工作流按发布流程运行，使用 `release` 环境。
这样可以单独执行 Windows 签名，无需构建 Linux 或 macOS，也不改动已发布的版本。
两个选项都默认为 false。拉取请求、向 `main` 推送和发布正式版本仍会覆盖所有平台。手动触发前先在本地验证。

提交 PR 前，用[本地 CI 工具](local-ci.md)通过 `act` 运行 Linux 构建、安装程序和打包任务。
可选的推送前检查只核对已保存的结果，不会启动本地构建或托管 Actions。

CI 和[发布打包](../.github/workflows/release.yml)调用同一个[构建工作流](../.github/workflows/build.yml)。
它使用已有的 CMake 源码清单和预设构建事件指定的确切提交。
这项工作只维护构建流程，不还原或更改引擎行为、ABI、协议或文件格式。

<a id="build-coverage"></a>

## 构建覆盖范围

| 运行环境 | 配置 | 构建目标与检查 |
| --- | --- | --- |
| Windows 2022, MSVC x86 | `msvc-x86` / `Reconstruction` | Python 解释器检查、`bf2_run_checks`、`bf2_editor_run_checks`、`bf2_w32ded`、`bf2_aidll`。有可用的 D3DX 来源时，还构建 `bf2_client` 及插件、OpenAL Soft、`bf2_editor` 及插件。在日志中记录客户端 `BF2.exe`、`RendDX9.dll`、`TextureAtlasBuilder.dll` 和 `BF2OpenAL.dll` 以及编辑器 `BF2Editor.exe`、`RendDX9.dll` 和 `TextureAtlasBuilder.dll` 的 `dumpbin /dependents /imports` 结果，并通过 `mt.exe` 打印 `BF2.exe` 和 `BF2Editor.exe` 的嵌入式清单。 |
| Windows 2022, MSVC x64 | `msvc-x64` / `Release` | Python 解释器检查，`bf2_w64ded` 和 `bf2_aidll` 严格链接，列出 AI 导出项并对比部署副本。有可用的 D3DX 来源时，构建 `bf2_client` 及插件和 OpenAL Soft，在日志中记录 `BF2.exe`、`RendDX9.dll`、`TextureAtlasBuilder.dll` 和 `BF2OpenAL.dll` 的 `dumpbin /dependents /imports` 结果，并通过 `mt.exe` 打印 `BF2.exe` 的嵌入式清单。 |
| Ubuntu 22.04, GCC x64 | `linux-x64` / `RelWithDebInfo` | 严格链接 `bf2`，运行 `dice_py_check_run`，生成 Linux 服务器构建产物。 |
| Ubuntu 22.04 OCI SDK, GCC 15.2 x64 | `linux-client` / `Release` | 原生客户端严格链接及专项检查、运行依赖审查、Qt 安装程序构建与测试、打包后界面冒烟检查，并生成 Linux 客户端应用归档。 |
| Ubuntu 22.04（Windows 打包） | 无 | 运行打包夹具，从两个 Windows 任务按组件生成的 ZIP 组装 Windows 发布包。 |
| Ubuntu 22.04（Linux 打包） | 无 | 组装 Linux 服务器 ZIP，验证客户端归档的校验和、版本和基础环境，分别上传两个 Linux 发布产物。 |

Windows 构建通过仓库的 `vsdevcmd.cmd` 初始化 MSVC。
配置 CMake 前先将 Python 构建到架构专用的输出目录，再显式传入 DLL 和导入库的路径。
Linux 安装 CMake、Ninja、GCC 和 ncurses 头文件，通过 CMake 构建 Python。
编译时无需安装游戏或提供原版二进制文件。

客户端和编辑器的渲染器插件需要 [2005 年 4 月版 DirectX SDK 或 D3DX 替代方案](building.md#d3dx-without-the-directx-sdk)。
两个 Windows 任务都会运行 `Code\Build\dxsdk.cmd <arch> fallback` 检查依赖。
若两种来源均不可用，任务会发出提示，跳过客户端（x86 还会跳过编辑器），只打包服务器。
否则将一并构建并打包这些组件。发布流程中缺失 D3DX 来源会直接导致任务失败，
详见[发布时的 D3DX 检查](#d3dx-in-release-runs)。

Windows 同时发布两个架构的客户端。两者均以 `BF2OpenAL.dll` 的名称附带 OpenAL Soft（见下文）。
x86 客户端从游戏文件夹加载其他原版 32 位组件（D3DX、Bink、PunkBuster）。
x64 客户端**无法使用 PunkBuster**。PunkBuster 只有 32 位 DLL，
要加入要求启用 PunkBuster 的服务器请使用 x86 客户端。x64 编辑器发布包仍在规划中。

若导入列表显示其中任何程序或动态库导入 `NovintHFX.dll`，或 `BF2OpenAL.dll` 导入共享的 MSVC 运行库，
任务都会失败。应用程序清单仅打印到日志。只要存在 `requestedExecutionLevel`，
Windows 就会关闭 UAC 文件虚拟化。原版 `BF2.exe` 没有清单，能够使用该功能。
安装程序须负责确保游戏目录可写。

各托管任务使用单独的工作副本。由于客户端插件输出会占用源码树内的共享路径，
x86 任务按顺序构建客户端及插件、编辑器。编译并行度为 2，以限制内存占用。
CI 不启动游戏服务器、客户端或编辑器，也不进行实际对局。
Python 夹具使用临时回环 UDP 端口，自动化服务器会话严禁使用保留端口 16567。

Windows 客户端在 x86 和 x64 下都执行严格链接。项目协调人使用 MSVC 14.44 和匹配的 `dice_py.lib`
测得两种架构的未解析符号数均为零。此前的 46 个未解析符号来自缺少该库的构建中的 CPython 导入。
`bf2_client_linkcheck` 保留为 `bf2_client` 的兼容构建别名。
x86 服务器也已采用严格链接。协调人使用 MSVC 14.44 和匹配的 Python 导入库测得未解析符号数为零。
`bf2_w32ded_linkcheck` 仍是 `bf2_w32ded` 的兼容构建别名，不生成单独的检查程序。
编辑器在两种 Windows 架构上均须严格链接，其共享客户端引擎所需的语音依赖见[构建指南](building.md#editor)。
新的编辑器链接仍待在虚拟机上验证。`bf2_editor_linkcheck` 是单独的严格链接目标，
标记为 `EXCLUDE_FROM_ALL`，须手动构建。
x86 的 AI 和语音服务器 DLL 保留各自的 `/FORCE` 诊断链接，可执行文件通过严格链接后仍需分别检查其完整性。
引擎中原有的未实现处依然存在，包括 `swiff-native-as-host`、`swiff-host-bodies` 和 `RW-88`。
CI 通过只涵盖上述构建和专项检查。符号完整还原、正式程序启动、载图、加入和实际对局仍需单独验证。
D3DX 可用时，CI 会构建并打包两个 Windows 客户端。x64 编辑器已有目标，CI 暂不构建。
Linux 客户端任务会构建 Vulkan 客户端和图形安装程序，目前没有 Linux 编辑器任务。

<a id="packages"></a>

## 打包方式

`[CHOSEN, not recovered]` 保留各平台现有包名。
[Linux 发行设计](https://github.com/kr4uzi/OpenBF2/issues/36#issuecomment-6932201666)
保留 Linux 服务器 ZIP，另增客户端与安装程序归档。
构建任务按平台和组件分别打包，各组件 ZIP 作为开发用 CI 产物保留，并由它们组装最终发布包。

<a id="release-assets"></a>

### 发布文件

| 文件 | 内容 |
| --- | --- |
| `openbf2-macos.dmg` | `OpenBF2.app` 包含安装助手、启动器及通用客户端（arm64 + x86_64），附带使用说明。 |
| `openbf2-windows-setup.exe` | Windows 安装程序，含安装助手和启动器（kr4uzi/openbf2-setup）及两个客户端。默认仅为当前用户安装，无需管理员权限，可从用户的光盘安装游戏。若已配置签名，发布时会进行签名，见 [Windows 签名](#windows-signing)。 |
| `openbf2-windows.zip` | `x64\` 下的 x64 客户端、`x86\` 下的 x86 客户端、`server\` 下的 x86 专用服务器、`editor\` 下的 x86 编辑器、`licenses\`、`LICENSE`、`README.txt` 和 `build-info.json`。若已配置签名，发布时会为其中的程序和 DLL 签名，见 [Windows 签名](#windows-signing)。 |
| `openbf2-linux.zip` | x64 专用服务器，包括 `bf2`、`libdice_py.so`、`libaidll.so`、`licenses/`、`LICENSE`、`README.txt` 和 `build-info.json`。 |
| `openbf2-linux-x86_64-client.tar.gz` | `OpenBF2/` 下的 Qt 安装程序与启动器、原生 Vulkan 客户端、随包运行库、安装清单、许可证和已核实的来源记录，不含游戏介质或用户档案。 |
| `openal-soft-1.25.2.tar.bz2` | 两个 Windows 客户端中 `BF2OpenAL.dll` 的 LGPL 源码，见 [OpenAL Soft](#openal-soft-in-the-windows-clients)。 |

每个发布文件都附有对应的 `.sha256` 文件。发布版不附带按架构分开的 Windows ZIP、Windows x64 服务器
（PunkBuster 服务器库 `pbsv.dll` 只有 32 位版）、macOS ZIP 或 macOS 服务器。Windows 包目录结构如下。

```text
openbf2-windows/
  （x64/、x86/、server/ 和 editor/ 均附带相应架构的 vcruntime140*.dll 和
   msvcp140*.dll，供程序就地加载 Visual C++ 运行库）
  x64/       BF2.exe, dice_py.dll, RendDX9.dll, SwiffPlayer.dll, BF2Audio.dll,
             TextureAtlasBuilder.dll, aidll.dll, BF2OpenAL.dll, OpenAL-Soft-NOTICE.txt
  x86/       BF2.exe, dice_py.dll, RendDX9.dll, SwiffPlayer.dll, BF2Audio.dll,
             TextureAtlasBuilder.dll, BF2VoipServer.dll, BF2OpenAL.dll, OpenAL-Soft-NOTICE.txt
  server/    bf2_w32ded.exe, dice_py.dll, AIDLL_w32ded.dll, BF2VoipServer_w32ded.dll
  editor/    BF2Editor.exe, dice_py.dll, RendDX9.dll, TextureAtlasBuilder.dll, BF2VoipServer.dll
  licenses/  Python, zlib, Minizip, TinyXML, RSA MD5, GameSpy; libogg, libvorbis, gameswf
             （客户端）; FFmpeg （x64 客户端）; OpenAL Soft （客户端）; ImGui, ImGuizmo （编辑器）;
             Microsoft Visual C++ runtime （每个文件夹）
  LICENSE  README.txt  build-info.json
```

`package_release.py --release windows --packages-dir <dir>` 从 `<dir>` 下四个组件 ZIP 组装该发布包。
脚本递归搜索，各个 CI 产物可以保留单独的文件夹。脚本检查每个 ZIP 的 `.sha256`、
`build-info.json` 中的版本和所有运行文件的 SHA-256，拒绝未知条目。
运行文件放入各自的组件目录。许可证合并到一个 `licenses/` 目录中，
两个组件附带同名许可证时，内容必须完全一致。各客户端的 `OpenAL-Soft-NOTICE.txt`
保留在对应的 `BF2OpenAL.dll` 旁。OpenAL Soft 源码归档必须匹配声明文件中的 SHA-256。
若两个构建任务都提供了副本，则两份必须完全一致。

合并后的 `README.txt` 汇总各组件的说明，包括包内内容、各架构附带的 Visual C++ 运行库、
x64 客户端的 64 位 `d3dx9_25.dll`、仅 x86 客户端可用的 PunkBuster、CD 密钥、各目录的安装命令、
服务器设置、编辑器依赖、链接约定和许可证清单。
`build-info.json` 记录版本、源码 URL、`windows_signing`（`certum` 或 `not configured`，所有组件必须一致）、
各组件信息（目录、组件包、链接约定、Visual C++ 运行库目录），以及各路径下运行文件的 SHA-256。
所有输入都通过验证后才会写入。两个 Windows 任务完成后，`Windows package` 任务在 Ubuntu 上执行打包，
并上传 `release-windows` 产物。发布时还会等待 `Windows installer` 任务，
若该任务执行了签名，则使用其签名后的 ZIP，详见 [Windows 签名](#windows-signing)。

安装应用沿用 OpenBF2 发布版本。在标签或发布流程中，负责构建该应用的三个任务
（Windows 安装程序、macOS 应用、Linux 客户端）会去掉标签开头的 `v`（如 `v0.3.0-rc2` 得到 `0.3.0-rc2`），
再通过环境变量 `SETUP_VERSION` 传给安装程序的发布脚本，Windows 下还会传入 `-Version`。
Windows 会在已安装应用中显示该版本，macOS 将其作为应用版本，Linux 包将其记录在 `release.json` 中。
其他运行不传版本，安装程序使用默认值 `0.0.0-dev`。

`Windows installer` 任务通过安装应用自己的发布脚本（kr4uzi/openbf2-setup 固定版本下的
`windows/build-release.ps1`），使用两个客户端包生成 `openbf2-windows-setup.exe`，
再上传 `release-windows-setup` 产物。其工具链来自该项目的 `ci/fetch-dependencies.sh`，
版本和哈希均已固定，包括微软 2010 年 6 月版 DirectX 再发行包中的 DXSETUP 文件和 Inno Setup。
发布流程必须具备两个客户端，其他流程中若缺少一个则提示并跳过安装程序。
已配置签名时，发布流程会为安装程序及其全部内容签名，详见 [Windows 签名](#windows-signing)。

后续 `Linux package` 任务（`release-linux`）通过 `--release linux` 对服务器执行类似打包。
独立的 Linux 应用产物 `release-linux-client` 由固定版本的安装程序打包工具生成，
详见 [Linux 客户端发行说明](linux-client-distribution.md)。
macOS 发布包为 `macos-app` 任务生成的磁盘映像（`release-macos`）。
安装构建只会把客户端的三个文件复制进应用，因此映像内无法放入构建信息文件。
`--release macos` 会在映像旁写入 `openbf2-macos.build-info.json`，记录版本、安装应用仓库和版本、
通用客户端各文件的 SHA-256、映像的 SHA-256、签名方式、是否完成公证及附加公证票据。
该文件作为 `build-info-macos` 产物保存，不随版本发布。

<a id="d3dx-in-release-runs"></a>

#### 发布时的 D3DX 检查

Windows 发布包需要两个架构的客户端和编辑器。若两种 D3DX 来源都不可用，发布流程会在检查 D3DX 时失败，
标注错误，且不附加任何文件。打包工具未使用 `--allow-missing` 时也会拒绝缺少组件的输入。
发布任务会检查 `openbf2-windows.zip` 是否含有全部四个可执行文件，确保每个文件旁都有
`vcruntime140.dll` 和 `msvcp140.dll`，且不存在 `omitted` 列表。
若以相同包名发布只含服务器的归档，用户将无法从名称发现产品内容已经改变。
D3DX 替代方案已包含在仓库中（`Code/RendDX9Abi`）。若发布时仍缺少 D3DX 来源，
应检查仓库或配置错误（例如 `BF2_D3DX=sdk`）。请修复后发布新标签，重新运行原任务仍会使用同一提交。

其他运行（拉取请求、分支推送、手动触发）在缺少 D3DX 时仍可通过。
`Windows package` 任务会传入 `--allow-missing`。`openbf2-windows.zip` 仅包含构建成功的目录，
README 会注明缺少的组件，`build-info.json` 在 `omitted` 下列出这些组件。
没有客户端时也不附带 OpenAL Soft 源码包。

<a id="per-role-packages-ci-artifacts"></a>

### 按组件打包（CI 产物）

[打包脚本](../Code/Build/package_release.py)要求清单内所有运行文件都存在且非空。
它使用显式清单，不会整目录复制，因此测试程序、导入库、映射文件、PDB 和本地准备的原版配套文件都不会进入包中。
`--omit ROLE` 可重复使用，每次跳过所选平台的一个包，例如 `--omit client`，其余组件仍须提供。
CI 仅在两种 D3DX 来源均不可用时才对客户端和编辑器使用该选项。
每个 Windows 包的可执行文件旁还会附带应用本地的 Visual C++ 运行库（见表后说明），下表仅列出 OpenBF2 文件。

| ZIP 文件名 | 运行文件 | 对应发布包 |
| --- | --- | --- |
| `openbf2-windows-x86-server.zip` | `bf2_w32ded.exe`、`dice_py.dll`、`AIDLL_w32ded.dll`、`BF2VoipServer_w32ded.dll` | `openbf2-windows.zip`、`server\` |
| `openbf2-windows-x86-client.zip` | `BF2.exe`、`dice_py.dll`、`RendDX9.dll`、`SwiffPlayer.dll`、`BF2Audio.dll`、`TextureAtlasBuilder.dll`、`BF2VoipServer.dll`、`BF2OpenAL.dll` (OpenAL Soft) | `openbf2-windows.zip`、`x86\` |
| `openbf2-windows-x86-editor.zip` | `BF2Editor.exe`、`dice_py.dll`, 编辑器版 `RendDX9.dll`、`TextureAtlasBuilder.dll`、`BF2VoipServer.dll` | `openbf2-windows.zip`、`editor\` |
| `openbf2-windows-x64-server.zip` | `bf2_w64ded.exe`、`dice_py.dll`、`aidll.dll` | 无 |
| `openbf2-windows-x64-client.zip` | `BF2.exe`、`dice_py.dll`、`RendDX9.dll`、`SwiffPlayer.dll`、`BF2Audio.dll`、`TextureAtlasBuilder.dll`、`aidll.dll`、`BF2OpenAL.dll` (OpenAL Soft); 没有 PunkBuster，无法加入要求启用它的服务器 | `openbf2-windows.zip`、`x64\` |
| `openbf2-linux-x64-server.zip` | `bf2`、`libdice_py.so`、`libaidll.so` | `openbf2-linux.zip` |
| `openbf2-macos-arm64-client.zip`、`openbf2-macos-x86_64-client.zip` | `bf2_client`、`libdice_py.dylib`、`libaidll.dylib` | 合并到应用程序中，随包发布在 `openbf2-macos.dmg` |
| `openbf2-macos-arm64-server.zip`、`openbf2-macos-x86_64-server.zip` | `bf2`、`libdice_py.dylib`、`libaidll.dylib` | 无 |

这些 ZIP 均未公证。发布流程在打包前会使用 Developer ID 为 macOS 二进制文件签名，其他流程使用临时签名。

Windows x64 客户端文件由 CMake 复制到 `bin_client`。
两个 x64 包都需要原生 `aidll.dll`，专用服务器构建会把同一份 DLL 复制到 `bin_w64ded`。
CI 打印其导出项并比较两份副本。x64 AI 严格链接，MSVC 和运行结果仍待协调人按[构建指南](building.md)所述进行验证。
严禁在 x64 宿主中加载原版 x86 AI。
x64 渲染器静态链接基于 FFmpeg 的 Bink 替代实现，包中除其他依赖声明外还附有 `FFmpeg-COPYING.LGPLv2.1.txt`。

<a id="visual-c-runtime-in-the-windows-packages"></a>

### Windows 软件包中的 Visual C++ 运行库

`[CHOSEN, not recovered]` Windows 映像使用共享 MSVC 运行库（`/MD`）。可执行文件、`dice_py.dll` 和插件共用一个 CRT 堆，因此不能使用静态运行库（`/MT`）。
全新安装的 Windows 缺少 `MSVCP140.dll`。仿照原版把 `MSVCR71.dll` 放在游戏文件夹中的做法，所有 Windows 软件包（两个客户端、两个服务器、编辑器）均将 Visual C++ 运行库放在可执行文件旁，无需安装 Visual C++ 可再发行组件。

- **文件。** 在 Visual Studio 的 `VC\Redist\MSVC\<version>` 下，按包的架构（`x86` 或 `x64`）找到最新的 `Microsoft.VC*.CRT` 文件夹，取其中的 `vcruntime140*.dll` 和 `msvcp140*.dll`。以 x64 的 14.44 为例，包括 `vcruntime140.dll`、`vcruntime140_1.dll`、`vcruntime140_threads.dll`、`msvcp140.dll`、`msvcp140_1.dll`、`msvcp140_2.dll`、`msvcp140_atomic_wait.dll` 和 `msvcp140_codecvt_ids.dll`（x86 没有 `vcruntime140_1.dll`）。`msvcp140.dll` 将部分 C++ 库调用转发给同系列的其他 DLL，所以要整套分发。`Code/Build/ship.ps1` 也暂存同一组文件。Windows 10 和 11 自带 UCRT（`ucrtbase.dll`、`api-ms-win-crt-*.dll`），无需复制。
- **输入。** `package_release.py --vc-redist-dir <VC\Redist\MSVC\version>` 默认使用 `%VCToolsRedistDir%`，VsDevCmd 将其设为与工具集对应的可再发行组件目录。CI 在打包阶段调用 `Code\Build\vsdevcmd.cmd` 并传入该目录。缺少目录，或有 DLL 不属于目标架构的 PE 映像时，Windows 打包失败。DLL 属于运行时文件，`build-info.json` 记录其哈希，并将所用目录记为 `vc_runtime`。发布包在每个组件的目录中保留这些文件，`--release windows` 会拒绝缺少它们的组件。
- **许可。** 按 Visual Studio 2022 许可条款，这些文件属于 Microsoft 的“Distributable Code”（可分发代码）。Visual Studio 的 `Licenses\1033\Redist.txt` 指向当前清单 `https://aka.ms/vs/17/redist.txt`。每个 Windows 包都包含 `licenses/Microsoft-VC-Runtime.txt`，列明文件名、来源和适用条款。

<a id="openal-soft-in-the-windows-clients"></a>

### Windows 客户端中的 OpenAL Soft

`[CHOSEN, not recovered]` 原版 `BF2OpenAL.dll` 是改名后的 Creative 32 位 OpenAL 包装库，x64 进程无法加载。
为统一音频实现，x86 和 x64 两种 Windows 客户端都把未经修改的 [OpenAL Soft](https://openal-soft.org) 构建产物以此名称放在 `BF2.exe` 旁。`BF2.exe` 从包目录启动，Windows 优先搜索应用程序文件夹，所以 x86 客户端也会加载随包附带的 DLL，跳过游戏目录中的原版副本。
默认音频提供程序（“Software Audio”、“Hardware Audio”、“+ EAX”）会加载它。OpenAL Soft 将这些旧设备名映射到默认设备，并实现了 EAX 扩展。“System OpenAL”项仍加载系统已安装的 `OpenAL32.dll`。

- **版本锁定。** `Code/Build/build_openal_soft.py` 记录版本（1.25.2）、发布源码包 URL（`openal-soft.org/openal-releases`）及其 SHA-256。压缩包内容与上游 `1.25.2` 标签一致。脚本拒绝下载其他版本。要改版本，需修改这三个常量。
- **构建。** 各架构分别用 CMake/Ninja 和 MSVC 构建，设置 `LIBTYPE=SHARED`、`ALSOFT_EAX=ON`，静态链接 MSVC 运行库（`FORCE_STATIC_VCRT=ON`、`CMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded`，脚本检查 DLL 没有导入 VC++ 运行库），并关闭 `ALSOFT_UTILS`、`ALSOFT_EXAMPLES`、`ALSOFT_TESTS`、`ALSOFT_INSTALL` 和 C++20 模块。把 `OpenAL32.dll` 复制为 `BF2OpenAL.dll`。CI 依据脚本生成缓存键，按架构缓存结果（`out/build/ci-<arch>/openal-soft`）。
- **LGPL。** 每个客户端包都包含 `licenses/OpenAL-Soft-COPYING.txt` 和 `OpenAL-Soft-NOTICE.txt`（版本、源码 URL 和 SHA-256、构建选项、DLL 替换方法）。`openbf2-windows.zip` 中的声明位于 `x64\OpenAL-Soft-NOTICE.txt` 和 `x86\OpenAL-Soft-NOTICE.txt`。打包程序将实际使用的源码包和对应的 `.sha256` 写到 ZIP 旁。两种架构使用同一份锁定的源码包。Windows 打包作业核对两份文件相同，发布时仅附一份。
- **本地构建。** 打包客户端前，在目标架构的开发者命令提示符执行 `python Code/Build/build_openal_soft.py --arch <x86|x64> --stage-dir <build>/openal-soft --work-dir <scratch> --client-dir <build>/bin_client`。Windows 客户端打包需要这个暂存目录。

每个 ZIP 和发布附件均有对应的 `.sha256` 校验文件。所有平台都用 LF 换行，Linux 的 `sha256sum --check` 也能校验在 Windows 上构建的包。
与包同名的目录内含二进制文件、许可声明、运行说明 README 和 `build-info.json`。后者记录源码提交、源码 URL、链接约定和运行时文件的哈希（Windows 发布包按组件目录分别记录）。
Linux ZIP 条目保留可执行权限位。若解压工具忽略权限位，解压后可能需执行 `chmod +x bf2`。Linux 二进制文件以 Ubuntu 22.04 的系统库为基准，编译器运行库沿用预设默认的静态链接。

`link_contract` 描述可执行文件的链接方式。每个 x86 README 单独标明语音服务器 DLL 使用诊断链接，服务器 README 还标明 AI DLL 的诊断链接。Windows 发布版 README 列出所有这些情形。语音 DLL 由项目重新构建，未再分发原版文件。

打包辅助脚本保留仓库内依赖源码的声明。为分发二进制文件，还在已有的 [libogg 1.3.6](https://github.com/xiph/ogg/blob/v1.3.6/COPYING) 和 [libvorbis 1.3.7](https://github.com/xiph/vorbis/blob/v1.3.7/COPYING) 源码旁恢复了未经修改的上游 COPYING 文件，随客户端一同分发。

这些包需要兼容的 Battlefield 2 1.50 内容和游戏 Python 脚本。
Windows 包含 Visual C++ 运行库，客户端和编辑器还需按实际情况另备 Bink、D3DX25 和 OpenAL 组件。
不要混用重建宿主和原版的引擎插件。请按[构建指南](building.md)配置运行环境，并保留原版游戏映像。

CI 成功后，下列产物保留 14 天，可从 Actions 运行页面下载。分角色 ZIP 对应 `packages-windows-x86`、`packages-windows-x64`、`packages-linux-x64`、`packages-macos-arm64` 和 `packages-macos-x86_64`，Linux 应用程序的输入包为 `packages-linux-client`，发布包为 `release-windows`、`release-linux`、`release-linux-client`、`release-macos`，另有 `build-info-macos`。可用的失败诊断保留七天，编译器控制台输出留在作业日志中。失败的作业不上传包。

在本地构建对应目标后可按下例打包。Windows 下使用已设置 `VCToolsRedistDir` 的 Visual Studio 开发者命令提示符，或传入 `--vc-redist-dir`。

```powershell
python Code/Build/package_release.py --platform windows-x86 `
  --build-dir out/build/local-x86 --output-dir out/packages `
  --revision (git rev-parse HEAD) --repository B2BF/OpenBF2
```

也可选用 `windows-x64` 或 `linux-x64` 及对应的构建目录，Linux 下用 `python3`。从仓库根目录运行，切换平台或源码版本时使用新的输出目录。要从分角色 ZIP 组装发布包，可按下例操作（Windows 两种架构的输出都放在同一目录下）。

```sh
python3 Code/Build/package_release.py --release windows --packages-dir out/packages \
  --output-dir out/release --revision "$(git rev-parse HEAD)" --repository B2BF/OpenBF2
```

测试时可加 `--allow-missing` 打包不完整的组件集，正式发布绝不使用它。

<a id="installing-a-package"></a>

## 安装软件包

请自备 Battlefield 2 **1.50** 安装目录。包内不含游戏内容，也不会下载游戏内容。每个压缩包的 `README.txt` 都列出了对应平台和目录的具体命令。以下流程属于主动选定的打包策略 `[CHOSEN, not recovered]`。

<a id="windows-openbf2-windowszip"></a>

### Windows 的 `openbf2-windows.zip`

1. 将压缩包解压到 `C:\OpenBF2`，得到 `C:\OpenBF2\openbf2-windows`，内含 `x64\`、`x86\`、`server\` 和 `editor\`。每个 DLL 都应保留在对应 EXE 旁，切勿在目录间移动文件。各目录都有对应架构的 Visual C++ 运行库，无需安装可再发行组件。客户端和编辑器的其他依赖见下文。
2. 打开命令提示符，切换到原版游戏安装目录。若运行服务器则切换到 1.50 专用服务器安装目录。选取包含 `mods\`、`python\` 和 `pylib-2.3.4.zip` 的根目录，**不要**进入 `mods\bf2`。

   ```bat
   cd /d "C:\Games\Battlefield 2"
   ```

3. 选用下面对应的命令，把示例中的安装路径和包路径换成自己的。服务器使用下文所述的原有设置。

   ```bat
   "C:\OpenBF2\openbf2-windows\x64\BF2.exe" +modPath mods/bf2 +fullscreen 0
   "C:\OpenBF2\openbf2-windows\x86\BF2.exe" +modPath mods/bf2 +fullscreen 0
   "C:\OpenBF2\openbf2-windows\editor\BF2Editor.exe" +loadMod bf2
   "C:\OpenBF2\openbf2-windows\server\bf2_w32ded.exe" +modPath mods/bf2
   ```

分角色 CI 产物从 `C:\OpenBF2\<package-name>` 按相同方式安装，x64 服务器产物中的可执行文件为 `bf2_w64ded.exe`。
若创建快捷方式，将该命令填入**目标**，游戏或服务器的安装根目录填入**起始位置**。单独构建的 x64 编辑器也用 `+loadMod bf2`，CI 不为其打包。`+modPath` 用于选择模组，不会改变根目录下 Python 文件的位置。
以上步骤不会替换任何原版 EXE 或 DLL。要回到原版，启动原可执行文件或快捷方式即可。不要把原版引擎插件复制进软件包。

x86 客户端和编辑器按需通过工作目录从原版游戏文件夹取得 `binkw32.dll` 和 `d3dx9_25.dll`（x86 客户端还需 PunkBuster 的 `pb\` 文件夹）。编辑器也从那里加载 `BF2OpenAL.dll`，x86 客户端则使用随包提供的 OpenAL Soft `BF2OpenAL.dll`。
Novint Falcon 已归档（`Code/Archive/NovintFalcon`），所有包均无需 `NovintHFX.dll`。
x64 客户端不使用游戏目录中的任何 32 位 DLL。它需要 DirectX 最终用户运行库的 64 位 `d3dx9_25.dll`（见[原生 x64 客户端](building.md#native-x64-client)）。声音使用随包提供的 `BF2OpenAL.dll`（OpenAL Soft，见上文）。x64 客户端没有 PunkBuster，连接要求启用它的服务器时，请改用 x86 客户端。
两个客户端都从原版注册表（为所有用户安装时）或当前用户的 `%LOCALAPPDATA%\OpenBF2\Registry.dat` 读取 CD 密钥（见[客户端注册表文件](registry-file.md)）。
此处已对照代码核对配置，尚未做运行时测试。

<a id="macos-openbf2-macosdmg"></a>

### macOS 的 `openbf2-macos.dmg`

打开磁盘映像，将 `OpenBF2.app` 拖到“应用程序”。应用自带说明，设置助理会引导你完成后续步骤，并启动内置的通用客户端。
发布映像已用 Developer ID 签名、完成公证并装订公证票据。

<a id="macos-per-architecture-zips-ci-artifacts"></a>

### macOS 分架构 ZIP（CI 产物）

macOS 客户端和服务器 ZIP 仅供开发使用，不列入发布附件。

1. 在 macOS 11 或更高版本上，把对应的包解压到 `~/Games/<package-name>`。Apple 芯片选 `arm64`，Intel 选 `x86_64`。
2. 从已有的 Windows/Wine Battlefield 2 1.50 安装目录中复制 `mods/`、`python/` 和 `pylib-2.3.4.zip` 到该目录，与 `bf2_client` 或 `bf2` 并列。若有 `Settings/` 和 `Profiles/`，一并复制。若使用 `admin/` 中的服务器脚本，也复制该目录。保留完整的 `mods/` 目录树，包括 ZIP 和影片。引擎会将游戏路径转为小写，请使用不区分大小写的卷，保留文件和目录原名。随包提供的 `.dylib` 文件保留在可执行文件旁。
3. 在终端使用实际解压出的包名执行下列命令。

   ```sh
   cd "$HOME/Games/openbf2-macos-arm64-client"
   xattr -dr com.apple.quarantine .
   chmod +x bf2_client
   ```

   服务器改用 `openbf2-macos-arm64-server` 和 `chmod +x bf2`。Intel 机器把 `arm64` 换为 `x86_64`。这些 ZIP 一律不公证（发布流程用 Developer ID 签署二进制文件，其他流程用临时签名，具体见包内 README），请保留 `xattr` 这一行。
4. 使用 `./bf2_client +modPath mods/bf2 +fullscreen 0` 启动客户端。新用户档案单独保存在 `~/Library/Application Support/OpenBF2/Profiles/`。复制安装目录中的 `Profiles/` 不会迁移用户档案。要加入服务器，请在 `~/Library/Application Support/OpenBF2/Registry.con` 按下列格式写入自己的 CD 密钥（单反斜杠、不加引号，请保密）。

   ```text
   HKEY_LOCAL_MACHINE\SOFTWARE\Electronic Arts\EA Games\Battlefield 2\ergc = YOUR-CD-KEY
   ```

   请使用自己没有前缀标记的原始密钥，勿使用 Windows DPAPI 的 `x9392` 值。

   要加入 Special Forces 服务器（`+modPath mods/xpack`），还需添加自己的 Special Forces 密钥。缺失该密钥时，客户端会与原版一样静默放弃加入并返回菜单。

   ```text
   HKEY_LOCAL_MACHINE\SOFTWARE\Electronic Arts\EA Games\Battlefield 2 Special Forces\ergc = YOUR-SF-CD-KEY
   ```

   服务器沿用下文的原有设置，再执行以下命令。

   ```sh
   ./bf2 +modPath mods/bf2
   ```

<a id="server-configuration-and-linux"></a>

### 服务器配置与 Linux

1. 从内容根目录（与 `mods/` 和 `python/` 同级）运行，使用服务器原有的 `mods/bf2/Settings/ServerSettings.con` 和 `mods/bf2/Settings/maplist.con`。可指定 `+config path/to/ServerSettings.con` 和 `+mapList path/to/maplist.con` 改用其他文件，路径相对于内容根目录。根据自己的服务器选择设置、地图和端口。自动化服务器测试严禁使用端口 16567，此限制仅适用于本项目的测试，最终用户的服务器不受限制。macOS 上的代理测试还必须使用[离线沙箱](macos-port.md#smoke-configuration)。
2. Linux 下将 `openbf2-linux.zip` 解压到 `~/Games`，得到 `~/Games/openbf2-linux`（CI 产物 `openbf2-linux-x64-server.zip` 也按同样方式安装到其同名目录）。将 1.50 服务器的 `mods/`、`python/`、`pylib-2.3.4.zip` 以及已有的 `Settings/`、`Profiles/` 和用到的 `admin/` 复制进去。使用游戏路径为小写的 Linux 服务器内容。保持 `libdice_py.so`、`libaidll.so` 与 `bf2` 同目录，再执行下列命令。

   ```sh
   cd "$HOME/Games/openbf2-linux"
   chmod +x bf2
   ./bf2 +modPath mods/bf2
   ```

<a id="publishing-a-release"></a>

## 发布版本

1. 将工作流和打包辅助脚本连同要发布的源码一起提交、推送。
2. 创建包含这些文件的发布标签，并为该标签发布 GitHub Release。正式版和预发布版都会触发工作流，仅保存草稿或单独推送标签均不触发。
3. 工作流重新构建该标签对应的提交，待所有平台都成功后，仅附上这些[发布附件](#release-assets)，包括 `openbf2-macos.dmg`、`openbf2-windows.zip`、`openbf2-linux.zip`、`openbf2-linux-x86_64-client.tar.gz` 和 OpenAL Soft 源码包，以及它们各自的 `.sha256`。工作流只下载 `release-*` 产物，验证每项校验和，拒绝任何其他文件，并检查 Windows 包包含两个客户端、服务器和编辑器（见[发布运行中的 D3DX](#d3dx-in-release-runs)）。重新运行发布工作流会替换该版本的同名附件，绝不会创建或修改版本说明。早期版本使用其他名称的附件（分角色 ZIP、`openbf2-macos-app.dmg`）会一直保留，直至手动删除。

[重新运行工作流](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/re-run-workflows-and-jobs)沿用原提交。向默认分支推送打包修复不会改变已有的发布运行，需用新发布标签纳入修复。
手动恢复旧产物时，若校验文件使用 CRLF，只将校验文件转为 LF，用 `sha256sum --check` 验证每个附件，再将附件与校验文件成对上传到现有版本。

构建作业使用 `contents: read`。只有上传附件的作业拥有 `contents: write`，使用内置的 `GITHUB_TOKEN`，无需个人令牌。macOS 签名机密仅存放在 `release` 环境（见下节）。各 Action 均锁定在已验证的发布提交 SHA。发布标签通过环境变量传递，避免直接插入 shell 代码。

这种发布后触发的设计要求允许修改发布附件。若仓库启用不可变版本，请改为在发布前构建并将附件加入草稿。GitHub 禁止向已发布的不可变版本添加或替换附件。参见 [GitHub 的发布事件](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#release)和[不可变版本](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases)。

<a id="macos-signing-and-notarization"></a>

## macOS 签名和公证

发布运行用 Developer ID 签署 macOS 二进制文件并公证磁盘映像。其他运行保留临时签名，不使用任何机密。
当事件为发布版本，或引用是 `v*` 标签时，才算发布运行（见 [build.yml](../.github/workflows/build.yml) 中的 `BF2_RELEASE_SIGNING`）。只有这时 `macos` 和 `macos-app` 作业才使用受保护的 `release` 环境。拉取请求、分支推送和复刻仓库的运行都不使用该环境，无法读取其中的机密。发布运行若缺少机密会直接失败，避免分发临时签名的程序。

`build.yml` 是可复用工作流，需要调用方转交机密才能收到环境机密，因此 `ci.yml` 和 `release.yml` 调用时都传入 `secrets: inherit`。CI 只会在手动针对某个 `v*` 标签触发时为该标签签名，通常通过发布正式版或预发布版来启动。

`release` 环境（Settings > Environments > release）需要以下机密。

| 机密 | 内容 |
| --- | --- |
| `MACOS_CERT_P12` | 导出的“Developer ID Application”证书及其私钥（.p12）的 base64 编码 |
| `MACOS_CERT_PASSWORD` | 该 .p12 的密码 |
| `NOTARY_KEY_P8` | App Store Connect API 密钥（.p8，权限至少为 Developer）的 base64 编码，仅 `macos-app` 使用 |
| `NOTARY_KEY_ID` | 该密钥的 ID，仅 `macos-app` 使用 |
| `NOTARY_ISSUER_ID` | App Store Connect API 密钥旁显示的颁发者 ID，仅 `macos-app` 使用 |

将环境的部署分支和标签限制为匹配 `v*` 的标签。可选择设置必需审核人，此时每次发布运行都要等待两个 `macos` 分支获批，之后 `macos-app` 还需再次获批。

[tools/macos/ci/release-signing.sh](../tools/macos/ci/release-signing.sh) 负责具体操作。它将 .p12 导入临时钥匙串（随机密码，加入搜索列表），并将 API 密钥写入 `RUNNER_TEMP` 下的文件。最后的 `if: always()` 步骤会删除二者。各机密值仅传给实际需要的步骤。

- **独立包**（`macos` 作业）。构建后为 `libdice_py.dylib`、`libaidll.dylib`、`bf2` 和 `bf2_client` 签名，启用强化运行时和安全时间戳。`bf2_client` 还使用 [bf2_client.entitlements](../Code/Build/macos/bf2_client.entitlements)。ZIP 打包时传入 `--macos-signing developer-id`（README 和 `build-info.json` 均有注明）。这些 ZIP 仅作为 CI 产物，不随版本发布，因此不公证。该作业只导入证书，不导入公证密钥，也不向 Apple 提交任何内容。`macos-app` 作业用已签名的客户端文件合并生成应用。
- **应用**（`macos-app` 作业）。安装程序仓库的 `build-release.sh` 接收 `SETUP_SIGN_IDENTITY`（证书的 SHA-1）、`SETUP_ENTITLEMENTS_CLIENT`（上述文件）和 `SETUP_ENTITLEMENTS_APP`（安装程序仓库自己的文件），为动态库、`bf2_client` 和应用签名，启用强化运行时并添加时间戳。随后作业检查映像中的应用（Developer ID、唯一的 Team ID、运行时、时间戳、音频输入权限），为磁盘映像签名、办理公证、装订并验证票据，运行 `spctl -a -t open --context context:primary-signature`，等装订完成后最后写入 `.sha256`。之后写出 `openbf2-macos.build-info.json`（`--macos-signing developer-id`，已公证并装订），作为 `build-info-macos` 产物。

公证状态若不是 `Accepted`，作业就会失败并输出 `notarytool log`。

客户端仅需要 `com.apple.security.device.audio-input` 权限（语音聊天）。它不会在运行时生成代码，也不读取 `DYLD_*` 变量，且两个库的 Team ID 相同，因此可保持库验证开启。专用服务器和库均不授予权限，动态库上的权限声明不起作用。

轮换证书或密钥时，新建 Developer ID Application 证书（或 API 密钥），导出后进行 base64 编码（`base64 -i cert.p12 | pbcopy`），再替换环境机密，仓库内无需改动。只要私钥未泄露，就让旧证书自然到期。撤销证书可能会让 Gatekeeper 拒绝此前用该证书签名的软件。

<a id="windows-signing"></a>

## Windows 签名

发布运行会使用项目的 Certum 代码签名证书（Certum Open Source Code Signing，密钥保存在 Certum 的 SimplySign 云端），为 `openbf2-windows.zip` 和安装包中 OpenBF2 分发的所有 Windows 程序和 DLL 签名。其他运行不签名，也不登录。与 macOS 一样，仅发布运行中的 `windows-app` 作业可使用受保护的 `release` 环境。环境中设有下述机密时会启用签名。若缺少机密，发布预发布版（或对 `v*` 标签手动运行）会给出警告并构建未签名的程序，正式版则在构建前失败。除预发布版外，`release.yml` 也会拒绝 `build-info.json` 未记录 `certum` 的 `openbf2-windows.zip`。事后将未签名的预发布版转为正式版会保留原来未签名的附件，请在设置机密后发布新版本。

所有签名均在 `Windows installer` 作业（`windows-app`）的一次 SimplySign 会话中完成。Certum 未说明能否在两台机器上同时登录同一账号，且每个一次性验证码只能用一次。因此 `windows` 各分支先打包未签名的程序。发布运行中 `windows-package` 等待 `windows-app` 完成，再从已签名的 ZIP 组装发布包。

`release` 环境（Settings > Environments > release）使用以下设置。

| 名称 | 类型 | 内容 |
| --- | --- | --- |
| `CERTUM_OTPAUTH_URI` | 机密 | SimplySign 激活二维码中的 `otpauth://totp/...` URI |
| `CERTUM_LOGIN` | 变量，可选 | 若 URI 标签（`Certum:<login>`）不包含登录名，则填入 SimplySign 登录名 |
| `CERTUM_CERT_SHA1` | 变量，可选 | 证书必须具备的指纹，续期后需更新 |

URI 中含有长期有效的 TOTP 密钥，任何人拿到它和登录名就能以项目名义签名，因此仅将其存为环境机密，还可让该环境的每次运行都需所有者批准。激活证书时保存 URI（二维码只显示一次）。同一二维码也可用 SimplySign 手机应用扫描，两者生成的验证码相同。手动登录和 CI 登录不得使用同一个 30 秒验证码，CI 会等待下一个。

[tools/windows/ci/simplysign.ps1](../tools/windows/ci/simplysign.ps1) 的 `login` 操作安装 SimplySign Desktop（固定版本和 SHA-256，仅在 Asseco Data Systems 签名有效时使用），按 RFC 6238 计算验证码并用 SimplySign Desktop 的 `/autologin` 开关登录。多次输错验证码可能导致 Certum 锁定账号，因此最多尝试三次，每次都用新验证码。脚本等待证书出现在用户证书存储中，再用运行器上最新的 x64 signtool 导出（SimplySign 的密钥提供程序为 64 位）。作业结束时，即便失败也会用 `logout` 结束会话。所有签名均使用 SHA-256 和 Certum 的 RFC 3161 时间戳（`http://time.certum.pl`）。已有有效签名的文件（Microsoft 的 Visual C++ 运行库和 DirectX 安装程序、Qt 的 DLL）保持原样。

- **分角色包。** `package_release.py --sign-windows certum` 验证两个架构的 ZIP，调用一次 [tools/windows/ci/sign.ps1](../tools/windows/ci/sign.ps1) 签署其中所有程序和 DLL。该脚本要求每个由它签署的文件都带有项目证书的有效签名和时间戳。随后按原条目重写 ZIP，更新 `build-info.json` 中的哈希，写入 `windows_signing: certum`、README 说明和新的校验和（产物 `signed-packages-windows`）。`--release windows` 将签名保留到 `openbf2-windows.zip`，并拒绝签名状态不一致的组件。安装程序从这些已签名的 ZIP 中嵌入客户端。
- **安装程序。** 安装项目的 `windows/build-release.ps1 -Sign` 先签署应用目录中尚未签名的程序（OpenBF2.exe、SDL），再签署安装程序以及 Inno Setup 写入其中的卸载程序（使用 Inno 的 `SignTool` 钩子）。应用目录中的每个程序和 DLL 及安装程序都必须有有效签名。`.sha256` 在签名后写入。

Certum 代码签名证书有效期最长 459 天。续期后，若已设置 `CERTUM_CERT_SHA1`，请予以更新。若激活时给出新二维码，也要更新 `CERTUM_OTPAUTH_URI`。SmartScreen 按签名者积累信誉，使用新密钥时初始信誉可能较低。
