<a id="c-input-script-scripted-input-for-unattended-client-runs-join-spawn-bots"></a>

# c-input-script 无人值守客户端的脚本输入（加入、出生与机器人）

[CHOSEN, not recovered] `mac/c-input-script` 分支上的测试工具（基于 `mac-metal` 481c5fe）。所有改动都限定在 macOS 分支或默认关闭的 `[TEMP]` 开关下。MSVC x86 路径保持不变。环境为 Intel i7-8569U、macOS 15.7 和 Apple clang 17。

<a id="result"></a>

## 结果

现在，回环测试工具无需人工操作键盘，即可驱动 macOS 客户端从地图加载完成界面进入游戏并生成士兵。

`MAP LOADED ... PRESS ESCAPE` → Escape → 出生界面 → 装备包 0 → 出生点（点击地图）→ DONE → 已出生（游戏内 HUD、小地图、弹药计数器可见，移动鼠标可转动视角）。

```sh
tools/macos/loopback/loopback.py --build <tag> --client-seconds 130 --input-script join-and-spawn [--ai --bots 16 --ai-trace]
```

客户端自行托管的单人模式请使用 `--no-server --input-script sp-start`。仅使用 `--no-join` 仍会让专用服务器占用单人模式宿主需要的端口。见[运行单人模式](#single-player-runs)。

世界渲染遍次已可在不设开关的情况下绘制（`BF2_METAL_IGNORE_FOG` 已移除，`BF2_METAL_SKIP_REFUSED_DRAWS=1` 仍作为默认关闭的调试选项保留）。

<a id="harness-overview"></a>

## 测试工具概览

`tools/macos/loopback/loopback.py`（用 `/usr/bin/python3` 运行，选项见 `--help`）在同一台机器上启动沙箱中的专用服务器和 macOS 客户端，并让客户端加入服务器。

- 若 UDP 16890 或 29911 被占用，工具拒绝启动。绝不绑定或探测 16567。全机共用一把锁，确保串行运行，排队属于正常现象。
- 通过 `cp -Rc` 从只读安装目录将游戏内容克隆到 `out/loopback/run-*/server-root` 和 `client-root`。服务器使用离线设置（`serverPort 16890`、`internet 0`、`gameSpyPort 29911`，禁用 VoIP、排名、解锁和录像）。
- 服务器在 `expect`（`server.tcl`）及 `sandbox-exec -f server.sb` 下运行，客户端在 `sandbox-exec -f client.sb` 下运行，配有 `HOME=<run>/client-home`、全新档案和占位的 `Registry.con`。日志为 `client.log`、`client.result`、`server.pty.log`。复制崩溃报告时也会保留栈顶帧。`--lldb` 在同一沙箱内用 lldb 运行客户端。
- `client.sb` 只允许向 `localhost:16890` 发送数据，禁用局域网广播、GameSpy 和 DNS。

<a id="single-player-runs"></a>

## 运行单人模式

客户端托管的单人游戏无需专用服务器（`--no-server`，沙箱配置为 `singleplayer.sb`）。客户端在启动约 10 秒后点击 PLAY 时才绑定 127.0.0.1:16890，因此 `sp-run.sh` 在整个运行期间持有与 `loopback.py` 相同的全机锁，并等待端口空闲。由于运行程序传入 `+restart 1`，脚本会等待 `mods/bf2/Movies/menu.bik`。运行脚本时使用 `BF2_AI_SPAWN_ONLY=1`。

- `sp-instant.txt`、`sp-instant-play.txt` 从欢迎界面点击 PLAY SINGLEPLAYER（即时战斗）。
- `sp-menu-start.txt` 进入 SINGLEPLAYER 页面，选择 Strike At Karkand 和 VETERAN，再点 START（需要 `BF2_REUSE_HOME` 中已有离线账号）。
- `sp-leave-replay.txt` 离开当前游戏并开始第二局。
- `sp-start.txt` 从全新的离线档案出发，经单人游戏页面进入游戏并以突击兵身份出生。
- `sp-quit-after-map.txt`、`sp-quit-in-map.txt` 从全新档案进入 Dalian Plant，分别在 DISCONNECT 后从主菜单打开 QUIT 对话框，或直接从游戏内菜单打开。`sp-quit-check.sh BUILD_DIR` 以 4 倍抗锯齿运行这两个脚本。只有客户端以状态码 0 退出且未出现 RendDX9Init.cpp:738 的设备释放致命错误，检查才通过。通过游戏内退出操作会执行渲染器反初始化，而关闭窗口或使用应用菜单的 Quit 与 Win32 一样，都会在此之前通过 `exit(0)` 结束进程。

<a id="the-input-script-bf2_input_scriptfile"></a>

## 输入脚本（`BF2_INPUT_SCRIPT=<file>`）

脚本引擎位于 `Platform/InputScript.{h,cpp}`（与下文的 Win32 宿主共用，macOS 键表位于 `Platform/macOS/MacInputScript.mm`），接入 `ClientHost::Impl::pump`。宿主每处理一轮事件，脚本推进一次（主循环每帧一次，加载界面期间也运行）。
脚本动作生成与 NSEvent 处理器相同的 `HostKeyEvent`、`HostTextEvent`、`HostMouseMoveEvent`、`HostMouseButtonEvent`、`HostMouseWheelEvent` 和 `HostRawMouseEvent`，送到同一批监听器。其中窗口消息源（`BF2Window_native.cpp`）负责 Swiff 菜单、控制台和聊天所需的 `WM_KEYDOWN`、`WM_CHAR`、`WM_MOUSEMOVE` 等消息，输入设备（`NativeKeyboardDevice`、`NativeMouseDevice`）负责控制映射、HUD 指针和鼠标视角。
`captured` 沿用真实输入的判定规则（相对模式且拥有焦点），因此菜单与游戏内输入路径的分流与真实输入完全一致。连接 `GCMouse` 时，相对移动也像真实鼠标一样作为原始位移（`GCMouse`）发送。

Cocoa 脚本键表内部仍使用 kVK 键码，但后端分发共享事件前会转为 DIK。Cocoa 文本规范化与真实按键分发共用同一套处理逻辑，包括数字键盘 Enter、退格和 Command 快捷键。Linux 脚本键表直接使用 DIK。
脚本里的十六进制键码 `0xNN` 取决于后端。macOS 使用 kVK，Windows 和 Linux 使用 DIK。原生宿主重构不改变具名按键的含义。

仅在脚本运行期间，宿主会报告持续持有焦点，忽略真实的键盘、鼠标和 GCMouse 输入，不激活应用（不抢占用户焦点），也绝不隐藏、移动真实光标或解除其与鼠标的关联。未设置环境变量时，行为保持原样。

`BF2_INPUT_SCRIPT_REAL_FOCUS=1`（[TEMP]）保留脚本输入，取消强制焦点。应用与未使用脚本启动时一样，在创建窗口时请求激活。外部引发的焦点变化（如 `osascript -e 'tell application "Finder" to activate'`）通过 WM_ACTIVATEAPP / WM_ACTIVATE / WM_KILLFOCUS 传到引擎。这就是无人值守测试全屏切出的方法（`scripts/tabout.txt`）。
请求只能从发起运行的应用接管前台（见 [macos-s2-4.md](macos-s2-4.md#host) 的激活说明），因此必须在终端位于前台时启动。启用 `BF2_HOST_TRACE=1` 后，按 `[host] focus key=<0|1> active=<0|1> fullscreen=<0|1>` 格式记录每次状态切换。

| 命令 | 含义 |
| --- | --- |
| `wait-log TEXT` | 从上次匹配位置之后等待客户端日志出现 TEXT（读取 stdout 重定向到的文件或 `BF2_INPUT_SCRIPT_LOG`）。脚本自身的输出行永远不参与匹配。 |
| `wait-log-else S LABEL TEXT`, `label LABEL` | 与 `wait-log` 类似，但 S 秒后仍未匹配就向前跳到 `label LABEL`（c-options 中仅不加 `+restart 1` 时才播放片头影片）。 |
| `wait-frames N`, `wait-ms N` | 等待 N 轮事件泵或 N 毫秒。 |
| `timeout S` | 设置 wait-log 超时（默认 180 秒），超时后脚本停止并报告。 |
| `key NAME [holdms]`, `key-down NAME`, `key-up NAME` | 按物理位置指定按键，使用去掉前缀的 `IDKey_` 名称（`escape`、`enter`、`grave`、`a`、`f1`、`leftshift` 等）或 `0xNN`（kVK）。按下时携带当前布局下 NSEvent 应产生的字符。 |
| `type TEXT` | 按照当前键盘布局，依次发送产生各字符所需的按键（以及 Shift）。 |
| `console CMD` | 依次输入 Grave、`type CMD`、Enter、Grave，使用原版控制台。 |
| `move X Y`, `click X Y [button]` | 使用后备缓冲区像素表示绝对指针位置（菜单、Swiff）。 |
| `move-rel DX DY`, `button-down/up B`, `wheel N` | 相对移动（鼠标视角）、按键及滚轮格数。 |
| `pointer X Y`, `hud-click X Y [button]`, `pointer-scale K` | 操作游戏内 HUD 指针。先用大幅相对移动将指针归到左上角，再按 X/K、Y/K 个计数移动。使用原版 `Controls.con` 和 `hudManager.setPointerMouseSensitivity 40` 实测 K 为每个计数 1.2 个 HUD 像素。 |
| `capture LABEL` | 将下次呈现的帧写为 `present_<n>_<LABEL>.png`（需设置 `BF2_PRESENT_PNG`）。 |
| `log TEXT`, `quit`, `end` | 分别输出一行报告、请求退出（同关闭按钮）、停止脚本。 |

报告以 `[TEMP] [INPUT-SCRIPT] t=<s> frame=<n> ...` 格式写入 stderr。

<a id="win32-host-bf2exe-x86-and-x64"></a>

## Win32 宿主（BF2.exe，x86 和 x64）

[CHOSEN, not recovered] 重建的 Windows 客户端使用同一套引擎和脚本格式，无人在虚拟机内操作键鼠也能加入并游玩（虚拟机内部合成的鼠标输入无法传到游戏的 DirectInput 鼠标）。
`Platform/Windows/WinInputScript.{h,cpp}` 包含宿主和键表，键名映射为 `DIK_` 键码（扫描码），不使用 `kVK_` 键码。以下行为仅在设置 `BF2_INPUT_SCRIPT` 时生效。

* `BF2::handleInGameWinMessages` 每轮消息泵推进脚本一次，丢弃队列中的真实键盘和鼠标消息（`WM_KEYFIRST..WM_KEYLAST`、`WM_MOUSEFIRST..WM_MOUSELAST`、`WM_INPUT`）。
* 按键以 `WM_KEYDOWN`/`WM_KEYUP` 及按下时的 `WM_CHAR` 序列发送给游戏窗口过程（Escape 携带 27，Enter 携带 13）。绕过 `TranslateMessage`，避免真实键盘状态产生额外输入。字符通过 `ToUnicode` 按当前布局获得。
* 只有菜单（`menuLogic`）打开时，指针移动、按钮和滚轮才会在脚本指针位置生成 `WM_MOUSEMOVE`、`WM_xBUTTONDOWN/UP` 和 `WM_MOUSEWHEEL`。游戏内独占的 DirectInput 鼠标与真实鼠标一样不接收窗口消息。
* `KeyboardDevice::update` 和 `MouseDevice::update` 从脚本输入流取得设备缓冲数据（`DIDEVICEOBJECTDATA`，包含带 0x80/0 的 `DIK_` 偏移、`DIMOFS_X/Y/Z` 位移、`DIMOFS_BUTTONn`），跳过 `GetDeviceData`。即使 `Acquire` 失败，`activate` 也将设备视为已获取（窗口无需在前台）。获取时以空的输入流开始，与真实设备缓冲区一致。`Window::getHasFocus` 报告已获得焦点。
* `capture LABEL` 将游戏窗口客户区（优先复制屏幕，否则用 `PrintWindow`）写入 `BF2_PRESENT_PNG` 指定的目录，文件名为 `present_<pump>_<LABEL>.bmp`。
* `wait-log` 通过 `GetFinalPathNameByHandle` 找到 stdout（否则 stderr）的重定向文件并读取，或读取 `BF2_INPUT_SCRIPT_LOG`。

Boot Camp 虚拟机脚本为 `tools/windows/input-scripts/play-combat.txt`，由 join-and-spawn 扩展而来。Win32 日志没有 Meme 纹理跟踪，因此改用 `postLoad #1` 作为关卡加载标记。

<a id="dinput8dll-proxy-retail-bf2exe-or-the-rebuilt-client-without-the-built-in-host"></a>

### dinput8.dll 代理（原版 BF2.exe，或未内置宿主的重建客户端）

`tools/windows/dinput8proxy/`（[TEMP] 测试工具，`build.cmd x86|x64 OUTDIR`）构建 dinput8.dll，放在 BF2.exe 的**副本**旁。设置 `DI8PROXY_SCRIPT=<file>` 后，它会封装 IDirectInput8A 及系统鼠标和键盘。`GetDeviceData`/`GetDeviceState` 由脚本提供数据，没有焦点时也报告 `Acquire` 成功，按键和 `click X Y` 投递到游戏窗口。脚本沿用本文格式，但不支持需要游戏内部信息的命令（aim、face、walk-to、type、console）。`wait-log` 读取 `DI8PROXY_LOG`。报告输出到 `DI8PROXY_REPORT`，截图输出到 `DI8PROXY_CAPTURE_DIR`。未设置变量时，所有调用都转发给系统 dinput8.dll。
原版副本放在安装目录之外时，没有 HIGHDPIAWARE 兼容层，窗口会放大到两倍。投递的坐标为客户区坐标，不受影响。`retail-spawn-play.txt` 会加入游戏、出生、行走、转向、抬头并开火。

`BF2Engine.cpp` 中的 aim / face / walk-to 查询共用同一实现。每个钩子都会先检查 `winInputScriptActive()`，因此未设置变量时 Win32 客户端行为不变。

<a id="the-shipped-way-from-join-game-to-spawned"></a>

## 原版从 JOIN GAME 到出生的流程

* **地图加载完成界面。** 按 Escape（Swiff 菜单自己的按键）进入游戏。右下角的 JOIN GAME 按钮（745,583）执行相同动作。
* **出生界面。** 对应 BF2HudManager 模式 1，依据 `Menu_client.zip` 中的 `HUD/HudSetup/SpawnInterface/HudElementsSpawn.con` 在 800×600 的 HUD 坐标空间中构建。按钮执行控制台命令。`SelectKit0..6` → `spawnManager.setPlayerKit N`（装备包 0 位于 10,73，大小为 246×69），`DoneButton`（666,539，124×17）→ `hudManager.setDone 1`，`SelectTeam1/2` → `spawnManager.setPlayerTeam`，`SuicideButton` → `spawnManager.commitSuicide`。
* **控制台。** 输入路径能到达控制台（`console-check` 脚本用 Grave 打开，能显示输入的文本，按 Enter 执行）。但原版客户端控制台对 `spawnManager.setPlayerKit 3` 及其他 HUD 命令会回复 `Unauthorised method!`，只有 HUD 按钮能执行它们。因此无法通过控制台出生，原版需要操作按钮。
* **出生点。** 没有对应的控制台命令。在出生模式中按下地图会执行 `Bf2MenuMapNode::pickSpawnGroup`，从图标拾取半径（`m_field730 / zoom`）内选取本队最近的有效出生组。随后 `hudManager.setDone 1` 发送 `selectSpawnGroup(selected)`（PostRemote 6）。服务器的 `spawnPlayer` 拒绝组 0。
* **地图可见性。** 第一次进入时，出生界面的地图常常隐藏（模式 1 不设置 `MapShow`，只有通过默认分支退出某个模式时才设置）。像玩家一样按两次 Enter（`c_GIEnter`），关闭并重新打开出生界面即可显示地图。
* **HUD 指针使用相对位移。** 游戏内独占获取鼠标，`BF2HudManager::handleGameInput` 按映射后的鼠标轴（`c_GIMouseLookX/Y` × 灵敏度）移动自己的指针，限制在 800×600 内。绝对窗口坐标不会传到这里，因此需要 `hud-click`。
* **控制设置。** 测试工具的档案原先使用空的 `Controls.con`，加载档案后鼠标各轴没有映射，HUD 指针始终不动。现在工具复制原版 `mods/bf2/Settings/Default/Controls.con`，与游戏保存的档案内容一致。

`tools/macos/loopback/scripts/join-and-spawn.txt` 完整执行以上流程，点击选择装备包、在地图上点击选择出生点、点击 DONE，用按键发送 Escape 和 Enter，用相对位移转动视角。

<a id="changes"></a>

## 改动

| 提交 | 内容 |
| --- | --- |
| `0cfc0f3` | 输入脚本、CocoaHost 钩子、带标签的呈现帧截图（`MetalBridge.mm`，默认弱符号实现） |
| `a32eb10` | `pointer` / `hud-click` |
| `5a0b70b` | 原生特效曾拒绝着色器常量状态的立即数向量（`TerrainShader_Low.fx:45 PixelShaderConstantF[1] = vec4(0.5,0.5,0.5,1)`），导致地形特效以未绑定状态缓存，进入游戏的第一帧在 `Effect::begin`（`Low_Terrain`）停止。 |
| `7e2cad3` | Metal 遇到未映射渲染状态时报告具体状态名。增加 `[TEMP]` 的 `BF2_METAL_IGNORE_FOG=1` 和 `BF2_METAL_SKIP_REFUSED_DRAWS=1`（均默认关闭）。 |
| `a9cffb2` | 服务器最初导入的 `ServerSettings::getNumPlayersNeededToStart` 固定返回 2。原版（ia-32 0x080BC1F0）返回配置值（排名服务器为 6，超过 32 人时为 8）。 |
| （本文） | `loopback.py` 的 `--input-script`、`--present-png/--present-every`、`--client-env`、`--ai-trace`，档案中默认的 `Controls.con`，以及 `join-and-spawn`、`explore`、`calibrate` 脚本。 |

<a id="stops-on-the-way-in-order"></a>

## 依次遇到的中止点

| 序号 | 中止点 | 类别 | 状态 |
| --- | --- | --- | --- |
| 1 | 按 Escape 后出现 `[FRONTIER] Effect::begin: the D3DX effect is unbound`（`Low_Terrain`）。原生 FX 拒绝 `PixelShaderConstantF[1] = vec4(...)`。 | 原生特效编译器 | 已修复（`5a0b70b`） |
| 2 | `[FRONTIER] IDirect3DDevice9::Draw state unmapped render-state value`，即渲染状态 28 `D3DRS_FOGENABLE` = 1。`Device::drawShared` ← `RaShader::draw` ← `RenderQueue::drawWalkNear` ← `flushWorldPass` ← `Renderer::renderFrame` ← `BF2Render::render` ← `BF2Engine::mainLoop` | Metal 后端，着色器之后的固定功能雾效 | 当时待处理，`BF2_METAL_IGNORE_FOG=1` 无雾绘制 |
| 3 | `DrawIndexedPrimitive (sampler 2 texture dimension differs from the shader's)`，8192 个图元，`RaShader::draw` ← `drawWalkDefault` ← `renderQueueFlush(40)` ← `renderFrame` | Metal 后端 / 纹理绑定（截图中地形为黑色） | 当时待处理，使用开关跳过 |
| 4 | `Draw inside an occlusion query interval [RETIRE-WHEN: macos-g4-visibility]` | Metal 后端 | 当时待处理，使用开关跳过 |
| 5 | 仅一名真人时对局始终无法开始（“1 more player(s)”） | 服务器保真度（`return 2`） | 已修复（`a9cffb2`）。客户端的 `getIsConnected` 计数为 0，因此客户端 HUD 文本仍显示差 1 人。 |

<a id="runs-validation"></a>

## 验证运行

所有运行均使用 `loopback.py --build c-input-script`、原生特效编译（无 Wine）、800×600 分辨率及 `BF2_METAL_IGNORE_FOG=1 BF2_METAL_SKIP_REFUSED_DRAWS=1`。

| 运行 | 结果 |
| --- | --- |
| 征服模式，`join-and-spawn`（`out/loopback/run-20261101-063243`） | t≈60 秒加载完关卡，进入出生界面，选中装备包 0 和出生点（“PRESS DONE TO SPAWN”），点击 DONE 后在 Construction Site **成功出生**（可见游戏内 HUD、小地图和 30 发弹药）。`move-rel 300 0` 使视角转动。客户端运行到 130 秒超时，未崩溃，也未遇到新的未实现边界。截图为 `present_02323_spawned-1.png`、`present_02483_spawned-2.png`。 |
| 合作模式，`--ai --bots 16 --ai-trace`（`run-20261101-063659`） | 真人出生（“INSTANT SPAWN”，小地图位置为 Reactors）后，**服务器立即中止**于 `[FRONTIER] dice::hfe::ai::AIEventListener::handleEvent - category 3 id 1 - player entered vehicle`（`AI/AIInterface/Main/AIEventListener.cpp:289`）。调用链为 `ServerGameLogic::spawnPlayer` → `Soldier::enter(IPlayer*)`（`Soldier.cpp:3089`，`postEvent(3, 1)`）→ `AIEventListener::handleEvent`。这是真人自己的出生事件，尚无机器人出生，`BF2_AI_TRACE` 没有任何输出（0 次出生，0 次更新）。已提交到 `coord/ai-requests.md`。沙箱内主动中止，没有崩溃报告，调用链来自静态分析。 |
| `console-check` (`run-20261101-064315`) | 控制台可打开并输入文本，返回 `Unauthorised method!`。 |
| `calibrate` (`run-20261101-062204`) | HUD 指针计数 +100,+50 → (120,60) 像素，+200,+100 → (241,122)，即每个计数约 1.2 像素。 |

此外，`bf2_client`（启用渲染器，使用 `-DBF2_FX_NATIVE_DEPS=<nativefx build>` 链接原生 FX）、`bf2`、`bf2_aidll` 构建通过，`bf2_vtable_audit` 通过。`Code/Tests/macos_input` 在关闭脚本时完成 254 项检查，0 项失败。

<a id="open-items"></a>

## 待处理事项

1. **AI。** 为合作模式补上 `AIEventListener` 的类别 3 分支（当前遇到 id 1，0/2/3 属于同一组），再以 `--ai --bots 16 --ai-trace` 重新运行，观察首批机器人出生。
2. **Metal 世界渲染遍次。** 处理着色器之后的固定功能雾效（`D3DRS_FOGENABLE`）、地形绘制时采样器 2 的维度不匹配（截图中地形为黑色），以及遮挡查询期间的绘制。在这些问题解决前，当时的游戏内运行需要两个 `[TEMP]` 开关。
3. 客户端 HUD 一直显示 “The game will start when 1 more player(s) join”。`HudInformationLayer` 在客户端统计 `getIsConnected()` 为真的玩家数，结果为 0，尚未进一步排查。
4. `pointer-scale` 取决于档案中的鼠标灵敏度。测试工具的档案使用原版默认值，更换档案后需重新运行 `calibrate`。
5. 由正式测试自动化流程接替后，移除 macOS 和 Win32 的 `BF2_INPUT_SCRIPT`（`[RETIRE-WHEN: client-test-automation-replaced]`）。

<a id="fixed-spawn-pose-loopbackpy---pose"></a>

## 固定出生位置与朝向（`loopback.py --pose`）

[TEMP] 游玩测试夹具。由于出生点随机，同一脚本每次运行的起点都不同。`--pose X/Y/Z[/YAW[/PITCH[/ROLL]]]` 将 `tools/macos/loopback/pose/playtest_pose.py` 复制到克隆的服务器根目录下（`mods/bf2/python/game/`），由 `game/__init__.py` 导入。每名真人（非 AI）玩家每次出生时，都会被移至该世界坐标（PlayerSpawn 处理器，`soldier.setPosition`）。
`--pose log` 只记录出生位置，方便选点。由于嵌入式解释器不会将 `print` 路由到服务器控制台，该模块将日志写到 `<run>/server-root/mods/bf2/python/game/playtest_pose.log`。

- 只使用原版服务器 Python API，因此同一文件也适用于原版专用服务器，但须从复制的服务器根目录运行，绝不要在原版游戏目录中运行。
- 位置能够保持。出生后，客户端 `[PLAY] pos=` 行报告的位置与指定位置一致（run-20261105-171927、-172323）。
- 视角由客户端控制，不随 `setRotation` 改变。要固定视角，出生后在脚本中用 `aim X/Y/Z <tolerance> <ms>` 将视角转向固定的世界坐标。
- 处理器在导入时注册一次。尚未验证切换地图（`--map2`）的情况。
- 若要保证画面可重复，还应移除机器人（`--bots 0`）或让它们保持静止（`--ai-spawn-only`）。

<a id="standard-scenarios-loopbackpy---scenario-name"></a>

## 标准场景（`loopback.py --scenario NAME`）

```sh
tools/macos/loopback/loopback.py --build-dir out/build/<tag> --scenario infantry-range
```

[TEMP] 游玩测试夹具。每个场景对应一个 `tools/macos/loopback/scenarios/<name>/` 目录，其中包括下列文件。

- `pose.cfg` 是服务器侧配置，会以 `playtest_pose.cfg` 的名称安装到 `playtest_pose.py` 旁。
- `script.txt` 是输入脚本。`include NAME` 先在场景目录查找文件，再查找 `scripts/`。
- `loopback.args` 包含测试工具的默认选项（地图、机器人、`--spawn-time 1`、客户端运行秒数），命令行传入的选项会覆盖默认值。
- `README` 用一行说明该场景检查的内容。

`--scenario` 也接受目录路径，方便试用新场景。
`--build-dir` 用于运行其他工作树中的构建（`out/build/<tag>` 或其中的 `bin_macos/`）。

场景文件（`playtest_pose.py`）只使用原版服务器的 Python API，因此相同的位置配置文件也适用于从服务器根目录副本运行的原版专用服务器。

| 配置行 | 效果 |
| --- | --- |
| `player X Y Z [YAW]` | 真人玩家每次出生都移到这里（`soldier.setPosition`）。 |
| `pose NAME X Y Z [YAW]` | 具名位置。真人玩家在聊天中输入 `goto NAME` 就会移到此处，一次运行即可访问多个位置。 |
| `bot friend\|enemy\|team1\|team2 X Y Z [YAW]` | 指定队伍第一个出生的 AI 玩家放在这里（每增加一行就对应下一名）。该机器人每次出生或任意真人玩家出生时都会重新定位。`friend` 和 `enemy` 相对于第一名真人玩家所在的队伍。 |

- **日志。** `<run>/playtest_pose.log`（结束时从服务器根目录复制出来）记录出生、位置设置、`[goto]`、`[kill] victim killed by attacker with weapon`，并每秒通过 `bf2.Timer` 在 `[bot]` 记录中输出已定位机器人的生命值和位置变化。
- **客户端控制视角。** `setRotation` 只转动服务器侧的士兵，不改变视角。脚本使用 `aim X/Y/Z` 将视角转向固定的世界坐标。
- **高度。** 位置应取士兵静止时的高度，即地形高度加约 1 米，对应 `[PLAY] pos` 的值。位置过高会出现一小段下落过程。
- **传送位置异常。** 若目标位于静态几何体内部或下方，物理系统会将士兵推开。探索运行中曾观察到，从 -195/-70 传送后士兵最终到达 -167.5/-16.5，从 -165/190 传送后最终到达 -165/94.2。下文每个位置都已核实，客户端 `[PLAY] pos` 与之相符。
- **胸部高度。** 静止机器人的胸部瞄准点取根节点 y 坐标减 0.2 米。输入脚本的 `aim enemy|friend` 使用根节点高度加 1.2 米，在 25 米处会越过站立机器人的头顶（`BF2Engine.cpp` 中的 `[TEMP]` 查询，此处未改动）。
- **等待条件。** 脚本等待具体事件。
  - `capture LABEL` 之后使用 `wait-log LABEL.png`（等待 `BF2_PRESENT_PNG: wrote ...` 这一行）。
  - 出生和死亡时使用 `wait-log-else S L [PLAY] alive=1|0`（`BF2_PLAY_TRACE`）。
  - 传送后使用 `wait-log-else 5 L pos=X/`。

  若客户端没有这些跟踪输出（例如缺少它们的 Windows 移植版），则在 `wait-log-else` 超时后继续执行。菜单及 HUD 的切换不输出日志，因此仍使用较短的固定等待。
- **只采集场景的截图（渲染视图）。**
  - 渲染视图脚本通过 `console renderer.drawHud 0` 关闭 HUD，隐藏小地图、弹药、聊天及击杀消息。
  - 原版的 `renderer.drawHud` 访问级别为 1，与玩家控制台相同。其他 `renderer.draw*` 开关（`draw1pMeshes`、`drawNametags`）为级别 2，因此原版会回复 `Unauthorised method!`（`RendererConsole.cpp` 中的 `SetConsoleClassDefaults("renderer", 2, 0)`）。
  - 因此第一人称武器仍会显示。脚本切换到手枪（`key 2`），其模型最小也最稳定。比较时排除它所在的角落，在 800×600 下保留 y < 340 的区域，以及 y >= 340 时 x < 520 的区域。
  - 控制点标记（`[75m]`）由渲染器绘制，仍然保留。
  - 聊天需要 HUD，因此每次 `goto` 都先打开 HUD，传送后再关闭。
- **可重复的视角。** `aim` 按鼠标计数转动视角。视角比输入滞后几帧，因此最后一次修正可能在它报告 `reached` 后才生效。协调人有一次运行遇到视角继续转动 2.7 度的情况。
  - 因此渲染视图分三步瞄准，容差依次为 0.5、0.15 和 0.08 度，步骤间隔 250 毫秒。
  - 每个计数转动约 0.15 度，容差 0.08 度相当于要求达到最接近的整数计数。
  - 每次截图后执行一次 300 毫秒的 `aim`，报告剩余误差。下述两次运行均为 0.0–0.1 度。
  - 精确的 `look-at` 需要在 `Code/BF2` 中添加客户端钩子，这组工具不修改游戏代码。

<a id="the-scenarios"></a>

### 场景列表

| 场景 | 地图 / 模式 | 位置（世界坐标 x/y/z） | 检查内容 |
| --- | --- | --- | --- |
| `infantry-range` | dalian_plant，合作模式，4 个机器人，`--ai-spawn-only` | 玩家 -80/154.3/136（湖北岸的草地高台，朝东北），敌方机器人 -67.5/154/157.65（前方 25 米），友方机器人 -85.2/154.3/133（左侧 6 米） | 瞄准敌方胸口 -67.5/153.8/157.65，短点射 6 次，每次重新瞄准。观察 `[bot] enemy ... health` 下降及 `[kill] ... with usrif_m4`。阵亡的机器人重生后放回原位。再转向友军，在开阔草地上沿 -92/130 → -104/128 → -80/136 行走，自杀，在原位重生并再次瞄准敌方。 |
| `render-view-dalian` | dalian_plant，征服模式，无机器人 | 玩家 -80/154.3/136，`road` -89.6/152.0/157，`site` -167.5/154.2/-16.5，`entrance` -190/154.2/-250 | 采集 `view-horizon`（朝向 -67.5/155.5/157.65，山丘、海平线和天空）、`view-water`（-80/154.5/106，湖泊和冷却塔）、`view-road`（-100/150.5/157，穿过草地的土路、地形细节和仓库）、`view-shadows`（-212/153.2/-52，工地院落、泥地上的起重机及脚手架阴影和坦克）、`view-vegetation`（-223/158/-248，桦树、灌木和围栏）。 |
| `render-view-ocs` | operation_clean_sweep，合作模式，2 个静止机器人 | 玩家 -560/30.7/505（机场南侧海滩），`sea` -605/30.7/552，`palms` -600/50.4/626 | 采集 `view-shore`（-560/29/440，海滩、停有船只的码头、水面和岛屿）、`view-sun`（-560/60/420，水面上低悬的太阳）、`view-sea`（-680/29/552，开阔水面和远岸）、`view-palms`（-560/29/450，海湾上方的棕榈树）。 |
| `shadows-view` | dalian_plant，征服模式，无机器人，`--video-high` | 玩家 -167.5/154.2/-16.5（工地院落） | 以固定视角检查高画质阴影（朝向 -212/153.2/-52，地形、脚手架及起重机阴影、坦克、山丘）。采集 `view-pre`、连射期间的 `fire-01..03`、`after-01`、`fire-04`、`after-02`、`view-hill`（-212/165/-52）。测量画面高度 10%–80% 范围内的黑色像素占比（最大通道值 <= 3）。首次高画质运行需要数分钟编译特效（run-20261105-192908 在 t=128 秒时出生）。 |

使用这些场景时要留意两点。

- 在 operation_clean_sweep 上，`--bots 0` 导致出生界面缺少 HUD（装备包列表、地图），因此无法出生。使用较短的大连菜单等待时间时也出现相同问题（`run-20261105-185653`、`-190238`）。所以 `render-view-ocs` 使用 2 个机器人和独立的 `join-ocs.txt`，沿用原有菜单等待时间，并从机场出生（`hud-click 466 138`）。
- 所有大连脚本共用的 `join-and-spawn` 现已将等待时间缩短约 14 秒。它按 `[PLAY] alive=1` 判断出生，取代原先固定等待的 10 秒。菜单等待时间也从 5000/4000/1500/3000 毫秒调整为 3000/3000/1000/2000 毫秒。

以下对比同一次构建（rend-track 构建）运行两次的可重复性。统计 RGB 各通道 0–255 范围内的平均绝对差 |diff|，排除手枪所在的角落。第二列数值为原始分辨率结果，第三列数值为用 4×4 方框滤波降采样后的结果。

| 视图 | 原始分辨率 | 1/4 分辨率 | 剩余差异 |
| --- | --- | --- | --- |
| dalian `view-horizon` | 0.58 | 0.27 | |
| dalian `view-water` | 3.56 | 2.04 | 水面动画 |
| dalian `view-road` | 2.55 | 1.12 | |
| dalian `view-shadows` | 3.66 | 1.87 | 脚手架和起重机格架的边缘发生亚像素偏移（视角残差小于一个鼠标计数） |
| dalian `view-vegetation` | 5.16 | 2.43 | 桦树和灌木随风摆动 |
| ocs `view-shore` | 0.21 | 0.16 | |
| ocs `view-sun` | 0.13 | 0.10 | |
| ocs `view-sea` | 3.47 | 3.00 | 水面动画 |
| ocs `view-palms` | 6.01 | 3.43 | 棕榈树随风摆动 |

大连场景的运行编号为 `run-20261105-194641` / `-194808`，ocs 为 `run-20261105-195114` / `-195245`。

<a id="comparing-render-views-compare_viewspy"></a>

### 比较渲染视图（`compare_views.py`）

```sh
L=tools/macos/loopback
$L/compare_views.py out/loopback/run-A out/loopback/run-B           # reference, candidate
$L/compare_views.py --baseline-save render-view-dalian-ok out/loopback/run-A   # -> out/baselines/<name>/
$L/compare_views.py out/baselines/render-view-dalian-ok out/loopback/run-B
```

- **输入。** 两个目录都可以是一次运行的输出或已保存的基线。脚本比较两边都有的每个 `view-*` 截图。
- **遮罩。** 在 800×600 下排除下列区域。
  - 手枪所在的角落（x >= 520 且 y >= 340）。
  - 底部 HUD 状态条（y >= 560）。
  - 小地图（x >= 590 且 y < 210）。
  - 聊天文字（x < 300 且 60 <= y < 160）。
- **输出。** 打印 RGB 各通道的平均绝对差 |diff|（0–255）及最大通道差超过 `--pixel-threshold`（24）的像素占比。
- **阈值。** 从 `scenarios/<name>/limits.cfg` 读取。场景名来自 `loopback.py --scenario` 写出的 `<run>/scenario.txt`，也可通过 `--scenario` 指定。
- **失败。** 对每个超过阈值或某一侧缺失的视图，将参考图、候选图和热力图并排写成一张 PNG，存入 `<candidate>/compare/`（或 `--out`），并以退出码 1 结束。
- **基线。** 保存在 `out/` 下，绝不提交。
- **解码器。** PNG 解码只使用 zlib，i7 上每对视图约需 2.5 秒。

已验证以下情况。

- 上述同一构建的两次运行对比通过，所有视图都在阈值内。
- 协调人使用原先单步瞄准方式得到的前后两次运行在所有视图上均未通过，其中阴影最差（实测 22.9，阈值 5.5，对比 `rend-track/out/loopback/run-20261105-192235` 和 `-192736`）。
- `shadows-view` 只检查黑色像素占比，不逐像素比较，因此没有配置上述阈值。

<a id="picking-positions-by-hand---mark-session"></a>

### 手动选点（`--mark-session`）

```sh
tools/macos/loopback/loopback.py --build-dir out/build/<tag> --mark-session --map dalian_plant --ai --ai-spawn-only --bots 4 --spawn-time 1
```

客户端启动时不加载输入脚本，最多运行 1800 秒。加上 `--scenario NAME` 可按该场景放置机器人。加入游戏并出生后，按 J（全体）或 K（队伍）打开聊天，发送 `mark NAME`。服务器在聊天中回应，并将以下三项追加到 `<run>/playtest_marks.txt`（结束时从服务器根目录复制，客户端启动时打印路径）。

- 一行场景配置（`player x y z yaw`，给机器人使用时将相同数值写入 `bot enemy|friend ...` 行）。
- 前方 15 米、与胸部同高的 `aim X/Y/Z` 目标点。
- 一个 `--pose` 值。

`[mark]` 行也会写到 `playtest_pose.log`。

偏航角来自 `getRotation`，对应服务器侧士兵身体的朝向，与精确视角有偏差。在 `run-20261105-181901` 中，有一次与客户端视角相差约 1 度（31.2 与 30），另一次相差 10.5 度（100.5 与 90）。俯仰角始终为 0，因此建议的瞄准点只能作为近似值。
