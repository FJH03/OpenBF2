<a id="demo-recording-and-playback-game-track-v020"></a>

# 录像录制与回放（game 组，v0.2.0）

分支 `mac/game-demo`。目标是忠实还原 BF2 原版的录像录制与回放行为。

<a id="what-works"></a>

## 当前可用功能

- **录制。** 专用服务器按原版方式录制 `.bf2demo`。
  - 设置 `sv.autoRecord 1` 后，AutoRecorder 会在回合开始时启动 `Demo::recordDemo`。
  - 通过控制台命令 `demo.recordDemo <name>` 手动开始录制（自下文 `demo.*` 批次起注册）。
  - 文件采用 zlib 流。开头是 `DemoHeader`（版本 3153、服务器名、日期、地图），后面是按
    `(tick, size, payload)` 组织的帧。tick 为 -2 表示特殊数据包。
- **命令行回放。** `+demo <con>` 指定回放配置文件，例如文件内写入 `demo.demofile @HOME@/Profiles/Default/demos/<file>.bf2demo`。
  - 从录像自身的数据块加载关卡。加载完成后和加入在线对局一样，等待选择 JOIN GAME。
  - 随后通过旁观镜头观看回合，回放击杀消息及其他事件。
- **菜单回放。** 菜单的录像列表（`demos`）列出 `@HOME@/Profiles/Default/demos/` 的内容。
  播放按钮通过菜单事件 12 将所选条目路径发给 `BF2Engine::playDemo`。这一路径暂未自动化，需由所有者检查。

<a id="recovered-in-this-batch"></a>

## 本批还原内容

- **`DemoRecorder` 的回放部分**（带符号的 Linux `bf2`，已对照 BF2.exe 0x54A800-0x54D400）。
  - 流设置包括 `initPlayback`、`initRecord` 的镜头分支、`openPlaybackStream`、
    `recordCameraToStream` 和 `playCameraFromStream`。
  - 读取部分包括 `readData`、`internalReadData`、`readNextFrameHeader`、`handleSpecialPacket`。
  - `restartPlayback`、`close` 和析构函数。
  - 全部旁观镜头转发函数。

  以 ELF 偏移为基准，BF2.exe 从 +0x4C 起增加 0x78，从 +0x80 起增加 0x80。
- **`DemoSpectatorCamera`**（新增，ELF 0x8151F50-0x8154610，对应 PE 约 0x6298E0-0x62ACF0）。
  包括自由镜头、跟随玩家镜头、录制的镜头轨迹（`.bf2cam`）、录像按键和慢放倍率。
- **`DemoAvailableInfo`**（新增，`Game/DemoAvailableInfo.*`，ELF 0x8054B10）。
  数据块 9，存放服务器公布的已录制录像的 URL 和地图。
- **`GameClient`**（BF2.exe）。
  - `load`、`update`、`receive`、`setSimulationRate`、`playDemo` 和 `handleDataBlock` 的录像路径。
  - 数据块 9。
  - IGameClient 的录像槽位 `+0x48` 至 `+0x6C`。

  以下四组容易误导的槽位名称已按实际功能更名。
  - `setDemoPaused` → `demoSwitchPlayer`，因为 4D26C0 调用 `nextPlayer`/`previousPlayer`。
  - `isDemoPlaying` → `isDemoAtEnd`，因为 4D2800 检查录像器表示流结束的字节。
    BF2Engine 据此暂停，此标记置位时 `setPause` 拒绝恢复播放。
  - `slot50` / `slot54` / `slot58` → `demoNextCamera` / `demoGetCurrentPlayerId` / `demoIsFreeFlying`。
  - `slot6C` → `addDemoBookmark(url, mapName)`。
- **`HudInformationLayer::update` 的录像分支**（PE 467641）负责镜头按钮标签和被跟随玩家的姓名。
- **`BF2Render::render` 的回放镜头**（PE 0x4532BB）现调用 `DemoRecorder::getPlaybackMatrixAndFOV`。
  代码树中先前暂用名为 `getCameraTransformation`。

