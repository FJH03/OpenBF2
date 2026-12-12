<a id="game-frontier-closure-ledger"></a>

# game 组未还原边界处理清单

以下为仓库所有者于 2026-11-12 经主会话传达的规则。

1. 每个位置都按原版忠实还原，不论是否可达。
2. 正常会话无法到达的位置，需要专项测试（运行时测试、单元测试或回环场景）来触发。
3. 只允许保留真实的第三方边界，即 PunkBuster（专有 SDK）和 Novint HFX DLL。
   BF2 侧须一直还原到边界。Windows 上动态加载厂商 DLL（Linux 服务器上为 pbsv.so），其他平台走原版未安装或无设备的分支。
   测试中使用模拟 DLL 检查调用。这类条目标注为“边界，所有者已确认”，并附处理方案。
4. 移除已无调用点的辅助函数和宏。
5. 工作量大的位置要标明估算，不能走捷径。

范围限于 game 组负责的路径。不包括 GameServer、MatchMaking 和 Persistence（srv 组），
也不包括 Platform/Gfx、RendDX9、GeomMisc 和 RendDX9Abi（渲染组）。

<a id="how-the-list-is-computed"></a>

## 清单的统计方法

剥离注释后，统计代码中的 `[FRONTIER]` 字符串字面量，以及输出这些字符串的辅助函数和宏的调用点。
使用 2026-11-12 的临时扫描器，基线为 mac-metal 5af6aaa3。

- 每行对应一个位置。
- 辅助函数本身不计为一行。处理完最后一处调用后将其移除。
- 共 82 处。
- External/ffmpeg-bink（Bink RDFT 音频）归渲染组，在其 Bink 条目中记录（主会话，2026-11-12），本清单不收录。
- 第一批移除了两个已无调用点的辅助函数，即 `soundSeamFrontier`（Core/SoundSeamFrontier.h）和 `projectileFrontier`（GenericProjectile.cpp）。
- `nativeMethodFrontier<Method>`（SwiffPlayer.cpp）是一个模板，按未解析的 Swiff 原生方法分别注册。
  每个注册点对应一行，在处理 gameswf 时逐一列出。

进展如下。

- 第 1 批（mac/game-frontier-1）完成 14 处，覆盖 SliderNode 和 BfFixedSliderNode 的全部逐帧和事件函数体。
  - HUD 的 Bf2FixedSliderNode 继承这些实现。原版内容把滑块放在 `beginrem` 块中，因此用夹具驱动。
  - 同批移除了上述两个已无调用的辅助函数。
- 第 2 批（mac/game-frontier-2）完成 9 处。
  - LocalProfileManager PE+30/+34。
  - MaterialManager 的三处 ID 检查，原版自身使用 int3，保留为陷阱。
  - X87Compat 的窄 long double。
  - Node +A0。
  - 清空几何模板。
  - 重新标注原生方法分发的不变量。
- 第 3 批（mac/game-frontier-3）完成 14 处。
  - BF2Render 的 VTune 起止调用（profilerClient）和 demo.cpp 的两次 pauseVTune 调用。
  - VoipServer 的调试日志，包括 CDebugRoutingState ×3、CDebugVoiceTrace ×5、HandlePacketDebugRoutingData。
  - BfSound::drawStats。
  - 三条没有解码器的 Vorbis 分支，随禁用解码器的构建变体一并移除。
- 第 4 批（mac/game-frontier-4）完成 6 处。
  - RagDoll 的 writeConstraints、drawConstraints 和 drawDebugLine。
  - BfSound::drawSoundSources（同时将 ISoundEngine +0xB4 的返回类型修订为采样列表）。
  - BfNewListBoxNode::onEvent3。
  - Bf2MenuMapNodeTypeDescriptor::create（保留原版空 System 触发的故障）。
- 第 5 批（mac/game-frontier-5）完成两项工作。
  - 处理列表框单元格资源的一对操作（releaseListBoxCellResource、paintSelf 的收尾处理）。
  - 将 ragDoll.save 定向到 macOS 客户端数据目录。
- 第 6 批（mac/game-frontier-6）完成 dice::meme::Tree（getTreeClassType）。
- 第 7 批（mac/game-frontier-7）处理 hudBuilder。
  - 还原全部 34 个未实现的 HUD 控制台条目，包括 24 个管理器、小地图、物品、聊天、无线电和帮助条目，
    以及 10 个 hudBuilder 条目、对应构建函数体和新增的 Bf2TileNode。
  - 完成 HudConsoleBinding 的 4 项。
- 第 8 批（mac/game-frontier-8）处理 Profile 控制台。
  - 17 个 profile 条目均可执行。使用带类型的调用器访问已还原的配置存储
    （所有者、PlayerProfile、CharacterProfile、各模组的 ModSetting，BF2.exe 0x7BF950..0x7C1340）。
  - applySettings 按原版行为重命名本地玩家并设置其装备包。
  - 完成 ProfileConsoleBinding 的 4 项（累计 54/82）。
  - 原版读取未定义内存的两处标为 [CHOSEN]，涉及激活没有角色的玩家档案及 ModSetting 未写入的默认装备包（初值为 0）。
- 第 9 批（mac/game-frontier-9）处理 GameClient。
  - 完整还原客户端 DistributedLightRenderer 及工厂注册项，按原版在启动时创建。GameClient.cpp:406 和 :2486 调用它。
  - 按原版还原 parseParameters 的选项 35（光照贴图渲染节点开关）。已注册的选项没有一个能到达该 case，
    因而这两个位置均已还原，但在原版中不可达。
  - GameClient.cpp:878（PunkBuster 客户端数据包处理函数）移交 PB/Novint 批次。
  - 完成 2 处（累计 56/82）。
- 第 10 批（mac/game-frontier-10）完成 1 处（累计 57/82）。
  - 还原 BFGame 的专用服务器菜单分支。所有映像现在均声明其所需接口，移除已无用途的 AIFrontier.h。
  - BF2ClientFrontiers 的触觉反馈目标是 Novint DLL 的效果对象，建议纳入 PB/Novint 批次。
- 第 11 批（mac/game-frontier-11）处理 gameswf A 组。
  - 处理 SwiffHost slot18C（g_bfSound setMuteState），将 set_depth 设为纯虚函数，
    把两个按键状态适配函数缩减到 SwiffPlayer.dll 实际查询的范围，并按构造函数的真实注册方式使用日志回调（无 fscommand）。
  - OfflineConnectPopup（所有者新增的功能）等待所有者决定。getListEntries 放到第 12 批，S3 桥接和 VoIP 组也等待所有者决定。
  - 完成 5 处（累计 62/82）。
- 第 12 批（mac/game-frontier-12）补齐 getListEntries 缺少的 15 个分支及原版为空的默认分支。完成 1 处（累计 63/82）。
- 第 13 批（mac/game-frontier-13）让 OfflineConnectPopup 在失败时静默拒绝（所有者于 2026-11-13 经主会话决定）。
  缺少 popups 剪辑、缺少 connecttoip 标签或导航失败时均返回 false，不打开对话框，只记录一次不含未还原标记的日志。
  移除 offlineConnectPopupFrontier，保留所有者功能标记。完成 3 处（累计 66/82）。
- 第 14 批（mac/game-frontier-14）完整处理语音客户端（所有者于 2026-11-13 经主会话决定）。
  - BF2VoipClient（BF2.exe 0x4510F0..0x45235C，虚表 0x89C1A8，共 64 个槽位）基于 VoipClient
    （0x736C30..0x737D4E，负责 GameSpy Voice 设备、Speex 编解码器选择、与语音服务器的 UDP 会话），
    同时处理 WINMM 麦克风混音器（0x7356B0..0x736BA0，macOS 使用 CoreAudio）。
  - 按原版方式链接 GameSpy Voice 2 和 Speex 1.0.5。Speex 原样引入，其表格与 BF2.exe 逐字节一致。
  - 接入 BF2Engine 构造、注册、更新和关闭，GameLogic::startupVoipClient 及重置，Player::setVoipSessionId 和角色保活，
    HUD（移除 HudCommander 的中止点），以及 SwiffPlayer 的 VoIP 原生方法、逐帧更新和析构尾部。
  - `BF2_VOIP_CAPTURE=fake` [CHOSEN] 为测试和回环检查提供合成 GameSpy 设备，不启用混音器，无需麦克风，也不会弹出权限提示。
    loopback.py 设置此变量。检查内容默认保留 `sv.voipEnabled 0`，用 `loopback.py --voip` 开启本地语音服务器。
  - 实际会话（临时探测代码已移除）为启用 `--voip` 的 run-20261113-074315。
    服务器公布的语音地址为 1，客户端将其解析为已加入的服务器（127.0.0.1:55125，本地 55123，质量 3）。
    会话在合成设备上启动，服务器会话 ID（2772）经 VoipSessionEvent 和 Player::setVoipSessionId 到达客户端。
    玩家没有加入小队时，逐帧更新按原版规则关闭发送。未触发 FRONTIER。
  - 补齐设置助手所用的语音设置。
  - 完成 8 处（累计 74/82）。
- 第 15 批（mac/game-frontier-15）的 C1 按原版还原 gameswf 定义继承层次（所有者于 2026-11-13 选择 C1 (a)）。
  移除边界框桥接层（见 gameswf_impl.cpp:128 条目）。所有权及类型转换审计未发现 sprite_definition 两个基类之间的
  reinterpret 或 C 风格转换，没有通过另一基类进行 void* 往返转换，也没有按指针身份保存定义的容器。
  现有 C 风格转换为 movie_definition → movie_definition_sub（主基类）。
  原版将影片剪辑用作原型的检查（C2）见 docs/tracks/game/swf-proto-retail-probe.md 和 tools/swf/proto_probe.py。
  完成 1 处（累计 75/82）。
- 第 16 批（mac/game-frontier-16）的 N1 和 P1 在当时仍在进行。N1 按原版 NovintHFX ABI 还原 FalconDevice::updateCurrentState。
  x86 映像保留原版对 NovintHFX.dll 的静态导入（数据导出项 `Haptics` 不能延迟加载）。
  Mac 检查在模拟 SDK（`BF2_NOVINT_FAKE_SDK`）上执行实际设备代码。完成 1 处（累计 76/82）。
- C2（在 mac/game-frontier-16 上，先于 P1）依据原版探测（v2，67788e01）处理原型链中的影片剪辑。
  遍历访问器遇到剪辑时返回未找到。以剪辑为类原型时会绑定并运行该类，不提供构造函数字段。
  在剪辑上调用 addProperty 时接受调用但忽略操作。完成 3 处（累计 79/82）。
  剩余项都在第 16 批，分别是两个 PunkBuster 条目（P1，GameClient.cpp:878 和 NetClient.cpp:527）
  及 Novint 触觉力反馈目标（BF2ClientFrontiers.cpp:16，IHapticEffect +0x4C）。
- 第 16 批的触觉力反馈目标依据 NovintHFX::Vect3 和 IHapticEffect +0x4C 还原 MainMenuLogic 将六种 Novint 力反馈效果清零的行为。
  已移除 BF2ClientFrontiers.cpp。控制盒采用 BF2 侧的 FalconControlBoxParams（原版在 SDK 构造函数执行后写入自己的虚表，
  winvm 上的 `falcon_vtable_restore.cmd` 在 0866b409 通过）。完成 1 处（累计 80/82），剩余 P1。
