<a id="macos-client-plan"></a>

# macOS 客户端计划

本计划将 OpenBF2 客户端移植到 macOS，最终实现原生 Metal 渲染器。开发在 `kr4uzi/OpenBF2` 的 `mac-metal` 分支上进行，所有移植改动都标注为 `[CHOSEN, not recovered]`（见 AGENTS.md）。`docs/macos-port.md` 收录了制定本计划所依据的实测分析，包括大小、文件清单和接口范围。

<a id="target-platforms"></a>

## 目标平台

客户端以单个**通用二进制文件**（`arm64` + `x86_64`）发布。**首要目标是 Apple 芯片平台**。现有方案（通过 Wine 和 Rosetta 2 运行原版客户端）在这个平台上最慢，原生构建也能在这里获得最大收益。

以下数据来自 MacBook Air M2（8 GB）的实测。通过 Wine 10 和 Rosetta 2 运行原版 1.50，在单人模式游玩 Strike at Karkand，详见「性能目标」。

- 默认音频设置下约为 9 FPS，启用硬件音频并关闭 EAX 后约为 17 FPS。Intel Mac 运行原版客户端能达到垂直同步上限 60 FPS（据项目所有者报告，未使用本基准测量）。
- 繁忙线程（游戏线程和 OpenAL 混音器）大部分时间耗在 Rosetta 运行库中，执行翻译后代码的时间占比较小。使用相同的 Wine 和 Rosetta 进行对照测试，循环执行 4 亿次 `fadd`/`fmul`，x87 用时 14.9 秒，SSE 用时 0.9 秒。x87 测试与 BF2 命中了相同的 Rosetta 运行库地址。Rosetta 将 SSE 翻译为原生代码，通过运行库辅助函数执行 x87。原版引擎全程使用 x87 代码（MSVC 7.1，客户端还会让 x87 单元以单精度运行，见 `Geom/TerrainDraw.cpp`）。
- GPU 基本处于空闲状态。原生 `arm64` 引擎能消除瓶颈。要让客户端运行起来就必须实现渲染器，提速的关键在引擎。

现有两台可用设备，一台是 Intel MacBook Pro（i7-8569U，Iris Plus 655，x86_64，已安装工具链），另一台是 MacBook Air M2（8 GB，arm64，未安装 Command Line Tools）。在项目所有者决定为 M2 安装 CLT 之前，先在 Intel Mac 上交叉编译 `arm64` 二进制文件，再到 M2 上**实际运行**。`arm64` 结果必须经 M2 实机运行才算数，只完成编译和链接就如实记录为「可编译和链接」。

<a id="status-2026-10-22"></a>

## 当前状态（2026-10-22）

| 工作包 | 状态 |
|---|---|
| S2.0 客户端目标 | 已完成（已合并）。通用构建预设（第 4 项）尚未完成，随 1a 处理 |
| S2.1 内联汇编 | Codex 正在处理，之后必须改用 S2.10 的辅助函数 |
| S2.2 大小断言 | 已完成（已合并，已测量 x86_64，尚未测量 arm64 大小）。剩余 `SwiffPlayer.cpp`（2 项检查）和 `BF2Render.cpp`（1 项检查） |
| S2.3 调用约定 | 没有这类编译错误（S2.0 排查结果），并入 S2.7 和阶段 3 |
| S2.4 Cocoa 宿主和输入 | 已完成（已合并）。待办项有原始鼠标输入、「显示」一节中的 Retina 和内部分辨率、输入法、西班牙语 ISO 键盘测试及 M2 实机运行 |
| S2.5 音频 | 已完成（已合并，仅 Intel） |
| S2.6 64 位 AI 库 | 可构建和加载（已合并），尚未运行合作模式机器人冒烟测试 |
| S2.7 vc71 与插件全局变量 | 第一部分已完成（已合并），包括原生位宽的 vc71 和预链接静态插件。渲染器的树结构仍待处理 |
| S2.8 禁用部分运行库 | 已完成（已合并） |
| S2.9 首次链接客户端 | Claude 因本周额度用尽而暂停，客户端编译只剩 2 个翻译单元待处理 |
| S2.10 arm64 数值计算与线程 | 尚未开始 |

代理无法直接访问 M2。需要在 M2 上运行的工作包要在 `out/m2/<pkg>/` 下生成独立测试包，包含交叉编译的 arm64 二进制文件和脚本 `run.sh`，脚本会将结果写入 `results.txt`。项目所有者在 M2 上运行测试包，再将 `results.txt` 放回同一文件夹。

<a id="stages"></a>

## 各阶段

