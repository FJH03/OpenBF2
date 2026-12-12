<a id="retail-probe-a-movie-clip-as-an-objects-prototype-boot-camp-list"></a>

# 原版探测记录：用影片剪辑作为对象原型（Boot Camp 检查表）

本探测针对 gameswf S3 桥接层（game-frontier 的 C2 组）。在探测开始时，如果原型链中出现影片剪辑而非常规对象，以下三条路径就会中止。

- `gameswf_action.cpp:2105` 对应 `as_object::get_property`，原版 SwiffPlayer.dll 地址为 0x10099EB0。
- `gameswf_action.cpp:2134` 对应 `as_object::set_property`，原版地址为 0x10099D80。
- `gameswf_impl.cpp:5308` 对应 `on_event_load` 期间的 `sprite_instance::bind_class_prototype`，原版地址为
  0x10081870 / 0x10081A12 / 0x10081A7E。

指令显示了以下布局。

- 原版 character 通过位于 +8 的次级基类提供脚本对象接口。
- 遍历访问器时，相对于该接口读取 +0x28（访问器哈希表）和 +0x1C（继承链接），加载类时读取 +0x20（构造函数）。
- 对影片剪辑而言，这些偏移落在其他成员上，即内嵌 arguments 数组的成员哈希表和链表链接。

仅靠静态分析无法分辨结果是否为无效数据。本探测用于实测其行为。

<a id="content-one-self-authored-swf-no-game-assets"></a>

## 探测内容为自行编写的 SWF，不含游戏资源

使用 SWF 版本 7（与 BF2 菜单一样采用 AS2 语义），分辨率 640×480，两帧，白色背景。
在主时间轴上放置 60×60 的实心方块（DefineShape），作为名为 `ok1` 到 `ok9` 的精灵，每个都有相应的 `bad1` 到 `bad9`。

- `ok` 方块为绿色，`bad` 方块为红色。
- 测试 1 至 5 位于上排，测试 6 至 9 在第二排，每对方块中 ok 在上，bad 在下。
- 18 个方块初始均为 `_visible = false`。

第二帧脚本执行到末尾时，第二排右侧名为 `done` 的蓝色方块会显示出来。
如果游戏还在运行却一直看不到蓝色方块，说明脚本停在某项测试中。

下面用 ActionScript 表示两个 DoAction。第一帧负责准备和挂接。第二帧检查挂接的剪辑加载后产生的结果（类绑定和构造函数），然后停止。
`tools/swf/proto_probe.py` 仅用 Python 即可确定性地生成下列内容，包括 `probe_all.swf` 和每项测试各自的 SWF（`swf`）、
探测用 `Menu_client.zip`（`menuzip`）或完整的 `protoprobe` 模组副本（`mod`）。源目录 `mods/bf2` 仅读取。

读取器、写入器和构造函数内部的所有写操作都显式指向 `_root`。函数声明不捕获环境（SwiffPlayer.dll 0x10094AEA / 0x100952C9），
所以函数体内未限定的名称在*调用方*环境中解析。由 `on_event_load` 执行构造函数时，调用方环境是挂接的剪辑，和 `_root` 不同。

```actionscript
// ---- frame 1 ----
// Test 1: ordinary member read through a movie-clip prototype.
var mc = _root.createEmptyMovieClip("protoClip", 100);
mc.plain = 42;
var o1 = new Object();
o1.__proto__ = mc;
var r1 = o1.plain;
if (r1 == 42) _root.ok1._visible = true; else _root.bad1._visible = true;

// Test 2: getter through a movie-clip prototype (as_object::get_property, 0x10099EB0).
var getCalls = 0;
mc.addProperty("g", function () { _root.getCalls++; return 7; }, null);
var o2 = new Object();
o2.__proto__ = mc;
var r2 = o2.g;
if (r2 == 7) _root.ok2._visible = true; else _root.bad2._visible = true;   // the getter's value proves it ran

// Test 3: setter through a movie-clip prototype (as_object::set_property, 0x10099D80).
var setValue = 0;
mc.addProperty("s", function () { return _root.setValue; }, function (v) { _root.setValue = v; });
var o3 = new Object();
o3.__proto__ = mc;
o3.s = 5;
if (setValue == 5) _root.ok3._visible = true; else _root.bad3._visible = true;   // the setter ran

// Test 4 (setup): class prototype that is a movie clip (bind_class_prototype, 0x10081870).
// The library sprite "probeSymbol" (an exported empty sprite) is registered with a class
// whose prototype is the clip. The attached clip's load reads the prototype's constructor field.
var ctorCalls = 0;
function ProbeClass() { _root.ctorCalls++; }
ProbeClass.prototype = mc;
Object.registerClass("probeSymbol", ProbeClass);
var inst = _root.attachMovie("probeSymbol", "probeInstance", 200);

// Test 5: addProperty on a movie clip itself, read directly (no prototype involved).
var c5 = _root.createEmptyMovieClip("directClip", 101);
var calls5 = 0;
c5.addProperty("d", function () { _root.calls5++; return 9; }, null);
var r5 = c5.d;
if (r5 == 9) _root.ok5._visible = true; else _root.bad5._visible = true;

// Test 6 (splits test 3's red): does the assigned value read back from the object?
var set6 = 0;
mc.addProperty("s6", function () { return _root.set6; }, function (v) { _root.set6 = v; });
var o6 = new Object();
o6.__proto__ = mc;
o6.s6 = 5;
if (o6.s6 == 5) _root.ok6._visible = true; else _root.bad6._visible = true;

// Tests 7 and 8 (split test 4's red): a class whose prototype is the clip, registered and attached.
var ctor7 = 0;
function ProbeClass7() { _root.ctor7++; }
ProbeClass7.prototype = mc;
Object.registerClass("probeSymbol", ProbeClass7);
var inst7 = _root.attachMovie("probeSymbol", "probeInstance7", 210);
if (inst7 != undefined) _root.ok7._visible = true; else _root.bad7._visible = true;   // 7: created

// Test 9 (setup; control for 4/7/8): the same attach with an ordinary class on a second exported sprite.
var ctor9 = 0;
function ProbeClass9() { _root.ctor9++; }
ProbeClass9.prototype = new Object();          // where test 4 assigns the clip
Object.registerClass("probeSymbol9", ProbeClass9);
var inst9 = _root.attachMovie("probeSymbol9", "probeInstance9", 220);

// ---- frame 2 ----
if (inst != undefined && ctorCalls == 1) _root.ok4._visible = true; else _root.bad4._visible = true;
if (inst7.plain == 42) _root.ok8._visible = true; else _root.bad8._visible = true;   // 8: clip member visible
if (inst9 != undefined && ctor9 == 1) _root.ok9._visible = true; else _root.bad9._visible = true;
_root.done._visible = true;
stop();
```

