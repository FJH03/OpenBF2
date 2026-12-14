# MPR Win64 配置与菜单

这里保存 MPR 的模组描述、资源挂载顺序、卡坎德和清扫行动的图层描述、声音配置、Python 脚本和开房设置。
将这些文件按相对路径放入 Win64 运行目录的 `mods/mpr/`。启动时使用 `+modPath mods/mpr`。
个人档案、自动保存的 `Usersettings.con` 和生成的 `.pyc` 保留在本机。

运行还需要 BF2 基础资源和本地 MPR 资源包。[资源清单](assets.sha256) 记录了当前的
ZIP、地图预览和本地化文件，路径相对于 `mods/mpr/`。在有 `sha256sum` 的终端中，
从运行目录的 `mods/mpr/` 执行 `sha256sum -c <清单路径>` 可核对本地副本。
各资源包的用途见 [MPR 资产进度](../../docs/mpr-asset-progress.md)。

## 清扫行动合作模式

在合作模式选择清扫行动（Operation Clean Sweep）的 64 人布局。地图轮换写作 `mapList.append Operation_Clean_Sweep gpm_coop 64`。旧档案如果保存了该地图的合作 16 条目，请改为 64。模组默认轮换仍为卡坎德。

清扫行动使用 BF2All64 的林地迷彩设置，复用卡坎德的 PR 美军人物、七套标准配装和六套副配装。玩家除狙击手外都可选副配装，Bot 使用标准配装。MEC 保留原版配装。合作 64 的美军 LAV-25 使用卡坎德的 `mpr_us_lav25`。八个据点、出生点、车位和重生时间沿用 BF2All64，详见[美军机场](../../docs/mpr-usmc-vehicles.md#清扫行动合作模式的美军机场)。

美军占领控制中心后，原坦克位使用 PR 的 `us_tnk_m1a2_bf2`。燃料补给站和 MEC 机场继续使用 M1A1。只有清扫行动挂载 `content/levels/usmc/m1a2_*.zip`，其他地图沿用原配置。

地图包保留原版征服和单人图层，地形、导航和合作 64 预览来自 BF2All64。清扫行动合作 64 不挂载独立的 PR 飞机包。

MPR 使用本地地图描述，避免菜单通过 `importlevels` 重复列出原版合作 16。安装时一起放入 `mod.desc` 和 `Levels/`。新增 BF2 地图时，将对应的 `Levels/<地图名>/Info/<地图名>.desc` 复制到 MPR 同名目录，保留已有的自定义描述。

## 更新 MEC 的 BTR-80A

MPR 在原版资源之前挂载 `mpr_btr80a_server.zip` 和 `mpr_btr80a_client.zip`。所有 `APC_BTR90` 车位使用 PR 1.9 合作版 `mec_apc_btr80a_bf2`，保留原有队号、重生时间和无载具模式规则。驾驶位和七个乘客位各有独立的 AI 模板。地图范围见[载具对照](../../docs/mpr-usmc-vehicles.md#中东联军的-btr-80a)。

更新旧包时，按[资源清单](assets.sha256)同步车辆、界面、材质和本地化文件。BTR-80A 与美军共用的材质由 `mpr_rifle_materials.zip` 加载，美军载具包和配装包也要使用匹配版本。

## 调整步兵 Bot 赶路冲刺

在运行目录的 [AI/InfantrySprint.ai](AI/InfantrySprint.ai) 修改 `aiSettings.setInfantrySprint`。MPR 当前设置为 `15 3 30 5`，引擎默认值为 `20 7 55 20`。
四项依次为开始冲刺距离、停止冲刺距离（米）、开始冲刺体力、停止冲刺体力（百分数）。
下次加载有 Bot 的地图时生效。用法和范围见[模组配置指南](../../docs/mod-features.md#步兵赶路冲刺)。

## 步兵和载具资源

美军工兵两套配装都使用独立的 `mpr_wrench_AI`。美军和俄军装备的 AI 模板、美军地面载具的座位设置、受损特效和告警配置见 [MPR 资产进度](../../docs/mpr-asset-progress.md)。
烟幕需要支持遮挡判定的 Win64 引擎，具体参数见[模组配置指南](../../docs/mod-features.md#烟幕遮挡)。

## 更新战斗 HUD

英文主副配装按钮使用 `Localization/english/MprSpawnKits.utxt` 中的 `STD` 和 `ALT`。
旧版战斗 HUD 包如果缺少 LAV-25 轮盘布局，可在仓库根目录执行下列命令，输出文件须尚未创建。

```powershell
python Mods/mpr/patch_lav25_rose.py "D:/MPR-backup/mpr_combat_hud_server.zip" "out/mpr_combat_hud_server.zip"
```

把输出包放到运行目录的 `mods/mpr/` 下。补丁为 LAV-25 的队员、队长和指挥官轮盘保留外圈，
中心只显示专用按钮。已与清单匹配的包可直接使用。

## 生成中文菜单

从仓库根目录用 64 位 Python 3 运行。输入为扩容前的 MPR 中文菜单包。
输出目录须已存在，脚本不会覆盖已有文件。

```powershell
python Mods/mpr/patch_menu_128.py "D:/MPR-backup/mpr_chinese_menu.zip" "out/mpr_chinese_menu.zip"
```

脚本核对 `External/FlashMenu/mainMenu.swf` 的 SHA256 和七处原值，
将训练、单人模式的五个人数设置以及普通、合作开房页的人数滑块上限改为 128。
保留地图图层、加载和结算影片。校验通过后，将生成的 ZIP 放入独立运行目录的
`mods/mpr/`，保留原包备份。

| 内容 | 扩容前 SHA256 | 扩容后 SHA256 |
| --- | --- | --- |
| mainMenu.swf | `c88cf696ef72134a8c3ece4521531c9884f9a7a918706f578c319b8d986593e0` | `72eefcfdb504bc9dc6b6eb33609834ff06f892db2c55e20d86b8479039b7a3d0` |
| mpr_chinese_menu.zip | `ebe1bdfa3733cb2ca2f6d05a71a9c7218ebc4f5d5e73b882c9bdcd65db4e7246` | `63570af458f3310b24e3b1e0fea7fe0c163f8b47f10e9b070d1636fb58461cf5` |

不同压缩库可能生成不同的 ZIP 哈希。以解包后的 SWF 哈希为准。

## 应用配置

`[CHOSEN, not recovered]` 所有模式下真人和 Bot 共用 128 个位置，房主也占一个位置。
将 `Settings/` 下的两个文件放入运行目录的 `mods/mpr/Settings/`。
`sv.maxPlayers 128` 设置总上限，`sv.coopBotCount 128` 设置启用 AI 自动补位时的总人数目标。
`gpm_coop 64` 选择卡坎德 64 人布局。配置只监听本机，使用游戏端口 17867 和查询端口 31980。
启动前确认端口空闲，测试客户端与服务端使用相同游戏端口。16567 留给维护者。

合作模式下，`sv.coopBotRatio 50` 只平分 Bot 名额。1 名真人和 127 个 Bot 同场时，
一队分到 64 个 Bot，二队分到 63 个。真人加入哪一队会影响最终人数。
每方有 12 个六人小队，新增的第 10、11、12 队分别叫 Juliet、Kilo、Lima。
两边各 64 人时，每方可以全部编组。联机请使用匹配的重建版，原版客户端无法读取扩展的小队邀请。

卡坎德合作模式使用 16 人档的基础票数（100 比 110），与布局和在线人数无关。
`sv.ticketRatio 100` 保留基础票数，设为 200 则为 200 比 220。

切换到征服模式时，若要保留卡坎德的 64 人布局和 300 比 330 的基础票数，
在地图列表中写明 `mapList.append strike_at_karkand gpm_cq 64`。这不会限制总人数。
省略布局且服务器上限为 128 时，地图仍只能加载最大可用的 64 人布局，
但票数会取地图单独定义的 128 人档（150 比 250）。

已有档案可能覆盖默认配置。若要沿用 128 人设置，请核对档案中的
`GameServerSettings.setMaxPlayers 128`、`GameServerSettings.setCoopBotCount 128`、
`GeneralSettings.setMaxBots 128` 和 `GeneralSettings.setMaxBotsIncludeHumans 1`。