| 阶段 | 成果 | 状态 | 预估工作量 |
|---|---|---|---|
| 1. 无界面引擎 | `bf2` 专用服务器可在 macOS 上构建、启动、加载地图并正常退出（x86_64，arm64 已链接） | 已完成（提交 7cb05bc..f1d7849） | — |
| 1a. arm64 实机运行 | `dice_py_check_run` 和服务器冒烟测试（同一沙箱配置、端口 16890、离线）**在 M2 上运行**，将 `arm64` 结果记录在 `docs/macos-port.md` 中 | 已规划 | 数天 |
| 2. 客户端构建与平台层 | 使用 Apple clang 将客户端构建为通用 64 位二进制文件，能打开 Cocoa 窗口、接收键鼠输入并播放 OpenAL 音频，使用空渲染器。在两台 Mac 上均能运行 | 进行中 | 6–10 人周，另加 S2.10 所需的 1–2 周 |
| 3. Metal 渲染器 | 在渲染器镜像内实现 Metal 设备适配层、效果框架、101 个转换后的着色器以及 D3DX 辅助函数的替代实现。目标是在两台 Mac 上都能渲染地图 | 已规划 | 3–6 人月 |
| 4. 可玩的客户端 | 菜单（通过 Metal 运行 SwiffPlayer）、HUD、加入服务器、实际游玩，以及通过 64 位 AI 库支持机器人。在 M2 上达到性能目标 | 已规划 | 待定 |

优先开展阶段 1a。它成本较低，也是 OpenBF2 代码首次在 Apple 芯片上运行。在客户端工作包依赖这些代码之前，修复在此阶段发现的数值、线程和对齐等问题更省力。

<a id="stage-2-work-packages"></a>

## 阶段 2 工作包

每个工作包使用独立的 Git 工作树 `<pkg>`，分支为从 `mac-metal` 派生的 `mac/<pkg>`。协调者审查后将已完成的工作包合入 `mac-metal`。**每个工作包要达成「完成」，必须构建 `arm64` 和 `x86_64` 两个版本，并在两台 Mac 上都运行相应测试。**

