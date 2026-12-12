<a id="projectile-detonation-position"></a>

# 投射物引爆位置

`GenericProjectile::detonate` 将发生碰撞的投射物移到记录的接触点时，必须保留 `getAbsolutePosition()` 返回的引用。
在移动前复制位置会向引爆组件传入过时的爆炸中心。
此处修正还原误差，未新增伤害规则。

反馈涉及游戏中黑鹰直升机的侧挂机枪。原版 `Weapons/stationary/HMG_M134/HMG_M134.tweak` 位于
`D:\B2BF Launcher\Battlefield2\mods\bf2\Objects_server.zip` 内，将 `HMG_M134_Projectile` 的爆炸材质设为 40、半径设为 1.5、伤害设为 200、作用力设为 0。
修复前的专用服务器内容加载探测确认了这些值，只能证明已有绑定正确加载，未验证修复后的游戏效果。
半径较小，因此爆炸中心偏移会显著影响结果。爆炸作用力为零不会禁用伤害分支。
本次修复不更改任何内容配置。

<a id="original-instructions"></a>

## 原版指令

通过只读 IDA 工作进程直接检查两份原版 Battlefield 2 1.50 专用服务器映像，
即带符号的 32 位 Linux `bf2` ELF 和 Win32 `bf2_w32ded.exe` PE。

| 操作 | Linux ELF | Windows PE |
| --- | --- | --- |
| 引爆函数 | `0x8282E00` | `0x5B4400` |
| 取得并保留位置指针 | 调用 `0x8282F15`，保存 `0x8282F18` | 调用 `0x5B44C4`，保存到 EBX `0x5B44CF` |
| 移到记录的碰撞点 | `0x8282F6D` | `0x5B4518` |
| 通过保留的指针读取 XYZ | `0x8282FB6–0x8282FC6` | `0x5B45C4–0x5B45D7` |
| 调用引爆组件 | `0x8282FFE` | `0x5B45E7` |

读取方法返回内嵌绝对变换的平移分量。
ELF 中的 `Object::getAbsolutePosition` 位于 `0x830B440`，返回 `this + 0xB8` 的指令在 `0x830B463`。
PE 中的 `0x6DC0C0` 在 `0x6DC0F4` 执行相同操作。
`setAbsolutePosition` 的根对象分支会覆盖同一块 XYZ 存储。ELF 实现为 `0x830AFA0`，写入指令位于 `0x830AFCA–0x830AFD3`。
PE 实现为 `0x6DCB10`，写入指令位于 `0x6DCB27–0x6DCB33`。
当前带类型的 `Object` 方法在原生 x64 上保留这种别名关系。

正式改动仅将 `const Vec3` 改为 `const Vec3&`，并在 `GenericProjectile.cpp` 添加局部契约注释。
保留调用顺序、碰撞时间戳检查、激活、所有权、组件分派、隐藏及销毁。
未改变接口、布局、数据包、材质或文件格式契约。
有意避免第二次调用位置读取方法。对于存在父对象的对象，
设置方法更新相对变换后会将绝对变换缓存标脏。原版在这里保留原引用，不刷新该缓存。

<a id="regression-and-build-validation"></a>

## 回归及构建验证

`Code/Tests/projectile_detonation_position_runtime.cpp` 链接完整的真实引擎，包含正式的 `GenericProjectile.cpp` 和 `Object.cpp` 目标文件。
它构造真实投射物和模板，并通过实际 `handleCollision` 记录接触。
测试引爆组件观察按值传入的参数，对象管理器观察器检查销毁消息。
触及不应执行的抽象游戏策略回调时中止。
未用模拟函数体替换任何正式实现。

在已配置的 Linux 环境中运行以下命令。

```sh
python3 Code/Tests/projectile_detonation_position_runtime.py \
  --engine-build ~/bf2-linux-bundle-nullcall/build \
  --output ~/bf2-detonation-position-test
```

要执行反例对照，传入 `--component-object` 和保留的修复前 `GenericProjectile.cpp.o`。
运行器在单独目录中严格链接，只在原主目标文件的私有副本中重命名 `main`。

- 修正后的目标文件通过 **44/44 项检查**。
- 保存的修复前目标文件通过 **40/44** 项。两次发生位移的碰撞共出现四项预期失败。
  旧目标文件正确移动了对象，但传给组件的是 `(10,20,30)`，应为 `(10,0,30)`，另一次传入 `(-12,3,17)`，应为 `(4,-5,-6)`。
- 两个版本都通过静止碰撞及无碰撞哨兵用例。
- 独立下游诊断通过 **109/109 项检查**，使用真实的 `GameLogicExplosion::serverHandleExplosionOnObject` 和伤害队列排空流程。
  半径 1.5、伤害 200、测试材质系数为 1 时，距离 0、0.5、1、1.49 均将伤害入队，
  距离 1.5、1.51 和 10 则未入队。还覆盖从子对象到根对象的装甲及碰撞表面距离行为。
- MSVC x86 的 `DEDICATED=1` 及 `DEDICATED=0` 真实编译单元语法检查均通过。
  Windows x64 专用服务器严格链接、Linux x64 `bf2` 严格链接及 `dice_py_check_run` 均通过。

本地日志位于 `out/splash-fix-20261004/`，下游诊断位于 `out/splash-damage-20261003/`。
保存的修复前源码、目标文件及原生夹具输出位于 `bf2-projectile-detonation-20261003/`。

这些测试证明了中心参数的修正及其对现有半径计算的影响。
未执行联机机枪开火、可见性和网格选择、最终生命值或分数改变、客户端特效、网络传输或地图重载。
源码保留了存在父对象时的缓存行为，夹具未执行这一情形。
已有 `fx-explosion-diagnosed` 跟踪和 `bfcollisionhandler-iface` AI 碰撞边界保持不变。
