<a id="parachute-aim-preservation"></a>

# 开伞时保持瞄准方向

此前缺少 `ObjectTemplate.maintainCameraOnEnter` 与 `ObjectTemplate.maintainCameraOnExit` 的控制台绑定。
两个模板字段都默认为假，导致原版脚本无法启用已有的保持相机方向路径。
因此，低头开伞后，新相机停留在重置朝向，未恢复切换前的俯仰角。

原版 `Vehicles/Air/parachute/Parachute.tweak` 位于游戏的 `mods/bf2/Objects_server.zip` 中，将两个属性均设为 1。
修复在 `Code/BF2/Game/Objects/Game/ModuleWorldObjTemplGame.cpp` 中注册这两个已有的布尔属性，没有引入新相机规则或改变伞体旋转。

<a id="original-registration-evidence"></a>

## 原版注册证据

在只读 IDA 会话中直接检查以下 Battlefield 2 1.50 原版专用服务器映像。

| 映像 | 架构 | 输入文件 MD5 |
| --- | --- | --- |
| `bf2` | ELF，x86 32 位 | `aa94014ed5d4308fb86655f5c890b59f` |
| `bf2_w32ded.exe` | PE，x86 32 位 | `3ca127b1be4275196af93347714707f9` |

| 属性 | Linux ELF | Windows PE |
| --- | --- | --- |
| `maintainCameraOnExit` | ConsoleClass1084 执行器 `0x863CFB0`，活动谓词 `0x863CD30` | 注册 `0x4B85B0`，执行器 `0x4B8700` |
| `maintainCameraOnEnter` | ConsoleClass1085 执行器 `0x863D430`，活动谓词 `0x863D1B0` | 注册 `0x4B8780`，执行器 `0x4B88D0` |

二者都是可读写布尔属性。不带参数时调用读取方法并返回布尔值，带一个参数时调用设置方法，无返回值。
活动谓词要求 `getActiveTemplate(CID_PlayerControlObjectTemplate)` 成功（CID 50370）。二者均无显式范围。
ELF 的进入属性转换器 `0x863D2C0` 解析布尔值，范围谓词 `0x863D1D0` 返回假。
PE 转换器 `0x4B86A0` 和 `0x4B8870` 使用布尔提取，两个活动谓词都解析到 `0x4C67C0`。

ELF 执行器通过已有主虚函数槽位分派。
退出时的设置和读取方法位于 `+0x230/+0x234`，进入时位于 `+0x238/+0x23C`。
PE 执行器将接收者调整到模板 `+0x22C` 处的次级接口，使用退出槽位 `+0xFC/+0x100` 和进入槽位 `+0x104/+0x108`。
表 `0x7D4FE8` 将它们解析到退出方法 `0x5794C0/0x5794D0` 和进入方法 `0x5794E0/0x5794F0`，
这些方法只对主对象字段 `+0x3FC/+0x3FD` 做字节写入和读取。
正式代码使用现有带类型的方法，未使用上述原版偏移。

注册归属 ObjectTemplate，访问级别 2，类别 15。
在 ELF 中，模块静态初始化器先通过 `0x8584E8B` 执行类别初始化器（`0x8593380`，构造函数调用位于 `0x85933A2`），
再执行 `0x85852D7` 和 `0x85852ED` 处的退出及进入属性注册分支。
名称分别在 `0x858F709` 和 `0x858F5DD` 处赋值。
PE 命名空间初始化器 `0x75F690` 在注册调用 `0x75FCF5` 和 `0x75FD15` 之前设置相同元数据。
源码补丁仅对这两个属性使用类别 15，随后恢复周围的类别 9。

<a id="existing-camera-path"></a>

## 已有相机路径

`GameServer::enterVehicle` 在旧控制对象的 `onEnter` 和新座位的 `enter` 之前保存即将切出的相机朝向。
进入后检查新模板的保持相机属性，若已启用，则将朝向的中间分量恢复为相机俯仰角及士兵视线上下角。

| 操作 | Linux ELF | Windows PE |
| --- | --- | --- |
| 进入函数 | `0x80AF090` | `0x445080` |
| 保存旧相机朝向 | `0x80AF184` | `0x445125` |
| 通知旧控制对象 | `0x80AF24B` | `0x4451E2` |
| 读取进入时保持相机属性 | `0x80AF286` | `0x44520B` |
| 重建相机旋转 | `0x80AF7FB` | `0x44529C` |
| 设置当前相机旋转 | `0x80AF858` | `0x4452BD` |
| 设置士兵视线上下角 | `0x80AF889` | `0x4452DD` |

PE 的 `Parachute::enter` 位于 `0x599910`，先委托给 `PlayerControlObject::enter`，随后在保持位置的同时使伞体只保留偏航。
此行为与现有源码相符。相机俯仰角由调用方恢复。
若在伞体上保留俯仰角，就会改变原版行为。

<a id="scope-and-validation"></a>

## 范围与验证

只恢复了两个控制台绑定。默认值、虚方法、相机算法、签名、继承、对象布局及数据包格式均未改变。
已有内容现在可以选用引擎中已有的行为。未移除注册模块中任何具名边界。

`Code/Tests/parachute_aim_runtime.cpp` 执行真实控制台注册、布尔解析、ParachuteTemplate、GameServer 进入流程、
Soldier 的 `onEnter` 及 Camera 变换。范围有限的协作对象提供成功取得座位所有权的情形、
无动画实例的状态和所需的服务及工厂注册表。
夹具不涉及座位的实际物理、武器和 AI 装配。相机与原版设置相同，仍是士兵的子对象。

严格链接的 Linux GCC `-O2` 夹具通过全部 34 项检查。
进入时保留了 +60 度和 -35 度的俯仰角。禁用该设置后，+60 度按预期重置到零。
还检查了独立进出标志、布尔查询、原始访问级别和类别元数据、过多参数、
无关的活动模板及相邻绑定的类别保持不变。

仅将游戏模板模块目标文件换成保存的修复前版本，28 项检查中有 16 项失败。
两个启用保持功能的进入用例都重置到零，复现了报告的症状。
对照运行跳过了要求存在这两个属性的六项注册和元数据检查，三个进入用例均执行。
两个版本中士兵进入时都仍记录载具并清除自由落体状态。

在 Linux 下使用已配置和构建的专用服务器目录树运行以下命令。

```bash
python3 Code/Tests/parachute_aim_runtime.py \
  --engine-build ~/bf2-build --output ~/bf2-parachute-aim-test
```

输出目录必须位于引擎构建目录之外。使用 `--module-object /path/to/preserved/ModuleWorldObjTemplGame.cpp.o` 作为反例对照，
运行器不会替换引擎输出。

构建检查均通过，涵盖改动模块在客户端与专用服务器两种配置下的 MSVC x86 C++14 宽松模式语法检查、
回归检查的 MSVC x86 语法、Windows x86 专用服务器编译及 `/FORCE` 诊断链接，
以及 Windows x64/Linux x64 专用服务器严格链接。
限定范围的空白字符检查也通过。

未启动服务器或客户端会话，未执行地图加载、实际开伞、网络、着陆与退出降落伞以及关闭流程。
客户端加入后仍需复测抬头和低头开伞及退出行为。
夹具与构建成功不能证明客户端实际可玩。

保留已有的 `[RETIRE-WHEN: client-entervehicle-seams]` 标记，位置在 `GameClient::enterVehicle`。
移除它需要在实际游戏中验证开伞及在梯子上死亡。独立的服务器进入流程夹具不满足该条件。
