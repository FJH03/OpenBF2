<a id="macos-port-package-s24-cocoa-host-and-input"></a>

# macOS 移植 S2.4 工作包，Cocoa 宿主与输入

本工作包为 macOS 客户端提供窗口、事件泵以及键盘、鼠标和游戏控制器输入。它替换 `WinMain` 的消息泵、Win32 窗口类和 DirectInput 8 设备。上层引擎保持不变，必要改动仅限于 `__APPLE__` 分支。这是项目所有者要求的移植改动（无关联议题，见 [macos-port.md](macos-port.md)）。原版没有 macOS 映像，因此本文涉及的所有文件和分支均属 `[CHOSEN, not recovered]`。平台适配边界以上的所有行为仍以原版 PE/ELF 为准。

计划背景见 [macOSplan.md](../macOSplan.md) 的 S2.4 工作包。客户端目标（S2.0 工作包）当时尚无法链接，因此宿主开发依托一个独立测试应用（见[测试应用](#test-app)）。

<a id="status"></a>

## 状态

| 项目 | 状态 |
| --- | --- |
| Cocoa 宿主（`NSApplication`、`NSWindow`、`CAMetalLayer` 视图、事件泵、焦点、全屏、光标、剪贴板、显示模式） | 已实现。测试应用覆盖窗口、事件泵、焦点、进入和退出全屏、关闭窗口及退出应用。 |
| 键盘（`DIK_` 键码、修饰键、ANSI/ISO/JIS） | 已实现。已用合成按键事件验证，包括 ISO 键盘上的键位交换。 |
| 鼠标（相对位移、八个按键、滚轮） | 已实现。已在非独占和独占（相对）模式下用合成事件验证移动、点击及滚轮。 |
| 游戏控制器（`GCController`） | 已实现。因未连接控制器，仅验证编译。 |
| 引擎接入，包括 macOS 上的 `BF2Window`、`BF2::handleInGameWinMessages`、消息处理器和客户端 `main` | 已在 `__APPLE__ && !DEDICATED` 下实现。使用 `DEDICATED=0` 和 `=1` 编译过，未链接（客户端目标当时尚不能链接）。 |
| 客户端翻译单元中剩余的 Win32 调用点（光标、剪贴板、URL、渲染器句柄） | 客户端翻译单元已在 `mac/s2-58-platform` 完成（见 [macos-port.md](macos-port.md#win32-and-crt-items-s25s28)）。渲染器的两项留待第 3 阶段。 |
| 剪贴板、显示模式列表、`openURL`、阻止显示器休眠的电源断言 | 已实现，尚未实际验证（测试应用不会访问用户的剪贴板）。 |

<a id="files"></a>

## 文件

根据[议题 #36](https://github.com/kr4uzi/OpenBF2/issues/36)，宿主和输入接口现已与 Linux 共用。`host::ClientHost` 保留 Cocoa 实现，在 Linux 上由 SDL 实现。事件携带 DIK 物理键码和规范化的 UTF-16 文本。Apple 键码、ISO/JIS 布局处理和 Cocoa 测试钩子仍为 macOS 专用。
上方里程碑状态记录的是原工作包的验证结果，共享宿主重构后并未据此重新在 macOS 上运行。

| 文件 | 用途 |
| --- | --- |
| `Code/BF2/Platform/Host/ClientHost.h`, `Platform/macOS/CocoaHost.mm` | 共用的纯 C++ 宿主约定及其使用 ARC 的 Cocoa 实现。 |
| `Code/BF2/Platform/macOS/MacKeyMap.h`, `.cpp` | Apple `kVK_` 到 `DIK_` 的映射表和反向查找。共用的虚拟键和标签元数据位于 `Platform/Host/KeyMap`。 |
| `Code/BF2/Platform/Host/Gamepad.h`, `Platform/macOS/MacGamepad.mm` | 共用的手柄约定及轮询式 `GCController` 实现。 |
| `Code/BF2/Platform/Host/HostWindowTypes.h` | 为 macOS 的 `BF2Window.h` 提供 `HWND`、`UINT`、`WPARAM`、`LPARAM`、`LRESULT` 及 Win32 消息 ID，作用域限于 `dice::hfe`。 |
| `Code/BF2/IO/Input/NativeInputDeviceManager.h`, `.cpp` | 设备管理器，与 `DX8InputDeviceManager` 和 `NullInputDeviceManager` 并列。 |
| `Code/BF2/IO/Input/NativeKeyboardDevice.cpp`, `NativeMouseDevice.cpp`, `NativeGameControllerDevice.cpp` | 三种设备的实现。 |
| `Code/BF2/Game/Main/BF2Window_native.cpp` | 宿主上的 `Window` 和 `BF2Window`，与 Win32 的 `BF2Window.cpp` 并列，后者现仅供 `_WIN32` 使用。 |
| `Code/BF2/Game/Main/BF2Window.h` | 包含文件和 `wndProc` 声明的 macOS 分支。 |
| `Code/BF2/Game/Main/BF2.cpp`, `BF2.h` | 事件泵、消息处理器、按键环形缓冲区和客户端 `main` 的 macOS 分支。 |
| `Code/BF2/Game/Main/BF2Engine.cpp` | macOS 也清空菜单按键环形缓冲区（一个 `#if`）。 |
| `Code/Tests/macos_host/` | `[TEMP]` 独立测试应用，自带 `CMakeLists.txt` 和 `CMakePresets.json`。 |

<a id="source-placement"></a>

### 源码位置

宿主没有原版对应实现，也没有经证实的源码路径。将其放在 `Game/Main` 或 `IO/Input` 会让人误以为这是还原出的原始位置。宿主同时供窗口代码（`Game/Main`）和输入设备（`IO/Input`）使用，不依赖引擎，因此测试应用可以单独构建它。`Platform/Host` 存放共享的原生接口约定和辅助函数，`Platform/macOS` 存放 Cocoa 后端和 Apple 专用映射。这两个目录将移植代码与重建代码清楚分开。面向引擎的类仍与对应的 Win32 类并列，沿用仓库的 `_win32`/`_posix` 后缀和 `DX8`/`Null` 并列惯例。`BF2Window_native.cpp` 与 `BF2Window.cpp` 同目录，`NativeInputDeviceManager` 与 `DX8InputDeviceManager` 同目录。

<a id="design"></a>

## 设计

```
NSApplication 事件队列
        |
ClientHost::pumpEvents()  -- 由 BF2::handleInGameWinMessages 每帧调用一次
        |  route() 只在窗口有焦点时分发按键、修饰标志、鼠标及滚轮事件
        |  再调用 [NSApp sendEvent:] 交给 AppKit 处理菜单和窗口管理
        v
IHostEventListener 列表
   |-- BF2Window_native.cpp 中的 WindowMessageSource -> 合成 Win32 消息
   |        -> Window::wndProc（状态规则）-> 引擎消息处理器（bf2MessageHandler）
   |-- NativeKeyboardDevice / NativeMouseDevice 缓冲设备事件（DirectInput 缓冲区）
        v
IInputDeviceManager::update(-1) 轮询，update(dt > 0) 消费事件（InputManager::update）
```

<a id="host"></a>

### 宿主

- **应用程序。** `initApplication` 创建 `NSApplication`、委托以及含“隐藏”（Cmd-H）和“退出”（Cmd-Q）的应用菜单。它执行一次真正的运行循环完成 AppKit 启动（`[NSApp run]`，由 `applicationDidFinishLaunching:` 停止），再将进程设为常规应用并请求激活（见下文“启动与激活”）。此后由引擎接管主循环。事件泵每帧用 `nextEventMatchingMask:untilDate:distantPast` 取空队列，与 `PeekMessage(PM_REMOVE)` 对应。退出操作（Cmd-Q、程序坞菜单、`applicationShouldTerminate:`）和关闭按钮都不会让 AppKit 直接终止进程，只会设置退出标志，下次处理消息时像遇到 `WM_QUIT` 一样报告。即使窗口尚未创建，退出请求也会保留，游戏在第一帧结束。
- **窗口。** 窗口模式下有标题，可关闭、可最小化，不可调整大小，不启用原生全屏（Win32 原本就拦截 `SC_SIZE`/`SC_MAXIMIZE`，用户无法调整原版窗口大小。仅在游戏处于全屏状态时启用原生全屏）。与 Win32 一样，窗口外框左上角放在距屏幕左上角 (x, y) 的位置。内容视图由 `CAMetalLayer` 图层承载（`BGRA8Unorm`、`framebufferOnly`、不透明、黑色、尚未指定设备）。渲染器通过 `ClientHost::rendererWindowHandle()` 借用视图并接入前，图层一直为空。
- **后备缓冲区大小。** `contentsScale` 固定为 1，因此绘制目标的每个点对应一个像素，以点为单位的鼠标坐标等于后备缓冲区像素坐标。[CHOSEN] 1 倍渲染保留了引擎“客户区大小 == 后备缓冲区大小”的假设。Retina 输出仍待处理。
- **全屏。** [CHOSEN] 使用 AppKit 原生全屏，将游戏窗口移入单独的空间（Space，见 [macos-port.md](macos-port.md#native-full-screen)）。不切换显示模式，绘制目标保留游戏分辨率，由合成器缩放到整个屏幕（拉伸填满，不留黑边）。Win32 上则由渲染器切换显示模式。
- **焦点。** `hasFocus()` 要求游戏窗口为键盘焦点窗口、应用处于活动状态，且窗口若有独立的全屏空间，该空间也必须处于活动状态。`syncFocus` 统一读取 AppKit 报告的状态。窗口和应用委托、活动空间变更通知以及每次事件泵都会调用该函数，回调遗漏的状态变化会在下一帧得到纠正。按 `onAppActivationChanged`、`onFocusChanged` 的顺序通知监听器，与 Win32 的 `WM_ACTIVATEAPP` 和 `WM_ACTIVATE` 顺序一致。宿主从不为恢复焦点而主动将窗口设为键盘焦点窗口或请求激活。应用位于前台时，若输入被过滤掉（交给 AppKit 或系统处理），会向 stderr 输出 `[host] input dropped: ...`，每秒最多一次。执行 `createWindow` 期间，引擎的窗口适配器还没有窗口句柄，因此创建完成后会再次发送窗口当前的焦点状态（`BF2Window_native.cpp`）。宿主在第一帧处理消息时报告与之对应的指针位置。
- **启动与激活。** [CHOSEN] 游戏在启动时、引擎开始运行前请求成为活动应用，由宿主自行运行事件循环等待 AppKit 回应，最多等一秒。若以全屏启动，则在 `createWindow` 内进入独立空间，并等待切换完成，最多三秒。macOS 14 及以上若启动时未激活，窗口显示时会再次发出协作式激活请求，随后只要窗口可见就每秒重试一次，最多五秒。macOS 11–13 只保留启动时的一次请求。请求顺序、权限提示后或等待超时后的延迟激活、进入空间被拒后的重试，以及游戏自行重启时的交接，见 [macos-port.md](macos-port.md#native-full-screen) 中的“The start”及之后各项。修订后的请求只经过编译及无界面检查，没有打开窗口。`macos_host_test` 仅编译，macOS 11–13 仅模拟。
- **光标。** `showCursor` 复现 Win32 `ShowCursor` 的显示计数器（计数 >= 0 时可见）。`setCursorHiddenInView` 相当于在客户区执行 `SetCursor(0)`。相对鼠标模式（独占获取 DirectInput 鼠标）隐藏光标并将其停在视图中心，再解除光标与鼠标的关联（`CGAssociateMouseAndMouseCursorPosition(false)`），此时仍会收到位移增量。三种机制在同一处合并处理，只在应用活动时生效，因此失去焦点后总会归还光标。解除关联后光标不再移动，无需另设限制矩形。
- **剪贴板。** `NSPasteboard` 文本与 Windows-1252 字节序列双向转换，对应西文 Windows 的 `CF_TEXT`。无法表示的字符采用有损替换。
- **显示模式。** `displayModes()` 按像素尺寸和刷新率列出主显示器的模式，去重并排序。`desktopMode()` 返回当前模式。内置屏幕报告 0 Hz。这些信息留供后续 `IVideoOptions` 使用，目前不会切换模式。
- **桌面状态。** Win32 在游戏前后保存和恢复辅助功能快捷键、鼠标轨迹及屏保标志。macOS 没有前两项的对应设置。屏保开关改为在游戏运行期间持有阻止显示器休眠的电源断言。
- **时钟。** 事件时间和 `tickCountMs()` 使用系统启动以来的毫秒数，像 `GetTickCount` 一样截断至 32 位。因此设备比较这两个时间的方式与 DX8 设备比较 `dwTimeStamp` 和 `GetTickCount()` 完全一致。

<a id="window-and-message-pump-engine-side"></a>

### 窗口与消息泵（引擎侧）

`BF2Window.h` 保留原声明、虚函数顺序及成员。macOS 下它包含 `HostWindowTypes.h`，在 `dice::hfe` 内定义 `HWND`（指向内容 `NSView` 的不透明指针）、`UINT`、`WPARAM`、`LPARAM`、`LRESULT` 和 Win32 消息 ID，不向全局作用域引入定义。`BF2Window_native.cpp` 用与 Win32 实现相对应的宿主调用实现每个方法。监听器把宿主事件转换为引擎检查的 Win32 消息，送入 `Window::wndProc`。后者保留 Win32 状态规则（焦点标志、`WM_SIZE` 尺寸、全屏时的 `WM_ACTIVATEAPP` 事件和游戏内通过 `WM_SETCURSOR` 隐藏光标），并调用所有已注册的处理器。

| Cocoa 事件来源 | 消息 |
| --- | --- |
| 应用激活状态变化 | `WM_ACTIVATEAPP` |
| 窗口取得或失去键盘焦点 | `WM_ACTIVATE`（`WA_ACTIVE`/`WA_INACTIVE`）、`WM_SETFOCUS`/`WM_KILLFOCUS` |
| 创建窗口、改变大小、最小化或还原 | `WM_SIZE`，携带后备缓冲区尺寸 |
| 关闭按钮、Cmd-Q、从程序坞退出 | `WM_CLOSE`、`WM_DESTROY`（设置退出标志） |
| 按键按下或抬起 | `WM_KEYDOWN`/`WM_KEYUP`。按住 Option（Alt）或操作 F10 时为 `WM_SYSKEY*`。`wParam` 存放美式布局虚拟键，`lParam` 的第 16–24 位存放扫描码。 |
| 字符 | 每个 Windows-1252 字符发送一次 `WM_CHAR`。退格键为 8（macOS 报告 0x7F），数字键盘 Enter 为 13。[CHOSEN] Command+字母以对应的控制字符发送。 |
| 鼠标在视图上移动 | 先发送 `WM_SETCURSOR`，再发送带客户区坐标的 `WM_MOUSEMOVE` |
| 按钮 0/1/2 | `WM_LBUTTON*`（双击中的第二次点击为 `WM_LBUTTONDBLCLK`）、`WM_RBUTTON*`、`WM_MBUTTON*` |
| 滚轮 | `WM_MOUSEWHEEL` |

捕获鼠标期间（宿主拥有焦点且处于相对模式，对应游戏内独占获取的 DirectInput 鼠标）不发送鼠标消息，因为 Win32 此时也不生成鼠标消息（c-input-review，第 1 项发现）。

`BF2.cpp` 新增下列 `__APPLE__ && !DEDICATED` 分支。

- `handleInGameWinMessages` 调用 `ClientHost::pumpEvents()`。收到退出请求时，与 Win32 的 `WM_QUIT` 分支一样，恢复桌面状态并调用 `exit(0)`，不执行引擎关闭流程。之后的焦点逻辑保持原样，包括 `IInputManager::setHasFocus(window->getHasFocus(), mask)` 及失焦静音。
- `bf2MessageHandler` 沿用 Win32 处理器的分支，包括菜单鼠标回调、将 `DEL` 作为 127 处理、将 `WM_CHAR` 写入控制台和菜单环形缓冲区，以及 Esc、Ctrl-C/V/X。`GetAsyncKeyState(VK_CONTROL)` 读取 Control 或 Command，`VK_MENU` 读取 Option。macOS 没有受支持的对应机制，因此省略了激活时和游戏中按键时通过 `SendInput` 关闭 Caps Lock 的操作。
- `main` 先拼接 POSIX argv，再进入 Win32 客户端入口链（`bf2Main`/`bf2WinMain`）。顺序为初始化应用、设置显示器休眠断言、`BF2::init`、性能分析标志、`+demo`、`handleInGameWinMessages`/`mainLoop` 循环、移除处理器、`delete bf2`、处理 FPU 状态、恢复环境。Linux 和全部专用服务器映像保留原有 ELF `main`。

<a id="input-devices"></a>

### 输入设备

`NativeInputDeviceManager` 逐行对应 `DX8InputDeviceManager`，包括 `init` 失败时设备泄漏、忽略重复插入等行为。各设备沿用 DX8 设备的接口和采样实现，只更换事件来源。具体差异如下。

| 行为 | DX8 | macOS |
| --- | --- | --- |
| 更新协议 | `update(dt <= 0)` 读取 DirectInput 缓冲区（`GetDeviceData`）。`update(dt > 0)` 消费早于“首事件时间 + dt”（键盘）或“上次轮询时间 + dt”（鼠标）的事件。`InputManager::update` 先用 -1 轮询，再执行多轮 `tick`，最后一轮传入 10。 | 相同。宿主在两次轮询之间缓冲事件。轮询时将其移到相同的队列中，由 DX8 代码消费。 |
| 缓冲区大小与溢出 | 键盘 100 个事件，鼠标 128 个，溢出时清空状态 | 容量相同。溢出时设置标志，下次轮询时按 `DI_BUFFEROVERFLOW` 处理。 |
| 输入丢失 | `DIERR_INPUTLOST` 清空状态，应用不在前台时重新获取失败 | 失焦时设置输入丢失标志，下次轮询时产生相同效果。仅在有焦点时才能重新获取。 |
| 获取设备 | `activate` 尝试获取设备（仅前台），即使失败也返回 true | `activate` 只在有焦点时将设备设为活动，并返回 true。`BF2::handleInGameWinMessages` 每帧都调用它，因此焦点恢复时设备也恢复。 |
| 键盘数据 | 偏移为扫描码，`0x80` 表示按下 | 将 `kVK_` 键码映射到 `DIK_`（见下表），`0x80` 表示按下。DirectInput 只报告状态变化，因此丢弃自动重复事件。 |
| 修饰键 | 左右各有独立扫描码 | 根据 `flagsChanged` 的设备相关左右标志位判定按下与释放。Command 映射到 `DIK_LWIN`/`DIK_RWIN`，Option 映射到 `DIK_LMENU`/`DIK_RMENU`（Alt）。fn 没有键码。 |
| Caps Lock | 按下与释放 | macOS 只报告锁定状态切换。每次切换作为一次按下发送，下一次消息泵再发送释放，使二者落在不同采样中。 |
| `getKeyName` | `DIPROP_KEYNAME`（本地化） | 可打印键使用当前布局在该键位对应的字符（`UCKeyTranslate`），转为大写，因此在 AZERTY 上 Q 键位与 Windows 一样显示为“A”。其他键使用 `GetKeyNameText` 风格的英文名，Command 和 Option 使用 Mac 名称。 |
| 鼠标格式 | `c_dfDIMouse2` 包含 X、Y、Z（滚轮）和八个按钮 | 偏移相同。`getNumButtons` 为 8，`getNumAxes` 为 3（[CHOSEN]，macOS 不报告按钮数）。 |
| 鼠标移动 | 设备原始计数 | 有 `GCMouse` 时，累加所有鼠标经 `mouseMovedHandler` 提供的未加速位移，Y 取反以向下为正（c-raw-mouse）。没有时（例如只有触控板的 Mac），回退到 `NSEvent` 的 `deltaX`/`deltaY`，每点计一次，包含系统指针加速。两者都将小数部分累积到下次报告。 |
| 鼠标按钮 | DirectInput 按左、右、中、附加按钮排序 | `NSEvent.buttonNumber` 的顺序相同。 |
| 滚轮 | 每向远离用户的方向滚动一格记 +120 | 按行滚动的滚轮取 `deltaY` × 120，触控板每点取 `scrollingDeltaY` × 12（10 点一格）。撤销自然滚动的反向处理（`isDirectionInvertedFromDevice`），确保符号与设备方向一致。仅报告完整格数（120 的整数倍），余量累积，手势开始时重置。丢弃惯性阶段事件（macos-c-input-review.md，第 2 项发现）。 |
| 轴缩放 | `MouseDevice` 乘以当前控制映射的轴比例（`peakXYAxis` 中还乘以灵敏度） | 代码相同。 |
| 独占鼠标 | 获取期间隐藏并固定光标 | 独占获取期间使用宿主相对模式。非独占时不干预光标。 |
| 控制器 | `DIJOYSTATE2`，轴值为 -1000..1000 × 0.001 × 缩放系数，含按钮和 POV 方向帽。POV 四个正方向也作为按钮。 | 扩展手柄按 DirectInput 下 Xbox 控制器的方式呈现。X/Y 为左摇杆（Y 向下），Z = 左扳机 - 右扳机，Rx/Ry 为右摇杆（Y 向下）。按钮 0–9 依次为 A、B、X、Y、LB、RB、View、Menu、LS、RS。方向键提供一个 POV（含对角方向），四个正方向对应按钮 10–13。先将数值舍入到 DirectInput 的取值范围，再按 DX8 缩放。 |
| 发现控制器 | 在 `initDevices` 时枚举一次 | 在 `initDevices` 时读取 `GCController.controllers`。拔出设备后停止更新，运行中插入的设备不会被发现（与 DX8 一致）。 |
| Falcon | Novint HFX | 不打开。`getInputDevice(IDFFalcon)` 返回空指针，`BF2FrameInterpolator` 已能处理。 |

<a id="keyboard-layouts"></a>

### 键盘布局

`kVK_` 键码对应物理位置，因此所有布局使用同一张表，只有 Apple 在 ISO 键盘上交换的两个键例外。ISO 键盘中，1 左侧的键报告 `kVK_ISO_Section`（0x0A），左 Shift 旁边的键报告 `kVK_ANSI_Grave`（0x32）。宿主按每个按键事件自带的键盘类型判断（将 `kCGKeyboardEventKeyboardType` 传入 `KBGetLayoutType`），不使用只反映上一次事件来源键盘的 `LMGetKbdType`。JIS 键映射到对应的 DirectInput 日文键。

<a id="dik-mapping-table"></a>

### DIK 映射表

Mac 键名按 ANSI 键帽标识列出。DIK 值即 `IO/Input/Input.h` 中的 `IDKey_` 值。
[CHOSEN] 选定的映射包括以下几项。F13/F14/F15 的位置分别对应 PC 键盘上的 PrintScreen/ScrollLock/Pause，按位置映射（BF2 将截图绑定到 PrintScreen）。Help（Apple 扩展键盘上的 Insert 位置）映射到 Insert，数字键盘 Clear（NumLock 位置）映射到 NumLock，PowerBook Enter（0x34）映射到数字键盘 Enter。JIS Eisu 映射到 NoConvert，Kana 映射到 Kana，JIS 下划线键映射到 `DIK_ABNT_C1`（115），`Input.h` 没有对应枚举值。F16–F20 和 fn 没有 DirectInput 键码。

| kVK | Mac 键 | DIK | `IDKey_` 名称 | 显示名称 |
|---|---|---|---|---|
| 0x00 | A | 30 (0x1E) | A | A |
| 0x01 | S | 31 (0x1F) | S | S |
| 0x02 | D | 32 (0x20) | D | D |
| 0x03 | F | 33 (0x21) | F | F |
| 0x04 | H | 35 (0x23) | H | H |
| 0x05 | G | 34 (0x22) | G | G |
| 0x06 | Z | 44 (0x2C) | Z | Z |
| 0x07 | X | 45 (0x2D) | X | X |
| 0x08 | C | 46 (0x2E) | C | C |
| 0x09 | V | 47 (0x2F) | V | V |
| 0x0A | 仅 ISO，1 左侧的键（§ / ^） | ISO 为 41（若在 ANSI 上报告则为 86） | Grave | `` ` `` |
| 0x0B | B | 48 (0x30) | B | B |
| 0x0C | Q | 16 (0x10) | Q | Q |
| 0x0D | W | 17 (0x11) | W | W |
| 0x0E | E | 18 (0x12) | E | E |
| 0x0F | R | 19 (0x13) | R | R |
| 0x10 | Y | 21 (0x15) | Y | Y |
| 0x11 | T | 20 (0x14) | T | T |
| 0x12 | 1 | 2 (0x02) | 1 | 1 |
| 0x13 | 2 | 3 (0x03) | 2 | 2 |
| 0x14 | 3 | 4 (0x04) | 3 | 3 |
| 0x15 | 4 | 5 (0x05) | 4 | 4 |
| 0x16 | 6 | 7 (0x07) | 6 | 6 |
| 0x17 | 5 | 6 (0x06) | 5 | 5 |
| 0x18 | = | 13 (0x0D) | Equals | = |
| 0x19 | 9 | 10 (0x0A) | 9 | 9 |
| 0x1A | 7 | 8 (0x08) | 7 | 7 |
| 0x1B | - | 12 (0x0C) | Minus | - |
| 0x1C | 8 | 9 (0x09) | 8 | 8 |
| 0x1D | 0 | 11 (0x0B) | 0 | 0 |
| 0x1E | ] | 27 (0x1B) | RightBracket | ] |
| 0x1F | O | 24 (0x18) | O | O |
| 0x20 | U | 22 (0x16) | U | U |
| 0x21 | [ | 26 (0x1A) | LeftBracket | [ |
| 0x22 | I | 23 (0x17) | I | I |
| 0x23 | P | 25 (0x19) | P | P |
| 0x24 | Return | 28 (0x1C) | Enter | Enter |
| 0x25 | L | 38 (0x26) | L | L |
| 0x26 | J | 36 (0x24) | J | J |
| 0x27 | ' | 40 (0x28) | Apostrophe | ' |
| 0x28 | K | 37 (0x25) | K | K |
| 0x29 | ; | 39 (0x27) | Semicolon | ; |
| 0x2A | \ | 43 (0x2B) | Backslash | \ |
| 0x2B | , | 51 (0x33) | Comma | , |
| 0x2C | / | 53 (0x35) | Slash | / |
| 0x2D | N | 49 (0x31) | N | N |
| 0x2E | M | 50 (0x32) | M | M |
| 0x2F | . | 52 (0x34) | Period | . |
| 0x30 | Tab | 15 (0x0F) | Tab | Tab |
| 0x31 | Space | 57 (0x39) | Space | Space |
| 0x32 | ANSI/JIS 为 1 左侧的 `` ` ``，ISO 为左 Shift 旁的键（< >） | ANSI/JIS 为 41，ISO 为 86 | Grave / OEM_102 | 由布局决定（德国或瑞士 ISO 布局为 `<`） |
| 0x33 | Delete | 14 (0x0E) | Backspace | Backspace |
| 0x34 | PB Enter | 156 (0x9C) | NumpadEnter | Num Enter |
| 0x35 | Escape | 1 (0x01) | Escape | Esc |
| 0x36 | RCommand | 220 (0xDC) | RightWin | Right Command |
| 0x37 | Command | 219 (0xDB) | LeftWin | Command |
| 0x38 | Shift | 42 (0x2A) | LeftShift | Shift |
| 0x39 | CapsLock | 58 (0x3A) | Capital | Caps Lock |
| 0x3A | Option | 56 (0x38) | LeftAlt | Option |
| 0x3B | Control | 29 (0x1D) | LeftCtrl | Ctrl |
| 0x3C | RShift | 54 (0x36) | RightShift | Right Shift |
| 0x3D | ROption | 184 (0xB8) | RightAlt | Right Option |
| 0x3E | RControl | 157 (0x9D) | RightCtrl | Right Ctrl |
| 0x3F | fn | — | — | — |
| 0x40 | F17 | — | — | — |
| 0x41 | Num . | 83 (0x53) | Decimal | Num Del |
| 0x42 | （未使用） | — | — | — |
| 0x44 | （未使用） | — | — | — |
| 0x45 | Num + | 78 (0x4E) | Add | Num + |
| 0x46 | （未使用） | — | — | — |
| 0x47 | Clear | 69 (0x45) | Numlock | Clear |
| 0x48 | VolUp | 176 (0xB0) | VolumeUp | Volume Up |
| 0x49 | VolDown | 174 (0xAE) | VolumeDown | Volume Down |
| 0x4A | Mute | 160 (0xA0) | Mute | Mute |
| 0x4B | Num / | 181 (0xB5) | Divide | Num / |
| 0x4C | Num Enter | 156 (0x9C) | NumpadEnter | Num Enter |
| 0x4D | （未使用） | — | — | — |
| 0x4E | Num - | 74 (0x4A) | Subtract | Num - |
| 0x4F | F18 | — | — | — |
| 0x50 | F19 | — | — | — |
| 0x51 | Num = | 141 (0x8D) | NumpadEquals | Num = |
| 0x52 | Num 0 | 82 (0x52) | Numpad0 | Num 0 |
| 0x53 | Num 1 | 79 (0x4F) | Numpad1 | Num 1 |
| 0x54 | Num 2 | 80 (0x50) | Numpad2 | Num 2 |
| 0x55 | Num 3 | 81 (0x51) | Numpad3 | Num 3 |
| 0x56 | Num 4 | 75 (0x4B) | Numpad4 | Num 4 |
| 0x57 | Num 5 | 76 (0x4C) | Numpad5 | Num 5 |
| 0x58 | Num 6 | 77 (0x4D) | Numpad6 | Num 6 |
| 0x59 | Num 7 | 71 (0x47) | Numpad7 | Num 7 |
| 0x5A | F20 | — | — | — |
| 0x5B | Num 8 | 72 (0x48) | Numpad8 | Num 8 |
| 0x5C | Num 9 | 73 (0x49) | Numpad9 | Num 9 |
| 0x5D | JIS Yen | 125 (0x7D) | Yen | Yen |
| 0x5E | JIS _ | 115 (0x73) | （无对应枚举值） | Ro |
| 0x5F | JIS Num , | 179 (0xB3) | NumpadComma | Num , |
| 0x60 | F5 | 63 (0x3F) | F5 | F5 |
| 0x61 | F6 | 64 (0x40) | F6 | F6 |
| 0x62 | F7 | 65 (0x41) | F7 | F7 |
| 0x63 | F3 | 61 (0x3D) | F3 | F3 |
| 0x64 | F8 | 66 (0x42) | F8 | F8 |
| 0x65 | F9 | 67 (0x43) | F9 | F9 |
| 0x66 | JIS Eisu | 123 (0x7B) | NoConvert | Eisu |
| 0x67 | F11 | 87 (0x57) | F11 | F11 |
| 0x68 | JIS Kana | 112 (0x70) | Kana | Kana |
| 0x69 | F13 | 183 (0xB7) | PrintScreen | Prnt Scrn |
| 0x6A | F16 | — | — | — |
| 0x6B | F14 | 70 (0x46) | ScrollLock | Scroll Lock |
| 0x6C | （未使用） | — | — | — |
| 0x6D | F10 | 68 (0x44) | F10 | F10 |
| 0x6E | Menu | 221 (0xDD) | AppMenu | Menu |
| 0x6F | F12 | 88 (0x58) | F12 | F12 |
| 0x70 | （未使用） | — | — | — |
| 0x71 | F15 | 197 (0xC5) | Pause | Pause |
| 0x72 | Help | 210 (0xD2) | Insert | Insert |
| 0x73 | Home | 199 (0xC7) | Home | Home |
| 0x74 | PageUp | 201 (0xC9) | PageUp | Page Up |
| 0x75 | FwdDel | 211 (0xD3) | Delete | Delete |
| 0x76 | F4 | 62 (0x3E) | F4 | F4 |
| 0x77 | End | 207 (0xCF) | End | End |
| 0x78 | F2 | 60 (0x3C) | F2 | F2 |
| 0x79 | PageDown | 209 (0xD1) | PageDown | Page Down |
| 0x7A | F1 | 59 (0x3B) | F1 | F1 |
| 0x7B | Left | 203 (0xCB) | ArrowLeft | Left |
| 0x7C | Right | 205 (0xCD) | ArrowRight | Right |
| 0x7D | Down | 208 (0xD0) | ArrowDown | Down |
| 0x7E | Up | 200 (0xC8) | ArrowUp | Up |
| 0x7F | （未使用） | — | — | — |

<a id="integration-for-s20-client-target"></a>

## 接入 S2.0（客户端目标）

步骤 1 到 3 已完成（S2.7 工作包的接入工作，分支 `mac/s2-7-vc71`）。步骤 5 中的客户端翻译单元已在 `mac/s2-58-platform` 完成（S2.5/S2.8 工作包）。`RendDX9/VideoOptions.cpp` 和 `RendDX9/BF2Render.cpp` 两项留待渲染器阶段（第 3 阶段）。`FalconDevice.cpp` 已归档（`Code/Archive/NovintFalcon`）。

1. **源码。** 引擎的递归文件匹配已能找到新增的 `.cpp` 文件（`Mac*.cpp`、`MacKeyMap.cpp`、`BF2Window_native.cpp`）。在 macOS 客户端之外，这些文件编译为空目标文件。将两个 Objective-C++ 文件显式加入 macOS 客户端目标，并用 ARC 编译。
   ```cmake
   target_sources(bf2_client PRIVATE
       "${BF2_ROOT}/Platform/macOS/CocoaHost.mm"
       "${BF2_ROOT}/Platform/macOS/MacGamepad.mm")
   set_source_files_properties(
       "${BF2_ROOT}/Platform/macOS/CocoaHost.mm" "${BF2_ROOT}/Platform/macOS/MacGamepad.mm"
       PROPERTIES COMPILE_OPTIONS "-fobjc-arc")
   target_link_libraries(bf2_client PRIVATE
       "-framework AppKit" "-framework QuartzCore" "-framework Metal"
       "-framework GameController" "-framework Carbon" "-framework IOKit")
   ```
   项目必须启用 `OBJCXX` 语言。`.mm` 文件不需要引擎编译标志，但允许强制包含 `BuildConfig.h`/`PlatformCompat.h`。
2. **在 macOS 上排除 DirectInput 翻译单元。** 包括 `IO/Input/DX8InputDeviceManager.cpp`、`KeyboardDevice.cpp`、`MouseDevice.cpp`、`GameControllerDevice.cpp`、`FalconDevice.cpp`。此平台的 `BF2Window.cpp` 本来就是空的。
3. **注册管理器。** 在 `Core/ModuleRegistry.cpp` 的 `InputDX8Module::getClassList` 中沿用原 CID 和名称，以便 `BF2EngineSetup` 中的 `setSingletonClass("InputDeviceManager", CID_DX8InputDeviceManager)` 及其他所有调用方保持不变。
   ```cpp
   #if defined(__APPLE__)
       out.push_back(ClassRegInfo{CID_DX8InputDeviceManager, "dice.hfe.io.InputDeviceManager.DX8",
                                  &NativeInputDeviceManager::create});   // [CHOSEN, not recovered]
   #else
       out.push_back(ClassRegInfo{CID_DX8InputDeviceManager, "dice.hfe.io.InputDeviceManager.DX8",
                                  &DX8InputDeviceManager::create});
   #endif
   ```
   在引入 DX8 头文件的语句旁增加 `#include "../IO/Input/NativeInputDeviceManager.h"`。
4. **入口。** 无需改动。`__APPLE__ && !DEDICATED` 会选择 `BF2.cpp` 中 macOS 客户端的 `main`。
5. **客户端翻译单元中其余的 Win32 调用。** 下表列出对应的宿主接口（均通过 `ClientHost::instance()`）。

   | 调用位置 | Win32 | macOS |
   | --- | --- | --- |
   | `BF2Engine.cpp` 主循环 | `ShowCursor(FALSE/TRUE)` | `showCursor(false/true)`（计数器语义相同） |
   | `BF2Engine::browseModHomepage` | `ShowWindow(SW_MINIMIZE)`、`ShellExecuteA("open", url)` | `minimize()`、`openURL(url)`（成功时返回 true） |
   | `BF2Engine::restartBF2`、`activateMod` | `GetModuleFileNameA`、`ShellExecuteA(exe, args)` | `_NSGetExecutablePath` + `posix_spawn`，不由宿主提供。[CHOSEN, not recovered] 前台实例在最后一帧后最多等待新常规应用 2 秒，再移交激活状态（见“启动与激活”）。后台和强制焦点实例不做交接。 |
   | `MainMenuLogic.cpp`、`BetweenRoundsLogic.cpp` | `ShowCursor`、`SetCursor(host->getCursor(i))`、`SetCursor(0)` | `showCursor`、`setCursorShape(HostCursorArrow/Busy)`、`setCursorHiddenInView(true)` |
   | `MainMenuLogic::handleClipboardShortcut` | `GetAsyncKeyState`、`OpenClipboard`/`GetClipboardData`/`SetClipboardData(CF_TEXT)` | `modifierFlags()`（Control 或 Command 视为 Ctrl，Option 视为 Alt）、`getClipboardText`/`setClipboardText` |
   | `BetweenRoundsLogic.cpp menuScanCodeToChar` | `ToAsciiEx(MapVirtualKeyEx(scan))` | `ClientHost::keyCharacter(dik, modifierFlags())`，由 Cocoa 后端自行转换布局 |
   | `SwiffHost.cpp` | `UpdateWindow(hwnd)` | 无需操作（返回 true） |
   | `Game/Main/BF2Render.cpp` | 将 `GetCurrentProcessId`、`getHwnd()` 写入显示模式数据结构 | `getpid()`。`getHwnd()` 为 `ClientHost::rendererWindowHandle()` 提供的内容视图 `NSView*`，Metal 从中取图层。 |
   | `RendDX9/VideoOptions.cpp` | 调用 `SetWindowPos` 并计入窗口边框尺寸 | `BF2Window::resizeClient` / `ClientHost::resizeClient`（使用客户区大小，不计边框） |
   | `RendDX9/BF2Render.cpp enumDevModes` | `EnumDisplaySettingsA` | `displayModes()`（全部为每像素 32 位） |
   | `IO/Input/FalconDevice.cpp` | `GetForegroundWindow` | macOS 不构建 |

<a id="test-app"></a>

## 测试应用

`Code/Tests/macos_host`（`[TEMP]`、`[RETIRE-WHEN: macos-client-window]`）将正式宿主和设备与控制映射夹具链接。夹具仅回答鼠标设备所需的查询（轴比例 1、灵敏度 1、不反转）。应用通过宿主打开窗口，执行引擎的更新协议，向自己的队列投递合成事件（绝不在全系统投递），记录 DIK 键码、鼠标各轴及按钮，最后通过程序按下关闭按钮结束。

测试检查 `initApplication` 是否完成 AppKit 启动并设置常规激活策略。窗口模式下执行 `createWindow` 后，若应用已激活，则游戏窗口必须是键盘焦点窗口且 `hasFocus()` 为真。指定 `--fullscreen-start` 后，创建窗口时就请求全屏，输出耗时毫秒数、全屏样式位及焦点状态。若应用已激活但尚未进入其独立空间，测试失败。这些检查和更新后的宿主**仅完成编译，未在屏幕上运行**，因为该程序会打开窗口。
`Code/Tests/macos_input` 则在完全无界面的环境中检查焦点是否跟随 AppKit、丢弃输入的计数和限频机制，以及全屏请求被拒后的重试规则。它不能验证可见的启动过程或重启时的交接。

```sh
cd Code/Tests/macos_host
cmake --preset macos-host-test && cmake --build --preset macos-host-test
../../../out/build/macos-host-test/macos_host_test --seconds 3 [--simulate-focus] [--exclusive] [--fullscreen-cycle] [--fullscreen-start] [--no-synthetic]
```

`--simulate-focus` 通过测试专用的宿主方法报告焦点。此方法只在定义了 `OPENBF2_HOST_TEST_SEAMS` 时存在，且只有本项目定义它。应用无法激活时需要该选项。验证期间 Mac 会话停在登录窗口（`loginwindow` 位于最前），此时任何应用都无法激活。不加该选项时，宿主按预期不分发任何输入，应用记录窗口从未取得焦点。

以下是在 macOS 15.7.7、Intel 处理器、ISO 键盘（类型 83）、无控制器的环境中每次运行 2–3 秒的结果。

```
[display] desktop 2880x1800@0, 10 modes, keyboard type 83 ISO=1, gamepads=0
[window] created view=0x7fd4bb320a60 layer=CAMetalLayer drawable=800x600
[input] initDevices all=0 opened mask=0x3
[keyboard] DIK  17 (0x11) W            down / up
[keyboard] DIK  42 (0x2A) Shift        down / up
[keyboard] DIK  86 (0x56) <            down / up        (kVK 0x32 on an ISO keyboard)
[keyboard] DIK  28 (0x1C) Enter        down / up
[keyboard] DIK  58 (0x3A) Caps Lock    down / up        (lock on, then lock off)
[mouse] axes x=37 y=11 wheel=0
[mouse] button 0 down / up
[mouse] axes x=0 y=0 wheel=240                           (two notches away from the user)
[window] fullscreen=1 drawable=800x600 ... fullscreen=0 drawable=800x600
[window] close requested
[test] quit requested=1
```

`initDevices` 返回 false，掩码为 0x3，因为请求的控制器不存在，与 DX8 报告一致。独占运行（`--exclusive`）时光标进入相对模式，日志相同。
尚未验证真人按键和鼠标移动、已连接的控制器、剪贴板、`openURL`、Retina 缩放、多显示器及所有引擎侧代码（`BF2Window_native.cpp` 和 `BF2.cpp` 分支）。这些代码可以编译，但要等 S2.0 链接成功后才能一并链接。

还在独立构建目录中通过 `macos-x64` 完整构建并链接了专用服务器 `bf2`，并在 `DEDICATED=0` 与 `=1` 下对每个改动的引擎翻译单元执行了 `-fsyntax-only` 检查。这台 Mac 上没有运行 MSVC 或 Linux 构建。共享文件的所有改动都位于 `__APPLE__` 或 `_WIN32` 分支内，Win32 和 Linux 对应的源码路径保持原样。

<a id="open-items"></a>

## 待处理事项

- **原始鼠标位移。** 已用 `GCMouse` 实现（c-raw-mouse，`Platform/macOS/MacRawMouse.h`），触控板回退路径仍包含指针加速。尚需与原版客户端对比操作手感。
- **Retina。** 后备缓冲区以 1 倍分辨率渲染。改用 2 倍会改变引擎及菜单所假定的窗口大小与后备缓冲区大小之间的关系。
- **全屏缩放。** 将游戏分辨率拉伸到整个屏幕，尚未实现保持宽高比并留黑边的显示方式，以及相应的鼠标坐标映射。不切换显示模式。
- **忙碌光标。** AppKit 没有公开的忙碌光标，`HostCursorBusy` 显示箭头。
- **Caps Lock。** Win32 客户端会在游戏中和激活时关闭 Caps Lock。macOS 没有受支持的对应操作，因此保留用户设置的锁定状态。
- **文本输入。** `WM_CHAR` 来自 `NSEvent.characters`。死键按 macOS 的方式组合字符，但不支持输入法（IME），也会丢弃 Windows-1252 之外的字符。`keyCharacter` 接收 Shift 和 Caps Lock（由 `menuScanCodeToChar` 传入），此处不处理 Option 和死键。
- **控制器短按。** 控制器通过轮询读取，DX8 还会合并两次轮询间缓冲的按键事件。短于一帧的按压可能漏掉。暂不处理控制器热插拔。
- **笔记本功能键。** 只有 macOS 将 F1–F12 作为功能键发送时，游戏才能收到它们（按住 fn，或启用“将 F1、F2 等键用作标准功能键”设置）。
- **Command 键。** Command 报告为 `DIK_LWIN`/`DIK_RWIN`，在菜单剪贴板快捷键中充当 Ctrl。Command 组合键也会传给应用菜单（Cmd-Q 退出，Cmd-H 隐藏）。
- **S2.0 接入**（见上文）。除两个渲染器调用点外均已完成。`CocoaHost` 新增 `cursorHandle`/`setCursor`（与 Win32 的 `HCURSOR`/`SetCursor` 同语义），供 `SwiffHost::getCursor` 及菜单逻辑使用。