| 工作包 | 内容 | 依赖项 | 负责人 | 完成条件 |
|---|---|---|---|---|
| S2.0 客户端目标 | 1. 为 macOS 配置 `bf2_client` CMake 目标（DEDICATED=0），将引擎与空渲染器、空输入和空声音实现链接。2. 原版 DLL 替换机制已退出使用（议题 #7），因此在 macOS 上将渲染器、声音和影片插件改为静态库。3. 排查编译问题，按目录和阻塞原因分类列出错误。4. 在 macOS 客户端预设中加入 `CMAKE_OSX_ARCHITECTURES="arm64;x86_64"`。 | 阶段 1 | Claude（Opus） | 目标能配置完成，在两种架构上都能编译所有未受阻的代码，其余问题按阻塞原因列在 `docs/macos-port.md` 中 |
| S2.1 内联汇编 | 用 C++ 实现 MSVC x86 `__asm` 代码块（涉及 30 个文件，`Menu/` 中有 19 个 HUD 的 x87 代码块），保留已记录的 x87 比较语义。原有 x86 MSVC 代码仍保留在 `#if` 后。浮点转整数和比较辅助函数由 S2.10 提供，所有代码块都使用相同定义。 | S2.10 辅助函数 | Codex | 客户端源码中不再有未受条件编译保护的 `__asm`。每条新路径都在 `Code/Tests` 下有小型单元检查，且**已在 M2 上运行** |
| S2.2 原版大小断言 | 为约 270 处 `sizeof == 0x..` 检查提供原生 64 位分支，使用 S2.0 目标测量，沿用 `FileManager.h` 的写法。两种架构的大小都需测量（通常相同，差异均记录）。 | S2.0 | Codex | macOS 上两种架构的客户端翻译单元都能通过大小检查并继续编译 |
| S2.3 调用约定 | 通过 `PlatformCompat.h` 处理 `__stdcall`/`__thiscall`/`__declspec` 等写法。列出待改写的 RendDX9Abi thiscall 工厂跳板函数。 | S2.0 | Codex | 不再有这类编译错误 |
| S2.4 Cocoa 宿主和输入 | 通过 `NSApplication`/`NSWindow` 构建宿主，配备 `CAMetalLayer`（目前为空），处理焦点和全屏，并为 `WinMain`/`BF2Window` 替换消息循环。将键盘和鼠标事件（`NSEvent`、鼠标原始位移量）映射到现有 `DIK_` 键码，保证控制映射和 `.con` 绑定仍然有效。映射采用物理按键码，因此非美式布局也适用，包括控制台键。通过 `GCController` 支持游戏控制器。**显示方面不切换模式**（见下方「显示」）。 | 无（先用小型测试应用开发，等 S2.0 能链接后接入） | Claude（Opus） | 测试应用能在两台 Mac 上显示窗口并记录 DIK 键码，包括西班牙语 ISO 键盘。S2.0 能链接后，客户端可以打开窗口 |
| S2.5 音频 | 在 macOS 上使用 BF2Audio 的 OpenAL 提供程序（`OpenAL.framework`，已弃用但仍可用），用 POSIX/macOS 分支替换 `Win32System.cpp` | S2.0 | Codex | 客户端能在两台 Mac 上播放菜单声音 |
| S2.6 64 位 AI 库 | 在 64 位 POSIX 移植版上将 `bf2_aidll` 构建为 `libaidll.dylib`/`.so`，由引擎加载。AIDLL 中的 `long double` 代码（`IPIMobileKnown.cpp`、`IPIMobileReal.cpp`、`Squad*.cpp`）及三个使用 `__asm` 的文件遵循 S2.10 的规则。 | 阶段 1、S2.10 | Codex | **在 M2 上**运行 macOS 合作模式服务器启动冒烟测试时能生成机器人（沙箱内、端口 16890、离线） |
| S2.7 `vc71::` 容器 | 使用原生 STL 替代插件边界两侧的 `vc71::` 容器和固定布局的宿主视图（约 3,400 处引用，主要位于 `Geom/` 与 `RendDX9/`） | S2.0 | Claude 和 Codex，按目录分工 | 在 S2.0 排查后开始，需 3–5 周 |
| S2.8 禁用部分运行库 | 在 macOS 上禁用 Bink 影片、Novint HFX 和 VoIP 采集，输出可见的 `[FRONTIER]` 日志，禁止假报成功 | S2.0 | Codex | 客户端能越过这些位置继续运行 |
| S2.9 首次链接客户端 | 对所有平台上都没有定义的 12 个符号，还原其实现或明确标记尚未还原的边界（依据为原版 BF2.exe）。消除最后的客户端编译错误，首次严格链接 `bf2_client`，在沙箱中启动并运行到空渲染器的退出点 | S2.0–S2.8 | Claude（Opus） | `bf2_client` 严格链接成功，记录启动流程实际到达的位置 |
| S2.10 arm64 数值计算与线程（Apple 芯片审查） | 参见下方「Apple 芯片平台规则」，涵盖 `long double`、x87 单精度模式、浮点转整数、内存顺序、文件中的 `wchar_t` 及 SSE/`cpuid` 使用点。先在 `Platform/` 中实现共用辅助函数和单元测试，再处理调用点。 | S2.0 排查 | Claude（Opus） | 辅助函数和测试均已实现并在两台 Mac 上运行。所有列出的位置均已改用辅助函数或记录为不受影响。在 M2 上用 ThreadSanitizer 运行服务器冒烟测试，无问题或已列出发现的问题 |

先开展 1a。然后同时启动 S2.0、S2.1、S2.4、S2.6 和 S2.10（S2.1、S2.6 在 S2.10 提供辅助函数后立即采用）。完成 S2.0 的排查后再开始 S2.2、S2.3、S2.5 和 S2.8。S2.7 耗时较长，最后收尾。

<a id="apple-silicon-rules-s210"></a>

## Apple 芯片平台规则（S2.10）

以下各处在 Intel Mac 的 `x86_64` 构建和 `arm64` 构建中行为不同。仅在 Intel Mac 上无法发现这些差异，通过 Rosetta 运行原版客户端也无法发现，因为 Rosetta 会模拟 x87 并按 x86 内存顺序运行 x86 代码。

