<a id="bundle-interface-dispatch-on-linux"></a>

# Linux 上的 Bundle 接口分派

优化构建的 Linux 专用服务器加载 `strike_at_karkand gpm_cq 32` 时可能跳转至零地址。
报告的调用栈从 `GameLogic::load` 中的对象预缓存到达 `BundleTemplate::addBundleChilds`。
出错操作在创建子对象之前，将 Bundle 成员的变换传给其声音模板。

<a id="cause-and-correction"></a>

## 原因及修正

`BundleTemplate.cpp` 在匿名命名空间内重复声明了 `ISoundObjectTemplate` 和 `IPlayerControlObject`。
真实对象通过 `queryInterface` 返回实际的次级接口基类指针。
将这些指针转换为无关的局部类指针会导致未定义行为，即便虚函数槽位恰好相同。

GCC 14.2 使用 Linux 预设的优化参数时，将这些调用去虚拟化为 `__cxa_pure_virtual`。
现有服务器静态链接 C++ 运行时，该符号仍为未定义的弱符号，因此调用地址可能解析为零。
声音调用在分派给 `SoundObjectTemplate` 之前就已失败。相邻的 `addDriverDecals` 路径有同样的问题。

修正移除这两份局部声明，改为包含现有共用声音及玩家控制接口。
虚函数声明、对象布局、引用计数、网络消息和资源格式均未改变。
保留现有查询检查、父对象遍历及调用顺序。编译优化和运行时链接方式不变。

<a id="original-evidence"></a>

## 原始证据

在 IDA 中以只读方式打开以下 BF2 1.50 原始映像，直接检查其指令、符号和接口表。

- 专用服务器 ELF32 `ia-32`，MD5 为 `aa94014ed5d4308fb86655f5c890b59f`。
- 专用服务器 PE32 `bf2_w32ded.exe`，MD5 为 `3ca127b1be4275196af93347714707f9`。

| 契约 | ELF32 | PE32 |
| --- | --- | --- |
| 设置 Bundle 子对象 | `81D8520`，声音设置函数调用在 `81D86DA` | `5EE440`，声音设置函数调用在 `5EE541` |
| 查询 IID 为 `985FD2` 的声音接口 | `83F7220`，返回 `+30` 处的次级基类 | `7065D0`，返回 `+60` 处的次级基类 |
| 声音接口设置函数 | 表 `88D6D40`，槽位 `+74`，由跳板 `83F6B70` 转到 `83F5660` | 表 `8090D8`，槽位 `+74`，实现 `705510` |
| 设置驾驶员贴花 | `81D8270`，在 `81D833F` 查询，依次在 `81D8361`、`81D8379` 调用 | `5EE260`，在 `5EE3E2` 查询，依次在 `5EE3FC`、`5EE40A` 调用 |

两份声音设置函数均忽略空矩阵，否则先将平移列转发给 `setPosition`，再将 Z 轴列转发给 `setDirection`。
设置 Bundle 时先于 `createObject` 传入成员变换，即使声音模板有意不返回运行时子对象也如此。
驾驶员贴花设置会在给定对象及其父对象中查找接口，然后依次调用 `setDriverDecalObject` 和
`addDriverDecalTransformation`。现有共用接口已表达这些契约，未添加推测的槽位。

驾驶员贴花诊断指令中还出现了原始路径 `Game/Objects/Base/BundleTemplate.cpp`。
x86 接口证据可确定方法及其顺序，不能确定原生 x86-64 的字节偏移。

<a id="validation-scope"></a>

## 验证范围

修复前的源码、优化目标文件及反汇编保存在本地 `bf2-linux-bundle-nullcall/before` 下。
第二份源码快照位于 `out/bundle-sound-dispatch-20261003`，两份的 SHA-256 均为
`e1510b00c99e5ab933135f6ee66784d1c7bc241fb9b0d3d7fb717fab06ece4a7`。
最初优化后的编译单元在两个受影响的方法中均有直接指向纯虚函数的重定位。
修正后的编译单元使用真实头文件通过了 MSVC x86 语法验证。
修正后经优化的 Linux 编译单元通过原生槽位 `+E8` 调用声音接口，通过 `+230` 和 `+240` 调用驾驶员贴花接口，
两个方法中都不再有直接指向纯虚函数的重定位。

