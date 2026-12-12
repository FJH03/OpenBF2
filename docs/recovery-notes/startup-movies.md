<a id="startup-movies"></a>

# 启动影片

[议题 #41](https://github.com/B2BF/OpenBF2/issues/41) 跟踪此前必须用 `+restart 1` 跳过的客户端启动影片。
播放实现在 RendDX9 的 `GeomMisc/MenuRend/FSMoviePlayer.cpp` 中，解码和纹理所有权管理位于 `Video.cpp`。
两个文件均已在渲染器构建清单中。专用服务器不播放这些影片。

<a id="recovered-behavior"></a>

## 已还原的行为

原版客户端的影片队列已与重建实现一致。
创建影片播放器，尝试按文件名加载，失败时释放，成功时绘制，影片结束或允许按 Escape 跳过时推进队列。
此前缺失的渲染器路径现执行下列操作。

- 加载原版 `mods/xpack/Shaders/LoadingScreen` 特效及其 `TRANSFORM` 和 `TEXTURE` 参数。
- 通过原生宿主按值传递名称的重载创建 `dice.hfe.geom.Video`，初始化 Bink 的 DirectSound 输出并打开影片。
- 取得自己持有的一份 VideoTarget 引用。Video 另持有独立引用，因此释放播放器不会重复释放目标。
- 创建原版四顶点、步长 24 字节的四边形和顶点声明。
  纹理坐标范围为 0 至 1，完成后恢复先前的缓冲池。
- 由 Video 按 Bink 时钟控制解码，设置单位变换，绑定实际 D3D 纹理，
  将第 0 遍绘制为由两个三角形组成的扇形，解绑纹理并呈现。即使开始场景失败也会尝试呈现。
- 按原版顺序依次释放参数、特效、帧目标、Video、声明和顶点缓冲区。
  仅加载部分内容时，已取得的资源留待最终析构释放。

Video 和 VideoTarget 接口 ID 已分别修正为 `0xB801DD04` 和 `0xB801DD03`。
Video 的虚帧读取方法现按原版返回自有引用，菜单内部纹理读取器仍借用访问。
未新增或重排虚函数槽位、网络字段和内容格式。

原版加载器假定已注册的 Video 工厂会成功，最终清理时不更改成员指针。
此次还原保留这些契约，不增加失败策略或可重复使用的清理方法。

<a id="evidence"></a>

## 证据

在 IDA 中以只读方式打开原版 PE32 映像，直接检查指令、调用方、接口检查及数据常量。

| 映像 | MD5 | 相关实现 |
| --- | --- | --- |
| BF2.exe | `4c843dcee79388341f72c3a7adb1ace6` | `playMovie` `0x407A60`，`checkMovie` `0x407CB0`，影片绘制、跳过和推进位于 `mainLoop` `0x40CF0E` |
| RendDX9.dll | `aaf43741c3e1504f8d1498d366f9f4fa` | 影片加载 `0x100A1FE0`，清理 `0x100A2200`，构造函数 `0x100A2290`，绘制 `0x100A2300`，Video 获取帧 `0x1015A930`，声音初始化 `0x1015A8F0`，空的声音关闭槽位 `0x1015A910`，Video/目标接口检查 `0x1015AC80` / `0x1015A7F0` |

`0x1020D350` 处的声明字节描述偏移 0 处的 FLOAT3 位置、偏移 12 处的打包颜色及偏移 16 处的 FLOAT2 纹理坐标。
影片绘制直接调用 D3DX 的 `SetTexture`。通用着色器参数纹理设置方法要求另一种引擎纹理包装器，
此处不可替换。原生测试生成的 MSVC 汇编还独立确认，按名称调用工厂通过虚表偏移 `0x2C` 分派。
ClassManager 重载方法的声明顺序注释不能用作 MSVC 槽位表。

这些都是客户端专用的 PE 实现。未从渲染器推断或更改 Linux 专用服务器行为。

<a id="running-and-checking"></a>

## 运行与检查

常规 CMake/Visual Studio 和仓库内已签入的客户端运行参数现在省略 `+restart`。
仍可显式指定该开关跳过片头。只要出现该开关就会设置 `skipMovies`，
将值改为零不会启用播放。已有 CMake 缓存在修改或重置前仍保留原来的 `BF2_CLIENT_RUN_ARGS`。
将该缓存项设为 `+modPath;mods/bf2;+fullscreen;0;+multi;1` 可启用正常启动流程。

请使用独立的重建客户端输出及配套原生插件和原版 Bink/D3DX 运行时依赖，保留原始游戏二进制文件。
正常启动依次播放 EA、DICE、法律声明、片头和欢迎影片，随后进入菜单。
前三段不能跳过，片头和欢迎影片可按 Escape 跳过。

本次改动完成了以下验证。

- 独立原生 x86 RendDX9 构建编译全部 131 个编译单元，并通过严格链接和导出导入检查。
- 全新 MSVC x86 CMake 配置通过，生成的客户端启动参数不含 `+restart`。
  由于该机 PATH 中位置更靠前且与项目无关的 `depot_tools` Ninja 无法运行，检查明确选择 Visual Studio 的 Ninja。
- `Code/Tests/fsmovie_runtime.cmd` 通过 114 项检查，x86 严格链接，未使用 `/FORCE`。
  它通过记录型协作对象执行正式影片播放器实现及原样提取的 ShaderParameter 方法。
  覆盖原生字符串分派、加载失败、几何数据、状态和绘制顺序及最终清理。
- `Code/Tests/video_bink_d3d_runtime.cmd <fresh-output> <renderer-objects> <game-dir>` 在 AMD Radeon RX 6950 XT D3D9 HAL 设备上通过 118 项检查。
  正式 Video 代码打开全部五部原版影片，每部按时钟控制解码十二帧，上传像素与 Bink 输出完全一致。
  还检查帧所有权、暂停和恢复回调、文件缺失清理及接口拒绝。
  文件路径及设备和监听器宿主明确属于测试辅助代码。
- `Code/Tests/fsmovie_d3d_runtime.cmd <fresh-output> <renderer-objects> <game-dir>` 通过 14 项检查，使用真实影片、Video/Bink、Effect/FXParameter、
  ShaderManager、BufferManager、StateManager 及渲染器帧路径。
  原版 LoadingScreen 着色器正确渲染解码帧，对 5,292 个 RGB 通道采样，与 CPU 对解码纹理的采样比较，零处不匹配。
  还目视检查了回读结果。设备与基础初始化、着色器缓存预填及宿主服务明确属于组件辅助代码，
  管理器拆卸不在此夹具范围内。
- 现有客户端的独立副本以 `+modPath mods/bf2 +fullscreen 0 +multi 1` 运行，未附加 `+restart`。
  保留的日志显示全部五部启动影片依次打开，随后进入菜单。
  对运行进程的原生 PDB 检查确认无当前或待播影片、菜单已激活，测试拥有的窗口正常关闭。
  该次使用现有的 10 月 2 日版客户端可执行文件、新构建的渲染器、配套暂存的原生插件和 Dev 内容。
  首次运行的窗口最初隐藏，无法证明画面可见或声音可闻。
  第二次启动使用获准显示的窗口，同样播完影片队列并进入菜单。
  枚举窗口确认其可见，未强制显示。该次于 11:21:06 开始播放 EA，11:23:58 到达菜单，
  随后在收到正常关闭窗口的请求后以代码零退出。

仅组件夹具不足以证明完整客户端启动成功。
未验证可听输出和真实的设备丢失及重置周期，未启动服务器或客户端网络会话。
构建及日志隔离在 `out/startup-movies-20261006`、`out/issue41-fsmovie-fixture-20261006` 和 `out/issue41-fsmovie-gpu-20261006-02` 下。

<a id="remaining-boundaries"></a>

## 剩余边界

加载、绘制及四边形清理的未实现边界一并移除。
既有的 `fsmovie-native-string-adapter` 遗留项仍保留，宿主按值传递的原生字符串会转换成播放器内部的 VC7.1 路径存储。
内容根目录与可执行文件分离时使用的 `video-open-cwd-fallback` 遗留项也仍保留。
二者均未新增兼容模式。此次未重新设计 Video 已有的设备丢失行为，
也未重新设计此前为打开文件及创建失败选定的检查条件。
正式运行仍报告既有的 `ModuleGeomMisc::init` 控制台注册诊断，以及 `SwiffRender::beginDisplay` 开始 FontRenderer 时的诊断。
二者均在影片播放范围之外，没有妨碍本次流程到达菜单。