- 第 16 批的 P1 处理 PunkBuster 客户端衔接代码、BF2 侧的 PB_* 函数、两个调用点及 BF2Engine 的三部分（初始化调用、命令钩子、逐帧驱动）。
  原版动态加载 pbcl.dll，符合规则 3。macOS 走未安装分支。服务端衔接代码入口由 srv 组的临时实现提供（见“移交 srv”）。
  完成 2 处（累计 82/82）。
- 所有者于 2026-11-13 经主会话确认两个边界。PunkBuster 按上文处理。Novint 在 Windows x86 保留原版直接静态导入，
  在 x64 和所有非 Windows 平台走无设备分支。
- 所有者于 2026-11-15 决定在所有平台归档 Novint Falcon（议题 #17，`Code/Archive/NovintFalcon`）。
  以下 N2 各处以及 FalconDevice 均在调用处走原版无设备分支，归档 README 逐一列出。
- 第 17 批（mac/game-frontier-17）处理 GameLogic::killPlayer 的力反馈清零（N2）和边界确认记录。
  所有者先将 N2 剩余工作移到 0.3.0，随后又调回 v0.2.0（2026-11-13）。这些工作在 N2 第 1 至 4 批中完成（见“N2 实现”）。
- 第 18 批（mac/game-srv-18，合并于 1994785c）处理从 srv 转交的 POSIX Mutex 死锁，见“从 srv 转交 game 的事项”。
- 第 19 批（mac/game-srv-19，合并于 6bb713e6）处理 srv 转交的 PunkBuster 服务端衔接代码及 GameServer 中的两处 PunkBuster 调用。
  已移除 StatusMonitor 的临时实现，见“从 srv 转交 game 的事项”。
- 第 20 批（mac/game-srv-20）让 build.cmd 从 bf2_w32ded 排除 PbClient.cpp。game 夹具的模拟 FileManager 覆盖三个检查库是否存在的函数。
- 第 21 批（mac/game-cam-21，基于 6bb713e6）处理 Camera::handleUpdate、三个震动或后坐力辅助函数以及 CameraTemplate 的构造默认值，
  见“处理过程中发现的其他事项”。

Windows 对应夹具（2026-11-12）中，`Code/Tests/client_console_modules_runtime.cpp` 仍预期出现第 7 批已移除的 HUD 中止点，
而 `profile_console_runtime.cmd` 在链接 HUD 绑定时缺少 `/FORCE:UNRESOLVED`。两项均随第 9 批修复。
移除中止检查（对应条目已在 macOS 覆盖），配置档案对应版本也改用与同类程序相同的链接方式。两者都不作为必须通过的检查。
在 winvm 上验证 75323d62（MSVC x86 /O2），client_console_modules_runtime 为 1881/1881，profile_console_runtime 为 302/302。

各列含义如下。

- **位置**为上述基线的文件名和行号。
- **内容**说明中止点所保护的逻辑。
- **原版**列出原版地址。
- **处理方式**区分已还原和保留的外部边界。
- **测试**列出覆盖该位置的测试。
- **证据**记录能证明结果的运行或测试。

<a id="menu-21"></a>

## 菜单 Menu（21）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `Menu/Bf2MenuMapNode.cpp:516` | Bf2MenuMapNodeTypeDescriptor::create 先调用 operator new(0xC80)，再以六个零为参数构造，分配失败返回空。原版构造函数解引用空 System（780D8E，+0x358 loadTexture），故原版同样会出错。客户端没有通过描述符创建地图节点的代码 | BF2.exe 0x783410（构造函数 0x780180） | 已还原（保留原版故障） | 临时实机探测，在逐帧 ECSound 6000 处理函数中调用 create() | run-20261112-160845 在 Bf2MenuMapNode.cpp:669 的 m_system->loadTexture 出错，对应原版 0x780D8E 指令。探测代码已移除 |
| `Menu/BfFixedSliderNode.cpp:76` | BfFixedSliderNode::streamProperties | BF2.exe 0x7D3D50 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `Menu/BfFixedSliderNode.cpp:79` | BfFixedSliderNode::paint | BF2.exe 0x7D4920 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `Menu/BfFixedSliderNode.cpp:82` | BfFixedSliderNode::update | BF2.exe 0x7D4A30 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `Menu/BfFixedSliderNode.cpp:85` | BfFixedSliderNode::updateSelf | BF2.exe 0x7D4250 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `Menu/BfFixedSliderNode.cpp:88` | BfFixedSliderNode::onEvent1 | BF2.exe 0x7D40A0 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `Menu/BfFixedSliderNode.cpp:92` | BfFixedSliderNode::onEvent2 | BF2.exe 0x7D4430 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `Menu/BfFixedSliderNode.cpp:95` | BfFixedSliderNode::onEvent3 | BF2.exe 0x7D4430（共享） | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `Menu/BfListBoxData.cpp:31` | releaseListBoxCellResource 以单元格资源索引调用 +0x48 资源的 +0x20 槽位（带类型的 IListBoxCellResource，名称为 [INFERRED]）。原版从不设置 +0x48，构造函数 7C8034 将其清零，不经流读写，12 个创建点均未写入。因此原版调用方的非空检查始终不通过 | BF2.exe 0x7C4CF3 / 0x7C4A67 | 已还原 | `Code/Tests/game_frontier_check.cpp` 的 listBoxCellResource（模拟资源，检查 clearCell/copyCell 释放和范围） | 27/27 项检查通过，macOS 2026-11-12 |
| `Menu/BfNewListBoxNode.cpp:747` | paintSelf 的资源收尾处理。若已设置 +0x48 资源，处理完各行后调用其 +0x2C（同一接口，原版从不设置） | BF2.exe 0x7C7906 | 已还原 | 每次绘制列表框均执行空指针分支（play-combat 检查），槽位通过静态分析读取 | 第 5 批检查 |
| `Menu/BfNewListBoxNode.cpp:1064` | BfNewListBoxNode::onEvent3 处理双击松开。沿用 onEvent2 的条件，去掉顶部内边距、指针归属、负行号和空列表检查。仅处理代码 1，在计时标记后读取 selectable，执行选择动作并清除标记 | BF2.exe 0x7C46D0 | 已还原 | `Code/Tests/game_frontier_check.cpp` listBoxEvent3 | 23/23 项检查通过，macOS 2026-11-12 |
| `Menu/HudCommander.cpp:397` | HudCommander::appendLeaderVoipCells 移除客户端为空时的中止点。原版直接访问 bf2VoipClient +0xA0（getUsingLeaderChannel），因为客户端映像始终构造语音客户端（BF2Engine::initEngine 0x40C351，本批已还原） | BF2.exe 0x79410A | 已还原 | `Code/Tests/hud_commander_runtime.cpp`（Windows 对应 `.cmd`），通过响应 +0xA0 槽位的模拟客户端检查启用语音的队长在默认频道（调色板边框、激活图标）与队长频道（黄色边框）下的状态 | 待主会话在 winvm 上验证 |
| `Menu/HudConsoleBindings.cpp:110` | HudConsoleBinding::execute 的基类绑定不再中止。A1781C 列表中原未实现的 34 项均按表还原带类型的调用器（MSVC executeObjectMethod +5C）。包括管理器、小地图、物品、聊天、无线电及帮助共 24 项，另有 10 项 hudBuilder 和相应构建函数体（新增 Bf2TileNode） | BF2.exe 75C964..77007E（表 926BB0..92F258），构建器 795CC0..79C110，Bf2TileNode 7CB990..7CBBD0 | 已还原 | `scripts/hud-console.txt` 和 `scripts/hud-builder-console.txt`（完整控制台权限） | run-20261112-191139（24 项，0 FRONTIER）、run-20261112-200913（16 条构建器命令，0 FRONTIER。deleteNode 止于自身错误通道的“Deleting”通知，开启断言时与原版一样致命） |
| `Menu/HudConsoleBindings.cpp:116` | HudConsoleBinding::executeObjectMethod 的基类绑定不再中止。A1781C 列表中原未实现的 34 项均按表还原带类型的调用器（MSVC executeObjectMethod +5C）。包括管理器、小地图、物品、聊天、无线电及帮助共 24 项，另有 10 项 hudBuilder 和相应构建函数体（新增 Bf2TileNode） | BF2.exe 75C964..77007E（表 926BB0..92F258），构建器 795CC0..79C110，Bf2TileNode 7CB990..7CBBD0 | 已还原 | `scripts/hud-console.txt` 和 `scripts/hud-builder-console.txt`（完整控制台权限） | run-20261112-191139（24 项，0 FRONTIER）、run-20261112-200913（16 条构建器命令，0 FRONTIER。deleteNode 止于自身错误通道的“Deleting”通知，开启断言时与原版一样致命） |
| `Menu/HudConsoleBindings.cpp:122` | HudConsoleBinding::setArgFromString 的基类绑定不再中止。A1781C 列表中原未实现的 34 项均按表还原带类型的调用器（MSVC executeObjectMethod +5C）。包括管理器、小地图、物品、聊天、无线电及帮助共 24 项，另有 10 项 hudBuilder 和相应构建函数体（新增 Bf2TileNode） | BF2.exe 75C964..77007E（表 926BB0..92F258），构建器 795CC0..79C110，Bf2TileNode 7CB990..7CBBD0 | 已还原 | `scripts/hud-console.txt` 和 `scripts/hud-builder-console.txt`（完整控制台权限） | run-20261112-191139（24 项，0 FRONTIER）、run-20261112-200913（16 条构建器命令，0 FRONTIER。deleteNode 止于自身错误通道的“Deleting”通知，开启断言时与原版一样致命） |
| `Menu/HudConsoleBindings.cpp:128` | HudConsoleBinding::getReturnValueAsString 的基类绑定不再中止。A1781C 列表中原未实现的 34 项均按表还原带类型的调用器（MSVC executeObjectMethod +5C）。包括管理器、小地图、物品、聊天、无线电及帮助共 24 项，另有 10 项 hudBuilder 和相应构建函数体（新增 Bf2TileNode） | BF2.exe 75C964..77007E（表 926BB0..92F258），构建器 795CC0..79C110，Bf2TileNode 7CB990..7CBBD0 | 已还原 | `scripts/hud-console.txt` 和 `scripts/hud-builder-console.txt`（完整控制台权限） | run-20261112-191139（24 项，0 FRONTIER）、run-20261112-200913（16 条构建器命令，0 FRONTIER。deleteNode 止于自身错误通道的“Deleting”通知，开启断言时与原版一样致命） |
| `Menu/ProfileConsoleBindings.cpp:98` | ProfileConsoleBinding::execute 在每张表的 +54 都使用共享的 4C4510（ConsoleObjectBaseImpl::execute） | BF2.exe 0x4C4510 | 已还原 | `tools/macos/loopback/scripts/profile-console.txt` (`--client-env BF2_CLIENT_CONSOLE_FULL_ACCESS=1 --client-seconds 240`); `Code/Tests/game_frontier_check.cpp` profileConsole | run-20261112-215606（26 条命令，读取函数输出对应值，applySettings 在记分板中将本地玩家改名为 Batch8Name），0 FRONTIER。macOS 2026-11-12 检查通过 86/86 |
| `Menu/ProfileConsoleBindings.cpp:104` | executeObjectMethod 通过 17 个带类型的调用器（布尔命令、get/set 条目、setIndexForKit/getIndexForKit、applySettings）访问已还原的存储结构，包含所有者、PlayerProfile（0x38）、CharacterProfile（0x30）及 ModSetting（0x84，名称为 [INFERRED]） | BF2.exe 0x770358..0x771877, 0x7BF950..0x7C1340 | 已还原 | `tools/macos/loopback/scripts/profile-console.txt` (`--client-env BF2_CLIENT_CONSOLE_FULL_ACCESS=1 --client-seconds 240`); `Code/Tests/game_frontier_check.cpp` profileConsole | run-20261112-215606（26 条命令，读取函数输出对应值，applySettings 在记分板中将本地玩家改名为 Batch8Name），0 FRONTIER。macOS 2026-11-12 检查通过 86/86 |
| `Menu/ProfileConsoleBindings.cpp:110` | setArgFromString 按条目、按参数设置转换槽位（字符串读取一个记号，整数使用 operator>>） | BF2.exe 0x7703A3、0x770724、0x7715A4、0x77176C 及对应实现 | 已还原 | `tools/macos/loopback/scripts/profile-console.txt` (`--client-env BF2_CLIENT_CONSOLE_FULL_ACCESS=1 --client-seconds 240`); `Code/Tests/game_frontier_check.cpp` profileConsole | run-20261112-215606（26 条命令，读取函数输出对应值，applySettings 在记分板中将本地玩家改名为 Batch8Name），0 FRONTIER。macOS 2026-11-12 检查通过 86/86 |
| `Menu/ProfileConsoleBindings.cpp:116` | getReturnValueAsString 使用共享格式化函数 7611C7（bool）、439A64（int）、7709E2（string）、41BC76（void） | BF2.exe 0x7611C7 / 0x439A64 / 0x7709E2 / 0x41BC76 | 已还原 | `tools/macos/loopback/scripts/profile-console.txt` (`--client-env BF2_CLIENT_CONSOLE_FULL_ACCESS=1 --client-seconds 240`); `Code/Tests/game_frontier_check.cpp` profileConsole | run-20261112-215606（26 条命令，读取函数输出对应值，applySettings 在记分板中将本地玩家改名为 Batch8Name），0 FRONTIER。macOS 2026-11-12 检查通过 86/86 |
| `Menu/SwiffHost.cpp:1083` | SwiffHost::slot18C 中 ds:0xA23DC0 为 g_bfSound。判空后执行 setMuteState(1, a)（+0xB4），静音组 0..3。唯一调用方 voipStopTest 仅在启动 VoIP 测试后运行。这是 SWIFF_HOST_FRONTIER 的最后一处调用，宏已移除 | BF2.exe 0x488920 | 已还原 | 临时实机探测（首个菜单声音触发 slot18C(1)） | run-20261113-013736 设置静音状态 1，组 0..3 的目标值为 0（组 4 不变），退出码 0。探测代码已移除 |

