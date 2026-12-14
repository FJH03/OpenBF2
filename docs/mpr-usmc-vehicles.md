# MPR 现代 USMC 载具对照

## 卡坎德

卡坎德的征服 16、32、64，合作 16 和单人 16 均给美方配置了以下三种地面载具。优先保留各图层的车位、阵营和重生时间，替换车位引用的模板。已交付的资源包和实机记录见[移植进度](mpr-asset-progress.md)。

| BF2 美方车位 | 选用的 PR 1.9 模板 | 选择依据 |
| --- | --- | --- |
| `USTNK_M1A2` | `us_tnk_m1a1_bf2` | 这是 BF2 的刷车名，MPR 全局将它绑定到 PR M1A1。PR 两型 Abrams 共用基础车体，各自挂载炮塔；M1A2 炮塔额外装有车长独立热像观察镜。卡坎德刷出 M1A1。 |
| `USJEP_HMMWV` | `us_jep_hmmwv` | M1025，有人机枪位。Muttrah City 2 合作 64 和 Khamisiyah 征服 64 的美方均有这款。Kunar Province 征服 64 的 `us_jep_hmmwv_uparmored` 是另一个 M1151 装甲车型。 |
| `USAPC_LAV25` | `us_apc_lav25_bf2` | Operation Barracuda 合作 64 的美方实际刷此 LAV-25 变体。该层同时有常规分席版 `us_apc_lav25`，适合另外设置独立炮手席的地图。 |

## 清扫行动合作模式的美军机场

清扫行动只提供 BF2All64 的 `gpm_coop/64` 合作布局。美军开局控制不可占领的机场，有九个 LAV-25 车位、F-18 和 F-15 各一个机位、AH-1Z 一个机位、UH-60 两个机位。部分岸边刷新点的名称带有 `Rib` 或 `SpdBoat`，实际配置为装甲车。

MEC 开局控制其余七个据点。美军占领控制中心后，`CPNAME_OC_64_controlcenter_HT` 的美方车位刷出 PR M1A2（`us_tnk_m1a2_bf2`），MEC 一侧保留 `RUTNK_T90`。燃料补给站和中东联合军机场的美军车位沿用 `USTNK_M1A2`，在 MPR 里刷出 M1A1。小型跑道的坦克位只给 MEC 配置了模板。

控制中心使用驾驶和主操作合席的合作版。PR 的 `us_tnk_m1a2_alt` 显示为 M1A2 Abrams TUSK，驾驶员和炮手分席。合作地图也能配置分席车型，判断座位布局应查看具体模板。

合作 64 的 23 处美军 LAV-25 模板引用（含开局机场 9 处）使用卡坎德已移植的 `mpr_us_lav25`，对应 PR 的 `us_apc_lav25_bf2`。地图挂载同一组 `vehicles_*.zip`，仅注册 LAV-25 的材料和无载具模式规则。MEC 的 23 处 `APC_BTR90` 引用统一刷出 BTR-80A。

地图沿用 BF2All64 的 40 个普通出生点、87 个对象刷新点和双方载具空投。美军空投使用 `Jeep_faav`。地图不挂载独立的 PR 飞机包。[地图安装与配置](../Mods/mpr/README.md#清扫行动合作模式)

## 中东联军的 BTR-80A

MPR 沿用 `APC_BTR90` 刷车名，通过全局包加载 PR 的 `mec_apc_btr80a_bf2`。车身使用 MEC 涂装，驾驶位兼操作位，另有七个乘客位。驾驶视角保留 PR 的水平和俯仰调节配置，乘客界面使用单独的 `41603`，与 LAV-25 分开。地图中的静态残骸仍沿用原有场景模型。

当前 Win64 地图库有 10 张地图、34 个图层共 121 处此类模板引用，均属于 MEC。下表按各图层的 `ObjectTemplate.setObjectTemplate` 累计。同一局只加载所选图层。

| 地图 | 图层数 | MEC 引用数 |
| --- | ---: | ---: |
| Operation Clean Sweep | 5 | 40 |
| Zatar Wetlands | 5 | 22 |
| Gulf of Oman | 2 | 13 |
| Strike at Karkand | 7 | 13 |
| Kubra Dam | 3 | 9 |
| Highway Tampa | 3 | 7 |
| Operation Harvest | 3 | 7 |
| Taraba Quarry | 3 | 6 |
| Mashtuur City | 1 | 2 |
| Sharqi Peninsula | 2 | 2 |

## 其他地图的替换顺序

| 顺序 | BF2 刷车点举例 | PR 模板与实际美方图层 | 接入选择 |
| --- | --- | --- | --- |
| 1 | Gulf of Oman 的 `BOAT_RIB` | `boat_rib_gpmg_m240b`，Muttrah City 2 征服 64。Pavlovsk Bay 征服 64 另有 `boat_rib_hmg_m2`。 | 在美方小艇刷车点选其中一种。原版 RIB 也供其他阵营使用，按地图和队号绑定。 |
| 2 | Gulf of Oman 的 `AHE_AH1Z`、`USTHE_UH60` | `us_ahe_ah1z`，Muttrah City 2 征服 64；`us_the_uh60`，Kunar Province 征服 64。 | 攻击直升机对照 AH-1，运输直升机对照 UH-60L。若按两栖地图的实际配机，则 Muttrah 的运输机为 `us_the_uh1n` 和 `us_the_mv22`。 |
| 3 | Wake Island 2007 的 `USAIR_F18`、`AIR_F35B` | `us_jet_f18c` 和 `us_jet_harrier`，Khamisiyah 征服 64。 | F/A-18 车位可换 PR 的 F/A-18C。保留短距起降任务时，AV-8B 是不同机型的候选，需按具体航母甲板选择。 |
| 4 | Dragon Valley 的 `USAAV_M6` | `us_aav_avenger`，Khamisiyah 征服 64。 | Avenger 与原版 M6 底盘不同，适用于明确要换防空车型的地图。 |

PR 还给现代陆战队配置了 AAVP7A1 两栖运兵车（`us_apc_aavp7a1`）、M35 后勤车（`us_trk_logistics`）和 M35 运输车（`us_trk_support`），均可查 Saaremaa 征服 64。它们适合在需要渡海、运兵或补给的地图单独设点。卡坎德的 `ATS_TOW`、`USART_LW155`、`US_BIPOD` 属于固定阵地或指挥官设施，各自保留独立的替换入口。

## 查找 PR 来源

地图目录为 `mods/pr/levels/<地图>/server.zip`。先读 `init.con` 及当前模式和层号引入的配置，确定现代陆战队所在队号；再读 `gamemodes/<模式>/<层号>/gameplayobjects.con`，按同一队号取刷车器的 `ObjectTemplate.setObjectTemplate`。例如 Khamisiyah 的 `gpm_cq/64` 会执行 `init_usmc.con`，把第二队设为 `us`。Operation Barracuda 的 `gpm_coop/64` 选 `us_sp`，该地图征服 32 则切到越战图层。

车辆主定义在 `mods/pr/content/objects_vehicles_server.zip` 的 `vehicles/land`、`vehicles/air`、`vehicles/sea`。外观变体和座位以选中模板的 `.con`、`.tweak` 为准。共享载具的 `us_` 前缀只能用于找文件，实际阵营归属取决于该地图层。
