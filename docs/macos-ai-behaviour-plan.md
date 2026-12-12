<a id="ai-behaviour-plan-recovering-the-behaviour-and-action-plan-system-plan"></a>

# ai-behaviour-plan 行为与行动计划系统还原方案（规划）

分支 `mac/ai-behaviour-plan`（从 `mac-metal` 的 7b4399c 创建）。此阶段只做规划与清点，不写引擎代码，不构建。
目标是拆分任务，便于多个代理并行还原机器人行为系统而无需编辑同一文件。

机器可读输出未提交。可用下列工具重新生成，本文数字均来自这些输出。

* `macos-ai-behaviour-functions.csv` 含 2,984 个函数。列依次为 ELF 地址、大小、指令数、绑定、编译单元、
  类、族、任务包、可达性、min_tier、阶段、源码树状态及解码后的符号名。
* `macos-ai-behaviour-classes.csv` 含 300 个类。列包括族、任务包、可达性、函数及指令数、所属编译单元、
  建议文件、基类（取自 typeinfo）、虚函数表地址及字数、`operator new` 分配大小、构造及析构函数，
  以及每个类使用的其他类（行为、源码树内、其他）。
* `tools/macos/ai_behaviour_inventory.py <libaidll.so> <workdir> <functions.csv> <classes.csv>`
  环境变量 `TREE=Code/BF2` 增加源码树状态列，`EXT=1` 列出最小集合对外部的调用，
  `VT=ClassA,ClassB` 逐槽输出虚函数表。工具将 `objdump -t/-d/-R` 的结果缓存到 `<workdir>`（使用 `out/re`），约耗时 30 秒。

<a id="1-evidence-and-method"></a>

## 1. 证据和方法

* 主要依据是 `$BF2_LINUX_SERVER_DIR/bin/ia-32/libaidll.so`（Linux 1.5.3153，ia-32，带符号）。
  从 `objdump -t`（`F .text`）取得函数，从 `objdump -d` 统计指令数量，局部 `.Lnnn` 标签保留在所属函数内。
  类来自解码后的名称。虚函数表为 `_ZTV` 对象，通过 `R_386_32` 和 `R_386_RELATIVE` 重定位解析槽位。
  基类来自 `__si/__vmi_class_type_info` 类型信息。对象大小来自 `movl $N,(%esp); call _Znwj` 后紧接构造函数调用的指令序列。
* 编译单元来自 FILE 符号。文件范围在静态初始化器处结束，
  起点为 `_GLOBAL__I_<first symbol>` 中指名的符号。按 GCC 3 的放置方式，紧随文件初始化器的弱函数（linkonce）归属该文件。
  位于编译单元首个符号之前的强函数来自没有 FILE 符号的文件，即没有静态初始化器的文件（23 个类，见下文）。
* 源码目录取自两个映像内的字符串（断言与 `__FILE__`），包括
  `AI/AIDLL/AI/AIBotActionPlan/`（BAPANotifyBot、BAPConLineOfFire、BAPWrapperWeapon）、
  `AIBotBehaviourPattern/`（BBPFire2d、BBPFire2dDriver、BBPFireInfantery、BBPHeliFire3d）、
  `AIBotBehaviour/`（BBTakeCoverInfantry，以及 BBChange 和 VehicleUrgencyCalculator 的匿名命名空间）
  和 `AIPlanInterpreter/`（BAPInterpreter、BAPDebugger、ControlFunctions、InfanteryControl、CarControl、
  TankControl、EntryMoveToMedium*、EntryPlaneMoveToDirection）。PE 字符串为 `C:\dice\Projects\BF2Branches\Patch_1_50\Code\BF2\AI\AIDLL\AI\...`。
  各目录内按字母顺序链接，印证了编译单元名称。
* 与 PE（`AIDLL.dll`）交叉核对。PE 中没有这些类的 RTTI（整个文件仅有 3 个 `@dice@@` 类型名）。
  注册名称集合与 ELF 完全相同，两者各有 101 条 `BB*`/`BBP*`/`BAPST*` 字符串，毫无差异。
  涉及 x87 和 ABI 的逐函数 PE 比对留给各任务包进行。
* 可达性使用快速类型分析，沿直接调用追踪。
  当已到达的函数调用某个类的构造函数时，将该类视为已实例化，
  随即将所有虚函数槽位、构造和析构函数都视为可达。
  起点为 `BotMain::planExecution/decisionMaking/pre-/postPlanExecution`、`BAPInterpreter` 的加载函数及 `.ai` 内容构造的类（见第 6 节）。
  局限在于不追踪函数指针调用，只通过函数指针构造的类会显示为不可达。
  内容映射来自发行文件，因此仅覆盖 `mods/bf2` 使用的部分。
* 判断“源码树中已有”时，在 `Code/BF2` 下扫描 `Class::method(` 定义及 `BF2_AI_FRONTIER` 名称。
  这是一种适合规划的启发式方法，不能作为验收条件。

<a id="2-inventory"></a>

## 2. 清单

共选取 2,984 个函数，包括从 `BAPAAimAt.cpp` 到 `TankControl.cpp` 的编译单元、`BotBehaviourManager.cpp` 和 `PrettyPrinter.cpp`，
以及下表各族的所有类。其中 526 个由编译器或 STL 生成（472 个静态初始化器和 `__tcf`、
54 个 `std::` 实例化，约 10.2k 条指令），无需手工还原。
剩余 **2,458 个函数、297k 条指令，分布于 300 个类**（290 个有虚函数表）。
ai-nav 先前估计的“约 1,700 个”只统计了 BAP/BBP 族，
本次还计入 BB*、Entry*、*Control 辅助函数和工厂。

| 族 | 类（示例） | 函数数 | 指令数 |
| --- | --- | ---: | ---: |
| core | BotScript, BAPStatement, BAPAction, BAPCondition, BAPBoleanOp/And/Or/Not, BAPConTrue/False/Time/Iteration/SharedCondition, BAPVariable<T>, BotScriptVariable, BAPContext, PlanInterpreter, BAPInterpreter, PlanGenerator, BAPEntry | 119 | 4,479 |
| flow | BAPCombinerSerial/Parallel, BAPFlowCIf/While/Wait/End | 82 | 3,866 |
| action | 62 个 BAPA*（MoveTo*、AimAt*、Look*、Trigger*、SoldierPose 等） | 543 | 24,321 |
| condition | 58 BAPCon*/BAPCCon* | 368 | 13,406 |
| wrapper | BAPInfoWrapper, BAPIW*, BAPIC*, BAPWrapper* | 105 | 6,159 |
| behaviour | BotBehaviour + 26 BB* | 216 | 43,158 |
| pattern | PlanGenerator/BBPPattern + 37 BBP* | 303 | 127,213 |
| urge | UrgeCurve, UCConstant/Linear/XInverse | 20 | 308 |
| entry | BAPEntry + 44 Entry* | 309 | 23,345 |
| control | Boat/Car/Heli/Plane/Tank/CommonControls（另含 InfanteryControl、MouseControl、ControlFunctions 中的自由函数） | 31（另约 60 个自由函数） | 16,939 |
| factory | BotBehaviourManager + 26 个 `BBCreateFunction*`（Main） | 38 | 14,910 |
| debug | BAPDebugger、BotScriptDebugger、PrettyPrinter | 33 | 3,418 |

大部分代码集中在行为模式中。仅 `BBPFireInfantery::createPlanInternal`（ELF 0x2650F0）就有 18,046 条指令（76 KB），
整个 BBPFireInfantery 类有 31,112 条指令。

<a id="core-class-facts-for-the-skeleton-from-the-elf"></a>

### 框架所需的核心类信息（来自 ELF）