<a id="externalgameswf-19"></a>

## External/gameswf（19）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `External/gameswf/SwiffPlayer/OfflineConnectPopup.h:46` | openOfflineConnectPopup 在主菜单缺少 popups 剪辑时静默拒绝，返回 false 且不弹出对话框（[CHOSEN, not recovered] 所有者功能。原版离线时从不导航，loginStatus < 2 时刷新检查就退出） | 所有者于 2026-11-13 决定 | 已还原（所有者决定） | `Code/Tests/swiff_offline_connect_popup.cpp` + `.sh` 的 missing-popup.swf（单独进程，退出码 0，一条拒绝日志） | 33/33 + 2/2, macOS 2026-11-13 |
| `External/gameswf/SwiffPlayer/OfflineConnectPopup.h:53` | openOfflineConnectPopup 在popups 缺少 connecttoip 帧时静默拒绝，返回 false 且不弹出对话框（[CHOSEN, not recovered] 所有者功能。原版离线时从不导航，loginStatus < 2 时刷新检查就退出） | 所有者于 2026-11-13 决定 | 已还原（所有者决定） | `Code/Tests/swiff_offline_connect_popup.cpp` + `.sh` 的 missing.swf（单独进程，退出码 0，一条拒绝日志） | 33/33 + 2/2, macOS 2026-11-13 |
| `External/gameswf/SwiffPlayer/OfflineConnectPopup.h:57` | openOfflineConnectPopup 在popups 的 connecttoip 导航失败时静默拒绝，返回 false 且不弹出对话框（[CHOSEN, not recovered] 所有者功能。原版离线时从不导航，loginStatus < 2 时刷新检查就退出） | 所有者于 2026-11-13 决定 | 已还原（所有者决定） | `Code/Tests/swiff_offline_connect_popup.cpp` + `.sh`，进程内替代剪辑在找到标签后执行 goto 失败 | 33/33 + 2/2, macOS 2026-11-13 |
| `External/gameswf/SwiffPlayer/SwiffNativesRecovered.inl:854` | as_sound_voipInitialize 读取 LocalProfileManager 的姓名，空闲时执行 startTest(3, mixer)，调用 setVoipUpdateFlag，并推送当前档案的 AudioSettings（播放、采集、增益、阈值） | SwiffPlayer.dll 0x10069010..0x100692A1 | 已还原 | 临时实机探测，使用合成设备（BF2_TEMP_PROBE_VOIP）在运行中的菜单里调用所有 VoIP 原生方法。`Code/Tests/voip_client_runtime.cpp`（CTest `bf2_voip_client_check`）覆盖其调用的客户端槽位 | run-20261113-071923 / run-20261113-072145 中 voipInitialize 返回 true（测试启动），六项写入均由对应读取器回读（0.6 / 0.4 / 0.25，macOS 拒绝增益，PTT 关/开）。voipStartTest 开始回环，电平 0.366 超过阈值 0.25 时 voipSendingVoice 为 true，静音半段为 false。voipStopTest 结束回环，voipSetEnable 的 false/true 切换用户开关。0 FRONTIER，探测代码已移除。bf2_voip_client_check 89/89 |
| `External/gameswf/SwiffPlayer/SwiffNativesRecovered.inl:866` | as_sound_voipSetEnable 设置 AudioSettings 的 setVoipEnabled 和客户端用户开关（+0x98），返回 true | SwiffPlayer.dll 0x100692B0..0x100693AF | 已还原 | 临时实机探测，使用合成设备（BF2_TEMP_PROBE_VOIP）在运行中的菜单里调用所有 VoIP 原生方法。`Code/Tests/voip_client_runtime.cpp`（CTest `bf2_voip_client_check`）覆盖其调用的客户端槽位 | run-20261113-071923 / run-20261113-072145 中 voipInitialize 返回 true（测试启动），六项写入均由对应读取器回读（0.6 / 0.4 / 0.25，macOS 拒绝增益，PTT 关/开）。voipStartTest 开始回环，电平 0.366 超过阈值 0.25 时 voipSendingVoice 为 true，静音半段为 false。voipStopTest 结束回环，voipSetEnable 的 false/true 切换用户开关。0 FRONTIER，探测代码已移除。bf2_voip_client_check 89/89 |
| `External/gameswf/SwiffPlayer/SwiffNativesRecovered.inl:900` | 12 个客户端条目（已移除 VOIP_CLIENT_ROW），包括 voipStartTest（测试标志、宿主静音、回环、阈值 0）、收发音量读写、阈值读写（保留菜单值，区分测试状态）、增益读写及支持情况查询、按键通话读写 | SwiffPlayer.dll 0x100694E0..0x10069FD5 | 已还原 | 临时实机探测，使用合成设备（BF2_TEMP_PROBE_VOIP）在运行中的菜单里调用所有 VoIP 原生方法。`Code/Tests/voip_client_runtime.cpp`（CTest `bf2_voip_client_check`）覆盖其调用的客户端槽位 | run-20261113-071923 / run-20261113-072145 中 voipInitialize 返回 true（测试启动），六项写入均由对应读取器回读（0.6 / 0.4 / 0.25，macOS 拒绝增益，PTT 关/开）。voipStartTest 开始回环，电平 0.366 超过阈值 0.25 时 voipSendingVoice 为 true，静音半段为 false。voipStopTest 结束回环，voipSetEnable 的 false/true 切换用户开关。0 FRONTIER，探测代码已移除。bf2_voip_client_check 89/89 |
| `External/gameswf/SwiffPlayer/SwiffNativesRecovered.inl:925` | as_sound_voipSendingVoice 比较采集电平和菜单阈值，切换回环静音（客户端 +0x95） | SwiffPlayer.dll 0x10069FE0..0x1006A0E4 | 已还原 | 临时实机探测，使用合成设备（BF2_TEMP_PROBE_VOIP）在运行中的菜单里调用所有 VoIP 原生方法。`Code/Tests/voip_client_runtime.cpp`（CTest `bf2_voip_client_check`）覆盖其调用的客户端槽位 | run-20261113-071923 / run-20261113-072145 中 voipInitialize 返回 true（测试启动），六项写入均由对应读取器回读（0.6 / 0.4 / 0.25，macOS 拒绝增益，PTT 关/开）。voipStartTest 开始回环，电平 0.366 超过阈值 0.25 时 voipSendingVoice 为 true，静音半段为 false。voipStopTest 结束回环，voipSetEnable 的 false/true 切换用户开关。0 FRONTIER，探测代码已移除。bf2_voip_client_check 89/89 |
| `External/gameswf/SwiffPlayer/SwiffNativesRecovered.inl:934` | as_sound_voipGetSendingVoiceVolume 在采集中返回采集电平，其余时间返回 0 | SwiffPlayer.dll 0x1006A0F0..0x1006A1F2 | 已还原 | 临时实机探测，使用合成设备（BF2_TEMP_PROBE_VOIP）在运行中的菜单里调用所有 VoIP 原生方法。`Code/Tests/voip_client_runtime.cpp`（CTest `bf2_voip_client_check`）覆盖其调用的客户端槽位 | run-20261113-071923 / run-20261113-072145 中 voipInitialize 返回 true（测试启动），六项写入均由对应读取器回读（0.6 / 0.4 / 0.25，macOS 拒绝增益，PTT 关/开）。voipStartTest 开始回环，电平 0.366 超过阈值 0.25 时 voipSendingVoice 为 true，静音半段为 false。voipStopTest 结束回环，voipSetEnable 的 false/true 切换用户开关。0 FRONTIER，探测代码已移除。bf2_voip_client_check 89/89 |
| `External/gameswf/SwiffPlayer/SwiffPlayer.cpp:43` | macOS 的 GetKeyState 适配。SwiffPlayer.dll 仅调用一次 GetKeyState，参数为 VK_CAPITAL（0x1004D457 压入 0x14），因此只保留该查询（capsLockKeyState） | SwiffPlayer.dll 0x1004D450 | 已还原（无剩余中止点） | 菜单冒烟测试（isCapsLockPressed 路径未变） | 菜单退出测试，0 FRONTIER |
| `External/gameswf/SwiffPlayer/SwiffPlayer.cpp:186` | swiffFsCommand 原先识别有误。构造函数第二次向 gameswf 注册的是 register_log_callback（0x1009AF40），fscommand 设置函数 0x1008A1A0 没有调用方。已还原日志回调 0x10005160（“swiffDebug” == 1 时在只写静态缓冲区保留每条消息的首行，最多 0x1FE 个字符），移除 fscommand 注册（gameswf 与原版一样检查处理函数是否为空） | SwiffPlayer.dll 0x10006F79..0x10006F8F, 0x10005160 | 已还原 | 临时实机探测（将 swiffDebug 设为 1，输出复制的行） | run-20261113-012807 捕获 374 个首行（“setFlaName mainMenu”“initialize”等），退出码 0，0 FRONTIER。探测代码已移除 |
| `External/gameswf/SwiffPlayer/SwiffPlayer.cpp:3353` | dice.General.getListEntries 未读分支。原版比较链（69 次比较，sub_10022610..0x10031A18）有 15 个 ID 在本处缺少分支。已还原 missionList、serverHistory（无结果）、profileSearch、mods、teamSummary、dateOfBirth、gender、modfilter、suggestNicks、uweapons、custats、credits、age、ranklist。serverMessage 和所有未匹配名称走共享空结果出口（loc_1003147D，begin、totalCount 0、发布），取代原先记录日志的兜底逻辑 | SwiffPlayer.dll 0x10022610..0x10031A18 | 已还原 | 临时实机探测，从运行中的菜单经原生方法调用全部 ID，加入游戏后检查 teamSummary（与原版 0x499380 一样直接读取 gameLogic） | run-20261113-022316（菜单 missionList 8、mods 2、dateOfBirth 90/12/31、gender 2、modfilter 1、credits 1747、age 89，离线时其余为空，未知名称为空）和 run-20261113-022354（teamSummary 0/1 各一行），0 FRONTIER。探测代码已移除 |
| `External/gameswf/SwiffPlayer/SwiffPlayer.cpp:3924` | as_sound_voipStopTest 解除宿主静音，通过 VoipClient::setLocalLoopback 关闭回环（头文件内联，DLL 的副本链接在 0x100BC8B0），恢复客户端和 AudioSettings 中的阈值 | SwiffPlayer.dll 0x10069620..0x1006974B | 已还原 | 临时实机探测，使用合成设备（BF2_TEMP_PROBE_VOIP）在运行中的菜单里调用所有 VoIP 原生方法。`Code/Tests/voip_client_runtime.cpp`（CTest `bf2_voip_client_check`）覆盖其调用的客户端槽位 | run-20261113-071923 / run-20261113-072145 中 voipInitialize 返回 true（测试启动），六项写入均由对应读取器回读（0.6 / 0.4 / 0.25，macOS 拒绝增益，PTT 关/开）。voipStartTest 开始回环，电平 0.366 超过阈值 0.25 时 voipSendingVoice 为 true，静音半段为 false。voipStopTest 结束回环，voipSetEnable 的 false/true 切换用户开关。0 FRONTIER，探测代码已移除。bf2_voip_client_check 89/89 |
| `External/gameswf/SwiffPlayer/SwiffPlayer.cpp:3948` | voipStopTestFrontier 随最后一处调用移除，同时还原逐帧更新（0x100060D6，无会话时执行基类更新）及析构尾部（0x10007030，关闭回环，读取 readVoiceSettings 阈值） | SwiffPlayer.dll 0x100060D6, 0x10007030 | 已还原 | 临时实机探测，使用合成设备（BF2_TEMP_PROBE_VOIP）在运行中的菜单里调用所有 VoIP 原生方法。`Code/Tests/voip_client_runtime.cpp`（CTest `bf2_voip_client_check`）覆盖其调用的客户端槽位 | run-20261113-071923 / run-20261113-072145 中 voipInitialize 返回 true（测试启动），六项写入均由对应读取器回读（0.6 / 0.4 / 0.25，macOS 拒绝增益，PTT 关/开）。voipStartTest 开始回环，电平 0.366 超过阈值 0.25 时 voipSendingVoice 为 true，静音半段为 false。voipStopTest 结束回环，voipSetEnable 的 false/true 切换用户开关。0 FRONTIER，探测代码已移除。bf2_voip_client_check 89/89 |
| `External/gameswf/gameswf_action.cpp:1466` | 非 Windows 的 is_key_down。SwiffPlayer.dll 只对 Enter 查询 GetAsyncKeyState（0x1008A247 / 0x1008CF3A）。macOS 播放器初始化时安装宿主适配器，其他 POSIX 客户端均不构建 SwiffPlayer。无适配器时（独立测试程序），Enter 读为松开（[CHOSEN]） | SwiffPlayer.dll 0x1008A230 | 已还原（无剩余中止点） | `Code/Tests/swf_iface_runtime.py` 的 missing-async-input 现在预期为“up” | macOS 构建，2026-11-13 |
| `External/gameswf/gameswf_action.cpp:2105` | as_object::get_property 在原型链遇到影片剪辑时结束遍历，返回未找到（原版按脚本对象偏移读取无关影片状态，找不到读取器且不出错）。随后 get_member 找到剪辑的普通成员（测试 1 绿、2 红） | SwiffPlayer.dll 0x10099EB0 | 已还原（原版实测） | `Code/Tests/swf_proto_probe_runtime.cpp`（CTest `bf2_swf_proto_probe_check`，probe_all 和 probe1..9 必须显示与原版一致的方块） | 原版 1.50 探测 v2（67788e01，Boot Camp，`swf-proto-retail-20261113/v2-67788e01`），原生版 120/120，macOS 2026-11-13 |
| `External/gameswf/gameswf_action.cpp:2134` | as_object::set_property 在原型链遇到剪辑时不执行写入器，值成为自身成员（测试 3 红、6 绿）。同类问题还包括以剪辑为接收对象的 addProperty（原生构建原先静默解引用空指针）。现接受调用但不保存。原版不出错且始终找不到读取器（测试 5 红） | SwiffPlayer.dll 0x10099D80, 0x1009A0F0 | 已还原（原版实测），addProperty [CHOSEN] 接受并忽略 | `Code/Tests/swf_proto_probe_runtime.cpp`（CTest `bf2_swf_proto_probe_check`，probe_all 和 probe1..9 必须显示与原版一致的方块） | 原版 1.50 探测 v2（67788e01，Boot Camp，`swf-proto-retail-20261113/v2-67788e01`），原生版 120/120，macOS 2026-11-13 |
| `External/gameswf/gameswf_impl.cpp:128` | 还原原版定义继承层次后移除 get_definition_bounds 和 definition_bounds_provider。ref_counted 是共享虚基类，resource、character_def 均派生自它。movie_definition 也派生自它，与 character_def 分立。sprite_definition 兼具两个基类。边界框槽位在 character_def 上为纯虚（+0x20），调用方经此分发。三处读取根定义（ID、注册类、把影片定义视为 character_def）均 [CHOSEN] 返回 0 或无。原版读到的是 0x10077FB0 清零、加载时可能填充的 movie_def_impl 成员（未定义） | SwiffPlayer.dll 的 character_def 表 0x100DF268 +0x20，构造函数 0x1007B5A0（sprite_definition）/ 0x10077FB0（movie_def_impl），0x1007F240、0x100A1F90、0x100759CF、0x10081911 | 已还原（所有者于 2026-11-13 选择 C1 (a)） | swf 对应测试 `Code/Tests/swf_iface_runtime.py`（iface 703，含新继承层次检查，确认 character_def 为抽象类、影片定义不属于 character_def、根定义不可转换），文本布局 62、字体光栅化 340、归档 703、位图缓存 416，离线弹窗 2/2 | macOS 2026-11-13，未映射定义的中止测试已移除，抽象的 character_def 无法实例化（原版 _purecall） |
| `External/gameswf/gameswf_impl.cpp:5308` | bind_class_prototype 以影片剪辑为类原型时创建实例，运行一次已注册的类，并以剪辑作为实例的 __proto__（测试 4、7、8 绿，9 为对照）。原版读取的剪辑构造函数字段属于无关的影片状态，仅由 super() 使用，[CHOSEN] 设为无 | SwiffPlayer.dll 0x10081870, 0x10081A12, 0x10081A7E | 已还原（原版实测），__constructor__ [CHOSEN] 设为无 | `Code/Tests/swf_proto_probe_runtime.cpp`（CTest `bf2_swf_proto_probe_check`，probe_all 和 probe1..9 必须显示与原版一致的方块） | 原版 1.50 探测 v2（67788e01，Boot Camp，`swf-proto-retail-20261113/v2-67788e01`），原生版 120/120，macOS 2026-11-13 |
| `External/gameswf/gameswf_render.cpp:35` | render_handler::set_depth 为纯虚函数。所有映像（macOS 或 MSVC）中唯一编译的 render_handler 子类是 SwiffRenderHandler（SwiffPlayer.h）。源码树没有上游后端源码（无 ogl/d3d/xbox 处理文件），三个 Windows 测试观察器均提供 set_depth | SwiffPlayer.dll 渲染接口 | 已还原（无剩余中止点） | 构建两个映像，swf 对应测试的观察器提供重写 | macOS 构建，2026-11-13 |

