<a id="helicopter-stabilization-configuration"></a>

# 直升机稳定控制配置

玩家控制模板缺少控制台属性，原版直升机脚本因此无法启用已有的偏航和垂直输入调节器。
这项还原配置修复涉及[议题 16](https://github.com/B2BF/OpenBF2/issues/16) 和
[议题 17](https://github.com/B2BF/OpenBF2/issues/17)，尚不能证明已解决所有下沉问题
或[议题 18](https://github.com/B2BF/OpenBF2/issues/18) 中的卡顿。

`ModuleWorldObjTemplGame.cpp` 现在公开四个 `regulate*Input` 属性、四组 `regulate*` 成对增益和 `maxVertRegAngle`/`noVertRegAngle`。
这些动态属性不带参数时查询，带一个参数时设置，要求当前有活动的 `PlayerControlObjectTemplate`。
映射使用已有 `io::PlayerInputMap` 解析器，声明范围为 0–64（含端点，`PINone` 为 64）。
增益对使用 `Vec2`，角度限制使用 `float`。后六项属性无范围限制，设置时也不限幅。
现有控制台范围语义和解析保持不变。

未改动物理公式、玩家输入调节器实现、数据包、接口、类布局或默认值。
此次恢复发行版命令，没有调整升力或新增稳定控制规则。

<a id="binary-evidence"></a>

## 二进制证据

重新检查 BF2 1.50 原版专用服务器 Linux ELF32 和 Windows PE32 中的指令。
ELF 静态注册块 `0x859082A–0x85913F5` 关联了名称、类型、动态标志、零至一个参数的限制及虚函数表。
执行器调用 `getActiveTemplate(CID_PlayerControlObjectTemplate)`，直接复制下表字段。

| 属性 | ELF 控制台类 | 执行器 | 原版 ELF32 字段 |
| --- | --- | --- | --- |
| regulateYaw | 1051 | `0x8635840` | `+0x230/+0x234` |
| regulatePitch | 1052 | `0x8635D40` | `+0x238/+0x23C` |
| regulateRoll | 1053 | `0x8636240` | `+0x240/+0x244` |
| regulateYawInput | 1055 | `0x8636950` | `+0x220` |
| regulatePitchInput | 1056 | `0x8637030` | `+0x224` |
| regulateRollInput | 1057 | `0x8637710` | `+0x228` |
| regulateVerticalPos | 1059 | `0x8637BE0` | `+0x248/+0x24C` |
| regulateVerticalPosInput | 1060 | `0x86382F0` | `+0x22C` |
| maxVertRegAngle | 1062 | `0x8638750` | `+0x250` |
| noVertRegAngle | 1063 | `0x8638BB0` | `+0x254` |

垂直输入的活动状态检查位于 `0x8637DF0`，范围方法 `0x8637E10/0x8637E20` 公布下限 0 和上限 64。
`0x8638140` 仅在其布尔参数要求时限幅。`0x8638180` 处的解析器调用已有输入映射流运算符。
垂直增益解析器 `0x8637A20` 依次读取一个浮点数、一个分隔字符和另一个浮点数。

PE 独立印证了关键垂直设置。构造函数 `0x4B67D0` 将 `regulateVerticalPosInput` 注册为 `io::PlayerInputMap` 类型的动态属性，
参数个数为 0–1。执行器 `0x4B6910` 读写模板 `+0x2F4`。
`regulateVerticalPos` 的构造函数 `0x4B65B0` 使用 `Vec2`，解析器 `0x4B66A0` 读取浮点数、分隔符、浮点数，
执行器 `0x4B6750` 复制模板 `+0x310/+0x314`。这些原版偏移只记录证据。
修正访问现有带类型的成员，其原生偏移可能不同。

`PlayerControlObject::regulateInput` 在 ELF 的 `0x819B3F0` 处读取这些映射及增益。
`0x819BBDF–0x819BCE8` 处的垂直分支应用两个姿态阈值，从位置加速度中扣除重力，合并加速度和速度增益，
对修正量限幅，并在两个阈值之间逐渐衰减。保留现有源码实现。
还将发动机输入映射和直升机受力计算与 `EngineBase::handlePlayerInput`（`0x82A3090`）、`mapInputToWantedAngle`（`0x82A2FA0`）、`Engine::handleUpdate`（`0x82A0A70`）及 `updatePhysics`（`0x82A17E0`）比对。
此次审计没有发现足以改动这些公式的依据。

<a id="regression-and-production-checks"></a>

## 回归与正式路径检查

`Code/Tests/helicopter_regulation_runtime.cpp` 将完整的真实专用服务器引擎目标文件与夹具主函数链接。
轻量类管理器适配器公开真实模块工厂。测试使用真实控制台解析、模板构造、`PlayerControlObject`、`PhysicsNode`、
物理管理器及基础物理系统。没有覆盖已还原的控制器和读取方法。
只提供夹具自身的服务及受控物理状态，未启动服务器。

严格链接的 GCC 14.2 x86-64 `-O2` 夹具通过 **109 项检查**。
换入保存的修复前控制台模块目标文件，同一夹具以失败退出，共 **49 项检查失败**。
命令报告 `Unknown object or method!`，稳定控制保持禁用。基准版本缺少注册项时跳过额外元数据检查，因此检查总数不同。

在受控下落状态下（垂直速度 −0.6，加速度等于重力，机身直立，使用原版增益），
油门处于中立位置时输出**从修复前的 0 变为修复后的 0.3**。
显式按 S、W 仍分别为 −1、+1，偏航阻尼从 0 变为 −0.3。
夹具还覆盖构造时禁用调节、俯仰与滚转、饱和、上升运动、未映射控制、`PINone`、实时改变角度、
使用原版 35/55 阈值时在 30/45/60 度分别完全修正、衰减修正及禁用修正、过多参数和无关活动模板。
这些是控制器输出，未测量下沉速率。

真实模块通过专用服务器和客户端构建的 MSVC x86 语法检查、
MSVC x64 专用服务器引擎严格链接、Linux 严格 `bf2` 构建及 Python 导入检查。
共用头文件未改动。

常规 Linux `BF2::init -> BF2Engine::startGame -> GameServer` 路径加载原版 `strike_at_karkand`、`gpm_cq` 的 32 人内容，关闭 AI，没有客户端。
加载后运行 15.69 秒，正常退出后立即重新绑定测试端口 17697 和 30697（TCP 与 UDP）。
对加载的 `ahe_ah1z` 和 `usthe_uh60` 模板进行只读观察，确认如下数值。

```text
yawInput=PIYaw (0), yaw=-0.2/0.2
verticalInput=PIThrottle (3), vertical=-0.5/2
maxVertRegAngle=35, noVertRegAngle=55
```

内容配置的 35/55 度替换了构造函数默认的 10/20 度。
启动证据见 `out/issues16-20-20261003/runtime/{validation.json,gdb.log}`。夹具日志和基准哈希位于 `out/helicopter-regulation-20261003/fixture/`。
最初的诊断夹具尝试只修正了测试设置（向量聚合初始化及必需的物理管理器单例），
最终修复前后运行使用同一夹具。

没有执行联机直升机飞行、客户端预测、电视制导导弹转向、地图重载或长期稳定性测试。
缺失的设置是已证实的缺陷，修复消除了妨碍原版飞行行为的一项具体障碍。
议题 16/17 需要游戏内复测，议题 18 仍是独立的未决问题。
此改动未移除或绕过任何具名的正式代码边界。

<a id="reproduction"></a>

## 复现

使用已有的完整 Linux 专用服务器构建，需包含 `compile_commands.json`。
若要复现反例对照，请在重新构建**之前**保留旧模块目标文件，不要覆盖引擎目标文件。
运行器保留已配置的编译器参数，重新严格链接一个独立可执行文件，
并且只在已有 BF2 主目标文件的独立副本中重命名 `main`。

```bash
build="$HOME/bf2-linux-bundle-nullcall/build"
out="$HOME/bf2-helicopter-regulation-20261003"
mkdir -p "$out"
cp "$build/CMakeFiles/bf2_engine_objects.dir/Code/BF2/Game/Objects/Game/ModuleWorldObjTemplGame.cpp.o" \
   "$out/ModuleWorldObjTemplGame.before.o" # before applying/rebuilding the fix
ninja -C "$build" -t commands bf2 | tail -n 1 > "$out/link-command.txt"

# After the normal fixed engine build has completed:
python3 Code/Tests/helicopter_regulation_runtime.py --engine-build "$build" \
  --output "$out/after" --link-command "$out/link-command.txt"
python3 Code/Tests/helicopter_regulation_runtime.py --engine-build "$build" \
  --output "$out/before" --link-command "$out/link-command.txt" \
  --module-object "$out/ModuleWorldObjTemplGame.before.o" # expected exit 1
```