<a id="recovered-in-batch-2"></a>

## 第二批还原内容

- `DemoRecorder::initRender` 和 `initRenderSound`（ELF 0x81506E0 / 0x8150A40，PE 0x54BE60 /
  0x54C000）用于影片和声音渲染模式 2 与 3。
- `DemoLibrary::download` 及其查找可用名称的辅助函数（PE 0x4C2DF0 / 0x4C26E0）。
  - POSIX 客户端的目标目录用 `/` 和小写字母表示，标记为 `[PLATFORM]`，因为 GameSpy HTTP SDK 用 `fopen` 打开它。
  - 尚未实际验证，需要服务器的自动录像钩子发布 URL。
- GameClient 中与录像无关的路径包括以下几项。
  - 加载失败报告依次调用 `LoadStat::unregisterLoadCallback` 和 `resetLoadStats`，见 PE 4D3064。
  - 网络图统计更新（PE 4D5A15）按 PE 的实际调用使用 `m_networkableStats`，原中止点将其标为 `m_bitStream`。
  - 重新发送玩家名（ECCore 1，节点 ID 1007）时向事件管理器提交 `ChangePlayerNameEvent`，见 PE 4D668F。
- GameClient 中剩余各处均不在玩家路径上。
  - 两处光照贴图集群代码（`DistributedLightRenderer`）仅在分布式光照贴图渲染节点上执行。
  - 由于未包含 PunkBuster，客户端的 PunkBuster 数据包处理函数不可达。
- Game/Main 的五处代码均不在回放路径上（见主会话报告）。看门狗 `CheckServerAliveThread::run` 已按 R-main-4 移交 srv 组。

<a id="playback-controls-static-recovery-checked-against-the-owners-retail-run"></a>

## 回放操作（静态还原，已对照所有者运行的原版）

录像没有专属 HUD 控制条。操作依靠旁观镜头的按键和两个通信轮盘。
`scripts/demo-controls.txt` 覆盖全部操作（run-20261112-072750）。

- **输入路径。** `BF2Engine::updateInput` 将每份玩家输入样本交给 `Demo::addPlayerInput`（ELF 0x8141C60），
  再转给 `DemoRecorder::addPlayerInput`，后者仅在录像回放期间将样本排队。
  `DemoSpectatorCamera::handlePlayerInput`（ELF 0x8152490）读取样本。
  `GameClient::playDemo`（PE 4D41EA）启用 `defaultPlayerInputControlMap` 和 `InfantryPlayerInputControlMap`。
  此时没有本地玩家。
- **按键**取自原版 `mods/bf2/Settings/Controls.con`。

  | 按键 | 输入 | 作用 |
  |---|---|---|
  | 鼠标右键 | `PIAltFire` | `nextCamera` 在自由镜头下先复查当前 ID，再跟随首位存活且有载具的玩家。在跟随模式下从当前视角切回自由镜头 |
  | 空格 | `PIAction` | 下一位玩家（`nextPlayer`） |
  | Shift+空格 | `PIAction` + `PISprint` | 上一位玩家 |
  | 1 至 9 | `PIWeaponSelect1..9` | 模拟速率依次为 0、100、5、25、50、75、150、300、1000（ELF 0x8893E20，PE 文件偏移 0x4FB138） |
  | R | `PIReload` | 停止录制镜头，执行 `renderer.stopRenderMovie` |
  | W A S D + 鼠标 | 自由镜头 | 无碰撞飞行（`MultiPlayerFreeCamera`） |

  早先“PIAction 和 PIAltFire 始终为 0”的判断有误。E 对应 `PIUse`，空格才对应 `PIAction`。
  此外，测试按键早于录像中 Bot 的出生，跟随镜头因此退回自由飞行。