<a id="externalbfmeme-10"></a>

## External/BFMeme（10）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `External/BFMeme/NativeSavedDispatch.h:42` | 平台不变量（只限虚成员），并非原版代码，已改标 [ASSERT] | 平台层 | 已重新分类 | `bf2_meme_dispatch_check` 的死亡测试模式（属于 bf2_vtable_audit） | 虚表审计 139/0 |
| `External/BFMeme/Node.cpp:221` | Node +A0 对源码树中所有类默认使用 455410 返回 false，编辑节点仍用 7AA9B0。BfEditNodeInt 7AACF0 / PathNode 836A80 随各自的类提供 | BF2.exe 0x455410, 0x7AA9B0 | 已还原 | `Code/Tests/game_frontier_check.cpp`（CTest `bf2_game_frontier_check`，按需构建） | 16/16 项检查通过，macOS 2026-11-12 |
| `External/BFMeme/SliderNode.cpp:85` | SliderNode::streamProperties | BF2.exe 0x833660 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `External/BFMeme/SliderNode.cpp:88` | SliderNode::paint | BF2.exe 0x833B80 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `External/BFMeme/SliderNode.cpp:91` | SliderNode::update | BF2.exe 0x833C90 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `External/BFMeme/SliderNode.cpp:94` | SliderNode::updateSelf | BF2.exe 0x833810 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `External/BFMeme/SliderNode.cpp:97` | SliderNode::onEvent1 | BF2.exe 0x833900 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `External/BFMeme/SliderNode.cpp:101` | SliderNode::onEvent2 | BF2.exe 0x833A30 | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `External/BFMeme/SliderNode.cpp:104` | SliderNode::onEvent3 | BF2.exe 0x833A30 (shared) | 已还原 | `Code/Tests/slider_node_behaviour.cpp`（CTest `bf2_slider_node_check`，对应 `.cmd` 版本） | 88/88 项检查通过，macOS 2026-11-12 |
| `External/BFMeme/Stream.cpp:21` | getTreeClassType 即 dice::meme::Tree::getClassType。还原 Tree（12 字节，根节点、自有名称）、TreeNode（0x14，前项、后项、子项、父项），以及删除、属性、保存、加载遍历（通过 streamBool “Bool” 写入存在标记）、createNode/deleteNode/槽位 0x40。首次使用时发布（唯一调用方 streamTree 0x837F80） | BF2.exe 0x83C8C0..0x83D0F0，表 0x94F440/0x94F490，描述符 0x94F4D8 | 已还原 | `Code/Tests/game_frontier_check.cpp` 的 memeTree（描述符、创建、名称、保存标记、带链接的加载往返、属性、销毁数及截断加载） | 42/42 项检查通过，macOS 2026-11-12 |

<a id="sound-5"></a>