1. **`long double` 在 `x86_64` 上为 80 位 x87 格式，在 `arm64` 上为 64 位。** 源码树中有意使用这一类型来重现 x87 的中间计算精度，涉及 98 行代码，分布在 `IO/Network/NetworkStats.cpp`、`Math/Frustum.cpp`、`Scene/Object/PlayerManager.cpp`、`Menu/BF2HudManagerHudEvents.cpp` 和 AIDLL（`IPIMobileKnown.cpp`、`IPIMobileReal.cpp`、`SquadCoordinator.cpp`、`SquadFormation.cpp`、`SquadMember.cpp`）中。在 `arm64` 上这些值会悄然变为 `double`，导致两种 Mac 构建的计算结果不同。需逐处决定是直接使用 `double` 并记录精度变化，还是在结果可观察的位置（AI 决策、网络可见值）用小型辅助函数重现原版结果。
2. **原版客户端让 x87 单元以单精度运行**（创建设备时未指定 `D3DCREATE_FPU_PRESERVE`，见 `Geom/TerrainDraw.cpp` 和 `Build/textureatlas_diff/host.cpp`）。两个架构上的原生 `float`/`double` 代码都没有这样做。将客户端结果与原版对照的一致性测试要允许一定误差，还需明确列出依赖这种精度降低的位置。
3. **浮点转整数。** 41 个文件使用 `fistp`/`fldcw` 的截断技巧或 `_ftol`。在有效范围内，C++ 强制类型转换的结果与之相同。超出范围或遇到 NaN 时存在差异，x86 返回 `0x80000000`，`arm64` 则饱和到边界值（NaN 得到 0）。使用一套辅助函数（`toIntTruncate`、`toIntRound`）重现 x86 的结果，并在两种架构上对范围边界、±Inf 和 NaN 进行单元测试。
4. **x87 比较**（`fcom`/`fnstsw`/`sahf`）遇到 NaN 时结果为「无序」，C++ 运算符的表达方式有所不同。S2.1 使用语义明确的辅助函数转换，避免各处临时改用 `<`/`>`。
5. **内存顺序。** x86 对存储操作提供强顺序保证，Apple 芯片没有同样的保证。将依赖 `volatile` 或 x86 内存顺序的跨线程标志与交接操作（例如 `VoipServer/BF2VoipServerShell.cpp` 中的 `volatile LONG g_stop`，共 33 个文件使用 `volatile`，其中大多数另有用途）改为 `std::atomic`。`Interlocked*` 映射（17 个文件）使用顺序一致的 `__atomic` 内建函数。在 M2 上运行 ThreadSanitizer 检查结果。
6. **macOS 上的 `wchar_t` 占 4 字节**（Windows 上为 2 字节），两种架构均如此。以 `sizeof(wchar_t)` 为单位从游戏文件读取 UTF-16 文本的代码（`IO/File/File.cpp`、`IO/Localization/ExcelLexicon.cpp`）在 macOS 上会出错。磁盘和网络上的文本使用 `char16_t`，在边界处转换。共 175 个文件使用 `wchar_t`，仅需改动文件和网络边界。
7. **SSE 和 `cpuid`。** 引擎代码没有使用 SSE 内建函数，只有 `External/imgui`、`External/libvorbis`（两者都有可移植路径）和两个测试使用它们。`RendDX9/VideoOptions.cpp` 调用 `cpuid`，在 `arm64` 上增加通过 `sysctl` 获取 CPU 信息的分支。
8. **对齐与紧凑布局数据。** `arm64` 允许普通的非对齐加载，但不允许非对齐的原子操作。从文件或网络中读取结构体（3 个文件中的 `#pragma pack`、`BitStream`）时逐字段读取或使用 `memcpy`，绝不通过原子操作读取。

<a id="display-s24-and-stage-3"></a>

## 显示（S2.4 和阶段 3）

原版客户端请求传统全屏模式（首次启动为 800×600、85 Hz）。搭载 Apple 芯片的 MacBook 屏幕不提供这些模式，这正是 M2 上通过 Wine 运行时「完全没有窗口」的原因。任何非原生模式还会造成黑边和鼠标点击偏移。因此，原生客户端采用以下策略。

- 从不切换显示模式。使用无边框全屏，或按屏幕可绘制区域的尺寸创建窗口。
- 按视频选项指定的内部分辨率渲染，再缩放到可绘制区域（`CAMetalLayer.contentsScale`、Retina）。分辨率列表按原生尺寸的比例提供选项，省去显示模式枚举。
- 将鼠标坐标保存在可绘制区域的坐标系中，保证任意缩放比例下点击位置均与光标一致。
- 将近几代 MacBook 的刘海区域排除在 HUD 和菜单安全区之外。
- 通过 `CAMetalLayer` 使用屏幕刷新率（60 Hz、ProMotion 120 Hz）。默认开启垂直同步，并提供开关。

<a id="stage-3-outline-metal"></a>

## 阶段 3 概要（Metal）

1. 清点渲染器镜像内实际调用的 D3D9 接口，定义范围精简的内部设备接口，涵盖资源、锁定与解锁、渲染目标、状态、顶点声明、绘制及查询。
2. 用 Metal（Objective-C++）实现该接口，在 Windows 上保留 D3D9 实现。
3. 效果框架支持渲染技术、渲染遍次、状态赋值和参数绑定，使用引擎设置的 Effect 参数名称。
4. 将 101 个 `.fx` 效果转换为 MSL。选用转换工具后，安装前须经项目所有者同意。由于尚未安装完整 Xcode，着色器使用 `newLibraryWithSource` 在运行时编译。
5. 替换 D3DX 辅助函数，涉及纹理加载（DDS DXT1/3/5 → BC1–3）、网格工具和数学运算。
6. 首个目标是渲染出一张具有地形、静态网格和天空的地图。之后处理粒子、贴花、植被和后期效果。