在 `bf2-linux-bundle-nullcall/build` 下单独使用 `linux-x64` 构建 `bf2` 和 `dice_py_check_run` 均通过。
使用常规优化预设和静态 C++ 运行时严格链接。Python 检查通过了 40 个内置模块导入、
64 位 PyCObject 往返、zlib 和环回 UDP。

优化后的 Linux 专项夹具通过 **47/47 项检查**，使用真实的 `BundleTemplate` 代码及从共用接口派生的协作对象。
检查涵盖经过调整的次级基类、变换对象的身份及数值、顺序、重复使用缓存、声音模板不返回子对象、
缺少可选声音接口和驾驶员贴花注册。测试协作对象未模拟完整的引擎生命周期。

同一专项夹具在 MSVC x86 上通过 **47/47** 项检查，覆盖更广的 Windows runtime-pair 套件通过
**472/472** 项。全部使用严格链接并启用优化。换成保存的修复前编译单元运行时，
两种模式均可稳定复现经 `__cxa_pure_virtual` 中止，位置分别为 `addBundleChilds` 原第 275 行和
`addDriverDecals` 原第 334 行。夹具动态链接的 C++ 运行时提供了中止处理函数，因此该符号可以解析。

在仓库根目录运行以下命令可重复专项检查。

```bash
python3 Code/Tests/bundle_sound_dispatch_runtime.py ~/bf2-bundle-dispatch-check
```

```powershell
$env:BF2_BUILD_OUT = "$PWD\out\bundle-dispatch-check"
cmd /c Code\Tests\bundle_sound_dispatch_runtime.cmd
# The same manifest can also run the full existing Windows suite:
cmd /c Code\Tests\bundle_sound_dispatch_runtime.cmd --full-pair
Remove-Item Env:BF2_BUILD_OUT
```

运行器接受 `--mode sound` 或 `--mode decal`，也可用 `--baseline` 指向保存的完整正式编译单元。
它保留该编译单元的实现，只调整相对包含路径，不禁用虚调用优化，也不忽略链接错误。
Linux 结果位于 `bf2-bundle-sound-fixture-20261003/{before,after-final}`，
Windows 结果位于 `out/bundle-sound-dispatch-20261003`。

一次独立的 Karkand `gpm_cq 32` 服务器运行使用环回端口 **17691**、专用设置和复制的服务器内容。
GDB 回溯确认实际路径为 `BF2::init -> BF2Engine::startGame -> GameServer::startServer -> loadPath`。
约 3 秒后加载达到 100%，服务器报告进入游戏状态，随后约 45 秒维持在约 35–36 FPS，
在约第 49 秒通过控制台 `quit` 正常退出。未观察到未实现边界或崩溃。
测试后游戏端口与查询端口 `30691` 均可立即重新绑定。
运行时证据位于 `out/bundle-interface-nullcall-20261003/runtime`，
专用内容树为 `bf2-bundle-nullcall-runtime-20261003/game`。
AI、PunkBuster 和 VOIP 均关闭，使用局域网非排名模式，没有客户端接入。

使用该份服务器内容且无客户端连接时，声音设置函数断点未触发。
此次运行验证了正式地图加载和逻辑更新，修正后调用的直接覆盖来自专项回归检查和编译后的分派检查。
尚未验证客户端加入、重连、地图重载或长时间稳定性。
测试框架在进程正常退出后仍请求读取寄存器，因此 GDB 自身返回 1，服务器正常退出不受影响。

此改动未还原无关的玩家控制方法，也未改变其已有的未实现边界契约。
尤其是接口选定的返回类型、未解决的 `VehicleMod` 值及 `pco-getweapons-vector` 的移除条件，
仍以头文件记录为准。专用服务器的 NullSound 实现无需通过声音设备播放。

正式代码只改动 `Game/Objects/Base/BundleTemplate.cpp`。
配套测试让 `runtime_pair.cpp` 的两个协作对象从真实接口派生，并新增可移植专项运行器。
`runtime_pair.cmd` 和 `CMakeLists.txt` 中原有的 runtime-pair 源码清单加入真实的玩家控制接口编译单元，
使各配置均能解析默认虚函数表和 RTTI 定义。未改动原始映像或参考游戏文件。
