<a id="native-linux-vulkan-client"></a>

# 原生 Linux Vulkan 客户端

这项有意选定的设计由[议题 #36](https://github.com/kr4uzi/OpenBF2/issues/36) 跟踪。
目标为 Steam Deck 桌面模式、原版多人游戏和本地机器人。构建设计也涵盖 Linux ARM64。
Windows 与 macOS 保持各自独立的后端。所有新增移植策略均属 `[CHOSEN, not recovered]`，
此项工作不构成新的原版还原结论。

<a id="current-reach"></a>

## 目前已验证的范围

原生 Linux x86-64 客户端可在 Steam Deck 桌面模式下运行。修正地形后，所有者验收了实际观察到的
Operation Clean Sweep 本地机器人试玩，并确认了菜单的整体外观和修正后的光标。
控制台外观已与原版比对，两条截图路径现在都会生成不透明的 PNG。
上游 PR #37 修复前复现了渲染器关闭时的崩溃，修复后在地图中直接 QUIT 和返回菜单后 QUIT 均通过。
下方的验证记录列出了运行情况、局限和辅助夹具。

独立窗口与呈现检查也通过了目视验收。它通过带类型的 DXVK Native 转发层，
对同一套精简 D3D9 接口执行绘制、调整大小与重置、全屏、焦点、相对鼠标捕获及截图操作。
这项边界检查与完整客户端试玩分开进行。多人游戏、重连、切换地图、修复后的长期稳定性、实体手柄、
游戏模式、菜单声音验收及完整 ARM64 客户端仍未验证。

面向引擎的接口子集与完整 DXVK SDK 使用独立的类型。边界层会对照已安装的 SDK 验证结构大小和对齐、
枚举值及固定位宽标量类型。`D3DFMT_FORCE_DWORD` 是未实际使用的枚举大小哨兵，
在两份头文件中的值不同，因此跳过对其值的检查，仍检查枚举大小。
通过受支持的基接口查询 D3D 资源时，引用计数和包装对象的身份保持不变。
代码使用原生 SDK 中稳定的 IID 对象，避免保留对 `__uuidof` 临时结果的引用。
转发库在进程的整个生命周期内保持加载。

共用生成器为 `--d3d9-only` 设置了独立输出目录。D3DX 不转发到 Windows DLL。
共用特效编译器、CPU 运行时及 D3DX 特效外观层现已可在 Linux 上构建，
并通过 SDL/DXVK 设备检查验证渲染输出。可移植 D3DX 辅助函数、SDL 输入和窗口管理、静态插件隔离、
音视频、Python/AI 组件装配以及受保护的配置档案数据均已集成。
共用输入脚本解释器驱动 SDL 宿主，并请求带标签的 PNG 截图。
面向手写场景的 `mark`/`goto` 扩展仍在计划中。已有的还原边界保持不变。
本次工作期间无法访问 IDA/Ghidra 会话。任何新增还原或未知 ABI 契约仍需原始映像的直接证据。

<a id="local-review-scope"></a>

## 本地审查范围

Linux 移植始于 `linux/vulkan-client` 分支上的五个提交，基于上游 `main` 的
`02cc5ac818582689efe3452755f40e5f55edc2c7`。依次涉及数值运算的可移植性，SDL 宿主、输入、
配置档案与插件集成，音视频，DXVK 与可移植 D3DX/特效，最后是构建、启动与验证工具。
审查顺序按依赖关系排列，完整客户端验证适用于这组提交的整体。

随后另有一项宿主与输入重构，给共用代码采用平台中立的名称，并去掉 Linux 经由 Mac 键码转换的中间步骤。
下文的宿主架构介绍了内部 API 的变化及预期的平台特有行为。

用 `git diff origin/main...HEAD` 查看拟议改动，用 `git log --reverse --oneline origin/main..HEAD` 查看审查顺序。
工作区改动已经提交，因此直接运行 `git diff` 无输出。
生成的原生转发文件可与 `tools/macos/gen_d3d9_forward.py` 一起审查。
这些文件是可复现的源码，仓库未签入构建产物。
运行时库、着色器等价性清单、参考内容、基准测试输出和截图都保留在已忽略的 `out/` 中。

上游退出修复、宽屏 HUD/FOV 策略、水面缓冲区保护和 BFHQ 基础工作均从基线继承，无需再次提交。
退出修复已无 Linux 特有的正式代码改动。原生宿主仍使用现有渲染器接口，
这里没有更改网络协议或原版内容格式。Windows/macOS 运行时、完整 Linux ARM64 构建及运行时检查，
以及下文所列更广泛的游戏验收用例均待完成。

<a id="build-the-presentation-check"></a>

## 构建呈现检查程序

使用 64 位 Linux C++ 编译器、CMake 3.21+、Ninja、Python 3、SDL3 开发文件以及与架构匹配的
DXVK Native 安装前缀。配置阶段会通过链接检查后者，无需运行 DXVK。
已测试的依赖为 SDL 3.4.20 和 DXVK Native 3.1.1。

| 源码归档 | SHA-256 |
| --- | --- |
| [SDL3-3.4.20.tar.gz](https://github.com/libsdl-org/SDL/releases/download/release-3.4.20/SDL3-3.4.20.tar.gz) | `f3bb06f55bed9557227a700af2ea62e49497ebdf58037732a731a5fb3ef8581f` |
| [dxvk-native-3.1.1-steamrt-sniper.tar.gz](https://github.com/doitsujin/dxvk/releases/download/v3.1.1/dxvk-native-3.1.1-steamrt-sniper.tar.gz) | `506fa1ea5bb6ce9a89e11436f7ab5191bc0196e8a577e0cf0b16a45bbc9991b7` |

将依赖解压到专用构建目录。`BF2_DXVK_ROOT` 指向解压出的 `usr` 目录，其中包含 `include/dxvk` 和 `lib`。
将 SDL 构建并安装到专用前缀下，也可使用发行版提供的 SDL3 开发包。

```bash
cmake -S /path/to/SDL3-3.4.20 -B out/sdl-linux -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/absolute/path/to/sdl-prefix \
  -DSDL_TESTS=OFF -DSDL_TEST_LIBRARY=OFF -DSDL_STATIC=OFF
cmake --build out/sdl-linux --target install -j4
cmake -S Code/Tests/linux_vulkan -B out/linux-vulkan-window -G Ninja \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DBF2_DXVK_ROOT=/absolute/path/to/dxvk/usr \
  -DCMAKE_PREFIX_PATH=/absolute/path/to/sdl-prefix
cmake --build out/linux-vulkan-window -j4
ctest --test-dir out/linux-vulkan-window --output-on-failure
```

也可在引擎根配置中使用 `-DBF2_LINUX_VULKAN_CHECKS=ON` 加上相同的依赖设置启用这些目标。
默认值为 OFF。图形目标中每个新增的引擎编译单元都设置 `DEDICATED=0`，并强制包含 `BuildConfig.h`。
专用服务器和 Windows 的递归发现机制只会看到受条件编译保护、没有实际内容的编译单元。

最初只用于呈现检查的 SDL 构建使用 `out/linux-vulkan-deps/sdl` 和现有的 `mingw-build` Distrobox。
该构建启用了 X11，因缺少开发依赖而关闭 Wayland 及 XScreenSaver 支持，且没有真正的音频后端。
后来的完整客户端运行环境采用了不同的依赖配置。如下文所述，暂存的 SDL 和 OpenAL 库使用桌面 PulseAudio 服务。
原生 Wayland 和游戏模式行为仍未验证。

<a id="native-effects"></a>

## 原生特效

Linux 复用 `Platform/Gfx/Effect` 及 `Platform/Gfx/Metal/Effect.cpp` 内的 D3DX 外观层，
后者的目录名源于历史沿用。vkd3d 将 HLSL 编译成 D3D9 字节码，MojoShader 反射常量、采样器和预着色器，
无需请求 Metal 输出。构建依赖时会显式禁用 Metal 配置。引擎继续使用 C++14，
这些独立特效库仍要求 C++17。

Linux 使用 OpenSSL 的 SHA-256 和独立的编译器标识。
特效缓存默认位于 `$XDG_CACHE_HOME/openbf2/FxNative`（XDG 路径为绝对路径时），
否则使用 `$HOME/.cache/openbf2/FxNative`。可用 `BF2_FX_NATIVE_CACHE` 覆盖。
导入的原生 `.cfx` 请求封装会在查找前改用当前编译器标识。
原始文件格式和游戏协议不变。macOS 保留 CommonCrypto、Metal 转译及原有缓存位置。

使用与 macOS 编译器相同的固定版本源码，并应用仓库共用的补丁。

| 源码归档 | SHA-256 |
| --- | --- |
| [vkd3d-2.1.tar.xz](https://dl.winehq.org/vkd3d/source/vkd3d-2.1.tar.xz) | `7510146aff2adfb4ae07ab890701a607e5ff7c66e57100cfc9f630ec92eeda6a` |
| [MojoShader ad5dff8](https://github.com/icculus/mojoshader/archive/ad5dff84830c2863c841f4b1f4e3df78c705b383.tar.gz) | `728ff9098115059c4012895b7a85065688c857fdadf9fbc04484fec8c7be3081` |

构建需要原生 Linux C/C++ 编译器、CMake、Ninja、make、bison、flex、patch、Python 3.9+、
pkg-config、WIDL、Perl JSON、Vulkan/SPIR-V 头文件和 OpenSSL 开发文件。
vkd3d 发行归档已含 `configure`。若从 Git 检出，还需要 autoconf、automake 和 libtool 来执行 `autogen.sh`。
脚本不会下载源码或安装软件包。

```bash
python3 tools/linux/build-nativefx.py \
  --vkd3d-source /absolute/path/to/vkd3d-2.1 \
  --mojo-source /absolute/path/to/mojoshader-ad5dff8 \
  --output /absolute/path/to/nativefx-linux --jobs 4
cmake -S Code/Tests/linux_fx -B out/linux-effects -G Ninja \
  -DCMAKE_BUILD_TYPE=RelWithDebInfo \
  -DBF2_FX_NATIVE_DEPS=/absolute/path/to/nativefx-linux
cmake --build out/linux-effects -j4
ctest --test-dir out/linux-effects --output-on-failure
```

构建器在自己的输出目录内复制所提供的源码并应用补丁，记录源码与补丁哈希、编译器版本及参数。
输入不同时会拒绝复用。如任一项发生变化，请选用新的输出目录。
vkd3d 使用原生目标文件并禁用 LTO，这样 C 静态库就无需与使用方采用相同的 GCC LTO 版本。
CMake 通过链接验证依赖兼容性，交叉编译时也一样。构建器本身是原生工具，
构建 ARM64 依赖时需在 ARM64 Linux 系统上运行。

可选的原生着色器复用依赖本地审计，以确认完整和裁剪后的编译输入等价。
此机制与 D3DX 接受条件、着色器配置提升和特效延迟发布互相独立。
用与客户端相同的配置构建 `bf2_fx_equivalence`，随后提供按行分隔的已捕获 `.request` 文件列表、
输出清单路径及 1 至 8 个工作线程。

```sh
cmake --build out/build/linux-client --target bf2_fx_equivalence
out/build/linux-client/Code/Tests/linux_fx/effect/bf2_fx_equivalence \
  /absolute/path/to/request-list.txt /absolute/path/to/equivalence.manifest 2
cmake -S . -B out/build/linux-client \
  -DBF2_FX_EQUIVALENCE_MANIFEST=/absolute/path/to/equivalence.manifest
cmake --build out/build/linux-client --target bf2_client bf2_linux_client_checks
```

生成器独立编译两份输入，拒绝不匹配项，跳过被拒绝的任务，在清单旁写出审计记录。
请使用成功编译过程中捕获的请求。此步骤不会下载游戏资源，也不能证明原版编译器会接受这些请求。
生成的证据保存在专用输出目录。配置的清单会嵌入构建产物，清空 `BF2_FX_EQUIVALENCE_MANIFEST` 即可停用。
只有完整输入、编译器指纹和输出字节码哈希精确匹配才会复用。
证据缺失、过期或不匹配，或可选尝试失败时，都会退回完整编译。
成功生成的字节码存储上限为 32 MiB 和 4,096 条，关闭时会记录保留的数据量和复用次数。
编译器、依赖或配置变更后必须重新审计。更改清单也会改变持久化特效缓存标识，但审计指纹本身不变。

根配置使用 `-DBF2_LINUX_EFFECT_CHECKS=ON` 和相同的依赖路径启用 CPU 检查。
如还要构建需手动运行的 GPU 检查程序，请添加 `-DBF2_LINUX_FX_DEVICE_CHECK=ON`、
`-DBF2_DXVK_ROOT=...` 和 SDL3 安装前缀，再运行下列命令。

```bash
out/linux-effects/bf2_linux_fx_device /absolute/path/to/private-test-effect-cache
```

该程序打开一个隐藏的 64×64 SDL 窗口，创建真实的 D3DX 特效，绑定纹理，两次更改颜色参数，
从 DXVK 回读结果像素，并检查渲染状态是否恢复。它还检查带有另一后端标识的导入请求。
程序需要可用的图形会话和 Vulkan 驱动，因此有意排除在默认 CPU CTest 套件之外。
此过程不涉及游戏内容、服务器或套接字。

现有的 `BF2_HITCH_TRACE` 插桩也会记录 Linux 特效请求、等待编译器的时间及设备着色器创建过程。
Metal 专用类别仍未使用。这些计时数据不能代表 GPU 时间戳或 DXVK 管线耗时。
共用预热计数器与外观层一起构建，但 Linux 尚未接入客户端级预热流程。

本次检出的验证结果为四项 CPU 与转发综合 CTest 均通过，含 169 条共用运行时断言。
使用 GCC 14.2 单独构建和通过根项目使用 GCC 16.2 构建时均通过。
集成后，根项目 `bf2` 严格链接及 `dice_py_check_run` 也通过。
GPU 检查在 RADV VANGOGH 26.2.5 上通过，得到了预期 BGR 像素 `(191, 128, 64)`
与 `(64, 32, 191)`，状态已恢复。特效缓存冷启动和复用两次运行均通过，请求跟踪先记录编译，随后记录缓存命中。
复用时 DXVK 报告无法读取着色器缓存头，因此该次运行只证实了特效缓存复用，无法证明 GPU 缓存已完全预热。
这些初步检查早于下文记录的完整客户端菜单与本地地图验证。

共用 CPU 夹具中已过时的中止预期已更新为当前文档规定的 `Refused` 异常契约。
正式代码中的拒绝行为保持不变。

<a id="build-and-run-the-full-client"></a>

## 构建并运行完整客户端

`linux-client` 预设使用原生 x86-64 或 ARM64 编译器。
请提供架构匹配的 DXVK Native 及上文所述特效编译器依赖。

```sh
cmake --preset linux-client -B out/build/linux-client \
  -DBF2_DXVK_ROOT=/absolute/path/to/dxvk-prefix \
  -DBF2_FX_NATIVE_DEPS=/absolute/path/to/nativefx-linux
cmake --build out/build/linux-client --target bf2_client -j 6
cmake --build out/build/linux-client --target bf2_linux_client_checks -j 6
```

`tools/linux/Containerfile` 提供构建所需软件包。引擎和可移植辅助代码的编译单元保持 C++14，
现有的独立特效编译器和运行时目标使用 C++17。
可执行文件、`libdice_py.so` 和 `libaidll.so` 写到构建目录中的 `bin_linux`。
`bf2_client.build.json` 记录链接后二进制文件的哈希、编译器、架构及源码状态。

Linux 使用 `host::ClientHost` 的 SDL 实现。macOS 上由 Cocoa 实现同一契约。
Linux 从不定义 `__APPLE__`。原生 ELF 插件各自与自身的宿主服务全局变量预链接。
私有 COMDAT 签名也会重命名，防止跨映像合并插件析构函数和 RTTI。
一项由一个宿主和两个插件组成的运行时夹具会检查这种隔离。

<a id="shared-host-and-input"></a>

### 共用宿主和输入

`Platform/Host/ClientHost.h` 在 `dice::hfe::host` 中定义应用、窗口、光标、剪贴板和输入契约。
`CocoaHost.mm` 与 `SDLHost.cpp` 提供私有后端实现。`rendererWindowHandle()` 在 macOS 上借用内容视图
`NSView*`，在 Linux 上借用 `SDL_Window*`。Cocoa 专用测试钩子和原生检查留在 macOS 后端。

宿主键盘事件携带 BF2 现有的 DIK 物理键码，UTF-16 文本单独传入。
SDL 扫描码直接映射到 DIK。`MacKeyMap` 只处理 Apple 的 kVK/ISO/JIS 转换，包含现有 Mac F13–F15 策略。
共用按键元数据提供 Win32 消息码和备用标签，macOS 会覆盖 Option/Command/Clear 对应项。
布局字符查询接受 DIK，共用设备和菜单代码不再借助 Apple 键码中转。

`NativeInputDeviceManager`、`NativeKeyboardDevice`、`NativeMouseDevice` 与
`NativeGameControllerDevice` 保持引擎接口、工厂 ID 及采样行为。共用窗口消息适配器接收规范化后的事件。
Cocoa 在分派前规范化退格键、小键盘回车和 Command 快捷键。Ctrl+C 仍为 U+0003，不会当作回车。
Linux 用 Control 处理快捷键，Super 不充当 Command。保存的绑定和具名输入脚本命令含义不变。
测试脚本的数字键码取决于后端。Linux 的 `key 0xNN` 现在直接指 DIK，macOS 保留 kVK。
跨平台脚本请使用具名按键。仓库的 Linux 脚本均不依赖以前的 Mac 数字键码。
Linux 展开文本时搜索全部 256 个 DIK，包括可打印的扩展小键盘键。
这些是议题 #36 下有意进行的原生宿主改动，已还原的布局、网络协议及内容格式均不变。

宿主与输入重构的验证结果如下。

- GCC 14 客户端严格链接和集成检查通过 33 项，在 x86-64 上跳过 1 项已有的 binary128 检查。
  `linux_host_script_layout` 让真实解释器使用合成键盘布局，可打印字符只出现在
  DIK 141、179 和 Shift+181。
- 原生专用服务器和 `dice_py_check` 目标使用现有 Distrobox 工具链构建成功。
  此项检查不代表已重新测试专用服务器或 Python 的运行时。
- 可移植键位表、Cocoa 文本与窗口消息夹具作为 AArch64 二进制程序在 QEMU 下通过
  （GCC 14.2、QEMU 10.0.13）。结果只覆盖 CPU 边界，未验证 ARM64 图形功能。
- 客户端运行 `20261116T181350Z-6e760c6c` 加载了 Operation Clean Sweep，
  完成出生、输入并编辑控制台命令、按小键盘回车、步行和转向、断开连接及在游戏菜单内确认 Quit。
  运行 76.19 秒后以 0 退出，跟踪 2,187 帧，RSS 峰值 781,512 KiB。
  该次使用复制的内容、端口 16698、1280×800、`+restart 1`、已保存的八重采样设置和显式启用的脚本输入。
  已检查控制台和移动截图。因同时有编译任务，此次只作功能检查，无法用于性能比较。
  后来新增的扩展键搜索由上述解释器回归检查覆盖。
- [CI 运行 43982705017](https://github.com/kr4uzi/OpenBF2/actions/runs/43982705017)
  对应 `471975829b86ea8584af041efecf6fbb6588ad3e`，通过了 Windows x86/x64 和 macOS 两种架构的构建任务，
  包括客户端和服务器链接及各自配置的映像检查，还通过了 Windows 汇总和 macOS 通用应用构建、测试与打包。
  原生着色器等价性辅助工具已排除在引擎源码发现范围之外，仅属于特效编译器目标。
  这些构建结果不能证明 Windows/macOS 的游戏体验已通过验收。
- 未测试实际键盘布局变化、界面重新绑定和实体手柄行为，也未重新进行人工焦点及捕获审查。
  合成测试覆盖共用焦点规则和鼠标捕获后的消息规则。

日志为 `out/linux-vulkan-client/host-refactor-final-checks.log` 和
`out/linux-vulkan-server-check/host-refactor-distrobox-build.log`，ARM64 夹具产物位于
`out/linux-audio-agent/native-host-arm64/`。宿主测试钩子保留 `macos-client-window`，
脚本输入保留 `client-test-automation-replaced`，Cocoa 激活和全屏变通措施保留 `macos-options-validated`。
此项重构未撤销这些边界中的任何一个。

GCC 构建会为重建的原生映像禁用去虚拟化。现有 C++ 接口用于访问显式传入自身指针的表，
否则 GCC 会把一处夹具调用优化为 `__cxa_pure_virtual`。构建客户端需通过原生 ABI 和已保存分派检查。

配置档案和实例锁使用 `$XDG_DATA_HOME/OpenBF2`，备用路径为 `$HOME/.local/share/OpenBF2`。
受保护的密码和 CD 密钥沿用原生 `OBF2` 第 1 版加密数据块格式，使用带填充的 AES-256-CBC 和 HMAC-SHA256。
随机生成的 64 字节密钥保存在 `ProtectedData.key` 中（权限 0600）。
Linux 使用 OpenSSL，保留原生实现遇到 Windows DPAPI 数据块时的解码失败路径。
测试使用合成凭据和独立目录。

验证时只能针对单独复制的内容运行。当前本地副本是 `out/linux-vulkan-content`，
包含 `mods`、`python`、`Settings`、`pylib-2.3.4.zip` 和 `00000000.256`，
不含所有者的配置档案和 Windows 二进制文件。
其中 `.openbf2-linux-test-content.json` 记录来源及测试端口，复制的
`mods/bf2/Settings/ServerSettings.con` 选用端口 **16697**。
启动器检查端口是否空闲，检查已保存的默认档案服务器配置，并通过 `+port` 显式传入端口。
它绝不允许使用 16567。原始安装保持只读。

```sh
python3 tools/linux/client.py out/build/linux-client/bin_linux/bf2_client \
  --content out/linux-vulkan-content \
  --state out/linux-vulkan-client-state \
  --purpose 'Menu: check labels, navigation, clipping, colors, input alignment and audio'
```

`--runtime /absolute/path/to/private/lib` 添加匹配的运行时库目录。
本地 Deck 验证使用 `out/linux-vulkan-runtime/lib`，其中含此次构建的 SDL3、JPEG、OpenAL 库及缺少的依赖。
`tools/linux/stage-runtime.py` 记录软件包版本和哈希值，不替换系统 libc、C++ 运行时或图形驱动。
该本地 Distrobox 运行时使用 `SDL_AUDIODRIVER=pulseaudio` 和 `ALSOFT_DRIVERS=pulse`。
播放设备检查通过桌面服务完成，未打开麦克风。

每次启动都会打印本次运行在 `out/linux-vulkan-client-runs` 下的目录。
按 F12 会将 PNG 截图请求排入队列，保存到本次运行的 `captures` 目录。
渲染器在 Present 前保存实际交换链后台缓冲区，并在 `captures.jsonl` 和卡顿跟踪中记录成败及回读时间。
帧摘要的常规帧耗时分布排除截图帧。`--seconds N` 限制诊断运行时长，超时会记录，不算正常关闭。
`--warm-cache PATH` 复用先前缓存，`--detail detailed` 启用 DXVK 诊断叠加层。
GPU 耗时及未经测量的上传和等待归因仍未知。
`--skip-intros` 选择现有 `+restart 1` 路径，便于重复诊断菜单。
该路径也会跳过片头触发的 Bink 声音初始化，无法验证影片音频。
验收音频时请正常启动，做比较时分开处理这两条启动路径。
`--singleplayer-map Operation_Clean_Sweep` 请求现有的命令行本地机器人路径，
使用 `sp1`、16 人和已保存的默认离线档案。复制的该地图 `server.zip` 中必须含有
`GameModes/sp1/16/GamePlayObjects.con`，并沿用已验证的测试端口。此选项不改变已保存的视频设置。
首次必须手动离线登录以创建本地档案，启动器不会转发账号密码。
启动器管理客户端进程组，在退出或中断时清理后代进程。
每次运行只记录一个客户端进程，切换模组后重新启动需要单独验证。

菜单验收检查文字可读性、导航和设置、图像颜色及混合、输入对齐、背景和按钮音效、转场及保存的截图。
启动、编译和测试成功均不能代替此项验收。

<a id="human-window-and-presentation-review"></a>

## 人工审查窗口与呈现效果

在此工作区中，使用现有容器启动已构建的检查程序。

```bash
distrobox enter mingw-build -- python3 tools/linux/presentation.py \
  out/linux-vulkan-window/bf2_linux_presentation \
  --purpose 'Moving RGB triangle and all four white edges stay visible; resize, fullscreen and focus must not freeze or offset input.' \
  --power-note 'Record plugged-in/battery status, power limit and display refresh rate'
```

本测试不使用游戏内容、网络或服务器端口，不会接触参考安装，也不会影响 `out/hud-widescreen` 下的宽屏工作。
之后的所有客户端或服务器测试都必须使用复制的内容根目录，并明确选用 **16567** 以外的空闲端口。

请手动执行以下检查。

1. 确认初始客户区为 1280×800，红绿蓝三色三角形在移动，四条边均有白色标记。
   留意裁切、颜色错误、撕裂和闪烁。
2. 反复调整大小。确认标记紧贴新边缘且动画仍响应流畅。
3. 按 **F11** 进入和退出全屏，最小化再恢复窗口，将焦点移出再移回。
4. 按 **F6** 启用相对鼠标捕获。失去焦点时会释放捕获，可按 F6 再次启用。
   确认释放和退出后指针正常恢复。
5. 遇到每种异常状态时按 **F12** 保存 BMP，再按 **Escape** 退出。
6. 记录观察结果、运行 ID 和截图帧号。新构建须结合画面和计时证据审查后，才能完成人工验收。

设备、重置、截图或呈现失败时进程返回非零状态码。
`--frames N` 仅限制测试帧数，不能据此认定验收通过。

<a id="standalone-presentation-captures-and-profiling"></a>

## 独立呈现检查的截图与性能分析

每次调用都会创建 `out/linux-vulkan-runs/<UTC timestamp>-<unique id>/`，内容如下。

- `run.json` 记录二进制哈希、源码提交和工作区改动状态、架构、启动时间、设置、
  相关环境、缓存状态、驱动和电源备注及进程结果。
- `frames.csv` 记录共用 SDL 时间戳、帧间隔、CPU 绘制、呈现和回读耗时、截图标记、
  尺寸及进程 RSS 峰值。Present 耗时测的是 CPU 时间，不能代表 GPU 时间。
  RSS 是历史最高值，不能代表当前内存用量。
- `events.log`、DXVK 日志及 `frame-<number>.bmp` 截图通过运行 ID、帧号和同一 SDL 时钟关联。
  该时钟从 SDL 初始化时开始计时。
- `summary.json` 记录间隔分布和卡顿行。常规间隔摘要排除启动阶段及含截图回读的间隔，
  原始 CSV 仍保留这些记录。

默认的轻量运行不显示 DXVK HUD。`--detail detailed` 启用 HUD 的设备、计时、管线和编译器以及资源计数器。
请与其他条件相同的轻量运行比较，采集循环本身也有测量开销。
`--warm-cache <previous-run>/cache` 复用该缓存。省略时，DXVK 和 Mesa 都会得到全新的空缓存目录。
复用的缓存内容记录为未经验证，不假定已充分预热。

此初步检查尚未确定 GPU 时间戳、CPU 调用栈、上传耗时及同步开销归因。
若要深入调查 GPU，请使用运行记录里的命令、目录和环境，在 RenderDoc 下捕获同一可执行文件，
再脱离 RenderDoc 重跑。记录外部跟踪文件名及运行 ID。下文的本地调查使用 RenderDoc 1.46，
构建无需依赖它。记录画面问题时应包含观察到的缺陷、相关计时或资源证据、疑似原因、建议改动和可重复执行的验证步骤。

<a id="full-client-captures-and-profiling"></a>

## 完整客户端的截图与性能分析

`tools/linux/client.py` 为每次运行单独写入 `out/linux-vulkan-client-runs/<run-id>/` 目录。
其中 `run.json` 记录可执行文件、源码及构建状态、调用方式、复制的内容、独立档案位置、缓存及插桩设置、
持续时间与退出原因。`client.log` 包含启动和运行诊断，`bf2_client_d3d9.log` 记录 DXVK 所选设备、驱动与呈现参数。

清单在每次运行前后为允许列表内已保存的 `VideoSettings` 命令生成快照，
与请求的尺寸和 DXVK 呈现器的实际证据分开记录。已保存的设置不能证明哪些设置真正生效。
可用的 sysfs 电源字段包括交流供电或电池状态、CPU 调频策略、GPU 策略及带单位的功率上限。
缺失的字段仍记为未知。启动器不读取账号或密码文件。图形覆盖配置通过哈希识别。
缓存文件数量和大小只描述内容，不保证每个着色器或管线均已预热。

`hitches.log` 使用共用卡顿跟踪器的单调时钟，从跟踪器初始化时开始计时。
`F` 行记录帧间隔、是否处于游戏内及主循环六个阶段的实际经过时间
（pre、update、script、objects、render 和 tail）。`R`/`B` 行描述特效请求和构建，
`N` 行关联脚本标签和截图事件。这里记录的是 CPU 侧包含等待的实际耗时，不能代表 GPU 计时或 CPU 采样栈。

PNG 文件和 `captures.jsonl` 位于 `captures/` 下。截图记录包含 Present 计数、标签、成败及回读和编码耗时。
`summary.json` 的常规分布排除首个间隔和截图间隔，同时保留所有超过 50 ms 的间隔。
它不会排除首帧之后的启动过渡过程，也不能据此认定运行测到的是稳定游戏阶段。
人工观察应注明运行 ID 和截图文件名。`run.json` 用不同字段区分定时诊断退出、正常退出和用户中断。

<a id="linux-arm64"></a>

## Linux ARM64

图形边界不预设 x86 调用约定或指针宽度。它需要 64 位 Linux 工具链，并检查原生 D3D 布局。
在 Linux ARM64 上采用相同的配置命令，搭配针对 ARM64 构建的 SDL3 及 DXVK Native。
下载的 Steam Runtime DXVK 二进制文件为 x86-64 版本，不得在 ARM64 上复用。
若从源码构建，固定版本的 DXVK 提供 `native_sdl3`、`native_sdl2`、`native_glfw` 和 `enable_d3d*`
等 Meson 选项，见其[构建定义](https://github.com/doitsujin/dxvk/blob/v3.1.1/meson.build)
与[选项](https://github.com/doitsujin/dxvk/blob/v3.1.1/meson_options.txt)。

Linux 客户端映像通过 `BF2_NATIVE_X87` 选择现有数值适配器。
Linux ARM64 的 binary128 `long double` 和 Apple ARM64 的 binary64 一样，选用软件实现的 80 位运算。
直接使用宿主类型会改变中间结果的舍入。原生与软件 x87 差分检查和 BitStream 边界检查已在 x86-64 上通过，
包括对 binary64 和 binary128 的格式选择检查。
binary128 构造函数现在直接转为软件 x87 精度，省去先缩窄到 `double` 的步骤。
GCC 14 构建的 AArch64 二进制文件在 QEMU 下通过了涵盖全部四种舍入模式的 33,344 项 GCC 参考转换、
直接转换边界、数值和 BitStream 检查以及原生已保存分派和虚函数表夹具。
这些只是特定交叉构建与模拟运行的结果。尚未验证完整的 ARM64 客户端和依赖包、
实体 ARM64 图形运行环境或游戏体验。复用 macOS ARM64 代码无法证明 Linux ELF 加载、
插件 ABI、图形驱动行为或游戏体验符合要求。请勿将此阶段描述为已验证支持 ARM64。

<a id="validation-record"></a>

## 验证记录

以下验证在 Linux x86-64 上进行，完整客户端使用 GCC 14.2，独立检查和服务器使用 GCC 16.2。

- `bf2_linux_presentation` 与 `bf2_linux_forward_contract` 的 C++14 严格链接通过，
  单独构建和使用根项目 CMake 选项均成功。
- 生成的原生源码一致性检查及 SDK 所有权和转发检查通过。
- 在 `BF2_LINUX_STATIC_RUNTIME=OFF` 下，`bf2`、原生 `libaidll.so`、`libdice_py.so` 及
  `dice_py_check` 的独立 `linux-x64` 构建通过。Python 检查运行成功，覆盖 40 个内置项、指针往返、
  zlib 和临时端口上的本机环回 UDP。
- Python 语法、采集摘要百分位数检查和 `git diff --check` 均通过。
- 原生完整 `bf2_client` 严格链接通过。32 项 Linux 集成 CTest 中 31 项通过，
  仅适用于 binary128 的转换检查在 x86-64 上按预期跳过。
  覆盖范围包括 ABI 分派、插件隔离、转发、特效、D3DX、宿主与脚本输入、音频生命周期与拒绝路径、
  受保护的配置档案、混合大小写资源归档、启动器生命周期、原生与软件数值边界、运行时图像几何、
  光标可见性、经审计的着色器复用与回退、抗锯齿探测汇编基准和打包的特效颜色。
  binary128 检查已在 AArch64 QEMU 下单独通过。
- 真机 D3DX 检查通过，覆盖托管和默认纹理、立方体和体纹理的多级渐远层传输、BC1、
  多重采样解析、PNG/JPEG 往返、渲染到表面、网格法线及线条像素。
- 现有数值套件使用 Linux 原生选择后通过，含原生及软件 x87 各 1,120,088 项检查，
  每种模式各 651 项可移植检查和 11 项 BitStream 边界检查。
  这些检查在 x86-64 上运行，无法证明 ARM64 的执行情况。
- 音频验证解码了共 3,396 帧的菜单影片，并将输出与 FFmpeg 比较，影片音频信噪比达到 135 dB。
  生命周期和失败测试在 AddressSanitizer 下也通过。两部菜单影片的第 1、30 和 100 帧都与
  FFmpeg 解码的 YUV 完全一致，并生成了具有灰度变化的 RGB 图像。直接打开 Bink 文件现已共用 Linux
  不区分大小写的路径解析器，修复了跳过 `Dice.bik`、`Legal.bik` 和 `Intro.bik` 的问题。
  手动目标 `bf2_linux_bink_path_check` 针对所提供影片的常规运行及 AddressSanitizer 运行均通过。
  不同大小写和分隔符形式解码结果相同，文件缺失、存在歧义或无效时均失败。
- 完整客户端运行 `20261115T230948Z-cec6bcc2` 到达欢迎页与菜单绘制循环，记录 4,374 帧。
  60 秒诊断定时器结束了该次运行，退出码 0 无法证明正常退出。
- 另一次使用干净档案的运行 `20261115T231801Z-63f7442c` 截取欢迎画面，并通过共用脚本退出。
  耗时 9.94 秒，共 552 帧，退出码为 0，未超时。PNG 为 `captures/present-00000514-menu-start.png`。
  截图回读和编码耗时 137.15 ms，第 514 帧不计入常规帧分布。帧间隔中位数为 10.00 ms，p99 为 12.98 ms。
  运行包含启动和影片过渡，首帧后的间隔达 609.70 ms，不能作为菜单稳定阶段或游玩的基准。
  进程 RSS 峰值为 255,284 KiB。此阶段尚待目视验收。
- 使用已保存的高画质设置重复启动后发现 `FSQuadDrawer` 技法失败。
  共用验证器在 Linux 上错误要求 Metal 输出，现改为仅在 Metal 上要求 MSL。
  真机回归检查在保留的修复前归档上失败，修复后通过，覆盖新建、缓存和导入的技法、像素及状态恢复。
- 使用已保存档案的冷启动 `20261115T233839Z-6e4f153a` 及复用缓存的运行
  `20261115T233945Z-1816476f` 都截取登录画面并正常退出。前者编译 21 个特效，后者特效缓存命中 21 次，
  先前 DXVK 断言未复现。冷启动耗时 10.54 s，共 552 帧，中位数 10.01 ms，p99 为 14.78 ms，
  RSS 峰值 290,464 KiB。复用缓存耗时 9.53 s，共 612 帧，中位数 10.00 ms，p99 为 13.91 ms，
  RSS 峰值 177,512 KiB。首帧后不含截图的最大间隔从 600.84 ms 降至 98.66 ms。
  这两次短时运行含启动及影片过渡。sysfs 报告交流电已接入，CPU 为 powersave，GPU 为 auto，
  功率上限 15 W。GPU 执行时间仍未知。此阶段尚待人工验收菜单。
- `20261115T234023Z-4ec01ca4` 通过脚本选择离线账号，进入主菜单并截图，811 帧后正常退出，
  但发现影片背景为整片灰色。矩形的 `m_new_shape` 标记未初始化，导致影片和其他动态加载图像未生成几何数据。
  Linux 调用方现按议题讨论过的策略将其初始化为 false，已还原的构造函数及其他平台保持不变。
  正式 `loadMovie` 回归检查在修复前失败，修复后通过。保留已有的 `swf-runtime-image-owner` 生命周期边界。
- 转发的 D3D 纹理与面向引擎的子集类型不共享 C++ RTTI 类型标识。
  D3DX 辅助函数查询类型时现使用 `GetType` 和公开纹理接口，修复了菜单 DDS 图像加载后的默认多级渐远纹理生成。
  GPU 回归检查覆盖 2D 填充、立方体全部面、体纹理过滤和生成的 BC3 DDS 多级渐远纹理。
  实际复制的 `blank.png`/`playNow.png` 资源现在可成功加载。
- 修复后运行 `20261116T054851Z-2cc2d829` 截取了影片背景及加载好的 Play Now 图像，
  在 315 帧后正常退出。此次以 `+restart 1` 跳过片头，未验证影片音频。
  图像为 `captures/present-00000304-main-menu.png`。随后为所有者打开了不限时的正常审查运行
  `20261116T054930Z-fb43aa12`。所有者反馈菜单外观不错，但普通和忙碌光标都没显示。
  音频仍待验收。此前审查提示指向的窗口当时已经关闭。
- 加载光标时，现在会先解析磁盘上的实际路径大小写，再打开文件。
  菜单请求小写路径，而复制的资源含 `FlashMenu/Cursor`。此前加载失败导致菜单每帧都隐藏光标，
  移动鼠标则会短暂显示系统指针。使用 SDL 虚拟后端的回归检查在修复前失败，修复后通过，
  覆盖普通及忙碌图像、热点、Windows 分隔符、不移动时的可见性、显式隐藏及恢复。
  此改动采用议题中已讨论的 Linux 资源路径策略。
  所有者在 `20261116T061149Z-384ff578` 中确认光标可见，忙碌动画未单独审查。
- 在 `20261116T054930Z-fb43aa12` 中，所有者选择 Operation Clean Sweep，
  进度到达“Optimizing shaders”，几何体 62%。原生编译器因临时寄存器过多拒绝 `skinnedmesh.fx` 中的
  `vsFullMRTtangent`，随后缺失 `DrawShadowMap` 技法引发致命错误，进程以状态码 1 退出。
  启动器没有超时。在隔离的离线 Wine 前缀下，使用原版 D3DX 编译器可编译捕获的完全相同的源码、
  宏定义和包含文件。该比较只提供编译器证据，Wine 的 D3D9 验证器无法证明原生 Windows 设备会验证通过。
  原生编译器分配失败是由于补丁 0009 比较了标量常量值范围外的未初始化字节，使相同的矩阵相对加载无法复用。
  补丁 0016 只按标量宽度比较已声明的分量，保留带符号零和 NaN 载荷等位级差异。
  原先失败的双骨骼着色器所需临时寄存器从 33 个降到 10 个，单骨骼变体从 32 个降至 9 个。
  两者都能用请求的 `vs_1_1` 头编译，但仍超出该旧规范的指令槽上限。
  仅凭编译无法证明严格符合 D3D9 规范或能在 DXVK 上正常渲染。
  此次运行的 5,071 条主循环帧记录都出现在加载地图前，未测量加载循环或游戏过程。
- 应用补丁 0016 后，先前失败的完整请求能编译出 116 条着色器记录及 21 个技法。
  合成的相对加载回归检查在旧编译器上失败，修复后通过。
  使用非对称矩阵及改变的索引对时，DXVK 回读也通过，BGR 依次为 `(76,62,66)` 和 `(69,55,57)`。
  这验证了算术运算与真实设备路径，未声称严格符合旧版指令槽限制。
- 所有者运行 `20261116T061149Z-384ff578` 完成地图加载，进入游戏循环，随后正常退出。
  共 315.30 秒，跟踪 17,323 帧，RSS 峰值 924,436 KiB。
  所有者反馈着色器优化期间长时间停顿，并发现地形透明和几何问题。
  加载帧 2149 持续 123.310 秒，其中特效请求用时 113.158 秒。
  1,465 个请求中有 1,358 个同步编译，生成的 `rashaderbm` 特效占 94.408 秒。
  请求时间包括捕获、查找、预处理、编译、反射和发布，不能视作纯编译器 CPU 时间。
  设备着色器创建耗时 0.286 秒。GPU 执行和管线耗时仍未知。
  编译器标识更改后，先前的特效缓存项按预期失效。
- `20261116T062025Z-f4389a44` 复用未变的构建及缓存，命中缓存 1,441 次，命中已缓存的拒绝 42 次，
  编译次数为零，特效请求耗时 1.081 秒。启动及自动加载地图占据首帧的 13.268 秒，
  随后在 Join Game 处等待，直到诊断超时。这段等待不计入加载时间。
  冷启动时手动操作菜单，热启动时用 `+restart 1` 和命令行开服，两次总时长无法作受控基准比较。
  冷启动编译的每个特效键在复用时都命中。
- 渲染器截图 `20261116T062804Z-420677b0/captures/present-00003488-terrain-spawn.png`
  显示玩家在 MEC Control Center 成功出生，但地面缺失或错位，可见下方水面。
  在隔离的 Proton 环境中以相同地图、队伍、区域和端口 16697 运行原版游戏，
  `out/linux-wine-comparison/retail-game-control-center.png` 显示地面完整。
  相机位置不同，这些截图只能用于诊断，尚未匹配视角或验收为视觉基准。
  两个画面都有偏白的植被，尚未独立证实是回归问题。
  参考安装及档案数据未经修改。后续诊断启动依所有者要求使用 `+restart 1`，
  影片音频验收仍需正常启动。
- `20261116T071445Z-7d7a1237` 的 RenderDoc 帧将问题场景保存在
  `out/linux-host-agent/renderdoc/captures/native_frame3189.rdc`。
  代表性地形顶点与捕获着色器的位置计算结果相差不超过 0.0001221 个裁剪空间单位。
  早期及最终渲染阶段对应顶点逐位相同。像素 `(850,360)` 处，地形事件 1544 在深度 0.999711 写入颜色，
  但存储的深度仍为 1.0。随后天空事件 1738 在深度 0.99999994 通过测试，替换了该颜色。
  早期地形渲染阶段没有深度附件，最终地形渲染阶段按预期请求关闭深度写入。
  临时颜色目标只有一个采样，主颜色和深度表面均为八个采样。
  DXVK 3.1.1 的 `D3D9DeviceEx::BindFramebuffer` 会省略采样数不同的深度附件。
  像素历史及前后图像见 `out/linux-host-agent/renderdoc/pixel-history/`。
  捕获及重放耗时不能代表加载时间或游戏性能。单独使用地形质量 1 运行时也复现了地面缺失，
  所有者保存的质量 3 档案保持不变。
- 原生 `D3DXAssembleShader` 辅助函数遗漏了探测顶点着色器的 `DCL_POSITION0` 声明。
  原版 D3DX9_25 输出八个 DWORD，该函数只输出五个。探测因此读到全黑图像，
  即使设备有八个采样也锁定 `disableMultisample=1`，从而选用了不兼容的临时目标。
  该函数现已保留原声明，已还原的渲染器和地形代码保持不变。
  针对新旧实现进行 DXVK 绘制、解析与回读比较后，非黑像素从零变为 512,480 个，
  其中 2,398 个是部分覆盖的边缘像素。重建客户端在实际启动时探测得到相同直方图，并保持 `disableMultisample=0`。
  汇编基准检查在旧函数上失败，修复后通过。共用 Metal 转译结果仍逐字节相同，尚未测试 macOS 运行时。
  通用汇编器边界仍然存在。公开 API 基准和运行时证据见议题 #36、`out/linux-d3dx-agent/aa-oracle/`
  及 `out/linux-audio-agent/aa-probe/observations-fixed.json`。
  集成的八重采样场景运行 `20261116T082959Z-ed287ee3` 在
  `captures/present-00003436-terrain-spawn.png` 中显示完整地面，39.35 秒后正常退出，
  跟踪 1,954 帧，RSS 峰值 834,532 KiB。相机与之前截图不同。
  这验证了已复现的缺陷，尚不足以验收范围更大的世界渲染里程碑。
  修正在 `Code/BF2/Platform/Gfx/Metal/D3DXMath.cpp`，回归检查位于
  `Code/Tests/linux_d3dx/assembly.cpp` 及共用的 `Code/Tests/macos_d3dx_helpers/main.cpp`，
  Linux CMake 检查也已相应更新。
- 冷编译分析发现有 2,810 个着色器任务，但裁剪后的不同输入只有 792 份。
  使用当前编译器时，所有经审计的完整与裁剪输入的结果及字节码均一致。
  通用裁剪并不安全，可能删除有副作用的全局初始化器，或掩盖未使用函数中的错误。
  因此议题 #36 讨论了可选的精确输入等价性清单，通过编译器指纹和预期字节码哈希加以约束，
  独立于 D3DX 接受或拒绝策略。带上限、需显式启用的实现及正反回归检查均通过。
  正式审计含 2,809 条精确输入记录。启用该清单时编译器指纹不变，持久缓存标识会改变。
- 受控加载比较采用相同的输入脚本和游戏参数，包括 `+restart 1`、在端口 16697 自动开设
  Operation Clean Sweep sp1/16、1280x800 窗口、质量 3 及已保存的八重采样抗锯齿。
  每种缓存条件下，基准与优化版本的配置档案相匹配。清空特效、DXVK 和 Mesa 缓存后，
  从启动到地图加载至 Join Game，基准版耗时 120.519 秒，优化版耗时 48.715 秒，
  这两次独立运行的用时减少了 59.6%。特效请求总耗时从 106.909 秒降至 36.169 秒。
  优化版审计了 2,810 个任务，编译 792 个裁剪输入，复用 2,018 个，回退失败为零，保留 1,733,728 字节。
  热启动耗时分别为 12.114 秒和 12.045 秒，同步编译次数均为零，特效请求耗时约 0.726 秒。
  四次运行都截取了加载完成的 Join Game 画面并正常退出。
  基准版和优化版的峰值 RSS 在冷启动时分别为 891,780/849,312 KiB，热启动时为 785,456/788,324 KiB。
  证据和复现细节见 `out/linux-vulkan-load-benchmark/comparison.json`。
  这些是按顺序各测一次的结果，不足以构成统计意义上的游戏基准。
  未控制文件系统缓存和持续运行期间的温度。记录的电源设置为交流供电、GPU 上限 15 W、CPU 调频策略 powersave。
  两次冷启动的初始保存设置均为 3440x1440@99Hz，两次热启动均用游戏随后保存的 1280x800@90Hz。
  每次都显式传入 1280x800 窗口参数。
  复用相关改动位于 `Code/BF2/Platform/Gfx/Effect/NativeEquivalence.{h,cpp}`、
  `Native.{h,cpp}`、`tools/linux/nativefx-equivalence.cpp`、`Code/Tests/linux_fx/equivalence.cpp`、
  相应 CMake 配置和显式语法检查中。
- 所有者随后确认 Operation Clean Sweep 可正常加载和游玩，地形缺陷已经解决。
  人工验收只涵盖实际观察到的本地地图试玩，未覆盖多人重连、地图切换或整个平台的认证。
- 进度截图暴露了只出现在截图中的 alpha 缺陷。同一帧的内置 `screen000.png` 与 `screen000.jpg`
  在查看器中显示不同，因为 PNG 保留了后台缓冲区中附带的 alpha，地形形状的透明区域露出了查看器背景。
  所有者的 SteamOS 截图和并排比较证实此现象有别于游戏中可见的几何问题。
  两条 Linux 截图路径现都暂存不透明 X8R8G8B8 像素。
  F12 使用 `Code/BF2/Platform/Linux/FrameCapture.cpp`，内置 Print Screen 使用
  `Code/BF2/RendDX9/RendDX9Draw.cpp` 的 Linux 分支。常规 D3DX 表面或纹理导出仍保留 alpha。
  后来所有平台的内置截图都改为不透明（原版修复“Screenshots are saved opaque instead of with the back buffer's alpha”）。
  手动目标 `bf2_linux_capture`（启用 `BF2_LINUX_CAPTURE_DEVICE_CHECK`）在单采样和八重采样下执行实际截图、
  解析和 PNG 输出。旧代码无法通过 alpha 检查。修复后的输出保留每个解析后的 RGB 字节，不含 alpha 通道，
  而直接通过 D3DX 导出时仍保留夹具的 2,304 个非不透明像素。日志见
  `out/linux-audio-agent/capture-{before-,}device.log`。
  完整客户端运行 `20261116T095644Z-66abcb55` 也通过两条路径生成不透明 RGB PNG，并于 46.67 秒后正常退出。
  该次使用独立状态目录和端口 16698，测试期间未控制所有者的进程，也未替换其可执行文件。
- 原生控制台的背景完全透明，原因是 `Code/BF2/Platform/Gfx/Metal/Effect.cpp`
  仅用第一个分量转换 RGBA TextureFactor 表达式。
  对于 `(0,0,0,0.8)`，原版 D3DX9_25 的状态管理器回调会发布 0xcc000000。
  原生适配器现按原版限幅和 binary32 舍入行为打包已证实的 TextureFactor/FogColor float4 形式。
  标量转换及编译器与缓存标识不变。在 `Code/Tests/linux_fx/packed_colors.cpp` 中，
  八个原版颜色用例和十二个字节边界用例均通过真实的原生特效回调路径，旧适配器则失败。
  如议题 #36 所述，范围更广的 765 个原版运行时边界用例审计证实采用单精度算术。
  修正后的标量对照值可用现有浮点预着色器精确表示，任意大整数的预着色器保真度不在此次改动范围内。
  端口 16698 上的独立原版运行在 `out/linux-wine-console-comparison/retail-console-{empty,query}.png`
  中显示了浅色半透明、全宽、244 像素高的黑字面板。原生运行 `20261116T095842Z-69521258`
  的面板外观与之相符，在 `captures/present-00003628-console-query.png` 中可见 `renderer.drawfps` 查询及其结果。
  两场景视角不同，只用于比较控制台外观，无法作为像素对齐的世界渲染基准。
  该次运行的两条截图路径都生成无 alpha 的 RGB PNG，46.48 秒、2,326 帧后正常退出，RSS 峰值 801,636 KiB。
  原生字体、尺寸和已还原的控制台绘制顺序不变。
  受测可执行文件的 SHA256 为 `41bd9231d53cc44934d2689d65e93603a2e9906bc091fc8393e186f1eba65701`，
  保存在 `out/linux-vulkan-review-client/bf2_client`，用作退出修复前的基准。
- 所有者先前的运行 `20261116T083217Z-b702db9c` 持续 4,612.10 秒（约 77 分钟），
  返回菜单后在关闭渲染器时因 SIGSEGV 退出。保存的调用栈到达 `rendererReleaseD3DDevice()`，
  由于无法访问核心转储存储区，不能获取当时对象的精确状态。
  旧可执行文件和配套库保留在 `out/linux-vulkan-owner-session-20261116T083217Z-b702db9c/`，
  保存的调用栈和分析见 `out/linux-host-agent/owner773118-{coredump-info.txt,shutdown.md}`。
  之前的短时运行使用脚本或窗口退出，绕过了渲染器拆卸，退出状态无法验证游戏的 QUIT 路径。
- 按照[议题 #35](https://github.com/kr4uzi/OpenBF2/issues/35#issuecomment-6899384399) 讨论的有意修复，
  采用 [PR #37](https://github.com/kr4uzi/OpenBF2/pull/37) 释放已保存深度表面的改动，
  合并提交为 `1c1bc384511e5b5d8409201e308ec13202b88afa`。
  `Code/BF2/RendDX9/BF2Render.cpp` 现在恢复深度表面后释放 `GetDepthStencilSurface` 返回的引用。
  这是 `[CHOSEN, not recovered]`，未提出新的还原结论。执行顺序、重复抗锯齿查询、接口及布局保持不变，
  转发层引用模型和最终设备释放诊断也保持不变。
  共用代码中原有的遗漏使每个多重采样帧遗留一个表面引用。
  在 DXVK 上，外部引用的表面让设备维持存活，但不会每帧新增一个设备引用。
  `Code/Tests/linux_d3dx/device.cpp` 现在检查公开设备接口上可见的结果。
  三轮配对完整的八重采样操作使设备引用数保持为 1，最终 Release 返回 0。
  故意漏掉释放的对照组留有 2 个设备引用，最终 Release 返回 1，随后清理保留的表面。
  手动 GPU 套件通过（`out/linux-audio-agent/overlay-device.log`），原生客户端编译和严格链接也成功。
- 实际游戏菜单 QUIT 检查使用 Operation Clean Sweep、800x600 窗口、已保存的八重采样抗锯齿、
  独立档案、复制内容及端口 16698。两份脚本均驱动现有输入解释器点击 YES，未使用脚本 `quit` 命令。
  基准运行 `20261116T103428Z-e5ec390b` 在 75.87 秒后于渲染器关闭阶段复现 SIGSEGV。
  修复后，在地图内退出（`20261116T103556Z-732999f4`，32.21 秒，1,331 帧）
  以及先断开连接返回主菜单再退出（`20261116T103711Z-2b9f49be`，41.34 秒，2,506 帧）
  均以 0 退出且完成渲染器反初始化，未超时或中断。脚本为 `out/linux-quit-{in-map,after-map}.input`，
  截图和日志在相应运行目录中。缓存不同，无法用持续时间比较性能。
  此前两次 Xvfb 尝试均在进入游戏前因显示 I/O 错误结束，因此验收采用真实桌面中不获取焦点的脚本控制窗口。
  未控制或停止所有者同时在端口 16697 进行的试玩。该次修复前的运行（`20261116T102919Z-d048449a`）
  在 184.08 秒后独立地在同一渲染器关闭位置因 SIGSEGV 而结束。
  已验证的可执行文件 SHA256 为
  `ae7afd810753c7ad628de3659b341640ae936d53c8640f22c2c63441c5f8dc6f`，
  已原子安装到 `out/linux-vulkan-client/bin_linux/bf2_client` 供后续启动，先前的二进制文件仍保留供比对。
  这些检查证实了两条短时退出路径。尚未在修复后重复 77 分钟的会话，也未重新构建 Windows/macOS。
- 将 Windows 生成器和测试夹具输出与改动前生成器的输出比较，结果相同。
  仓库中签入的 Windows 生成文件相对于当前子集头文件本就已过时，此次未重新生成。
- 手动图形运行 `20261115T190846Z-8a55db9f` 以 0 退出，保存三张 BMP。
  所有者对窗口、颜色、大小调整与全屏、焦点及截图反馈“一切看起来都正常”（“All looked correct”）。
  在 RADV VANGOGH 26.2.5 上进行的冷缓存轻量采集持续 42.64 秒，共 4,168 帧。
  帧间隔中位数 10.00 ms，p99 为 11.25 ms。唯一超过 50 ms 的间隔出现在启动时（第 2 帧），
  为 773.62 ms，主要耗在前一次 Present 调用中。进程 RSS 峰值为 126,772 KiB。
  此处仅测量呈现检查耗时，无法代表游戏性能。电源设置及 GPU 计时仍未知，也未进行热缓存比较。
- 未运行 MSVC x86 完整语法和全编译单元检查、MSVC x64 严格链接、macOS 构建、
  完整 Linux ARM64 构建和运行、完整世界场景审查、多人游戏、重连、地图切换测试，以及退出修复后的长期稳定性测试。

改动涵盖 D3D9 子集和生成的 DXVK 转发边界、可移植 D3DX 和特效、SDL 窗口和输入、
共用脚本与截图、ELF 插件隔离、音视频、Python 和 AI 组件装配、资源物理路径及受保护的配置档案、
Linux 对已有数值适配器的选择和 binary128 直接转换，以及可按需启用的构建、依赖、启动器和测试工具。
没有移除任何还原边界，依赖加载器和不受支持的资源分派仍会明确报错并失败。
人工验收涵盖独立窗口及实际观察到的 Operation Clean Sweep 本地游玩，范围更广的游戏与平台验证仍待完成。

仍保留的相关边界包括共用辅助源码中的 `macos-d3dx-assembler`、`macos-dds-mip-skip`、
`macos-mesh-point-reps` 与 `macos-mesh-semantics`，不受支持的 Bink RDFT/Bink2 解码路径，
以及原生编辑器进程工具中的中止点。
新增的 `linux-quality-calibration` 标记明确保留按 CPU 家族选取的保守倍率，
自动画质判断尚未经 Linux 硬件基准校准。Linux 系统混音器控制仍不可用。
语音编解码质量变更经过测试。更改 PCM 采样率或帧大小需要重新打开设备。
实体手柄行为、游戏模式和菜单音效仍未验收。

| 里程碑 | 状态及验收边界 |
| --- | --- |
| 窗口与呈现 | 所有者已目视验收独立边界，完整 BF2 客户端可链接并创建窗口。 |
| 菜单 | 所有者反馈整体外观良好，并确认光标已修正。完整画面和音频审查仍待进行。 |
| 世界渲染 | 已修复着色器加载及地形缺陷，所有者确认 Operation Clean Sweep 画面和游玩正常。控制台外观已与原版比较，已修复只影响截图的 alpha 缺陷。 |
| 可玩客户端 | 所有者确认本地地图可玩。上游 PR #37 修复前复现了关闭时崩溃，修复后在地图内 QUIT 和返回菜单后 QUIT 都通过。多人游戏、重连、切换地图以及长期稳定性仍未验证。 |

继续使用现有共用输入脚本解释器及 `mark NAME` / `goto NAME` 工作流。
不要再引入另一套游戏测试框架。聊天前相机记录、权威姿态关联、收敛检查及需人工认可的首次重放仍在计划中。
截至此阶段尚未创建或验收任何游戏画面基准。