以下设计规则适用于采用分块渲染的 Apple GPU，在 Intel Mac 的 GPU 上也应能高效运行。

- **管线状态。** D3D9 允许自由设置状态，Metal 将这些状态组合为管线对象。设备适配层按状态组合缓存管线，在加载地图时就填充缓存，避免等到首次绘制，并通过 `MTLBinaryArchive` 跨运行保留已编译的管线。否则首次使用某种材质时会造成帧停顿。Wine 下也能观察到首次使用卡顿（在菜单中每次预览一张新地图约停顿 2 秒）。
- **动态缓冲区。** 带 `D3DLOCK_DISCARD`（13 处）和 `D3DLOCK_NOOVERWRITE`（2 处）的 `Lock` 映射到共享内存（`MTLStorageModeShared`）中的逐帧环形缓冲区。Apple 芯片采用统一内存，无需中转复制。Intel Mac 的集成 GPU 也能使用同一路径。
- **渲染遍次。** 显式设置加载和存储操作，准备清空的数据不加载，之后不再读取的数据不存储。只在单遍渲染中使用的深度和 MSAA 缓冲区在 Apple 芯片上采用 `memoryless` 模式。渲染器有 19 处切换渲染目标（阴影贴图、辉光、反射），应将工作分组，尽可能让每个目标每帧只需一个渲染遍次。
- **精度。** 着色器使用 `float`，仅在经过测量和目视检查的位置使用 `half`。
- **纹理。** 两台 Mac 都支持 BC1–3（启动时检查 `supportsBCTextureCompression`，不支持时须明确报告失败）。
- **验证。** 每个渲染器里程碑都要在两款 GPU（Intel Iris Plus 655 和 M2）上检查，调试构建开启 Metal 验证层。

<a id="performance-target-stage-4"></a>

## 性能目标（阶段 4）

继续以 Wine 调查使用的基准为准。在单人模式的 Strike at Karkand 地图上，从美军主基地出生，不进行任何输入，关闭垂直同步，用引擎自身计数器统计 60 秒平均 FPS。M2 通过 Wine/Rosetta 运行的基线约为 17 FPS（硬件音频，关闭 EAX），Intel Mac 运行原版为 60 FPS（垂直同步上限，据报告，尚未用此基准测量）。

- M2 的目标是在默认设置、系统原生「看起来像」（looks like）分辨率下达到至少 60 FPS，打开菜单地图预览时无超过 100 毫秒的卡顿。
- 游戏和渲染线程采用 `QOS_CLASS_USER_INTERACTIVE`（使 macOS 将它们保留在性能核心上），加载线程采用 `QOS_CLASS_USER_INITIATED`，音频已使用 `USER_INTERACTIVE`。在 `Core/Thread.h` 中加入对应映射。
- 应用将自身声明为游戏（`LSApplicationCategoryType` = `public.app-category.games`、`LSSupportsGameMode`），以便 macOS 游戏模式生效。
- 内存方面，8 GB 的 M2 是最低配置测试机。需在该机器上测量每张地图的峰值内存。64 位指针使引擎结构体比原版更大。

<a id="rules-for-every-package"></a>

## 所有工作包的规则

- 遵守 AGENTS.md。移植代码标注为 `[CHOSEN, not recovered]`，没有证据不得改动要求忠实还原的代码。严禁假报成功，遇到未实现的边界先输出 `[FRONTIER]` 日志，再中止执行。
- 代理只能在自己的 `mac/<pkg>` 分支提交。任何代理都不得推送或创建拉取请求，由项目所有者审查和推送。
- 这台 Mac 无法运行 MSVC 和 Linux 构建。所有共用代码的改动都放在平台宏之后，逐项列出，以便项目所有者检查这些构建。
- `arm64` 和 `x86_64` 的结果分开报告。arm64 链接成功只能证明链接完成，运行情况须另行记录。
- 服务器测试必须使用 `out/smoke/` 下的 `sandbox-exec` 配置文件，在沙箱内离线运行，使用端口 16890，严禁使用端口 16567。
- 游戏资源（`~/Applications` 中的 Wine 应用包）只读。测试使用 `out/` 下的 APFS 克隆副本。
- 安装软件（OpenAL Soft、着色器转换器、Ninja、Xcode、M2 上的 Command Line Tools）须征得项目所有者同意。