## 声音 Sound（5）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `Sound/BfSound.cpp:927` | BfSound::drawStats 将各行两次送到“DebugTextWriterFixed” +0x2C queueGroupColoured，先在 (1,1) 绘制黑色阴影，再在 (0,0) 绘制绿色文字。不检查写入器（与 AI DebugRenderer 一样使用本地带类型的 IDebugTextWriter） | BF2.exe 0x7E08D0 (0x7E0E0A..0x7E0E63) | 已还原 | `loopback.py --input-script sound-stats --client-env BF2_CLIENT_CONSOLE_FULL_ACCESS=1`（出生后执行 sound.showStats 1） | run-20261112-145111 绘出 23 行带阴影的绿色文字，0 FRONTIER |
| `Sound/BfSound.cpp:949` | BfSound::drawSoundSources 在各个正在播放的采样投影位置绘制 V/O/P 文字（裁剪体检查，黑色 +2、白色 +1）、蓝色 0.4 十字、最小/最大距离的蓝色和绿色圆以及红色速度线。ISoundEngine +0xB4 现返回 0x2C 字节的 PlayingSampleInfo 列表（原为 [CHOSEN] int） | BF2.exe 0x7E0E80，BF2Audio.dll 0x10004B80 不返回任何采样 | 已还原 | `sound-sources` 脚本，临时引擎补丁报告两个采样（原版始终没有） | run-20261112-155354 到达调试线和圆形绘制函数，在渲染组负责的 Metal 边界“unmapped render state 9 = 1”（D3DRS_SHADEMODE flat）中止，已报主会话 |
| `Sound/SoundEngine/OpenALSample.cpp:256` | 移除 bufferData 无解码器分支。原版 DLL 自带解码器，现要求使用随源码引入的 Vorbis 解码器，移除 bf2audio.cmd 的禁用选项 BF2AUDIO_NO_VORBIS 和 BF2AUDIO_WITH_VORBIS 条件编译 | BF2Audio.dll（静态链接 libvorbis） | 已移除（废弃的构建变体） | 所有启用声音的会话都解码原版 .ogg（环境音、指挥官语音），并通过 play-combat 检查 | 虚表审计 139/0，本批检查 |
| `Sound/SoundEngine/OpenALSample.cpp:382` | 移除 streamStart 无解码器分支（同 bufferData） | BF2Audio.dll | 已移除（废弃的构建变体） | 同 bufferData | 同 bufferData |
| `Sound/SoundEngine/SoundFile.cpp:346` | 移除 loadOgg 无解码器分支（同 bufferData） | BF2Audio.dll | 已移除（废弃的构建变体） | 同 bufferData | 同 bufferData |

<a id="animation-3"></a>

## 动画 Animation（3）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `Animation/BoneAnimation/ModuleBoneAnimation.cpp:463` | RagDollTemplate::writeConstraints（控制台 ragDoll.save）通过 io::File 向 ragDollConstraints.inc（模式 0，访问 2）为每个距离约束写一行 `ragDoll.addConstraint <boneA> <boneB> <length>`。与原版一致，计算并丢弃 getBoneDistance 结果 | ELF 0x8341110 (caller 0x8822215) | 已还原 | `loopback.py --ai-spawn-only --input-script ragdoll-debug --client-env BF2_CLIENT_CONSOLE_FULL_ACCESS=1` | run-20261112-154305 共 18 行（原版有 18 行 addConstraint）。第 5 批中，原版按相对文件名写入游戏的 mods/bf2，macOS 客户端禁止写入游戏安装目录，改用 @HOME@（clientDataDirectory），Windows/Linux 沿用原版写法。run-20261112-163003 写入 client-home/Library/Application Support/OpenBF2/ragdollconstraints.inc，client-root 下无写入 |
| `Animation/BoneAnimation/RagDoll.cpp:771` | RagDoll::drawDebugLine 将调试圆柱体（CID 81016）拉伸至起点与终点之间，粗细 0.002，通过 IID 80007 +0xF8 着色（带类型的本地接口）。ELF 中无调用方，BF2.exe 中无对应实现，按 ELF 保留 | ELF 0x8343F40 | 已还原 | 与下方 drawConstraints 共享 queueSegment | 同 drawConstraints |
| `Animation/BoneAnimation/RagDoll.cpp:778` | RagDoll::drawConstraints 将每个距离约束画成两个粒子之间的红色线段。只查询一次渲染器（BF2.exe 布局），不检查几何体 | BF2.exe 0x7E7160 (ELF 0x83458D0) | 已还原 | `ragdoll-debug` 脚本（ragDoll.drawConstraints 1，自杀或战斗产生布娃娃） | run-20261112-153837 中，已发布渲染器且存在 18 个约束，调用 400 多次，0 FRONTIER（临时探测已移除） |

<a id="physics-3"></a>

## 物理 Physics（3）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `Physics/MaterialManager.cpp:102` | removeMaterial 的 id >= 10000 时保留原版陷阱（__debugbreak / abort），不再标为未还原 | BF2.exe int3, ELF 0x810E990 abort | 原版陷阱 | `Code/Tests/game_frontier_check.cpp`（CTest `bf2_game_frontier_check`，按需构建）死亡测试 | 16/16 项检查通过，macOS 2026-11-12 |
| `Physics/MaterialManager.cpp:312` | setAttMaterial 的 id >= 10000 时保留原版陷阱 | BF2.exe 0x5ECB10 int3 | 原版陷阱 | `Code/Tests/game_frontier_check.cpp`（CTest `bf2_game_frontier_check`，按需构建）死亡测试 | 16/16 项检查通过，macOS 2026-11-12 |
| `Physics/MaterialManager.cpp:332` | setDefMaterial 的 id >= 10000 时保留原版陷阱 | BF2.exe int3 | 原版陷阱 | `Code/Tests/game_frontier_check.cpp`（CTest `bf2_game_frontier_check`，按需构建）死亡测试 | 16/16 项检查通过，macOS 2026-11-12 |

<a id="gamemain-3"></a>

## Game/Main（3）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `Game/Main/BF2ClientFrontiers.cpp:16` | hapticTarget_vslot0x4C 的六个目标为触觉反馈代码创建的 NovintHFX::IHapticEffect 对象（Stack::CreateNewEffect("CONSTANT", ConstantEffectParams, "ShakeForce", &target)，5A415C..5A41C5，清单 N2）。MainMenuLogic::activate 构造一个 NovintHFX::Vect3(0, 0, 0)，按原版顺序 0x9EBF00、F04、F08、F0C、EC8、ECC 调用各非空效果的 +0x4C（SetForce [INFERRED]）。现为 FalconDevice.cpp 的 `io::zeroHapticForceTargets`（[CHOSEN] 单独定义，因为所有平台都要构建 MainMenuLogic。POSIX 没有 Falcon 效果，函数体为空）。衔接文件已移除 | BF2.exe 0x4A3490..0x4A3535（使用处还有 4ED64E、5AB641、5ADDA5，N2） | 已还原。所有者于 2026-11-13 确认 Novint 边界，Windows x86 按原版直接静态导入，x64 和所有非 Windows 平台走无设备分支 | `Code/Tests/falcon_update_runtime.cpp`（CTest `bf2_falcon_update_check`，检查顺序、跳过空值、共享一个 Vect3），CTest `bf2_novint_msvc_x86_layout`（Vect3 24 字节） | 40/40 项检查通过，macOS 2026-11-13 |
| `Game/Main/BF2Engine.cpp:869` | 所有客户端构建均通过带类型的接口调用 GeometryTemplateManager::clear（已移除 POSIX 非静态分支） | BF2.exe ds:0x9A5578 +0x28 | 已还原 | 菜单退出检查（每次客户端关闭） | run-20261112 的 g7 检查 |
| `Game/Main/BF2Render.cpp:74` | BF2Render::render 的 VTune 起止逻辑。ds:0x9A5C6C 为 profilerClient，由 Core Module::init 从“Profiler”单例发布（PE 0x68CC83 写入，ELF 0x8ABBCA8）。按原版直接调用 +0x2C pauseVTune。同时还原 demo.cpp 的 begin/endMainLoop 中的 pauseVTune(false)（0x8141CF0 / 0x8142EB3） | BF2.exe 0x45342B / 0x4534DC | 已还原 | `loopback.py --play-demo <demo> --demo-config-line "demo.timedemo 1" --demo-config-line "demo.vtuneframe 1000" --demo-config-line "demo.vtunerendering 1\|0" --demo-config-line "demo.vtunerepeatcount 3"`（选第 1000 帧，因为第 30 帧仍在加载关卡，该段不渲染） | run-20261112-140744（rendering 1，三次渲染前后分别传入 false/true）及 run-20261112-140055（rendering 0，开始和结束调用 pauseVTune），0 FRONTIER，临时探测确认 |

<a id="gamegameclient-3"></a>

## Game/GameClient（3）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `Game/GameClient/GameClient.cpp:406` | GameClient::update 在光照贴图渲染节点上先执行 DistributedLightRenderer +0x28 update，若已建立的连接断开则退出（byte_9A7758）。同时还原整个类（BF2.exe 0x46B5B0..0x46C690，ELF 0x80C15A0..0x80C4300）和工厂条目。原版未注册节点开关选项 35，故已还原但在原版不可达 | BF2.exe 0x4D57B6..0x4D5806; 0x46BED0 | 已还原（原版不可达） | `Code/Tests/game_frontier_check.cpp` 的 distributedLightRenderer（工厂和身份、对象及地形队列、资源、数据块 4 内容、叠加文字、节点跟踪和报告），另有临时实机探测（启动时强制启用节点标志） | macOS 2026-11-12 检查通过 133/133。run-20261112-234332 在连接期间从 t60 开始绘制节点提示“Distributed lightmapGeneration in progress...connected to server”，0 FRONTIER。run-20261112-235048 断连后回到菜单（游戏关闭，同一会话后续更新不再到达该锁存状态）。探测代码已移除 |
| `Game/GameClient/GameClient.cpp:878` | GameClient::receive 经 PB_handlePacket(data, size, from)（Game/PunkBuster/PbGame.cpp）处理 PunkBuster 数据包。对于至少 8 字节的 ffffffff 数据报，除 S 2 G I Y B L 外的类型交给客户端衔接层（事件 0x0D），除 C 1 J 外的类型连同匹配玩家的索引交给服务端衔接层。同时还原 BF2 侧的 PB_* 函数（路径、版本、cl_punkbuster、文本、发送、PB_examineSetting）。移除 GAMECLIENT_FRONTIER 宏 | BF2.exe 0x4D4F43; 0x4D9DE0; PB_* 0x4D94D0..0x4DA49B | 已还原。所有者于 2026-11-13 确认 PunkBuster 边界，Windows 按原版动态加载 pbcl.dll，其他平台走未安装分支，使用模拟 DLL 测试 | `Code/Tests/punkbuster_game_runtime.cpp`（CTest `bf2_punkbuster_game_check`，模拟游戏、控制台及衔接入口），第 19 批起覆盖服务端玩家匹配（生成的 PlayerManager 桩） | macOS 2026-11-13，PunkBuster 客户端 42/42，PunkBuster 游戏 34/34，变异后两项均失败 |
| `Game/GameClient/GameClient.cpp:2486` | GameClient::handleDataBlock 在光照贴图渲染节点上处理数据块 4，调用 DistributedLightRenderer +0x24 performTraceObject(data, size) 后返回。原版不可达（同上文选项 35，发送数据块 4 的服务端部分归 srv） | BF2.exe 0x4D5FAE; 0x46B5B0 | 已还原（原版不可达） | `Code/Tests/game_frontier_check.cpp` 的 distributedLightRenderer（工厂和身份、对象及地形队列、资源、数据块 4 内容、叠加文字、节点跟踪和报告），performTraceObject 覆盖对象、地形、缺少对象及缺少生成器的任务 | 133/133 项检查通过，macOS 2026-11-12 |

<a id="gamelocalprofilemanager-2"></a>