元件库需导出两个空精灵，分别为 `probeSymbol`（测试 4、7、8）和 `probeSymbol9`（测试 9）。

每项测试都有单独的 SWF（`probe1.swf` 到 `probe9.swf`）。请逐一单独运行，以免一项崩溃遮蔽其余结果。

<a id="loading-it-in-retail-a-retail-copy-never-the-owners-install"></a>

## 在原版副本中加载（禁止使用所有者的安装目录）

1. 在 Boot Camp 虚拟机中复制原版安装目录（BF2 1.50）。
2. 将 `mods/bf2` 复制为 `mods/protoprobe`，建立模组。
3. 在 `mods/protoprobe/Menu_client.zip` 中，用探测 SWF 替换 `External/FlashMenu/mainMenu.swf`，路径和名称均保持不变。
   引擎在菜单启动时加载 `mainMenu`（SwiffHost 的 `setFlaName mainMenu`）。
4. 启动 `BF2.exe +modPath mods/protoprobe`（可加 `+fullscreen 0` 便于截图）。探测画面会出现在原菜单位置。
5. `done` 出现后截屏（gshot），或记录崩溃或退出情况。崩溃时进程会消失，记下 BF2 窗口状态和可能出现的 Windows 错误报告对话框。

<a id="revision-history-why-tests-2-5-need-a-rerun-35e8807e-and-later"></a>

## 修订历史与测试 2 至 5 需要重跑的原因（35e8807e 及之后）

首次原版运行（de8d6d50，2026-11-13，证据 `swf-proto-retail-20261113`）中，测试 1 为绿色，2 至 5 为红色，出现了 `done`，没有崩溃。
该版函数体写入未限定的名称（`getCalls++`、`setValue = v`、`ctorCalls++`、`calls5++`），因此红色结果存在歧义。

- 测试 4 的构造函数在挂接剪辑的环境中运行，`ctorCalls++` 写到了该剪辑上。即使构造函数执行过，`_root.ctorCalls` 仍为 0。
  此外，检查在第一帧就已执行，早于挂接剪辑的加载。
- 测试 2 和 5 还要求未限定名称的计数器等于 1。
- 测试 3 检查 `_root.setValue`，但写入器中未限定的 `setValue = v` 可能没有写到该处。

首轮可以确认，原版在所有测试中均未出错，包括在剪辑上调用 addProperty（测试 5）。通过剪辑原型也能找到普通成员（测试 1）。
在原生 gameswf 上用同一份初版 SWF 加对照测试 9，确认了这一测量偏差。直到写操作明确指定 `_root` 且检查移至第二帧后，测试 9 才不再显示红色。

<a id="reading-the-result"></a>

## 结果解读

每项测试会显示绿色方块、红色方块，或没有显示（到达该项前中止或崩溃）。
测试 1 至 5 在上排，6 至 9 在第二排，蓝色 `done` 在右侧。

