<a id="spawn-point-soldier-occupancy-dispatch"></a>

# 出生点检查士兵占用状态时的调用分派

`SpawnPoint::getActive` 将出生点设为可用之前会检查附近对象。
其 `CID_SoldierTemplate` 分支误将对象转换为 `PlayerControlObject`。
`Soldier` 和 `PlayerControlObject` 是 `Bundle` 的两个不同子类，
即使都实现 `IPlayerControlObject` 接口，具体类的主虚函数表也不能互换。

在原生 Linux 构建中，错误调用使用主表槽位 `+0x310`，实际指向 `Soldier::enter`。
该调用本应不带参数，结果这个方法收到了无效的玩家参数。
这与报告的加入游戏时更新出生组状态掩码、在 `Soldier::enter` 中崩溃的现象吻合。
正确的士兵读取方法位于原生主表槽位 `+0x300`。

修复引入 `Game/Soldier.h`，在已有士兵类 ID 检查之后使用 `static_cast<Soldier*>(hit)`。
保留直接虚调用分派、占用者判空检查和玩家存活检查。
有存活玩家占用的士兵会阻挡出生点，已死亡或无人占用的士兵不会阻挡。
未增加接口查询或额外检查，未改动布局、协议或资源格式。

受影响的调用链为
`GameServer::updateStateMasks -> NetworkManager::updateStateMasks ->
SpawnGroup::updateStateMask -> SpawnGroup::getActive -> SpawnPoint::getActive`。
加入游戏时即使玩家没有点击出生按钮，也可能执行此路径。
其他选择出生点的调用方使用同一个已修正的方法。

<a id="original-evidence"></a>

## 原始证据

在 IDA 中以只读方式打开以下 BF2 1.50 原始映像。

- 专用服务器 ELF32 `ia-32`，MD5 为 `aa94014ed5d4308fb86655f5c890b59f`。
- 专用服务器 PE32 `bf2_w32ded.exe`，MD5 为 `3ca127b1be4275196af93347714707f9`。

ELF 的 `SpawnPoint::getActive` 位于 `0x8115D20`。`0x8115F30` 处的士兵类 ID 比较
选中 `0x8115F66` 处直接通过主表 `+0x180` 发出的调用。
若结果非空，随后在 `0x8115F77` 通过 `IPlayer::getIsAlive` 检查。
中间没有调用 `queryInterface`。反编译器推断的 `PlayerControlObject` 接收者类型不能证明接收者的类。
类 ID 判断和士兵虚函数表共同确定调用目标。

ELF 士兵主表的地址点为 `0x889FBC8`，其中 `+0x180` 映射到
`0x81B1950` 的 `Soldier::getOccupingPlayer`，`+0x188` 映射到 `Soldier::enter`。
读取方法返回 `this+0x150` 处弱引用控制块的目标，若无控制块则返回空指针。
`0x88A0140` 处的 RTTI 确认士兵有四个基类，分别为 `Bundle`、`IPlayerControlObject`、
`IItemContainerObject` 和 `ISoldier`。

PE 的分派方式不同。士兵的玩家控制接口表位于 `0x7CC590`，安装在 `this+0x154`，
其接口槽位 `+0x10` 映射到 `0x554C30` 的读取方法。
该实现读取 `interface_this+0x14` 处的弱引用控制块，返回目标或空指针。
这里涉及不同的主表和次级表，不能将 ELF 主表偏移套用到 PE 接收者上。

PE 中 `0x5812D0` 的 `SpawnPoint::getActive` 证实了调用方行为。
`0x581556` 处检查士兵类之后，从 `hit+0x154` 加载次级虚表指针，将接收者调整至该基类，
并在 `0x58156A` 处调用接口 `+0x10`。若占用者非空，在 `0x581575` 通过玩家的存活读取方法检查。
这条路径没有接口查询。

这些原版 x86 偏移记录了已还原的契约。源码使用实际 C++ 类型，让编译器选择原生平台上的槽位。

<a id="validation"></a>