## Game/LocalProfileManager（2）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `Game/LocalProfileManager.h:47` | LocalProfileManager PE+30, hasCurrentProfile(int): m_currentProfile != 0 | BF2.exe 0x4A7690 | 已还原 | `Code/Tests/game_frontier_check.cpp`（CTest `bf2_game_frontier_check`，按需构建） | 16/16 项检查通过，macOS 2026-11-12 |
| `Game/LocalProfileManager.h:48` | LocalProfileManager PE+34, slot34(int,int): true | BF2.exe 0x4553F0 (shared) | 已还原 | `Code/Tests/game_frontier_check.cpp`（CTest `bf2_game_frontier_check`，按需构建） | 16/16 项检查通过，macOS 2026-11-12 |

<a id="io-falcon--punkbuster-boundary-2"></a>

## IO（Falcon / PunkBuster 边界，2）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `IO/Input/FalconDevice.cpp:24` | dice::hfe::io::FalconDevice::updateCurrentState 包含采样循环（三个采样窗口内平滑的差值及输入延迟）、鼠标模式（StartMouse）或控制盒模式（按 HapticSettings 构造 ControlBoxEffectParams “BOX”/“ControlBox” 效果，含死区和转向灵敏度）、按键状态和轴缩放，包括原版对 `m_axisTravel[0..1]` 的第四次缩放。NovintHFX.h 现已声明效果类。44 槽虚表及 32 个新增导入名称均与 BF2.exe（虚表 0x9116E0，IAT）匹配 | BF2.exe 0x6A52A0（ELF 0x8499C80，编译时排除了循环） | 已还原。所有者于 2026-11-13 确认 Novint 边界，Windows x86 按原版直接静态导入，x64 和所有非 Windows 平台走无设备分支 | `Code/Tests/falcon_update_runtime.cpp`（CTest `bf2_falcon_update_check`，模拟 SDK，Windows 对应 `falcon_device_runtime.cmd`，使用原版 DLL），CTest `bf2_novint_msvc_x86_layout` | macOS 2026-11-13 检查通过 37/37，分别改动差值缩放、第四次缩放和捕获返回值后均失败 |
| `IO/Network/ProtocolLayer/NetClient.cpp:527` | handleConnectAccept 在服务器设置 PunkBuster 位时先执行 PbClientInitialize(0)，再执行 PbClientConnect()（事件 0x75）。客户端衔接代码（Game/PunkBuster/PbClient.cpp）按原版动态加载 pbcl.dll（先以 pbclnew.dll 覆盖 pbcl.dll，GetProcAddress 查询“ca”/“cb”），传入六个游戏回调并驱动它。DLL 缺失或平台为非 Windows 时（这些平台的库边界没有加载器且不访问文件），显示一次“PunkBuster Client Not Installed”并关闭 cl_punkbuster | BF2.exe 0x6BD461..0x6BD470，衔接代码 0x435900..0x436434，静态映像 ds:0x96E5A8 | 已还原。所有者于 2026-11-13 确认 PunkBuster 边界，Windows 按原版动态加载 pbcl.dll，其他平台走未安装分支，使用模拟 DLL 测试 | `Code/Tests/punkbuster_client_runtime.cpp`（CTest `bf2_punkbuster_client_check`，通过库边界使用模拟 pbcl.dll、模拟 PB_* 和服务端陷阱） | macOS 2026-11-13，PunkBuster 客户端 42/42，PunkBuster 游戏 34/34，变异后两项均失败 |

<a id="found-during-closure-not-a-frontier"></a>

## 处理过程中发现的其他事项（未标 [FRONTIER]）

严格规则也将静默遗漏计入在内（主会话，2026-11-13）。代码树中这些位置没有中止点，
因此上面的 `[FRONTIER]` 扫描没有列出它们。

| 缺口 | 内容 | 原版 | 计划 | 测试 | 证据 |
|---|---|---|---|---|---|
| N2，Novint 触觉反馈效果 | BF2.exe 中约 140 处由游戏系统驱动 NovintHFX 力反馈效果。代码树原本没有这些调用，也没有用 [FRONTIER] 中止点标明缺口。第 17 批完成 GameLogic::killPlayer（0x4ED340），本地玩家死亡时，死亡锁存之后的每条返回路径都会清零六项力反馈效果（8116e0f2）。MainMenuLogic::activate 的清零在第 16 批完成（fb97399e）。所有者先将余项移至 0.3.0，再调回 v0.2.0（2026-11-13）。现已完成 N2 第 1 至 4 批，覆盖 Soldier 构造、onEnter、onExit、FreeCamera、Camera ShakeForce、Soldier Recoil 和 CraftPhysics、RecoilPunch 包络（士兵与武器后坐力组件、装备包）、Damage 包络及载具 CraftPhysics。已覆盖全部 143 个记录位置，见下文“N2 实现”。仅限 Windows x86 Falcon | BF2.exe NovintHFX 导入项 0x87F674..0x87F7F0，调用点见下文 | 已完成（N2 第 1 至 4 批，在 winvm 上用 MSVC 检查） | bf2_falcon_update_check, bf2_soldier_haptic_profile_check, bf2_camera_shake_check, falcon_vtable_restore.cmd (winvm) | macOS 2026-11-13 |
| P1，BF2Engine 的 PunkBuster 部分 | 三处静默遗漏，标为 [CHOSEN] 但没有中止点。包括初始化时的 PbServerInitialize 和 mainConsole->setHandleCommandHook(HandleCommandHookPB)、HandleCommandHookPB（PB_SV_ 交给服务端处理，其他 PB_ 交给客户端处理，所有 PB_ 命令均返回 true，专用服务器 ELF 只有服务端分支），以及逐帧驱动（先执行客户端衔接代码，游戏作为服务器时再执行服务端衔接代码） | BF2.exe 0x40C9EB..0x40C9FD, 0x402FD0 (ELF 0x812E690), 0x40D5CB..0x40D5FE | 第 16 批已还原（[CHOSEN] 文件位置，为独立测试将钩子放在 Game/PunkBuster/PbCommandHook.cpp） | `bf2_punkbuster_client_check`（用两端的模拟实现检查路由） | macOS 2026-11-13 |
| Camera::handleUpdate (batch 21) | N2 期间发现 Camera 缺少自身的 handleUpdate，继承了 RotationalBundle 的实现。这处静默遗漏导致内部镜头四个滚转分量始终为零（没有速度、爆炸、附近载具震动或后坐力晃动），m_frameTime 从未推进（跟踪镜头录制会读取），乘员的自由镜头视角切换也从未运行。已还原 handleUpdate、updateCameraRecoil、updateCameraShake、updateCloseVehicleShake、翻译单元内部的 HeavyEnginePredicator / HeavyEngineForcePredicator，以及通过引用访问的调节常量和原版值。CameraTemplate 恢复原版构造默认值（震动灵敏度 0.1、起始和最大速度 0、弹跳、内部光照）。此前未配置震动速度的镜头会持续震动。BF2.exe 同一函数的 Novint ShakeForce 块归入 N2 | ELF 0x81DBA90、0x81DC1D0、0x81DC270、0x81DC550、0x81E00E0..0x81E0250，构造函数 0x81DE0C0。BF2.exe 0x5A3EA0、0x5A1A10、0x5A1A90、0x5A3830，构造函数 0x5A3210 | 已还原（第 21 批） | 实机探测（临时，未提交），脚本 `tools/macos/loopback/scripts/camshake-*.txt`。第 21 批中 `jeep_faav_PilotCamera` 读取起始值 20、最大值 30，速度超过 20 m/s 才出现速度震动，帧时钟正常推进。第 22 批验证后坐力（Karkand 的 `usapc_lav25_Driver_Camera`，每次射击一个正弦周期，峰值 0.179 = 0.6 × cameraRecoilSize 0.3）、爆炸震动（自己的手雷引起 explRoll 衰减，峰值约 1.56）、附近载具震动（Karkand Gasstation，Bot 登上装甲车时 HeavyEngineForcePredicator 项为 0.348，士兵镜头俯仰 +/-0.06）。未验证 HeavyEnginePredicator 项（质量 >= 10000，路径相同但阈值更高，两次尝试中均无如此重的有人载具进入 7 米以内）。已归档吉普车驾驶和手雷时段的前后截图。画面为一面墙及低于 20 m/s 的吉普车，无法显示滚转，因此以数值为证。回归测试 `bf2_camera_shake_check`（Code/Tests/camera_shake_runtime.cpp，实际 Camera.cpp、生成的模拟实现，引擎其余部分由 tools/macos/link_stubs.py 生成中止桩）覆盖后坐力、速度震动（起始和最大值、限幅、无范围、无物理）、爆炸衰减、两种邻近载具扫描（质量 10000 / 2000、可移动、有人、标志、距离、自身根对象、视角模式）、步行阶段和 handleUpdate（帧时钟、本地乘员、扫描间隔、flags & 4）。28/28 通过，11 项变异各自均使测试失败 | macOS 2026-11-13，运行 -161517..-164038（探测，第 21 批）、-170958/-171435/-172145/-172543/-173021（探测，第 22 批），截图 -173633/-174241、-174609/-175200、-175437/-175626（前后对照），检查 -164701（play-combat 0 FRONTIER）、-165401（菜单退出），demo_cycle -165537/-170047 通过 |
| 移交 srv，PunkBuster 服务端衔接代码 | 原为 Game/Main/StatusMonitor.cpp 内标注“OWNER: srv”的临时实现。转交 game 后在第 19 批还原，见下文“从 srv 转交 game 的事项” | BF2.exe 0x436440..0x437349 | 已还原（第 19 批） | 见下文 | 见下文 |

<a id="srv-items-reassigned-to-game-2026-11-13"></a>

## 从 srv 转交 game 的事项（2026-11-13）

处理完未还原边界后，主会话将以下事项从 srv 转交本组。其余 GameServer 内容仍由 srv 负责。