- **轮盘。** 回放录像且没有本地玩家时，`BF2HudManager::filterGameInput`（PE 758F15 / 758FB5）打开以下轮盘。
  - Q（`GIRadioComm`）→ `openRadio(true)` → HUD 模式 31 → `DemoRecInterfaceShow`，
    对应 `HudElementsDemoRecComm.con`。
    - 中央为暂停或播放（`demo.toggleDemoPauseOrPlay`，速率为 0 时显示 PLAY）。
    - 上方为 RESTART（重新开始）。
    - 下方为 QUIT（退出，`demo.shutdownDemo`）。
    - 右侧为 NORMAL 100%、FAST 150%、FAST 300%。
    - 左侧为 SLOW 50%、SLOW 25%，左上方按钮执行 `game.simulationRate 10`，但显示“SLOW 5%”。
      `English.utxt` 中 `HUD_HUD_DEMO_SLOW_3` 定义了两遍，先是“SLOW 5%”，再是“SLOW 10%”，词典保留第一个。
  - T（`GITacticalComm`）→ `openSquadRadio(true)` → HUD 模式 30 → `DemoCameraInterfaceShow`，
    对应 `HudElementsDemoCameraComm.con`。
    - 中央执行 `demo.toggleCameraDemo`，标签显示可切换到的另一模式（PLAYER CAM / FREE CAM）。
    - 左侧为 PREV PLAYER（`demo.togglePlayerDemo 0`）。
    - 右侧为 NEXT PLAYER（`demo.togglePlayerDemo 1`）。

    两侧选项只在 `DemoPlayerNameShow` 生效时显示，即跟随模式。
  - 按住轮盘键时左击选项即可执行。`GIOk` 产生指针事件 1，经 `Bf2ButtonNode::onEvent1` 调用对应的控制台命令。
  - 速度标签末尾的“ *”是原样显示的文本。`English.utxt` 中有“FAST 150% *”“FAST 300% *”和“FAST 1000% *”。
    代码不读取星号。速率不为 100 时，唯一的附带效果是 `GameClient::setSimulationRate` 强制更新声音。
- **`demo.*` 控制台命令**在本批还原。此前 `Game/Main/GameConsole.cpp` 中的 `Demo` 控制台对象一直被 `#if 0` 屏蔽，导致轮盘上除速度外的选项都无效。
  - 两个映像都注册 `demo.recordDemo <name>` 和 `demo.stopRecording`，分别调用 `BF2Engine::recordDemo` / `stopRecording`
    （专用服务器构造函数 0x411970 / 0x411B40，BF2.exe 0x43525C / 0x435381）。
  - BF2.exe 另有五条命令（构造函数 0x4353EE..0x435639）。
    - `demo.shutdownDemo` 调用 `BF2Engine::shutdownDemo` 结束游戏，回放随后和原版一样返回 LOGIN 画面。
    - `demo.restartDemo`、`demo.togglePlayerDemo <bool>`、`demo.toggleCameraDemo` 和 `demo.toggleDemoPauseOrPlay`
      分别调用游戏 IGameClient 的 +0x48 / +0x4C / +0x50 / +0x5C 槽位（`restartDemo`、`demoSwitchPlayer`、
      `demoNextCamera`、`togglePause`）。只有此接口存在时命令才会生效。
  - 原版中写作 `addNoDemoveShowEffect` 的命令可以正确解析。控制台不区分大小写，`addnodemoveshoweffect` 代表移动显示效果。
- **其他按键**都落入 `setMode(0, false)`（PE 758FE9）。录像回放期间游戏输入过滤器没有其他操作。
- **没有帮助提示。** `updateDemoHelp` 在 10 秒和 20 秒时请求显示“Press Q / T ...”，
  但 `showWideHelp` 在回放时拒绝请求（PE 74F821，`game` +0xDC 为虚表 0x8AA178 + 0xDC 的 `GameClient::isPlayingDemo` 4D2630）。
  原版始终不显示这些提示。