| 类 | 基类 | 虚函数表（字数） | new | 备注 |
| --- | --- | --- | --- | --- |
| BotScript | - | 0x4B77D8 (3) | - | `+0 execute(Bot*, bool&, bool&)` 为纯虚函数，D1、D0。内联。 |
| BAPStatement | BotScript | 0x4BA240 (8) | - | execute、D1、D0、`getControls` +0x0C、`getId` +0x10（纯虚）、`hasDefault` +0x14（纯虚）、`debug(DebugLevel, string&)` +0x18、`streamSelf(ostream&) const` +0x1C |
| BAPAction | BAPStatement | 0x4B8000 (8) | - | 内联 |
| BAPCombiner | BAPStatement | 0x4B9080 (9) | - | 新增 `addStatement(BAPStatement*)` +0x20 |
| BAPFlowControl | BAPStatement | 仅有 typeinfo | - | BAPFlowCIf/While/Wait/End 的基类 |
| BAPCondition | - | 0x4BA1C8 (5) | - | `evaluate(Bot*)` +0、`getConditionType() const` +4、`streamSelf` +8、D1、D0（析构函数不在首位） |
| BAPBoleanOp | BAPCondition | 0x4B9E60 (6) | - | 新增 `addCondition(BAPCondition*)` +0x14 |
| BAPVariable<T> | BotScriptVariable | 例如 `<bool>` 0x4BBD38 (2) | - | T 取自 {bool, int, unsigned, float, Vec3, WeaponInfo*}，内联 |
| PlanInterpreter | - | 0x4BCA60 (3) | - | D1、D0、`execute(BotScript*, Bot*, bool&, bool&)` +8 纯虚 |
| BAPInterpreter | PlanInterpreter | 0x4BCA48 (3) | 0x10 | 构造函数 (int)，`addEntry(BAPEntry*)`、`addEntry(BotLodLevel, BAPEntry*)`、`removeEntry`、`activateEntry(BAPStatementType, BotLodLevel)` |
| BAPEntry | - | 0x4BCBE0 (4) | - | D1、D0、`execute(BotScript*, Bot*, bool&, bool&)`、`getTargetId()`（源码树中已有） |
| PlanGenerator | - | 0x4BC420 (6) | - | D1、D0、四个纯虚槽位 |
| BBPPattern | PlanGenerator | 0x4BC400 (6) | - | `createPlan(Bot*)` +8 纯虚、`isInitiated` +0xC、`unInit` +0x10、`forceInitiated` +0x14（具体模式另加 `getType()` +0x18） |
| UrgencyGenerator | - | 0x4B6E80 (10) | - | 源码树中已有（ai-nav） |
| BotBehaviour | UrgencyGenerator | 0x4BB580 (13) | - | 构造函数 `(float*, UrgeCurve*, int)` 0x225250，`reset` +0x24、`calculateUrgency(Bot*, bool, float)` +0x28 纯虚、`generatePlan(Bot*)` +0x2C、`isAplicable(Information*, Bot*)` +0x30。BBFire 新增两个槽位（共 15 个字） |
| UrgeCurve | - | 0x4BB5E0 (3) | - | D1、D0、`calculate(float)`，UCConstant 8、UCLinear 0xC、UCXInverse 0x14 字节 |
| BAPAComponentSoldierPose | - | 0x4B7AE0 (16) | - | BAPAMoveTo 的次级基类（BAPAMoveTo 的虚表共 40 个字，第二部分位于 +0x58） |

从 `new` 得到的大小界限为 BBIdle 0x30、BBMoveTo 和 BBAvoid 0x24、BBFire 0x40、BBFireInfantery 0x44、
BBPIdleInfantery 0xC、BBPFireInfantery 0x34、BAPCombinerSerial 0x24、BAPCombinerParallel 0x2C、
BAPFlowCIf 0x2C、BAPFlowCEnd 0x1C、BAPATrigger 0x30、BAPWrapperAiming 0xA8、BAPIWFire 0x34、
EntryInfanteryMoveTo 4、BotBehaviourManager 0x34。其他类见类清单 CSV。

从 `getId`/`getConditionType`/`getType` 的函数体读取了以下类型 ID 枚举。

* `BAPStatementType`（`BAPStatement::getId`，0..44）包括 CombinerParallel 0、CombinerSerial 1、
  FlowCEnd 2, If 3, Wait 4, While 5, AimAt/AimAt3d 6, MoveTo/MoveTo3d 7, MoveToDirection/3dDirection 8,
  MoveToObject/3dObject 9, MoveAwayFrom3dObject 10, Trigger 11, TriggerContinously 12, Idle 13,
  ResetControls 14, InfoWrapper 15, AimingWrapper 16, FinishedWrapper 17, WeaponWrapper 18,
  LookAtWrapper 19, Sense 20, OverrideSensingAgent 21, PlaceC4 22, Look 23, Turn 24, Roll3d 25,
  SoldierPose 26、UpdateVehicle 27、ChangeWeapon 28、ICChangeVehicle 29、（任何类都未使用 30）、
  ICTurnLock 31, Evaluate 32, NotifyBot 33, PhysicsEnable 34, SetSensingAgentFocus 35,
  MergeSoldierInputs 36, SendRadioMessage 37, Debug 38, ForgetTarget 39, UseFlareOnMissileLock 40,
  RunOverObject 41、HonkHorn 42、EvaluateCondition 43、Revive 44。
  `.ai` 文件使用 44 个 `BAPST*` 名称。
* `BAPConditionType`（0..58）包括 LookDeviation 0、Precision 1、Precision3d 2、BombPrecision3d 3、
  And 4、EndOfPath 5、False 6、…、TriggerableActive 58。完整清单见 CSV 的 `getConditionType` 行。
  有三个 ID 被多个类共用。PointInFront 和 ObjectInFront 均为 23，
  ValidAiming、ValidPitchAiming 和 ValidYawAiming 均为 32。
* `BotLodLevel` 在 `.ai` 文件中写作 `Full`/`Medium`，是 `activateDefaultInterpreter`/`addInterpreterEntry` 的第三个参数。

`BAPInterpreter::execute`（0x2A99D0，209 条指令）的流程如下。

1. 若 `bot->vtbl[+0x118]()` 返回真，则设置 ok=true、failed=false 并返回 1。
2. 否则读取 `id = script->getId()`（+0x10）和 `lod = bot->vtbl[+0xC]()`。
3. 若 64 位掩码中编号为 `id` 的位已设置（掩码为 `this+8[lod]`，由 `activateEntry` 设置），则调用 `entries = this+0xC[id][lod]`。
   条目非空时运行 `BAPEntry::execute`。没有条目时则执行语句自身的 `execute(bot, ok, failed)`（槽位 0）。

掩码和条目表由 `aiSettings.activateDefaultInterpreter` 及 `addInterpreterEntry` 填充。

<a id="files-without-a-file-symbol-propose-class-named-files"></a>

### 没有 FILE 符号的文件（建议使用类名命名）

以下 23 个类所在编译单元没有静态初始化器，因此文件名缺乏直接证据。
它们是 BAPAEvaluate、BAPAIdle、BAPASense、BAPASoldierPose、BAPFlowCEnd、BAPFlowCWait、
BAPConIteration、BAPConSharedCondition、BAPConTime、BAPConObjectManDown、BAPConTotalAmmo、
BAPConWeaponHeat、BAPConWeaponMagAmmo、BAPConWeaponTotalAmmo、BAPConAnd、BAPBoleanOp、BAPConNot、
BAPConOr、BAPIWRoam、BAPContext、BAPWrapperWeapon、UCConstant、UrgeCurve，另有 IPIControlInfo（AIKnowledge）。
建议各用 `<Class>.cpp`，文件名标注 `[INFERRED]`。
另有二十个类仅包含弱符号（内联）函数，位于头文件中，包括 BotScript、BAPAction、BAPCombiner、
BAPBoleanOp、BAPConTrue/False、BAPConOpLessThan<float>、BAPVariable<T>、BotScriptVariable、
PlanGenerator、PlanInterpreter、BAPEntry、BBPGotoWaypoint、BotScriptDebugger、UrgeCurve，
以及 `BBCreateFunction*`（位于 `Main/BotBehaviourManager.cpp` 的匿名命名空间）。
有证据支持的多类编译单元包括 `UCLinear.cpp`（UrgeCurve、UCConstant、UCLinear）、`BBPGotoWaypoints2d/3d/Boat/Infantery.cpp`（类名为 `BBPGotoWaypoint2d/3d/Boat/Soldier`）、
`BBPPattern.cpp`（另含 PlanGenerator）、`BAPInterpreter.cpp`（另含 PlanInterpreter）、`BAPDebugger.cpp`（另含 BotScriptDebugger）。

CSV 的 `proposed_file` 列列出每个类对应的文件。
新增代码放到 `Code/BF2/AI/AIDLL/AI/{AIBotActionPlan, AIBotBehaviourPattern}/`（新目录）以及 `AIBotBehaviour/` 和 `AIPlanInterpreter/`（已有目录，目前由 ai-nav 负责）。

<a id="3-runtime-model-and-reachability-order"></a>

## 3. 运行模型与可达顺序

加载时，`ai/aibehaviours.ai` 通过 `AIConsole`/`AISettings`（Main，由 ai-main 负责）运行。

* `setVehicleBehaviour` 先经过 `BotBehaviourManager::create`，再调用 `BBCreateFunction<X>::operator()`。每个创建函数都执行 `new BB<X>(..., new BBP<Y>(id))`。
  通过一串字符串比较选择行为模式。
* `addInterpreterEntry`/`activateDefaultInterpreter` 先进入 `AISettings`，再进入 `BAPInterpreter::addEntry/activateEntry`。解释器来自 `AISettings::preparePlanInterpreterPool`（0x3BFDE0）。
* `Entry*` 对象在 `AIConsole::AIConsole`（0x383470）中构造，由 `getBAPEntryFromName`（0x392610）查找。
  一共有 44 个 Entry 类，内容文件用到了其中 41 个的名称。

