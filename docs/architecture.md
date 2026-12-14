<a id="engine-architecture"></a>

# 引擎架构

<a id="images-and-boundaries"></a>

## 各构建产物及其边界

仓库从多组部分重叠的源文件构建可执行文件和动态库。根目录的
`CMakeLists.txt` 定义引擎和客户端的源文件清单。仅凭目录结构无法判断
一个源文件最终会链接到哪个构建产物中。

`DEDICATED=1` 选择专用服务器引擎，`DEDICATED=0` 选择客户端及客户端 DLL 的代码。
每次编译引擎都必须强制包含 `Core/BuildConfig.h`。缺少目标类型宏时，该头文件会拒绝编译。
原版客户端也可以用专用服务器模式运行，因此客户端里的 `isDedicated()` 运行时检查仍有必要，
不能一概替换成条件编译。

客户端分别使用渲染器（`RendDX9`）、声音（`BF2Audio`）、影片（`SwiffPlayer`）
和 Python（`dice_py`）组件。重建的渲染、声音和影片插件采用重建宿主的原生 ABI，
与宿主共用动态 CRT 和 Release 版 STL 布局。重建插件与原版可执行文件、
原版引擎插件与重建可执行文件均不支持混用。AI 独立 DLL 有自己的源文件清单和构建目标。