| 测试 | 绿色（行为与普通原型相同） | 红色（执行了但值有误） | 无显示或崩溃 |
|---|---|---|---|
| 1 普通成员 | 通过 `__proto__` 可见剪辑成员 | 未在影片剪辑原型中查找成员 | 查找成员本身出错 |
| 2 读取器 | `r2 == 7`，原版找到剪辑访问器并以该对象为接收者调用 | 遍历时读到了无关的空表，没找到读取器 | 读取字段重叠处的无效数据并出错 |
| 3 写入器 | 写入器已运行（`setValue == 5`） | 未找到写入器，值成为 `o3` 的自身属性 | 遍历时出错 |
| 4 类原型 | 以影片剪辑为类原型，构造函数执行一次 | 实例已创建，但未从构造函数字段中读到内容 | on_event_load 出错 |
| 6 写入器失败后的值 | `o6.s6` 读到 5，赋值成为自身属性或已存储的值 | 值丢失 | 出错 |
| 7 实例创建 | `attachMovie` 返回实例 | `inst7` 未定义，以剪辑作类原型时挂接失败 | 出错 |
| 8 通过类原型访问剪辑成员 | 实例看到 `mc.plain`，剪辑充当其 `__proto__` | 实例上看不到剪辑的成员 | 出错 |
| 9 普通类对照 | 挂接成功，创建实例并调用一次构造函数 | 在该播放器上探测的挂接路径本身就有问题，4、7、8 无法说明剪辑原型的行为 | 出错 |
| 5 在剪辑上调用 addProperty | 剪辑自身的读取器有效（`c5.d == 9`） | 接受 addProperty，但找不到读取器 | addProperty 本身出错（0x1009A0F0） |

各类结果对重建工作的影响如下。

- **全部绿色。** 原版将影片剪辑视为完整原型。重建版把访问器遍历和构造函数读取转给精灵自身的脚本对象，这是原版次级接口的有类型等价实现。按还原结果消除中止点。
- **红色且不崩溃。** 考虑到字段重叠，测试 2 和 3 最可能出现这一结果。原版静默返回未找到。重建版在遇到剪辑原型时结束遍历并返回未找到，测试 3 的赋值成为自身属性。按还原行为消除中止点。
- **无显示或崩溃。** 原版行为未定义并发生错误。重建版保留标注为 `[CHOSEN, not recovered]` 的安全结果，即红色所示的未找到，同时记录原版崩溃证据。
- **混合结果。** 各路径按各自的测试结果处理，2105 对应测试 2，2134 对应测试 3，5308 对应测试 4。测试 1 确认基本设置有效。

保存截图并记录 BF2.exe 与 SwiffPlayer.dll 的版本（1.50）。若有崩溃，记录 Windows 错误报告中的故障模块和偏移。

<a id="retail-result-probe-v2-67788e01-and-the-rebuild"></a>

## 原版结果（探测 v2，67788e01）及重建版处理方式

在 Boot Camp 上运行原版 1.50，合并运行和逐项运行的结果完全相同，每次都显示 `done`，没有故障。
证据保存在仓库外的 `swf-proto-retail-20261113/v2-67788e01`。绿色为 1、4、6、7、8、9，红色为 2、3、5。

重建版（game-frontier 第 16 批，C2）遵循上述结果。

- 访问器遍历（`as_object::get_property` / `set_property`）遇到影片剪辑时返回未找到。
  `get_member` 仍可找到剪辑的普通成员，设置失败则存成自身成员。
- 用剪辑作为类原型时会绑定实例，执行一次已注册的类，并将剪辑链接为 `__proto__`。
  原版在剪辑上读取的构造函数字段实际属于无关的影片状态，重建版不发布该字段 [CHOSEN]。
- 当接收对象为剪辑时接受 `addProperty` 但不保存 [CHOSEN]。C2 之前的原生版本在此解引用了 `cast_to_as_object()` 返回的空指针。

`bf2_swf_proto_probe_check`（`Code/Tests/swf_proto_probe_runtime.cpp`）生成九个 SWF 和 `probe_all.swf`，
要求原生 gameswf 的方块结果与原版完全一致。

<a id="before-c2-history"></a>

### C2 之前的情况（历史记录）

在原生 gameswf 中加载 `probe1.swf` 至 `probe9.swf` 时观察到以下情况。

- 测试 1 到达 `as_object::get_property non-object prototype`（读取普通成员前先遍历访问器）。
- 测试 4、7、8 到达 `sprite_instance::bind_class_prototype non-object prototype`。
- 测试 9（对照）为绿色。
- 测试 2、3、5、6 在影片剪辑自身的 `addProperty` 中崩溃，其中测试 5 完全不涉及原型。

测试 5 能单独定位这一问题。如果原版测试 5 显示绿色或红色，说明原版能在剪辑上执行 addProperty，
原生版本的崩溃是缺陷，应按测试 5 的颜色修复。如果原版在测试 5 中止，说明原版也在此出错。

现有检查表明，随游戏发布的内容未触发此问题。原版菜单调用了 `addProperty`（mainMenu.swf 18 处、loadGame.swf 16 处、
endOfRound.swf 17 处、menu.swf 3 处），菜单、战斗和录像检查执行这些内容时均未出错。
这与 AS2 访问器在普通对象形式的类原型上声明的做法一致。尚未观察到原版内容以影片剪辑为接收对象调用该函数。