因此，对每一种载具类型，内容文件中指名的全部行为及模式都在地图加载时、
任何机器人出生之前构造。目前这些控制台命令仍处在未实现边界或尚未注册
（ai-main 正在等待 `BAPInterpreter`，见 `coord/ai-requests.md`）。

机器人的逻辑帧流程如下。

1. `BotMain::decisionMaking`（0x1893D0）通过 `UrgencyMerger::updateActiveUrgency`（0x1B5A40，源码树中已有）计算机器人所在载具每种行为的紧迫度。
   该循环为每个生成器调用 `updateActiveUrgency`（+0x10）。在 BotBehaviour 中，这会执行 `calculateUrgency`（+0x28，各 BB 类自有实现），
   并通过 `isAplicable`（+0x30）过滤信息。
2. 随后选择一种行为，调用 `generatePlan`（+0x2C）和 `getChosenGenerator`（+0x20），再由此调用 `BBP*::createPlan`（+0x08）。
   这会建立由 Combiner 和 FlowC 节点、BAPA* 动作及 BAPCon* 条件组成的 BAP 树。
3. 通过 `setPlan` 存储该树（BotMain +116，`m_activePlan`）。
4. `BotMain::planExecution`（0x188B90）对活动计划调用 `PlanInterpreter::execute`（+8），经由 `BAPInterpreter`（BotMain +144）执行。
5. 解释器分派给 `Entry*::execute`（载具特有的控制逻辑，使用 `*Control` 辅助函数和 `IPIControlInfo`），或分派给语句自身的 `execute`。
   组合器递归进入子节点，条件根据机器人、感知和知识求值。
6. `SensingAgent` 的模式（AIBot，ai-bot）使用 BAPALook、BAPALookAtObject、BAPALookInDir、
   BAPAMergeSoldierInputs、BAPAResetControls、BAPATriggerContinously 及 BAPCombinerParallel 构建自己的小型计划。

每个决策逻辑帧都对载具的全部行为评分。因此，即使最终只选择 Idle、MoveTo 和 Fire，
所有步兵行为的紧迫度代码也都处于逻辑帧路径上。`generatePlan` 仅对选中的行为运行。

按可达性分层（CSV 的 `reach` + `min_tier` + `phase`，仅统计需手工还原的函数）。

| 层级 | 内容 | 函数数 | 指令数 |
| --- | --- | ---: | ---: |
| min / stand-move | 逻辑帧含 BBIdle+BBPIdleInfantery、BBMoveTo+BBPGotoWaypointSoldier、13 个步兵条目、BAPInterpreter、UC* | 467 | 30.6k |
| min / shoot | 增加 BBFireInfantery+BBPFireInfantery | 399 | 54.0k |
| infantry | 其余 9 种步兵行为（Avoid、MedicAssist、BridgeRepair、C4、DefuseMines、Change、Revive、Random、Triggerable）及其模式 | 299 | 56.4k |
| vehicle | 所有其他内容（Tank、Plane、Boat、Car、LandingCraft、Heli、Fixed 等） | 530 | 99.9k |
| sensing | 仅从 SensingAgent 可达（BAPALookInDir） | 10 | 0.3k |
| unreached | TakeCover 族（无内容使用）、BBPFire2dDriver、Roam、Suicide、CallForMedic、调试器、PrettyPrinter 及未使用的语句和条件 | ~480 | ~43k |

各任务包中“加载阶段”的函数共约 40k 条指令，包括内容行为、模式和条目的构造及析构函数、工厂和解释器注册。
首个逻辑帧前必须具备这些实现，因为地图加载时 aibehaviours.ai 会构造全部对象。

<a id="needed-for-bots-stand-move-and-shoot-minimum-set"></a>

### 实现“机器人站立、移动和射击”所需的最小集合

* 加载需要 `BBCreateFunctionIdle/MoveTo/FireInfantery`（以及内容调用的所有其他创建函数，M），AISettings/AIConsole 的解释器及行为命令（M），
  BAPInterpreter 的添加和激活（A），内容使用的每个 BB/BBP 类的构造及析构函数
  （D、E、F、G 的里程碑 1，约 26k 条指令），以及 UC*（A）。
* 站立和移动逻辑帧需要 BotBehaviour、BBPPattern、BAPStatement/Condition、组合器和流程节点、
  BAPConAnd/Or/Not/Shared/Time（A），BBIdle、BBMoveTo、BBPIdle、BBPIdleInfantery、
  BBPIdle2d/3d 的 `init`、BBPGotoWaypoint、BBPGotoWaypointSoldier（D），
  13 个步兵条目与 InfanteryControl、MouseControl、ControlFunctions（B），
  BAPAMoveTo、MoveToFinding、MoveToObject、MoveToObjectFinding、ComponentSoldierPose、
  SoldierPose、ResetControls、Trigger、SetSensingAgentFocus、InfoWrapper、IWIdle、IWMoveTo、
  BAPConObjectMoved、BAPConPosition、BAPConWeaponIsZoomed（C）。
* 射击逻辑帧需要 BBFire（`calculateUrgency` 2,089 条指令，`chooseWeapon` 1,258 条指令）、
  BBFireInfantery、BBPFire（D），BBPFireInfantery（E），
  AimAt*、Look*、MergeSoldierInputs、OverrideSensingAgent、ChangeWeapon、ForgetTarget、
  UseFlareOnMissileLock、EvaluateCondition、WrapperAiming/LookAt、IWFire、ICTurnLock、
  CConPrecision/LookDeviation 及 17 个武器或对象条件（C）。
* 其余 9 种步兵行为的紧迫度（F 里程碑 1，`calculateUrgency`/`isApplicable`/辅助函数约 10.9k 条指令）。
* 系统外依赖（其他代理负责，见 `EXT=1` 输出，“absent”表示在 `Code/BF2` 中没找到定义）。
  * ai-bot 负责 Aimer（7 个函数，含构造和析构函数、setTargetData、getFiringDirection、
    getStaticFiringDirection、getTurnPointForGrenade、getImpactPosition，源码树中没有 `Aimer.cpp`）。
    BotNavigation 的 `initPathfinding` 两个版本、`updatePath`、`updateLastPoint`、`setIsStuck`、`getSecondPoint`、`getLargestAngleDiff`、`getFirstPointBeyondDist`、`pointWithinObstacleRadius`。
    BotMain 的 `getPlanInterpreter`、`getHarmlessThrsh`、`setInvAttention`、`setHadPrecisionTimeStamp`、`Input::setInput`。BotSenses 的 `forgetObject`。
    SensingAgent 的 `insertPlanTarget/DirectionInformation`。SquadMember 的 `clearRequestAction`、`setIsIdle`、`isAtFormationSlot`、`getMaxSpeed`、`isAvoidingArtillery`。
    SquadManager 的 `shotsFired`、`isInArtilleryDangerZone`。SquadFormation 的 `shouldSquadMoveOut`。SquadCoordinator 的 `getValidSaPos`。
    CommunicationAgent 的 `enqueueRadioMessage`、`getReceivedMessages`、`confirmReceivedMessage`、`generalConfirmReceivedMessage`。还有动作间接调用的 BotMain/Bot 虚表槽位（此处不逐一列出）。
  * ai-nav 负责 IPIControlInfo（12 个访问器，含 get{Drive,Aim,Look}Controls、
    getLook{Horizontal,Vertical}Control、get{Proportional,Derivative,AngleSpeed}Constant、
    getCamera{BasePos,Transformation}、validateCameraDirection，文件没有 FILE 符号），
    IgnoreListPredicate 构造函数，CustomCurve（构造函数、析构函数和 `calculate`，源码树中有该文件，
    但缺少这三个函数，映像路径为 `AIUtils/CustomCurve.cpp`）及 `TraceUtils`。
  * ai-strategic 负责 AIStrategicArea 的 `getControlpointPos`、`isInside`。
  * 引擎或共用部分包括 `getSignedDiffAngleToDirXZ/YZ`（vector2dTools）、`Debug::Debug` 和 `operator<<(ostream&, PlayerInputMap)`。

<a id="4-packages"></a>

## 4. 任务包

所有计数均不含编译器生成的代码。用指令数（Insns）估算规模，此处大约每 3–5 条指令对应一行还原的 C++。

<a id="s0-skeleton-first-one-agent-everything-else-waits-for-it"></a>

### S0 框架（由一个代理先完成，其他任务均等待）

**已在 `mac/ai-s0-skeleton` 上完成，实际内容见第 8 节。**

目标是让每个类都存在、能链接，触及时按名称报告并中止，让各任务包在互不重叠的文件中填充函数体。
在清单工具之上编写生成器 `tools/macos/ai_behaviour_skeleton.py`，然后执行以下任务。

