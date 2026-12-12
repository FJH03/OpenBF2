<a id="hud-icon-lookup-tracing"></a>

# HUD 图标查询跟踪

常规客户端通过原生 x86 RendDX9 映像中的 `NameTagRenderer::drawIcons` 绘制三维地图图标。
其源码清单为 `Code/Build/renddx9.cmd`。
此次修正移除三处原版渲染器中没有的同步诊断调用，位置分别为 `Effect::getShaderParameter`、
`DebugLineGraphD3D::setFlag05` 和 `DebugLineGraphD3D::addSample`。查询缓存、所有权规则、图表采样、绘制顺序、ABI、协议及文件格式均不变。

<a id="why-the-alt-toggle-matters"></a>

## 为什么要关注 Alt 切换

客户端将 Alt 映射到 `GI3dMap`（动作 57），用于切换 NametagManager 的三维地图标志。
隐藏图标时会跳过相应绘制调用，管理器扫描、准星目标判定和视线检查仍继续。
每个绘制出的图标会查询七到八次着色器参数。此前即使缓存命中，这些查询也会记录日志。

额外的 `RD9_TRACE` 路径每次调用都会加锁、格式化消息、发送调试器输出、写入并刷新 `RendDX9Rebuilt.log`。
检查了 2026 年 10 月 3 日 12:27:04 至 12:32:14 的常规客户端日志，
其中有 369,787 条着色器参数跟踪和共计 95,604 条图表标志或采样跟踪。
Nametag 特效占 223,265 次查询。其中一个一秒区间内，20 个图表帧样本对应 4,945 次 Nametag 查询。
另一个区间的帧率约为 100 FPS，每帧查询九次。

这证明受影响路径承担了大量工作。由于日志没有带时间戳的 Alt 事件，无法据此作受控的游戏性能比较。
粒子特效也使用同一读取方法，移除其跟踪同样有益。

<a id="original-evidence"></a>

## 原始证据

在 IDA 中直接检查原版 BF2 1.50 x86 Windows 映像的指令与调用方。
RendDX9 的 MD5 为 `aaf43741c3e1504f8d1498d366f9f4fa`，BF2.exe 的 MD5 为 `4c843dcee79388341f72c3a7adb1ace6`。

| 映像与位置 | 观察到的行为 |
| --- | --- |
| BF2.exe `7590C3–7590ED` | 轮询动作 57，读取三维地图标志，取反后调用设置方法 |
| RendDX9 `101B1BB0` | 采用现有的着色器参数查询顺序绘制图标 |
| RendDX9 `1001E3A0–1001E40E` | 返回已有参数或创建并缓存新参数，无诊断调用 |
| RendDX9 `1001E420` | 持有所有权的包装器为调用方增加引用 |
| RendDX9 `10096480–1009648A` | 存储并返回图表标志字节，无其他调用 |
| RendDX9 `100A2520–100A25C9` | 更新样本极值和环形缓冲区，无其他调用 |
| RendDX9 `10130360`、`1012CD50`、`1012E350` | 按条件重建文本、距离滞回及刷新选择的行为与现有管理器相符 |

RendDX9 是 Windows 客户端映像。Linux 专用服务器 ELF 没有对应的渲染器实现，
因此不声称与 ELF 一致。本次只恢复原版没有额外诊断调用的状态，未引入新的渲染策略。

<a id="validation-and-limits"></a>

## 验证与局限

专项实验为 `Code/Tests/effect_parameter_cache_runtime.cmd`。它使用真实 Effect 实现、参数包装器及诊断日志记录器，
输出相互隔离，严格链接原生 x86。测得的是预热后的参数查询时间，未测量 GPU 渲染或游戏帧耗时。

基准版和修正后版本均通过 **71/71 项检查**，覆盖缓存句柄、注册表节点、借用和拥有的引用，
以及缓存的分配失败结果。基准版显式启用预期跟踪输出，常规运行则断言重复查询时日志零增长。

| 预热后的查询次数 | 基准版耗时 / 日志增长 | 修正后耗时 / 日志增长 |
| --- | --- | --- |
| 1,000 | 17.791 ms / 116,917 字节 | 0.024 ms / 0 字节 |
| 10,000 | 176.502 ms / 1,181,009 字节 | 0.228 ms / 0 字节 |

以上为本地单次测量，测试未设耗时阈值。基准源码和日志位于 `Code/Build/obj_hud_trace_cost`。
每次运行使用独立的 `before` 或 `after` 目录，不使用游戏日志目录。

独立渲染器构建通过 **126/126 个编译单元**、严格 DLL 链接和原生 ABI 及导入检查。
使用 MSVC x86、C++14、`/MD`、`DEDICATED=0` 及原生插件 ABI。日志位于 `Code/Build/obj_hud_icon_renderer`。
受改动的编译单元和链接日志中没有警告。

将 `Code/Build/bin_hud_icon_renderer` 中的 DLL 及配套 PDB 暂存到 `cmake-build-debug/bin_client`，SHA-256 哈希均相符。
DLL 的哈希为 `146b270553eb60288da889819c6b508aeb678243f40ccb69344f4d8a0ffb4fc3`。
此结果验证了渲染器构建及组件行为，未验证完整客户端可执行文件链接或实际游戏会话。参考游戏文件未经更改。

独立构建渲染器后，可用以下命令重复修正后的组件检查。

```powershell
$env:BF2_RENDERER_OBJECTS = "$PWD\Code\Build\obj_hud_icon_renderer"
$env:BF2_BUILD_OUT = "$PWD\Code\Build\obj_effect_cache_check"
try {
    cmd /c Code\Tests\effect_parameter_cache_runtime.cmd
} finally {
    Remove-Item Env:BF2_RENDERER_OBJECTS, Env:BF2_BUILD_OUT
}
```

夹具有意不销毁其 Effect，因为 `Effect::~Effect` 仍为具名的未实现边界。
也未执行现有的特效重新绑定、非空技法缓存、待处理值应用等未实现边界，
以及尚未还原的 DebugLineGraph 虚函数槽位（`14`、`20`、`24`、`2C`、`30`、`34`、`38`、`48`、`54`、`58`、`5C`、`60`、`64`，均为十六进制字节偏移）。
其诊断保持完整。未更改日志策略或边界实现。

只有 `Code/BF2/RendDX9/Effect.cpp` 和 `Code/BF2/GeomMisc/DebugLineGraphD3d.cpp` 改变正式行为。
这些删除操作附带专项夹具的 `.cpp` 和 `.cmd` 文件及本文。
尚未进行客户端实际加入游戏后的帧耗时比较。
重新测试游戏时，应在同一地图、相机位置、分辨率和设置下比较显示与隐藏三维图标的情况。