- **初始姿态。** 自由镜头从原点上方 75 米处开始，采用单位旋转（`ensureCamerasCreated`）。
  在 dalian_plant 中该位置低于水面，与所有者在 Karkand 看到的“在水下”一致。
- **姓名随跟随目标更新。** 与原版相同，`HudInformationLayer::update` 的录像分支（PE 467641）
  每次更新 HUD 都根据 `demoGetCurrentPlayerId` 设置 `DemoPlayerNameString`，`DemoPlayerName` 文本节点每次绘制都读取该字符串。
  切换到下一位或上一位玩家后疑似姓名未更新的情况（run-20261113-214704、-215551 及 run-20261112-072750 的 ctl-next）
  源于测试时序。截图在下一次呈现时采集，后续 Shift+空格先执行了，导致“follow-next”拍到的是切回上一位玩家后的状态。
  每次请求截图后等待 300 毫秒，姓名就正确了（run-20261113-223038 显示“R. Lopez”）。检查程序通过跟踪记录验证姓名。
- **指针。** 加载关卡进入 HUD 模式 1，切换过程启用箭头指针。回放时过滤器用 `setMode(0, false)` 强制进入模式 0，
  跳过离开原模式的过渡，箭头留在屏幕中央。退出轮盘模式 30/31 时同样用 `setMode(0, false)` 跳过过渡，
  指针仍启用并保留轮盘纹理。预计原版在首次使用轮盘前也会显示同样的箭头，需由所有者确认。
- **跟随模式会绘制 T 轮盘的 PREV/NEXT PLAYER 选项。**
  - 早先的记录称两项缺失，原因是脚本在 `capture ctl-rose-t` 后立即执行 `key-up t`。
  - 截图在下一次呈现时采集。如果脚本先执行了松键，拍到的就是松键后的第一帧。
    - `DemoCameraInterfaceShow` 已为 false，两侧选项没有淡出时间，已消失。
    - 中央圆圈仍处在 0.1 秒的淡出过程中。
  - 约一半的运行曾出现这种情况。场景脚本现在在请求截图后继续按住轮盘键 300 毫秒，4 次运行均显示两个选项。

<a id="still-open"></a>

## 尚未解决的问题

