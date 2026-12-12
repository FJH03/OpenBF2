<a id="dropped-ammo-pickup-with-a-full-kit"></a>

# 弹药已满时拾取地面的弹药包

在原版引擎中，`IWeaponAmmoComp::canBeRefilled()` 返回 `true`。
重建版本默认返回 `false`，导致 `Soldier::calcAmmoStatus()` 不计入普通武器。
因此，满弹药的普通装备报告弹药状态为 0，本应为 15。
地面弹药包的初步补给查询由此接受该士兵，消耗弹药包。

该方法描述组件能否补给，不表示当前弹匣是否缺弹。
`ReplenishingAmmoComp` 特意将其覆盖为 `false`，必须保留此覆盖。
当前弹药充满程度单独计算，实际补给方法决定接受多少弹药。

<a id="original-instructions"></a>

## 原版指令

在只读 IDA 会话中直接检查以下 Battlefield 2 1.50 原版专用服务器映像。

| 映像 | 架构 | 输入文件 MD5 |
| --- | --- | --- |
| `bf2` | ELF，x86 32 位 | `aa94014ed5d4308fb86655f5c890b59f` |
| `bf2_w32ded.exe` | PE，x86 32 位 | `3ca127b1be4275196af93347714707f9` |

| 契约 | Linux ELF | Windows PE |
| --- | --- | --- |
| 默认可补给能力为真 | `IWeaponAmmoComp::canBeRefilled`，`0x8259060`，通过 `mov eax, 1` 返回 | `0x4921F0` 执行 `mov al, 1; ret` |
| 自动补充组件的可补给能力为假 | `ReplenishingAmmoComp::canBeRefilled`，`0x825C140`，通过 `xor eax, eax` 返回 | `0x72D320` 执行 `xor al, al; ret` |
| 枪械将判断委托给弹药组件 | `GenericFireArm::canBeRefilled`，`0x8254370`，接口槽位 `+0x9C` | `0x582700`，判空后经槽位 `+0x98` 尾调用 |
| 士兵弹药量表排除不可补给的武器 | `Soldier::calcAmmoStatus`，`0x81AF7C0`，在 `0x81AF81D–0x81AF822` 处排除 | `0x54FD40`，在 `0x54FD8F` 调用，假值分支位于 `0x54FD94` |
| 查询拒绝已满的量表 | `GameLogic::replenishAmmo`，`0x80D7E20`，在 `0x80D7F04` 读取，在 `0x80D7F0F` 与 14 比较，有符号 `jle` 接受 | `0x467050`，在 `0x46715F` 读取，在 `0x467165` 与 15 比较，有符号 `jge` 拒绝 |
| 弹药包要求只检查不补给的查询成功 | `ReplenishDetonationComp::checkIfObjectCanTrigger`，`0x8291560`，查询调用位于 `0x82915A6` | `0x5B85A0`，查询调用位于 `0x5B85B9` |

PE 工厂 `0x5A42D0` 在组件偏移处安装 DefaultAmmoComp 接口表 `0x7D8548`，该偏移为 `+0x10`。
表项 `+0x98` 指向返回真的实现。AmmoComp 和接口基类表均使用该实现。
ReplenishingAmmoComp 构造函数 `0x5A4E50` 则安装表 `0x7D88C0`，相应条目指向返回假的实现。
尽管 PE 的叶函数经过合并，检查这些表和调用方仍能区分两种能力。

`Soldier::calcAmmoStatus()` 在没有计入任何符合条件的弹匣容量时返回零，否则返回向下取整并限制在 0–15 的弹匣比例。
服务器在 `Soldier::handleUpdate` 期间更新缓存量表（PE 调用 `0x5533A0`，存储 `0x5533A5`）。
弹药包谓词先检查常规触发条件，再调用 `doReplenish(candidate, true)`。返回假时直接退出，不保留候选对象或触发逻辑帧。
弹药分支将查询标志转发给游戏逻辑（PE `0x5B8395`），在该处拒绝已满的量表。

<a id="change-and-compatibility"></a>

## 改动与兼容性

修复在 `Code/BF2/Game/Objects/Weapons/AmmoComponents/AmmoComp.cpp` 中恢复默认布尔结果，并修正接口注释。
保留自动补充组件的覆盖、已有量表计算、查询阈值、实际补给行为和拾取顺序。
此处还原原版行为，未引入新的拾取策略。

签名、继承、虚函数顺序、对象布局、序列化字段、数据包位宽及内容格式均不变。
未实现或移除任何待解决边界。`AmmoComp::m_byte20` 和 `m_lastFireTick` 的字段语义及 `ReplenishingAmmoComp::m_unusedValues` 的元素类型仍未明确，不在此次改动范围。

<a id="validation-status"></a>

## 验证状态

`Code/Tests/ammo_pickup_runtime.cpp` 中的专项夹具链接真实专用服务器引擎目标文件，运行弹药组件、枪械、Soldier 量表、
GameLogic 查询与补给及补给触发器的实现。
测试协作对象只提供空动画骨架与无遮挡的碰撞射线。
通过 `setAmmoStatus` 直接写入计算所得量表，不运行移动或动画更新。

严格链接的 Linux GCC `-O2` 夹具通过全部 29 项检查。
只换入保留的修复前弹药组件目标文件时，完成 29 项检查，其中 13 项按预期失败，
包括弹药已满却错误通过弹药包查询和触发。
用例覆盖弹药已满、少一个备用弹匣、补给后拒绝、当前弹匣为空、当前弹匣部分消耗、
支援工具、无限弹药及没有弹药组件的武器。仅查询时弹药不变。
部分消耗弹匣的情形保留原版按弹匣数计算的量表，未引入逐发判断拾取的策略。

在 Linux 下使用已配置并构建的专用服务器目录树运行夹具。

```bash
python3 Code/Tests/ammo_pickup_runtime.py \
  --engine-build ~/bf2-build --output ~/bf2-ammo-pickup-test
```

输出目录必须位于引擎构建目录以外。可选参数 `--component-object /path/to/preserved/AmmoComp.cpp.o`
用于选择反例对照，无需替换任何引擎输出。

以下构建验证均通过。

- 完整 MSVC x86 `Code/Tests/syntaxcheck.cmd` 检查（`ALL OK`）。
- MSVC x86、C++14 宽松模式下的客户端（`DEDICATED=0`）弹药组件和专用服务器回归夹具（`DEDICATED=1`）语法检查。
- Windows x86 `bf2_w32ded` 构建及诊断 `/FORCE` 链接。
- Windows x64 `bf2_w64ded` 和 Linux x64 `bf2` 严格链接，Linux `dice_py_check` 已是最新版本且成功。
- 限定范围的空白字符检查。

此次验证未启动服务器，未执行地图加载、原版客户端会话、弹药包邻近扫描、引爆或移除、计分及生命周期关闭。
游戏内复测应确认满弹药玩家经过后，弹药包仍可供第二名缺弹玩家使用。
仅编译和夹具通过不足以证明实际游戏效果。