1. 编写基础头文件，按 ELF 构造函数为布局命名，包括 BotScript、BAPStatement、
   BAPAction、BAPCombiner、BAPFlowControl、BAPCondition、BAPBoleanOp、BAPVariable<T>、
   BotScriptVariable（从 `BAPContext.h` 移出）、PlanInterpreter、BAPInterpreter、PlanGenerator、BBPPattern、
   BotBehaviour、UrgeCurve（源码树已有，保留），以及 `AIBotActionPlan/BAPTypes.h`，其中包含 `BAPStatementType`、`BAPConditionType`、`BotLodLevel` 和模式的 `getType` ID。
   所有任务包都从这些类派生，必须保证完整。
2. 每个具体类一个头文件（全部 290 个带虚表的类）。
   虚函数声明遵循 ELF 虚表顺序，由生成器根据槽位转储生成。构造函数签名来自修饰名。
   在头文件注释中写明 `new` 大小和虚表地址。数据成员先以 `[UNRESOLVED]` 原始存储形式保留（`unsigned char m_raw[N - base]`），
   等负责的任务包命名。负责人可更改自己所负责类的成员名和类型。
   S0 完成后冻结基类布局，只能通过提出请求来变更。
3. 每个有证据支持的编译单元（文件扩展名 `.cpp`，由 `proposed_file` 指定）对应一个文件。
   每个非内联方法使用 `BF2_AI_FRONTIER("dice::hfe::ai::X::m")` 函数体。内联类（49 个函数，1.3k 条指令）在 S0 全部还原。
4. 在同一个提交中将所有新增 `.cpp` 加到三份源码清单，包括 `CMakeLists.txt`
   （第 223 行附近的清单及第 1275 行附近的 `bf2_aidll` 清单）和 `Code/Build/aidll.cmd`。
   **S0 之后各任务包不再编辑构建文件。** 需要新增文件的任务包向协调人提出请求。
5. 将 `AIPlanInterpreter/BAPEntries.cpp/.h` 拆为有证据支持的 `Entry*.cpp` 编译单元（每类一个）。
   已还原的函数体原样移动。
6. 添加检查工具 `tools/macos/ai_behaviour_vtables.py`，逐槽比对头文件中的虚函数顺序与 ELF 虚表转储。
   按需执行，不纳入构建。

验收要求为 `bf2_aidll` 和 `bf2` 可构建且严格链接（`-j2`），`bf2_vtable_audit` 持续通过，
290 个类全部通过虚表检查，环回服务器运行在原位置中止或推进至后续具名行为边界再中止。
预计约 300 个头文件及约 200 个 `.cpp` 桩文件，主要由工具生成。手工工作集中在约 15 个基类布局。

<a id="wave-1-parallel-after-s0-a-to-f"></a>

### 第 1 批（S0 后并行执行）A 至 F

