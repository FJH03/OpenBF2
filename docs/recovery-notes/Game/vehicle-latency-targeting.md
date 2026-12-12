<a id="vehicle-input-and-guided-target-audit"></a>

# 载具输入与制导目标审计

报告的配置为原版客户端连接重建的 Linux x86-64 专用服务器。
问题包括瞄向载具时存在延迟、直升机和电视制导导弹控制不流畅，以及尚不确定的喷气机导弹选取目标差异。
瞄准问题随后缩小到喷气机的机载机枪。快速转向载具并开火后，伤害似乎延迟出现，喷气机本身飞行正常。
这些症状不足以证明存在共同原因。

<a id="latency-compensation"></a>

## 延迟补偿

报告涉及的七个变量均已按原版默认值注册。

| `phy-latencyComp-` 后的变量名后缀 | 默认值 |
| --- | --- |
| `default` | 0.05 秒 |
| `max` | 0.3 秒 |
| `maxRenderAheadTime` | 0.033333335 秒 |
| `pingFactor` | 0.5 |
| `useClientWindow` | 1 |
| `useInput` | 1 |
| `useRenderAhead` | 0 |

`debug` 默认值为 -1，初始启用标志为真。远程玩家的补偿量为一半的 ping 值加上该客户端发来的插值延迟，
上限为 0.3 秒。设置 `useClientWindow=1` 时不会额外计入默认的 0.05 秒。
输入采样和提前渲染设置适用于本地玩家，连接的原版客户端在玩家动作块内提供其插值和输入延迟。

重新检查原版 ELF32 在 `835C6B0` 处的初始化器以及 `LatencyCompensation::getLatency`（`835C5B0`）后，确认了上述默认值和计算方式。
专用服务器 PE32 在 `69E680` 处的实现一致，本地辅助函数位于 `69E610`，转换辅助函数位于 `69E5D0`。
部分地址在 PE 数据库中的名称已过时，调查沿变量引用和指令进行。

当前服务器已完成外围集成。`Object::init` 给可移动且联网的根对象分配历史记录，
`PhysicsNodeManager::postFrameUpdate` 负责记录，投射物碰撞路径查询补偿后的变换。
载具读取器使用原版的 16 样本环形缓冲区及 30 Hz 间隔（ELF `83610E0`）。
此次审计没有提供更改默认延迟参数或认定补偿机制整体缺失的依据。

一次 Linux 正式路径运行在加载原版 Karkand 内容后确认了表中各值、`debug=-1` 和 enabled=true。
一个物理节点分配了两个历史数组，并在同一环形缓冲区将索引从 0 推进至 7。
该空服检查没有观察到已连接玩家的补偿量或投射物碰撞。

重新检查 ELF 输入和控制状态也未发现输入索引转发被改变。
`PlayerActionManager::processReceivedPacket`（`809DA20`）解码连续索引，`processRcvdPlayerActions`（`809D980`）将较新的动作入队，`GameServer::simulatePlayerUpdate`（`80B4E40`）消耗或重放动作。
`GhostManager::updatePlayerControlObject`（`8096210`）取得已确认的动作索引，`writeControlObjectState`（`80963E0`）单独发送该索引，
与 `transmit`（`8097FF0`）写入的世界逻辑帧分开。
这些检查只能确定已检查的代码路径，无法证明真实客户端流量下的时序。

针对机载机枪的反馈，重新检查 ELF 中 `FireComp::getProjectileOrigin`（`82647B0`）、`launchProjectile`（`8263220`）和 `SingleFireComp::fire`（`826C400`）的指令，
与当前发射变换选择及配置延迟分支一致。常规挂载分支读取游戏中枪械的当前绝对变换，
发射时采样起点，应用初速度并加上根对象的物理速度。
检查的点碰撞例程（`8363DD0`）请求目标历史变换时，也使用投射物所有者的延迟。
此次检查未发现改动这些路径的依据。

<a id="confirmed-guided-target-defect"></a>

## 已确认的制导目标缺陷

`LPTargetComp.cpp` 在三处访问中仍使用写死的 32 位字段偏移。
回退分支也将这些偏移套用到原生 x64 对象上，尽管其指针和容器布局不同。

| 访问项 | 原版 ELF32 | 原版 PE32 | 当前 GCC x64 |
| --- | --- | --- | --- |
| 目标模板类型 | `+17C` | `+22C` | `+29C` |
| 目标模板生命周期 | `+180` | `+230` | `+2A0` |
| 目标所有者或玩家 ID | `+14C` | `+164` | `+264` |

原生版本错误地将动画 UV 索引读作目标类型，导致唯一目标可能走联网创建分支。
读取生命周期时读到的是 UV 标志或填充字节。写入所有者时写进了无关的对象填充区，
目标实际的玩家 ID 仍保持原值。这些问题影响线导、电视制导和激光制导的目标设置。
停用激光时也读取生命周期，电视制导和线导系统原本就会绕过该分支。

修正移除了三个按原始偏移访问的辅助函数，仅授予必要的友元访问权限，
通过 `TargetObjectTemplate` 为 `LPTargetComp` 读取现有模板字段，并调用已有的 `TargetObject::setTargetPlayerId`。
未新增虚方法，未更改对象布局或传输格式。