## 验证

`SpawnPoint.cpp` 在 `DEDICATED=1` 和 `DEDICATED=0` 下均通过 MSVC x86 真实头文件语法检查，
使用 C++14、宽松模式并强制包含 `Core/BuildConfig.h`。

`bf2` 和 `dice_py_check_run` 的 `linux-x64` 增量优化构建与严格链接均通过。
原生函数的前后反汇编差异仅在占用检查调用的位移，`+0x310` 改为 `+0x300`。
原生士兵虚函数表重定位确认两者分别指向 `enter` 和 `getOccupingPlayer`。
证据及 `validation.json` 位于 `bf2-linux-bundle-nullcall/spawn-occupancy`。

专项夹具 `Code/Tests/spawnpoint_soldier_dispatch_runtime` 在 GCC x86-64 和 MSVC x86 上
均以优化和严格链接通过 **33/33 项检查**。
它按原样复制当前 `getActive` 及士兵读取方法的函数体到测试编译单元，用真实引擎类声明编译。
测试专用构造函数建立 C++ 对象生命周期而无需注册到引擎。
带类型的协作对象提供网格和占用者，调用未用方法会中止。
这些是组件测试，未验证正式士兵出生或会话流程。

用例覆盖存活占用者、死亡占用者、缺失弱引用控制块、弱引用目标过期、排除同根对象和散布时绕过检查。
保存的修复前实现没有调用占用读取方法，在测试的 `Soldier::enter` 观察器中中止，
从而在不依赖服务器无效玩家指针的情况下复现错误分派。

在仓库根目录使用未用过的输出目录运行以下命令即可复现。

```bash
python3 Code/Tests/spawnpoint_soldier_dispatch_runtime.py ~/bf2-spawn-occupancy-check
```

```powershell
$env:BF2_BUILD_OUT = "$PWD\out\spawn-occupancy-check"
cmd /c Code\Tests\spawnpoint_soldier_dispatch_runtime.cmd
Remove-Item Env:BF2_BUILD_OUT
```

运行器接受 `--baseline <saved-SpawnPoint.cpp>`，用于预期失败的对比。
Linux 结果位于 `bf2-spawnpoint-soldier-fixture-20261003/{before,after-final}`，
Windows 结果位于 `out/spawnpoint-soldier-dispatch-20261003/windows-after`。

重建的正式服务器通过 `BF2::init -> BF2Engine::startGame -> GameServer::startServer -> loadPath`
加载 `strike_at_karkand gpm_cq 32`。约 3.4 秒时加载达到 100%，随后以约 35–36 FPS 运行 25 秒，
在第 29 秒后通过控制台 `quit` 正常退出。独立运行使用复制的内容、局域网非排名设置，禁用 AI、PunkBuster 和 VOIP。
游戏端口 **17691** 和查询端口 **30691** 在启动前均空闲，关闭后立即可重新绑定。
日志及清理验证见 `out/spawnpoint-soldier-dispatch-20261003/runtime`。

该次没有客户端加入，`getActive` 断点未触发。修正的占用分支由回归夹具和编译后的分派检查覆盖。
此改动尚未验证实际加入、出生、重连和地图重载。

修复前的正式编译单元保存在本地 `out/spawnpoint-soldier-dispatch-20261003/SpawnPoint.before.cpp`，
SHA-256 为 `61cdaae5d5b8ab784629a3a611381da09e3811cf32e679c74315e81043be56f6`。
对应的 Linux 优化目标文件保存在 `bf2-linux-bundle-nullcall/spawn-occupancy/SpawnPoint.before.o`。

仅 `Code/BF2/Game/Objects/SpawnPoint.cpp` 改变正式行为。
配套改动新增专项 `.cpp`、`.h`、`.py`、`.cmd` 测试文件及本文证据记录，无需更改源码清单。
出生选择中已有的未实现边界注解和 `getObjectToEnter` 中已记录的发行版接口与对象不匹配问题不在此次修正范围。
未改动无关边界、接口声明或原始映像。