- **录像公告。** 服务器侧 `GameServer::onAutoRecordingAvailable`（srv 组）仍会中止。现在可以使用 `DemoAvailableInfo`。
- **配置路径。** `loadDemoConfig` 在打开配置前会把 `/` 换成 `\`。在 macOS 上只能用不带路径的文件名打开工作目录中的文件，
  所以测试程序将 `demo-play.con` 写入客户端根目录。

<a id="harness-and-gate"></a>

## 测试程序和通过条件

- `loopback.py --auto-record` 将服务器设为 `sv.autoRecord 1`，并把录像复制到 `<run>/demos/`。
- `loopback.py --play-demo FILE` 只运行客户端。它把录像和 `demo-play.con` 复制到客户端根目录，
  再用 `+demo demo-play.con` 启动客户端。
  - 该流程不使用菜单列表扫描的玩家配置录像目录。
  - 若在客户端首次启动前创建 `Profiles/Default`，`LocalProfileManager::init` 会跳过 `createDefaultProfile`。
    此时没有音频设置，声音始终无法初始化。最初几次检查出现 `sound=not-initialized` 就是这个原因。
  - `+demo` 路径本身通过 `LocalProfileManager::init` 中的 `applySettings(true)` 启动声音。
    run-20261112-014943 记录了 `sound=on`。
- `scripts/demo-record.txt`（阶段 1）先加入并出生，再瞄准、开火和走动（play-combat 的动作），使录像里除了 Bot 还有移动中的玩家。
- `scripts/demo-play.txt`（阶段 2）等待关卡加载和 JOIN GAME，15 秒后按鼠标右键进入跟随镜头，
  每隔一秒截一次图，共四次。随后按空格切到下一位玩家，Shift+空格切回上一位玩家，7 切到 150%，
  1 暂停并截图两次，2 恢复正常速度并截图两次。
- [TEMP] `BF2_PLAY_TRACE` 跟踪行有录像分支。在回放且没有本地玩家时，`BF2Engine.cpp` 每秒输出一次
  `[PLAY] demo free=… follow=<id> followAlive=… followPos=x/y/z cam=x/y/z camInv=… hudName=…| followName=…`。
  数据来自 `demoIsFreeFlying`、`demoGetCurrentPlayerId`、被跟随的玩家，以及 `BF2Render::render` 最近设置的回放矩阵（[TEMP] 静态变量）。
- `scripts/demo-controls.txt`（`loopback.py --play-demo FILE --input-script demo-controls`）依次执行以下操作。
  - 按鼠标右键、空格、Shift+空格和 1 / 2。
  - 按住 T 和 Q。
  - 单击 NEXT PLAYER、PAUSE，最后选择 QUIT（返回 LOGIN 画面）。
  - 每一步都截图，客户端约 85 秒后退出。

  此脚本不纳入自动通过条件，结果通过截图检查。
- `demo_cycle.py [--build-dir ...]` 执行正式检查。
  - 阶段 1 录制包含 8 个 Bot 的 100 秒对局，期间客户端加入、出生、移动和开火。
  - 阶段 2 用 `demo-play.txt` 回放录像。
  - 通过条件为阶段 1 生成录像，回放客户端完成脚本后持续运行至超时，双方均未触发 `[FRONTIER]`，无崩溃报告，
    且确认画面确实移动（所有者于 2026-11-13 提出）。具体要求如下。
    - 连续跟随截图在地平线下方的平均绝对差须大于 0.5（静止时为 0.000，慢速跟随一秒约为 1.4）。
      只统计第 300 至 599 行，因为天空本身会动。旧的自由镜头全帧差异约为 5，地平线下方为 0.0。
    - 被跟随的存活玩家移动超过 1 米。
    - 依次按空格和 Shift+空格，每次都须改换被跟随玩家。跟随模式下每秒跟踪时，
      渲染镜头（`cam=`，即 `BF2Render` 交给视图的矩阵）距目标玩家不超过 10 米，并且 HUD 的 `DemoPlayerNameString`（`hudName=`）对应这位玩家。
    - 暂停时被跟随玩家位置保持不动，两张暂停截图在地平线下方一致（差异最多 0.5）。
  - 数值写入 `<phase 2 run>/demo-judge.txt`。
  - `demo_cycle.py --judge RUN` 可以重新判定已有的阶段 2 运行。旧检查的回放（run-20261113-212143）没有通过任何移动检查。
    首次加强检查的运行（run-20261113-213351）通过，跟随差异为 9.7-21.9，暂停为 0.000，跟随 ID 为 0 → 248 → 0。

<a id="owner-checklist"></a>

## 所有者检查表

1. 把录好的录像放入 `~/Library/Application Support/OpenBF2/Profiles/Default/demos/`，从菜单打开录像列表并播放。
2. 将回放表现与原版对比，检查以下各项。
   - 镜头初始姿态。
   - 自由镜头和跟随镜头。
   - 录像 HUD 控制条。
   - 击杀消息和姓名标签。
   - 回放时的声音（测试程序从 run-20261112-014943 起有声音）。
3. 检查镜头控制和慢动作。所有者已在原版确认以下操作及表现。
   - 鼠标右键切换跟随和自由镜头。
   - 1 至 9 切换速率。
   - 空格 / Shift+空格。
   - T、Q 轮盘以及 Q 轮盘的标签。
   - 首次使用轮盘前显示的箭头指针。
   - QUIT → LOGIN。

   仍需对比重建版和原版中单击 RESTART、PAUSE/PLAY、镜头切换及 PREV/NEXT PLAYER 后的行为。
4. 检查录像结束时的状态。数据流结束时客户端应暂停。
5. 从 HUD 或菜单重新开始录像（IGameClient 的 `restartDemo`）。
