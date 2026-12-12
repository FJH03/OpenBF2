<a id="ragdoll-pose-at-death"></a>

# 死亡时的布娃娃姿态

反馈场景为原版客户端连接 OpenBF2 专用服务器，观察到普通步枪击杀后，
角色尸体先升起、四肢乱摆，随后才倒下。

<a id="recovered-correction"></a>

## 还原修正

`Soldier::enableRagDoll` 位于 `Code/BF2/Game/Objects/Game/SoldierAnimation.cpp`，先求出碰撞骨架的姿态，再传给 `RagDollTemplate::makeInstance`。
原版对骨架求值时使用单位父矩阵，并将局部 Y 轴平移量设为 **-1 米**。
重建实现传入的是纯单位矩阵，导致站立士兵的布娃娃初始粒子位置高出一米。

修正在现有调用之前恢复 `skeletonOffset.m[13] = -1.0f`，随后调用 `Skeleton::transform`。
`RagDoll::reset` 用该姿态初始化粒子当前和上一时刻的位置，保留继承速度对应的差值。
现有复制机制将这些粒子位置发送给原版客户端，因此服务器上偏高的姿态可能导致客户端向上修正。

此次修正还原误差，未新增布娃娃调校策略。
速度选择、死亡受力、更新顺序、类布局及网络编码保持不变。
代码差异已经确认，仍需玩家加入后复测，才能从画面上确认完整症状是否解决。

<a id="original-evidence"></a>

## 原始证据

重新检查了以下 BF2 1.50 原版 32 位专用服务器映像。

| 映像 | MD5 | 证据 |
| --- | --- | --- |
| Windows PE | `3ca127b1be4275196af93347714707f9` | `enableRagDoll` 位于 `0x5BEAE0`，矩阵基址为 `ebp-0xD8`。`0x5BEC7F` 将 `0xBF800000` 写入 `ebp-0xA4`（元素 13）。随后调用 `Skeleton::transform`（`0x5BEC93`）和 `makeInstance`（`0x5BECB4`）。 |
| Linux ELF | `aa94014ed5d4308fb86655f5c890b59f` | `enableRagDoll` 位于 `0x81B66D0`，矩阵基址为 `ebp-0x148`。`0x81B68B2` 将 `0xBF800000` 写入 `ebp-0x114`（元素 13）。随后调用 `Skeleton::transform`（`0x81B6946`）和 `makeInstance`（`0x81B6976`）。 |

两条指令都存入 IEEE-754 的 `-1.0f`。
在已检查的路径中，PE 相邻的速度选择及 `triggerDieAnimation` 受力分派与现有源码一致。
本次限定范围的源码审计未确认其他事件或网络缺陷。

<a id="validation"></a>

## 验证

共用源码 `SoldierAnimation.cpp` 同时属于专用服务器和客户端引擎清单。
MSVC x86 C++14 语法及语义检查在 `DEDICATED=1` 和 `DEDICATED=0` 下均通过。
Windows x64 专用服务器严格构建通过，Windows x86 Reconstruction 编译与 `/FORCE` 诊断链接通过。
Linux x64 专用服务器严格重建也通过。

`Code/Tests/ragdoll_transition_runtime.cpp` 及其 Python 运行器严格链接真实引擎目标文件，
调用实际的 Soldier、Skeleton、RagDollTemplate 和 RagDoll 实现。
夹具使用静态姿态，通过控制台变量禁用动画播放。
两个用例涵盖平移、偏航、静止和移动的士兵、夹具全部 13 个粒子、髋部初始位置、
速度历史、禁用物理及重复启用调用。夹具还通过 MSVC x86 C++14 语法检查。

- 修正代码通过 **68/68 项检查**。
- 使用保留的旧版 `SoldierAnimation.cpp.o` 作为反例对照，出现 **30 项预期的位置检查失败**。
  两个髋部位置分别为 `(7,11,-11)`（应为 `(7,10,-11)`）和 `(-17,5,9)`（应为 `(-17,4,9)`）。修正后代码给出了预期位置。
- 两个版本均通过全部 26 项继承速度检查和两项重复调用检查。
  修正对当前位置及历史位置施加相同位移。

使用已有的 Linux 专用服务器严格构建运行以下命令。

```sh
python3 Code/Tests/ragdoll_transition_runtime.py \
  --engine-build ~/bf2-linux-local --output ~/bf2-ragdoll-check
```

运行器的可选参数 `--animation-object` 可传入先前保留的目标文件做反例对照，不会改变引擎构建。
运行器不会忽略未解析符号，也不会用测试实现替换正式过渡逻辑。

本地构建日志位于 `out/ragdoll-transition-20261004/`，正反两组运行日志位于其 `fixture/` 子目录。
未启动服务器或客户端，也未执行伤害事件、物理逻辑帧、碰撞或渲染死亡动画。
此修正未移除任何未实现边界。布娃娃调试绘制及约束导出边界均不在常规死亡过渡或此次改动范围内。