这项策略调整见[议题 #7](https://github.com/B2BF/OpenBF2/issues/7)，
标记为 `[CHOSEN, not recovered]`。游戏过程仍须兼容原版客户端和已有内容。
第一阶段移除了兼容版插件构建和 `Memory.dll`/MSVCR71 堆适配器，
并将重建的 TextureAtlasBuilder 随客户端一起部署。为保持 `.tai` 输出不变，
TextureAtlasBuilder 继续使用静态 CRT 和旧式浮点格式化规则。这些选择与可执行文件兼容性无关。

VC7.1 容器和字符串适配器（`vc71::*`、`Msvcr71Heap`）已移除。
渲染、影片和音频插件以及客户端、编辑器直接使用当前工具链的 `std::string`、
`std::vector`、`std::map`、`std::set` 和 `std::list`，并在模块之间按引用或按值传递。
内嵌这些容器的对象用 `sizeof` 计算大小并就地构造。`// +0xNN` 注释只保留原版偏移作为依据。
已还原的代码从未读取的容器元素类型继续标为 `[UNRESOLVED]`。
`RendDX9Abi/PluginAbi.h` 要求各模块统一使用 `/MD` 和 `_ITERATOR_DEBUG_LEVEL=0`。
已还原的 `__fastcall` 工厂仍通过无状态跳板函数对外提供。
专用服务器和非 x86 平台的替代实现，以及原生代码中尚未解决的边界，均保留原有行为。

<a id="native-x64-client"></a>

### 原生 x64 客户端

客户端、配套的四个 DLL 和编辑器均可构建为原生 x64 版本
（`[CHOSEN, not recovered]`，见[议题 #7](https://github.com/B2BF/OpenBF2/issues/7)）。
x86 版本保持不变，继续作为还原准确性的参照。两个架构共用以下规则。

- **手工构建的虚函数表**。跳板函数声明为 `RD9_THUNK name(void* self RD9_THUNK_EDX, ...)`，
  直接调用形式为 `name(obj RD9_THUNK_ARG, ...)`（`Code/RendDX9Abi/ThunkAbi.h`）。
  x86 使用带 EDX 占位参数的 `__fastcall` 形式。x64 省去该参数，否则后续参数都会错位。
  通过原始函数指针调用时，使用不带占位参数的 `__thiscall` 指针类型。
  该形式在 x86 上具有相同的 ABI，在 x64 上也能正确传参。
- **原始槽位**。对于用原版字节偏移标识的虚函数表槽位，索引一律按 `offset / 4` 计算，
  禁止使用 `offset / sizeof(void*)`。MSVC 在 x64 上仍保留原槽位顺序。
- **布局**。原版大小和偏移断言只在 `_M_IX86` 下启用。原先通过原版字节偏移访问的字段，
  现改用具名成员、`offsetof` 或按原版偏移查找原生字段的访问器。
  访问器遇到未映射的偏移时会报告 `[FRONTIER]` 并停止。
  相关实现包括 `RendDX9/RendDX9Base.h` 中的 `rendererTail*`、`rendererRenderSwitch`
  及其他 Renderer 访问器，`RendDX9/RenderQueues.cpp` 中访问着色器常量块的
  `raShaderConstantsAt`，以及处理粒子描述符、实例、池和渲染器的
  `Geom/ParticleSystem/ParticleRawLayout.h`。
- **句柄**。承载指针的值在 x64 上采用指针宽度，在 x86 上保留 `int`。
  其中包括 meme 字体和纹理句柄（`External/BFMeme/Object.h` 中的
  `FontHandle`/`TextureHandle`）、HUD 图标句柄和 SwiffPlayer 渲染能力参数（`intptr_t`）。
- **平台选择**。`[PLATFORM]` 标记的 PE 与 ELF 行为分支使用 `_MSC_VER`
  区分 Windows 构建，避免误用 `_M_IX86`。`_M_IX86` 仅用于 x86 内联汇编和 x86 布局。

Windows x64 客户端和专用服务器使用同一个原生 `aidll.dll`。它按 AI 源文件清单构建，
与宿主使用相同的 CRT 和 STL ABI（`[CHOSEN, not recovered]`，
见[议题 #11](https://github.com/kr4uzi/OpenBF2/issues/11)）。
DLL 仅按名称导出 `initDll` 和 `deinitDll`。原版 x86 的导出序号不适用于 x64。
服务器此前使用空名称的策略已移除。Windows 链接和运行时验证仍待完成。
x64 客户端的其他限制见[原生 x64 客户端](building.md#native-x64-client)。

SwiffPlayer 包装层只保留原生宿主路径。根据同一议题，原版宿主的条件分支已移除。
原生 ActionScript 回调白名单、`swiff-native-as-host` 和 `swiff-host-bodies`
两处待还原边界仍保留。RW-88 回调与跟踪、RW-89 崩溃跟踪和 RW-49 模块合并的边界也保持不变。
`voipStopTest` 和其他 VoIP 绑定已接入还原的语音客户端（Game/VoipClient，2026-11-13），
原先允许报告问题后继续执行的例外已取消。字符串、玩家统计记录和鼠标事件队列均使用 std 容器。
此次移除不改变影片格式或回调行为。

<a id="source-map"></a>

## 源码目录

下表中所有引擎路径都相对于 [Code/BF2](../Code/BF2/)。

| 目录 | 职责与入口 |
| --- | --- |
| `Game/Main/` | 进程启动、`BF2`、`BF2Engine`、模块装配和主循环。 |
| `Core/` | 类和单例注册、接口、事件、设置、平台服务及诊断。 |
| `IO/Console/`、`IO/File/` | 控制台命令与脚本、文件系统访问、归档挂载和资源查找。 |
| `IO/Network/` | 套接字、数据包、连接传输和可联网对象描述。`NetServer` 和 `SWConnection` 位于 `ProtocolLayer/`。 |
| `Game/GameServer/`、`Game/GameClient/` | 会话管理、连接处理、加载和客户端、服务器更新流程。 |
| `Game/GameLogic/`、`Game/Python/` | 关卡加载、游戏规则及嵌入式 Python 接口。 |
| `Game/Objects/`、`Scene/` | 对象模板、游戏世界中的活动对象、组件和世界注册。 |
| `Game/GameEvents/`、`Game/Common/` | 游戏事件序列化、共享游戏状态与网络镜像复制。 |
| `Physics/`、`Math/`、`Animation/` | 模拟、碰撞、变换、骨骼和动画。 |
| `Geom/`、`RendDX9/`、`RendMisc/` | 几何资源、地形、渲染与渲染器支持。 |
| `Menu/`、`Sound/` | 客户端界面与音频集成。 |
| `External/` | 上游依赖及其在本项目中的集成说明。 |

[Code/Tools/BF2Editor](../Code/Tools/BF2Editor/) 存放编辑器应用程序。
[Code/Tests](../Code/Tests/) 存放针对特定功能的测试夹具和编译检查。
[Code/Build](../Code/Build/) 存放构建辅助工具与诊断程序。
这些诊断程序仅供测试，不能替代正式引擎实现。

<a id="from-startup-to-a-running-server"></a>

## 从进程启动到服务器运行

正式入口 `Game/Main/BF2.cpp` 创建 `BF2`，调用 `init`，
循环执行 `BF2::run` 直到返回 false，最后销毁应用程序。
`BF2Engine` 管理引擎启动、命令行设置、主循环和关闭流程。
`Core/Module` 和 `ClassManager` 提供装配各模块所用的已注册工厂与具名单例。

启动专用服务器时，`BF2::init` 进入 `BF2Engine::startGame`，
后者装配游戏并调用 `GameServer::startServer`。
服务器先构造并初始化 `NetServer`，再选择和验证地图。
即使没有 Bot，服务器也会实际开启网络监听。

Win64 专用服务器和本地开房的主机在所有模式下都允许最多 128 名真人和 Bot
共用名额（`[CHOSEN, not recovered]`）。`sv.maxPlayers` 限制总人数，
命令行参数 `+maxPlayers` 可覆盖该设置。地图大小单独决定关卡布局。
启用自动生成 Bot 后，`sv.coopBotCount` 指定补齐人数的目标，包含真人且受总人数上限约束。
两项设置都默认为 128。达到目标人数后，每加入一名真人，就会替换一个 Bot。
真人离开且玩家管理器已移除该玩家后，下一次 AI 更新会补齐空位。
合作模式按 `min(sv.maxPlayers, sv.coopBotCount)` 减去真人数来确定 Bot 名额，最低为零。
尚未选队的真人也占名额。`sv.coopBotRatio` 只决定一队分到的 Bot 比例，出现小数时向上取整。
加入、让位和补位都使用同一比例，不会强制两队的总人数相等。
Bot 重新绑定玩家对象时也要重新取得输入接口，旧接口随原玩家一起销毁。

地图布局和开局票数仍由各自的规则决定。合作模式按 16 人档查询基础票数，
其他模式按地图列表指定的人数查询，未指定时使用服务器人数上限。
原版合作和征服脚本再按 `sv.ticketRatio` 缩放票数。
渲染端把 128 个玩家姓名标签分成两批，每批使用独立的 64 行贴图和对应的着色器数组区间。

每方有 12 个六人小队（`[CHOSEN, not recovered]`）。`kSquadsPerTeam` 是可用小队数，
`kSquadSlots` 还包括未编组的 0 号。AI 为每个可用小队建立一个协调器。
小队编号仍占 4 位。完整同步和增量同步都使用邀请字节的第 0 位标记扩展，
该位为 1 时紧跟 5 位，分别表示第 8 至 12 队的邀请。扩展邀请要求双方使用匹配的重建版。
语音服务保留原有频道 0–37，从 38 起为每个新增小队分配两个阵营各自的队长和成员频道。
模组缺少两位数小队图标时，渲染器会生成对应的数字图标。

远程连接使用 ID 0–127。Bot 使用现有单字节 ID 范围的上半段，255 留给本地房主。
录像连接 129 不关联玩家。语音消息 103 保留 64 个远程条目和一个房主条目，
服务器每 5 秒逐个刷新编号 64–127 的远程连接。语音服务收到移除消息后立即清理对应会话，
若移除消息丢失，则在连续 15 秒没有刷新后的下一次每秒检查中清理。
GameSpy 的 `numplayers` 继续报告真人连接数。
可选字段 `bf2_rostersize`（83）统计当前所有玩家记录，包括 Bot。
扩容对局应使用互相匹配的重建版本。超过 64 人时原版客户端的兼容性仍待验证。

<a id="parallel-ai-and-navigation"></a>

### 步兵赶路冲刺

`[CHOSEN, not recovered]` 所有模组的步兵 `MoveTo` 路点移动都使用冲刺规则。
默认情况下，距目标到达范围超过 20 米且体力高于 55% 时，站立、未开火且寻路正常的步兵请求冲刺。
距到达范围不超过 7 米或体力降至 20% 时停止请求。实际移动仍受转向和角色状态限制。
追赶对象、避车和紧急避让沿用各自的行为逻辑。AI 读取士兵的实时体力，消耗与恢复由士兵模板管理。
加载 Bot 对局时，`GameLogic` 在 `AI/AIDefault.ai` 之后读取可选的
[`AI/InfantrySprint.ai`](mod-features.md#步兵赶路冲刺)。四项门槛由 AI 模块在设置初始化时恢复默认值。

### 烟幕遮挡

`[CHOSEN, not recovered]` 配了[烟幕半径和时间](mod-features.md#烟幕遮挡)的模板在触发后登记一个
独立于粒子的球形区域。主机和专服按模拟时间移除过期区域，回合重置和卸载清空区域。
AI 的视线查询和游戏的可见目标选择共用这份列表。烟幕不参与移动和物理碰撞，不改变网络事件格式。
当前按各端已有的触发事件生成烟幕，未增加给中途加入者的存量烟幕同步。

### AI 与寻路并行处理

本地 Win64 移植版使用 `Core/ParallelFor` 将 CPU 工作拆成同步执行的批次
（[CHOSEN, not recovered]）。本地开房的客户端和专用服务器加载同一个 AI DLL。
`BF2AI::init` 在服务注册后启动一个线程池。`BF2AI::clear` 在释放 AI 服务或卸载 DLL
之前等待所有工作线程退出。模拟线程负责第一段任务，也可接手尚未开始的任务。
小批量任务直接在调用线程中执行。批次之间，工作线程进入休眠。

默认情况下，Windows 按进程可用的物理核心数分配参与线程，其中包括模拟线程。
启动前可设置 `BF2_WORKERS` 指定额外工作线程数。设为零时串行执行。
线程数上限为调用线程留出一个逻辑处理器。地图、模组、数据包和插件接口均无需改动。

- 区域图和多边形网格的 A* 队列各自保留时间预算。每个并行搜索任务独占节点管理器、
  开放集和关闭集。任务完成后，由模拟线程轮转队列。这样，同一时间片内可以推进更多搜索。
- 障碍物扫描在信息网格保持不变时读取数据，为每个 Bot 分别写入结果。
  位置查询与导航状态变更仍在模拟线程执行。
- 听觉任务分批比较位置和阵营。模拟线程按声源和听者的原有顺序分派事件，
  并保留原有的时间片进度游标。

只有模拟线程可以提交批次。修改游戏世界、生成随机数和执行事件回调的操作都必须放在工作线程之外。
每个批次都必须在调用方返回前完成。

Win64 的 AI 插件在有可用工作线程时通过 `ClassManager` 的 `SimDispatchV1` 共享同步调度入口，
在停止线程池前撤销注册。引擎只在当前查询期间借用这个入口。未加载 AI、插件没有提供该入口、
没有额外工作线程或设置 `BF2_WORKERS=0` 时，网格计算在调用线程完成。

### 碰撞网格的空间索引

载具旋转更新中的网格相交查询使用 `Physics/CollisionFaceIndex.h` 的包围盒层次结构（BVH，
`[CHOSEN, not recovered]`）。两个网格的整体包围盒相交后，首次查询按需建立各自的
`col0` 局部空间索引。同一层的实例共享三角面和包围盒。建树时沿三个轴分别分桶，
优先选择两侧包围盒表面积按面数加权后总和最小的切分位置。分组过于悬殊时按数量平分。
每次查询使用当前变换遍历两棵树，跳过包围盒分离的区域。同一移动分支与多个目标分支配对时，
在本次遍历中复用变换后的节点包围盒和三角面。候选面仍使用原来的精确判定。

索引归主线程管理，键是当前 `CollisionLod` 内的包围盒地址。切换几何体时使用新层的索引。
添加顶点或面、重新载入数据、销毁该层时清除对应条目。每次重建索引都会分配新编号，
即使地址被复用，旧的接触结果也不会命中。

防穿模检测按两个索引的有序编号、中立姿态的相对矩阵和局部支点复用安装接触范围。
首次遇到相交面时才测量该范围，测完继续处理当前面。如果两个节点或三角面的包围盒交集
连最远的角点都严格位于已测得的接触球内，整块交集都属于允许接触的区域，可以直接跳过。
这个筛选不计入额外的 5 毫米容差。完全位于球内的共边、共顶点接触不再因为裁剪舍入
而误报阻挡。球面边界和容差带仍走精确判定，未能确定接触点时仍按阻挡处理。
同一安装关系下，只有当前相对矩阵逐位相同时才能复用最近的阻挡判定。
缓存容量固定，条目被替换后按原精度重算。
这些数据只保存在主线程内存中，不写入资源或网络包。

Win64 x64 使用基础 SSE2 指令并行计算顶点与包围盒的三个坐标，保留原来的乘加顺序、
双精度投影和接触判定。其他编译目标沿用标量计算。线程数不影响指令路径。

同一次查询先在模拟线程直接检查前 192 对候选面。接触范围已确定或正在测量中立姿态时，
后续每批最多缓存 1024 对。凑够 256 对才并行，每段至少 128 对，段数受实际可用线程数限制。
可能在途中更新接触范围的查询始终串行。工作线程只读取变换后的面和固定目标面，
独立计算相交与接触距离，模拟线程按原顺序处理结果和更新缓存。启用 `BF2_MODULE_TRACE`
时，首次完成并行批次后在标准错误输出记录候选面数。

### Win64 客户端主线程耗时

启动前将环境变量 `BF2_MODULE_TRACE` 设为已有的可写目录，即可采集主线程每帧耗时。
默认关闭。启动时创建 `modules-启动时间戳-进程号.csv`、`vehicles-…csv` 和 `smoke-…csv`，后缀相同。客户端通过 `ClassManager`
把同一份计数器交给 AI 和渲染 DLL，三个文件需配套构建。只有主线程写入计数器。
数据按帧缓冲，每 60 帧、遇到至少 50 毫秒的帧或有烟雾事件时刷新。

- `epoch_us` 是帧起点的 Unix 时间戳，单位为微秒。`frame_us` 从消息泵开始计时，
  使用单调时钟，保留超过游戏帧时长上限的部分。`gap_us` 包含上一帧输出记录的时间。
  分析对局时结合 `game`、`menu`、`focus` 和 `IdleSleep_us` 排除菜单与后台停顿。
- 各段的 `_us` 是本帧累计经过的微秒数，`_n` 是计时次数。
  `ticks` 是引擎计划步数，`SimStep_n` 是实际模拟步数。多步帧要结合步数判断每步开销。
- 分项包含下级时间。先看 `GameUpdate`、`FrameObjects`、`Render` 等主循环阶段，
  再看 `SimStep` 内的 `SimAI`、`SimPhysics`、`SimCollision`，或 `RenderFrame` 内的
  `DrawWorld`、`DrawHud`、`DrawPresent`、`DrawQueryWait`。上下级耗时不能相加。
- `JobDispatch`、`JobMain`、`JobWait` 分别统计并行批次的分发、主线程执行和等待尾部任务。
  串行回退不计入这三项。渲染计时反映主线程调用和等待耗时，GPU 执行时间需另行采集。

#### 载具更新和烟雾事件

- `vehicles` 每行是一次非步兵受控对象更新。用 `frame` 和帧内从 1 开始的 `step` 对齐模拟步，
  用 `root_id` 合并同一车体上的多个座位。`root` 是顶层模板，`controlled` 是本次更新的车体或座位模板。
  `player` 是玩家编号，`bot` 为 1 表示机器人。非步兵受控对象也可能包含其他类型，分析时看模板名。
- `total_ns` 是本次遍历耗时。每个节点只计自身的 `handleUpdate`，按受控对象、乘员本体、
  其他子对象、特效和发射器分到 `body`、`occupant`、`child`、`fx`，余下的遍历和计时开销记入
  `other_ns`。`slowest` 和 `slowest_ns` 标出最慢一次节点调用，已包含在分项中。
  `modules` 中相应的 `Vehicle*` 分项以微秒汇总，均包含在 `PlayerVehicleUpdate` 内。
- `smoke` 用 `frame` 和事件发生时的 `epoch_us` 与另两表对齐。`bot_input` 表示 Bot 发出输入，
  `spawn` 记录实际生成的对象，每个对象一条。采集范围包括模板启用 `botCountermeasure`
  或来源、生成对象模板名含 `smoke` 的事件，不区分大小写。用车体编号和来源模板区分不同用途。
  `screen_start` 记录逻辑烟幕的生成，`effect_start` 记录名称含 `smoke` 的特效通过距离检查并开始启动的时刻，可能包括受损冒烟。
  独立特效的根对象可能已脱离载具，未知玩家和操作者类型记为 -1。一次输入可能对应多个对象和特效。
- `PlayerBotCountermeasure` 记录 Bot 输入判断与处理。`ParticleUpdate` 和 `ParticleDraw`
  记录全部粒子系统更新和绘制调用在主线程上的耗时。分析烟雾时对比事件前后相同模拟步数的帧。

### 地图加载与主循环

选定地图后，执行流程进入 `GameServer::loadPath`，再进入 `GameLogic::load`。
加载过程会挂载内容、执行关卡的控制台脚本、初始化游戏模式的 Python 代码，
并通过引擎的事件和对象系统发布游戏世界状态。执行顺序会影响结果。
脚本命令依赖已注册的类型与资源，同步加载事件也可能在加载函数返回前调用其他子系统。

在客户端，`GameLogic::beginLoadStats` 先发布加载标志，通过 `MusicPlayer`
淡出主菜单或回合间音乐，释放旧菜单，随后发送加载画面事件（BF2.exe `0x4EC030`）。
只有在运行时处于专用服务器模式时，回调间隔才会设为 1/30 秒。
客户端保留配置的间隔，初始值为 0.5 秒。客户端加载回调通过 `System::sleep(0)`
让出执行时间。若应用程序实例存在，还会调用 `BF2::handleInGameWinMessages`。
该方法保留各平台的事件循环与退出处理。进程工作集管理仍待在
`loadcallback-client-preamble` 边界还原。

录像成功开始播放后，会通过 `BF2HudManager::setPaint(false)` 禁用 HUD
绘制和更新（BF2.exe `0x40653A`）。光照贴图工作节点接受非空玩家的出生组选择，
但不会发送游戏请求（`0x4E1C42`）。普通客户端沿用正常请求流程。

`BF2::run` 每轮都调用 `BF2Engine::mainLoop`。计时逻辑确定服务器的模拟步数与时间步长，
`GameServer::update` 协调连接处理、模拟、事件与状态发送。加载期间还会执行特殊更新流程，
因此仅观察到更新调用，无法确认常规模拟是否已运行。

关闭流程包括卸载游戏、释放所有者对象和引用、停止监听以及等待接收线程退出。
完整的启动测试还须检查正常关闭、立即复用端口及重新加载。
每次报告测试结果时都应记录配置和实际执行的路径。方法已存在并不意味着运行时已经执行过它。

<a id="radio-spam-accounting"></a>

## 无线电消息的防刷屏计数

每个 `Player` 各自持有无线电和聊天消息额度。普通无线电消息在提交时扣减额度，
以 `AUTO_` 开头的套件使用消息则免扣。服务器转发前会将玩家 ID 的低字节与 `0xFF` 比较，
再决定是否计数。房主的 ID 为 255，提交和转发共用同一个计数器。
远程玩家在服务器上有独立的计数器。原生移植版必须保留这项低字节比较。
若改为将整个整数与 `-1` 比较，房主会被重复扣减额度，本应免扣的消息和 Bot 生成的
服务器消息也会记到房主名下。原版检查位于 BF2.exe `0x4C8E8B`–`0x4C8E9D`、
Windows 专用服务器 `0x445F2B`–`0x445F3D` 和 Linux ia-32 `0x080AEBCB`–`0x080AEBE4`。

医护兵成功救活队友后自动发送的 `get_up` 语音沿用原版计数方式。
房主提交时（BF2.exe `0x4E1381`–`0x4E1393`）和客户端通过 HUD 事件 51
提交时（`0x75A7E0`–`0x75A7FA`）均计数，服务器转发时按上述玩家 ID 规则处理。
HUD 事件 51 用前 32 字节存放消息名，随后在偏移 `0x20` 处存放频道。
受限玩家的救援语音会被拒绝。本地真人玩家会在频道 14 收到 `spam`，
同时收到 `HUD_HUD_MENU_CHAT_SPAM_MESSAGE`。专用服务器跳过房主通知。
这条语音与使用电击器时免扣额度的 `AUTO_MOODGP_usingshockpaddles` 消息分开处理。
[AI 无线电修复](retail-fixes.md#ai-radio-messages-consume-one-allowance)
让以 AI 玩家身份发送的消息仅在转发时计数一次。限流器会重置整个时间窗口，
不会逐条移除消息。Windows 构建在比较时保留世界时钟返回的双精度值，
Linux 专用服务器每次读取后都会舍入为单精度。世界时间的单位为秒。
`Code/Tests/radio_spam_runtime.py --engine-build
<build-directory> --output <check-directory>` 使用已编译的 macOS 客户端和专用服务器目标文件，
检查消息提交、远程 HUD 分派、转发、时钟边界和套件使用。检查期间无需启动游戏、
打开设备或建立套接字。测试夹具从源文件编译成功救援后的通知分支，
未覆盖生命值变化、救援资格或正式对局。

<a id="debugger-detection-at-startup"></a>

## 启动时检测调试器

`[CHOSEN, not recovered]` 在所有平台上，`Core/SystemInfo.cpp` 的
`PosixSystemInfo::getIsDebuggerInstalled` 都返回 false。
Windows 也沿用 Linux 服务器的返回值（ia-32 ELF `0x083D2C80`）。
Windows 原版（`BF2.exe` `0x004C47A0`、`bf2_w32ded.exe` `0x00442990`）
读取 `SOFTWARE\Dice` 的 `forceNoDebugger` 覆盖值
（`BF2.exe` `0x004C47C8`、`0x004C47E5`、`0x004C4809`），
检查 Visual Studio 7.0/7.1 的 Visual C++ 注册表项（`0x004C48DE`、`0x004C4900`），
再读取 AeDebug 的 `Debugger` 值（`0x004C4922`、`0x004C4945`、`0x004C4967`）。
该逻辑排除包含 `drwtsn32` 或 `drwatson` 的命令（`0x004C4992`、`0x004C49B8`），
最后返回布尔值（`0x004C4A14`）。这里查询的是已注册的调试器。

即使原版会报告已注册调试器，OpenBF2 仍按没有调试器的情况启动。
在非专用模式的客户端中，`BF2Engine::init` 将 `hack-ignore-asserts` 清零为 `0`。
除非提供 `+seh 0`，`Game/Main/BF2.cpp` 中 Windows 版的 `bf2WinMain` 包装函数
会保留用于生成崩溃转储的 SEH 保护范围。原版在检测结果为 true 时会跳过标志重置和 SEH 保护。
专用服务器模式只查询结果，不重置标志。

<a id="squad-asset-requests"></a>

## 小队支援请求

支援请求通过 `IssueSquadOrderEvent`（24）以命令类型 2 传到
`SquadManager::issueRequest`。请求保存并广播后，如果小队有队长且 AI 已初始化，
就会发送 ECAI/15，携带完整的 `SquadOrder`、阵营、小队和第一个点。
`AIEventListener` 将炮击、无人机、载具空投和补给请求转交战略 AI。
接着在本地发送队长的 ECHud/30 通知。若是合作模式中的远程队长，则通过 `PostRemoteEvent` 发送。
AI 未启用时，只有 ID 为 255 的队长走本地通知流程。
如已指派指挥官，队长收到通知后还会发送指挥官的 ECHud/29 通知。
客户端和专用服务器使用相同的顺序（`BF2.exe` 0x4E60F0、专用服务器 PE 0x45E710、
Linux x86 ELF 0x0811DAE0）。

支援授权沿用原版规则，将发送者 ID 的低字节与完整的指挥官 ID 比较。
AI 的本地发送者 ID 为 -1，取低字节后变成 255，与空缺的指挥官 ID（-1）不匹配。
恢复请求传递后，AI 处理与 HUD 反馈随之恢复，但指挥官缺位时仍无法授权支援。
AI 对无人机请求设置 30 秒冷却时间，其他请求为 60 秒。
冷却期间的拒绝回复排入队列，延迟 2–5 秒发送。请求炮击要求仍有可用火炮。
当真人担任本队指挥官时，AI 暂停自动处理请求。

配置好 macOS 构建后，可运行
`python3 Code/Tests/commander_requests_runtime.py out/build/<directory>`，
分别用两种构建目标宏进行无界面检查。测试夹具使用模拟的小队、传输、时钟与支援观察器，
执行正式的请求、监听器、传递、策略和支援事件代码。它不会启动游戏，也不验证关卡内支援对象的创建。

<a id="client-audio-defaults"></a>

## 客户端音频默认设置

`[CHOSEN, not recovered]` 在所有平台上，新建配置和手动恢复音频默认值时，
都选用 `hardware` 音频后端和 `High` 音质。物理内存取整后低于 768 MB 时仍选用 `Low`。
用户依然可以选择 Software、Low 和 Medium。加载已有的 `Audio.con` 时，
仍通过原有设置函数应用文件中保存的值。
[按完整位宽读取内存](retail-fixes.md#new-profiles-get-the-audio-quality-the-memory-check-intended)
属于原版缺陷修复。优先使用硬件后端和 High 音质是单独的移植策略。
在 macOS 上，Software 配合 Low 或 Medium 可能丢失武器单发音效，硬件后端配合 High 可避开这条路径。
配置文件语法、后端索引、音质选项和网络协议均保持不变。

原版 `BF2.exe` 1.50 x86 在 `0x4B0C10` 指定 `software`，以 768 MB 为界选择
Low 或 Medium（`0x4B0C3F` 调用内存辅助函数，`0x4B0C44` 执行比较）。
应用设置的辅助函数 `0x4B1420` 将硬件后端映射到 BF2Audio 的后端 1（EAX 关闭）
或 2（EAX 开启），两者均请求 `DirectSound3D`。
BF2Audio 在 `0x100112A0` 建立后端表。位于 `0x100118F0` 的 `OpenALProvider::open`
加载 `BF2OpenAL.dll`，在 `0x10011A49` 将该设备名传给 `alcOpenDevice`。
打开失败时会关闭后端并返回错误 4，不会尝试软件后端。
`BfSoundEngine::openProvider`（`0x10005B70`）在失败时清除当前后端，
`initialize`（`0x10006FA0`）返回该错误。设置包装函数 `0x4B1750` 会重试先前的记录
（`0x4B179B`），重新播放音乐（`0x4B17AF`），最后返回最初的失败结果。

首次成功应用设置之前，构造函数（`0x4B1B20`）将当前后端留空并启用 EAX。
名称查找（`0x4B1240`）返回 -1，计入 EAX 后得到索引 0，对应表
`{6, 0, 1, 2, 3, 4}`（`0x8A3538`）的首项。因此重试这条记录时，会以当前音质打开
编号为 6 的软件后端。内存充足的机器现在默认使用 High。重试成功后会清除错误状态，
但仍返回最初的失败结果，请求的设置继续处于待应用状态。若此前已成功应用过设置，
失败后会重试上一次生效的后端和音质。这些流程来自各平台共享的还原代码。

当系统没有实际的硬件加速能力时，各平台的原生 OpenAL 后端已能选用可工作的默认输出设备。

| 平台 | 选择硬件设备的方式 |
| --- | --- |
| macOS | `OpenAL.framework` 接受 `DirectSound3D` 并打开默认输出，实测结果见[音频（S2.5）](macos-port.md#audio-s25)。BF2OpenAL 和 OpenAL32 两个名称都加载该框架。 |
| Windows | [随包提供的 OpenAL Soft 1.25.2](ci-releases.md#openal-soft-in-the-windows-clients) 在 [`alcOpenDevice`](https://github.com/kcat/openal-soft/blob/1.25.2/alc/alc.cpp#L2770-L2798) 中把 `DirectSound3D`、`DirectSound` 和 `MMSYSTEM` 视为默认设备的别名。它通过软件混音，无需硬件声卡。 |
| Linux | 对于非系统后端条目，`OpenALProvider::open` 向 OpenAL Soft（`libopenal.so.1`）传入空指针，选择系统原生默认输出（议题 #36）。 |

这些后端的硬件和软件选项会打开同一输出设备，首次应用设置的流程也已包含软件重试，
因此无需再添加软件重试。如果缺少库、没有输出设备或创建上下文失败，初始化仍会报错。
仅切换后端名称无法补上缺失的设备。

硬件后端可选用 EAX，缺少 EAX 时仍可启用。所有后端均可使用 High。
`applyRecord` 将其映射为引擎音质 0 和 32 个发声通道，BF2Audio 以 44100 Hz 加载采样。
只有 UltraHigh 要求使用 creative 后端，在其他后端上会降为 High。High 不会继续降级。

`Code/Tests/audio_settings_runtime.cpp` 通过实际的设置管理对象和带类型的音频观察器，
检查内存门槛、保存的逐行内容、已有的 Software/Low/Medium 配置及所有后端的 High 音质。
它还检查首次打开硬件后端失败、随后重试软件后端成功的流程，确认 High 音质和包装函数
最初的返回结果都得到保留。在 Windows x86 上使用配套的 `.cmd` 脚本，
在 macOS x86_64 上运行 `sh Code/Tests/audio_settings_runtime.sh <build-directory>`。
该测试夹具不会打开音频设备。

<a id="client-menu-fonts"></a>

## 客户端菜单字体

主菜单、暂停菜单和回合间的 Flash 菜单使用居中的 4:3 视口。
菜单渲染器用黑色填充未使用的像素，播放器把指针坐标映射到同一个矩形内。
游戏世界和 HUD 仍使用所选显示模式的完整后缓冲区。

菜单宽度既非 800 也非 1024 时，字体缩放比例不为 1。例如在 1280x800 面板上，
菜单宽度为 1066。此时 RendDX9 保留原版字形布局和行宽测量方式，
将每个字形四边形对齐到整数像素。单词内相等的字体单位间距对应相等的像素间距，
整个单词仍在原版占用范围内居中。原版将字体单位位置缩放到分数像素，导致字母间距不均
（`GeomMisc/FontSystem/GlyphPixelSnap.h`）。详见[议题 #45](https://github.com/kr4uzi/OpenBF2/issues/45)。

重建客户端会自动按输出分辨率绘制菜单文本。放大位图字体时，RendDX9 将原版图集与
已加载 SWF 影片中的字形轮廓匹配。匹配成功后会生成更高分辨率的纹理，
同时保留原有的字形位置、步进宽度和字偶距。未匹配的字体与字形保持原有的位图外观。
出生和指挥官 HUD 的字体页也使用同一匹配器。SwiffPlayer 和 RendDX9
通过引擎的具名单例注册表交换轮廓。Windows 将两个插件作为独立的 DLL 加载时，
这一机制同样有效。SWF 曲线精度取决于输出像素与影片像素的比例。

如果菜单字体的最佳匹配仍较差（误差大于 0.05），加载下一部影片时会重新匹配。
若结果更好，就替换该字体的纹理。可用字体取决于影片加载顺序。
经主菜单进入时，`DynamicText_13` 最初匹配到 TradeGothic（误差 0.096）。
直接进入加载画面时，匹配到 Helvetica Condensed Bold（误差 0.011）。
详见[议题 #42](https://github.com/kr4uzi/OpenBF2/issues/42)。

<a id="client-display-modes-and-hidpi-ui"></a>

## 客户端显示模式与 HiDPI 界面

重建客户端共用以下 `[CHOSEN, not recovered]` 策略，
实现位于 `RendMisc/DisplayModePolicy.h` 和 `Menu/MenuViewport.h`。

- **新建配置的分辨率**。所有平台都优先选择显示模式列表中不超过桌面尺寸的最大模式。
  Windows 和 Linux 列出像素尺寸。macOS 列出图形界面可用的逻辑点尺寸，
  若存在 HiDPI 模式，上限为最大的 HiDPI 逻辑尺寸。因此在 Apple 芯片的机器上，
  新建配置能选到桌面的逻辑点尺寸。例如 M2 桌面设置为 1470x956 时，
  选用 1470x956，而非对应的 2940x1912 物理像素尺寸。
  若没有适合桌面的模式，优先选择列表中为桌面尺寸整数倍的模式，
  否则选择大于桌面的最小模式。在 macOS 和 Linux 上，未指定 `+szx/+szy` 的全屏启动，
  以及显示器未列出的引擎默认尺寸（预设的 800x600、1024x768 和空配置的 800x600@60Hz），
  均按同一规则选取模式。窗口模式启动或显式给出 `+szx/+szy` 时保留指定尺寸。
- **其他配置的分辨率**。若显示器未列出配置中的分辨率，运行时采用列表中最接近的模式
  （见[议题 #4](https://github.com/kr4uzi/OpenBF2/issues/4)）。
  在用户重新设置分辨率之前，`Video.con` 保留原有值。
- **设备重置**。每次成功重置设备后，日志都会记录后缓冲区大小、显示模式、刷新率、
  全屏状态、垂直同步和多重采样设置。
- **控制台**。从 1350 行像素起，控制台按整数倍绘制。缩放倍数为后缓冲区高度除以 900
  后四舍五入的结果，1600 和 1800 行为 2 倍，2250 行为 3 倍。位图字体采用点采样绘制成像素块。
  显示行数按原版控制台在 1440x900 下所占的屏幕比例确定，最多保留原版的 20 行。
  例如，屏幕高度为 1600 像素时显示 18 行。低于 1350 行像素时沿用原版控制台。
- **macOS 菜单光标**。`.ani` 光标按 `MenuViewport::bitmapScale` 放大，
  缩放倍数取 4:3 菜单视口高度除以 600 后的向下取整值，最低为 1。
  高度低于 1200 行时为 1 倍，1600 和 1664 行时为 2 倍，1912 行时为 3 倍。
  这样，光标相对于界面的大小不会超过 800x600 菜单中的比例。
  屏幕上每个光标像素覆盖相应倍数的后缓冲区像素，并限制在 0.5 至 4 个逻辑点之间
  （`Platform/macOS/CursorScale.h`）。例如，在 1440x900 点的桌面上以 2560x1600 全屏显示时，
  每个光标像素占 1.125 点。
- **macOS 画面缩放**。Core Animation 仅在整数倍放大绘图表面时使用最近邻过滤，
  其余情况使用线性过滤，避免在 Retina 面板上以 800x600 或 1650x1050 全屏显示时出现锯齿。

<a id="client-menu-mouse-queue"></a>

## 客户端菜单鼠标队列

`[CHOSEN, not recovered]` `SwiffPlayer::update` 会先丢弃队列中与下一次采样相同的鼠标采样，
然后沿用已还原的逻辑，每帧向影片传递一个排队的采样
（`External/gameswf/SwiffPlayer/QueuedMouse.h`）。
加载画面和回合结束画面（`BetweenRoundsLogic`）按 30 Hz 的输入节拍将指针状态送入队列。
当帧率低于每秒 30 帧时，同一帧可能重复加入相同状态。
若不去重，队列会逐帧增长，影片中的指针也会逐渐落后于实际操作。
例如在每秒 17 帧时，关卡加载完一分钟后点击 JOIN GAME，按钮要等将近一分钟才会收到点击。
影片仍按原顺序每帧接收一个采样，所有不同的指针状态和按键变化都会保留。
每帧最多一个输入节拍时，队列中没有可丢弃的采样。每秒超过 30 帧时通常如此。
`bf2_swiff_queued_mouse_check` 模拟这两种速率。
若在同一帧内按下并松开鼠标按钮，该画面仍感知不到这次操作，与还原行为一致。

<a id="anti-aliasing-change-without-a-restart"></a>

## 更改抗锯齿无需重启

`[CHOSEN, not recovered]`，见议题 #60 (https://github.com/kr4uzi/OpenBF2/issues/60)。
原版每次更改抗锯齿设置都会提示“需要重启”（“restart needed”，`VideoSettings::needsRestart`）。
`VideoSettings::applyToOptions` 仅在设置库中的 `GSLoadLevel` 为空时下发抗锯齿级别，
因此对局结束后再修改，回读设置时就会丢失这次修改。

这两处现统一遵循 `RendMisc/AntialiasingPolicy.h` 中的规则。
未加载游戏时，点击“应用”会下发级别，无需提示重启。游戏已加载时不下发级别，保留重启提示。
渲染器沿用启动时的流程切换级别。`videoOptionsChangeResolution` 会重置设备、
探测多重采样支持并重建宏定义。
为避免旧状态残留，渲染器做了两项调整。首先，探测前会清除原本只置位不清零的
强制启用和禁用标志字节，再重新计算。其次，若切换改变了 `HASALPHA2MASK` 宏定义，
渲染器会标记相关特效，在下一次加载关卡时重新加载
（`dirty116`..`dirty118`，与更改纹理过滤时相同）。
地形、植被、后期处理和渲染目标等其他多重采样使用方会在绘制时读取状态，
或在设备重置时重建。`bf2_antialiasing_policy_check` 覆盖上述策略，
渲染器部分仅做过代码审查。

<a id="client-menu-disconnect"></a>

## 从客户端菜单断开连接

原版 `mainMenu.swf` 的断开连接页面通过 UpdateManager 将
`dice.bf2.Logic.disconnectGame` 加入队列，显示断开连接对话框并轮询
`Logic.isGameRunning`。如果缺少原生回调，游戏会继续运行，页面将一直等待。
重建插件在 `SwiffPlayer.cpp` 中注册此回调。
回调向播放器的宿主请求关闭游戏，另行从注册表查得的宿主负责忙碌光标。
注册表中的宿主可以缺失，播放器及其宿主则必须存在。回调忽略参数，保留 ActionScript 原有的结果值。

这段桥接逻辑遵循原版 x86 BF2 1.50 `SwiffPlayer.dll`
（MD5 `b4ef39939007a555f23829824c021e35`）。
`0x1004DFC3` 处的注册代码绑定 `0x1004CB10` 处的回调，
`0x10013520` 建立光标和忙碌状态的作用域。回调调用宿主的 `+0xB4` 槽位。
在 BF2.exe 中，位于 `0x491860` 的 `SwiffHost::requestShutdownGame`
把事件 17 加入队列，位于 `0x40BD10` 的 `BF2Engine::renderMenu`
通过 `shutdownGame(false)` 处理此事件。
位于 `0x486C90` 的 `SwiffHost::isGameRunning` 报告全局游戏对象是否仍存在。
返回 false 后，影片会关闭对话框。影片库只供客户端使用，专用服务器 ELF 中没有对应的回调。
无需修改宿主布局、事件 ID 或网络协议。

`Code/Tests/swiff_disconnect_runtime.cmd` 通过解析已注册的 ActionScript 成员调用回调，
不会直接调用 `SwiffHost::requestShutdownGame`。
该脚本需要一个新建的原生插件目标文件目录和一个独立的测试输出目录。
它仍接受可选参数 `native`。测试让注册表和播放器分别使用不同的宿主，
借此发现光标归属错误。即使宿主返回 false，回调也必须保留调用顺序及调用方的结果值。
这项边界检查未覆盖已加入对局的客户端退出和重连稳定性。
回调之外的 `swiff-native-as-host`、`swiff-host-bodies` 和 `RW-88`
仍须按各自原有的要求还原与验证。

<a id="end-of-round-and-load-game-menus"></a>

## 回合结束与游戏加载菜单

`EndOfRoundLogic`（类 ID 121015）和 `LoadGameLogic`（121038）只实现了 `IMenuLogic`。
这两个类的工厂位于客户端模块列表中，排在 `BetweenRoundsLogic` 之后、
`LocalProfileManager` 之前（BF2.exe 1.50 x86 `0x430BDA` / `0x430C19`）。
专用服务器构建和客户端运行时的专用模式类列表均不包含这两个类。

原版分别分配 0x44 和 0x38 字节，主虚函数表地址分别为 `0x8A2AF8` 和 `0x8A2C08`。
两者都包含引用计数、启用和帧标志、借用的播放器、宿主、渲染器和控制台指针，
以及保存的控制映射名称。EndOfRoundLogic 还保存一个表示鼠标按键的字节和两个坐标。
原生指针与 STL 成员采用重建宿主的 ABI，在 macOS x86_64 上的对象大小分别是 88 和 72 字节。
这些原生大小不能用于验证原版 x86 布局。

EndOfRoundLogic 加载 `EndOfRound.swf`，禁用鼠标设备并转发缓存的指针状态。
游戏存在且没有待处理的宿主请求时，按 Escape 会将菜单事件 15 加入队列。
`BF2Engine::activateMenu` 接受该类 ID
（`0x4033B0`，选择位置 `0x403426`，创建调用 `0x40344C`）。
LoadGameLogic 加载 `loadGame.swf`，激活所有输入设备，
采样未经缩放的鼠标轴值，乘以 30 后截断，并在控制台打开时转发控制台输入。
游戏存在时，按 Escape 会将事件 9 加入队列。
原版可执行文件中未发现直接创建 LoadGameLogic 的调用方，
发布它的工厂不会增加新的菜单切换路径。

两种菜单逻辑都会先启用菜单，再查找影片服务。缺少所需服务时保留部分状态，
销毁时禁用并卸载菜单。原版的尺寸调整回调和窗口 Escape 键回调均为空函数。
菜单输入没有返回值，引擎也不使用调用结果。
ModuleGame 事件 3 和 9 仍选用独立的 `BetweenRoundsLogic`
作为加载和回合间画面（`0x410865`）。事件 7 和 8 均不会创建上述两个类。

`Code/Tests/menu_logics_runtime.py <build-directory>` 通过无界面的协作对象，
检查正式代码的类列表、工厂查找、原生字段、生命周期和输入流程。
它不打开窗口，也不初始化游戏、内容或音频设备。它还检查专用服务器可执行文件，
以及这两个源文件按专用服务器模式编译出的目标文件，确认都不含这两个类。
影片显示效果和实际菜单切换仍须在客户端中单独验证。

<a id="object-owned-sounds"></a>

## 由对象管理的音效

武器组件通过 `SimpleObjectTemplate::createSoundFromTemplate` 请求
`Fire1P`、`Fire1P_Outdoor`、`Fire3P` 和其他音效采样。
客户端工厂以声音类 ID 9986001 查找 `S_<object-template-name>_<sound-name>`。
找到引擎模板且文件名非空后，工厂把该模板和所属对象传给 `BfSound::createSound`。
该接口会指定声音的所有者和遮挡评估器。载具、投射物、士兵和环境对象的音效也使用同一工厂。

原版 BF2 1.50 x86 客户端的实现位于 BF2.exe `0x624A20`
（文件 MD5 `4c843dcee79388341f72c3a7adb1ace6`）。
`0x608920` 处的武器初始化代码对全部 11 个武器音效槽位调用该实现。
重建代码保留了其中四次 `impl()` 调用、两次文件名读取，以及对运行时专用模式和声音接口缺失的检查。
带符号的专用服务器 ELF 在 `0x081F2760` 直接返回空指针，不执行任何查找。
共享源码现在只在 `DEDICATED=1` 时选择该服务器实现。
此前客户端也使用了服务器实现，导致开火逻辑进入音频引擎前，所有武器音效槽位就已为空。
本次还原未改变接口布局或声音文件格式。

`Code/Tests/weapon_sound_runtime.cmd <isolated-output-directory> client`
检查工厂的前置条件、所有者转发、全部 11 个武器音效槽位、第三人称单发和连发音效、
停止播放及声音释放。换用其他输出目录和 `dedicated` 参数再次运行，
即可检查服务器工厂是否返回空指针。
测试夹具在真实头文件下原样复制所选正式函数体，并编译实际的武器音效组件。
外围观察器不提供音频设备和游戏世界。可通过 `BF2_TEST_FACTORY_SOURCE` 选择修复前的源码版本，
确认客户端回归检查在修复前会失败。

工厂和武器组件检查覆盖了声音创建与播放请求分派。
实际加入对局的客户端能否发出可听见的声音，还需验证设备播放、第一和第三人称混音以及多次对局。
已有的 `bfsound-debug-draw` 待还原边界位于该工厂之外，保持不变。

士兵模板通过 `SoldierTemplate::templateInitialize`
（BF2.exe `0x5F4830`，ELF `0x081B8C20`）
和静态辅助函数 `SoldierSound::initTemplates`
（BF2.exe `0x7E2AD0`，ELF `0x083F2EC0`），
创建 `Death`、`Revive`、`Swim`、`Swim_Still` 和 `Swim_Sprint` 音效子模板。
这一步在管理器为士兵模板命名后、`.tweak` 文件激活并配置子模板之前执行。
缺少这一步时，原版 `ObjectTemplate.active S_<soldier>_Death` 会选中一个不存在的模板，
运行中士兵的 Death 声音查找就会返回空指针。
客户端和专用服务器都会创建这些子模板，专用服务器创建声音时仍返回空指针。
死亡消息分派和第一人称伤害判断沿用原版逻辑
（`Soldier::handleMessage`，BF2.exe `0x5A7570`、ELF `0x081ACD90`，
以及 `SoldierSound::die`，BF2.exe `0x7E2CB0`、ELF `0x083F35E0`）。

当客户端不处于专用服务器模式，且模板的 `groundContactVolume` 大于单精度浮点数的
机器精度时，根载具初始化还会创建 `GroundContactSound`
（BF2.exe `0x5FA887..0x5FA93A`，构造函数 `0x5F4CB0`）。
其固定声音节点借用载具。载具拥有声音载体，并在删除载体前停止和释放声音。
分配完成后才查找车轮。现有的逐步更新和材质变更流程
（`0x5FBCDB..0x5FBD67`、`0x5F4DD0`、`0x5F4D20`）
通过比例控制器驱动保留的空声音或材质对音效。专用服务器中的载体保持为空。

<a id="client-material-effects"></a>

## 客户端材质特效

`Soldier::triggerFootStepEffect` 遵循 BF2.exe `0x5A7A50..0x5A7C08` 的逻辑。
当站立的士兵有操控者、处于非第一人称视角且在相机距离限制内时（默认 20 个单位），
就会创建材质对特效。变换包含配置的垂直偏移和根据速度计算的提前量。
特效组合对象先接收碰撞平面，然后才设置变换、初始化并接收消息 0。
专用服务器保留空函数体。客户端首次预缓存时，`EffectBundleTemplate::preCache`
还会在调用基类实现后预加载子级网格粒子的几何资源（`0x642250`）。

早期仅还原了飞行器下洗气流特效模板 `AirDraftEffectBundleTemplate`。
原版客户端的工厂位于 `0x646880`，通过 `0x646400` 构造大小为 0x1D0 字节的 x86 对象。
重建客户端现已实现运行时对象 `AirDraftEffectBundle`。其布局、虚函数重写和材质、特效、声音的所有权
见[下洗气流特效还原约定](recovery-notes/Game/air-draft-effect-bundle.md)。

<a id="content-and-the-console"></a>

## 游戏内容与控制台

客户端通过 `AirDraftEffectBundleTemplate` 工厂创建飞行器下洗气流特效，
专用服务器工厂返回空指针。运行时根据飞行器引擎状态和向下方对象、地形发起的查询，
选择材质单元对应的特效和声音。客户端虚函数表、生命周期、原版飞行器引用和验证范围
见[下洗气流特效还原约定](recovery-notes/Game/air-draft-effect-bundle.md)。

`.con` 文件是引擎可执行的配置。控制台将 `ObjectTemplate.*`、`Object.*` 和 `sv.*`
等命令名绑定到带类型的引擎操作。模板描述对象共享的定义，游戏世界中的对象实例保存运行时状态。
注册顺序和加载顺序共同决定脚本可用的名称和资源。

`FileManager` 负责解析散装文件路径和已挂载归档。
工作目录、模组路径、归档顺序和关卡目录都会影响查找。
遇到命令或资源缺失时，先从注册或加载环节排查原因，再考虑添加备用处理。
Python 游戏模式使用嵌入式解释器和原生绑定。绕开这些脚本的测试夹具无法验证正式内容加载流程。

下面的查询和管理命令已在客户端与专用服务器中注册。
游戏逻辑命令要求存在活动的游戏逻辑对象。消息命令还要求该对象持有语音消息管理对象。
修改玩家信息时，目标玩家必须处于活动状态。

| 命令 | 参数与结果 |
| --- | --- |
| `pythonHost.sendCommand` | 一个命令字符串和最多八个可选字符串。以 `(command, argsTuple)` 的形式分派 Python 事件 `ConsoleSendCommand`（33）。省略的参数为空字符串，只移除末尾的空参数。访问级别 2，即使没有执行任何处理函数也返回布尔值 true。 |
| `squadManager.changeSquadName` | 参数为小队名和布尔值，返回 void。重命名本地真人玩家所在小队。缺少本地玩家或小队管理器时不做操作。接口接受但忽略布尔参数，传给管理器的值始终为 false。若重命名遭拒，发送 HUD 事件 15。访问级别 2，类别 0，要求存在全局游戏对象和活动的玩家管理器。 |
| `squadManager.listSquadMembers` | 阵营和小队编号均为整数。按玩家管理器中的顺序逐行返回成员，格式为 `id:<id> <name>`，每行末尾都有换行符。访问级别 2，类别 0，要求存在全局游戏对象和活动的玩家管理器。 |
| `squadManager.listSquads` | 参数为整数阵营编号。列出 ID 0 至 12 中实际存在的小队，输出格式为 `id:<id> <name> is private.` 或 `id:<id> <name> is public.`，每行末尾都有换行符。缺少小队管理器时返回空字符串。访问级别 2，类别 0，要求存在全局游戏对象。 |
| `gameLogic.getTeamLanguage`、`gameLogic.getTeamName` | 输入阵营编号，返回配置的字符串。 |
| `gameLogic.defaultLevel` | 无参数时读取名称，提供一个字符串时设置名称。 |
| `gameLogic.setKit` | 参数依次为阵营、套件类型、套件模板和士兵模板。原版七种套件类型均可用完整名称、简称或数字表示，如 `KTMedic`、`Medic` 或 `5`。未知标识会选中表示无套件的哨兵值 13。 |
| `gameLogic.teleportTo` | 位置坐标用斜杠分隔。移动本地真人玩家控制的载具，若有缓存的物理节点则重置该节点。要求 `GSIsServer` 为真且游戏逻辑处于活动状态。 |
| `gameLogic.teleportCameraTo` | 位置坐标用斜杠分隔。移动本地真人玩家当前的相机对象。要求 `GSIsServer` 为真且游戏逻辑处于活动状态。 |
| `gameLogic.getNumberOfTickets` | 参数为无符号阵营编号。阵营 1 或 2 返回当前兵力值，其他阵营返回零。要求 `GSIsServer` 为真且游戏逻辑处于活动状态。 |
| `gameLogic.messages.playRadioMessage` | 参数依次为阵营、消息名、语音名和过滤器名，返回整数消息结果。 |
| `gameLogic.messages.playHelpMessage` | 输入帮助键名，返回整数消息结果。 |
| `player.pickup` | 输入物品模板名，在服务器上将物品添加给受控士兵。 |
| `player.moveTo` | 位置坐标用斜杠分隔。在服务器上移动根载具，若遭拒则返回说明字符串。 |
| `Player.create` | 输入玩家类名和玩家名，以 `-1` 请求自动分配 ID，返回玩家指针。 |
| `Object.template` | 当前活动对象的只读模板指针。 |
| `ObjectTemplate.writeBinary`、`ObjectTemplate.readBinary` | 接受一个文件名，不执行操作，与原版一致。 |
| `kitTemplate.getType` | 无参数。返回当前活动 AI 套件的类型标识，范围从 `KTSpecops` 到 `KTExtended6`。超出范围时不输出标识。 |
| `reservedSlots.configFile`、`reservedSlots.load`、`reservedSlots.save` | 分别用于读写文件名、加载对应的控制台脚本或保存当前列表。加载和保存返回布尔值。 |
| `reservedSlots.addNick`、`reservedSlots.removeNick`、`reservedSlots.clear`、`reservedSlots.list` | 分别用于添加或移除一个昵称、清空列表或返回用换行符分隔的昵称。管理员访问级别 1。 |
| `sv.maxConnectionType` | 无参数时读取连接等级名称，传入一个名称时设置等级上限。名称区分大小写，`CTConnecting`、`CTModem28Kbps`、`CTModem56Kbps`、`CTCable128Kbps`、`CTCable256Kbps` 和 `CTLanT1` 依次对应值 0 至 5。未知名称和数字标识均选中值 6，输出 `CTNumTypes`。管理员访问级别 1。 |

例如，在 `serversettings.con` 中写入 `sv.maxConnectionType CTCable256Kbps`
将等级上限设为 4。执行 `sv.maxConnectionType` 可回读名称。
传送命令需要本地真人玩家。无界面服务器通常没有本地真人玩家，此时命令不会改变游戏世界。
相机传送使用当前相机，也适用于载具相机。

`pythonHost.sendCommand` 需要宿主指针和已运行的解释器。
宿主的正常初始化条件和回合状态仍决定哪些处理函数会执行。
返回的布尔值不反映 Python 命令是否成功。原版 `bf2.stats.fragalyzer_log`
处理函数接受 `pythonHost.sendCommand falog 1`，用于启用本回合的 Fragalyzer 日志，
也可用 `falog 0` 关闭日志。当该处理函数已初始化且回合正在进行时，
Python 输出会报告日志状态，启用时还会给出所选的日志文件名。

`GameServer::init` 期间，服务器通过虚拟文件系统从
`<GSModDirectory>/settings/reservedSlots.con`（通常为 `mods/bf2/settings/reservedSlots.con`）
加载预留席位的昵称。`+rsconfig <file>` 可以覆盖该文件名。
每行采用 `reservedSlots.addNick "Nickname"` 语法，`reservedSlots.save` 也按同一格式写入。
初始化后，管理员可通过 `reservedSlots.configFile` 和 `reservedSlots.list`
核对选定的文件与已加载的昵称。加载会与现有列表合并，如需替换，应先明确清空再重新加载。
添加昵称和检查预留资格时，会把开头到第一个空格为止的内容作为战队前缀去掉。
移除昵称时则必须与已保存的拼写完全一致。匹配和去重都区分大小写。

客户端与专用服务器共用的控制台命令表还提供下列设置和查询命令。

| 对象 | 命令和属性 |
| --- | --- |
| `Console` | 设置包括 `workingPath`、`echo`、`echoErrors`、`maxLineSize`、`maxHistorySize`、`maxCommandHistorySize`、`useRelativePaths` 和 `allowMultipleFileLoad`。可执行 `listVariables [prefix]`（默认 `v_`）、`listConstants [prefix]`（默认 `c_`）、`run <file> [arg1..arg4]`、`bindKeyToConsoleScript <1..12> <script>`。通过 `getArgumentTypes`、`getEnumName`、`getRange`、`getReturnType`、`getDelta`、`hasBundledType`、`getTypeDescription`、`isDynamic`、`isSetGet`、`hasRange`、`getCategory` 和 `getActiveMethods` 查询注册表的反射信息。 |
| `FileManager` | `addPath <path>` 将路径放在搜索和写入路径列表首位。还提供 `fileExists`、`deleteFile`、`moveFile <from> <to>`、`copyFile <from> <to>` 和 `mountArchive`。复制操作沿用原版传入的第三个参数 `true`。POSIX 文件系统在目标已存在时拒绝复制，目标不存在时创建硬链接。 |
| `InputDevices` | `setInvertAxis <device> <axis> <bool>` 和 `setAxisScale <device> <axis> <float>` 在设备不可用时返回 false。 |
| `ObjectTemplate` | 粒子属性 `nearCullingEnable` 仅用于普通精灵，`isStaticSystem` 用于精灵、网格、轨迹和 NSA 系统。两者的访问级别为 2，类别为 Emitter。`setToolTipType <name>` 接受完整的 `TT*` 名称或简称，区分大小写，未知标识和数字均选中 22。`vehicleCameraShake` 接受 `CstNoShake`、`CstExplosion`、`CstMachinegun`、`CstHitShake`、`CstDieShake` 和十进制数 -1..3。`grip` 接受八个 `PGF*` 位名称及其 `c_` 形式，也可将数字规范化。公开的取值范围仍为 0..7，写入时不做截断。`zoom.changeCameraViewMode` 和 `zoom.startCameraViewMode` 接受 `CVMFirstPerson`、`CVMInside`、`CVMNose`、`CVMChase`、`CVMFrontChase`、`CVMFlyBy`、`CVMTrace`、`CVMExternTrace`，也会规范化一位数字。`listTemplateClasses` 列出已注册的类。`getTemplate [index]` 返回组合对象的子模板名，默认使用 `addTemplate`/`setActiveTemplate` 选中的子对象，索引无效时返回空文本。`getHeatBarType` 要求使用引擎模板，对外声明返回 int，但原版不输出值。 |
| 查询与检查 | 包括 `physics.listProperties`、`CollisionManager.getNameOfObjectInFocus`、`identityRotateObjectInFocus`、`buildDebugCollisionMeshes`、`Object.setAsSkyLight`（只用于光源）、`Object.getLightSourceMask`、`Object.addAbsolutePoint`（只用于区域模板，不带参数，追加取负后的绝对 x/z 坐标，存在 `DirectionArrow` 时创建标记）、`Player.listPlayerClasses` 和 `Terrain.refreshTerrainSampling`。`Editor.getActiveObjectTemplate` 和 `Editor.getActiveObject` 返回借用的名称或指针代理。 |

《特种部队》的滑索模板还提供 `ObjectTemplate.MaxZiplineLength`、`EntryRadius`、
`collisionStartRadius`、`heightOffset` 和 `distanceCannotEnter`。
滑索绳模板提供 `ropeScaleFactor`。抓钩绳模板提供 `MaxRopeLength` 和整数属性 `NumberOfLinks`。
这些共享属性用于现有的放置、进入、绳节缩放与绳索初始化流程。
游戏内容中使用的 `setMaxZiplineLength`、`setEntryRadius`、`setMaxRopeLength`
和 `setNumberOfLinks` 写法沿用控制台现有的 `set` 别名。
`ObjectTemplate.shakeFactor` 写入玩家控制模板的值，由 `PlayerControlObject::getShakeFactor` 读取。
这些属性的访问级别为 2，类别为 15。
`ZiplineTemplate::setZiplineSoldierHeight` 在更新自身成员前，
会先更新共享的 Vars 句柄 `zipline-soldier-height`，让已在滑索上的玩家也能使用新高度。

玩家控制模板将 `ObjectTemplate.seatPosition` 和 `seatRotation` 作为 Vec3 属性提供
（访问级别 2，类别 15）。写入旋转时保留平移分量。
读取旋转时沿用原版首次调用建立的缓存，切换模板后也会保留。
同一类别还提供 `listenerObstruction`、`groundContactVolume` 和 `damagedAmbientSoundLimit`。
三个属性写入时都限制在 0..1。PE 将 NaN 映射为零，ELF 保留 NaN，两者都保留零的符号。
本地乘员的环境和士兵音效会读取听者遮挡值。受损音效阈值按根对象的生命值比例选择受损环境音采样。
客户端未运行在专用服务器模式时，根载具仅在地面接触音量高于 `FLT_EPSILON` 时分配声音载体，
随后查找驱动轮。专用服务器不分配该载体。
原版 HMMWV 和 Vodnik 模板的地面接触音量均为 1，遮挡值分别为 0.45 和 0.4。
AH1Z 的遮挡值为 0.5，受损音效阈值为 0.15。

`Object.setTeam <int>` 是访问级别 2、类别 0 的静态方法。
仅当当前活动对象采用对象生成器模板时，该方法才会调用运行中生成器的 `setTeam`。
独立属性 `Object.team` 则同时初始化生成器的起始阵营和当前阵营。
`LocalPlayer.firstCommanderSelectDelay` 和 `commanderSelectDelay`
是访问级别 2、类别 0 的动态浮点属性。只有 `GSIsServer` 为真且小队管理器已发布时才可使用。
首次和后续选举的默认延迟分别为 15 和 10，写入时直接接受原始值，不限制范围。
客户端和专用服务器共用这些绑定。

`ObjectTemplate.respawnDelay` 分别由可破坏对象、动态组合对象和可破坏窗户组合对象接收。
`GameLogic` 将其值复制到生成器。动态组合对象的默认值 `-1` 表示不重生。
更新窗户状态时也会读取模板中的延迟。动态组合对象绑定的类别为 14，窗户绑定的类别为 0。

`ObjectTemplate.LightAffectionFactor` 接受精灵、网格、轨迹和不与屏幕对齐的粒子模板，
不接受发射器。它先把值传给渲染器描述符，再刷新派生状态。
该状态采用内容指定的系数。给定值为负数时使用光照管理器的默认值。
此属性的访问级别为 2，类别为 19。《特种部队》的催泪瓦斯特效设置为 `0.2`，水下特效设置为 `0`。
缺少渲染器描述符时仍可调用写入函数。读取函数则要求描述符存在，专用服务器也一样。

`Console.run` 以文本形式返回脚本打开状态（`0`/`1`），丢弃脚本输出。
粒子标志会转交渲染器描述符。近距离剔除控制有序精灵收集器按距离和存活时间淡出，
并执行透明度剔除。静态系统会启用初始模拟预热。
加法混合收集仍沿用原版的独立行为。专用服务器不会因为设置这些标志而创建渲染器描述符。
`HeightmapCluster.compileWaterMeshesIntoHeightmap` 仍未发布，
其中已并入高度图的水体对象状态更新逻辑尚待确认。

`Code/Tests/console_bindings_runtime.py` 检查注册表、实际控制台、散装文件操作、
枚举转换、模板选择器以及向带类型的描述符观察器转发数据的流程。
它无需打开窗口或启动游戏，即可检查绳索内容的别名、滑索使用者共享高度、
座位变换及其读取缓存、声音属性范围限制、载具震动值读取、各类重生延迟的独立接收对象、
生成器阵营分派、选举延迟属性的可用条件，以及四个允许设置粒子光照系数的类的写入与刷新顺序。
地面接触检查原样复制正式代码的分配末段，使用保留的空声音观察器，
覆盖前置条件和实际的声音载体构造函数，未覆盖之前的游戏世界初始化和声音输出。
该检查要求先构建启用了渲染器的 macOS 客户端。
粒子管理器构造、粒子收集、实际绘制的像素和玩家加入对局仍未测试。

客户端 `BFGameEffector` 保留了还原的延迟材质特效队列处理函数（BF2.exe `0x81FC40`）。
复制位置和两个材质 ID 并追加到队列的操作（`0x81FCF6..0x81FD25`）
暂时停在 `ai-material-effect-drain-caller` 边界，需先还原并验证每帧调用该处理函数的位置。
缺少清空队列的调用时，正式运行中的记录会在整个会话期间不断累积。
这是项目负责人要求的 `[CHOSEN, not recovered]` 取舍，即时特效分派仍然有效。
处理函数使用 AI 更新时钟，每次分派后检查时间预算。即使因预算耗尽而提前停止遍历，也会清空整个队列。
两个专用服务器版本的入队和处理函数体均为空。
在已检查的 BF2.exe 和 AIDLL.dll 中尚未确定每帧调用的位置，
常规 Bot 能否触发这条路径以及特效是否可见仍待验证。

`ServerGameLogic::uPlaying` 在客户端光照贴图渲染节点上跳过兵力值处理（`0x4E0A24`）。
专用服务器保留状态和启用条件检查，不检查是否为渲染节点。
渲染节点启动选项仍未注册。
`Code/Tests/ai_effect_queue_runtime.py` 通过带类型的材质、游戏逻辑和时钟观察器，
检查已链接的客户端和专用服务器特效执行对象，包括预算耗尽、时间恰好相等、
时钟值无序比较，以及通过测试专用友元写入的队列记录副本。
它还检查重复触发即时特效时是否分配或扩充队列，预期两者都不会发生。
该检查直接调用队列处理函数，未覆盖逐帧调度路径和声音输出。

<a id="the-openbf2-console-extension"></a>

### `openbf2` 控制台扩展

`openbf2.*` 是 OpenBF2 新增的扩展，所有原版程序都未定义该命令。
此项调整标为 `[CHOSEN, not recovered]`，见[议题 #39](https://github.com/B2BF/OpenBF2/issues/39)。
`Game/Main/OpenBF2Console.cpp` 在 `ModuleBF2::init` 中注册该扩展。

`openbf2.addModDll <file>` 在运行时加载原生模块。
若模块为导出 `initDll(IClassManager*)` 的 OpenBF2 插件，
则按 `Core/PluginDll.cpp` 的握手流程初始化。若初始化返回 false，就卸载插件。
若模块在 `DllMain` 中完成工作且未导出 `initDll`，则保持加载。
仅指定文件名时，Windows 将其解析为 `.\<file>`，Linux 将其解析为 `lib<stem>.so`。
此命令有以下限制。

- 仅专用服务器包含此命令，客户端和编辑器在编译时就会排除该命令，
  因而下载的地图无法在玩家机器上调用它。
- 拒绝由已挂载归档内的脚本分派的所有调用（`OldConsole::isDispatchingArchiveScript`），
  防止打包到地图或模组中的 `.con` 文件加载原生代码。
  允许服务器管理者通过独立的服务器 `.con` 文件、rcon、Python 或服务器控制台调用。

模块的 `DllMain` 在加载时执行，因此在 `DllMain` 中修补宿主的集成模块无需
`initDll` 即可生效。bf2hub 就是这种模块。它的 `DllMain` 会修改引擎的
`dice_py` 导入槽位（`Py_InitModule4`、`PyImport_ImportModule`），
使引擎注册 `host` 模块并导入 `bf2` 时注入 `bf2hublib` 和 `bf2.bf2hub` 两个 Python 模块。
只有在 Python 初始化**之前**加载模块才会生效。
应在 `ServerSettings.con` 或 `Init.con` 中加载，这两个脚本在
`GameServer::init` 调用 `pythonHost()->initialize()` 之前执行。
之后才运行的地图脚本已错过加载时机。

加载器本身不重定向套接字。bf2hub 对 GameSpy 和主服务器的重定向依赖安装时修补宿主导入表，
运行时加载无法复现这一步。请用 `+onlineProviderConfig` 选择服务提供方
（见[在线服务](building.md#online-services)）。

<a id="the-editor"></a>

## 编辑器

编辑器以本引擎 1.50 版的内容契约为目标。应用程序、界面、命令历史和编辑模块都是新写的代码。
编辑器与客户端共用引擎代码。在共用的编译单元里，用 `BF2_IMAGE_EDITOR` 隔离编辑器专用改动。

光照贴图生成用的是从 1.50 版 RendDX9 映像还原的渲染器共用代码，包括地形光照采样器
（`Geom/TerrainLightSampling.cpp`）、静态网格光照采样器
（`Geom/LightmapGeneration/MeshLightSampling.cpp`）及生成器（`Geom/LightmapGeneration/`）。
1.50 从不创建该生成器。只有编辑器的渲染器版本（`BF2_RENDDX9_EDITOR=1`）才会基于它公开
2006 版编辑器的 `lightmapGeneration` 控制台对象，并沿用 2006 版的绑定名称（`init`、
`traceTerrain`、各设置项及 `light.*` 命令）。这是有意选定的行为，未从 1.50 还原。
两种追踪算法均已还原。强度追踪是发行版的默认方式，颜色追踪（`enableIntensityLightmaps 0`）
则根据每盏灯光各视图所见的内容，在环境色之上写出 RGB 光照贴图。颜色追踪尚未与原版编辑器的基准文件比对。

对象追踪从网格预计算的采样网格开始。geom 0、lod 0 用 `<template path>/Meshes/<template
name>.samples`，其余用 `.samp_<geom><lod>`，包括 SMP1、SMP2 布局及不带魔数的更早布局。
原版压缩包均不含这些文件，它们由美术资源导出器写出。设有 `lightmapOverride` 的模板把采样网格
限制在 `setLightmapSizeAll` 指定的尺寸内。采样器对对象光照贴图做膨胀处理，转换为带多级渐远纹理的
DXT1（`lightmapFormat` 不为 1 时用 DXT5），写入
`<Editor_LevelSavePath>/<GSLevelDirectory><GSLoadLevel>/Lightmaps/Objects/<template>`
并加上游戏加载器要求的位置后缀。渲染器在编辑器模式之外只从关卡图集
（`Lightmaps/Objects/LightmapAtlas.tai`）读取对象光照贴图。1.50 的命令 `StaticMeshRenderer.loadAllLightMapFilesDLL
<directory> <extension>`（单个图集，名为 `LightmapAtlas`）和 `StaticMeshRenderer.loadAllLightMapFiles
<directory> <extension>`（按批次编号为 `LightmapAtlas0`、`LightmapAtlas1` 等）通过
TextureAtlasBuilder.dll 打包目录中的光照贴图，在 `Editor_LevelSavePath` 下读写。
目录参数为关卡对象光照贴图目录相对于该根目录的路径（`<GSLevelDirectory><GSLoadLevel>/Lightmaps/Objects/`），
扩展名为 `.dds`。原生版和编辑器版均绑定这两条命令，也会绑定 `GeometryTemplate.setLightmapSizeAll`
及 `Object.geometry.GenerateLightmapForThisInstance`。原版兼容版本不公开任何控制台命令。
编辑器在挂载对象压缩包时将 `bf2editor/LightmapSamples*.zip` 挂载到 `Objects`，与原版编辑器的设置相同。
对象追踪以关卡自身的对象光照贴图为起点，先将关卡图集切分还原为单张光照贴图
（`Framework/LightmapAtlas`），再使用编辑器保留在 `Editor/Lightmaps/Objects` 下的单张光照贴图。
这样重新打包的图集便能保留追踪未覆盖的每个对象。原版关卡只附带图集。
重新打包的图集放在 `Lightmaps/Objects`，追踪生成的单张光照贴图放在 `Editor/Lightmaps/Objects`。
游戏 1.50 版的 `StaticMesh.fx` 注释掉了引入光照贴图生成技法的指令，追踪时要用这些技法将静态网格绘制为遮挡物。
编辑器版与原版编辑器自身的着色器一样，在编译时启用这条引入指令（`RendDX9/Effect.cpp`），
这样地形光照贴图就会包含对象的阴影。此行为专为编辑器选定，游戏映像保持不变。

可编辑道路使用从 1.50 版 RendDX9 映像还原的渲染器共用代码（`Geom/RoadEditable.cpp`、
`Geom/RoadTemplate.cpp`、`Geom/RoadEditableRenderer.cpp`、`GeomMisc/EditorSpline.cpp`、
`GeomMisc/PerlinNoise.cpp`）。1.50 没有为它们绑定控制台命令。接口声明位于渲染器和编辑器共同包含的头文件中
（`Geom/IRoadEditable.h`、`Geom/IRoadTemplate.h`、`Geom/IRoadEditableRenderer.h`、
`GeomMisc/IEditorSpline.h`、`GeomMisc/IPerlinNoise.h`）。这些接口中的字符串在渲染器映像中使用宿主字符串类型，
在编辑器映像中使用 `std::string`。编辑器的道路模块（`App/RoadNetwork`）通过类管理器创建对象，
维护其生命周期（道路不持有对其样条、模板或噪声的引用），并基于这些对象实现原版编辑器的道路命令。
在编辑器的渲染器版本中，`RoadEditable` 丢弃缓冲区时会将其从缓冲区管理器中移除。
发行版的实现会在下次重建时再次释放已丢弃的顶点缓冲区，原版 Memory.dll 的堆容忍了这次重复释放。
此行为专为编辑器选定，游戏映像保留发行版的实现。

编辑器的 `App/` 层负责窗口、引擎宿主、编辑会话及渲染器集成。`Framework/` 提供命令历史、选择、
设置、文件读写器和版本控制接口。编辑工具位于应用程序一侧。框架检查无需启动引擎，
视口和内容测试则需要已安装的游戏以及重新构建的编辑器渲染器。

编辑器的界面使用 Dear ImGui 和 ImGuizmo。其渲染器和纹理图集 DLL 与客户端插件分开构建。
版本控制接口默认注册 `NullSourceControl`，编辑无需 Perforce。控制台绑定通过界面所用的同一会话
公开编辑操作。命令及重放行为见[编辑器控制台](editor-console.md)。

编辑器的兼容性边界是兼容原版的文件和 `.con` 语义。请将输出与原版编辑器的基准文件比对。
未完成的操作会报告失败，绝不能声称已保存或编译内容。依赖、检查和输出目录见
[编辑器构建步骤](building.md#editor)。

每次保存时，编辑器在写入任何内容前都会先制订计划（`Framework/SavePlan`）。
关卡的各部分，包括对象和设置文件、玩法图层、模板、材质、动画系统、描述、绘制的贴图、已编译的地形、
植被、道路及光照贴图，都会将待写文件及标记为已保存的步骤加入计划，此时尚不写入。
可以先预览计划（File > Save、`EditorLevel.preview`，包含各文本文件的逐行差异）。
执行计划时，先将各新文件写到其目标文件旁，将所有待替换文件复制进关卡备份目录
（`bf2editor/Backups/<mod>/<level>/<date and time>/`，附有清单），然后才替换目标文件。
如果某个文件无法替换，已替换的文件会恢复，保证保存操作不会使关卡处于只写了一半的状态。
无法保存的部分（文件来自挂载的压缩包，或版本控制拒绝写入）会报告问题并保持未保存状态，其余部分照常写入。
恢复一份备份时也可一并回退其后的所有保存（`EditorLevel.restore`），恢复本身也是一次带备份的保存。
原版编辑器逐个写入文件，不留备份。上述行为是为本编辑器选定的。

HUD 编辑器是新增功能，原版编辑器把 HUD 脚本交给单独的工具处理。除非以 `+hud 0` 启动，
编辑器会执行客户端自身的 HUD 启动流程，依次启动 HUD 各模块、向渲染器提供绘制钩子的
`HudManager` 单例和 `BF2HudManager::init`。随后渲染器自行更新并绘制 HUD。
`App/HudEditor` 通过渲染器的原版命令 `renderer.drawHud` 控制是否绘制 HUD，
在士兵模式下或面板预览 HUD 时开启绘制。预览会保持所选部分的显示变量，并执行 HUD 的控件更新。
游戏只对处于载具中的玩家执行这项更新。`Framework/HudSetup` 逐行无损保留 `HudSetupMain.con`
运行的脚本，并跨脚本跟踪 hudBuilder 的当前选择，使每行都归属于相应节点。
每次编辑都是经过撤销历史记录的行级编辑。对于构建器可安全再次执行的行，编辑器会在运行中的 HUD 上重放。
构建器命令行一旦失败就会终止进程，因此编辑器会先检查运行中的对象和该行的各个词项。
`Bf2TransformNode` 报告各节点更新后的位置，使视图的轮廓跟随游戏自身的布局。
这个钩子只编译进编辑器所用的那份文件。保存时会重写容纳脚本的菜单压缩包（`Framework/ArchiveRewrite`）。
引擎会保持压缩包打开，因此某个保存部分可以在保存计划替换目标文件之前卸载这些压缩包，随后再重新挂载。