| 位置 | 内容 | 原版 | 状态 | 测试 | 证据 |
|---|---|---|---|---|---|
| `Core/Mutex.cpp` (batch 18) | POSIX 互斥量采用递归锁 [CHOSEN, not recovered]，主动偏离 Linux 原版映像（空属性，ELF 0x83D2CC0），选用 Windows 的临界区行为。语音服务器 Shutdown → ReleaseAllInstances 重复加锁（ELF 0x84EC920 → 0x84EC6CD），曾在 Darwin 默认互斥量上挂起。专用服务器退出不会进入该关闭流程（ELF 的 main 没有引擎关闭步骤），这符合原版行为。[CHOSEN, not recovered] 所有者于 2026-11-13 批准（代替关联议题），所有平台均采用原版 Windows 映像的 CRITICAL_SECTION 递归行为。Linux 原版非递归互斥量会在 CBF2VoipServer::Shutdown 中自锁。[PLATFORM] Linux 映像的原版缺陷在于 Mutex::Mutex（ELF 0x83D2CA0 / 0x83D2CE0）调用 pthread_mutex_init(p, NULL)，Shutdown（ELF 0x84EC900）在 0x84EC920 锁定 this+8，ReleaseAllInstances 又在 0x84EC6CD 重新加锁 | ELF 0x83D2CA0 / 0x83D2CE0 (init 0x83D2CC0), 0x84EC900 / 0x84EC920 / 0x84EC6CD | 主动采用差异行为，所有者于 2026-11-13 批准 | `bf2_mutex_check`（带看门狗的重复加锁），`bf2_voip_server_shutdown_check`（实际启停 CBF2VoipServer，旧互斥量退出码为 2） | macOS 2026-11-13，互斥量 5/5，语音服务器关闭 4/4，已合并 1994785c（MSVC x86/x64 均通过） |
| `Game/PunkBuster/PbServer.cpp` (batch 19) | 两个映像共用一份服务端衔接代码，包括 stPbSv（静态映像魔数 0x357AFE20、“PunkBuster Server”、reload 1、state 999，已断言 x86 偏移）、makefn（若用户目录与基础目录不同，则创建用户 pb 目录并从基础目录复制 pbsv/pbcl/pbag）、LoadServerDll（用 pbsvnew 替换 pbsv，保留 pbsvold，符号“sa”/“sb”）、AddPbEvent / ProcessPbEvents、五个游戏回调及全部导出入口（PbServerInitialize、PbSvAddEvent、PbSvAddStatEvent、PbServerTrapConsole、PbServerProcessEvents、PbServerForceProcess、PbServerCompleteCommand、PbPassConnectString、PbAuthClient、PbCaptureConsoleOutput、isPbSvEnabled、EnablePbSv、DisablePbSv）。按平台使用库名与路径（pbsv.dll、'\\'、chmod 0x180 / pbsv.so、'/'、0x1FF）。控制台捕获的一对值在 BF2.exe 中是全局变量（ds:0x99EF78/7C），在 ELF 中位于 pbsv +0x16C/+0x170。边界与客户端相同，Windows 沿用原版动态加载，其他平台的库边界没有加载器，引擎初始化走未安装分支（与原版一样，PB_outputText 依赖尚未创建的游戏，故丢弃通知，回环服务器日志没有 PunkBuster 行），关闭 sv_punkbuster，不接触 pb 目录中的任何文件 | BF2.exe 0x436440..0x437349、ds:0x96E758，ELF 0x84F6020..0x84F7340（含符号）、ds:0x8AC82A0 | 已还原 | `bf2_punkbuster_server_check` / `bf2_punkbuster_server_client_check`（经边界使用模拟 pbsv、临时 pb 目录、模拟 PB_*），`bf2_punkbuster_msvc_x86_layout` / `bf2_punkbuster_elf_x86_layout` | macOS 2026-11-13，两个映像均为 44/44，四项变异分别使检查失败。运行 run-20261113-144216（play-combat，0 FRONTIER）、-144546（菜单退出），demo_cycle -144613/-144722 通过 |
| `Game/PunkBuster/PbGame.cpp` (batch 19) | BF2 侧的 PB_* 函数现已在两个映像中构建。新增 PB_set_sv_punkbuster、PB_maxClients、PB_getPlayerInfo（姓名、CD-key 哈希、“ip:port”或“localhost”、“team=N”）、PB_issueConsoleCommand、PB_DropClient（PResult 0x22）、PB_sv_sendToClient、PB_get_sv_punkbusterInstalled。客户端返回 0 的回调是 PB_GlQuery（按 ELF 函数顺序推断 [INFERRED]）。专用服务器映像没有 PB_cl_sendToServer、PB_handlePacket 中的客户端转发或“team”设置，PB_homepath 读取 GSPunkBusterPath | BF2.exe 0x4D94D0..0x4DA49B; ELF 0x84F7340..0x84F8A90 | 已还原 | `bf2_punkbuster_game_check`（客户端）/ `bf2_punkbuster_game_dedicated_check`。从第 20 批起用生成的模拟 FileManager 覆盖 PB_set_sv_punkbuster、PB_get_sv_punkbusterInstalled 和 PB_set_cl_punkbuster（库缺失或存在） | macOS 2026-11-13，客户端 49/49，专用服务器 48/48，四项变异使各自的目标映像失败。第 20 批客户端 54/54、专用服务器 53/53，另两项变异使两侧均失败 |
| `Game/GameServer/GameServer.cpp` cdkey_auth_callback（第 19 批） | 已删除 `[FRONTIER]` punkBusterAuthClient 临时实现。PunkBuster 服务器上的授权客户端经 PbAuthClient(ip:port, 1, key hash) 检查，返回文本则以 PResult 34 踢出，返回 0 则准入 | ELF 0x80A4CB7 | 已还原 | 服务端衔接代码检查（有无认证钩子两种情况） | macOS 2026-11-13 |
| `Game/GameServer/GameServer.cpp` processReceivedPackets（第 19 批） | 恢复项目此前决定禁用的 PB 数据包投递。m_isPunkBusterEnabled 为真时，每个筛选出的 PunkBuster 数据报交给 PB_handlePacket(data, size, sender name)，随后释放 | ELF 0x80AA199 / 0x80AAC94 | 已还原 | 游戏检查（服务端玩家匹配） | macOS 2026-11-13 |
| `Game/GameServer/GameServer.cpp` init（第 19 批） | 内联的 pb/pbsv 文件检查恢复为调用 PB_get_sv_punkbusterInstalled | ELF 0x80A7500, BF2.exe 0x4CF940 | 已还原 | 游戏检查（PB_get_sv_punkbusterInstalled，第 20 批） | macOS 2026-11-13 |
| `Code/Build/build.cmd` (batch 20) | MSVC 专用服务器链接（bf2_w32ded）已排除 PbClient.cpp。客户端衔接代码仅用于 BF2.exe，所有调用方均在 `#if !DEDICATED` 下，CMake 已将其列入 bf2_client_only_sources（这是 build.cmd 唯一遗漏的条目） | BF2.exe 0x435900..0x436434（仅客户端） | 已修复 | 在 winvm 上链接 bf2_w32ded | 待协调者验证 |

<a id="n2-implementation-v020-was-the-030-handoff"></a>

### N2 实现（v0.2.0，原计划交接至 0.3.0）

剩余位置只在 Windows x86 且连接 Falcon 时有作用。创建设备效果前会检查设备（ds:0xA03940），
没有设备时力反馈效果始终为空。因此 x64 及非 Windows 平台保留原版设备为空的路径，
其中这些代码块不执行任何操作，当前也不会运行。

| PE 函数 | 位置数 | 内容 | 身份判定 |
|---|---|---|---|
| 0x5A3EA0 | 13 | 创建两项 CONSTANT “ShakeForce”效果（ds:0x9EBEC8/CC），将 HapticSettings +0x7C4..+0x7E4 乘以对象字段 +0x2EC/+0x34C/+0x354/+0x358，设置 Vect3(x, y, 0) | **Camera::handleUpdate**（虚表 0x8E7840 的槽位 +0xAC，构造函数 0x5A4F90，createObject 0x5A5610 new(0x360)，模板构造函数 0x5A3210 在 0x55EFC2 注册为“dice.hfe.world.ObjectTemplate.Camera”） |
| 0x63EC60 | 7 | 本地玩家在无父对象的对象中处理输入时清零六项效果，随后在服务端处理触发器 9 | **FreeCamera::handlePlayerInput**（虚表 0x8FE7D0 的槽位 +0xFC，构造函数 0x63EEC0，createObject 0x63F570 new(0x2F4)，模板构造函数 0x63DCD0 在 0x55F0BE 注册为“…ObjectTemplate.FreeCamera”） |
| 0x5AB490 | 8 | 清零效果并设置控制盒重建标记（ds:0x978FC8） | **Soldier::onExit()**（2026-11-13），Soldier 的 +0x154 处 IPlayerControlObject 虚表 0x8E7F80 的槽位 +0x2C（ELF 中 Soldier 次级基类位于偏移 0x13C，接口相同，无析构函数，因此索引相同）。通过模板锚点识别 Soldier，构造函数 0x5AC3A0 ← createObject 0x5F4840 new(0x3F0) ← 模板虚表 0x8F17C8 +0x50 ← 模板构造函数 0x5F4A90 ← 创建器 0x506DC4 “dice.hfe.world.ObjectTemplate.Soldier” |
| 0x5AC3A0 | 1 | 设置重建标记 | **Soldier::Soldier**（2026-11-13），上述 Soldier 锚点中的构造函数（基类构造函数 0x626E70，随后五次写入虚表） |
| 0x5AC9F0..0x5ADE5E | 8 | 重建标记及清零 | **Soldier::onEnter**（2026-11-13），单个函数（其中 int3 是内联调试断点，不是填充），经 +0x154 处虚表的 +0x28 槽位到达（`lea ecx, [edi - 0x154]`） |
| 0x5ADEA0..0x5AF5D9 (part) | 9 | “Recoil”恒定效果写入 ds:0x9EBF00 | **Soldier::handlePlayerInput**（2026-11-13），Soldier 主表槽位 63（ELF 的双槽析构函数后为槽位 64）。0x5ADF55 为提前返回点，函数体延续至 0x5AF5D9 |
| 0x5ADEA0..0x5AF5D9 (part) | 28 | “CraftPhysicsX/Y/Z”恒定效果写入 ds:0x9EBF04/08/0C | **Soldier::handlePlayerInput**（2026-11-13），与上一行是同一函数 |
| 0x5E28D0 | 6 | 装备包 / 扳手的“RecoilPunch”包络 | **GenericFireArm::postFire**（即 0x5E28D0，ret 0x1C 对应七个参数，该块为 +0x198 处 m_recoilComp->postFire 的 else 分支，ELF 为 +0x180）。早先的部分记录（2026-11-13）显示调用方为 0x5E3510，后者由 0x5E3ED0 调用。0x5E3ED0 是虚表 0x8ED768 的 +0xAC 槽位（和 PlayerControlObject 一样对应 handleUpdate）。构造函数为 0x5E4830 / 0x5E4DC0，0x5E4830 也是另一个类的基类构造函数，后者的模板虚表 0x8985B0 通过 0x540EB0 创建它。该模板在运行时（0x613D55）实例化，未经过注册字符串，因此当时类名尚未确定。0x5E2EA0 是参数对象的删除析构函数 |
| 0x5E5DA0 | 9 | “Damage”包络 | 2026-11-13 确认调用方是 **ServerGameLogic::giveDamage**（0x4E0B20，虚表 0x8AA9E8 的槽位 +0xE4，此处 PE 与 ELF 槽位一致。类注册为“dice.bf.serverGameLogic”，创建器 0x43734C new(0x37C)，构造函数 0x4E18E0）。辅助函数本身未命名 |
| 0x5FAA10 | 26 | “CraftPhysicsX/Y/Z”恒定效果 | **PlayerControlObject::handleUpdate**（2026-11-13），PE 中 PlayerControlObject 虚表 0x8F2430 的 +0xAC 槽位（构造函数 0x5F97D0 / 0x5FA210），由 GrapplingHookRopeContainer 继承（虚表 0x8EB9F8，引用 0x8EBAA4）。锚点为 GHRC 构造函数 0x5D4310 ← createObject 0x5D48D0 new(0x470) ← 模板虚表 0x8EBCE8 +0x50 ← 模板构造函数 0x5D44F0 ← 创建器 0x5072AA “ObjectTemplate.GrapplingHookRopeContainer”。ELF 中 GHRC 构造函数调用 PlayerControlObject 的构造函数，ELF +0xB0（析构函数后为 PE + 4）是 PlayerControlObject::handleUpdate，GHRC 与 PE 一样没有重写 |
| 0x6092B0 | 5 | “RecoilPunch”包络 | **SoldierBasedRecoilComp::postFire**（2026-11-13），组件 +0x10 处虚表 0x8F6138 的 +0x38 槽位（主表 0x8F61E4，createComponent 0x6090A0 → 构造函数 0x608F80，模板 SoldierBasedRecoilCompTemplate 虚表 0x8F6388，创建器 0x50767C “TemplateComponent.SoldierBasedRecoilComp”）。ELF 次级表 +0x38 为 SoldierBasedRecoilComp::postFire，是该区段唯一的重写。先前的“0x8F60F0 +0x80”是从模板基类虚表读取的同一地址 |
| 0x609F50 | 5 | 射击孔的“RecoilPunch”包络 | **WeaponBasedRecoilComp::postFire**（2026-11-13），组件 +0x10 处虚表 0x8F63E0 的 +0x38 槽位（主表 0x8F648C，createComponent 0x60A690 位于模板虚表 0x8F65DC +0x18，创建器 0x5076BB “TemplateComponent.WeaponBasedRecoilComp”）。ELF 次级表 +0x38 为 WeaponBasedRecoilComp::postFire |

