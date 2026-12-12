<a id="tv-missile-stutter-investigation"></a>

# 电视制导导弹卡顿调查

报告中的配置为未修改的原版客户端连接 OpenBF2 Linux 专用服务器。
目前尚不清楚是否必须转向才会出现卡顿。此次调查尚未确定原因或游戏行为修复方案。

<a id="console-and-original-image-checks"></a>

## 控制台与原始映像检查

原版 AH1Z、Havoc 和 Z10 发射 `agm114_hellfire_tv`。
严格链接的 Linux 夹具执行真实控制台分派、组件工厂及带类型的读取方法，54/54 项检查通过。
验证了原版导引头、跟随、目标选取、相机及发动机设置，以及采用线性预测、基础优先级为 1 的 `BasicInfo`。
夹具和日志是 `out/tv-missile-audit-20261004/` 下的本地调查产物，未执行地图加载或玩家加入测试。

重新检查了以下 BF2 1.50 原版 32 位映像的指令。

- 专用服务器 PE 的 MD5 为 `3ca127b1be4275196af93347714707f9`。
- 专用服务器 ELF 的 MD5 为 `aa94014ed5d4308fb86655f5c890b59f`。

常规电视制导路径在下列边界与现有实现一致。

| 边界 | PE | ELF |
| --- | --- | --- |
| TargetDirectionEvent 服务器分派 | `0x53E920` | `0x807F090` |
| SeekClosestTargetComp 更新 | `0x5BA4F0` | `0x8294960` |
| SeekClosestTargetComp 选择 | `0x5BA1D0` | `0x82949E0` |
| GameLogic 中的唯一目标选择 | `0x466C40` | 通过导引头调用检查 |
| DefaultFollowComp 常规电视制导转向 | `0x5BAC90` | `0x8295E10` |

ELF 的网络镜像对象更新、传输、提交与回滚及确认路径（`0x8095920`、`0x8097FF0`、`0x809CAB0`、`0x8098A40`），
以及 NetworkManager 的最小大小和掩码适配器（`0x809BEF0`），在检查范围内也相符。
服务器计时器单位与 ELF 一致，先以 double 做差得到实际经过时间，再缩窄为 float 秒数。
这些比较未测量实时调度、丢包、数据包预算、客户端插值或报告中的镜头卡顿。

本报告路径之外仍有两处差异。
重建客户端的目标事件发送条件检查投射物模板名称，原版检查可联网对象信息。
存在父对象时的热寻的击杀距离分支对目标自身采样，原版对父对象采样。
二者均无法解释原版客户端使用原版电视制导转向时的现象，本次未作改动。

<a id="optional-server-trace"></a>

## 可选的服务器跟踪

`TVMissileTrace.h` 及 `LPTargetComp.cpp`、`GenericProjectileNetworkable.cpp` 和 `GhostManager.cpp` 中的钩子均为临时诊断，标记为 `[CHOSEN, not recovered]`。
不改变制导、控制台值、数据包格式、调度或对象布局。
当客户端实际加入后的跟踪查明原因且修复得到验证后，移除这些诊断（`tv-missile-stutter-diagnosed`）。

启动重建专用服务器前启用，使用其常规显式测试端口及配置。
代理运行测试时必须使用 16567 以外的空闲端口。本次调查不启动或替换所有者的服务器。

在 PowerShell 中运行以下命令。

```powershell
$env:BF2_TRACE_TV_MISSILES = '1'
$env:BF2_TV_MISSILE_TRACE_FILE = "$env:TEMP\bf2-tv-missiles.log"
# Start the rebuilt server with your usual arguments from this shell.
```

在 Linux 中运行以下命令。

```sh
export BF2_TRACE_TV_MISSILES=1
export BF2_TV_MISSILE_TRACE_FILE=/tmp/bf2-tv-missiles.log
# Start the rebuilt server with your usual arguments from this shell.
```

用原版客户端在游戏中发射数枚电视制导导弹，先直飞且不转向，再反复改变方向。
保留同一次运行的客户端视频和跟踪。正常退出服务器以刷新最后一批未满的记录。
后续会话启动前取消设置 `BF2_TRACE_TV_MISSILES` 即可停用。每个进程会缓存启用标志。

只选择原版名称 `agm114_hellfire_tv`，不区分大小写。
未显式指定路径时，日志为服务器工作目录中的 `bf2-tv-missiles.log`。
首次出现匹配记录时才创建文件，跨运行追加写入，用 `begin` 行分隔各进程输出。
每个进程最多记录 8192 行。输出使用缓冲，每 64 行刷新一次，强制终止可能丢失末尾记录。
启用后写日志和读时钟会产生诊断开销。

每行记录自第一条匹配记录以来单调时钟经过的微秒数、世界逻辑帧、对象 ID 及可联网对象 ID。
不记录玩家姓名或地址。

| 事件 | 含义 |
| --- | --- |
| `steer_dispatch` | 转向射线到达服务器上的电视制导目标组件，尚未验证和放置目标。此时间点不能代表原始数据包接收时间。 |
| `snapshot` | 当前服务器复制记录，含发射逻辑帧、姿态和脏掩码。发送前可能有多份快照，不用记录内的时间作为时钟。 |
| `encode_candidate` | 该投射物组件成功编码到流中。外层描述符或网络镜像对象写入仍可能使其回滚。 |
| `ghost_selected` | 网络镜像对象更新已提交到该连接的数据包及保存记录。不能证明 UDP 已发送、得到确认或客户端已收到。 |
| `ghost_rejected` | 网络镜像对象写入失败，将回滚。失败原因不一定是数据包预算耗尽。 |

掩码位 1 承载旋转，位 2 承载位置。
通过 `stream`、连接 ID、可联网对象 ID 和数据包逻辑帧关联候选行和选中行。
将快照运动及实际时间间隔与选中更新间隔比较后，再判断卡顿是否源于制导或网络调度。
定位数据包选中后发生的丢失仍需抓包或客户端证据。

<a id="validation-scope"></a>

## 验证范围

已完成以下验证。

- 真实控制台夹具通过 54/54 项检查，包括使用插桩后的引擎目标文件重跑。
- 三个改动的编译单元在 `DEDICATED=1` 和 `DEDICATED=0` 下都通过 MSVC x86 C++14 语法及语义检查。
- Windows x64 专用服务器严格链接通过。Windows x86 Reconstruction 编译及诊断 `/FORCE` 链接通过，
  后者无法证明严格链接成功。
- Linux x64 专用服务器严格构建及 `dice_py_check_run` 通过。
- 严格链接的 Linux 跟踪辅助夹具通过六种进程模式（20 项分组检查）。
  禁用时即使给出不可读的对象指针也不会访问，不创建输出。
  启用时检查覆盖精确名称过滤、大小写折叠、两个编译单元之间共享状态、
  正常退出刷新、时间戳单调性及严格的 8192 行上限。
- 限定范围的 `git diff --check` 通过。

日志和临时夹具位于 `out/tv-missile-audit-20261004/` 及 `out/tv-trace-20261004/`。
本次调查未启动服务器，也没有原版客户端加入。
未移除或实现任何既有正式代码边界。新增的跟踪移除标记将保留到测得原因并验证游戏修复为止。
