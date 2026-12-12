# MPR 资产进度

MPR 在 OpenBF2 Win64 上移植 Project Reality（PR）1.9 的现代阵营，包括人物、装备、动画、音效和 HUD。二战和越战阵营、装备与地图图层均在移植范围之外。游戏流程与补给使用 BF2 1.50 的规则。

## 对局内的战斗 HUD

PR 1.9 把战斗 HUD 布局放在 `menu_server.zip` 的 `hud/hudsetup` 目录，图标、图集和字体由客户端载入。布局用 `hudBuilder` 创建控件，再把控件绑定到引擎提供的数据。例如，指南针读取人物朝向 `PlayerAngle`，炮塔指向读取 `VehicleTurretAngle`，各座位按本车模板的 `GuiIndex` 选择仪表。MPR 用同一机制显示自己的玩家、武器和载具数据。

`hudBuilder.createCompassNode` 的最后两个参数依次控制刻度循环和位置限位。步兵指南针沿用 PR 的 `1 0`。循环刻度的两端按像素取整，覆盖载具朝向的 ±180° 接缝。

炮塔指向沿用 PR 的 HUD 布局和图集。客户端按 PR 1.9 的做法把炮管相对车体的朝向取反后写入 `VehicleTurretAngle`，与 HUD 控件的旋转方向对应。[原版修复说明](retail-fixes.md#vehicle-hud-turret-indicator-follows-the-barrel)

| 对局场景 | 显示内容 |
| --- | --- |
| 步兵 | 底部指南针、体力、八格武器选择、射击模式与备用弹匣。使用弹匣的武器可按住主通讯轮盘键（默认 `Q`）约两秒查看当前弹匣余量。 |
| 载具 | 炮塔指向、乘员席位、主副武器及弹药。T-90、98 式、WZ551 和 LAV-25 使用对应的 PR 日间瞄具，部分飞机和防空车使用对应仪表。M1A1 的 `T` 轮盘中央使用 PR 的圆形热成像按钮。 |
| 战术信息 | 小地图、占点进度、聊天、计分板和通讯轮盘使用 PR 风格，读数和命令来自 MPR。语音名单沿用 BF2。 |

步兵通讯轮盘沿用 PR 1.9 的显示条件顺序。父节点先绑定 `RadioInterfaceShow`，再按 `GuiIndex` 为 SMAW 专用轮盘让位。松开 `Q` 时，按钮和文字随父节点一起关闭。

LAV-25 的 `GuiIndex` 40100、40101、40102 与 M1A1 使用同一套 `T` 轮盘布局。队员、队长和指挥官均保留普通外圈，中心只保留专用按钮。旧包更新步骤见 [MPR 配置与菜单](../Mods/mpr/README.md#更新战斗-hud)。

卡坎德的美军出生界面使用 PR 1.9 的「主」「副」按钮。特种、突击、补给、工兵、医护和反坦克六个槽有副套件。美军工兵和重反坦克以 PR 请求套件为准。美军重反的副套件使用 Predator，沿用 BF2 的 Predator 瞄具。MEC 使用 BF2 原版出生套件和武器预览。

英文按钮显示 `STD` 和 `ALT`。换队和回合重置时，客户端按服务端脚本的规则恢复主配装，保留本图可选的副套件。进入新地图时，HUD 先清空前一张图的配装可用标记和图标，再由新图的 `Init.con` 配置。未配置副套件的地图使用原版面板。

按钮沿用 PR 的 `rcon custom`、`rcon select` 和出生槽位命令。服务器按玩家、阵营和槽位保存选择，在出生时发放套件。客户端使用 `rhooks.dll` 原有的 HUD 变量名，卡坎德以原版 `initkit` 的参数顺序注册模板。关卡的 `MprKitPreload.con` 沿用 PR 的 `ObjectSpawner` 配置，在加载地图时预载每套副配装和它引用的武器模型。出生预览和局内武器选择栏分别加载各自的 DDS。美军副配装的 M4、M16A4 和 M249 从 MPR 自有路径读取与 PR 1.9 一致的枪声，以避开 BF2 档案里的同名 WAV。已核对档案挂载、套件模板、音效采样与 HUD 对应关系。音效和其余新增套件的实际操作待游戏内验证。

### 简体中文

Win64 日用包在“中文”语言下读取 `mods/mpr/Localization/chinese/`。主菜单、设置、加载、结算、地图和战斗 HUD 共用这套译文。热成像按钮使用 PR 1.9 的双行简体原文。BF2 和 PR 操作相同的项目优先沿用 PR 译文，BF2 独有词条从原中文转换。例如小队轮盘中的“请求炮击”和“请求载具空投”对应 MPR 实际发送的两条指令。

字体包以 PR 的中文字库为基础，为 MPR 的词条补齐字形。菜单包让原先使用内嵌西文字体的文本框也能读取本地化字体，沿用 BF2 的设置布局、字号和按钮操作。

## 载具武器限位

MPR 在 `ServerArchives.con` 中启用了炮管限位、本地主机换小队和兵种武器解锁。其他模组可按玩法单独开启每一项。[模组配置指南](mod-features.md)

MPR 的可动武器按武器、炮架和本车部件的 `col0` 碰撞面限位。压低炮管左右转动时，炮塔继续横转，炮管随升高的甲板自动抬到刚好能通过的位置。继续下压，炮管会随较低的甲板下降。达到俯仰机械限位、仍无法避开车身时，横转才停。共用瞄准控制的炮镜跟随炮管。

卡坎德的 Win64 专服实车测试中，M1A1 朝前能下压 9°，正后方需抬高约 5.9°。比对第三人称外形，最靠近后甲板的是炮根，此时炮管仍有约 11 厘米间隙。T-90 朝前能下压 5°，正后方仍能下压约 4.4°，最靠近后甲板的是炮管。新车型复用同一段引擎代码。

## 尸体穿戴装备

MPR 在 `ServerArchives.con` 中启用 `Vars.set corpse-kit-appearance 1`。士兵倒地后，头盔、背心和背包等穿戴装备随身体保留，地面装备包照常可拾取。复苏或尸体移除时会清除保留的外观。Win64 游戏内效果待验证。[模组配置指南](mod-features.md#在尸体上保留穿戴装备)

## 美国

### 美国海军陆战队（USMC）

PR 阵营标识为 `US`。

#### 人物、手模与地图迷彩

卡坎德（`Strike_at_Karkand`）的美方使用 PR 现代 USMC 的沙漠制服、头脸、第一人称手套和袖口。资源包收录 `pr_us_soldier1` 到 `pr_us_soldier6` 六个人物网格，第一人称和第三人称共用同一份网格。头盔、背心和背负装备来自独立的 `us_kits1`、`us_kits2` 网格。关卡服务端包声明两套网格，客户端包提供网格和沙漠、林地贴图。现有七个出生栏位使用其中五个人物，军官模型 6 随包收录。

| 卡坎德出生兵种 | PR 人物编号 | PR 穿戴装备 |
| --- | --- | --- |
| 特种兵 | 4 | Specialist |
| 狙击手 | 1 | Sniper |
| 突击兵 | 2 | Assault |
| 支援兵 | 3 | Support |
| 工兵 | 4 | Engineer |
| 医疗兵 | 5 | Medic |
| 反坦克兵 | 2 | AT |

PR 请求装备时会给当前人物换装。MPR 可以直接选狙击手、工兵和反坦克兵出生，分别沿用 PR 步枪兵、专勤兵和轻反坦克步枪兵的身体，再配对应兵种的穿戴装备。

**地图如何选迷彩**　PR 的库纳尔（`kunar_province`）在 `Init.con` 选择现代美海军陆战队并将 `textureManager.customTextureSuffix` 设为 `""`，读取基础沙漠贴图。萨雷马（`saaremaa`）设置 `"Woodland"`，读取同名的 `_woodland.dds`。这是全图设置，每张贴图各自查找对应后缀，缺少变体时使用基础贴图。编辑器使用同值的 `LevelSettings.CustomTextureSuffix`。

**接入其他地图**　卡坎德的地图包在 `ServerArchives.con` 和 `ClientArchives.con` 分别将 `content/levels/usmc/objects_server.zip`、`objects_client.zip` 挂到 `Objects`。地图的 `Init.con` 完成原有兵种分配后执行 `run /Objects/Kits/US/mpr_usmc_spawn.inc 2`，其中 `2` 是该图的美方队号。其他现代地图按需沿用这两个挂载和一条绑定命令，再按地图现有涂装选择后缀。当前仅卡坎德接入，林地贴图已随包收录。人物和手模已打包，待实机验收。

#### 武器

卡坎德的七个美方出生栏位按 PR 1.9 的 `kits/us/default/` 配装。下表列出各兵种的主武器和专用装备，模板名采用 PR 原名。MPR 为与 BF2 共用名称的物品另设模板，例如狙击手的 M9 使用 `mpr_m9_9mm`。七套都带战地敷料，并保留 BF2 的降落伞。

| 卡坎德出生兵种 | 主武器及 PR 模板 | 随身装备 |
| --- | --- | --- |
| 特种兵 | M4A1 ACOG `usrif_m4scope`、M1014 霰弹枪 `ussht_m1014` | M4 刺刀、工兵铲、M67 手榴弹、抓钩 `nsrif_grapplinghook`、小型 C4 |
| 狙击手 | M40A3 `ussni_m40a3`、M9 手枪 `USPIS_92FS` | KA-BAR、绊发照明弹、M18 紫色信号烟、望远镜 |
| 突击兵 | M16A4 ACOG 配 M203 `usrif_m16a4ugl` | M203 高爆弹 `usrgl_m16a4ugl`、烟雾弹 `usrgl_m16a4ugl_smoke`、KA-BAR、工兵铲 |
| 支援兵 | M249 ACOG `uslmg_m249acog`，展开脚架使用 `uslmg_m249acogdeployed` | KA-BAR、工兵铲、M83 烟雾弹 |
| 工兵 | M16A4 ACOG `usrif_m16a4_6` | M16 刺刀、扳手、反坦克地雷、大型和小型 C4 |
| 医疗兵 | M4A1 ACOG `usrif_m4scope` | M4 刺刀、医疗包、M83 烟雾弹、急救针 `epipen` |
| 反坦克兵 | M4A1 ACOG `usrif_m4scope_6`、SMAW | SMAW 标定枪 `usat_smaw_sight`、反装甲弹 `usat_smaw`、两用弹 `usat_smaw_hedp`、M4 刺刀、工兵铲 |

这七套使用 PR 的武器模型、动作、音效与选取图标。治疗、复苏和补给沿用 MPR 现有机制。医疗兵的伤员拖拽依赖 PR 医疗逻辑，当前未接入。工兵铲已接入，PR 消耗补给物资建造工事的流程尚未移植。给其他地图接入这些武器时，除人物所用的两个 `Objects` 包外，还要把同目录的 `common_server.zip` 挂到 `Common`，使地图的兵种绑定脚本能加载命中材质。

本轮七套装备已写入 Win64 日用包，尚未进游戏验证。早期曾在 BF2 的 `US_Medic` 栏位单独试用标准 M16A4 ACOG（`usrif_m16a4`），当时验证了第一人称模型、开镜和射击。该型号在 PR 配给步枪兵。

**后续职业。** PR 现代 USMC 另有十种默认职业。可优先接入机枪手的 M240G（`usmmg_m240gacog`）、精确射手的 Mk12 SPR（`usrif_mk12spr`）和轻反坦克步枪兵的 AT4（`uslat_at4`）。普通、反人员及轻反坦克步枪兵可复用标准 M16A4；军官和观察员可复用 M4A1，还需要各自的无线电和 SIMRAD。其余三种是防空兵、装甲乘员和飞行员。默认套装之外，机械瞄、EOTech 和消音型按 PR 各自的武器模型另行接入。

#### 载具

| 装备 | PR 模板 | MPR 接入位置 | 当前进度 |
| --- | --- | --- | --- |
| M1A1 Abrams 主战坦克 | `us_tnk_m1a1_bf2` | 覆盖原版美军坦克模板 `USTNK_M1A2`，沿用原版地图刷车点 | 已接入。已在 Win64 专服的卡坎德验证两席切换、同轴和车顶机枪实射，以及主炮变焦和三种弹药实射。 |
| LAV-25 轮式步兵战车 | `us_apc_lav25_bf2` | 卡坎德美方 `USAPC_LAV25` 刷车点改用 `mpr_us_lav25` | 已接入 PR 合作模式车型。驾驶员兼炮手，后舱四席。炮镜可切换日间和绿色热像，副开火操作 M240 同轴机枪。 |
| M1025 悍马机枪车 | `us_jep_hmmwv` | 卡坎德美方 `USJEP_HMMWV` 刷车点及指挥官载具空投改用 `mpr_us_hmmwv` | 已接入五席车型，车顶为有人操作的 M2 机枪，随车小型补给使用 MPR 原生机制。待 Win64 实车验收。 |

两车接入卡坎德的征服 16、32、64 人、合作 16、32、64 人和单人 16 人图层，沿用各图层配置里的刷车位置与重生时间。PR 来源、同车型变体和后续地图的替换顺序见[现代 USMC 载具对照](mpr-usmc-vehicles.md)。

车首、车尾使用原版 BF2 的上车位置。`F1` 是驾驶位，驾驶员同时操作主炮，右键发射 M240 同轴机枪。按 `F10` 切到车尾追尾视角，也可以按 `C` 循环切换视角。追尾相机沿用原版 M1A2 驾驶位的距离、俯角、瞄点偏移和跟随速度。`X` 仅在车内炮镜视角切换倍率，由 M1A1 的 `zoom.onlyZoomInCockpit` 配置启用。按 `1` 选穿甲弹、`2` 选破甲弹、`3` 选烟幕，武器栏使用 `MprTankHud.tai` 的弹种图标。炮镜使用 PR 准星与遮罩，测距使用 BF2 的原生功能。

`mpr_tank_server.zip` 中 `vehicles/land/ustnk_m1a2/ustnk_m1a2.tweak` 的穿甲弹 `weaponHud.hudName` 显示为 `M829A2 APFSDS`，匹配伊战初期背景；破甲弹仍显示 `M830A1 HEAT-MP`。此处只改显示名，弹药参数不变。

本地开局后先加入小队，在 M1A1 炮镜里按住 `T`。轮盘中央的圆钮使用 PR 的选中贴图和切换音效。中文标签第一行是“正常 / 热成像”，第二行是“白热”或“黑热”。日间状态下，左右键都能开启热成像。开启后左键回到日间，右键切换白热和黑热。同一局里关闭再打开会沿用上次极性。炮镜中的绿色热像由 MPR 现有的材质和着色器绘制，开关由本地主机的 `mpr_optics.py` 处理。

环境热像随同一个炮镜开关启用。地表保留近景和远景的纹理层次，去掉日间光照和阴影对比。天空、云层使用低热信号，日光眩光在热像时关闭。水面按波纹产生热像层次，草叶、树冠和树干以各自的贴图计算热像细节。这些 Win64 客户端着色器位于 `mpr_thermal_shaders_client.zip`，复用渲染器已有的雾色参数和热像后处理。地形热像覆盖 Shader Model 3 硬件上的高、中、低地形画质。Win64 D3DX 9.25 的 21 组效果编译已通过，实机画面对照待验证。

M1A1 给两种主炮弹分别绑定了 PR 1.9 的 AI 参数。穿甲弹优先用于重甲和舰船，破甲弹用于步兵和轻甲。机器人通过 `1`、`2` 槽位选择弹种。同轴 M240 由玩家操作，车顶 M2 使用独立炮手配置。两种主炮弹各带 20 发，装填配置均为前置等待 4 秒和装填 2 秒。已核对日用包内的 AI 配置，实射待验证。

LAV-25 炮手使用同一个 `T` 轮盘开关。热像开启时，炮镜显示 PR 的热像准星和激光点。按 `1` 选 M791 穿甲弹、`2` 选 M792 高爆弹、`3` 选 M90 烟幕。穿甲弹和高爆弹各有独立的 AI 模板，分别按 PR 的目标权重和射程选择。M90 按 PR 使用半遮蔽红外烟幕。两种炮弹对悍马车壳的命中材质倍率为 1.5。

MPR 的 HUD 移除了 BF2 通用武器和 M4 的四划线准星。武器专用瞄具、命中提示和装备操作图标仍按各自的 HUD 配置显示。工兵副配装的 M4 EOTech 开镜时切到 PR 的 HUD 索引 `3620`，由 `HudElementsEotech.con` 显示原版红色准星。

**导弹反制**　M1A1 和 LAV-25 沿用原版 AI 的威胁判断。AI 发出反制指令时，会用现有的 `3` 号烟幕发射器在有弹且就绪的情况下齐射一次，随后切回原武器。机器人和玩家共用发射器、弹量与冷却。玩家按 `3` 选烟幕，按 `X` 切换炮镜倍率。自动放烟的实机表现待验证。[模组配置指南](mod-features.md#让载具-ai-自动放烟)

本机 MPR 主机玩家可在小队列表直接换队、加入私人小队，并在重生前入队。满队有普通 AI 队员时，会让出一个位置给玩家。出生界面可选择当前兵种资源中已有的全部武器等级。副无线电沿用原版的小队与指挥官规则。

`F2` 是车顶 M2 机枪手席，左键开火。同轴机枪使用 PR 音效，车顶 M2 使用 PR 的模型和弹链，搭配 BF2 的弹体和 HUD。同轴和车顶机枪配置的就绪时间分别为 10 秒和 5 秒。

车体已补齐 PR 的默认装甲材质 `172`，HEAT 对该材质的溅射倍率为 `0.25`。顶部机枪座的正面碰撞映射使用装甲材质 `30`。已核对日用包内配置，Win64 本地主机也已用修正后的包载入卡坎德并显示地图。实车对射的扣血仍待验证。

### 美国陆军（US Army）

PR 阵营标识为 `USA`。暂无 MPR 接入记录。

**Abrams 型号与刷车名**　PR 1.9 的 M1A1、M1A2 使用同一个基础网格和碰撞模型 `us_tnk_m1a2`。两车各用自己的炮塔模板，M1A2 炮塔额外挂载车长独立热像观察镜 `us_tnk_m1a2_citv`。当前 MPR 全局用原版刷车名 `USTNK_M1A2` 注册 PR M1A1 配置，使用 M1A1 炮塔和车顶 M2 机枪塔。PR M1A2 尚无独立可刷出的模板。

## 俄罗斯

### 现代俄军人物与手模

卡坎德的征服 16、32、64 人、合作 16、32、64 人和单人 16 人图层均为 MEC 对 USMC。1 队使用 BF2 原版 MEC 名称、旗帜、语音和七套出生装备。俄军资源仍存放在本地资源包中，供其他地图使用。

客户端收录 PR 的六个完整人物网格 `pr_ru_soldier1` 至 `pr_ru_soldier6`、共用的穿戴网格 `ru_kits` 及其材质。六个模型各自包含第三人称身体和第一人称手臂。卡坎德使用默认贴图，另有 `Woodland` 和 `Snow` 贴图供其他地图使用。服务端包包含人物模板和穿戴网格的显示距离配置。

| PR 默认出生兵种 | PR 人物编号 |
| --- | --- |
| 军官 | 4 |
| 突击兵 | 6 |
| 步枪兵、支援兵 | 3 |
| 专勤兵 | 1 |
| 医疗兵、轻反坦克兵 | 2 |

编号 5 随包收录。狙击手使用 `pr_ru_soldier3_light`，反坦克兵使用 `pr_ru_soldier2_heavy`。两个 MPR 模板沿用相应的 PR 人物外观。

### 俄军出生装备资源

| 出生栏位 | 主武器和专用装备 |
| --- | --- |
| 特种兵 | AK-74M 1P78、RGO、攀爬钩、小型炸药 |
| 狙击手 | SV-98、马卡洛夫、MON-50、橙色信号烟、绊线照明弹、望远镜 |
| 突击兵 | 带镜 AK-74M、GP-25 榴弹与烟幕弹 |
| 支援兵 | 带镜 RPK-74M、架设版 RPK-74M、弹药包、RDG-2 |
| 工兵 | 机械瞄具 AK-74M、TM-62M、扳手、小型炸药 |
| 医疗兵 | AK-74M 1P78、医疗包、复苏针、RDG-2 |
| 反坦克兵 | AK-74M 1P78、RPG-26、RGO、RDG-2 |

俄军资源包还收录 AKS-74U、机械瞄具 GP-25 版本、SVD 及其架设版、PKP 和额外的烟幕与刺刀变体。七套出生装备使用 PR 的模型、贴图、动作、音效与图标。使用俄军的地图可通过 `mpr_ru_spawn.inc` 为指定队号绑定阵营和默认装备。

## 卡坎德合作 32／64 人

日用包从 BF2All64 迁入卡坎德的合作 32／64 人图层、AI 战略区、导航文件和菜单预览。两套图层分别有 7 和 9 个旗点，美军刷车点调用 MPR 的悍马和 LAV-25。来源见 [BF2All64 发布页](https://www.bf-games.net/downloads/2533/bf2-singleplayer-all-in-one-package.html) 和本地安装附带的 `readme_bf2all64.txt`。

同地图的 AI 图层共用 `AIPathFinding`。为匹配 BF2All64 导航数据，`StaticObjects.con` 省去一处建筑碰撞代理和两处铁路栏杆实例。主机菜单由本地 `Info/Strike_at_Karkand.desc` 提供新图层，默认轮换从合作 64 开始。专服已载入这两套合作图层，实际出生和寻路仍待验证。

所有模式默认共用 128 个位置（`[CHOSEN, not recovered]`）。`sv.maxPlayers` 控制真人和 Bot 合计上限。本地房主也占一个位置。地图轮换的 `gpm_coop 64` 选择卡坎德的 64 人布局，不限制房间人数。普通、合作开房页人数滑块上限以及训练、单人模式的默认人数均为 128。配置、菜单补丁和校验值见 [MPR Win64 的 128 人设置](../Mods/mpr/README.md)。

启用 AI 自动补位的对局按 `sv.coopBotCount` 和 `sv.maxPlayers` 中较小的值填充，默认两者都是 128。比如 8 名真人和 120 个 Bot 满员时，第 9 名真人加入前会移除一个 Bot。真人离开后，AI 在下一次更新补位。调低填充目标仍允许更多真人加入，直到达到房间上限。关闭 AI 的模式保留全部真人名额。

Win64 卡坎德专服实测使用本机端口 18993、查询端口 32993 和 `sv.numPlayersNeededToStart 0`。合作 64 图层运行 70 秒，正式客户端加入并进入地图加载。查询名单从 128 个 Bot 变为 1 名真人和 127 个 Bot，客户端断开后恢复到 128 个 Bot。征服 16 图层用 `+ai 1` 也填满 128，征服 64 图层关闭 AI 后保持空房。未验证 128 名真人并发、换图重连或语音。

## 本地资源包

当前 MPR 0.1 通过运行目录里的 `Start-MPR.cmd` 启动。本机资源包位于 `out/win64-stock-menu-20261208-212827/mods/mpr/`。仓库的 [Mods/mpr](../Mods/mpr/README.md) 保存配置、脚本和[资源清单](../Mods/mpr/assets.sha256)，加载顺序见 [ServerArchives.con](../Mods/mpr/ServerArchives.con) 和 [ClientArchives.con](../Mods/mpr/ClientArchives.con)。

| 用途 | 资源包 |
| --- | --- |
| 对局内战斗 HUD 布局、图集和字体 | `mpr_combat_hud_server.zip`、`mpr_combat_hud_client.zip`、`mpr_combat_hud_fonts.zip` |
| 简体中文文本、菜单和字库 | `Localization/chinese/*.utxt`、`mpr_chinese_menu.zip`、`mpr_chinese_fonts.zip` |
| 卡坎德现代 USMC 人物、手模、穿戴装备及七套武器 | `content/levels/usmc/objects_server.zip`、`content/levels/usmc/objects_client.zip`、`content/levels/usmc/common_server.zip`。地图挂载见 `Levels/Strike_at_Karkand/server.zip` |
| 现代 USMC 武器图标及 SMAW 瞄具轮盘 | `mpr_usmc_weapon_hud_client.zip`、`mpr_usmc_weapon_hud_server.zip` |
| 卡坎德 USMC 的 LAV-25 与 M1025 模型、车辆配置和公共资源 | `content/levels/usmc/vehicles_client.zip`、`content/levels/usmc/vehicles_server.zip`、`content/levels/usmc/vehicles_common.zip` |
| LAV-25 与 M1025 的车辆 HUD 图像 | `mpr_usmc_vehicles_hud_client.zip` |
| 俄军人物、手模、武器和实体旗帜 | `content/levels/ru/objects_server.zip`、`content/levels/ru/objects_client.zip`、`content/levels/ru/common_server.zip` |
| 俄军武器、旗帜 HUD 图像和英文阵营名称 | `mpr_ru_weapon_hud_client.zip`、`Localization/english/MprRussia.utxt` |
| 早期 M16A4 ACOG 和沿用的模型贴图、动作与图标 | `mpr_weapons_server.zip`、`mpr_weapons_client.zip`、`mpr_weapon_hud.zip` |
| M1A1 车体、炮塔和主炮 | `mpr_tank_server.zip`、`mpr_tank_client.zip` |
| M1A1 炮镜、弹种图标与烟幕 | `mpr_tank_menu_server.zip`、`mpr_tank_menu_client.zip`、`mpr_tank_smoke_server.zip`、`mpr_tank_smoke_client.zip` |
| M1A1 和 LAV-25 自动烟幕 | `mpr_tank_server.zip` 的 `ustnk_m1a2.tweak` 中配置 `us_tnk_m1a1_SmokeLauncher`，`content/levels/usmc/vehicles_server.zip` 的 `mpr_us_lav25.tweak` 中配置 `mpr_lav25_SmokeLauncher`。 |
| M1A1 和 LAV-25 炮手热成像 | `mpr_comm_hud.zip` 和战斗 HUD 包提供轮盘与准星。`mpr_optics_server.zip`、`mpr_thermal_shaders_client.zip`、`python/mpr_optics.py` 处理切换与渲染。中英文标签在 `Localization/<语言>/MprOptics.utxt`，音效在 `Common/Sound/ModGameSounds.con` 中注册。 |
| 步枪与坦克共用的命中材质覆盖 | `mpr_rifle_materials.zip` |

这些 ZIP 是本机运行产物，位于 Git 忽略的 `out` 目录。
