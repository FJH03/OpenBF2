<a id="macos-port"></a>

# macOS 移植

macOS 移植是项目所有者明确要求的平台变更。没有关联议题，以所有者的请求为依据。所有 macOS 专用构建决策和源码分支均标记为 `[CHOSEN, not recovered]`。原版没有 macOS 镜像，本文所述内容均不声称是还原的行为。平台适配边界以外的部分仍以原版 PE/ELF 的行为为准。

工作按三个里程碑规划。

1. 引擎能在 macOS 上构建并以无界面模式运行（专用服务器）。本文记录其结果。
2. 客户端平台层，包括窗口、输入和音频。
3. 在 RendDX9 接口后实现原生 Metal 渲染器。

构建说明见 [building.md](building.md#macos)。

本页持续记录移植进展。文中保留了开发期间配套的分项报告名称（例如「G3 工作包」或「S2.6 结果」）。这些工作笔记已从仓库移除，名称仅用于指代相应工作。

<a id="port-rules"></a>

## 移植规则

以下规则适用于所有原生分支（即 MSVC x86 以外的分支），源码注释会引用这些规则。

- **内存安全例外。** 通常应保留原版缺陷。但若越界访问、未初始化读取或空指针解引用仅因 Windows 堆或 D3D 布局才未导致原版崩溃，原生分支可省去该操作，标注 `[CHOSEN, not recovered]`，并在注释中写明 PE 地址和缺陷详情。此类缺陷会使原生后端发生异常（恢复 `MemeTexture::applyCanvas` 在索引 -1 处的写入后，所有 macOS 客户端都会在菜单地图上崩溃）。
- **x87 精度分支。** `bf2x87::wide` 会在所有 MSVC 构建中停止执行（`long double` 为 binary64）。使用 `#if defined(__APPLE__)` 或 `#if !defined(_MSC_VER)` 保护 x87 精度分支，绝不能将它放在 `_M_IX86` 判断的 `#else` 中，因为 MSVC x64 也会进入该分支。`python3 tools/tracks/x87_reach.py
  msvc-x64` 的结果必须显示没有使用 `wide`。
- **内联汇编。** 见[内联汇编（S2.1）](#inline-assembly-s21)。
- **原始虚表槽位。** 跨镜像调用须经过带类型的原生接口或有名称并经过审查的适配器，见[原始槽位审查（c-raw-slots）](macos-c-raw-slots.md) 和检查脚本 `tools/macos/raw_slot_scan.py`。

<a id="native-full-screen"></a>

## 原生全屏

`[CHOSEN, not recovered]` 原版只支持 Windows。全屏启动时创建 `WS_POPUP` 窗口，由渲染器切换显示模式。Cocoa 宿主使用 AppKit 原生全屏（`-[NSWindow toggleFullScreen:]`）。指定 `+fullscreen 1`（原版默认值，`GSFullScreen`）或执行系统全屏命令（Ctrl+Cmd+F、窗口绿色按钮或「显示 > 切换全屏幕」即 View > Toggle Full Screen）时，游戏窗口进入独立的桌面空间（Space）。原版 Alt+Enter 切换（`GIAltEnter`）仍由 `game.allowToggleFullscreen` 控制，与原版一样默认关闭。宿主不添加 Option+Return 快捷键。窗口覆盖整个显示屏，菜单栏和程序坞像其他 Mac 全屏应用一样隐藏，在指针移到屏幕边缘时重新显示。可通过轻扫、调度中心或 Cmd-Tab 离开和重新进入该空间，指针移至屏幕顶部时显示标题栏。此前使用与屏幕等大的无边框窗口，隐藏程序坞和菜单栏（`NSApplicationPresentationHideDock |
HideMenuBar`），窗口仍留在桌面所在的空间。规则定义于 `Code/BF2/Platform/macOS/NativeFullscreen.h`，由 `CocoaHost.mm` 根据这些规则发起切换。

- **显示模式与可绘制区域。** 行为不变。始终不切换显示模式，可绘制区域保持引擎设置的后缓冲区大小（`resizeClient` → `updateDrawable`）。Core Animation 将画面缩放到该空间的视图尺寸，整数倍用最近邻采样，其他比例用线性采样（`updateMagnification`，窗口大小或后备缩放比例变化时重新执行）。对于有摄像头凸起的屏幕，视图上边界位于菜单栏下方，遵循 AppKit 默认的全屏窗口布局。
- **异步切换。** `setFullscreen` 立即设置 `isFullscreen()` 报告的值（引擎的窗口代码会回读它），窗口随后跟进。切换操作加入运行循环队列，动画约持续半秒，结束时 AppKit 通知窗口委托。一次只执行一个切换，其间收到的切换请求在当前切换结束后应用。运行时切换不等待过渡结束，帧循环继续处理事件。全屏启动时 `createWindow` 会等待切换完成，最长三秒（见下一项）。
- **启动过程。** 主循环由引擎控制。在初始化期间，创建窗口前后各有数秒不读取 AppKit 事件队列。因此下列三项工作由宿主自行完成，每项都有时间限制。
  1. *启动。* `initApplication` 创建应用、委托和菜单，通过一次真正的运行循环完成 AppKit 启动。调用 `[NSApp run]`，由 `applicationDidFinishLaunching:` 停止（最多五秒）。此后才将进程设为普通应用（程序坞图标，`setActivationPolicy:`）。若在启动完成前就设置，未打包程序的菜单栏会一直无响应，直到下次切换应用。
  2. *启动时激活。* 在 macOS 14 及更高版本上调用 `[NSApp activate]`，采用协作激活，由启动器将前台交给它启动的游戏。宿主运行事件循环，直到 AppKit 报告应用已激活，最长一秒。请求未获响应时可在窗口出现时重试，这些系统上绝不退回到强制激活。仅在 macOS 11 至 13 上，启动时请求一次 `activateIgnoringOtherApps:YES`，不再重复。强制焦点的脚本化运行从不发出请求。
  3. *窗口。* `createWindow` 先读取一次事件队列，计入引擎启动期间发生的激活或失活。在 macOS 14 及更高版本上，未激活应用的窗口被调入显示时再次发起协作请求，之后只要窗口仍可见且未最小化，就每秒请求一次，最长持续到调入后五秒。即使启动时已激活、窗口出现前又失活，也适用这一规则，因为应用启动时激活不代表玩家已获得游戏窗口。请求随事件循环运行，不再阻塞等待。引擎停顿不会使过期请求集中爆发，也不会延长截止时间。窗口调入后，一旦激活就永久结束这些请求，之后切走也不会重新开始。激活时将游戏窗口设为主键盘输入窗口（`makeKeyAndOrderFront:`，AppKit 在激活时会恢复该窗口），并开始之前等待的空间切换。已激活应用以全屏启动时立即进入独立空间，宿主持续运行事件循环，直到过渡结束且该空间成为活动空间。屏幕上会在创建窗口时出现一次标准全屏动画，避免窗口一直停在桌面上等到第一帧。应用未激活时请求全屏仍要等待激活，因为进入新空间会把用户一并切换过去。其他应用处于前台时，由系统决定是否接受协作请求。若全部拒绝，客户端就保持窗口模式，直到用户点击或切换到它。稍后收到激活事件时，哪怕是在权限提示之后或所有限时等待与请求到期之后，也会立即执行待处理的空间切换。如果应用在此期间已失活，则不执行排队的进入操作。

  项目所有者在 Intel macOS 15.7 上通过测试包的启动应用运行 `e976b82b`，观察到了此修改要弥补的时机缺口。启动请求 32 毫秒后得到响应，启动应用的交接逻辑看到游戏已激活便停止。约两秒后，`createWindow` 调入窗口时应用又已失活。宿主当时没有再发起请求（先前的激活已结束请求），窗口停留在桌面上直到被点击。那份日志没有说明是哪个进程取得了前台。现在窗口调入日志会写明当前最前端的应用。

  项目所有者在 Intel macOS 15.7 上运行 `bfeab3d5`，说明了为什么仅在早期请求一次并不够。从 shell 启动时，日志在 1020 毫秒后显示启动请求没有得到响应，应用一直未激活且处于窗口模式。通过 LaunchServices 启动时遇到启动应用首次申请本地网络权限的提示，同样一直未激活。这些运行没有确定 macOS 稍后会接受哪次请求。限时重复发出协作请求是为了解决这一时机问题，屏幕上的实际效果仍待协调者后续启动时确认。
- **进入全屏被拒绝。** 在其他动画或手势进行期间，AppKit 会拒绝切换。若应用已激活，则重试进入全屏，总共尝试三次，间隔 0.3 秒。应用未激活则等待激活。AppKit 会通过 `windowDidFailToEnterFullScreen`、进入期间的 `windowDidExitFullScreen`，或按此顺序先后发出两者来报告拒绝。宿主只计为一次拒绝。`-toggleFullScreen:` 没有指定方向，因此只有当窗口尚未处于目标状态时才执行排队的切换。若 `createWindow` 等待结束时 AppKit 尚未宣布开始切换，就放弃这次切换。游戏保持窗口模式，直到下次切换或激活。
- **游戏自行重启**（切换模组，`BF2Engine::restartBF2`）。若旧实例是活动应用，则在最后一帧结束后等待新进程成为正常运行的普通应用（最多两秒），再像启动器一样将前台移交给它，使用 `yieldActivationToApplication:` 和 `activateFromApplication:options:`（macOS 11 至 13 使用 `activateWithOptions:`）。后台重启不移交前台。
- **窗口模式下的全屏控件。** 窗口模式下游戏窗口保持 `NSWindowCollectionBehaviorFullScreenPrimary` 且不可调整大小。绿色按钮和 View > Toggle Full Screen（Ctrl+Cmd+F）可请求在两种模式间切换。只有进入全屏的过渡才添加可调整大小的样式，返回窗口模式时移除。在全屏中更改的分辨率会应用到恢复后的窗口。
- **窗口大小与 Retina。** `[CHOSEN, not recovered]` 若窗口能放下，窗口内容每个后缓冲区像素对应一个点。否则，扣除窗口装饰占用的空间后，等比缩放到屏幕可见区域能容纳的最大尺寸。窗口尺寸不会除以 Retina 后备缩放系数。在 1440x900 点的桌面上，1440x900 缓冲区几乎填满可用区域，不会缩成 720x450 点的窗口。可绘制区域保留所选像素尺寸。
- **分辨率选项。** `[CHOSEN, not recovered]` macOS 按逻辑点尺寸列出可供 GUI 使用的 CoreGraphics 模式。HiDPI 模式使用「看起来像」（looks like）的尺寸，1 倍模式使用像素尺寸。若存在 HiDPI 模式，则略去宽或高超过最大 HiDPI 逻辑尺寸的选项。非 Retina 显示器保留所有可用尺寸。列表去重后按宽度、高度和刷新率排序，报告为 0 Hz 时采用面板刷新率。列出的模式表示内部渲染尺寸，不会切换显示模式。在 2560x1600 的 MacBook Pro 面板上得到 720x450、800x600、825x525、1024x640、1024x768、1152x720、1280x800、1440x900、1650x1050 和 1680x1050。M2 的 2560x1664 面板提供 1024x665、1280x832、1470x956 和 1710x1112。M2 的新档案会选择列表中的桌面逻辑点尺寸（该桌面设置下为 1470x956），跳过其 2940x1912 后备尺寸。VideoOptions 保留宽度至少为 800 像素的 32 位模式。菜单原样复制此列表，不按宽高比、最大尺寸或桌面尺寸过滤。「中」和「低」明确选择 800x600，「高」选择 1024x768。抗锯齿关闭，视距比例依次为 0.9、0.75 和 1.0，与原版 `RendDX9.dll` 0x1000F390 的记录一致。各平台共用该预设行为。之后手动选择列出的分辨率时，就使用指定条目。无界面检查中，`bf2_display_mode_policy_check` 覆盖逻辑模式选择和窗口适配。`python3 Code/Tests/macos_resolution_list.py out/build/client-effects` 使用一对显示模式环境钩子控制的适配器元数据夹具，在构建 `bf2_client` 后检查实际的渲染器和选项列表以及「中」预设。两项检查都不会创建窗口或启动游戏。以 Intel 的十个 60 Hz 逻辑模式和 1680x1050 桌面测试，宽度至少 800 的九个尺寸都进入了选项列表，包括 1680x1050。
- **运行时模式与布局。** `[CHOSEN, not recovered]` 切换全屏时采用渲染器已应用的视频设置，包括 MSAA、深度和垂直同步。即使档案已应用 1680x1050、60 Hz 和 8 倍 MSAA，启动时的参数结构中仍可能保存 800x600、85 Hz，因此每次切换前都要刷新。进入全屏时保留适配器列出的模式及其刷新率。对于未列出的模式，沿用全屏启动策略，采用 `DisplayModePolicy::preferredMode`。由 `injectRequestedMode` 添加的仅用于窗口的尺寸不计为显示模式。全屏不支持所选 MSAA 时改为关闭。退出全屏时保留已应用的模式。两个方向都会在重置设备前调整宿主大小，并发送与应用视频选项相同的变更前事件和打包分辨率事件。因此可绘制区域、恢复后的窗口、菜单影片缩放、Swiff 视口和指针映射都使用相同的渲染尺寸。图层保留 `kCAGravityResize` 和 `updateMagnification` 的缩放行为。

  原版 `BF2.exe`（1.50、x86）在 0x453130–0x4531AB 复用参数结构，只发布仅携带高度的渲染器事件 1。其引擎处理函数位于 0x4097DB–0x409860，只有收到载荷中打包了宽度和高度的事件 2 才调整影片和 Swiff 视口的大小。这些共用的还原函数保留原有行为，由 Cocoa 增加模式选择和分辨率通知。`macos_resolution_list.py` 还会借助窗口、重置及事件夹具运行生产版切换逻辑，涵盖桌面尺寸和较小的已列模式档案、未列出的刷新率、注入的窗口尺寸、受支持和不受支持的 MSAA、修改选项后退出全屏，以及两个切换方向。它会检查重置前宿主是否已调整大小，以及重置后是否发出打包的布局通知。这些都是无界面约定检查，AppKit 动画和渲染后的菜单外观仍需在屏幕上确认。
- **用户离开全屏空间。** 标题栏按钮和系统全屏快捷键都能让窗口离开其独立空间。引擎下次处理消息时，原生请求和已完成的 AppKit 切换均经过 `BF2Render::toggleFullscreen`，也就是原版 Alt+Enter 的切换路径。窗口标志、渲染器重置、`GSFullScreen` 和渲染器事件都会相应更新。再执行一次全屏命令即可返回全屏。通过绿色按钮或快捷键进入时遵循相同规则。运行时执行 `SettingsManager.boolSet GSFullScreen 0` 或 `1` 也使用这条路径。若显式设置和宿主状态都与引擎不一致，显式设置优先。视频选项提供分辨率和画质，没有单独的全屏开关。`+fullscreen` 仍用于选择启动模式。同步需等渲染器创建后在 AppKit 回调之外执行，采用上述已应用或首选的后缓冲区模式及现有焦点和鼠标规则。等待中、被拒绝或超时的空间切换会保留请求的模式以及上述重试和激活策略。
- **焦点与鼠标。** 引擎以 AppKit 报告的状态判断焦点。游戏窗口必须是主键盘输入窗口、应用处于活动状态，且窗口的全屏空间为当前空间（`syncFocus` 由委托回调、活动空间通知触发，每轮消息处理还会调用一次，因此没有回调报告的变化只会延迟一帧）。离开游戏空间前往另一应用时，与平常切换应用一样，游戏失活，输入焦点检查不再放行，光标重新显示并恢复与鼠标的关联。返回后恢复捕获。若切换到空白桌面空间，应用可能仍为活动应用，窗口也仍为主键盘输入窗口。宿主查询 `window.isOnActiveSpace`，将不在当前空间的窗口视为失焦（`spaceHidden`），让鼠标在这种情况下也能释放。除了激活时将游戏窗口设为主键盘输入窗口（「启动过程」第 3 项），宿主不会主动请求该状态或修复焦点。应用在前台时，如焦点检查丢弃输入，就输出报告（`[host] input dropped: ...`，最多每秒一次）。
- **替换的旧逻辑。** 此前宿主在显示窗口时请求激活，数秒后的第一帧才注意到响应。在此之前，游戏一直以窗口形式停留在桌面上。配套机制包括十秒内重复请求激活、记录宿主首次检查的时间、按进程祖先关系区分启动器与无关进程、记录用户点击切走的应用、环境中的重启标记、通过程序坞重置、回退到系统状态和自动修复焦点。这些机制现已移除。启动请求只保留序号、时间戳和五秒截止时间，不再依赖进程祖先、点击或程序坞，macOS 14 及更高版本上也没有强制激活的后备方案。保留下来的机制如上所述，包括 `syncFocus`、未激活应用的全屏请求等待、丢弃输入报告，以及宿主自行运行事件循环的三次限时等待（激活 1 秒、进入空间 3 秒、重启交接 2 秒）。等待期间仅向 AppKit 传递事件，此时的输入不会传入引擎。加载服务暂存的事件会先于队列中较新的事件交给 AppKit，不会送到游戏输入层。
- **日志。** 依次记录 `[host] launch: finished after N ms (activation policy at the start: ...)`、`[host] launch frontmost: ...`、`[host] activation requested at launch (#1, 0 ms since the first request)`，再记录 `[host] application active after N ms` 或 `[host] application not activated within N ms ...`。macOS 14 及更高版本上，若启动时未激活，且启动激活请求曾获响应后又失活，还会记录 `[host] window ordered in while the application is inactive (frontmost: NAME pid N)`，随后记录 `[host] activation requested at window order-in (#2, N ms since the first request)` 和 `[host] activation requested at visible window (#3, N ms since the first request)`（以此类推，间隔至少一秒，限于调入窗口后五秒内）。激活时只记录一次 `[host] application active N ms after the first request (last request #K, M ms ago)`，即使激活发生在所有请求结束后也是如此。最后一次请求的编号和距今时间可表明 AppKit 响应前的最后一次请求，但无法证明该请求引发了激活。`[host] full screen: ...` 各行标记每个步骤，包括正在进入、N 毫秒后进入空间、窗口模式、通过系统退出、等待激活、切换被拒绝及重试、空间离开或回到屏幕。`[host] restart: ...` 说明重启时移交了什么。

调整后的请求逻辑已编译并通过无界面检查（`Code/Tests/macos_input`，涵盖请求间隔和截止时间、可见性、11 至 13 版上的单次请求、强制焦点、延迟激活时启动待处理的全屏切换、窗口创建前丢失启动激活并在调入窗口时重新请求，以及焦点、丢弃输入和拒绝检查）。该修订版未运行任何会打开窗口的程序。`Code/Tests/macos_host` 及其启动检查和 `--fullscreen-start` 只完成了编译。权限提示后实际的协作激活、全屏动画、重启交接和活动空间焦点均尚未在此版本验证。手头没有 macOS 11 至 13 系统，仅模拟了对应分支。Apple 芯片尚未运行过这一流程。

<a id="pr-55-integration"></a>

## 集成 PR #55

根据项目所有者要求，集成 PR #55，在所有生产源码中将 S2.7 临时采用的原生位宽 vc71 容器替换为该 PR 的原生 STL 实现。PR 中的 `_M_IX86` 原版检查取代了 S2.2 中与之冲突的 Apple 对象大小分支。下文 S2.2 和 S2.7 的历史测量描述的是当时各阶段的情况，当前容器实现已经变化。

macOS x86_64 上的 `bf2`、`bf2_aidll` 和排除渲染器的 `bf2_client` 目前均能通过编译和严格链接。121 个渲染器翻译单元中仍有 101 个失败，100 个因缺少 Windows/DirectX 头文件，另一个因 MSVC 格式化函数名称。仍需静态插件预链接和私有符号清单。集成报告记录了前后测量结果、冲突处理方式，以及导致此处无法记录 Git 合并父提交的沙箱限制。尚未测试新的启动或游戏路径。

S2.10 的第 5、6、8 条规则（POSIX 数据发布、UTF-16 文件边界和紧凑布局数据）已记录在 S2.10 的线程笔记中，包含完整的 volatile/Interlocked 清单、Intel 检查以及由项目所有者在 M2 上运行的 TSan 包。

<a id="loading-without-the-spinning-wait-cursor"></a>

## 加载时避免出现旋转的等待光标

`[CHOSEN, not recovered]` 地图加载在主线程上持续数十秒，期间不处理消息。Windows 会将繁忙应用的消息排队，自行播放光标动画（菜单的 `cursor_busy.ani`）。在 macOS 上，如果应用数秒未读取窗口服务器的事件，系统就会在其上显示旋转的等待光标，游戏 `.ani` 光标的动画只能由宿主推进。原版在每次受频率限制的加载步骤（`GameLogic` 的加载回调，1/30 秒）和每次加载效果时（`shaderLoadingEvent`）都通过 `ECMenuMenuEvent_UpdateLoadingScreen` 重绘加载画面。现在 `ModuleGame::handleEvent` 还会在这里调用 `ClientHost::serviceWhileBusy()`（无论是否重绘，最频繁每 50 毫秒一次）。Cocoa 宿主取出窗口服务器队列里的事件并暂存，同时推进光标动画。下一轮消息处理会优先按顺序派发暂存事件，因此焦点变化、快捷键和游戏输入到达引擎的时机不变。加载期间在游戏视图外（标题栏、菜单栏）的按下事件不会延迟交给 AppKit，连续指针移动只保留最后一次，退出请求（程序坞的「退出」）则在下一轮消息处理时执行。繁忙期间运行循环触发的焦点回调不会改变焦点，等到下一轮消息处理再更新。全屏切换正在排队或执行时暂停繁忙期间的事件服务，切换操作和回调仍由真正的消息循环或宿主的限时等待处理。仅服务 AppKit 的这类等待会先清空暂存事件，不将它们传入引擎（见上文「原生全屏」）。若某段加载期间既不推进加载计数器，也不加载效果或等待效果构建（见下一段），就不在覆盖范围内。SDL 宿主不执行任何操作。

首次加载（尚无效果缓存）时，耗时最长的是等待原生效果构建。`RaShader::build` 会对加载的每个效果启动一个渲染遍次，该遍次需要效果的着色器（`Effect::ensureShaders`），而一次构建可能耗时数秒。因此，在 macOS 主线程上，效果外观接口通过带服务的等待（`bf2fx::native::wait`、`Service`）约每 50 毫秒调用一次 `ClientHost::serviceWhileBusy()`。主线程此时绝不会亲自执行构建。若队列中的工作线程均未启动该任务，就立即为它创建独立线程，栈大小和 QoS 类别与主线程相同（即此前在主线程构建时的配置）。若已有工作线程在执行，则采用相同的定时等待。拒绝表中没有记录的源码，其同步构建（`bf2fx::native::compile`）也以相同方式运行。条目、缓存写入和编译诊断不变，其他线程和 Linux 客户端仍按原方式等待。服务由外观接口提供，因此效果库不依赖宿主。完成回调仍在构建线程执行，先于对应的 future 就绪。它捕获的缓存输入、加锁保护的待处理映射表与跟踪记录、已同步的预热计数器都能安全地在工作线程使用。若无法启动带服务的构建线程，就通过 future 传递异常，避免在当前线程编译。该线程上的构建或完成回调抛出异常时，同样会使共享 future 就绪并移除任务。若服务抛出异常，它所持有的构建仍会继续运行，供其他等待方取得结果。无界面检查 `bf2_fx_wait_check`（按需构建）覆盖绕过队列、重复服务、重复提交与并发等待、完成回调与服务异常、拒绝以及编译条目一致性。检查使用真实编译，通过暂时阻塞完成回调确保长时间等待可以稳定复现。屏幕上的加载效果、光标动画及是否消除了旋转等待光标，仍需运行客户端验证。

<a id="shader-compilation-while-the-window-is-in-the-background"></a>

### 窗口位于后台时的着色器编译

`[CHOSEN, not recovered]` 原生效果编译以及 Metal 库和管线的构建都在工作线程执行，无需按帧推进，也不依赖可绘制区域。全屏窗口失活会暂停引擎帧处理，休眠 100 毫秒并跳过菜单和世界渲染。以前，已完成的效果只在 `Present` 时创建设备着色器对象，因此失活的客户端即使完成了效果缓存，这些效果也要等恢复渲染才进入 Metal 预构建队列，构建就此停滞。现在消息循环也会发布已完成的效果（`bf2metal::createFinishedEffectShaders`，每次少量），期间不绘制，也不改变焦点。工作线程优先级保持不变，客户端没有为这些构建向系统声明活动。后台吞吐量是否需要调整优先级或声明活动尚未测量。

<a id="g2-graphics-subset"></a>

## G2 图形接口子集

按项目所有者要求，G2 工作包使用 D3D9/D3DX 子集声明编译全部 122 个渲染器翻译单元（原有 121 个，加上原生后端边界）。现在 `BF2_MACOS_LINK_RENDDX9=ON` 可将渲染器严格链接到 `bf2_client`，没有未解析符号或重复符号。从 `Direct3DCreate9` 开始的全部 32 个图形自由函数都会输出诊断并中止。未运行客户端。Windows 转发、Metal 渲染和原生显示模式策略仍待处理。工作包报告记录了选择依据、API 数量、静态镜像共享、验证和协调者使用的启动命令。下文较早的缺失头文件统计反映各自测量时的状态。

<a id="g3-metal-device"></a>

## G3 Metal 设备

按项目所有者要求，G3 工作包以原生默认设备适配器替换 `Direct3DCreate9` 的未实现边界，并实现默认 Metal 表面与交换链、视口、清屏与呈现、调整大小和重置。在 `Code/Tests/macos_metal_device` 中增加 GPU 测试程序。格式、能力和模式查询采用明确的原生策略。所有状态、着色器、绘制和 D3DX 操作仍会在具名的未实现边界停止。G3 使用主屏模式元数据，不切换模式，且仅在查询设备能力后才提供初始 D24S8 候选项。预计下一个启动停止点是 StateManager 重新应用默认值时调用的 `IDirect3DDevice9::SetRenderState`，位于 `initRenderer` 返回和引擎输入初始化之前。工作包报告区分编译与链接检查和仅由协调者执行的 GPU 与客户端验证，并记录具体命令。

按项目所有者要求，G3b 工作包在该后端上增加 D3D 状态与默认值缓存及 Metal 映射、顶点声明、纹理与缓冲区、锁定、上传、回读、复制、非默认目标和 EVENT 查询及空 OCCLUSION 查询。不支持的状态值先保留，在绘制时拒绝。绘制、着色器创建和所有 D3DX 与效果入口仍属未实现边界。启用渲染器的客户端、默认客户端和专用服务器严格链接及 CPU 检查均通过。GPU 测试程序已为 x86_64 与 arm64 编译，等待协调者运行。根据源码检查，挂载所需资源后，下一个启动停止点可能是为 PortedFontShader 调用 D3DXCreateEffect，尚未通过运行客户端确认。上文 G3 的 SetRenderState 停止点描述的是早期仅实现设备的里程碑。

<a id="g3c-d3dx-helpers"></a>

## G3c D3DX 辅助函数

按项目所有者要求，G3c 的 D3DX 辅助函数在 G3b 资源之上实现了清单中的非效果功能，包括表面转换、DDS/TGA/BMP/PNG 加载、mip 层级、填充与渲染到表面、数学运算与半精度浮点、原生网格和缓冲区。仅实现启动时抗锯齿探测所需的汇编功能，通用汇编仍保留具名停止点。CPU 和运行时检查器检查通过，资源扫描解码了 10,980 张图像，并明确拒绝了一个非图像文件。启用渲染器的客户端、默认客户端和专用服务器严格构建均通过。GPU 测试已编译，等待协调者执行。尚无依据表明客户端实际运行已推进到新的位置。预计下一个停止点仍是为 PortedFontShader 调用 D3DXCreateEffect。效果代码未改动。工作包报告列出剩余停止点、数值与编解码限制及协调者使用的命令。

<a id="menu-backend-p6"></a>

## 菜单后端（P6）

按项目所有者要求，P6 菜单后端工作包支持局部或超大视口和裁剪区的清除、Present 标志与窗口覆盖，并通过 G3c 用 ImageIO 加载 JPEG。CPU、参考实现对照和运行时检查器检查均通过。GPU 测试组已准备好，等待协调者执行。构建结果、API 限制和剩余未实现边界见工作包报告。

Cocoa 层放大内部分辨率的可绘制区域时采用最近邻采样（`[CHOSEN, not recovered]`），以便 Retina 放大后仍保留位图文字的边缘。原版字体路径对照和合成器验证仍待完成。

登录影片会预选 `GlobalSettings.defaultUser` 中保存的目录。PREFIX 选择报告记录了原版原生代码和影片中的依据、测试程序缺失的已保存默认设置，以及供协调者在不点击档案的情况下采集启动和 Manage → Back 流程的命令。[档案路径大小写后续调查](macos-profile-prefix.md) 解释了实际安装仍会丢失选择的原因（`Profiles/default` 被转为小写），并新增覆盖两次启动的检查。

经项目所有者批准的离线「连接到 IP」（Connect to IP）策略，在 ActionScript 执行后观察主菜单明确且可见的 `selectedPopup="connecttoip"` 请求，登录状态为 1 时选用已有对话框。这取代了早先的回调包装器，后者在所有者的采集记录中未触发。这项有意选择的客户端策略适用于所有重建平台。档案状态、影片文件、原生加入逻辑和数据包行为均不变。对话框和加入流程的实机验证仍由协调者负责。

<a id="overlays-without-multisampling"></a>

## 不使用多重采样的叠加层

开启多重采样时，RendDX9 会关闭 `D3DRS_MULTISAMPLEANTIALIAS` 来绘制叠加层（HUD、名牌、调试文本、帧计数器和控制台，见 `Renderer::render`，PE 0x100306D2）。此时 D3D9 用像素中心的覆盖率和颜色写入所有采样点，叠加层呈现与未开启多重采样一样的锯齿效果。叠加层四边形使用 D3D9 的像素中心约定，边缘经过像素中心。`Font::Ported` 的半纹素坐标依赖这一点。此前 Metal 后端忽略该状态，采用标准采样位置时每个边缘像素只有一半被覆盖。8 倍采样时，控制台字体的每个字形两侧都会有一列半亮度像素，右侧还会显示图集中下一单元格的首列（字体没有留白间隔）。`[CHOSEN, not recovered]` 在 `Platform/Gfx/Metal/DrawBridge.inc`（`passFor`）中模拟此行为。在多重采样目标上关闭该状态进行绘制时，使用所有采样点都位于像素中心的渲染遍次。状态改变就开始新的遍次。不支持可编程采样位置的 GPU 仍用标准位置。GPU 检查 `macos_metal_device`（`msaaAliasedGlyphChecks`）会分别在开启和关闭该状态时，在 4 倍采样后缓冲区上绘制字形四边形。

<a id="offline-shader-coverage-s1c"></a>

## 离线着色器覆盖范围（S1c）

按项目所有者要求，S1c 覆盖工作保持所有引擎和 MSVC 路径不变。选定的离线样本中，269 次 D3DX 编译尝试有 219 次成功（含两个原始对照），219 个效果全部解析成功，982/982 个内嵌着色器均在 Intel Iris Plus 655 上成功转换并编译为 Metal 库。剩余 50 次编译器拒绝均为引擎回退前实际进行的低规格编译尝试。排除了一个未启用的 Ra 模板片段，并记录其源码约定。另有三个独立回归效果带来八个通过检查的库。

已为具名着色器引用、固定数组引用和 SM1 纹理指令加入本地 MojoShader 补丁。动态状态表达式载荷得到保留并已列入清单，执行时仍会停在具名的求值器边界。以上结果仅涉及着色器库，尚未验证原生 ID3DXEffect、管线或绘制。

<a id="milestone-1-status"></a>

## 里程碑 1 状态

实测环境为 macOS 15.7.7（Darwin 24.6.0）、Intel i7-8569U（x86_64）、Command Line Tools 中的 Apple clang 17.0.0、CMake 4.4 和 Unix Makefiles。

| 阶段 | 结果 |
| --- | --- |
| 编译 `bf2`（x86_64） | 通过。使用 `-j4` 从干净状态开始约需 6 分钟。 |
| 链接 `bf2`（x86_64） | 通过 `ld64` 严格链接，无未解析符号。链接 `@rpath/libdice_py.dylib`、SDK 的 ncurses、libc++ 和 libSystem。 |
| `dice_py` / `dice_py_check_run` | 通过，涵盖解释器启动、64 位 `PyCObject` 往返、40 个内建模块、zlib 和回环 UDP。 |
| arm64 交叉编译（`-DCMAKE_OSX_ARCHITECTURES=arm64`） | `bf2`、`libdice_py.dylib` 和 `dice_py_check` 已编译并链接。当时没有可用的 Apple 芯片设备，未运行。 |
| 生产启动路径 | 已通过 `main -> BF2::init -> BF2Engine::startGame -> GameServer` 到达。 |
| 套接字监听 | 已到达。游戏端口绑定 `127.0.0.1:16890`，GameSpy 局域网查询端口为 UDP 29911。 |
| 地图加载 | 已到达 `dalian_plant` 的 `gpm_cq` 模式、16 人图层。状态监视器显示 `Status: [playing]`，栈采样显示 `BF2Engine::mainLoop -> GameServer::update -> simulateFrame -> TriggerManager::handleUpdate`。 |
| 查询响应 | 在回环接口上进行 qr2 基本信息查询，返回主机名、地图 `Dalian Plant`、模式 `gpm_cq`、`gamemode openplaying` 和主机端口 16890。 |
| 关服并重新绑定 | 在 ncurses 控制台输入 `quit` 后，进程在 0.2 秒内以状态 0 退出并释放端口。随即第二次运行时成功绑定同一端口并到达相同状态。 |
| 玩家加入 | 未验证。没有客户端连接。 |

<a id="smoke-configuration"></a>

### 冒烟测试配置

- 资源取自项目所有者在 `~/Applications` 下 Wine 应用包内安装的 Windows 原版《战地 2》1.50，仅作只读使用。用 APFS 克隆（`cp -Rc`）将 `mods/`、`python/` 和 `pylib-2.3.4.zip` 复制到工作目录 `out/smoke/root`。运行后检查，参考安装目录中没有任何文件的修改时间晚于本次运行。
- 使用命令行 `bf2 +modPath mods/bf2 +config smoke_cfg/ServerSettings.con +mapList smoke_cfg/maplist.con`。无人值守运行时添加 `+noStatusMonitor 1`。通过 `quit` 退出的运行则在伪终端中使用状态监视器。
- 使用原版 `ServerSettings.con`，设置 `sv.serverPort 16890`、`sv.internet 0`、`sv.serverIP` 和 `sv.interfaceIP 127.0.0.1`、`sv.gameSpyPort 29911`、`sv.voipEnabled 0`、`sv.useGlobalRank 0`、`sv.useGlobalUnlocks 0`、`sv.autoRecord 0`。地图列表为 `mapList.append dalian_plant gpm_cq 16`。
- 运行隔离由 `sandbox-exec` 提供。每次运行均使用同一限制配置，拒绝回环以外的所有出站流量，禁止访问 mDNSResponder 套接字（无 DNS）、写入参考安装目录和绑定端口 16567。因此 GameSpy 可用性检查的查找失败，SDK 按失败时放行的路径以局域网模式启动 qr2。未连接外部主机。
- 一次无人值守运行在主循环中持续约 3.5 分钟，以 `SIGTERM` 结束。另有两次伪终端运行，每次 120 秒，均以 `quit` 结束。

较早的一次尝试把 `+config` 和 `+mapList` 写成了绝对路径。服务器忽略了这两个参数，用模组的默认设置启动并绑定了 UDP 16567，远不到一分钟就被停止。当时没有其他进程绑定该端口。之后已在沙箱配置中加入禁止绑定 16567 的规则。传入这两个路径时都要使用相对于资源根目录的路径。

里程碑 1 未验证客户端加入、机器人（S2.6 现在已能构建原生 AI 镜像，服务器冒烟测试仍未验证）、地图轮换与重新加载、排名或互联网模式、PunkBuster、VoIP、录像、远程管理和长时间稳定性测试。

<a id="stage-1a-universal-build-and-m2-validation"></a>

## 阶段 1a 通用构建与 M2 验证

阶段 1a 和 S2.0 第 4 项遵循项目所有者的 [macOS 计划](../macOSplan.md)。这些构建和验证改动标记为 `[CHOSEN, not recovered]`。`macos-x64` 显式选择 x86_64。`macos-universal` 继承其 Unix Makefiles、SDK 和配置设置，选择 `arm64;x86_64`。Python 现有的编译器宏 `va_list` 覆盖对各架构切片独立生效。引擎行为和 MSVC 源码分支都没有变化。

用以下命令构建可复现的 M2 测试包。

```bash
cmake --preset macos-universal -B out/build/s1a-arm64
cmake --build out/build/s1a-arm64 --target bf2 dice_py dice_py_check bf2_aidll bf2_aidll_loader_check -j4
bash Code/Tests/macos_stage1a/package.sh out/build/s1a-arm64
```

Git 忽略 `out/m2/stage1a/`。其中包含五个 Mach-O 产物、两个 Python 检查模块、`run.sh`、`smoke.tcl`、`offline.sb`、`README.txt` 及产物来源和依赖信息。将整个文件夹复制到 M2 上并按其中的 README 操作。测试包不分发游戏资源。`run.sh` 的第一个参数是只读的 Wine 资源根目录。脚本在运行服务器之前会将 `mods/`、`python/` 和 `pylib-2.3.4.zip` 用 `cp -Rc` 克隆到测试包下。

冒烟测试使用里程碑 1 的沙箱规则，通过配置参数传入受保护的参考路径。只允许回环出站流量，禁止访问 mDNSResponder 套接字、写入参考目录和绑定端口 16567。UDP 16890 或 29911 被占用时拒绝启动，离线配置采用相对路径。真正的专用服务器可执行文件在 PTY 中运行 60 秒后，脚本发送 `quit`。若提前退出或关服超过 30 秒，则明确报告失败。脚本将机器架构、型号、退出码和每份日志的最后 50 行写入 `results.txt`，完整日志保存在旁边。Python 部分使用与 `dice_py_check_run` 相同的可执行文件和输入。AI 加载器检查不调用 `initDll`，也不能证明机器人行为正常。

代理沙箱拒绝嵌套运行 `sandbox-exec`，报错 `sandbox_apply: Operation not permitted`，也拒绝执行 `sysctl hw.model`。不提供脱离沙箱运行服务器的后备方案。M2 原生运行仍由项目所有者完成，仅完成编译和链接还不能算完成阶段 1a。

本工作树的实测环境为 Apple clang 17、macOS 15.7、Intel 主机。

| 验证项 | 结果 |
| --- | --- |
| 配置 `macos-x64` | 通过，缓存中的架构明确设为 x86_64。 |
| 通用构建，显式指定五个目标及默认 `cmake --build ... -j4` | 通过，退出码 0。可执行文件和 dylib 均严格链接。无需修复引擎源码。 |
| 对 `bf2`、`dice_py_check`、`bf2_aidll_loader_check`、`libdice_py.dylib` 和 `libaidll.dylib` 运行 `lipo -archs` | 均包含 x86_64 和 arm64。 |
| 测试包 `arch -x86_64` 预演 | AI 加载器退出码 0。Python 检查完成初始化、指针往返、内建模块导入和 zlib 操作后，在回环绑定时以退出码 2 结束（`Operation not permitted`）。 |
| 沙箱预检 | 退出码 71（`sandbox_apply: Operation not permitted`）。服务器未启动，未创建资源克隆。 |
| 测试包整体退出码 | 1。未通过完整的 Python 运行时检查或服务器冒烟测试。 |
| M2 原生运行 | 待项目所有者按 `out/m2/stage1a/README.txt` 执行。 |

通用构建产物仅依赖包内的 `libdice_py` 和 macOS 系统库。检查中已验证复制后的测试包可以加载，另用 `otool` 检查了 arm64 依赖。包内将本地预演结果保留为 `results-x86_64.txt`，与 `results.txt` 并列存放。阶段 1a 未运行任何生产服务器路径。

<a id="arm64-measurement"></a>

### arm64 测量

仅针对 arm64 的测量使用真正的客户端源码清单，禁用渲染器，指定 `DEDICATED=0`，强制包含构建和平台头文件，采用 C++14、libc++ 及 Apple clang 17。

```bash
cmake --preset macos-x64 -B out/build/s1a-arm64-client -DCMAKE_OSX_ARCHITECTURES=arm64
cmake --build out/build/s1a-arm64-client --target bf2_client -j4 -- -k
```

详细结果和剩余工作已记录在阶段 1a 报告中。启用出错后继续构建的模式后，构建在客户端链接前以退出码 2 结束。1,016 条客户端、插件及第三方库命令中（不含 Python 和已禁用的渲染器），984 条生成了目标文件。受前置依赖阻塞的三个宿主翻译单元通过了语法检查。其余 29 个翻译单元共报出 61 个错误。第二轮检查覆盖全部 32 个缺失目标文件，分别在两种架构上使用各自真实编译命令并添加 `-fsyntax-only
-ferror-limit=0`，未屏蔽断言。

**已评估的断言中没有发现 arm64 与 x86_64 的大小差异。** S2.2 的 180 处原生断言均保留原有值。此前推迟处理的三处断言在两种架构上以同样的方式失败。

| 检查项 | 现有预期大小 | x86_64 实际大小 | arm64 实际大小 |
| --- | ---: | ---: | ---: |
| `SwiffPlayer.cpp:86`, `SwiffPlayer` | 1120 | 1176 | 1176 |
| `SwiffPlayer.cpp:528`, `LocalProfileRecord` | 176 | 200 | 200 |
| `BF2Render.cpp:108`, `RendererDisplayMode` | 40 | 72 | 72 |

| 失败类别 | arm64 翻译单元数 | arm64 错误数或位置数 | 对照中的 x86_64 错误数 |
| --- | ---: | ---: | ---: |
| MS 风格内联汇编（仅 arm64） | 27 | 58 | 0 |
| 推迟处理的大小断言（共用） | 2 | 3 | 3 |
| 其他 arm64 特有类别 | 0 | 0 | 0 |

汇编错误分布在 BFMeme（8 个翻译单元、12 个代码块）、Menu（18 个、42 个）和 Math（1 个、4 个）。本轮没有致命的头文件包含错误掩盖其他错误。测量覆盖当前客户端目标，包括 SwiffPlayer 和 BF2Audio，排除阶段 3 的渲染器目录树。未验证 Clang 在 x86_64 上接受的汇编。本地诊断、测量驱动程序和 JSON 清单位于 `out/build/s1a-arm64-logs/`（`build-client-arm64.log`、`triage.py`、`triage.json`、`triage-arm64/`、`triage-x86_64/`）。内联汇编转换由 S2.1 负责。精度、浮点转整数语义、原子操作、磁盘上的 `wchar_t` 以及 M2 原生 ThreadSanitizer 验证仍由 S2.10 负责。仅凭编译成功无法检查这些项目。

<a id="what-changed-and-why"></a>

## 改动及原因

| 区域 | 改动 | 原因 |
| --- | --- | --- |
| `CMakeLists.txt` | 定义 `BF2_BUILD_POSIX` 系列，成员为 `BF2_BUILD_LINUX` 和 `BF2_BUILD_MACOS`。 | 原 Linux 代码块中实际属于 POSIX 的部分现供两个移植版共用，仅 Linux 专用选项保留在 `BF2_BUILD_LINUX` 下。MSVC 和 Linux 设置不变。 |
| `CMakeLists.txt`、`Code/AidllAbi/`、`AI/AIDLL/AI/AIBot/BotMain.h`（S2.6） | 原生 POSIX `bf2_aidll`、私有符号、明确的 `fullInvert` 停止点和固定底层类型的枚举定义。 | 没有绕过任何 AI 未实现边界。 |
| `CMakeLists.txt` | macOS 下为 GameSpy SDK 定义 `_MACOSX`，为引擎翻译单元定义 `BF2_PLATFORM_POSIX`，使用 SDK 的 ncurses（没有宽字符版）、`@loader_path` 运行时搜索路径和 `-Wl,-map`，输出到 `bin_macos/`。 | Darwin 编译器不定义 `__unix__`，而 `UnixFileSystem`、`UnixFileStream` 和 POSIX 状态监视器会检查该宏。SDK 不含 `libncursesw`。`$ORIGIN` 和 `-Map=` 是 ELF 的写法。 |
| `CMakePresets.json` | `macos-x64` 配置和构建预设。 | 采用 Unix Makefiles（无 Ninja）、`RelWithDebInfo`、`CMAKE_OSX_SYSROOT=macosx`。CMake 4 不再默认设置 sysroot，未指定时 Apple clang 会先搜索 `/usr/local/include`（Homebrew）。 |
| `External/python-embedded/linux/CMakeLists.txt` | 支持 Darwin 并选择 `../macos/pyconfig.h`。对 `_localemodule.c` 使用 `-U__APPLE__`。macOS 上不使用 `--no-undefined`。 | 见 [macos/README.md](../Code/BF2/External/python-embedded/macos/README.md)。 |
| `External/python-embedded/macos/pyconfig.h` | Darwin x86_64 的 configure 输出，包含 `HAVE_BROKEN_POSIX_SEMAPHORES` 和 arm64 的 `VA_LIST_IS_ARRAY` 覆盖。 | Darwin 的 `sem_init` 会以 `ENOSYS` 失败。arm64 的 `va_list` 是指针。 |
| `External/GameSpy/common/gsPlatformSocket.h` | `_MACOSX` 套接字调用宏仅适用于 C。 | C++ 中的函数式宏 `connect` 会改写 `StatsManager::connect`。已记录于 `External/GameSpy/LOCAL_CHANGES.md`。 |
| `Core/PluginDll.cpp`、`Game/Main/OpenBF2Console.cpp` | macOS 上使用 `lib<name>.dylib`。 | 适配共享库后缀。 |
| `IO/File/FileManager.h` | 增加 libc++ 容器宽度断言。 | 原有原生分支断言的是 libstdc++ 宽度（libc++ 中 `std::string` 为 24 字节）。 |
| `Core/System.cpp`、`Animation/BoneAnimation/RagDollTemplate.cpp` | 在 `__aarch64__` 上读取 `cntvct_el0`。 | POSIX 时间戳辅助函数此前使用 x86 `rdtsc` 内联汇编。 |
| `Core/ClassFactoryInstantiations.cpp` | 移除一处重复的显式实例化。 | Clang 拒绝该写法，GCC 在 `-fpermissive` 下接受。改动与工具链无关。 |
| `IO/Network/.../UDPSocket.cpp`、`ProtocolLayer/NetServer.cpp` | 调用 `htons`/`htonl` 时不加作用域限定。 | Darwin 上二者都是宏，无法解析 `::htons`。改动与工具链无关。 |
| `Sound/ObjectSoundNode.cpp` | `static const Mat4 s_zero{}`。 | 对于没有用户提供的构造函数的 const 对象，Clang 拒绝默认初始化。两种写法的静态存储区原本都为零。 |
| `CMakeLists.txt`（S2.0） | macOS 上新增 `bf2_client`、`bf2_renddx9_static`、`bf2_swiffplayer_static`、`bf2_bf2audio_static`、`bf2_plugin_kit_static`、`bf2_vorbis_static`、`bf2_voipserver_client_objects`，在 `bf2_client_objects` 上定义 POSIX 宏。 | 提供客户端目标。DLL 替换已退出使用（议题 #7），因此插件静态链接。 |
| `Code/StaticPlugins/`、`Core/PluginDll.cpp/.h`（S2.0） | POSIX 加载器包装函数查询静态插件表，包装函数声明于 `PluginDll.h`。 | 保持引擎 `LoadLibraryBf`/`GetProcAddress` 的调用点不变。 |
| `Core/ModuleRegistry.cpp`（S2.0） | 非 Win32 客户端通过 POSIX 包装函数加载 BF2Audio。 | 客户端分支原本为 `LoadLibraryA` 包含 `<windows.h>`。 |
| `RendDX9Abi/PluginAbi.h`（S2.0） | `/MD` 检查接受 `BF2_STATIC_PLUGINS`。 | 静态链接的插件天然与宿主共享 CRT。 |
| `Game/Main/BF2.h`、`Menu/Bf2HudBuilder.cpp`、`External/base/tu_types.h`、`tu_math.h`（S2.0） | 为所有客户端声明控制台环形缓冲区，使用 `!= nullptr`，将 x86-64/AArch64 视为小端，关闭 OS X 浮点宏。 | 与工具链无关的编译修复，见排查记录。 |
| `CMakeLists.txt`、`Core/ModuleRegistry.cpp`（S2.7） | 在 Darwin 上启用 `OBJCXX`，将 `CocoaHost.mm`/`MacGamepad.mm`（ARC）和六个框架加入 `bf2_client`，从 macOS 客户端清单移除 DirectInput 翻译单元，在 `__APPLE__` 下用 DX8 CID 注册 `MacInputDeviceManager`。 | 将 S2.4 工作包接入客户端目标。 |
| `RendDX9Abi/Vc71Layout.h`、`Vc71Vector.h`、`Vc71String.*`、`Vc71Map.h`（S2.7） | 引入 `BF2_VC71_RETAIL_LAYOUT`，仅在 32 位构建中检查 x86 大小。`set_key` 和映射表的值偏移采用原生位宽。原始 x86 节点大小辅助函数保留 `[FRONTIER]` 停止点。 | 见[原生移植版中的 vc71](#vc71-on-native-ports)。MSVC x86 不变。 |
| `RendDX9Abi/DisplayModeAbi.h`（S2.7） | 在 `BF2_STATIC_PLUGINS` 下跳过 MSVC x86 的参数结构检查。 | 单一镜像共用一套 STL。 |
| `CMakeLists.txt`、`Code/StaticPlugins/*-private-symbols.txt`（S2.7） | 用 `ld -r` 预链接 SwiffPlayer、BF2Audio 和参与链接时的 RendDX9，全局变量在各镜像内私有。 | 见[插件全局变量](#plugin-globals)。 |
| `External/base/utility.h`、`container.h`、`gameswf/gameswf_{types,text,impl}.cpp`（S2.7） | `fmax`/`fmin`/`log2(float)` 放入命名空间 `tu_util`，以限定名调用。 | libc++ 在全局声明 C 库重载。这种做法保留 gameswf 的语义，且与工具链无关。 |

引擎在 `External/` 以外未使用 Linux 专用 API（`epoll`、`prctl`、`memalign`、`malloc.h`、`clock_gettime` 时钟、`/proc`）。POSIX 分支本来就使用 `select`、`pthread`、`gettimeofday`、`getrusage`、`dlopen` 和 `realpath`，这些接口在 Darwin 上都可用。GameSpy SDK 沿用其自带的 `_MACOSX` 分支。

<a id="remaining-milestone-1-items"></a>

### 里程碑 1 剩余事项

- **尚未重新构建 Linux 和 MSVC 版本。** 本机没有这两种工具链。CMake 改动保留了各自分支的设置，共用源码的修改也与工具链无关，但合并前仍需运行 `linux-x64` 构建和 MSVC 检查。
- **`bf2_os` 报告 `linux-64`。** `BuildNrUtil.cpp:getOS` 对所有非 Windows 构建都返回原版 Linux 的值，查询响应也会公布该值。macOS 服务器是否应公布其他值由项目所有者决定，改动可能影响服务器浏览器的筛选。
- **未处理信号。** 两个 POSIX 移植版的服务器都没有 `SIGINT`/`SIGTERM` 处理函数，因此无人值守的服务器只能绕过正常关服路径停止。控制台输入只能通过 ncurses 状态监视器提供。
- **`+config` 的绝对路径被忽略。** 上文已说明 macOS 上观察到的现象。需检查 Linux 是否有相同行为，以及这是否与原版 ELF 一致。
- **需审查的 Clang 诊断。** Clang 报告了 `if (this)` 检查（`-Wundefined-bool-conversion`，保留的原版保护逻辑）、通过不完整类型执行删除（`BF2Engine.cpp` 中的 `PerformanceLogging`、`BF2Window` 和 `BF2Render`，以及 `BFGraphCreator.cpp`）和通过 `void*` 删除。已传入 `-fno-delete-null-pointer-checks`，小型测试表明 Clang 在 `-O2` 下保留了对 `this` 的判空，但保证弱于 GCC。所有工具链上通过不完整类型删除都会跳过析构函数，这里仅记录，未修改。
- **arm64 仅验证了编译和链接。** 须在 Apple 芯片上运行 `dice_py_check_run` 和冒烟测试后，才能确认运行结果。

<a id="what-milestones-2-and-3-need-from-milestone-1"></a>

## 里程碑 2 和 3 依赖的里程碑 1 成果

- `BF2_BUILD_MACOS` 开关、构建预设以及 libc++/AppleClang 修复均可直接用于客户端镜像。S2.0 工作包增加了 macOS 的 `bf2_client` 目标和静态插件库，见[客户端排查](#client-triage-package-s20)。
- 沿用 macOS 的 `dice_py` 和 `@loader_path` 布局，客户端使用相同的解释器。
- 在 macOS 客户端中，插件为静态库。`PluginDll.cpp` 的 POSIX 包装函数先在 `Code/StaticPlugins` 中查找，找不到时再尝试 `lib<name>.dylib`。
- 冒烟测试程序（`sandbox-exec` 配置、伪终端中的 `quit`、克隆的资源根目录）可复用于本地客户端与服务器之间的回环测试。

<a id="frontier-for-milestone-2-the-client-platform-layer"></a>

## 里程碑 2 的待实现边界——客户端平台层

窗口宿主和输入层（工作包 S2.4）详见 [macos-s2-4.md](macos-s2-4.md)，包括 Cocoa 宿主、macOS 输入设备管理器、`DIK_` 表、引擎接入及客户端目标仍需连接的部分。

本阶段记录时，客户端镜像仅由 MSVC x86 配置使用 `/FORCE` 构建，其插件为独立的 32 位 Windows DLL。下表列出 macOS 客户端必须替换的平台依赖。规模按本源码树统计，工作量为实现首个可运行版本所需人周的粗略估计，假设下文所述的 64 位阻塞问题另行处理。

| 项目 | 位置 | 规模 | 工作量 |
| --- | --- | --- | --- |
| 入口点和窗口，包括 `WinMain`、`BF2Window`、消息循环、桌面模式保存与恢复 | `Game/Main/BF2.cpp`、`BF2Window.cpp/.h`、`BF2Engine.cpp` 和 `MainMenuLogic.cpp` 中的 Win32 调用 | 约 12 个文件引用 `HWND` 或窗口 API | 1–2 周，实现带有 `CAMetalLayer` 的 Cocoa `NSApplication`/`NSWindow` 宿主，处理焦点和全屏 |
| 键盘和鼠标，包括 DirectInput 8 设备管理器和 `DIK_` 扫描码 | `IO/Input/DX8InputDeviceManager`、`KeyboardDevice`、`MouseDevice`、`GameControllerDevice`、`FalconDevice`（`IO/Input` 中约 4,700 行） | 8 个文件使用 DirectInput 类型 | 1–2 周，将 `NSEvent` 和鼠标原始位移量（或 `GCKeyboard`/`GCMouse`）映射到现有 `DIK_` 键码，保持控制映射和 `.con` 绑定有效。无界面使用已有的 `NullInputDeviceManager`。 |
| 摇杆和 Novint Falcon | `GameControllerDevice`、`FalconDevice`、`External/NovintHFX` | 小 | `GCController` 需要数天。Novint SDK 仅支持 Windows，应保持禁用 |
| 音频，BF2Audio 插件 | `Sound/SoundEngine`（OpenAL 提供程序，`Sound/` 中约 11,400 行），随附的 Ogg/Vorbis | 一个 DirectSound 文件（`Sound/SoundEngine/Win32System.cpp`） | 约 1 周。引擎已经使用 OpenAL。macOS 自带 `OpenAL.framework`（已弃用但仍可用）。长期可选 OpenAL Soft，需要安装或随项目引入。 |
| 影片和界面播放器 SwiffPlayer | `Menu/Swiff*`、`Geom/SwiffRender.cpp`、`External/gameswf`、`External/base`、`SwiffPlayerAbi` | 41 个文件引用 Swiff 接口 | 渲染器就绪后，对平台的依赖很少，通过 `ISwiffRender` 绘制。需移植插件构建和 `vc71::` 宿主容器（见 64 位清单）。 |
| Bink 视频 | `GeomMisc/MenuRend/Video.cpp`、`ModuleGeomMisc.cpp` | 专有库 `binkw32.dll` | macOS 在同一 API 后使用随附的 FFmpeg Bink 解码器（`Code/BF2/External/ffmpeg-bink/README.md`）。 |
| 剪贴板、光标、伽马曲线、显示模式枚举 | `RendDX9/VideoOptions.cpp`、`RendDX9Init.cpp`、`Game/Main` | 小 | 数天，作为窗口宿主的一部分处理 |
| 语音（BF2VoipClient） | `VoipServerAbi`、客户端语音代码 | Windows 音频采集 | 暂缓。声音调用边界和 `voipStopTest` 例外已允许客户端在缺少该功能时继续运行 |

<a id="client-triage-package-s20"></a>

## 客户端排查（工作包 S2.0）

2026-10-22 在里程碑 1 所用机器上测量（Apple clang 17、CMake 4.4、Unix Makefiles、x86_64、`RelWithDebInfo`），分支为 `mac/s2-0-client`。除非另有说明，下列数字均为本源码树的编译实测结果。

<a id="target-status"></a>

### 目标状态

| 项目 | 状态 |
| --- | --- |
| 配置 | `cmake --preset macos-x64 -B out/build/<dir>` 定义 macOS 客户端目标。MSVC 和 Linux 目标不变。 |
| `bf2_client`（macOS） | `bin_macos/bf2_client` 与 `bf2`、`libdice_py.dylib` 位于同一目录，运行时搜索路径为 `@loader_path`，使用 `ld64` 严格链接。设置了 `EXCLUDE_FROM_ALL`。S2.11 现已能在所有断言启用的情况下构建和链接常规 x86_64 目标，未解析链接符号为零。执行沙箱拒绝 `sandbox-exec`，启动仍未验证，见 [S2.11](#client-startup-s211)。下文为历次排查情况，S2.0 中 1,178 个翻译单元有 284 个失败，S2.7 后 1,181 个中有 228 个失败，S2.5/S2.8 后 1,185 个中有 213 个失败。S2.9 的成功链接使用了测量用目标文件。 |
| 客户端目标文件 | `bf2_client_objects`，DEDICATED=0，macOS 现在定义 `BF2_PLATFORM_POSIX`、`_MACOSX` 和 `BF2_STATIC_PLUGINS=1`。886 个翻译单元中有 763 个通过编译。 |
| 插件镜像 | 静态库包括 `bf2_renddx9_static`（120 个翻译单元）、`bf2_swiffplayer_static`（40 个）、`bf2_bf2audio_static`（16 个），另有 `bf2_plugin_kit_static`（RendDX9Abi 堆、vc71 字符串和未实现边界工具集，4 个）与 `bf2_vorbis_static`（Ogg/Vorbis，23 个 C 翻译单元）。清单复制自 `Code/Build/{renddx9,swiffplayer,bf2audio}.cmd`，需要保持同步。 |
| 插件加载 | `Code/StaticPlugins/StaticPlugins.cpp` 保存名称表（`RendDX9`、`SwiffPlayer`、`BF2Audio`）。`Core/PluginDll.cpp` 中 POSIX 的 `LoadLibrary`/`GetProcAddress`/`FreeLibrary` 包装函数在调用 `dlopen` 前先查表，因此 `LoadLibraryBf("SwiffPlayer.dll")` 和 `BfSoundModule::init` 中的 BF2Audio 查找无需改动。各镜像的 `initDll`/`deinitDll` 函数对通过编译定义重命名（`bf2_renddx9_initDll`、`bf2_swiffplayer_initDll`），BF2Audio 的 `getSoundEngine`/`shutdownSoundEngine` 保留原名。 |
| 渲染器 | 始终链接进 `bf2_client`（Metal）。下文所述的无渲染器阶段曾将 `BF2_MACOS_LINK_RENDDX9` 开关设为 OFF，该开关已于 2026-11-23 移除。 |
| 输入 | 自 S2.7 接入起，在 macOS 上将 `MacInputDeviceManager`（工作包 S2.4）以 DX8 的 CID 和名称注册到 `InputDX8Module::getClassList`。从 macOS 客户端清单移除五个 DirectInput 翻译单元（`DX8InputDeviceManager`、`KeyboardDevice`、`MouseDevice`、`GameControllerDevice`、`FalconDevice`）。`CocoaHost.mm` 和 `MacGamepad.mm` 在 `bf2_client` 中按启用 ARC 的 Objective-C++ 构建（Darwin 启用 `OBJCXX`），目标链接 AppKit、QuartzCore、Metal、GameController、Carbon 和 IOKit。全部 S2.4 翻译单元和 `ModuleRegistry.cpp` 都能在 `macos-x64` 客户端构建中编译。 |
| TextureAtlasBuilder | 未构建，唯一调用方为渲染器。 |
| 服务器回归检查 | 完成这些改动后，`bf2`（macOS 服务器）在同一源码树中从干净状态重新构建并严格链接，未运行。未构建 Linux 和 MSVC 版本（本机无工具链）。共用源码改动均置于 `!defined(_WIN32)`、`BF2_STATIC_PLUGINS` 或 `BF2_BUILD_MACOS` 之后，或与工具链无关（`BF2.h`、`Bf2HudBuilder.cpp`）。 |

使用以下命令构建并复现。

```bash
cmake --preset macos-x64 -B out/build/s20-x64
cmake --build out/build/s20-x64 --target bf2_client -- -k -j6   # expected to fail; -k compiles the rest
```

排查过程使用逐翻译单元的驱动程序，依据 `compile_commands.json` 并传入 `-ferror-limit=0`（`out/build/s20-x64/triage/`，未签入），因此每个翻译单元都有独立的完整日志。

<a id="how-to-read-the-counts"></a>

### 如何解读统计数字

- **首个阻塞原因**取翻译单元首次报错的类别。Clang 遇到缺失头文件（`windows.h`、`d3d9.h`）会报致命错误，掩盖后面的所有问题。`static_assert` 失败则不属于致命错误。
- **断言之后的问题。** 对每个编译失败的翻译单元禁用 `static_assert` 后重新编译（用 `-include` 实现，仅用于测量，不进入任何实际构建）。284 个中有 131 个随后通过编译，另外 153 个存在断言之外的阻塞问题。它们就是完成 S2.2 和 vc71 断言处理后要做的工作。
- **内联汇编在 x86_64 上不会报错。** Clang 在 x86_64 上接受 MSVC `__asm` 代码块，并按其中的 32 位操作数汇编（`mov eax, ptr` 会截断 64 位指针）。这些翻译单元能编译，但运行时行为会出错。改用 arm64 `-fsyntax-only` 检查来测量（「unsupported architecture 'arm64' for MS-style inline assembly」）。

<a id="counts-per-class"></a>

### 按类别统计

| 类别 | 负责工作包 | 首个阻塞原因对应的翻译单元数 | 出现该类任一错误的翻译单元数 | 错误数 | 独立位置数 |
| --- | --- | ---: | ---: | ---: | ---: |
| 内联汇编 | S2.1 | 0 | x86_64 为 0，arm64 为 **25 个翻译单元、53 个代码块** | — | 53 |
| vc71 容器（布局断言） | S2.7 | 121 | 122 | 318 | 3 个文件共 8 处 |
| 大小断言 | S2.2 | 106 | 135 | 383 | 125 个文件共 218 处 |
| 调用约定 | S2.3 | 0 | 0 | 0 | 0 |
| Win32/DirectX API | S2.4、S2.5、阶段 3 | 26 | 125 | 129 | 27 个文件共 29 处 |
| D3DX | 阶段 3 | 0 | 0（被 `windows.h` 掩盖） | 0 | — |
| Bink/Novint | S2.8 | 2 | 4 | 4 | 1（`NovintHFX.h`） |
| 其他 | 见下文 | 29 | 31 | 154 | 2 个文件 |
| **失败总数** | | 1,178 个中有 **284** 个 | | | |

全量检查在修复 `base/tu_math.h` 之前完成。「其他」类 154 个错误中有 62 个源于 `SwiffPlayer.cpp` 中的 `renddx9abi::logf` 被该头文件的宏重命名。修复后重新检查这个翻译单元，还剩断言、`utility.h` 冲突和 MSVC CRT 调用问题。禁用断言后仍失败的 153 个翻译单元中，Win32/DirectX 占 119 个（其中 97 个属于渲染器），其他占 30 个（SwiffPlayer），Bink/Novint 占 4 个。

<a id="counts-per-directory"></a>

### 按目录统计

「仍失败」为禁用 `static_assert` 后的失败数量。

| 分组 | 翻译单元数 | 失败 | vc71 | 大小 | Win32/DX | Bink/Novint | 其他 | 仍失败 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 客户端 `Core/` | 27 | 1 | 0 | 0 | 1 | 0 | 0 | 1 |
| 客户端 `External/BFMeme/` | 58 | 57 | 0 | 57 | 0 | 0 | 0 | 0 |
| 客户端 `Game/` | 375 | 8 | 0 | 1 | 6 | 1 | 0 | 7 |
| 客户端 `IO/` | 52 | 5 | 0 | 0 | 4 | 1 | 0 | 5 |
| 客户端 `Menu/` | 95 | 52 | 0 | 47 | 5 | 0 | 0 | 10 |
| `bf2_bf2audio_static` | 16 | 4 | 3 | 0 | 1 | 0 | 0 | 1 |
| `bf2_plugin_kit_static` | 4 | 4 | 3 | 0 | 1 | 0 | 0 | 1 |
| `bf2_renddx9_static` | 120 | 119 | 111 | 1 | 7 | 0 | 0 | 97 |
| `bf2_swiffplayer_static` | 40 | 34 | 4 | 0 | 1 | 0 | 29 | 31 |
| 其余全部 | 391 | 0 | | | | | | 0 |
| **合计** | 1178 | 284 | 121 | 106 | 26 | 2 | 29 | 153 |

能顺利通过编译的有客户端的 `AI/`、`Animation/`、`Geom/`、`GeomMisc/`、`Math/`、`Physics/`、`RendDX9/`、`RendMisc/`、`Scene/`、`Sound/`（这些客户端目录中的渲染器和音频翻译单元在各自所属镜像之外为空），以及 GameSpy、zlib 和 TinyXML 目标文件、`bf2_vorbis_static`、客户端语音服务器目标文件和 `StaticPlugins.cpp`。

<a id="inline-assembly-s21"></a>

### 内联汇编（S2.1）

25 个翻译单元中有 53 个未受条件编译保护的 MSVC `__asm` 代码块在 arm64 上失败（行号为代码块起始位置）。它们在 x86_64 上均能以 32 位操作数编译，但存在运行时风险，不能算验证通过。

- `External/BFMeme/` 共 12 个代码块，涉及 8 个翻译单元，分别为 `AlphaFadeEffect.cpp:34`、`CullNode.cpp:43,61`、`Data.cpp:52,81`、`MovePointer.cpp:18,29`、`Quad.cpp:78`、`SetVariableSineAction.cpp:21`、`SetVariableSoftAction.cpp:19`、`TransformNode.cpp:41,66`。
- `Math/Mat4Inverse.cpp:13,23,34,62`（仅客户端的翻译单元）。
- `Menu/` 共 35 个代码块，涉及 15 个翻译单元，分别为 `BF2HudManager.cpp:73,97`、`BF2HudManagerAbilities.cpp:38,60,77`、`BF2HudManagerChatInput.cpp:26`、`BF2HudManagerInput.cpp:16,30,43,60`、`BF2HudManagerPointer.cpp:16,27`、`BF2HudManagerProjection.cpp:17,48,67`、`BF2HudManagerSpottedTarget.cpp:63,80,85,101,131`、`Bf2CullNode.cpp:48,65`、`Bf2TransformNode.cpp:20,34`、`BfListBoxData.cpp:24,687`、`BfNewListBoxNode.cpp:27`、`BfTransformNode.cpp:38,63,77`、`HudCommander.cpp:76`、`HudConsoleBindings.cpp:1403`、`HudQuestionManager.cpp:48,56,58`。
- 渲染器中为 `RendMisc/RenderView.cpp:262,354`。

以下文件因致命的头文件包含错误而尚未测量，分别为 `Menu/BF2HudManagerUpdate.cpp`（提及 `__asm` 4 次）、`Menu/HudAmmo.cpp`（2 次）、`Menu/HudVehicleInformation.cpp`（1 次），以及渲染器中的 `RendDX9/BF2Render.cpp`（2 次）、`Geom/Overgrowth/OverGrowthCells.cpp`（1 次）、`Geom/ParticleSystem/ParticleSystemManager.cpp`（2 次）和它包含的四个 `Particle*.inl` 文件。`Math/Frustum.cpp`、`Menu/BF2HudManagerHudEvents.cpp` 和 `External/base/utility.*` 也提到 `__asm`，但已有条件编译保护。三个 AIDLL 文件（`AI/AIDLL/AI/AIBot/Squad*`）不属于客户端，与 S2.6 有关。

S2.1 为保留的 69 个源码块提供原生替代实现。对 arm64 客户端和插件的完整语法扫描报告汇编错误为零。每条 `Preserve the S2.1 POSIX numeric arm` 注释都对应下列规则。

- 所有 MSVC `__asm` 代码块逐字节保持原样，仅在 `defined(_MSC_VER) && defined(_M_IX86)` 下编译，其他配置选择 C++ 替代实现。MSVC x86 不包含辅助头文件。
- `Code/BF2/Math/PortableX87.h` 存放原生表达式。它们保留原先指定的 float/double 写回、各次写回之间更高精度的中间值、运算顺序、有符号整数加载和显式截断。转换前先检查不含端点的 2 的幂次边界，再执行任何 C++ 强制类型转换。对 NaN、无穷大和溢出返回 x87 的整数不定值（触发 `FE_INVALID`）。FRNDINT 使用当前舍入方向。
- 比较保留源码中 `TEST AH` 的掩码（有序的 `<`/`<=`/`>`，以及「`>=` 或无序」）。FCOM/FTST 路径遇到静默 NaN 时触发无效操作异常，RenderView 的 FUCOM 零值检查则保持静默。
- 已对照宿主 x87 指令检查 Darwin x86_64 的 long double 正弦与余弦计算。超出范围的 FSIN/FCOS 操作数原样返回，与 x87 一致。其他编译阻塞问题仍导致客户端无法完整构建。S2.10 数值兼容工作在 `Platform/X87Compat.h` 中统一转换与比较，为 Apple 芯片提供软件扩展精度运算，并审查 41 个涉及转换的文件和 9 个涉及 long double 的文件。Intel 硬件与软件差异检查通过。独立 arm64 测试包位于 `out/m2/numerics/`，尚待在 M2 上运行。

<a id="vc71-containers-s27"></a>

### vc71 容器（S2.7）

已在 `mac/s2-7-vc71` 上解决，见[原生移植版中的 vc71](#vc71-on-native-ports) 和 [S2.7 后的重新测量](#re-measurement-after-s27)。下文是 S2.0 的测量结果。

只在插件镜像中测得，客户端目标文件中没有。三个文件共八项布局断言，均通过 `RendDX9Abi/PluginAbi.h` 触及。

| 位置 | 检查 | 翻译单元数 |
| --- | --- | ---: |
| `RendDX9Abi/Vc71Vector.h:31` | `sizeof(vc71::vector_layout) == 16` | 121（所有包含 `PluginAbi.h` 的插件翻译单元） |
| `RendDX9Abi/Vc71Map.h:30, 186, 202, 471, 613` | map/set 节点及头部大小（48、12、20、12、40） | 39 |
| `RendDX9Abi/Vc71String.cpp:14, 168` | `sizeof(vc71::string/wstring) == 28` | 1 |

受影响的有 `bf2_renddx9_static` 的 112 个翻译单元、`bf2_swiffplayer_static` 的 4 个（`SwiffPlayer.cpp`、`SwiffPlayerModule.cpp`、`PluginEntry.cpp`、`SwiffMemory.cpp`）、`bf2_bf2audio_static` 的 3 个（`Reverb.cpp`、`SoundFile.cpp`、`WavFileFormat.cpp`）、`bf2_plugin_kit_static` 的 3 个（`BfMemory.cpp`、`Msvcr71Heap.cpp`、`Vc71String.cpp`）。这些断言只是第一层。里程碑 1 分析统计的约 3,400 处 `vc71::` 使用位于这些断言之后，在渲染器中还位于 `windows.h` 之后。

<a id="size-assertions-s22"></a>

### 大小断言（S2.2）

S2.2 测量了 Apple LP64 分支并记录兼容性问题。专项处理消除了 154 个 BFMeme、Menu 和 HUD 客户端翻译单元中的所有断言失败，其中原本受阻的 100 个现已通过。渲染器和 SwiffPlayer 的检查仍不属于该工作包。下列 S2.0 清单为历史基线。

125 个文件中有 218 项不同的检查失败，涉及 135 个翻译单元（客户端目标文件 105 个、渲染器 29 个、SwiffPlayer 1 个）。源码树中约有 1,555 行 `static_assert(sizeof|offsetof ...)`，其余均已通过或已有原生分支。其中一项失败的检查限制了架构。`Menu/HudBlinker.h` 在三项布局检查旁还断言 `sizeof(void*) == 4`（「HUD recovery requires x86」），影响 7 个翻译单元。

以下翻译单元因大小检查而失败。

- `bf2_renddx9_static` （29 个），`BF2Render.cpp`、`BundledMeshMaterial.cpp`、`BundledMeshStateManager.cpp`、`BundledMeshTemplate.cpp`、`DebugLineGraphD3d.cpp`、`DebugTextWriter.cpp`、`EnvMapManager.cpp`、`EnvMapObject.cpp`、`FXParameter.cpp`、`MeshParticleMesh.cpp`、`MeshParticleMeshTemplate.cpp`、`MeshTemplate.cpp`、`ObjectDrawer.cpp`、`ObjectGeometryConsole.cpp`、`OverGrowth.cpp`、`OverGrowthCellRender.cpp`、`OverGrowthCells.cpp`、`OverGrowthConsole.cpp`、`OverGrowthLoad.cpp`、`OverGrowthRender.cpp`、`ParticleSystemTemplateType1.cpp`、`RendModule.cpp`、`RenderView.cpp`、`RoadCompiled.cpp`、`RoadCompiledRenderer.cpp`、`RoadCompiledTemplate.cpp`、`RoadEditable.cpp`、`UndergrowthSystemLoad.cpp`、`XpLightManager.cpp`
- `bf2_swiffplayer_static` （1 个），`SwiffPlayer.cpp`
- 客户端 `External/BFMeme/` （57 个），`Action.cpp`、`ActionListAction.cpp`、`ActionNode.cpp`、`AlphaFadeEffect.cpp`、`AndData.cpp`、`BlendFuncEffect.cpp`、`BoolData.cpp`、`CallFunctionAction.cpp`、`ClassIStream.cpp`、`ClassOStream.cpp`、`ColorEffect.cpp`、`CullNode.cpp`、`CullVariableActionNode.cpp`、`DynamicIndexPointer.cpp`、`Effect.cpp`、`EffectNode.cpp`、`EqualData.cpp`、`Event.cpp`、`EventQueue.cpp`、`FileIStream.cpp`、`FileOStream.cpp`、`FloatData.cpp`、`Function.cpp`、`IStream.cpp`、`InputNodeVisitors.cpp`、`IntData.cpp`、`LogicalData.cpp`、`MoveEffect.cpp`、`MovePointer.cpp`、`NameNode.cpp`、`NamedInputStream.cpp`、`NamedObjectRegistry.cpp`、`Node.cpp`、`NodeState.cpp`、`NotData.cpp`、`OStream.cpp`、`Object.cpp`、`ObjectCollection.cpp`、`ObjectList.cpp`、`OrData.cpp`、`PictureNode.cpp`、`Pointer.cpp`、`Quad.cpp`、`SetVariableAction.cpp`、`SetVariableSineAction.cpp`、`SetVariableSoftAction.cpp`、`ShowEffectNode.cpp`、`SliderNode.cpp`、`SplitNode.cpp`、`Stream.cpp`、`Style.cpp`、`System.cpp`、`TextNode.cpp`、`ToggleData.cpp`、`TransformNode.cpp`、`TypeDescriptor.cpp`、`VariableColorEffect.cpp`
- 客户端 `Game/` （1 个），`HudInformationLayer.cpp`
- 客户端 `Menu/` （47 个），`BF2HudManager.cpp`、`BF2HudManagerEvents.cpp`、`BF2HudManagerInit.cpp`、`BF2HudManagerLifecycle.cpp`、`BF2HudManagerLists.cpp`、`BF2HudManagerPointer.cpp`、`BF2HudManagerSpottedTarget.cpp`、`BF2HudManagerUpdate.cpp`、`Bf2ActionListAction.cpp`、`Bf2BarNode.cpp`、`Bf2BlendFuncEffect.cpp`、`Bf2ButtonNode.cpp`、`Bf2CallFunctionAction.cpp`、`Bf2ColorEffect.cpp`、`Bf2CompassNode.cpp`、`Bf2CullNode.cpp`、`Bf2EditNode.cpp`、`Bf2EffectNode.cpp`、`Bf2FixedSliderNode.cpp`、`Bf2HoverNode.cpp`、`Bf2HudBuilder.cpp`、`Bf2MenuMapNode.cpp`、`Bf2MiniMenuMapNode.cpp`、`Bf2MoveEffect.cpp`、`Bf2NewListBoxNode.cpp`、`Bf2ObjectMarkerNode.cpp`、`Bf2ObjectSelectionNode.cpp`、`Bf2PictureNode.cpp`、`Bf2SplitNode.cpp`、`Bf2Style.cpp`、`Bf2TextNode.cpp`、`Bf2TransformListNode.cpp`、`Bf2TransformNode.cpp`、`BfEditNode.cpp`、`BfFixedSliderNode.cpp`、`BfNewListBoxNode.cpp`、`BfOccupiedVehicleData.cpp`、`BfOccupiedVehicleNode.cpp`、`BfTransformNode.cpp`、`DifFontMetadata.cpp`、`Font.cpp`、`HudAmmo.cpp`、`HudBlinker.cpp`、`HudVehicleFrontiers.cpp`、`HudVehicleInformation.cpp`、`HudVoip.cpp`、`Ref2System.cpp`

以下按文件列出失败的检查数量。头文件涉及多个翻译单元时以 `[n TUs]` 标示。

- `External/BFMeme/` （60 个文件中共 105 项检查），`BFMeme/PictureNode.h` 1 [9 TUs]、`BFMeme/SliderNode.h` 1 [4 TUs]、`BFMeme/TextNode.h` 1 [4 TUs]、`BFMeme/Action.cpp` 1、`BFMeme/ActionListAction.cpp` 1、`BFMeme/ActionNode.cpp` 2、`BFMeme/AlphaFadeEffect.cpp` 1、`BFMeme/AndData.cpp` 2、`BFMeme/BlendFuncEffect.cpp` 1、`BFMeme/BoolData.cpp` 2、`BFMeme/CallFunctionAction.cpp` 1、`BFMeme/ClassIStream.cpp` 2、`BFMeme/ClassOStream.cpp` 3、`BFMeme/ColorEffect.cpp` 1、`BFMeme/CullNode.cpp` 2、`BFMeme/CullVariableActionNode.cpp` 2、`BFMeme/DynamicIndexPointer.cpp` 1、`BFMeme/Effect.cpp` 2、`BFMeme/EffectNode.cpp` 2、`BFMeme/EqualData.cpp` 2、`BFMeme/Event.cpp` 1、`BFMeme/EventQueue.cpp` 2、`BFMeme/FileIStream.cpp` 1、`BFMeme/FileOStream.cpp` 1、`BFMeme/FloatData.cpp` 2、`BFMeme/Function.cpp` 1、`BFMeme/IStream.cpp` 1、`BFMeme/InputNodeVisitors.cpp` 6、`BFMeme/IntData.cpp` 2、`BFMeme/LogicalData.cpp` 2、`BFMeme/MoveEffect.cpp` 1、`BFMeme/MovePointer.cpp` 1、`BFMeme/NameNode.cpp` 2、`BFMeme/NamedInputStream.cpp` 2、`BFMeme/NamedObjectRegistry.cpp` 4、`BFMeme/Node.cpp` 4、`BFMeme/NodeState.cpp` 1、`BFMeme/NotData.cpp` 2、`BFMeme/OStream.cpp` 1、`BFMeme/Object.cpp` 2、`BFMeme/ObjectCollection.cpp` 1、`BFMeme/ObjectList.cpp` 2、`BFMeme/OrData.cpp` 2、`BFMeme/PictureNode.cpp` 1、`BFMeme/Pointer.cpp` 1、`BFMeme/Quad.cpp` 1、`BFMeme/SetVariableAction.cpp` 2、`BFMeme/SetVariableSineAction.cpp` 2、`BFMeme/SetVariableSoftAction.cpp` 2、`BFMeme/ShowEffectNode.cpp` 2、`BFMeme/SplitNode.cpp` 2、`BFMeme/Stream.cpp` 2、`BFMeme/Style.cpp` 1、`BFMeme/System.cpp` 5、`BFMeme/TextNode.cpp` 2、`BFMeme/ToggleData.cpp` 2、`BFMeme/TransformNode.cpp` 2、`BFMeme/TypeDescriptor.cpp` 1、`BFMeme/VariableColorEffect.cpp` 1、`BFMeme/VariableColorEffect.h` 1
- `External/gameswf/` （1 个文件中共 2 项检查），`gameswf/SwiffPlayer/SwiffPlayer.cpp` 2
- `Game/` （1 个文件中共 1 项检查），`HudInformationLayer.cpp` 1
- `Geom/` （7 个文件中共 24 项检查），`MeshTemplate.h` 2 [14 TUs]、`Overgrowth/OverGrowth.h` 3 [7 TUs]、`BundledMeshStateManager.h` 5 [4 TUs]、`BundledMeshMaterial.h` 5 [2 TUs]、`BundledMeshTemplate.h` 6 [2 TUs]、`ParticleSystem/MeshParticleMesh/MeshParticleMeshTemplate.h` 1 [2 TUs]、`ObjectDrawer.cpp` 2
- `GeomMisc/` （2 个文件中共 2 项检查），`DebugLineGraphD3d.cpp` 1、`DebugTextWriter.cpp` 1
- `Menu/` （50 个文件中共 74 项检查），`Bf2PictureNode.h` 1 [8 TUs]、`HudBlinker.h` 4 [7 TUs]、`HudVoip.h` 1 [6 TUs]、`BfOccupiedVehicleData.h` 1 [5 TUs]、`Bf2ButtonNode.h` 1 [4 TUs]、`Bf2BarNode.h` 1 [3 TUs]、`Bf2ColorEffect.h` 1 [3 TUs]、`Bf2EffectNode.h` 1 [3 TUs]、`Bf2ObjectMarkerNode.h` 2 [3 TUs]、`Bf2Style.h` 1 [3 TUs]、`Bf2TextNode.h` 1 [3 TUs]、`BfFixedSliderNode.h` 1 [3 TUs]、`Bf2BlendFuncEffect.h` 1 [2 TUs]、`Bf2CompassNode.h` 1 [2 TUs]、`Bf2EditNode.h` 1 [2 TUs]、`Bf2FixedSliderNode.h` 1 [2 TUs]、`Bf2HoverNode.h` 1 [2 TUs]、`Bf2MiniMenuMapNode.h` 1 [2 TUs]、`Bf2MoveEffect.h` 1 [2 TUs]、`Bf2NewListBoxNode.h` 1 [2 TUs]、`Bf2ObjectSelectionNode.h` 1 [2 TUs]、`Bf2TransformListNode.h` 1 [2 TUs]、`BfOccupiedVehicleNode.h` 1 [2 TUs]、`BF2HudManagerSpottedTarget.cpp` 1、`Bf2ActionListAction.cpp` 1、`Bf2BarNode.cpp` 2、`Bf2BlendFuncEffect.cpp` 2、`Bf2CallFunctionAction.cpp` 1、`Bf2ColorEffect.cpp` 2、`Bf2CompassNode.cpp` 2、`Bf2CullNode.cpp` 2、`Bf2EffectNode.cpp` 2、`Bf2HoverNode.cpp` 2、`Bf2HudBuilder.cpp` 1、`Bf2MenuMapNode.cpp` 1、`Bf2MoveEffect.cpp` 2、`Bf2ObjectMarkerNode.cpp` 2、`Bf2ObjectSelectionNode.cpp` 2、`Bf2PictureNode.cpp` 2、`Bf2SplitNode.cpp` 2、`Bf2Style.cpp` 4、`Bf2TextNode.cpp` 2、`Bf2TransformNode.cpp` 2、`BfEditNode.cpp` 1、`BfNewListBoxNode.cpp` 1、`BfOccupiedVehicleNode.cpp` 2、`BfTransformNode.cpp` 1、`DifFontMetadata.cpp` 1、`Font.cpp` 3、`Ref2System.cpp` 1
- `RendDX9/` （1 个文件中共 2 项检查），`FXParameter.cpp` 2
- `RendMisc/` （3 个文件中共 8 项检查），`EnvMapSystem/EnvMapManager.h` 3 [3 TUs]、`EnvMapSystem/EnvMapObject.h` 4 [2 TUs]、`RenderView.cpp` 1

禁用所有断言后，57 个 BFMeme 翻译单元全部通过编译，52 个失败的 Menu 翻译单元中有 42 个通过，`Game/HudInformationLayer.cpp` 也通过。因此这 100 个客户端翻译单元唯一的编译阻塞原因是断言。

<a id="calling-conventions-s23"></a>

### 调用约定（S2.3）

没有错误。`Core/PlatformCompat.h` 已将 `__cdecl`、`__stdcall`、`__fastcall` 和 `__thiscall` 映射为空，客户端及插件翻译单元涉及的所有写法都能编译，包括 `RendDX9Abi/PluginAbi.h` 的 `__fastcall` 工厂类型及其 `NativeFactoryThunk`。S2.3 剩下的是语义问题，包括渲染器中被 `windows.h` 挡住的原始 thiscall/fastcall 跳板函数（尚未触及），以及审查所有假设 MSVC 仅有一个析构函数槽位的固定虚表偏移。

<a id="win32directx-api"></a>

### Win32/DirectX API

下列客户端条目、渲染器以外的插件条目和 MSVC CRT 调用均已在 `mac/s2-58-platform` 上解决，见[平台层（工作包 S2.5 与 S2.8）](#platform-layer-packages-s25-and-s28)。以下是 S2.0 的测量结果。

客户端目标文件涉及 24 个翻译单元，括号内为所用 API。

| 翻译单元 | 阻塞原因 | 建议负责的工作包 |
| --- | --- | --- |
| `Game/Main/BF2Window.cpp`、`Game/Main/BF2Render.cpp` | `BF2Window.h` 包含 `windows.h`（`HWND`、窗口类） | S2.4 |
| `IO/Input/DX8InputDeviceManager.cpp`、`KeyboardDevice.cpp`、`MouseDevice.cpp`、`GameControllerDevice.cpp` | DirectInput 8（`KeyboardDevice.h`、`MouseDevice.h`、`Windows.h`） | S2.4 |
| `Menu/MainMenuLogic.cpp` | `GetAsyncKeyState`、剪贴板（`OpenClipboard`、`GetClipboardData`、`GlobalAlloc`）、`SetCursor`/`ShowCursor`、`HWND` | S2.4 |
| `Menu/BetweenRoundsLogic.cpp` | `SetCursor`、`ShowCursor` | S2.4 |
| `Menu/SwiffHost.cpp` | Winsock（`WSAStartup`、`gethostbyname`、`inet_addr`、`inet_ntoa`） | 暂无负责人，使用 BSD 套接字 |
| `Menu/HudAmmo.cpp`、`HudInformationAdapter.cpp`、`HudVehicleInformation.cpp` | 各有一处 `MessageBoxA` | 暂无负责人，规模小 |
| `Menu/BF2HudManagerSpotted.cpp` | `RegOpenKeyExA` | 暂无负责人，规模小 |
| `Menu/Ref2System.cpp` | `_splitpath` | 暂无负责人，规模小 |
| `Game/PasswordCodec.cpp`、`Game/MatchMaking/Client/CdKeyStore.cpp` | `CryptProtectData`/`CryptUnprotectData`（DPAPI） | 暂无负责人，需决定使用钥匙串还是调整文件格式 |
| `Game/AudioSettings.cpp` | `windows.h`（查询物理内存） | S2.5 |
| `Game/GeneralSettings.cpp` | `__time32_t`、`_time32` | 暂无负责人，规模小 |
| `Core/StringUtil.cpp` | `_vsnwprintf`、`_swprintf`（截断时行为与 `vswprintf` 不同） | 暂无负责人，规模小，服务器翻译单元清单也包含该文件 |

插件镜像涉及 `Sound/SoundEngine/Win32System.cpp`（BF2Audio 的 DllMain 和加载器包装函数，S2.5）、`RendDX9Abi/Frontier.cpp` 和 `RendDX9Abi/CrashReport.cpp`（工具集与渲染器日志）、`SwiffPlayer/SwiffCrashLog.cpp`、`SwiffPlayer.cpp`（`sprintf_s`、`_time32`）、`gameswf/gameswf_impl.cpp`（`_snprintf_s`）。渲染器中有 97 个翻译单元受阻，停止位置涉及 `RendDX9/RendDX9Base.h:10`（81 个翻译单元）、`RendDX9/Texture.h:10`（9 个）或 `RendDX9/Ra/RaStreamDataEditable.h:10`（`d3d9.h`，5 个），另有 `GeomMisc/DebugLineGraphD3d.cpp`（`_snprintf_s`）。这些工作属于阶段 3。禁用断言后，已有 22 个渲染器翻译单元能编译，包括控制台条目翻译单元、`MeshTemplate.cpp`、`ObjectDrawer.cpp`、`ModuleGeomMisc.cpp`、`RendModule.cpp`、`RenderView.cpp`、`Tokenizer.cpp`、`PluginEntry.cpp` 等。

<a id="d3dx"></a>

### D3DX

暂无错误。D3DX 的所有使用点都在渲染器翻译单元中，位于 `windows.h`/`d3d9.h` 之后。由阶段 3 处理。

<a id="bink-and-novint-s28"></a>

### Bink 与 Novint（S2.8）

已在 `mac/s2-58-platform` 上解决，见 [Bink、Novint 与 VoIP 采集（S2.8）](#bink-novint-and-voip-capture-s28)。下文为 S2.0 的测量结果。

`External/NovintHFX/NovintHFX.h:6` 包含 `windows.h`，通过 `IO/Input/FalconDevice.h` 影响 4 个客户端翻译单元，分别为 `IO/Input/FalconDevice.cpp`、`Game/Main/BF2Engine.cpp`、`Menu/BF2HudManagerInit.cpp` 和 `Menu/BF2HudManagerUpdate.cpp`。`BF2Engine.cpp` 是该镜像中影响最大的单个阻塞点，下文 149 个未定义符号中有 18 个是它的成员。Bink（`GeomMisc/MenuRend/Video.cpp`、`RendDX9Abi/Bink.h`）属于渲染器镜像代码，位于 `windows.h` 之后。

<a id="other"></a>

### 其他

- 问题已由 S2.7 解决（命名空间 `tu_util`，见 `gameswf/GAMESWF_DIVERGENCES.md`）。`External/base/utility.h:79, 81, 97` 在全局作用域定义 `fmax(float, float)`、`fmin(float, float)` 和 `log2(float)`，但 libc++ 的 `<math.h>` 已声明这些重载，导致 30 个 SwiffPlayer 翻译单元编译失败。本阶段没有修改，原因是 gameswf 版本对 NaN 和带符号零的处理与 C 库不同，是否移除会改变行为，需由菜单播放器负责人决定。
- 本工作包完成了下列与工具链无关的修复。`PluginAbi.h` 的 `/MD` 检查（113 个插件翻译单元）、`base/tu_types.h` 回退到 `<SDL.h>` 的逻辑（35 个）、`base/tu_math.h` 中过时的 OS X 浮点宏、`BF2.h` 中的控制台环形缓冲区声明（2 个），以及 `Bf2HudBuilder.cpp` 中指针与 `false` 的比较（5 处）。

<a id="link-reach"></a>

### 链接进展

离严格链接成功还有一段距离，但可以测量目前的状况。链接所有能够编译的目标文件，再加上禁用断言后可编译的 131 个（排除渲染器），结果如下。

- **149 个未定义符号。** 其中 138 个定义在仍编译失败的 23 个客户端翻译单元和 31 个 SwiffPlayer 翻译单元中，主要涉及 `BF2Engine.cpp`、`StringUtil.cpp`、`GeneralSettings.cpp`、HUD 适配器、`Music.cpp` 的 `win32::` 包装函数和 gameswf。8 个在任何平台的客户端构建中都没有定义（`AreaObject::handleFrameUpdate`、`EffectBundleTemplate::makeMemberScript`、`ObjectPriorityCalculator::update` 和 `g_nullSoundEngine` 只有专用服务器实现，另外四个是 `ai::dispatchArtilleryRequest`、`meme::MovePointer::getClassType`、`meme::getTreeClassType`、`meme::releaseListBoxCellResource`），还有 3 个完全没有定义（`meme::IStream/OStream/ClassIStream::getType`）。这 11 个是所有客户端共用的待还原项，也列在 MSVC `bf2_client_linkcheck` 清单中。
- **13 个重复符号。** 它们源于一个只有静态链接才会暴露的设计问题。各插件的 `PluginEntry.cpp` 都在 `dice::hfe` 中定义自己的宿主服务全局变量（`classManager`、`settings`、`mainConsoleObjects`、`eventManager`、`game`、`g_system`、`loadStat`、`debugOn`、`debugModules`、`profilerClient`、`frameEventManager`、`bfGlobal_callback`、`bfGlobal_callbackData`），其中一些的类型与引擎中的不同。仅 SwiffPlayer 就有 13 个冲突，RendDX9 还会增加自己的冲突。在单一镜像中，必须让它们使用引擎的全局变量，或将其移入各镜像独立的命名空间。该决定属于 S2.7 的插件边界工作。

以下为估算，尚未测量。完成 S2.2 和 vc71 断言处理后，对 23 个 Win32/Novint 客户端翻译单元设置 `[FRONTIER]` 停止点并排除 SwiffPlayer 库，以此完成链接，预计需要几天。工作包括确定插件全局变量的处理方案、按类分组的约 140 个具名桩和 11 个客户端共用符号。

<a id="re-measurement-after-s27"></a>

### S2.7 后的重新测量

2026-10-22 在分支 `mac/s2-7-vc71`（已合并 S2.0 和 S2.4，再加本工作包）上测量。机器和工具链不变，仍通过相同的逐翻译单元驱动程序（`-ferror-limit=0`，每个翻译单元一份日志）处理 `out/build/s27-x64` 下的 `compile_commands.json`。该分支不含 S2.1、S2.2 和 S2.6 工作，相关类别维持 S2.0 结束时的状态。

| 类别 | 负责工作包 | 首个阻塞原因对应的翻译单元数 | 出现该类任一错误的翻译单元数 | 错误数 | 独立位置数 |
| --- | --- | ---: | ---: | ---: | ---: |
| vc71 容器 | S2.7 | **0**（原为 121） | 0 | 0 | 0 |
| 大小断言 | S2.2 | 135 | 135 | 383 | 242 |
| Win32/DirectX API（含 MSVC CRT） | S2.4 调用点、S2.5、阶段 3、小项 | 92 | 116 | 125 | 51 |
| Bink/Novint | S2.8 | 1 | 3 | 3 | 2 |
| 其他（`base/utility.h`） | S2.7 | **0**（原为 29） | 0 | 0 | 0 |
| **失败总数** | | 1,181 个中有 **228** 个（原为 1,178 个中有 284 个） | | | |

剩余两个「其他」错误是 Win32 翻译单元中的连带错误（`StringUtil.cpp` 中的 `_swprintf` 调用和 `SwiffPlayer.cpp` 中的 `__time32_t` 声明），已计入 Win32 类别。翻译单元数变化是因为 macOS 清单移除了五个 DirectInput 翻译单元，加入了两个 Objective-C++ 宿主文件。

禁用断言后（仅供测量），仍有 **119** 个翻译单元失败（原为 153 个），包括 Win32/DirectX 的 116 个（其中 97 个在渲染器中）及 Bink/Novint 的 3 个。没有其他失败原因。

| 分组 | 翻译单元数 | 失败 | 大小 | Win32/DX | Bink/Novint | 仍失败 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 客户端 `Core/` | 27 | 1 | 0 | 1 | 0 | 1 |
| 客户端 `External/BFMeme/` | 58 | 57 | 57 | 0 | 0 | 0 |
| 客户端 `Game/` | 376 | 7 | 1 | 5 | 1 | 6 |
| 客户端 `IO/` | 51 | 0 | 0 | 0 | 0 | 0 |
| 客户端 `Menu/` | 95 | 52 | 47 | 5 | 0 | 10 |
| `bf2_client`（`StaticPlugins.cpp`、两个 `.mm`） | 3 | 0 | 0 | 0 | 0 | 0 |
| `bf2_bf2audio_static` | 16 | 1 | 0 | 1 | 0 | 1 |
| `bf2_plugin_kit_static` | 4 | 1 | 0 | 1 | 0 | 1 |
| `bf2_renddx9_static` | 120 | 106 | 29 | 77 | 0 | 97 |
| `bf2_swiffplayer_static` | 40 | 3 | 1 | 2 | 0 | 3 |
| 其余全部 | 391 | 0 | | | | 0 |
| **合计** | 1181 | 228 | 135 | 92 | 1 | 119 |

以下为禁用断言后渲染器以外仍失败的 25 个翻译单元。

- 客户端包括 `Core/StringUtil.cpp`（`_vsnwprintf`、`_swprintf`）、`Game/AudioSettings.cpp`（S2.5）、`Game/GeneralSettings.cpp`（`__time32_t`）、`Game/PasswordCodec.cpp` 和 `Game/MatchMaking/Client/CdKeyStore.cpp`（DPAPI）、`Game/Main/BF2Render.cpp`（`windows.h`，S2.4 调用点）、`Game/Main/BF2Engine.cpp`（Novint，S2.8）、`Menu/BF2HudManagerInit.cpp` 和 `BF2HudManagerUpdate.cpp`（Novint）、`Menu/BF2HudManagerSpotted.cpp`、`HudAmmo.cpp`、`HudInformationAdapter.cpp`、`HudVehicleInformation.cpp`、`Ref2System.cpp`、`MainMenuLogic.cpp`、`BetweenRoundsLogic.cpp`、`SwiffHost.cpp`（见上文 Win32 表格）。
- 插件包括 `SwiffPlayer.cpp`（`sprintf_s`、`__time32_t`）、`SwiffCrashLog.cpp`（`windows.h`）、`gameswf_impl.cpp`（`_snprintf_s`）、`RendDX9Abi/Frontier.cpp`（`windows.h`，工具集）、`Sound/SoundEngine/Win32System.cpp`（S2.5）。

自 S2.0 以来，大小检查类别出现以下变化。`Game/Main/BF2Render.cpp` 不再停在显示模式参数结构检查处（`RendDX9Abi/DisplayModeAbi.h`，现已在 `BF2_STATIC_PLUGINS` 下跳过，随后停在 `windows.h`）。新列入的 `SwiffPlayer.cpp` 已通过 `utility.h`，因此其两项布局断言（`sizeof(SwiffPlayer)
== 0x460`、`LocalProfileRecord == 176`）现在成为首个阻塞原因。它们属于 S2.2。

**链接进展。** 测量链接（不作为构建产物）使用所有能编译的目标文件，再加上禁用断言后能编译的 100 个非渲染器翻译单元（目标文件位于构建树外）。SwiffPlayer 和 BF2Audio 按 `bf2_client` 的方式预链接。链接使用与目标相同的库和框架，排除渲染器。结果如下。

- **0 个重复符号**（使用 `-undefined dynamic_lookup` 越过未定义符号阶段，同样的链接不做预链接时有 15 个重复符号）。
- **161 个未定义符号**（S2.0 为 149 个）。按符号名称归到源码中定义它们的翻译单元，`BF2Engine.cpp` 有 43 个（引擎及其定义的 `g_*` 服务全局变量，Novint，S2.8），`StringUtil.cpp` 有 27 个，HUD 翻译单元有 24 个，`SwiffPlayer.cpp`/`gameswf_impl.cpp` 有 18 个，`Win32System.cpp` 的 `win32::` 包装函数有 11 个（S2.5），`PasswordCodec`/`CdKeyStore` 有 9 个，`GeneralSettings.cpp` 有 8 个，`Frontier.cpp` 的 `renddx9abi::log*` 有 4 个，菜单逻辑和 `SwiffHost` 有 3 个，`BF2Render.cpp` 有 3 个，`AudioSettings.cpp` 有 1 个，另有上文列出的 10 个客户端共用待还原符号（不再引用 `g_nullSoundEngine`）。数量从 149 个上升，是因为不再构建五个 DirectInput 翻译单元，同时有更多翻译单元能完成编译并引用这些定义。

按此归类，所有未定义符号都属于仍失败的 25 个翻译单元或 10 个客户端共用符号。因此要实现严格链接，在解决编译问题后只剩一步。待 S2.2 完成，并处理完 Win32 小项、S2.5 的 `Win32System.cpp` 和 S2.8 的 Novint 头文件，就只剩 10 个客户端共用符号，需要在签名已知时提供具名 `[FRONTIER]` 函数体，或还原其实现。S2.2 是前提，因为目前参与链接的 100 个目标文件只在禁用断言的测量中存在。仍排除渲染器（`BF2_MACOS_LINK_RENDDX9=OFF`）。

完成这些改动后，专用服务器 `bf2` 在同一构建目录中从干净状态重新构建，严格链接成功。未运行。

<a id="re-measurement-after-s25-and-s28"></a>

### S2.5 与 S2.8 后的重新测量

2026-10-22 在分支 `mac/s2-58-platform` 上测量（从 `mac-metal` 的 93eeab0 派生，包含 S2.0、S2.4 和 S2.7）。使用相同的机器、工具链和逐翻译单元驱动程序，处理 `out/build/s258-x64` 下的 `compile_commands.json`。该分支不含 S2.1、S2.2 和 S2.6 工作。驱动程序先在未改动的源码树上复现了 S2.7 的 228 个失败翻译单元。

| 类别 | 负责工作包 | 首个阻塞原因对应的翻译单元数 | 独立位置数 |
| --- | --- | ---: | ---: |
| 大小断言 | S2.2 | 136（原为 135） | 243 项检查、384 个错误 |
| Win32/DirectX API（含 MSVC CRT） | 阶段 3（仅渲染器） | **77**（原为 92） | 渲染器中的 `windows.h` 和 `d3d9.h` |
| Bink/Novint | S2.8 | **0**（原为 1） | 0 |
| vc71、其他 | — | 0 | 0 |
| **失败总数** | | 1,185 个中有 **213** 个（原为 1,181 个中有 228 个） | |

翻译单元数增加了四个，分别为 `Platform/macOS/MacSystem.cpp` 和 `ProtectedData.cpp`、`RendDX9Abi/BinkUnavailable.cpp`，以及重新列入清单的 `IO/Input/FalconDevice.cpp`。大小检查类别新增 `Game/Main/BF2Render.cpp`，没有移除任何项。此前停在 `windows.h` 的翻译单元现在能执行到布局检查。

禁用断言后（仅供测量），仍有 **97** 个翻译单元失败（原为 119 个），**全部位于 `bf2_renddx9_static`**。其中 91 个停在 `windows.h`，5 个停在 `d3d9.h`，另有 `GeomMisc/DebugLineGraphD3d.cpp` 停在 `_snprintf_s`（它没有包含 `MsvcCrtCompat.h`，属于渲染器代码，留到阶段 3 处理）。渲染器以外仅剩 S2.2 阻碍编译。

| 分组 | 翻译单元数 | 失败 | 大小 | Win32/DX | 仍失败 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 客户端 `Core/` | 27 | 0 | 0 | 0 | 0 |
| 客户端 `External/BFMeme/` | 58 | 57 | 57 | 0 | 0 |
| 客户端 `Game/` | 376 | 2 | 2 | 0 | 0 |
| 客户端 `IO/` | 52 | 0 | 0 | 0 | 0 |
| 客户端 `Menu/` | 95 | 47 | 47 | 0 | 0 |
| `bf2_client`（`StaticPlugins.cpp`、两个 `.mm`） | 3 | 0 | 0 | 0 | 0 |
| `bf2_bf2audio_static` | 16 | 0 | 0 | 0 | 0 |
| `bf2_plugin_kit_static` | 4 | 0 | 0 | 0 | 0 |
| `bf2_renddx9_static` | 121 | 106 | 29 | 77 | 97 |
| `bf2_swiffplayer_static` | 40 | 1 | 1 | 0 | 0 |
| 其余全部 | 393 | 0 | | | 0 |
| **合计** | 1185 | 213 | 136 | 77 | 97 |

客户端 `Game/` 的两个翻译单元是 `HudInformationLayer.cpp` 和 `Main/BF2Render.cpp`（`RendererDisplayMode == 40`）。SwiffPlayer 的一个翻译单元是 `SwiffPlayer.cpp`（`0x460`、`LocalProfileRecord == 176`）。

**链接进展。** 使用与 S2.7 之后相同的测量链接方式，包含所有已编译目标文件、禁用断言后生成的 107 个非渲染器翻译单元的目标文件、按各镜像私有清单预链接的 SwiffPlayer 和 BF2Audio、目标使用的库及框架，排除渲染器。

- **0 个重复符号。** 首次编译 `BF2Engine.cpp` 时暴露了五个。`IO/File/FileChangeManager.h` 将文件系统变更 ID 声明为 `extern`，使每个先包含该头文件的翻译单元中，`Core/Ids.h` 的常量都具有外部链接属性。现在该头文件使用 `Ids.h` 中的常量（与其他 ID 一样采用内部链接）。
- **12 个未定义符号**（S2.7 为 161 个）。它们都属于客户端共用待还原项，在任何平台的客户端构建中都没有定义，因此都与平台无关。
  - S2.7 列出的十个，包括 `world::AreaObject::handleFrameUpdate`、`world::EffectBundleTemplate::makeMemberScript`、`world::ObjectPriorityCalculator::update`（仅有专用服务器实现）、`ai::dispatchArtilleryRequest`、`meme::MovePointer::getClassType`、`meme::getTreeClassType`、`meme::releaseListBoxCellResource` 和 `meme::IStream/OStream/ClassIStream::getType`。
  - `BF2Engine.cpp` 现在引用的另外两个，分别为 `modInfo_vslot0x30`（`startGame` 中的加入检查，IModInfo +0x30）和 `unresolvedGlobalA33C08_vslot0x18`（`mainLoop` 的布娃娃查看器检查）。两者都标为 `[UNRESOLVED]`，在 `Game/Main/BF2ClientSeams.h` 中有声明但没有任何定义。

  期间还暴露并修复了三个平台符号问题，即 SwiffPlayer.cpp 自己声明的 `SetCursor`、`GetKeyState` 和 `_time64`。

客户端严格链接前仍需完成 S2.2（107 个非渲染器翻译单元仅有测量用目标文件），并处理上述十二个符号。需要还原其实现，或在签名已知时提供具名 `[FRONTIER]` 函数体（`modInfo_vslot0x30` 和 `unresolvedGlobalA33C08_vslot0x18` 已有签名声明）。仍排除渲染器（`BF2_MACOS_LINK_RENDDX9=OFF`）。S2.1 的内联汇编在 x86_64 上能编译且不阻塞链接，但运行时使用 32 位操作数。

在这些改动之后，专用服务器 `bf2` 已在 `out/build/s258-x64` 下从干净状态重新构建并严格链接。未运行。

<a id="client-link-and-first-startup-s29"></a>

### 客户端链接与首次启动（S2.9）

2026-10-22 在分支 `mac/s2-9-link`（从 `mac-metal` 的 a93cfea 派生，含 S2.0、S2.4、S2.7 和 S2.5/S2.8）上测量，机器和工具链不变，构建目录为 `out/build/s29-x64`。此分支不含 S2.1、S2.2 和 S2.6。

**十二个符号。** 每个还原的函数体都在查阅 BF2.exe 1.50 对应指令后才编写。REA 的 Ghidra 导入 BF2.exe 时未能在一小时上限内完成，因此改用 `llvm-objdump` 和一个小型 PE 数据读取器查阅指令（两者均为只读，位于 `out/` 下）。另对两个 `world::` 函数体对照了专用服务器 `bf2_w32ded.exe`。

| 符号 | 结果 | BF2.exe 依据 |
| --- | --- | --- |
| `world::AreaObject::handleFrameUpdate` | 已还原 | 0x5FF790，表 0x8F3838 +0xA8。沿用专用服务器算法（观察点在原点）。边界检查调用 0x5CD130，同样包含端点。 |
| `world::EffectBundleTemplate::makeMemberScript` | 已还原 | 0x6416E0，表 0x8FF850 +0xF8。与专用服务器 0x5F9250（对应表 0x7E44F8 +0xF8）完全相同。 |
| `world::ObjectPriorityCalculator::update` | 已还原（客户端分支） | 0x72CFD0，表 0x91C490 +0x10。摄像机来自 ds:0x9A557C，即可执行文件中的「Renderer」单例（`g_renderer`）。 |
| `ai::dispatchArtilleryRequest` | 已还原 | launchArtillery 0x7B25D8..0x7B2605 使用事件传递器 ds:0xA386C8（在 0x809121 通过「IAIEventCourier」填入），+0x5C = `event_incomingArtillery(team, Vec2)`。 |
| `meme::MovePointer::getClassType` | 已连同构造函数还原 | 0x82B900（描述符表 0x94A04C）。构造函数是工厂在 0x82B4E0 内联的函数体。 |
| `meme::IStream::getType` | 已还原 | 0x83A160（表 0x94EC00，工厂 0x83A1C0）。 |
| `meme::OStream::getType` | 已还原 | 0x8383E0（表 0x94E954，工厂 0x838420）。 |
| `meme::ClassIStream::getType` | 已还原 | 0x83C2B0（表 0x94F2BC，工厂 0x83C1E0 等于以空输入调用 0x83BFF0 构造函数）。 |
| `modInfo_vslot0x30` | 已还原 | startGame 0x40544A，ModInfo 表 0x8A1230 +0x30 = 0x47E590 = `getModFromPath`。 |
| `unresolvedGlobalA33C08_vslot0x18` | 已还原 | mainLoop 0x40D227，ds:0xA33C08 即 `ai::g_aiInstance`（唯一写入者 0x801030 = `AIInstanceServer::updateInstance`），+0x18 = `isInitialized`。`unresolvedGlobalA33C08` 现在是 `ai::g_aiInstance` 的引用。此前它是无人写入的独立全局变量，改动后客户端的四处读取都能看到 AI 实例。 |
| `meme::getTreeClassType` | `[FRONTIER]` 停止点 | 0x83D010 发布 `dice::meme::Tree`（工厂 0x83CFF0，表 0x94F440）。本源码树没有 Tree 类。`[RETIRE-WHEN: MEME-TREE-FAMILY]` |
| `meme::releaseListBoxCellResource` | `[FRONTIER]` 停止点 | clearCell 0x7C4CE7 / copyCell 0x7C4A5B 调用列表 +0x48 处对象的 +0x20 槽位。接口尚未识别，源码树中也没有为它赋值的代码。`[RETIRE-WHEN: LISTBOX-CELL-RESOURCE]` |

**链接。** `cmake --build out/build/s29-x64 --target bf2_client -- -k` 编译了除因 S2.2 大小断言而停止的单元和渲染器以外的所有翻译单元。共缺少 231 个目标文件，渲染器之外有 134 个，禁用 `static_assert` 后均能编译，另有 97 个属于该目标不参与链接的 `bf2_renddx9_static`。测量链接使用构建生成的目标文件及禁用断言后生成的 134 个目标文件（保存在构建树外的 `out/s29/triage`），SwiffPlayer 和 BF2Audio 的预链接方式与正式目标相同。结果如下。

- 严格链接（未覆盖 `-undefined`）得到 **0 个未定义符号、0 个重复符号**，链接器退出码为 0。
- 输出 Mach-O x86_64 可执行文件，链接 `@rpath/libdice_py.dylib`、AppKit、QuartzCore、Metal、GameController、Carbon、IOKit、CoreAudio、libc++ 和 libSystem。

这次链接结果仅供测量，不作为构建产物。其中 134 个目标文件仅在禁用断言的情况下存在，因此未执行它们的大小检查。渲染器也没有参与（`BF2_MACOS_LINK_RENDDX9=OFF`）。

**启动进展。** 测量用二进制文件只运行了几秒，采用下列设置。

- 在 `sandbox-exec` 内使用里程碑 1 的离线配置，并扩展限制，令用户主目录下除工作树 `out/` 以外的所有位置均不可写。
- 从 `out/s29/smoke/root` 下的 `mods/`、`python/`、`pylib-2.3.4.zip`、`Settings/` 和 `Profiles/` 的 APFS 克隆副本运行，将 `HOME` 指向 `out/` 内部。
- 仅允许回环网络，未绑定端口，未写入参考安装目录，客户端也没有写入任何内容。

命令行为 `+multi 1 +modPath mods/bf2 +fullscreen 0 +szx 800 +szy 600`。

- 已到达生产启动路径 `main -> bf2MacMain -> BF2::init -> BF2Engine::init`，经过 `parseParameters`、`initModules`、窗口和 BF2Render 的构造、`initLateModules`，进入 `initEngine`（调试回调、文件系统、日志文件）。
- 首次停止源于崩溃，未触发 `[FRONTIER]`。在 `initEngine -> initLocalization ->
  io::ExcelLexicon::load -> io::File::read(std::wstring&, wchar_t)` 中发生 SIGSEGV。该函数按每个字符 `sizeof(wchar_t)` 字节读取，写入原版未检查边界的 4096 项缓冲区。本地化文件为 UTF-16，但 macOS 上 `wchar_t` 占 4 字节，因此始终无法匹配 0x1B 分隔符，导致缓冲区溢出。这属于共用 IO 代码中的 `[PLATFORM]` 问题。其 Linux 分支仍须查阅 ELF。本分支未修复。
- 在仅供测量的实验中（使用以 16 位为单位读取的目标文件，在构建树外链接，未修改源码），启动进一步推进，停在 `io::UnixFileSystem::getHomeSubstitution` 中的 `Debug` 断言（「dedicated servers aren't allowed to write to @HOME@」）。调用链为 `initEngine -> LocalProfileManager::init -> hasDefaultProfile ->
  getLocalProfiles -> FileManager::findFiles`。POSIX 文件系统仅有专用服务器 ELF 的 `@HOME@` 实现，而客户端需要档案目录。
- 尚未到达 `initRenderer`（位于 BF2Engine.cpp，在 `LocalProfileManager::init` 之后），因此也没有触发预期的渲染器为空错误。未到达主循环、菜单、窗口第一帧、声音和输入，也没有显示窗口。
- 缺少 `+multi 1` 时客户端拒绝启动。`SingleInstanceGuard` 没有 macOS 分支，因此 `isFirstInstance` 始终为 false，必须启用 `GSAllowMultipleInstances`。

**实现正式 `bf2_client` 链接和继续推进启动所需的工作**

1. S2.2 需处理 134 个非渲染器翻译单元，它们唯一的编译阻塞原因是大小断言。这些单元能编译之后，`bf2_client` 应当能像本次测量一样严格链接，需重新测量确认。
2. 在 `wchar_t` 占 4 字节的平台上读取宽字符文件（`File::read(std::wstring&, wchar_t)` 以及其他 UTF-16 读取器），由 macOS 和 Linux 移植工作统一决定方案。
3. 为 `UnixFileSystem` 提供客户端的 `@HOME@` 替换逻辑，确定 macOS 上档案和日志的存放位置。
4. 为 `SingleInstanceGuard` 实现 macOS 分支。
5. 此后启动过程应该能到达 `initRenderer` 并触发原版的渲染器为空错误。需重新测量。
6. 处理上述两个未实现边界和客户端共用的已有边界，例如 LocalProfileManager 的后续部分及 `BF2ClientFrontiers.cpp` 中的触觉反馈目标。

完成这些改动后，专用服务器 `bf2` 已在 `out/build/s29-x64` 中重新构建并严格链接。未运行。

暂停工作时（2026-10-22），十二个符号已按上文处理（十个还原，两个 `[FRONTIER]` 停止点，没有待处理项）。以下情况由协调者报告，未在本分支测量。合并后的 `mac-metal` a03bd92 上，`bf2_client` 仅剩两个翻译单元失败，即 `SwiffPlayer.cpp`（`sizeof(SwiffPlayer) == 0x460`、`LocalProfileRecord == 176`）和 `Game/Main/BF2Render.cpp`（`RendererDisplayMode == 40`）。将本分支合入后，应重新测量 `bf2_client` 的正式严格链接。

<a id="client-startup-s211"></a>

### 客户端启动（S2.11）

从 `783292a` 派生的 `mac/s2-11-startup` 分支上，常规 `macos-x64` 客户端目标已可构建并严格链接，**未解析的链接符号为零**，未使用测量用目标文件，也未禁用断言。使用 Apple clang 17、libc++、x86_64、C++14、Unix Makefiles，仍不含 RendDX9（`BF2_MACOS_LINK_RENDDX9=OFF`）。

```sh
cmake --preset macos-x64 -B out/build/s2-11-startup
cmake --build out/build/s2-11-startup --target bf2_client -j4
sh Code/Tests/macos_client_paths/build.sh
cmake --build out/build/s2-11-startup --target bf2 -j4
```

剩余三处断言均已有实测的 Apple LP64 分支，其中 `SwiffPlayer` 为 1176 字节，旧版 `LocalProfileRecord` 为 200 字节，`RendererDisplayMode` 为 72 字节。原有 x86 分支不变。档案逐字段保存为 `.con` 文本，实际运行时的类型化档案回调不使用旧记录。显示模式属于内存中的插件 ABI，不涉及文件格式。今后原生渲染器提供这一数据时，必须验证匹配的布局和访问方式。本阶段没有运行与渲染器交换数据的流程。

客户端专用的 `[CHOSEN, not recovered]` 路径策略将 `@HOME@` 映射到 `~/Library/Application Support/OpenBF2`，遵循重定向后的 HOME。`SingleInstanceGuard` 对 `Client.lock` 持有非阻塞的 `flock`（自 2026-11-14 起位于工作目录，即游戏文件夹，见[写入路径](macos-write-paths.md)）。该锁设置为执行新程序时关闭，关闭文件或进程终止时释放。专用服务器 `/tmp` 与诊断行为以及 Windows 互斥锁路径均不变。不依赖引擎的路径和锁检查通过，包括进程间争用、关闭或持有进程终止后立即复用。

| 验证项目与到达位置 | S2.11 结果 |
| --- | --- |
| 常规客户端编译及严格链接 | 通过。Mach-O x86_64 的全部 512 个动态导入项均标明提供方。 |
| 专用服务器 `bf2` 严格链接 | 通过。使用独立的专用服务器目标文件，Mach-O x86_64，未解析链接符号为零。依赖的原生 AIDLL 也能构建并链接。未运行。 |
| 生产启动路径 | 未执行。对 `/usr/bin/true` 的沙箱预检失败，退出码 71，错误为 `sandbox_apply: Operation not permitted`。 |
| `initRenderer` 和渲染器为空错误 | 未执行。无法仅凭链接成功确认此路径。 |
| 套接字监听、加载画面、玩家加入、客户端可玩 | 未验证，未运行客户端或服务器。 |

已为项目所有者准备本地运行脚本 `out/runs/run-client.sh` 及 `out/runs/offline.sb`。沙箱预检失败时拒绝启动。通过后，使用 `out/` 下的 APFS 克隆与 HOME、S2.9 离线配置，在克隆的配置、`+port` 和 `BF2_PORT` 中显式指定端口 16890，不使用 `+multi 1`。八秒后结束自身进程组以关闭可能出现的窗口，保留命令、日志和结果文件。拒绝分支和 shell/Python 语法检查通过，未执行克隆及运行分支。

UTF-16 读取器和 ExcelLexicon 的阻塞问题仍由 S2.10 负责，未修改也未绕过。该工作落地后，在项目所有者运行启动测试之前，先合入审查过的 `mac-metal`。如果本地化仍崩溃，应停止并报告。现有档案、SwiffPlayer、BFMeme 和渲染帧的未实现边界仍保留。完整文件清单、ABI 与文件格式分析、验证限制、边界名称和交接说明均记录在 S2.11 报告中。

**协调者运行记录（2026-10-31，合入 `mac-metal` d793cf1 之后）。** 在 Codex 沙箱外执行了为所有者准备的脚本，脚本的沙箱预检通过。客户端创建了 `@HOME@`（`<run>/home/Library/Application Support/OpenBF2`）并取得 `Client.lock` 锁。2.0 秒后，在 `dice::hfe::io::File::read(std::wstring&, wchar_t)` 中因 SIGSEGV 停止（`KERN_INVALID_ADDRESS`，地址 `0x4000020`），即 S2.10 负责的 UTF-16 读取器问题。`client.log` 始终为空。lldb 无法通过 `sandbox-exec` 附加，因此调用栈来自 macOS 崩溃报告（`~/Library/Logs/DiagnosticReports/bf2_client-*.ips`，可能在退出数秒后出现）。已实际运行到启动时的实例检查，尚未完成本地化，也未到达 `initRenderer` 或触发渲染器为空错误。

<a id="renderer-free-startup-end-s212"></a>

### 无渲染器启动的终点（S2.12）

2026-10-31 完成 S2.10 的线程工作后，在 `mac/s2-12-startup` 上运行。使用仓库外的客户端运行脚本（`run-client.sh <worktree> [build-tag]`），它由 S2.11 的脚本改成可复用版本，还会打印崩溃报告中的调用栈，`BF2_EXTRA_ARGS` 可传入额外参数。

- **本地化加载成功。** S2.10 的 UTF-16 读取器消除了 `File::read(std::wstring&)` 崩溃。
- **此前 `@HOME@` 的写入使用相对路径。** `FileManager::getWritePath` 展开 `@HOME@` 后调用 `goUpInPath`，后者会去掉开头的 `/`（已还原行为，Windows 盘符路径从不以它开头，Linux 服务器的主目录 `/tmp` 也以同样方式丢失了开头的斜杠）。因此 macOS 客户端的绝对主目录变成了游戏根目录下的小写路径。`[CHOSEN, not recovered]` 此修复仅适用于 macOS 客户端，只规范化 `@HOME@` 后面的部分，再在前面加上主目录。现在 `Profiles/Global.con` 写入 `~/Library/Application Support/OpenBF2/Profiles/`，也能在那里找到已有的 Default 档案。
- **初始化完成，已进入主循环。** `BF2Engine::init` 进入原版渲染器失败分支（跳过输入、控制台和 HUD 设置，然后继续初始化网络）。随后在主循环第一帧，`BF2Engine::checkMovie()` 中发生 SIGSEGV 并停止。`createInstance("dice.hfe.geom.FSMoviePlayer")` 返回空指针，因为该类位于渲染器镜像中，而原版代码未判空就调用其 `load`。这是缺失渲染器镜像时的原版行为，因此未打补丁。即使在命令行加上 `+skipMovies 1` 也无法执行到 `settings->boolGet("skipMovies")`。
- **对计划的影响。** 无渲染器启动到此为止（检查点 G0）。窗口、输入和 HUD 的初始化都要求 `initRenderer` 成功，因此与首个 Metal 帧一起验证（G3），不提前验证。

<a id="status-and-next-steps-2026-10-31"></a>

### 状态与后续工作（2026-10-31）

以下工作已合入 `mac-metal`（8f74c0d）。
- S1a（通用构建）、S2.0、S2.1、S2.2、S2.4、S2.5/S2.8、S2.6（原生 AI 镜像）、S2.7、S2.9（客户端链接）以及 S2.11（客户端路径和实例检查）。
- S2.10 线程（UTF-16 读取器、POSIX 原子操作）与 S2.10 数值计算（x87 辅助函数、arm64 扩展精度运算）。
- S2.12 实现 `@HOME@` 绝对路径写入，无渲染器启动已到达主循环。
- PR #55（用原生 STL 替换 vc71 容器，合并时第二父提交为 `e8f25fc`）。

上一次合并后已检查 `bf2_client`、`bf2`、`bf2_aidll` 的链接，客户端运行到达主循环（S2.12）。渲染器的 `bf2_renddx9_static` 有 121 个翻译单元，其中 20 个编译通过。失败中有 99 个是找不到 `windows.h`/`d3d9.h`，因此其余工作集中在设备适配层。正在进行的项目是 `r0-d3d9-inventory`（Codex）。

**效果编译策略（项目所有者，2026-11-01），[CHOSEN, not recovered]。** macOS 客户端在运行、安装和构建时均不依赖 Wine。唯一途径是原生编译，使用 vkd3d-shader、自有 D3D9 asm 汇编器、`.fx` 解析器和 MojoShader 转换到 MSL。结果存入 `@HOME@/FxNative`（可用 `BF2_FX_NATIVE_CACHE` 覆盖）。客户端已移除 `BF2_FX_CACHE`、Wine 构建的 FxCache 读取器、`identity.json` 和因身份信息缺失而停止启动的逻辑。缺少原生依赖时，CMake 配置失败并给出构建说明，不提供只依赖缓存的客户端构建。单命令构建见[构建指南](building.md#macos)。

Wine/D3DX 流程保留为**开发人员的对照基准，客户端不使用**。相关工具可选，不属于客户端构建。仓库中的拒绝表只含元数据，转换为 C++ 无需调用 Wine 或重新生成测量结果。无法原生编译的效果仍给出具名拒绝原因或停在 `[FRONTIER]` 处，绝不静默回退。只有在可选的开发工作中，才会用 Wine/D3DX 参考结果验证原生输出。不分发预构建缓存，因为缓存派生自游戏着色器。

要在 macOS 上运行客户端，还有以下工作。

1. **无渲染器启动已完成（G0）。** 见上文 S2.12。窗口、输入和 HUD 只有在渲染器可用后才启动，随首个 Metal 帧一起检查。
2. **由项目所有者在 M2（Apple 芯片）上验证。** 启用渲染器的完整 arm64 客户端、服务器、AI 镜像和测试现已能交叉构建并链接（见 [arm64 客户端](macos-c-arm64-client.md)）。测试包 `out/m2/c-arm64-client/run.sh` 加入了 Metal、fx 和客户端启动检查。在 M2 上运行阶段 1a 测试包、S2.10 线程 TSan 运行脚本（`s2-10-threads/out/m2/tsan/run-tsan.sh`）和数值计算测试包（`s2-10-numerics/out/m2/numerics/run.sh`）。
3. **设备适配层清单**（进行中）。按类别统计渲染器的每次 D3D9 和 D3DX 调用（资源、锁定与解锁、渲染目标、状态、顶点声明、绘制、查询）。根据该清单设计适配接口。需要 D3D9 后端按 1:1 包装现有调用，以便先在 Windows 上检查（由所有者运行）。
4. **LP64 上的渲染器镜像。** 用适配层头文件替换 101 个失败翻译单元中的 `windows.h`/`d3d9.h`，使 `bf2_renddx9_static` 能编译并链接。同时处理镜像内的内联汇编和大小断言。
5. **着色器工具链（项目所有者已批准）。** 安装 HLSL 到 MSL 的工具链，转换一个简单效果，与手工移植的版本比较，再决定其余 100 个效果的处理方式。
7. **Metal 设备与效果框架。** 实现资源、状态、绘制、渲染技术、渲染遍次和参数绑定。DDS DXT1/3/5 映射到 BC1–BC3。替换 D3DX 的纹理、网格与数学辅助函数。
8. **首批画面的实现顺序。** 先清屏和呈现，再通过 `ISwiffRender` 绘制菜单，随后绘制 HUD，最后渲染第一张地图（先处理地形和静态网格，再处理其余内容）。
9. **回环对局。** 客户端通过端口 16890 加入沙箱内运行的本地服务器，与机器人同场游戏。

<a id="suggested-order-s2-planning-historical"></a>

### 建议顺序（S2 规划，历史记录）

保留供参考。第 1 至 6 项已完成，当前清单见上文。

1. **先做 S2.2。** 有 100 个客户端翻译单元仅受断言阻塞，多数位于 `External/BFMeme/` 和 `Menu/Bf2*` 节点系列。先处理共用头文件（`BFMeme/PictureNode.h` [9 个翻译单元]、`Menu/Bf2PictureNode.h` [8]、`Menu/HudBlinker.h` [7，含 `sizeof(void*) == 4` 检查]、`Menu/HudVoip.h` [6]、`Menu/BfOccupiedVehicleData.h` [5]、`BFMeme/SliderNode.h`、`BFMeme/TextNode.h`、`Menu/Bf2ButtonNode.h` [各 4]），再逐翻译单元处理其余检查。渲染器的 `Geom/MeshTemplate.h` [14] 和 `Geom/Overgrowth/OverGrowth.h` [7] 可留到阶段 3。
2. **并行开展 S2.1。** 处理上文列出的 25 个翻译单元，优先处理 BFMeme 和 Menu，因为它们在 x86_64 上目前能编译，但运行时会使用被截断的指针。
3. **S2.4** 处理 `BF2Window`、DirectInput 设备、`MainMenuLogic`、`BetweenRoundsLogic`（见下文接入点清单）。**S2.8** 处理 `NovintHFX.h`，解除 `BF2Engine.cpp` 的阻塞（已在 `mac/s2-58-platform` 上完成）。
4. **S2.7**（已在 `mac/s2-7-vc71` 上完成）需决定 `Vc71Vector.h`/`Vc71Map.h`/`Vc71String.cpp` 在原生 64 位镜像中的实现方式（启用 `BF2_PLUGIN_ABI_NATIVE` 时宿主已使用原生容器），并处理插件重复的全局变量。这样就能让 SwiffPlayer 和 BF2Audio 的编译越过第一层阻塞。
5. **S2.5** 处理 `Win32System.cpp`、`AudioSettings.cpp`（已在 `mac/s2-58-platform` 上完成）。
6. 处理 Win32 表中原先无人负责的小项（已在 `mac/s2-58-platform` 上完成，包括 DPAPI）。S2.2 落地后，对十二个客户端共用符号使用 `[FRONTIER]` 桩进行链接。这十二个符号已在 `mac/s2-9-link` 上处理完毕，其中十个已还原，两个保留 `[FRONTIER]` 停止点，见 S2.9 一节。
7. **S2.3** 没有需要修复的编译问题，并入渲染器工作或 S2.7。

<a id="where-s24-hooks-in"></a>

### S2.4 的接入点

- `Game/Main/BF2.cpp` 在 macOS 上让客户端走文件末尾非 Win32 的 `main`（ELF 专用服务器入口，位于 `_WIN32` 代码块的 `#else` 中），因此没有消息循环。`WinMain`/`bf2WinMain`、窗口过程和菜单按键环形缓冲区（`menuKeyBuffer`、`pushConsoleChar`、`pushMenuKey`）只适用于 Win32。
- `Game/Main/BF2.h` 现在为所有客户端声明 `consoleCharBuffer`/`consoleCharCount`/`Read`/`Write`（定义于 `BF2Console.cpp`），菜单环形缓冲区仍仅适用于 Win32，由 `Menu/MainMenuLogic.cpp` 读取。
- `Game/Main/BF2Window.h/.cpp` 中的 `Window`/`BF2Window` 类（虚函数槽位 +0x00 起）是 S2.4 窗口宿主的适配边界。
- `Game/Main/BF2Render.cpp` 在加载渲染器之前创建窗口并注册 `hWndBf2TempSlt` 参数结构（`RendDX9Abi/DisplayModeAbi.h`）。
- `Game/Main/BF2Engine.cpp` 包含 Win32 调用和 Falcon 全局变量。
- `Core/ModuleRegistry.cpp` 中的 `io::InputDX8Module::getClassList` 是客户端注册 `DX8InputDeviceManager` 的位置。macOS 设备管理器替换此注册项。
- `IO/Input/KeyboardDevice`、`MouseDevice`、`GameControllerDevice` 是 `DIK_` 映射目标。
- `Menu/MainMenuLogic.cpp` 和 `Menu/BetweenRoundsLogic.cpp` 涉及光标、剪贴板和 `GetAsyncKeyState`。
- 在 `CMakeLists.txt` 的 macOS `bf2_client` 代码块中加入 Cocoa 源码和框架。

<a id="static-plugins-on-native-ports-package-s27"></a>

## 原生移植版的静态插件（工作包 S2.7）

本节记录将渲染器、SwiffPlayer 和 BF2Audio 镜像静态链接到 64 位 macOS 客户端的决策。这些都属于 `[CHOSEN, not recovered]` 移植策略。MSVC x86 构建保留原有布局及 DLL 行为。

<a id="vc71-on-native-ports"></a>

### 原生移植版中的 vc71

**决策。** 在原生 64 位镜像中，`vc71::` 容器是插件私有的存储结构，不属于宿主 ABI。保留基于成员访问的实现，使用原生指针宽度。VC7.1 x86 大小检查仅用于 32 位构建。对于根据调用方传入的 x86 节点大小定位节点的树操作辅助函数，以 `[FRONTIER]` 停止，避免按 x86 偏移写入。根据议题 #7 的要求，宿主边界使用原生 STL。

`Code/RendDX9Abi/Vc71Layout.h` 定义了 `BF2_VC71_RETAIL_LAYOUT`（`_M_IX86` 或 `__i386__` 下为 1，其他情况下为 0），所有 vc71 头文件都使用它。

| 项目 | 32 位构建（MSVC x86） | 原生 64 位移植版 |
| --- | --- | --- |
| `vc71::vector_layout`、`vectorRef`、`vectorReserveIn`/`vectorPushBackIn` | 16 字节，有断言 | 4 个指针宽度，有断言，代码相同 |
| `vc71::string` / `wstring` | 28 / 28 字节，有断言 | 32 / 48 字节（LP64，`wchar_t` 占 4 字节），有断言，代码相同，`BUF_SIZE` 不变 |
| `map_node` 的值 | `char[32]`，键占 28 字节，值位于 +28 | `char[sizeof(vc71::string) + sizeof(void*)]`，值位于 `MAP_NODE_VALUE_OFFSET`（即 `sizeof(vc71::string)`，x86 上为 28） |
| `set_node::key`（`set_key`） | `unsigned int` | `uintptr_t`，因为 `setEraseValue` 会在其中存储指针 |
| `map_node`、`map_layout`、`set_node`、`set_layout`、`map_node_u32` 的大小检查 | 保留原有断言 | 不做断言（没有对应的原版意义） |
| `map_layout::construct(nodeSize)`、`insertMultiFloat`、`mapInsert`、`mapInsertInsensitive` | 不变 | `vc71::nativeLayoutFrontier` 记录 `[FRONTIER] <name> reached with VC7.1 x86 node size 0x..`，刷新 stderr 并中止。`[RETIRE-WHEN: vc71-native-trees]` |
| `Vc71IntMap.h` | 已有 `_M_IX86` 条件限制 | 不变 |

这样处理有以下原因。

- **已没有需要保留的边界。** 启用 `BF2_PLUGIN_ABI_NATIVE` 时，宿主传给插件的已经是 `std::string`、`std::list` 和 `std::vector`（见 `PluginAbi.h` 中的 `HostString`、`HostVectorWriter` 和 `RD9_HOST_VECTOR_PARAMETER`）。静态链接连 DLL 边界也移除了。宿主代码不会读取 `vc71::` 对象，因此其字节布局由持有它的代码自行决定。
- **按成员访问的容器不依赖位宽。** `vc71::string`、向量视图及遍历节点结构的树遍历器均通过成员访问，不使用字节偏移，在 64 位下无需改动。macOS 客户端链接的 SwiffPlayer 和 BF2Audio 代码只用到这些实现（`vc71::string`、`wstring` 及用于排队鼠标事件向量的 `vectorRef`）。
- **无法仅靠局部改动修正按原始大小操作的辅助函数。** 调用方传入 x86 节点大小（`0x30`、`0x18`、`0x14`、`0x48`、`0x830`），辅助函数在 `nodeSize - 4`/`- 3` 处写入颜色和空节点标志，在 `+0x0C` 处写入键。它们所在的渲染器翻译单元还按固定的 x86 偏移（`m + 0x1BC`）放置树。要转换它们，就得改动每个调用方的布局。这属于渲染器迁移到原生容器的工作（macOSplan.md 中 S2.7 的收尾工作，与阶段 3 一起进行）。在此之前，原生构建一旦执行到这些函数就会明确报告并停止。此阶段 macOS 不链接渲染器（`BF2_MACOS_LINK_RENDDX9=OFF`），因此客户端无法执行到这些位置。
- **未采用立即将 `vc71::` 替换为 `std::` 别名的方案。** 这会同时改变约 3,400 个引用点，其中许多依赖字节偏移，而当时还没有能运行的渲染器来测试它们。
- **MSVC x86 不变。** 在 `_M_IX86` 下，所有类型、大小和偏移都与之前相同，包括 `set_key`（`unsigned int`）和 `MAP_NODE_VALUE_OFFSET`（28）。对 `i386` 和 `x86_64` 分别编译同一个测量用翻译单元，检查两套大小，见下文 S2.7 测量。

未覆盖的部分包括渲染器翻译单元中位于 `windows.h`/`d3d9.h` 之后的 vc71 使用点（例如渲染器代码中将指针强制转换为 `unsigned int` 的位置）。这些翻译单元仍会在包含头文件时停止，因而尚未测量。

<a id="plugin-globals"></a>

### 插件全局变量

**决策。** 每个静态链接的插件镜像保留各自的宿主服务全局变量副本，与原先的 DLL 一样。链接时将这些副本设为镜像局部符号。插件副本不改为引用宿主的全局变量。

各镜像的 `PluginEntry.cpp`（`SwiffPlayerAbi/`、`RendDX9Abi/`）定义二十个 `dice::hfe` 全局变量（`classManager`、`settings`、`mainConsoleObjects`、`mainConsole`、`fileManager`、`fileChangeManager`、`bfGlobal_callback`、`bfGlobal_callbackData`、`debugOn`、`debugModules`、`profilerClient`、`g_system`、`loadStat`、`eventManager`、`frameEventManager`、`objectManager`、`objectTemplateManager`、`playerManager`、`game`、`aiConnection`），镜像还定义了 `dllmodules` 和 `getNoModules`。其 `initDll` 按原版顺序通过 `IClassManager::getSingleton` 填充这些全局变量，十六个必需单例中缺少任何一个都会返回 false。宿主在 `Core/Globals.cpp`、`Debug.cpp` 和 `ConsoleObjects.cpp` 中定义了十三个同名符号，使用宿主自己的类型（`ClassManager*`、`SettingsRepostitory*`、`bool*`、`DebugCallback*`、`IGame*` 等）。

在 macOS 上，`CMakeLists.txt` 中的 `bf2_prelink_static_plugin` 将各插件的静态库预链接成单个可重定位目标文件。

```
clang++ [-arch ...] -r -nostdlib -o <lib>_prelinked.o -Wl,-force_load,<lib>.a \
        -Wl,-unexported_symbols_list,Code/StaticPlugins/image-private-symbols.txt
```

`ld -r` 将镜像内部的每个引用绑定到镜像自己的定义，随后所列符号失去外部链接属性，宿主全局变量则保留该属性。其他符号的链接属性不变，因此内联函数和模板实例仍会与宿主副本合并。`ld -r` 还会将原本已隐藏的符号（libc++ 的 `_LIBCPP_HIDE_FROM_ABI` 辅助函数）设为局部符号。这些符号本来就在链接单元之外不可见，因此不会改变行为。`bf2_client` 链接预链接后的 SwiffPlayer 目标文件，启用 `BF2_MACOS_LINK_RENDDX9=ON` 时还会链接 RendDX9 目标文件。

同一份清单还使 RendDX9 中控制台类默认值的副本保持私有，包括 `RendDX9Abi/NativeConsoleObjects.cpp` 为该镜像定义的 `SetConsoleClassDefaults` 构造函数和 `consoleDefault*` 访问函数（RendDX9 PE 0x1007BF60）。这样，渲染器的绑定构造函数读取渲染器默认值，宿主的绑定则读取 `Core/ConsoleObjectBase.cpp` 的默认值，与两个 DLL 时一样。SwiffPlayer 没有定义这些名称，因此其引用仍绑定到宿主。

BF2Audio 不定义任何宿主服务全局变量，但有自己的一对空声音对象 `g_nullSound` 和 `g_nullSoundTemplate`。`getSoundEngine` 在 `Sound/SoundEngine/BfSoundEngine.cpp` 中创建这两个对象，镜像中的 `Sound/NullSound.cpp` 副本（编译时定义 `BF2_IMAGE_BF2AUDIO`）通过 `NullSoundTemplate::createSound` 和 `NullSound::getTemplate` 返回它们。宿主也定义了相同的名称，将整个镜像链接后就多出两个重复符号。因此 BF2Audio 也进行预链接，使用 `Code/StaticPlugins/bf2audio-private-symbols.txt`。清单包含这对对象，以及 `NullSound` 和 `NullSoundTemplate` 的成员、虚表和类型信息。`ISound`/`ISoundTemplate` 接口的类型信息仍然共享。

这样处理有以下原因。

- **`initDll` 的约定不变。** 每个镜像仍按顺序取得十九个单例，检查必需的十六个并返回相同结果。源码没有修改。
- **共享宿主全局变量会产生错误。** 两者类型不同（插件中是 `IBase*`，宿主中是 `bool*` 或 `SettingsRepostitory*`）。插件保存 `getSingleton` 返回的未经调整的 `IBase*`，若共享变量，这次写入就会用不同类型且未做宿主基类指针调整的值覆盖宿主的类型化指针。原版 DLL 为每个镜像保留独立副本。
- **未采用各镜像独立的 C++ 命名空间或汇编标签方案。** 插件翻译单元也通过宿主头文件声明这些名称（`Core/System.h`、`EventManager.h` 以及更多渲染器局部的 `extern` 声明）。内联命名空间会使无限定名查找产生歧义。Clang 拒绝在首次使用之后才出现的汇编标签，因此每个宿主头文件都得引入按镜像区分的宏。链接层方案不需修改源码，也不需改动 MSVC 或 Linux。
- **检查结果。** 预链接的 SwiffPlayer 目标文件中，清单上的 22 个符号均为 `non-external`，443 个代码段弱符号均未引用它们。BF2Audio 目标文件中的 108 个代码段弱符号也均未引用自身清单中的符号。因此合并后的内联副本不会读到其他镜像的全局变量。客户端测量链接（见下文）没有重复符号。省去预链接时有 15 个，即 S2.0 发现的 13 个及空声音对象对。若插件开始使用涉及这些名称的宿主内联代码，要重新检查（用 `objdump -dr` 扫描预链接目标文件）。

Windows 不变。DLL 天然保留各自的全局变量，预链接步骤只存在于 macOS 代码块中。

<a id="platform-layer-packages-s25-and-s28"></a>

## 平台层（工作包 S2.5 与 S2.8）

分支为 `mac/s2-58-platform`。此处描述的每个源码分支都标注为 `[CHOSEN, not recovered]`，置于 `!defined(_WIN32)`、`__APPLE__` 或 `!defined(_MSC_VER)` 之后。各文件中的 Win32 代码原文均不变。未构建 MSVC 和 Linux 版本（本机无工具链）。

<a id="bink-novint-and-voip-capture-s28"></a>

### Bink、Novint 与 VoIP 采集（S2.8）

macOS 影片策略已取代 S2.8 中 `Video::open` 和 `Video::initSound` 的中止逻辑。P2 在 Bink 不可用时遵循协调者批准的 Windows x64 先例，见[议题 #7](https://github.com/B2BF/OpenBF2/issues/7)。`Video::open` 对每个路径只记录一次 `movie skipped` 并返回 false。`initSound` 保留 x64 的 true 结果，`doFrame` 没有帧可解码，`isDone` 为 true。调用方保留已有的失败路径。`[CHOSEN, not recovered]`、`[RETIRE-WHEN: macos-bink-decoder]` 这项策略已于 2026-11-01 在 macOS 上被随附的 FFmpeg 解码器取代（`Code/BF2/External/ffmpeg-bink/README.md`），Windows x64 仍保留。无法触及的底层导入仍保留具名的中止边界。其他 POSIX 和 Windows 路径不变。

| 运行库 | macOS 行为 | 位置 |
| --- | --- | --- |
| Novint HFX（Falcon） | 已在所有平台归档（2026-11-15，议题 #17）。设备、SDK 头文件和力反馈效果代码已移至 `Code/Archive/NovintFalcon`，调用点走原版未配备 Falcon 的路径。`MacInputDeviceManager` 将 `IDFFalcon` 报告为未打开。 | `Code/Archive/NovintFalcon/README.md` |
| PunkBuster 客户端 | 未安装（游戏未实现边界第 16 批）。客户端衔接代码（`Game/PunkBuster/PbClient.cpp`）在 Windows 上像原版一样动态加载 `pbcl.dll`。其他平台的库适配层没有加载器。加入启用 PunkBuster 的服务器时只显示一次「PunkBuster Client Not Installed」并关闭 `cl_punkbuster`，不访问游戏 `pb` 文件夹中的任何文件。`bf2_punkbuster_client_check` 使用模拟 DLL 驱动衔接代码。 | `Game/PunkBuster/`、`CMakeLists.txt` |
| PunkBuster 服务器 | 未安装（游戏第 19 批）。服务器衔接代码（`Game/PunkBuster/PbServer.cpp`）在 Windows 上像原版一样动态加载 `pbsv.dll`。其他平台的库适配层没有加载器。引擎初始化走未安装路径（此时还没有游戏对象，和原版一样丢弃通知），关闭 `sv.punkBuster`，`isPbSvEnabled` 返回 false，不访问 `pb` 文件夹中的任何文件。`bf2_punkbuster_server_check` 使用模拟 pbsv 驱动衔接代码。 | `Game/PunkBuster/`、`CMakeLists.txt` |
| Bink | 支持播放（2026-11-01，`Code/BF2/External/ffmpeg-bink/README.md`）。`RendDX9Abi/BinkFFmpeg.cpp` 通过 OpenBF2 适配层，利用 FFmpeg 7.1.1 的 Bink 视频和音频解码器实现十个 `binkw32` 入口。解码器原样引入 `External/ffmpeg-bink`（LGPL-2.1+）。`Video.cpp` 采用 x86 分支（`BF2_VIDEO_BINK`）。调用 `BinkSetSoundSystem` 后音频送入 AudioQueue。上文的拒绝策略已在 macOS 上退出使用，Windows x64 仍保留。 | `GeomMisc/MenuRend/Video.cpp`、`RendDX9Abi/BinkFFmpeg.cpp`、`External/ffmpeg-bink/` |
| VoIP 采集 | 原策略已于 2026-11-13 被替换（所有者要求完整重建语音客户端）。基于 GameSpy Voice 2 和 Speex 1.0.5（`External/speex-1.0.5`）还原了 `BF2VoipClient`（`Game/VoipClient/`，BF2.exe 0x4510F0..0x45235C 及其基类 0x736C30..0x737D4E）。Windows 与原版一致，通过 DirectSound 采集，使用 winmm 设置麦克风。macOS 使用 SDK 的 CoreAudio 层（`gvOSXAudio.c`）和 CoreAudio 混音器后端（`VoipMixerCoreAudio.cpp`，支持输入音量，没有增强或静音控件，因此走原版无控件分支）。`BF2_VOIP_CAPTURE=fake` 选择合成设备且禁用混音器。测试和回环检查从不访问麦克风，也不触发权限提示。应用包的 `NSMicrophoneUsageDescription` 由设置助手（openbf2-setup）负责。 | `[CHOSEN, not recovered]` 仅适用于测试设备 |

S2.8 历史运行范围中排除了渲染器（`BF2_MACOS_LINK_RENDDX9=OFF`），因此当时未执行到其中的 Bink 停止点。P2 取代了这些 macOS 停止点，其报告记录了调用方检查和专项测试。P2 没有验证客户端影片、菜单或加载画面的实际运行效果。

macOS 语音客户端的采集设备**仅限系统默认输入**（`[CHOSEN, not recovered]`，项目所有者要求的移植策略）。`VoipClient::initVoice` 使用 SDK 的 `m_defaultDevice & GV_CAPTURE` 标志，该标志根据 CoreAudio 的 `kAudioHardwarePropertyDefaultInputDevice` 填充，不采用原版回退到首个支持采集设备的方式。默认输入不存在或失败时，语音初始化失败，不会回退到枚举出的其他麦克风。若明确将 iPhone 选为系统默认输入，则仍然可以使用。SDK 的 macOS 枚举边界也已调整，读取以 HAL 数组长度为限，写入以调用方容量为限。枚举读取属性，`gvStartDevice` 通过 `AudioDeviceStart` 启动输入 I/O。语音采集不使用 OpenAL 采集接口。

会话时序与原版一致。BF2.exe 1.50 x86 的 `GameServer::startServer` 0x4CB152..0x4CB1CC 在服务器启用语音时，完成加载并创建本地玩家后启动监听服务器的语音客户端，包括单人模式。本地设置默认启用语音（0x4B4986）。`GameLogic::startupVoipClient` 0x4EC300 检查专用服务器模式、运行状态和服务器语音。`BF2VoipClient::startSession` 0x451B60 还会检查档案的语音启用标志，然后由基类 `startSession` 0x7374F0 调用 `initVoice` 0x7376F0。这会立即打开并启动设备（0x7377CF / 0x73783E）。按键通话 0x451360 只更改采集阈值，设备生命周期不变。远程客户端从启用语音的 ServerInfo 块启动（0x4D5B45..0x4D5B58）。禁用服务器或档案中的语音即可阻止会话采集。菜单中显式启动的麦克风测试仍是独立的采集路径。

<a id="audio-s25"></a>

### 音频（S2.5）

BF2Audio 引擎已通过按名称解析的 39 个入口点使用 OpenAL（`Sound/SoundEngine/BfOpenAL.cpp`）。`Sound/SoundEngine/Win32System.cpp` 的 POSIX 分支为十一个 `win32::` 包装函数提供原生实现。

| 包装函数 | Win32 | POSIX/macOS |
| --- | --- | --- |
| `loadLibrary`、`freeLibrary`、`getProcAddress` | `LoadLibraryA`、`FreeLibrary`、`GetProcAddress` | `dlopen(RTLD_NOW \| RTLD_LOCAL)`、`dlclose`、`dlsym`。`OpenAL32.dll` 和 `BF2OpenAL.dll`（不区分大小写）映射到 `/System/Library/Frameworks/OpenAL.framework/OpenAL` |
| `outputDebugString` | `OutputDebugStringA` | `stderr`（客户端在 `BfSound::init` 中替换默认跟踪输出） |
| `sleep`、`exchange` | `Sleep`、`InterlockedExchange` | `nanosleep`（遇到 `EINTR` 时重新开始）、`__atomic_exchange_n` |
| `createThread`、`joinAndDeleteThread`、`threadShouldStop`、`threadArgument` | `CreateThread` 使用 `THREAD_PRIORITY_TIME_CRITICAL` 优先级、互锁停止标志、`WaitForSingleObject` | `pthread_create`、`QOS_CLASS_USER_INTERACTIVE`、原子停止标志、`pthread_join`。`Thread::id` 为 Mach 线程 ID |
| `hasSoundDevice` | `DirectSoundEnumerateA`，首个具名设备 | CoreAudio 默认输出设备。使用相同的「Found sound device %s (%s)」信息行（模块 `CoreAudio`），查询失败时给出相同的警告 |

本机实测表明，对于七个提供程序条目传入的每种设备名称（`DirectSound`、`DirectSound3D`、`MMSYSTEM`、`Default Device`、null），Apple 的 OpenAL 都打开默认输出，因此无需映射设备名称。由于它没有 EAX，除非设置 `allow-any-system-openal`，否则「System OpenAL」条目会被拒绝，与未安装 Creative OpenAL 的 Windows 机器一样。非系统的 Software Audio 和 Hardware Audio 条目加载 `BF2OpenAL.dll`，映射到同一框架。

Apple 的一处行为差异需要专用移植分支。OpenAL.framework 会在缓冲区出队后仍将它们关联到原声音源上，导致音乐线程的 `alDeleteBuffers` 报 `AL_INVALID_OPERATION`，每次停止泄漏十二个缓冲区。在 Apple 上，线程会先清除声音源的 `AL_BUFFER`（`Music.cpp`），对遵循规范的实现，此操作没有实际影响。

`Game/AudioSettings.cpp` 读取完整的 `hw.memsize` 值，并在换算为 MB 时避免旧版 32 位溢出，保留原版舍入方式和 768 MB 低内存检查。这项跨平台[原版修复](retail-fixes.md#new-profiles-get-the-audio-quality-the-memory-check-intended) 在 Windows 和 Linux 上也使用完整位宽的物理内存查询。另有标记为 `[CHOSEN, not recovered]` 的[客户端音频默认设置](architecture.md#client-audio-defaults)，所有平台均选择硬件音频，内存至少 768 MB 时选择高音质，否则选择低音质。已有档案继续使用已保存的提供程序和音质。

`bf2_client` 链接 CoreAudio 和 CoreFoundation，运行时加载 OpenAL.framework，与 Win32 镜像加载 `OpenAL32.dll` 的方式相同。无需 OpenAL Soft，也未安装它。

测试程序 `Code/Tests/macos_audio`（`[TEMP]`、`[RETIRE-WHEN: macos-client-audio]`）链接 BF2Audio、Vorbis 和工具集静态库，调用 `getSoundEngine()`。先以提供程序代码 6（「Software Audio」）执行 `initialize`，主音量设为 0.25，以 2D 方式播放一次 `Sound/Menu/front_end/menuButtonOpen.wav`，再通过音乐线程播放三秒 `Sound/Menu/music/menu_music.ogg`，随后执行 `stopMusic` 和 `shutdown`。两个文件均从 Wine 应用包的 `Common_client.zip` 复制到 `out/s258-audio/` 下。结果为设备「MacBook Pro Speakers (CoreAudio)」、128 个声部、EAX 0、菜单声音正在播放、音乐线程正常启动和停止。增加 `Music.cpp` 分支后无 OpenAL 错误（此前有上文所述的一个 `alDeleteBuffers` 错误）。

```sh
cmake --build out/build/s258-x64 --target bf2_bf2audio_static bf2_vorbis_static bf2_plugin_kit_static
Code/Tests/macos_audio/build.sh out/build/s258-x64
cd out/s258-audio && ../build/s258-x64/macos_audio/bf2audio_play menuButtonOpen.wav menu_music.ogg 3
```

未验证客户端自己的 `BfSound` 前端（此时客户端尚不能链接）、3D 定位、混响、流式环境音、运行时设备切换和 arm64。

<a id="win32-and-crt-items-s25s28"></a>

### Win32 和 CRT 项目（S2.5/S2.8）

`Code/BF2/Core/MsvcCrtCompat.h`（在 `_MSC_VER` 下为空，仅在用到的地方包含）重建客户端调用的 MSVC CRT 函数，保留 MSVC 的可观察结果。由 `Code/Tests/macos_crt`（`[TEMP]`）检查。

| 函数 | 保留的语义 | 使用位置 |
| --- | --- | --- |
| `_vsnwprintf` | MSVC 7.1 的行为如下。较短的结果补终止符并返回长度。恰好 `count` 个字符时不补终止符，返回 `count`。更长时写入 `count` 个字符，不补终止符并返回 -1。按 C 库的要求改写 MSVC 宽字符格式转换。`%s`/`%c` 接受宽字符参数，`%S`/`%C`/`%hs`/`%hc` 接受窄字符参数，`%ws`/`%ls` 接受宽字符参数，`I64` → `ll`，`I` → `z`。 | `StringUtil.cpp`（`formatString(const wchar_t*)`） |
| `_swprintf` | 旧式无长度上限形式，补终止符并返回长度。 | `StringUtil.cpp` |
| `_snprintf_s`、`_vsnprintf_s`、`_TRUNCATE` | 按缓冲区大小（或 `count`）截断，补终止符，发生截断时返回 -1。 | `gameswf_impl.cpp`、`RendDX9Abi/Frontier.cpp` |
| `sprintf_s`（数组形式） | 格式化并写入终止符。溢出时报告并中止，与默认无效参数处理程序结束进程的行为一致。 | `SwiffPlayer.cpp` |
| `__time32_t`、`_time32` | 32 位秒数，时间超出可表示范围（2038 年）后返回 -1。 | `GeneralSettings.cpp`、`SwiffPlayer.cpp` |
| `_splitpath` | 遵循 MSVC `splitpath.c`。第二个字符为 `:` 时识别盘符，目录取到最后一个 `/` 或 `\`，扩展名从其后的最后一个 `.` 开始。各部分沿用 MSVC 限制（`_MAX_DIR`、`_MAX_FNAME`、`_MAX_EXT` 均为 256）。 | `Menu/Ref2System.cpp` |

以下 Win32 调用点的改动都标记为 `[CHOSEN, not recovered]`。

| 位置 | Win32 | macOS |
| --- | --- | --- |
| `BF2Engine.cpp` 的 mainLoop | `ShowCursor` | `CocoaHost::showCursor`（相同的计数器） |
| `BF2Engine::browseModHomepage` | `ShowWindow(SW_MINIMIZE)`, `ShellExecuteA(url)` | `CocoaHost::minimize`, `openURL` |
| `BF2Engine::restartBF2`（及 `activateMod`） | `GetModuleFileNameA` + `ShellExecuteA(exe, args)` | `macos::relaunchExecutable` 使用 `_NSGetExecutablePath`，按 `CommandLineToArgvW` 的规则拆分命令行，再在当前目录和环境中调用 `posix_spawn`（`Platform/macOS/MacSystem`）。[CHOSEN, not recovered] 前台实例在最后一帧后最多等待 2 秒，待新进程成为普通应用，随后让出前台并激活它。后台或强制焦点的实例不移交前台（见 [macos-s2-4.md](macos-s2-4.md) 的「启动和激活」） |
| `HudAmmo.cpp`、`HudInformationAdapter.cpp`、`HudVehicleInformation.cpp` | `MessageBoxA` | `macos::showMessageBox` 使用阻塞式 `CFUserNotificationDisplayAlert`，只有一个「确定」按钮，文本采用 Windows-1252 |
| `BF2HudManagerSpotted.cpp` | `RegOpenKeyExA`（探测是否安装 Battlefield 2142） | 检查 `Registry.con` 中是否存在对应的键，见 [macOS 写入路径](macos-write-paths.md#registrycon-syntax) |
| `SwiffHost.cpp` | Winsock 1.1（`WSAStartup`/`WSACleanup`、`gethostbyname`、`inet_addr`、`inet_ntoa`） | BSD 套接字，无需启动调用。地址字为 `uint32_t`（对应 Winsock 32 位的 `u_long`）。若使用 LP64 的 `unsigned long`，会从四字节的 `h_addr_list` 条目中读取八字节。 |
| `SwiffHost::getCursor` | 通过 `LoadCursorFromFileA`/`LoadImageA` 加载三个 `.ani` 文件 | 宿主光标标识（`CocoaHost::cursorHandle`）分别对应箭头、忙碌和按键绑定用的箭头。文件无法读取时返回空值，与 Win32 加载结果一致。AppKit 无法加载 `.ani`，也没有公开的忙碌光标（macos-s2-4.md）。 |
| `SwiffHost::setBusy` | `UpdateWindow` | 窗口存在时返回 true（`UpdateWindow` 仅在没有窗口时失败） |
| `MainMenuLogic.cpp`、`BetweenRoundsLogic.cpp` | `ShowCursor`、`SetCursor` | `CocoaHost::showCursor`、`CocoaHost::setCursor`（遵循 `SetCursor` 语义，传入空值时在视图上隐藏光标） |
| `MainMenuLogic::handleClipboardShortcut` | `GetAsyncKeyState`、`CF_TEXT` 剪贴板 | 宿主修饰键（Control 或 Command 视为 Ctrl，Option 视为 Alt），`get/setClipboardText`（Windows-1252） |
| `BetweenRoundsLogic.cpp menuScanCodeToChar` | `ToAsciiEx(MapVirtualKeyEx(scan))` 配合 `GetKeyboardState` | `macKeyCodeFromDik` + `keyCharacter(keyCode, modifiers)`，现在识别 Shift 和 Caps Lock，返回不超过 0xFF 的一个字符或不返回字符 |
| `Game/Main/BF2Render.cpp` | 窗口标题中的 `GetCurrentProcessId` | `getpid` |
| `RendDX9Abi/Frontier.cpp`（工具集） | 临界区、`OutputDebugStringA`、`GetLocalTime`、`GetEnvironmentVariableA`、`IsDebuggerPresent` | 递归 pthread 互斥锁、stderr、`gettimeofday`/`localtime_r`、`getenv`（缓冲区不足时采用 `GetEnvironmentVariableA` 的返回规则）、`P_TRACED`。日志文本不变 |
| `SwiffPlayer/SwiffCrashLog.cpp` | 向量化异常记录器（`[TEMP]`，按需启用） | 不可用。设置 `BF2_SWIFFPLAYER_CRASHLOG` 后仅记录一次未安装任何处理程序的提示 |

<a id="protected-profile-data-dpapi"></a>

### 受保护的档案数据（DPAPI）

**项目所有者决策。** 客户端通过 DPAPI（`CryptProtectData` 配合 `CRYPTPROTECT_UI_FORBIDDEN`）保护两项机密数据。一是保存的档案密码，以 `LocalProfile.setPassword "<lowercase hex of the blob>"` 形式写入 `Profile.con`（`Game/PasswordCodec.cpp`），二是 CD 密钥，以 `x9392` 加数据块十六进制串的形式保存（`Game/MatchMaking/Client/CdKeyStore.cpp`）。这种文本形式是文件格式约定。DPAPI 数据块绑定创建它的 Windows 用户账户，在其他机器或账户上无法解密。因此 macOS 方案无法读取 Windows 保存的密码或 CD 密钥，迁移必须在 Windows 端进行。两个方向都沿用原版解码失败路径。`decode` 返回 false，档案将十六进制文本保留为密码（`LocalProfileManager::setPassword`），`translateCdKey` 则原样传递带标记的载荷。

备选方案如下。

| 方案 | 保护程度 | 代价 |
| --- | --- | --- |
| A. 每项机密数据对应一个钥匙串条目，`Profile.con` 保存引用令牌 | 静态存储保护最强（登录钥匙串加密），档案中不含机密信息 | 改变 macOS 上档案字段的含义。每个未签名或重新签名的构建都会触发 ACL 提示（「bf2_client wants to use your confidential information」）。将档案复制到另一台 Mac 后令牌会失去对应项 |
| B. 主密钥存入钥匙串，档案照旧保存加密数据块 | 静态存储保护同 A。与 DPAPI 一样，档案继续携带受保护的数据 | 开发构建有相同的 ACL 提示。钥匙串锁定时（登录窗口、SSH）保护和解码都会失败 |
| C. 主密钥存入文件，档案保存加密数据块 | 密钥文件仅用户可读（0700 目录中的 0600 文件），放在档案树之外，因此复制或分享档案不会泄露机密。静态存储保护依赖 FileVault | 以该用户身份运行的任何进程都能读取密钥。DPAPI 也有同样限制（这些进程都可调用 `CryptUnprotectData`） |
| D. 纯十六进制，不加保护 | 无 | 不可接受 |

**推荐并实现了方案 C。** 它保留 DPAPI 的实用特性（将档案复制到其他机器或随错误报告发布时不会泄露密码），保持 Windows 格式及代码不变，无需界面和提示即可运行，测试时也不必接触用户钥匙串。数据块包含一个版本字节，日后将密钥迁移至钥匙串（方案 B）时需显式执行迁移，先用文件密钥解码，再用新密钥重新编码。

格式定义于 `Code/BF2/Platform/macOS/ProtectedData.h`。先写 `"OBF2"`、版本 1 和 16 字节的随机 IV。将含终止符的文本（与提供给 DPAPI 的内容相同）用 PKCS#7 填充，再用 AES-256-CBC 加密，最后对上述全部数据计算 HMAC-SHA256（先加密再计算 MAC，采用恒定时间比较）。密钥为 64 个随机字节（`arc4random_buf`），保存到 `~/Library/Application Support/OpenBF2/ProtectedData.key`。首次保护时用 `O_CREAT | O_EXCL | O_NOFOLLOW` 创建，仅接受大小为 64 字节的普通文件。密钥文件缺失、外来数据块（DPAPI 数据块以 `01000000d08c9ddf` 开头）、错误密钥或任何损坏都会使解码失败。调用方保留原版流程，包括失败时未释放的解码缓冲区及空且无标记的 CD 密钥引发的空数据块写入。

测试程序 `Code/Tests/macos_protected_data`（`[TEMP]`）构建生产版 `PasswordCodec.cpp`、`CdKeyStore.cpp` 和 `ProtectedData.cpp`，运行时 `HOME` 必须在 `out/` 下（拒绝其他主目录）。检查项包括经由 `Profile.con` 十六进制串的往返、两次编码结果不同、密钥文件权限 0600 和大小 64、翻转一个半字节、形似 DPAPI 的数据块、密钥文件缺失和替换，以及 `translateCdKey` 的双向处理。全部通过。

**注册表来源（项目所有者决策，2026-11-01）。** POSIX 客户端从 `@HOME@/Registry.con` 读取注册表值，macOS 上对应 `~/Library/Application Support/OpenBF2/Registry.con`，不依赖钥匙串。见[文件语法和 CD 密钥设置](macos-write-paths.md#registrycon-syntax)。缺失条目仍采用已有的缺键默认值。缺少 CD 密钥时，加入服务器仍会触发现有的空密钥转换异常。专用服务器 ELF 的注册表实现和 Windows 注册表代码不变。这取代了临时使用回环环境变量提供密钥的方式，测试程序改为在隔离的运行主目录文件中写入占位值。

<a id="frontier-for-milestone-3-a-metal-renderer"></a>

## 里程碑 3 的待实现边界——Metal 渲染器

<a id="what-the-renderer-image-is"></a>

### 渲染器镜像的组成

`RendDX9.dll` 除了 Direct3D 设备层，还通过插件入口注册四个模块，分别为 `DX9RendModule`、`RendModule`、`geom::ModuleGeom` 和 `geom::ModuleGeomMisc`。因此，几何相关功能（网格、地形、粒子、贴花、植被、光照贴图、字体和菜单渲染）也属于渲染器镜像。它仅导出 `initDll` 和 `deinitDll`，其他交互都通过 `IClassManager` 单例和类工厂完成。

| 目录 | 文件数 | 行数 | 提及 D3D9 类型的行数 | 提及 D3DX 的行数 |
| --- | --- | --- | --- | --- |
| `RendDX9/` | 45 | 27,985 | 439 | 253 |
| `Geom/` | 134 | 85,393 | 295 | 200 |
| `GeomMisc/` | 22 | 8,976 | 30 | 18 |
| `RendMisc/` | 8 | 1,648 | 7 | 19 |
| `Code/RendDX9Abi/` | 32 | 4,127 | ABI 适配层、`vc71::` 容器、D3DX 导入库 |

<a id="interface-surface-the-engine-uses"></a>

### 引擎使用的接口范围

以下是渲染器镜像外的引擎代码引用的渲染器侧接口。引用次数统计范围为 `Game`、`Menu`、`Scene`、`IO`、`Core` 和 `Sound`。

- `dx9rend::IRenderer`（引用 29 次，按保留的槽位顺序声明了 52 个虚函数，其中 27 个仍使用按位置命名的 `slot_0x..` 名称）和 `dx9rend::IRenderView`（引用 22 次，36 个虚函数），分别位于 `RendMisc/IRenderer.h` 与 `RendMisc/IRenderView.h`。
- `IVideoOptions` 和 `RendDX9Abi/DisplayModeAbi.h` 中的显示模式记录。
- 同一镜像发布的几何接口包括 `geom::IMemeTexture`（34 次）、`IParticleSystemInstance`（19 次）、`IGeometryTemplate`（17 次）、`IParticleSystemManager`（12 次）、`IGeometry`（10 次）、粒子模板系列、`IDecalManager`、`IGeometryTemplateManager`、`IQuadDrawer`、`IPortalMesh`、`ILightGeometry` 和 `IScaleable`。
- 通过 `ISwiffRender` 和 `GeomMisc/MenuRend` 绘制菜单与 HUD 的路径。

Metal 渲染器可以保留这些接口，只替换底层代码。镜像内部很多翻译单元直接调用 Direct3D 9，缺少可直接转接到其他后端的内部设备抽象。可行方案有两个。

1. **在 RendDX9 内引入设备适配层。** 引入范围精简的内部设备接口，覆盖实际使用的 D3D9 调用（资源创建、锁定与解锁、渲染目标、状态、顶点声明、绘制、查询），用 Metal 实现。大部分几何代码能保留原有结构。
2. **在保持不变的渲染器代码下增加 D3D9 到 Metal 的转换层。** 渲染器改动较少，但必须完整模拟 D3D9 状态语义。

建议先采用方案 1。可以从源码统计调用范围，并保持原版渲染器逻辑清晰易读。

<a id="shaders"></a>

### 着色器

`mods/bf2/Shaders_client.zip` 中的着色器资源有 101 个 D3DX Effect 文件（`.fx`，另有 `.dfx` 和 `.mfx`），运行时通过 `d3dx9_25.dll` 提供的 `ID3DXEffect` 编译。Metal 无法直接使用这些文件。可以用外部工具链提前将 HLSL 转换为 Metal Shading Language（本机尚未安装任何此类工具链，安装须经项目所有者批准），或手工移植这些效果，保留引擎设置的 Effect 参数名称。效果框架本身（渲染技术、渲染遍次、状态赋值、参数绑定）也必须重新实现。未安装完整 Xcode 时没有离线 `metal` 编译器，但可用 `MTLDevice newLibraryWithSource:options:error:` 在运行时从 MSL 源码编译 Metal 库，足以用于开发。

纹理为 DXT1/3/5 压缩的 DDS，在 macOS GPU 上映射到 Metal 的 BC1–BC3 格式（Intel Mac 和 Apple 芯片均适用）。还需为 D3DX 的纹理加载、网格工具和数学辅助函数提供原生替代实现。

<a id="32-bit-and-msvc-assumptions-that-block-a-64-bit-clang-client"></a>

### 阻碍 64 位 Clang 客户端的 32 位与 MSVC 假设

| 阻塞原因 | 影响范围 | 工作量 |
| --- | --- | --- |
| 客户端目标仅存在于 MSVC x86 配置中（`bf2_client`、插件 `.cmd` 脚本、`/FORCE` 链接） | `CMakeLists.txt` 的客户端部分，`Code/Build/*.cmd` | 定义 macOS 客户端目标和插件库约需 1 周。原版 DLL 替换机制已退出使用（议题 #7），macOS 上可将插件改为静态库 |
| MSVC x86 内联汇编 | 30 个文件，其中 `Menu/` 的 19 个 HUD 文件使用未受条件编译保护的 `__asm` x87 代码块，另有渲染器、粒子、植被和 AI 文件 | 1–2 周。每处都需要 C++ 分支重现已记录的 x87 比较语义 |
| `vc71::` 容器和固定布局的宿主视图 | 170 个文件中约 3,400 处引用，主要在 `Geom/`（2,362 处）和 `RendDX9/`（785 处） | 3–5 周。按议题 #7 的分阶段清理计划，在插件边界两侧改用原生 STL |
| 原版大小的布局断言（`static_assert(sizeof(...) == 0x..)`） | 135 个文件中约 270 处 | 1–2 周。测量后仿照 `FileManager.h` 为每处增加原生 64 位分支 |
| 调用约定写法和工厂跳板函数（`__stdcall`、`__thiscall`、`__declspec`） | 172 个文件中约 1,640 处 | 大多可通过 `PlatformCompat.h` 机械处理。`RendDX9Abi` 中的 thiscall 工厂跳板函数需重新实现 |
| `HostDisplayMode` 及其他与渲染器共用的 x86 ABI 记录 | `RendDX9Abi/DisplayModeAbi.h`、`HfeAbi.h` | 插件边界改为原生后需数天 |
| Windows 专有运行库 Bink、Novint HFX、`d3dx9_25.dll` | 见上文 | 禁用或替换 |

<a id="rough-overall-estimate"></a>

### 总工作量粗估

里程碑 2（窗口、输入、音频、可在 macOS 上与空渲染器链接的客户端目标）约需 6–10 人周。主要工作量来自 64 位和 Clang 的客户端阻塞问题，Cocoa 本身占比较小。里程碑 3（Metal 设备适配层、效果框架、101 个效果的着色器转换、D3DX 替代实现）预计约需 3–6 人月才能渲染出第一张地图。最大不确定性来自着色器转换和效果状态还原精度。以上数字仅供规划，未经实测。