| 任务包 | 范围（类） | 文件 | 函数数 | 指令数（最小集合或逻辑帧占比） | 负责目录 |
| --- | --- | --- | ---: | ---: | --- |
| **A 核心** | BotBehaviour, BBPPattern, BAPStatement, BAPCondition, BAPCombinerSerial/Parallel, BAPFlowCIf/While/Wait/End, BAPConAnd/Or/Not/SharedCondition/Time/Iteration, BAPInterpreter, BAPContext, UCConstant/Linear/XInverse, VehicleUrgencyCalculator | AIPlanInterpreter/{BAPInterpreter,BAPContext}.cpp, AIBotActionPlan/{BAPStatement,BAPCondition,BAPCombiner*,BAPFlowC*,BAPCon{And,Or,Not,SharedCondition,Time,Iteration}}.cpp, AIBotBehaviour/{BotBehaviour,UCLinear,UCXInverse,VehicleUrgencyCalculator}.cpp, AIBotBehaviourPattern/BBPPattern.cpp | 229 | 12.2k (8.6k) | 新目录及 ai-nav 的目录 |
| **B 条目** | 13 个步兵条目 (InfanteryMoveTo/ToObject/ToDirection/ResetControls, MoveToMediumSoldier, MoveToObjectMediumSoldier, InfoWrapper, Trigger, TriggerContinously, MouseTurretAimAt/LookAt, Sense, SoldierPose) + InfanteryControl, MouseControl, ControlFunctions | AIPlanInterpreter/Entry*.cpp (13), {InfanteryControl,MouseControl,ControlFunctions}.cpp | 130 | 10.3k (7.8k) | AIPlanInterpreter (来自 ai-nav) |
| **C 动作** | 最小集合中的 52 个 BAPA/BAPCon/BAPCCon/BAPWrapper/BAPIW/BAPIC 类（清单见 CSV 的 `C-actions` 包），优先处理 7 个 SensingAgent 相关类 | AIBotActionPlan/*.cpp（52 个文件） | 550 | 26.3k (24.7k) | 新目录 |
| **D 行为** | BBIdle, BBMoveTo, BBFire, BBFireInfantery; BBPIdle, BBPIdleInfantery, BBPIdle2d, BBPIdle3d, BBPGotoWaypoint, BBPGotoWaypointSoldier, BBPFire | AIBotBehaviour/{BBIdle,BBMoveTo,BBFire,BBFireInfantery}.cpp, AIBotBehaviourPattern/{BBPIdle,BBPIdleInfantery,BBPIdle2d,BBPIdle3d,BBPGotoWaypoints2d (仅基类),BBPGotoWaypointsInfantery,BBPFire}.cpp | 87 | 15.1k (11.7k) | 新目录 |
| **E 开火模式** | BBPFireInfantery (+Data, FiringState) | AIBotBehaviourPattern/BBPFireInfantery.cpp | 21 | 31.6k (31.3k) | 新目录 |
| **F 步兵** | 其余 9 种步兵行为、10 个模式及它们独有的 19 个动作、条件和包装器（CSV `F-infantry`）。里程碑 F.1 涵盖全部 BB 紧迫度代码及内容涉及的所有 BB/BBP 构造和析构函数，包括 G 的类（约 26k 条指令）。F.2 涵盖 `createPlan` 实现及其动作（约 32k） | AIBotBehaviour/BB{Avoid,MedicAssist,BridgeRepair,C4,DefuseMines,Change,Revive,Random,Triggerable}.cpp、AIBotBehaviourPattern/BBP{...}.cpp、19 个 AIBotActionPlan 文件。G 的 BB/BBP 文件仅处理构造和析构函数体（第 1 批结束时交给 G） | 338 | 55.1k | 新目录 |

`BBPGotoWaypoints2d.cpp` 包含内联基类 BBPGotoWaypoint（S0）及 BBPGotoWaypoint2d（G）。
D 不修改该文件的任何函数。`BBPIdle2d/3d` 移交 D，因为 `BBPIdleInfantery::createPlan` 直接调用它们的 `init`。

各任务包的验收条件如下。

* A 的各单元行为符合 ELF（串行及并行组合器完成规则、If/While/Wait/End、Not/And/Or）。
  M 完成后，`aibehaviours.ai` 的 452 行解释器命令全部加载且不中止。
  以空计划运行一个机器人逻辑帧可通过 `planExecution`。
* B 消除当前 12 个步兵 `execute` 的中止点，所在文件为 `BAPEntries.cpp`。
  该文件有 41 个中止点，包括 40 个 `execute` 和 `EntryTankTurnTo::getCentreOfFacingSide`。
  `EntryInfanteryMoveToDirection::execute` 已还原，源码树尚无 EntryPlaneRoll 和 EntryTurnToMedium。
  步兵 `IPIControlInfo` 路径正常工作（需要 ai-nav 的 12 个访问器）。
* C 先完成 7 个 SensingAgent 类（通知 ai-bot），全部 52 个类无中止点。
  `BAPAMoveTo*` 与 `BotNavigation` 配合工作（需 ai-bot 的 9 个方法）。
* D 运行时，合作模式机器人在 dalian_plant 出生、待机，随后沿路径点前进。
  位置随逻辑帧变化，D 的文件内不会中止。
* E 运行时，步兵机器人相互开火，服务器日志中有投射物或射击事件，且不中止。
* F.1 要求机器人步行完成整回合，紧迫度代码不中止。
  F.2 要求医疗兵、工兵和支援兵行为正常（复活、维修、C4、转入载具）。
* 所有包都要求 `bf2_aidll` 和 `bf2` 构建并严格链接，虚表检查通过，每个函数体标出 ELF 地址，
  新中止点只能作为具名的未实现边界存在。

<a id="wave-2"></a>

### 第 2 批

| 任务包 | 范围 | 函数数 | 指令数 |
| --- | --- | ---: | ---: |
| **G 载具** | 全部载具 BB/BBP（Fire3d、Fire2d、HeliFire3d、FireLargeBore、FireUnarmed、GotoWaypoint2d/3d/Boat、AvoidCollision2d、ChangeLandingCraft/Teleport、RunOverSoldier、MoveToFixed）、28 个载具条目、Boat/Car/Heli/Plane/Tank/CommonControls、13 个载具动作、条件及包装器 | 534 | 87.5k |
| **H 延后** | 发行内容不可达的部分，包括 TakeCover 族（无 `setVehicleBehaviour` 使用）、BBPFire2dDriver、BBFireArtilleryDriver、Roam、Suicide、CallForMedic、BAPDebugger/PrettyPrinter，以及未用的语句和条件（Turn、Roll3d、Sense、Evaluate、Debug、FinishedWrapper 等） | 481 | 42.8k |

G 开始时应拆为两部分。地面和船舶包括 Tank、Car、Boat、LandingCraft 及 2d 模式，约 40k 条指令。
空中包括 Plane、Heli 及 3d 模式，约 47k 条指令。
一旦 F.2 允许机器人进入载具，真实 dalian_plant 合作回合就需要 G。
在此之前，载具紧迫度路径是已知中止点。

<a id="m-ai-main-main-not-a-new-agent"></a>

### M（ai-main 负责 Main/，不新增代理）

范围包括 `BBCreateFunction*::operator()`（26 个函数，5.3k 条指令，字符串到类的映射见清单输出，
例如 `BBPGotoWaypointInfantery` 构造 `BBPGotoWaypointSoldier`）、`AIConsole::setVehicleBehaviour`（761 字节）、`getBAPEntryFromName`、`addInterpreterEntry` 两个版本、`activateDefaultInterpreter`、`createBehaviourModifiers`/`setBehaviourModifier`、`setVehicleDefaultBehaviour`，
以及 `AISettings::addBehaviour`、`setDefaultBehaviour`、`addInterpreterEntry` 两个版本、`activateDefaultInterpreter`、`setVehicleMods`、`prepareBehaviourPool`、`preparePlanInterpreterPool`。
这些只需要 S0 的头文件，因此 ai-main 可在 S0 完成后立即开始。

<a id="ownership-changes-to-agree-before-s0"></a>

### S0 前需商定的归属调整

* `AIPlanInterpreter/`（ai-nav）中的 BAPInterpreter、BAPContext 及 PlanInterpreter 交给 A，
  Entry* 和步兵控制交给 B，载具条目及控制交给 G。
  ai-nav 保留寻路、知识、AIUtils 和 `AIBotBehaviour/{UrgencyMerger,UrgeCurve,CustomCurve}`。
  注意，映像中的 UrgencyMerger 在 AIBot 块中，CustomCurve 在 AIUtils 下，目前不建议移动。
* `AIBotBehaviour/` 中新增的 BB*、UC* 及 BotBehaviour 文件按表中划分归 A、D、F 和 G。
* 新增 `AIBotActionPlan/` 和 `AIBotBehaviourPattern/` 按 CSV 的 `package` 逐文件分配。
* 只有负责框架的代理可编辑 CMake 清单和 `aidll.cmd`。

<a id="order-and-critical-path"></a>

### 顺序与关键路径

先执行 S0，再并行执行 A、B、C、D、E、F 和 M。
首次运行时检查（站立和移动）需要 A、B、C 中站立和移动的部分、D、M，
以及 ai-bot 的 BotNavigation 和 Aimer 工作。
射击还需 E（最大的单项，单个文件约 31k 条指令）及 C 中的射击部分。
E 位于关键路径上，应尽早开始，必要时投入更多精力。
完整合作回合还需要 F.1（全部步兵行为的紧迫度），机器人开始使用载具后再需要 F.2 和 G。

<a id="5-dependency-graph-packages"></a>

## 5. 任务包依赖图

每条边表示“使用了某任务包的类”，统计来源为直接调用、构造函数调用及基类
（类清单 CSV 的 `uses_behaviour_classes` 和 `base` 列）。

```
S0 <- everything (bases, inline classes)
A  <- C (12 base uses), D (25), E (11), F (86), G (69), H (60), M (3)
C  <- B (4), D (16), E (42), F (67), G (67), H (41)
D  <- E (3: BBPFire base, BBFire), G (8), H (3), M (8)
F  <- G (24), H (7), M (19)
E, G, H <- M (create functions)
```

这些依赖都在头文件层面，S0 完成后不限制各包的开发顺序。
但运行验证有先后之分，必须先完成 A 和 C，才能对 D 或 E 做运行测试。

<a id="6-content-read-only-bf2_linux_server_dirmodsbf2"></a>

## 6. 内容（只读，`$BF2_LINUX_SERVER_DIR/mods/bf2/`）

* `ai/aibehaviours.ai`（802 行）是主要输入。
  * `aiSettings.setMaxNumberOfBehaviours 13` 加上 `setBehaviour id name`（Avoid、MoveTo、Idle、Fire、TakeCover、Change、Special、
    Revive、c4、Special2、Special3、Random、Triggerable）。
  * `setVehicle`（15 种类型，包括 Tank、Plane、Boat、Infantery、Fixed、Car、LandingCraft、Passenger、
    LandingCraftPassenger、LandingCraftFixed、Helicopter、TransportHelicopter、ArmedCar、
    ManDown、ParatrooperFixed）以及 `setVehicleClusterMapping`。
  * `createUCConstant UCUnion 1.0`、`createUCLinear UCFire -0.22 1.3`、`UCCallForMedic`、`createUCXInverse UCScout 2.5 0.9 1.0 0.5`。
  * 6 组 `createBehaviourModifiers` 配合 `setBehaviourModifier`（77 行，含 UnitWeights、HeliMoveWeights、StandardWeights、PlaneWeights 等）。
  * 80 条 `setVehicleBehaviour <vehicle> <behaviour> <createFn BBx> <pattern BBPy> <queue> <curve> <modifiers>`。
    Infantery 使用 Avoid/BBAvoid/BBPAvoidCollisionInfantery、MoveTo/BBMoveTo/BBPGotoWaypointInfantery、
    Idle/BBIdle/BBPIdleInfantery、Fire/BBFireInfantery/BBPFireInfantery、Special/BBMedicAssist、
    Special2/BBBridgeRepair、c4/BBC4、Special3/BBDefuseMines、Change/BBChange、Revive/BBRevive、
    Random/BBRandom 和 Triggerable/BBTriggerable。
    没有对应类的模式名称（`UnRelated`、`BBPFireDriveAttack`）与不接收模式的 BBFireUnarmed、BBMoveToFixed 配对。
  * 15 条 `setVehicleDefaultBehaviour`（全部为 Idle）。
  * 132 条 `addInterpreterEntry <vehicle> <entry> [Medium]`（entry 为去掉 `Entry` 前缀的类名）。
  * 320 条 `activateDefaultInterpreter <vehicle> BAPST<type> Full`。
  * 9 条 `addSensingAgentPattern`，以及 `setSensingAgentPatternName`/`NullPattern`、`setVehicleMods`、`setVehicleMaterialCost`、`setStandardPersonality`、`setManDownEquipment`。
  * 文件中的一条注释明确警告“绝不能让 IDLE 的紧迫度降到 0，否则 AI 会崩溃。”
* `ai/aidefault.ai`（`setMaxNBots 64`、`setBotSkill 0.4`，运行 `BotNames.ai`、`AIPathFinding.ai`）
  及 `ai/soldier.con`/`vehicle.con`（`game.createAndSpawnAIPlayer`、`ai.addBot ... StandardWeights`）。
* `objects_server.zip` 中有 133 个 `*/ai/Objects.ai`（`aiTemplate*`、`aiTemplatePlugIn.create
  Unit/Physical/Mobile/ControlInfo/Armament/Cover`）。99 个 `ControlInfo` 插件提供驾驶、瞄准、观察控制，
  以及灵敏度、PID 常量、前视量和比例等数据，传给 `IPIControlInfo`，由 Entry/Control 代码读取。
  例如 `soldiers/Common/ai/Objects.ai` 中的 `SoldierCtrl` 使用 PIMouseLookX/Y、PIThrottle，proportional 为 -7、
  angleSpeed 为 0.4、derivative 为 -0.01。
* `ai/aidefaultstrategies*.ai` 归战略部分（ai-strategic/ai-main）处理，不在本计划内。

各包合起来必须接受上述所有创建函数名和模式名（工具输出的 `pattern_map`/`create_bb`）、
41 个条目名、44 个 `BAPST*` 名称以及 `Full`/`Medium` 两种 LOD 关键字。

<a id="7-open-points-and-risks"></a>

## 7. 未决问题及风险

* 快速类型分析会遗漏仅通过函数指针到达的目标。
  `reach` 列对这种路径给出下界，对虚函数表给出上界（已实例化类的所有槽位均计为可达）。
* 行为对象按载具类型共享，每个机器人的状态存储在 Bot 中
  （BotMain 的 `m_behaviourUrgencies` 和 BAPContext 变量）。
  各任务包负责人在命名成员前必须核实每项状态由哪个对象持有。
* 最小集合经常通过虚表调用 BotMain/Bot。此处未列出这些槽位，
  请以 ai-bot 的 BotMain.h 为准，若在此中止则向 ai-bot 提交请求。
* `BBPFireInfantery::createPlanInternal` 是一个 76 KB 的函数。
  规划 E 时，使用可运行的 ELF 注解工具（ai-strategic 提供的 `out/re/fn.py`），按分支分段处理。

<a id="8-s0-result-and-wave-1-package-briefs"></a>

## 8. S0 结果及第 1 批任务包说明

<a id="what-s0-put-in-the-tree-branch-macai-s0-skeleton"></a>

### S0 写入源码树的内容（分支 `mac/ai-s0-skeleton`）

* `tools/macos/ai_behaviour_skeleton.py`（一次性生成器，已经运行，勿在已分配的文件上重新运行）
  为每个已证实的编译单元各写入一个头文件及一个 `.cpp`，位于 `AIBotActionPlan/`、`AIBotBehaviourPattern/`、`AIBotBehaviour/` 和 `AIPlanInterpreter/` 下。
  每个类的头文件都写有 `// ELF: vtable ..., operator new ..., package X.`，该行即归属记录。
