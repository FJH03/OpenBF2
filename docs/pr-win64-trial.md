# PR 1.9 原版资源的 Win64 试挂

试挂目录为 `out/pr-1.9-win64-trial`。`mods/pr` 下的资源、地图、本地化、菜单和影片目录直接连到本机 `E:\PR 1.9\mods\pr`。试挂目录单独保存启动配置、少量脚本和 HUD 覆盖包。端口使用本机 `127.0.0.1:17869`，查询端口为 `31982`。

## 启动为什么中断

PR 1.9 原版游戏的 `rhooks.dll` 和 `_realitymemory` 扩展为 x86，Win64 客户端无法加载它们。PR 的脚本基于 CPython 2.7，这套 Win64 运行包嵌入的是 2.3.4。PR 的 HUD 在读取 `.con` 时就要求部分自定义数据已注册。当前客户端找不到这些数据时，`Bf2HudBuilder` 会报 `Failed setting cull on node` 并中止，地图加载还未开始。

`mods/pr/ServerArchives.con` 先挂载本地 HUD 覆盖包，其余文件从 PR 原版归档读取。目前拆掉的是以下依赖 PR 扩展的界面：

| 启动拦路点 | 缺失的数据 | 试挂中的处理 |
| --- | --- | --- |
| `TutorialSecondaryMenuHide` | `tutorial_menu_secondary_enabled` | 移除教程菜单遮罩和教程 HUD 的脚本入口。出血和相关全屏遮罩、复活提示也缺少注册，试挂时一并停用。 |
| `MilanTISHud` | `TisActive` | 停用 Milan、Kornet、TOW、Spike 及五种地面载具的热成像瞄具层，保留日间瞄具。Spike 的高低弹道提示也依赖未注册的 `MissileMode`。 |
| `AbilityBarFull` | `AbilityBarFull` | 去掉能力条满格时叠加的图片，保留读取 `AbilityBar` 的进度条和图标。 |
| `VehicleWeaponInfoPrimaryName`、`AmmoBackgroundWeaponInfoSecondaryName` | `PrimaryWeaponR/G/B/A`、`SecondaryWeaponR/G/B/A` | 去掉 PR 的弹药、武器名称和装填提示的动态着色，保留文字、弹量和显示条件。另从相关仪表去掉尚无数据的火控测距和弹道标记。 |
| `TimeToSpawnLabel` | `SpawnReady`、`SpawnBlock` | 保留引擎的复活倒计时，停用 PR 的复活限制提示、载具小队权限提示和由 PR 控制的 STD/ALT 装备面板。 |
| `AllChatDisabled` | `allchatdisabled` 等 PR 聊天和管理状态 | 保留普通聊天和计分板，停用 PR 的聊天限制提示、管理员通知、PR 套件请求、移交队长和挂机提示。 |

覆盖包还停用了 PR 专用的装填限制、站起限制、出血和补给提示。

## 地图加载

无窗口的 `+dedicated 1` 启动会跳过客户端 HUD。第一次用它加载 The Falklands 时，`bf2.init_module` 在导入 `game.realityinit` 时报告 `Bad magic number`。试挂把本地的 PR Python 目录移到 `mods/pr/python-pr27`，让引擎按原有的搜索顺序回退到 `mods/bf2/python`。这一步停用 PR 的游戏模式逻辑、配装限制和其他 Python 功能。地图和各阵营资源仍从 PR 归档读取。

The Falklands 和 Airfield 随后都在 `HeightmapCluster::getHeightmapInSector` 读到空地形网格。PR 的 A-10 单人变体脚本末尾缺少 `endRem`，轻机枪散布脚本末尾缺少 `endIf`。当前控制台按脚本深度复用解析状态，未闭合的块会影响随后同深度的地图初始化，包括分配地形网格的 `Heightdata.con`。`pr-win64-object-overlay.zip` 只补这两个结束标记，原版地图归档继续直接挂载。

使用 `bf2_w64ded.exe` 重跑后，The Falklands 的 `gpm_cq` 16 人层完成加载。运行中的 `GameServer::update` 读到 `m_loadState = 2`，本机查询端口也返回 `The Falklands`、`gpm_cq`、`pr`、`maxplayers=16` 与 `gamemode=openplaying`。这次服务端使用 BF2 自带的征服规则。

图形客户端还遇到主菜单的启动问题。原版 PR 的 `mainMenu.swf` 进入了 launcher 的离线登录流程，`loginOfflineAccount` 返回失败后，菜单主动调用 `quit`，没有向本机服务器发起连接。试挂用 `pr-win64-frontend-overlay.zip` 临时加载 BF2 的 `mainMenu.swf`，以便用 BF2 自己的本地档案和连接流程。这个覆盖只有一部前端菜单影片，游戏内 HUD 仍由 PR HUD 及上述覆盖包装载。

客户端随后连接本机专服并完成 The Falklands 加载。服务端连接状态达到 `4`，表示客户端已确认收到地图对象和小队数据。客户端记录了第一帧绘制，窗口显示了 Falklands 的部署地图。部署界面的装备栏仍空白，部分提示重叠并显示未翻译的 `PRLauncher` 文本键。出生及完整 PR 玩法仍待验证。

本轮从试挂目录运行下列命令，两个进程的 `USERPROFILE` 均指向该目录的 `profile`，客户端使用其中的本地档案 `PRLocal`。

```text
bf2_w64ded.exe +modPath mods/pr +noStatusMonitor 1 +loadLevel the_falklands +gameMode gpm_cq +maxPlayers 16 +port 17869 +config mods/pr/settings/serversettings.con
BF2.exe +modPath mods/pr +menu 1 +multi 1 +joinServer 127.0.0.1 +playerName PRLocal +fullscreen 0 +szx 1280 +szy 720 +restart 1 +port 17869
```

日志保存在试挂目录的 `pr-falklands-server-stderr.log` 和 `pr-falklands-client-stderr.log`。

## 阵营与默认套件

上面首次进图的试跑发生在控制台修复之前。随后在 `Code/BF2/IO/Console/Console.cpp` 应用了 PR 团队的两笔提交。`if` 和 `elseIf` 现在使用引擎的参数解析处理引号和变量，条件求值出错时沿用上游的分支处理。这让 `faction_init.con` 能匹配带引号的阵营名，也覆盖了地图初始化时 `v_arg1` 为空的情况。 [f1690bc](https://github.com/realitymod/OpenBF2/commit/f1690bc744ff04403f9cdd3f85aa5b50d165ea98) · [e146fc3](https://github.com/realitymod/OpenBF2/commit/e146fc3315591cfebc4a8d2e53e548a6f0eaefdb)

Win64 客户端和专服均已增量链接。复用上方的启动参数，分别将程序名换成 `BF2-PRConsole.exe` 和 `bf2_w64ded-PRConsole.exe`。本轮验证截至编译和链接，阵营和默认套件待进图确认。