在 IDA 中以只读方式打开两份 BF2 1.50 原版专用服务器映像，确认均为 x86/32 位。

- ELF `ia-32`，MD5 为 `aa94014ed5d4308fb86655f5c890b59f`。
- PE `bf2_w32ded.exe`，MD5 为 `3ca127b1be4275196af93347714707f9`。

| 原版行为 | ELF32 证据 | PE32 证据 |
| --- | --- | --- |
| 类型 3 创建并初始化本地目标，其他类型使用 `createObjectOnAllClients` | `initComponent` `8273170`，比较 `82731DC`，本地分支 `827335D`，网络调用 `8273249` | `initComponent` `5AC100`，比较 `5AC157` |
| 先激活，再取得武器所属玩家并存储该玩家的 ID | `enableTargetObject` `8273600`，激活 `8273634`，玩家和 ID 调用 `8273641/827364C`，存储 `827364F` | `enableTargetObject` `5AC4B0`，激活 `5AC4C8`，存储 `5AC4E2` |
| 跳过目标系统 3/4 和缺失的目标，其余用模板生命周期投递消息 30 | `fireStop` `82736B0`，生命周期 `82736E1`，投递 `8273707` | `fireStop` `5AC520`，生命周期 `5AC548`，投递 `5AC56F` |

改动保留了这些判断条件、调用顺序及分支行为。此次修正的是重建代码中的访问方式，未有意调整游戏策略。

<a id="validation-and-remaining-scope"></a>

## 验证及剩余范围

改动文件为 `LPTargetComp.cpp`、`TargetObjectTemplate.h`、`Code/Tests/lp_target_native_runtime.cpp`/`.py` 夹具及本文。

专项夹具使用 GCC 14.2 `-O2`，严格链接完整的专用服务器引擎目标文件集。
仅在主目标文件的独立副本中重命名了入口点。实际执行真实目标、组件、模板的函数体，
由带类型的测试观察器提供模板查找、网络创建和消息收集。
一旦执行到不应触及的抽象游戏策略方法就中止。此检查不启动服务器，也不执行网络传输。

修正后的组件通过全部 19 项检查。只替换成保存的修复前目标文件就出现 8 项失败，
涉及本地与网络创建错误、本地初始化错误、所有者未赋值以及激光生命周期错误。
测试也保留了电视制导和线导绕过生命周期的行为、目标缺失行为、原始网络创建参数及未变的对象变换。

使用 Ninja 在 Linux 上严格构建并导出编译命令后，执行下列命令。

```sh
python3 Code/Tests/lp_target_native_runtime.py \
    --engine-build "$HOME/bf2-linux-build" \
    --output "$HOME/bf2-lp-target-check"
```

`--component-object` 接受保留的修复前 `LPTargetComp.cpp.o`，用作预期失败的对照。
请将其输出与修复后运行的输出分开。

已完成以下构建检查。

- 完整 MSVC x86 语法检查结果为 `ALL OK`。
- 独立 MSVC x86 全编译单元 `bf2_recovered` 归档通过。首次并行构建即使用了 `/FS`，
  仍发生 MSVC PDB 写入失败，串行重试后完成。此项只覆盖编译及归档，未链接 x86 可执行文件。
- 独立 MSVC x64 `bf2_w64ded` 严格链接通过。
- MSVC x86 `DEDICATED=0` 下 `LPTargetComp.cpp` 的真实头文件语法检查通过。
- Linux x64 `bf2` 严格链接和 `dice_py_check_run` 通过。
  Python 检查覆盖 40 个内置项、64 位指针往返、zlib 和环回 UDP。

正式运行使用复制的原版内容，采用常规 `BF2::init -> BF2Engine::startGame -> GameServer::startServer/loadPath` 路径、
`strike_at_karkand gpm_cq 32` 和环回游戏端口及查询端口 17695/30695。
AI、互联网、PunkBuster、VOIP 及自动录制均关闭。加载在 3.34 秒时完成，随后观察 15.17 秒。
服务器正常退出，进程于 19.15 秒时成功结束。两个测试端口均可立即重新绑定 UDP 和 TCP。
两次原版类型 3 目标初始化均返回有所有者的非空目标。没有客户端加入。

本地基准文件、日志及复现命令位于 `out/latency-vehicle-20261003` 下，含 `fixture` 和 `runtime` 子目录。
Linux 二进制文件 SHA-256 为 `2b213ddf6aa54075277a632fe502281ac33b6e780b394a7a9e494e2e07fafb80`。

尚无原版客户端实际联网会话可以确认此次修正是否影响报告中的瞄准、直升机或电视制导导弹症状。
喷气机导弹问题仍未确认，未改动任何导引头行为。
下次复现需同时记录所选远程玩家最新收到的输入索引、排队中及当前索引、队列深度、
开火方向及碰撞目标补偿量，以区分输入积压和后续开火或碰撞偏差。
与原版服务器做受控比较时须保持喷气机、目标运动、距离、ping 及负载相同。

原有的 `TargetObject::addToNametagManager` 和 `removeFromNametagManager` 未实现边界声明保持不变，原版 ELF 偏移 `+150` 处尚未明确的目标字也保持不变。
`ClientConnection` 中的本地客户端自动 ping 调整边界同样没有改变。
报告所述原版客户端作为远程玩家连接专用服务器的配置不会执行该路径。