* 虚函数遵循 ELF 槽位顺序声明。根类析构函数位于各自对应的槽位。
  `BotScript` 先是 execute，随后 D1/D0。`BAPCondition` 先是 evaluate、getConditionType、streamSelf，随后 D1/D0。
  每个方法都在注释中标有 ELF 地址。
* 返回类型方面，覆盖方法沿用基类声明，基类签名手工设置（生成器中的 `HAND_RET` 表），其他均标为 `[INFERRED]` 并附证据。
  被调函数尾部的 x87 表示 float/double，`al` 表示 bool，`eax` 表示 int。
  调用位置检查 `testb %al`、x87 使用方及解引用。解引用表示指针，生成为 `void*`，并标注 `[UNRESOLVED] pointee`。
  **负责人须验证所负责类的每个 `[INFERRED]` 返回类型**（常见错误是指针被生成为 `int`）。
* 数据成员方面，除冻结的基类布局（BAPStatement、BAPCondition、BotBehaviour、BBPPattern）与 `BAPVariable<T>` 外，
  各类尚无数据成员。每个类均注明 `[UNRESOLVED] data members`，由负责人根据构造函数为成员命名。
* 对于生成的构造函数桩必须构造、但没有默认构造函数的基类，增加了 `[TEMP]` 保护级默认构造函数，
  它按名称报告并中止（`[RETIRE-WHEN: ai-behaviour-skeleton-ctors]`）。还原派生类构造函数时要调用真实基类构造函数。
  最后完成此项的任务包移除 `[TEMP]` 版本。
* 手写部分包括 `AIBotActionPlan/BAPTypes.h`（按 `BAPST*` 字符串命名的 BAPStatementType 0..44、
  BAPConditionType 0..58 和枚举前置声明）、`BAPVariable.h`、`BAPConOpLessThan.h`。
* `AIPlanInterpreter/BAPEntries.{h,cpp}` 已拆为 42 个已证实的 `Entry*.{h,cpp}`（函数体不变），`BAPEntries.h` 目前只包含这些头文件。
  已新增 EntryPlaneRoll 和 EntryTurnToMedium（H）。
  `BAPEntry::~BAPEntry` 是内联函数（映像中的弱符号）。
* 构建清单已将所有新增 `.cpp` 文件加入 `CMakeLists.txt`（`bf2_aidll_only_sources` 及 `bf2_aidll_sources`）和 `Code/Build/aidll.cmd`。
  **各任务包均不得编辑这些清单。**
* 虚表检查工具 `tools/macos/ai_behaviour_vtables.py --build-dir <dir>` 使用 bf2_aidll 编译参数加 `-fdump-vtable-layouts` 编译探针，
  逐类对照 `tools/macos/ai_behaviour_vtables.json`（ELF 槽位）。检查在 `bf2_vtable_audit` 中运行。
  BAPAMoveToDirection 的两个纯虚槽位（+0x28/+0x2C）未得到任何覆盖方法的印证，
  因此排除在外（`unresolved_pure_slots`）。
* 未生成 `VehicleUrgencyCalculator.cpp`（仅有匿名命名空间辅助函数，由 A 在调用方需要处添加）
  及各类的 `operator<<` 自由函数（各负责人在自己的编译单元中添加）。

<a id="s0-validation-2026-11-01"></a>

### S0 验证（2026-11-01）

* `bf2_aidll` 和 `bf2` 构建并严格链接成功（x86_64，`-j2`，从 cdcb469 全新检出，新增 253 个 `.cpp` 文件，0 个错误）。
  `bf2_vtable_audit` 通过，含新 AI 检查。共 250 个类（生成的 222 个类，已还原的 42 个条目，扣除仅头文件模板），
  0 处不匹配。
* 服务器运行 `loopback.py --build ai-s0 --ai --bots 16 --no-client --client-seconds 120` 完成地图加载和赛前阶段，8.6 秒后状态为 `playing`，
  然后游玩 120 秒，期间未出现 `[FRONTIER]` 中止，测试框架正常退出。
  现有代码路径还不会调用新类（控制台命令和 BotMain 逻辑帧仍在各自一侧中止或尚未注册），
  拆分后的条目实现逐字节相同，因此此步骤按设计不会改变行为。
* 与 mac-metal ea60c5e 做 `git merge-tree`，无冲突。

<a id="common-rules-for-every-wave-1-package"></a>

### 第 1 批各任务包的共用规则

* 负责的文件包括标有所属任务包字母的类对应的头文件和 `.cpp` 文件（见下文清单及 CSV 的 `package` 列）。
  其中的成员、私有辅助函数、静态项、`#include` 和返回类型修正均由相应负责人处理。
* S0 后冻结的共用部分为前述基类布局及 `BAPTypes.h`。
  若需改动，在 `coord/ai-requests.md` 向 `ai-A`（核心）和协调人提出请求。
* 调用其他任务包的类时使用已声明的签名。若有错误（返回类型、const 限定等），向负责人提交请求，
  不要编辑其头文件。若受阻，保留调用方，在调用处按名称报告并中止。
* 证据要求每个函数体标明 ELF 地址。留意 AT&T x87 操作数问题
  （AT&T 语法中 fsub(r)p/fdiv(r)p 的操作数互换）。
  附注解清单可用 ai-strategic 提供的 `out/re/fn.py`，ABI 问题查 PE `AIDLL.dll`。
* 使用 `bf2_aidll` 和 `bf2` 构建目标，设置 `-j2`。`bf2_vtable_audit` 必须保持通过，其中包含 AI 虚表检查。

<a id="a-core-122k-insns-18-classes"></a>

### A 核心（12.2k 条指令，18 个类）

* 文件包括 `AIBotActionPlan/{BAPStatement, BAPCondition, BAPCombinerSerial, BAPCombinerParallel,
  BAPFlowControl, BAPFlowCIf, BAPFlowCWhile, BAPFlowCWait, BAPFlowCEnd, BAPConAnd, BAPConOr,
  BAPConNot, BAPConSharedCondition, BAPConTime, BAPConIteration}`、`AIBotBehaviour/BotBehaviour`、`AIBotBehaviourPattern/BBPPattern`、`AIPlanInterpreter/BAPInterpreter`，另有 S0 中仍有中止点的内联类
  （BAPCombiner、BAPBoleanOp、BotScriptDebugger），并负责维护 `BAPVariable.h`/`BAPTypes.h`。
  由本包补全基类布局，字段变动时附上请求说明。
* 入口包括 `BAPInterpreter::BAPInterpreter(int)` 0x2A95E0、`addEntry` 两个版本 0x2A9D10/0x2A9D50、`removeEntry` 0x2A9E10、
  `activateEntry` 0x2A9ED0（加载时由 ai-main 的 AISettings 调用），
  `BAPInterpreter::execute` 0x2A99D0（逻辑帧中来自 `BotMain::planExecution`），组合器和流程节点的 `execute`，
  `BotBehaviour` 构造函数 0x225250、getUrgency/updateActiveUrgency/generatePlan 0x225C30
  （逻辑帧中由 `BotMain::decisionMaking` 经 UrgencyMerger 调用），
  `BBPPattern` 构造函数 0x296FD0 及 isInitiated/unInit/forceInitiated。
* 依赖 S0 头文件、ai-main（M）的控制台注册、ai-bot 的 Bot 槽位 `+0x118`（死亡或不活跃检查）
  和 `+0xC`（LOD，前两项均由 `execute` 使用）以及 `+0xE8`（机器人索引）。
* 验收要求（1）`aibehaviours.ai` 中的解释器命令配合 M 加载，不中止，
  （2）空计划或 Idle 计划下机器人逻辑帧通过 `planExecution`，
  （3）组合器及流程语义符合 ELF（在文档中说明完成规则），（4）检查通过。
* 状态（2026-11-01，mac/ai-w1-a-core）为除 VehicleUrgencyCalculator 外的 A 类均已还原。
  基类布局、完成规则及未决事项记录在代码旁。

<a id="b-entries-103k-insns-13-infantry-entries--controls"></a>

### B 条目（10.3k 条指令，13 个步兵条目和控制逻辑）

