# MPR 现代 USMC 载具对照

## 卡坎德

卡坎德的征服 16、32、64，合作 16 和单人 16 均给美方配置了以下三种地面载具。优先保留各图层的车位、阵营和重生时间，替换车位引用的模板。已交付的资源包和实机记录见[移植进度](mpr-asset-progress.md)。

| BF2 美方车位 | 选用的 PR 1.9 模板 | 选择依据 |
| --- | --- | --- |
| `USTNK_M1A2` | `us_tnk_m1a1_bf2` | 这是 BF2 的刷车名，MPR 全局将它绑定到 PR M1A1。PR 两型 Abrams 共用基础车体，各自挂载炮塔；M1A2 炮塔额外装有车长独立热像观察镜。卡坎德刷出 M1A1。 |
| `USJEP_HMMWV` | `us_jep_hmmwv` | M1025，有人机枪位。Muttrah City 2 合作 64 和 Khamisiyah 征服 64 的美方均有这款。Kunar Province 征服 64 的 `us_jep_hmmwv_uparmored` 是另一个 M1151 装甲车型。 |
| `USAPC_LAV25` | `us_apc_lav25_bf2` | Operation Barracuda 合作 64 的美方实际刷此 LAV-25 变体。该层同时有常规分席版 `us_apc_lav25`，适合另外设置独立炮手席的地图。 |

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