在 mac/game-n2-impl 实现的内容（v0.2.0 划版后合入）如下。

- 17a 处理 Soldier 构造函数、onEnter、onExit 的配置切换和清零，以及 FreeCamera 的清零（bf2_soldier_haptic_profile_check）。
- 17b 将 0x5A3EA0 的 ShakeForce 块实现为 io::updateShakeForce，由 Camera::handleUpdate 针对本地乘员调用。
  bf2_falcon_update_check 检查创建、缩放分量、限值及其符号、士兵或载具选择。bf2_camera_shake_check 检查四个分量的传递。
- 17b 处理 Soldier::handlePlayerInput 的“Recoil”（io::updateRecoilForce + updateSoldierRecoilForce）
  和“CraftPhysics”（io::updateSoldierCraftPhysicsForce + updateSoldierCraftPhysics）代码块。
  检查为 bf2_falcon_update_check 和 bf2_soldier_haptic_profile_check。Soldier.cpp 内两处单行转交未测。
- 17b 处理 SoldierBasedRecoilComp::postFire（0x6092B0）和 WeaponBasedRecoilComp::postFire（0x609F50）的“RecoilPunch”包络，
  以及 serverGiveDamage 的“Damage”包络（0x5E5DA0）。对应 io::soldierRecoilPunch、io::weaponRecoilPunch、
  io::fireRecoilPunch 和 io::updateDamageForce（bf2_falcon_update_check）。三个调用点未测。
- 17b 处理装备包的“RecoilPunch”（0x5E28D0，现已确认为 GenericFireArm::postFire 中 m_recoilComp->postFire 的 else 分支）。
  对应 io::kitRecoilPunch（bf2_falcon_update_check），调用点未测。
- 17b 处理 PlayerControlObject::handleUpdate 的“CraftPhysics”（0x5FAC8C..0x5FBCDB），
  对应 updateVehicleCraftPhysics + io::updateVehicleCraftPhysicsForce，与士兵逻辑共用核心实现
  （bf2_falcon_update_check、bf2_soldier_haptic_profile_check）。调用点未测。

有效方法是沿模板锚点追踪。构造函数 → 它的 createObject（`new(size)` 加构造函数调用）→ 存放 createObject 的模板虚表槽位
→ 模板构造函数（写入虚表处）→ 用 new 创建模板的各类型创建器 → 压入`dice.hfe.world.ObjectTemplate.<Name>`的注册代码。
组件同样以 createComponent 名称注册。随后将 PE 虚表与 ELF 类虚表对齐。该批工具和笔记保存在仓库外，
包括 elfslot.py、vtmatch2.py、harvest2.py、pe2elf.txt，以及包含全部 143 个地址的 n2_sites.txt。
析构函数之后，ELF 索引 = PE 索引 + 1。

第二轮（2026-11-13，game 组，低优先级）已命名十项，另有两项仅完成一部分。临时工具 `anchor.py`
（构造函数 → createObject → 模板虚表 → 创建器 → 注册）已复制到 n2-tools 目录。
内联 `int3` 调试断点会在线性清单中分割函数。判定函数边界要结合 `ret` 和引用，不能依靠连续 int3。

以下方法没有奏效。按槽位数匹配时相邻 PE 虚表会合并。BF2_r.exe（2006）缺少触觉反馈代码。
ELF 编译时排除了相关代码和字符串。REA/Ghidra 的提供程序 JVM 启动失败。

SDK 还有以下接口待声明。ConstantEffectParams 和 EnvelopeEffectParams（与 ControlBox 同为 44 槽，原版导入名称在 IAT 中）、
Vect3 的 operator[] / operator= / operator* / Normalize，以及后续遇到的其余 IHapticEffect 槽位。

<a id="ai-1"></a>

## AI（1）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `AI/AIInterface/BFKnowledge/BFGame.cpp:106` | BFGame::getAISettingsFromGame 的专用服务器菜单分支。IGeneralSettings 和 ILocalProfileManager 现在在所有映像中声明（实现仍限客户端），两个映像均编译同一分支。专用服务器模块均未注册“GeneralSettings”，故该映像从不进入此分支。这是 AIInterface 最后一处 `BF2_AI_FRONTIER` 调用，已移除 AIFrontier.h 及四处无用的包含指令 | BF2.exe 0x815C50，bf2 0x83FED10（调用与槽位相同） | 已还原 | `Code/Tests/game_frontier_check.cpp` 的 bfGameMenuArm（无档案管理器或无档案、普通模式、sp1 强制 16、IAISettings 覆盖），专用服务器构建也编译该分支 | 143/143 项检查通过，macOS 2026-11-13 |

<a id="voipserver-9"></a>

## VoipServer（9）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `VoipServer/VoipDebug.cpp:78` | CDebugRoutingState::Start 打开 ./mods/bf2/Logs/Voip/VoipServerRouting_Instance_&lt;stamp&gt;.log，返回 bool，已在运行时返回 false | ELF 0x84F2800 | 已还原 | `Code/Tests/voip_debug_runtime.cpp`（CTest `bf2_voip_debug_check`，对应 `voip_debug_runtime.cmd`），回读日志文本 | 38/38 项检查通过，macOS 2026-11-12 |
| `VoipServer/VoipDebug.cpp:86` | CDebugRoutingState::OutputFullState 输出数据包名称、[ROUTING BLOCK]、[CLIENT TABLES]（按原版对会话 ID 键执行 inet_ntoa）、[OUTGOING CHANNEL TABLES]，返回 bool true | ELF 0x84F2BF0 | 已还原 | `Code/Tests/voip_debug_runtime.cpp`（CTest `bf2_voip_debug_check`，对应 `voip_debug_runtime.cmd`），回读日志文本 | 38/38 项检查通过，macOS 2026-11-12 |
| `VoipServer/VoipDebug.cpp:98` | CDebugRoutingState::OutputRDMismatch 输出单个玩家的新旧路由字节，返回 bool true | ELF 0x84F29A0 | 已还原 | `Code/Tests/voip_debug_runtime.cpp`（CTest `bf2_voip_debug_check`，对应 `voip_debug_runtime.cmd`），回读日志文本 | 38/38 项检查通过，macOS 2026-11-12 |
| `VoipServer/VoipDebug.cpp:117` | CDebugVoiceTrace::Start 使用 `VoiceTraffic_Player_<name\|NO NAME>_<id>_<stamp>.log`，返回 bool | ELF 0x84F3B60 | 已还原 | `Code/Tests/voip_debug_runtime.cpp`（CTest `bf2_voip_debug_check`，对应 `voip_debug_runtime.cmd`），回读日志文本 | 38/38 项检查通过，macOS 2026-11-12 |
| `VoipServer/VoipDebug.cpp:129` | CDebugVoiceTrace::Output 对跟踪连接收发的每帧写一行，帧字位于 length-4，超过 29999 帧后停止，返回 bool true | ELF 0x84F3D90 | 已还原 | `Code/Tests/voip_debug_runtime.cpp`（CTest `bf2_voip_debug_check`，对应 `voip_debug_runtime.cmd`），回读日志文本 | 38/38 项检查通过，macOS 2026-11-12 |
| `VoipServer/VoipDebug.cpp:134` | CDebugVoiceTrace::Reset 关闭并删除，清空三个字段（析构函数也如此，该类无虚表） | ELF 0x84F4100 / 0x84F3B00 | 已还原 | `Code/Tests/voip_debug_runtime.cpp`（CTest `bf2_voip_debug_check`，对应 `voip_debug_runtime.cmd`），回读日志文本 | 38/38 项检查通过，macOS 2026-11-12 |
| `VoipServer/VoipDebug.cpp:140` | CDebugVoiceTrace::Stop 在连接匹配时执行 Reset，返回 bool | ELF 0x84F3D60 | 已还原 | `Code/Tests/voip_debug_runtime.cpp`（CTest `bf2_voip_debug_check`，对应 `voip_debug_runtime.cmd`），回读日志文本 | 38/38 项检查通过，macOS 2026-11-12 |
| `VoipServer/VoipDebug.cpp:145` | CDebugVoiceTrace::IsRunning 检查 m_stream != 0 | ELF 0x84F40E0 | 已还原 | `Code/Tests/voip_debug_runtime.cpp`（CTest `bf2_voip_debug_check`，对应 `voip_debug_runtime.cmd`），回读日志文本 | 38/38 项检查通过，macOS 2026-11-12 |
| `VoipServer/VoipServerInstance.cpp:1010` | CBF2VoipServerInstance::HandlePacketDebugRoutingData 仅接受 1625 字节名称表（否则返回 -4），开始输出路由转储并复制名称 | ELF 0x84EFAB0 | 已还原 | `Code/Tests/voip_debug_runtime.cpp`（CTest `bf2_voip_debug_check`，对应 `voip_debug_runtime.cmd`），回读日志文本 | 38/38 项检查通过，macOS 2026-11-12 |

<a id="platformx87compat-1"></a>

## Platform/X87Compat（1）

| 位置 | 内容 | 原版 | 处理方式 | 测试 | 证据 |
|---|---|---|---|---|---|
| `Platform/X87Compat.h:42` | 当 GCC/Clang 的 long double 窄于 x87 扩展精度时选用软件 ExtendedFloat Real（BF2X87_SOFT_EXTENDED），避免中止。其他情况执行 static_assert，MSVC 除外（binary64 long double 是原版编译器语义，Windows 分支从不进入 bf2x87，MSVC 行为不变） | 平台层（原版为 x87） | 已还原 | `Code/Tests/game_frontier_check.cpp`（CTest `bf2_game_frontier_check`，按需构建），game_frontier_x87_narrow.cpp，__LDBL_MANT_DIG__=53 | 16/16 项检查通过，macOS 2026-11-12 |

<a id="follow-ups-after-v020"></a>

## v0.2.0 之后的跟进事项

- **核对 build.cmd 的专用服务器链接和 CMake 的客户端专用清单。** CMake 的 `bf2_client_only_sources` 列出 180 个文件，
  其中 108 个仍参与 build.cmd 对 bf2_w32ded 的诊断链接（全部 External/BFMeme、Menu/Bf2* 和 Hud*、
  LocalProfileManager*、ProfileManager、AudioSettings、DistributedLightRenderer）。
  目前这些文件没有造成未解析的外部符号。Game/VoipClient 和 PbClient 已排除（419ac8c7，第 20 批）。
  统一两份清单，并在改动前后各在 winvm 运行一次 build.cmd。此方案已于 2026-11-13 与协调者确认。
- **N2 调用点。** 每个 N2 代码块的逻辑均通过辅助函数接受测试（bf2_falcon_update_check、
  bf2_soldier_haptic_profile_check、bf2_camera_shake_check）。但 Soldier.cpp、SoldierBasedRecoilComp.cpp、
  WeaponBasedRecoilComp.cpp、GenericFireArm.cpp、GameLogicDamage.cpp 和 PlayerControlObject.cpp 内的单行转交
  仅与反汇编核对过。Camera 的转交已覆盖。