* 文件包括 `AIPlanInterpreter/{EntryInfanteryMoveTo, EntryInfanteryMoveToObject,
  EntryInfanteryMoveToDirection, EntryInfanteryResetControls, EntryMoveToMediumSoldier,
  EntryMoveToObjectMediumSoldier, EntryInfoWrapper, EntryTrigger, EntryTriggerContinously,
  EntryMouseTurretAimAt, EntryMouseTurretLookAt, EntrySense, EntrySoldierPose}` 以及 `InfanteryControl`、`MouseControl`、`ControlFunctions` 中的自由函数。
* 入口包括各 `Entry*::execute(BotScript*, Bot*, bool&, bool&)`（由 `BAPInterpreter::execute` 分派，前提是 `.ai` 为 Infantery 注册了该条目），
  以及 `updateInfantryMoveToPosWithObstacles` 0x2CBD70、`infanteryResetControls` 0x2CB660、`mouseControlLookAtDirection` 0x2CCEE0、`regulator` 0x2B1CE0 等辅助函数。
* 依赖 C（条目转换到的语句类型 BAPAMoveTo*、BAPATrigger*、BAPALook*、
  BAPASoldierPose、BAPInfoWrapper）、ai-nav 的 `IPIControlInfo` 访问器（12 个，规划时已提交请求）、
  ai-bot 在 Bot 上提供的 `io::PlayerInput` 访问。
* 验收要求移除 12 个步兵 `execute` 中止点，步兵运行时控制辅助函数不中止，各项检查通过。

<a id="b-status-and-continuation-notes-ai-w1-b-entries-2026-11-01"></a>

#### B 的状态和后续说明（ai-w1-b-entries，2026-11-01）

分支 `mac/ai-w1-b-entries`。说明中每个函数均已根据 ELF 还原函数体，不再有仅含 `BF2_AI_FRONTIER` 的整个函数体。
包括 ControlFunctions（16 个）、InfanteryControl（6 个）、mouseControlLookAtDirection，
以及全部 13 个条目的 `execute`（EntryInfanteryMoveToDirection 已经是原版的 `return true`）。
使用 Intel 语法的 llvm-objdump（x87 操作数不交换）配合通过 rea 得到的 Ghidra 反编译结果
（Ghidra 地址 = ELF + 0x10000），在各分支相互核对。常量取自 rodata，保留 9 位数字。
还原了共用引擎数学方法 `getSignedDiffAngleToDir`、`getSignedDiffAngleToDirXZ/YZ`（Math/Vec3，0x36C470/0x36C3B0/0x36C410）。
共用头文件新增的 `Bot::getInput()` 和 `Information::getControlInfo()` 与 C 的版本相同。

未决事项是对其他任务包所有字段的读写，暂在文件局部的小型桥接函数（`*Fields(...)`、`controlXxx(...)` 等）中按名称中止。
负责人给出的名称合入 mac-metal 后，只替换桥接函数体或调用处。

* C 涉及 BAPAResetControls 的 m_reset*（EntryInfanteryResetControls），
  BAPATrigger / BAPATriggerContinously 字段（EntryTrigger*），
  BAPALook 字段（EntryMouseTurretLookAt，+0x18 为允许偏差、+0x1C 为上次偏航误差、
  +0x20 为上次俯仰误差），BAPAAimAt +0xA0/+0x110/+0x114[10]/+0x13C 及返回 bool 的 getVectorToTarget，
  BAPASoldierPose +0x48、BAPASense +0x14/+0x18、BAPInfoWrapper +0x14。
* ai-nav 涉及 MouseControl.cpp 中五个 IPIControlInfo 转发函数。
* ai-bot 涉及 SquadMember::getMaxSpeed（0x1B5620）、BotNavigation 障碍物（+0x58）、
  SensingAgent 移动方向（+0x50 Vec2、+0x7C double = 0）、BotMain::m_fireCorrection
  （+0xB4，FireCorrectionData +6/+0x20/+0x38）。

尚未运行验证。协调人指出没有真人客户端时机器人不会出生，
目前验收限于 bf2_aidll/bf2 严格链接和虚表检查。

<a id="c-actions-263k-insns-53-classes"></a>

### C 动作（26.3k 条指令，53 个类）

* 文件为 `AIBotActionPlan/` 中标有 `package C-actions` 的头文件，涵盖 BAPA* 移动、瞄准、观察、触发、士兵姿态、重置控制、
  最小集合所需条件、BAPInfoWrapper 和 IW*/IC* 包装器、BAPWrapperAiming/LookAt，
  以及中间基类 BAPConObject、BAPConWeapon、BAPConnectedCondition、BAPInterruptControl、
  BAPAComponentSoldierPose。
* 先处理 7 个 SensingAgent 类（BAPALook、BAPALookAtObject、BAPALookInDir、
  BAPAMergeSoldierInputs、BAPAResetControls、BAPATriggerContinously 和来自 A 的组合器），
  因为 ai-bot 的 SensingAgent 模式为每个机器人构造它们。然后处理站立和移动
  （BAPAMoveTo/MoveToFinding/MoveToObject/MoveToObjectFinding、ComponentSoldierPose、
  SoldierPose、Trigger、SetSensingAgentFocus、InfoWrapper、IWIdle、IWMoveTo、ConObjectMoved、
  ConPosition、ConWeaponIsZoomed），最后处理射击（CSV `min_tier` = shoot）。
* 入口包括构造函数（由 D/E 的模式及 SensingAgent 调用）、`execute`、`evaluate`、`getControls`，
  以及各条目使用的 BAPAMoveTo 虚函数区段 +0x20..+0x54。
* 依赖 A 的基类、ai-bot（BotNavigation 的 `initPathfinding` 两个版本、`updatePath`、`getSecondPoint` 等，以及 Aimer）、
  ai-nav（TraceUtils、IgnoreListPredicate）。
* 验收要求先进行站立和移动运行，再进行射击运行，均不在 C 文件中中止，各项检查通过。

* **2026-11-01 状态（ai-w1-c-actions，第二次会话）**为 53 个类全部还原
  （射击层使用 ai-bot 的 Aimer）。尚待完成 BAPAMoveToObjectFinding::initObjectFinding，
  以及通向尚未合入 mac-metal 的 ai-nav/ai-main 代码的四个单次调用桥接函数
  （IgnoreListPredicate、IPIControlInfo 相机访问器、AIStreamOperators）。
  审计会丢弃返回值的反编译过滤器后，又修正了一处（BAPAMoveTo::getTargetDir）。

<a id="d-behaviours-151k-insns-10-classes"></a>

### D 行为（15.1k 条指令，10 个类）

* 文件为 `AIBotBehaviour/{BBIdle, BBMoveTo, BBFire, BBFireInfantery}`、`AIBotBehaviourPattern/{BBPIdle, BBPIdleInfantery, BBPIdle2d, BBPIdle3d,
  BBPGotoWaypointsInfantery (BBPGotoWaypointSoldier), BBPFire}`。
* 入口包括构造函数（加载时来自 ai-main 的 `BBCreateFunctionIdle/MoveTo/FireInfantery`）、`calculateUrgency`（BBFire 0x208040 共 2,089 条指令）、
  `chooseWeapon` 0x20A350、`reset`、`isAplicable`，以及 `createPlan`（BBPIdleInfantery 0x28F650 和 BBPGotoWaypointSoldier 0x284730）
  和 BBPIdle2d/3d 的 `init`（由 BBPIdleInfantery 调用）。
* 依赖 A（BotBehaviour、BBPPattern、组合器）、C（计划构建的动作）、ai-bot（路径点、小队成员状态）。
* 验收要求合作模式机器人在 dalian_plant 出生、待机，随后沿路径点行走（位置随逻辑帧变化），
  D 文件中无中止点触发。

<a id="e-fire-pattern-316k-insns-bbpfireinfantery--data-firingstate"></a>

### E 开火模式（31.6k 条指令，BBPFireInfantery + Data、FiringState）

* 文件为 `AIBotBehaviourPattern/BBPFireInfantery`。
* 入口包括构造函数 0x25BD00（加载）、`createPlan` 0x25C8F0、`createPlanInternal` 0x2650F0（18,046 条指令）、
  `createGuidedPlanInternalInfantry` 0x25F740、`createFirePlan` 0x277CF0、`createFirePlanGuided` 0x279B40、`calculateAwayPosition` 0x27B6F0 及 `init` 的各个重载。
* 依赖 D（BBPFire 基类）、A、C（C 中的 42 个类）、`BAPVariable<T>`（S0 中的布局）。
* 验收要求步兵机器人向敌人开火（服务器日志出现射击或投射物事件），E 的文件中不中止。
  逐分支处理，每完成一个辅助函数就提交一次。

<a id="f-urgency-wave-1-part-of-f-about-109k-insns-of-urgency--the-constructors"></a>

### F-urgency（第 1 批的 F 部分，约 10.9k 条紧迫度指令及构造函数）

* 本部分只处理 `AIBotBehaviour/{BBAvoid, BBMedicAssist, BBBridgeRepair, BBC4,
  BBDefuseMines, BBChange, BBRevive, BBRandom, BBTriggerable}`（除仅从 `generatePlan` 可达的方法外的全部方法），
  以及它们在 `AIBotBehaviourPattern/BBP{AvoidCollision, AvoidCollisionInfantery, MedicAssist, BridgeRepair, C4,
  DefuseMines, Change, Revive, Random, Triggerable}` 中的模式构造和析构函数（这些构造函数在地图加载时运行）。
  这些模式的 `createPlan` 实现保留为未实现边界，待 F 的其余部分处理。
* 入口包括每个类的 `calculateUrgency`（BBChange、BBMedicAssist、BBRevive 最大）、
  `calculateGiveAmmoUrgency`、`isApplicable` 及辅助函数（`getBridgeCoordinate`、`collisionPredicted`、`runwayClear`、`isCallingVehicle`）。
  每个机器人每个决策逻辑帧都经 UrgencyMerger 对它们求值。
* 依赖 A（BotBehaviour）和 ai-bot/ai-strategic（小队、战略对象、桥梁、地雷）。
* 验收要求步兵能完成整个合作回合，这些紧迫度函数不中止。
  Idle/MoveTo/Fire 以外的行为在其 `createPlan` 尚为未实现边界时不应被选中。
  若被选中，中止点会报告其名称，它就是下一个工作项。

<a id="d-behaviours-status-ai-w1-d-behaviours-branch-macai-w1-d-behaviours"></a>

### D 行为的状态（ai-w1-d-behaviours，分支 `mac/ai-w1-d-behaviours`）

已还原的内容（90a3cc6）包括 D 中全部十个类的构造及析构函数，
BBIdle（calculateUrgency、waitForPickup、reset）、BBMoveTo::calculateUrgency、
BBFire（两个 initializeGenerator、getBBPFeedback）、BBFireInfantery、
BBPIdle（freePosition、anyBookedPositions、getType）、待机和路径点的 `init` 及 `getType`、
BBPIdleInfantery::createPlan、BBPGotoWaypointSoldier::createPlan、BBPFire（已与 E 商定名称）
和 `CustomCurve`（构造函数、析构函数、init、calculate，位于 ai-nav 的 AIBotBehaviour/CustomCurve.*，
原因是 BBFire 的构造函数在地图加载时创建该对象）。

BBFire::calculateUrgency（0x208040）已还原核心周边的逻辑，包括 `!recalculate` 分支、
按分钟清理反馈、装备检查、战略区域因子、遍历 `Bot::getSensedObjects()` 的候选过滤器及两个结果分支
（有最佳目标时执行 chooseWeapon、initializeGenerator、DecleiningSlopeCurve，
无目标时执行 unInit、紧迫度为 0）。
感知到的存活敌对对象通过过滤后，逐候选评分代码（0x208B63..0x209850，
约 1,100 条指令）会按名称“(target candidate scoring 0x208B63)”报告并中止。
局部变量为 bestScore -0x198、indirectScore -0x19C、currentTargetScore -0x1B0、
keepCurrentTarget -0x1A9、bestDistance -0x208、最佳 WeaponInfo -0x204、
按装甲类别区分的强度 -0x138[8]。没有感知到敌人的机器人会得到与映像相同的结果。

尚待完成此评分区段、BBFire::chooseWeapon（0x20A350，1,258 条指令，仅从评分路径可达）、
BBPIdle2d/3d::createPlan（载具层）。

后续说明如下。

* 清单位于 `out/re/d/`，由 fn.py 按函数输出。
  `nodbg.py <file>` 去除 checkPointer 的 Debug 代码块，
  `cc.py <file.cpp>` 使用 `out/build/ai-w1-d` 的 bf2_aidll 编译参数检查语法。
* 尚未声明的被调函数经由 `AIBotBehaviour/BBPendingCalls.h` 调用（[TEMP] 中止包装函数，每个被调函数一个，请求见 coord/ai-requests.md）。
  负责人加入声明后，用真实调用替换对包装函数的使用，再删除包装函数。
* 基类字段在合并 mac-metal a8acc41 后，D 使用 A 的名称（`m_targets`、`m_pattern`、`m_targetChanged`、`BotScript::m_owner`）。
  `bbpending::patternIdOf` 通过成员指针读取受保护的 `BAPStatement::m_patternId`（不再中止）。
* 槽位映射中，IAISettings 的两个析构函数位于末尾（槽位 0 = getMaxNBots）。
  ISAI 先计入析构函数对（getBotOrderedPos 位于 +0xB8）。
  Bot/BotMain 槽位见 AIBot/BotMain.h 的注释（`out/re/d/bot_slots.txt`）。
* 无线电消息及频道编号仍用整数（枚举项未解决，airadiomessages.ai 的顺序与映像中的编号不符）。

验证（1c9d716，合并 mac-metal a8acc41 后）显示 `bf2_aidll` 与 `bf2` 构建并链接成功
（x86_64、-j2、全新的 `out/build/ai-w1-d`），AI 虚表检查 250 个类，0 处不匹配。
未运行。协调人指出没有真人客户端时机器人不会出生，且当时环回端口正由另一代理的运行占用。

<a id="f-urgency-result-branch-macai-w1-f-urgency-2026-11-01"></a>

### F-urgency 结果（分支 `mac/ai-w1-f-urgency`，2026-11-01）

从 libaidll.so 还原了下列内容，每个函数体都附有 ELF 地址（提交 9714a42..83ead27）。

* 全部九个 BB 类的构造函数（C1/C2）、析构函数（D0/D1/D2）、`calculateUrgency`、`isApplicable`/`isAplicable`
  以及紧迫度路径上的每个辅助函数。BBChange 包括 checkBookings、modifyForDriver、
  runwayClear 及其匿名 `RunwayObstructedPredicate`、getRadioStrength、isMannedByEnemy、isUpsideDown、
  isBailAllowed、isCallingVehicle、denyGetIn、botChoiceInVehicle。
  BBMedicAssist 包括 isHumanInTarget、vehicleRequestsEngineer、calculateGiveAmmoUrgency。
  BBBridgeRepair 包括 getBridgeCoordinate。BBAvoid 包括 collisionPredicted。
  BBTriggerable 包括 unInitialise 和静态 `m_triggerables`。
* 全部十个模式的构造函数、析构函数及紧迫度代码直接调用的方法（`init` 重载、
  BBPChange::setGetInConfirm、BBPMedicAssist::humanPlayerInTarget、
  BBPAvoidCollisionInfantery::init 0x22C870）。
  数据成员按构造函数命名，大小与 `operator new` 相符。
* F 文件中剩余的未实现边界包括十个 `createPlan` 函数体、BBPChange 的
  findValidNavPosToAir/getPosAroundAircraft（F.2），以及 25 个调用其他包时的局部具名中止点，
  均已在 `coord/ai-requests.md` 登记（2026-11-01 的 ai-w1-f-urgency 各行）。
  涉及 ai-bot（requestResponseModifier、SquadCoordinator 的 isValidPosition/isRepairRequested/
  getRepairRequestPos、SquadMember 的 isTakingFlag/getIsIdle、CommunicationAgent 的
  getReceivedMessage/receivedMessageExists/sendImmediately/generalConfirmReceivedMessage 和一个 +0x60 访问器、
  BotNavigation 的 getGrenadeWarning（bool）及 +0x58/+0x114 访问器、按值返回的 Bot::getC4、
  Bot 槽位 +0x1F8/+0x1FC），A 核心（calculateVehicleUrgency、closeAndShouldAvoidVehicles、
  BotBehaviour +0x08/+0x0C 类型），ai-strategic（getClosestDestroyedBridgeSegment 返回指针），
  ai-main（IAIMineManager::getPathfindingPositionOfMine 返回 const Vec3&），
  ai-nav（IAIInformationEnvironment::getHardware 返回 float）。
* 每个中止点都有注释说明替换代码行（文件局部的 `frontier_*` 包装函数或中止之后的占位值）。
  各负责人完成自己的部分后，下一步 F.1 就是进行替换。
* 逻辑帧首先会触及 BBAvoid（每个士兵都会读取 BotNavigation +0x58）。
  在 ai-bot 添加该访问器前，没有机器人可以完成决策。
  其后依次为 BBChange（calculateVehicleUrgency）和 BBMedicAssist/BBRevive（requestResponseModifier）。
* 本部分不含 G 的载具 BB/BBP 类构造和析构函数（见计划 F 行）。这些函数也会在加载地图时运行，
  目前仍为桩，归 G 或后续工作处理。
* `BBC4.cpp` 中有一个 `[TEMP]` 局部 `C4State`，用于镜像 getC4 的结果（`[RETIRE-WHEN: ai-bot declares it]`）。
