<a id="retail-fixes"></a>

# 原版修复说明

OpenBF2 默认遵循《战地 2》1.50 正式发行版的行为，包括特殊表现和已记录的缺陷（见[开发指南](development.md)）。本指南列出所有有意纠正原版错误行为的地方，并说明如何新增修复。

<a id="what-counts-as-a-retail-fix"></a>

## 哪些改动属于原版修复

如果正式发行的游戏出现明显违背其设计意图的行为，就属于原版错误。常见情况包括以下几类。

- 崩溃、卡死、内存错误或内存泄漏。
- 安全缺陷，例如直接信任网络传来的长度值而不做检查。
- 结果有误，或向玩家、运营人员显示错误或误导性消息。
- 输入或数据丢失，或设置没有按游戏说明的方式生效。

原版修复只纠正对应的错误行为，其他行为保持不变。以下改动均不属于原版修复，本指南不予收录。

- 改进和新功能，包括支持原版未能运行的系统或环境，例如其他操作系统、高 DPI 显示器、宽屏显示器和新硬件。
- 更换默认值，或根据个人偏好调整行为。
- 对 ABI、协议或文件格式约定的任何变更。
- 在原版没有对应实现的代码中加入保护性检查、边界限制或初始化，例如各移植版的平台层。

前三类改动遵循[开发指南](development.md)中的议题流程。还原代码中补充原版没有的保护性检查、边界限制或初始化，不属于第四类。这类改动必须符合原版修复规则、适用原生移植版的[内存安全例外](macos-port.md#port-rules)，或按议题流程处理。

<a id="rule"></a>

## 修复规则

- **客户端修复**无须单独开议题。
- **服务器修复**如果能与原版客户端保持向后兼容，就无须单独开议题。具体要求是未经修改的原版 1.50 客户端能像连接原版服务器一样完成连接、加载、加入、游玩、断开和重连，发送、接收和依赖的内容都保持不变。其他服务器修复必须先开议题讨论。
- **共享代码修复**只要涉及服务器也会执行的代码，就按服务器修复处理。
- 必须在提交修复的同一份拉取请求中将修复条目加入本指南。
- 在相关代码旁标注 `[CHOSEN, not recovered]`，并用本指南中的条目名称代替议题编号。

<a id="entry-format"></a>

## 条目格式

每个条目以修复名称为标题，正文包含以下字段。

- **原版行为** 说明 1.50 的实际行为并提供证据。可列出二进制模块及地址，或说明在原版上复现的步骤。
- **OpenBF2** 说明修复后的行为。
- **适用范围** 说明涉及客户端、服务器还是两者，以及适用的平台。
- **原版客户端** 对于服务器或共享代码修复，解释为何未经修改的原版客户端不受影响。
- **源码与依据** 列出相关文件，有关联议题时一并列出。

<a id="client"></a>

## 客户端

<a id="cluster-portal-bounds"></a>

### 限制寻路时对簇间通道的访问范围

此前，重建版客户端和服务器执行 A* 搜索时，若跳过簇内最后一个不可用的通道，会先访问下一个通道，再判断是否已到达范围末尾。现在若已遍历所有通道，搜索就直接返回已有的「无效邻居」结果，避免越界读取。有效路径及其代价保持不变。见 `Code/BF2/AI/AIDLL/AI/AIPathFinding/Cluster/ClusterNodeManager.cpp`。

<a id="compass-ticks-at-the-heading-seam"></a>

### 航向交界处的指南针刻度

- **重建版客户端中的现象** MPR 的 Z-8 指南针以 289 像素为周期，偏移 31 像素。在半圈交界处，刻度带可能滚动到 −114 像素，越过未经取整的 −113.5 像素边界。对于周期为偶数的刻度带，循环检查还会排除恰好位于正向端点的位置。
- **OpenBF2** 绘制循环衔接的副本时，将滚动位置与按像素取整且包含两个端点的边界比较。是否循环和限位仍由布局决定。
- **适用范围** 客户端 HUD 中启用循环显示的指南针节点。
- **源码与依据** `Code/BF2/Menu/Bf2CompassNode.cpp`。循环与限位参数的顺序见 [#91](https://github.com/kr4uzi/OpenBF2/issues/91) 的讨论。

<a id="vehicle-hud-turret-indicator-follows-the-barrel"></a>

### 载具 HUD 炮塔指示器随炮管转动

- **原版行为** `BF2.exe` 1.50 将武器航向减去载具航向的结果写入 `VehicleTurretAngle`（`0x78CD75`–`0x78CD86`）。图片节点将这个角度交给四边形旋转例程（`0x7ACB4F`–`0x7ACB93`），正角度会让朝前的图标向左转，导致 HUD 指示器与炮管的实际转动方向左右相反。
- **OpenBF2** 在发布 `VehicleTurretAngle` 前将相对航向取反，沿用 PR 1.9 新增的 `fchs` 指令（`PRBF2.exe` `0x78CD83`）。
- **适用范围** 所有平台的客户端 HUD。
- **源码与依据** `Code/BF2/Menu/HudVehicleFrontiers.cpp`

<a id="shared-zipline-ride-sound-detaches-from-a-destroyed-container"></a>

### 滑索容器销毁时解除共享滑行音效的绑定

- **原版行为** `BfSound::getSound(name)` 将名称解析为 ID，返回已保存的声音指针，不会新建实例或增加引用计数（`BF2.exe` `0x7DE1F0`、`0x7DF8A0`、`0x7DF7D0`）。`addSound` 为每个名称保存一个实例，替换时释放旧实例（`0x7DF980`）。BfSound 在析构时释放游戏声音（`0x7E15B0`–`0x7E15D5`）。每个 ZiplineContainer 都将共享的 `S_ZiplineUsed` 音效绑定到自己的 ObjectSoundNode 和表示滑行速度的浮点数（`0x5DAD72`–`0x5DADDA`）。析构函数停止播放但保留绑定（`0x5DA0A3`–`0x5DA0E5`）。成功进入另一个容器时会播放同一音效（`0x5DB361`–`0x5DB37B`），从而可能通过已销毁容器的指针读取数据。原版内容没有定义 `S_ZiplineUsed`，只有定义了它的内容才会触发此缺陷。尚未在原版游戏中复现。
- **OpenBF2** 如果即将销毁的容器仍是音效的父对象，就在释放容器内存前清除父对象和两个求值器绑定。成功进入滑索后，先将音效绑定到当前滑行所用的容器及其速度，再播放音效。音效仍由 BfSound 持有，播放和停止条件保持不变。
- **适用范围** 所有平台的客户端。ABI、协议和文件格式均不变。
- **源码与依据** `Code/BF2/Game/Objects/Game/ZiplineContainer.cpp`、`Code/Tests/client_effects_runtime.cpp`

<a id="new-profiles-get-the-audio-quality-the-memory-check-intended"></a>

### 新档案按内存检查的设计选择音质

- **原版行为** 音频默认值初始化例程（`BF2.exe` 1.50 x86 `0x4B0C10`）在 `0x4B0C3F` 调用内存辅助函数，在 `0x4B0C44` 将结果与 768 MB 比较。低于此值选择「低」（Low），否则选择「中」（Medium）。辅助函数（`0x4B0B80`）调用 `GlobalMemoryStatus`，调用位置为 `0x4B0BAC`，导入项为 `0x87F0C0`。它读取 32 位的 `dwTotalPhys`，在 `0x4B0BB5` 加上 `0x7FFFF`，在 `0x4B0BBA` 右移 20 位，再向上舍入到 4 MB 的整数倍。对于内存至少为 4 GB 的机器，旧 API 返回的数值会饱和到 `0xFFFFFFFF`，加法溢出回绕后报出 0 MB，从而选中「低」。
- **OpenBF2** Windows 使用 `GlobalMemoryStatusEx`（`ullTotalPhys`），macOS 使用 `sysctl hw.memsize`，Linux 使用 `sysinfo` 读取完整的物理内存容量。换算和舍入均采用 64 位算术，并将结果限制在 `int` 范围内。此修复保留原有的舍入方式和 768 MB 阈值，避免将现代计算机误判为低内存设备。另有一项标注为 `[CHOSEN, not recovered]` 的[客户端音频默认设置](architecture.md#client-audio-defaults)变更，在通过内存检查时默认选择硬件音频和高音质，替换原版的软件音频和中音质。加载 `Audio.con` 时保留现有档案中保存的设置。显式恢复默认值时，使用修正后的内存检查和新默认值。各音质档位、档案格式和网络约定均不变。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Game/AudioSettings.cpp`、`Code/Tests/audio_settings_runtime.cpp`

<a id="unsupported-stored-video-mode-falls-back-to-the-closest-supported-one"></a>

### 已保存的显示模式不受支持时选用最接近的可用模式

- **原版行为** `VideoOptions::setDynamicOption` 仅接受枚举出的分辨率和抗锯齿选项。找不到匹配项时，例如显示器不再支持已保存的刷新率，便会报出 Error 级错误「Unknown DynamicOption value」（VideoOptions.cpp 第 234 行）并返回 false（`RendDX9.dll` `0x1000FBE4`）。报告 Error 后最终执行 `int 3` 并向地址 0 写入数据（`0x10074811`）。据 [#4](https://github.com/kr4uzi/OpenBF2/issues/4) 记录，全屏客户端会直接退出，不显示消息。
- **OpenBF2** 无法匹配时选择列表中最接近的选项。分辨率优先选相同尺寸下刷新率最接近的模式，否则选尺寸最接近的模式。距离相同时选较低的刷新率。值无法解析时使用桌面模式。抗锯齿优先保留当前选项，否则取第一项。用一行日志记录替代选项。若无任何可选项，仍按原版行为停止。不会改写档案中保存的值。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/RendDX9/VideoOptions.cpp`，[#4](https://github.com/kr4uzi/OpenBF2/issues/4)

<a id="depth-stencil-surface-saved-for-the-multisampled-overlay-passes-is-released"></a>

### 释放为多重采样叠加渲染保存的深度模板表面

- **原版行为** 后缓冲区启用多重采样时，`Renderer::renderFrame` 通过 `GetDepthStencilSurface` 保存深度模板表面，在叠加渲染阶段将其移除，之后再恢复，但始终没有释放所保存的引用（`RendDX9.dll` `0x100306D2` 至 `0x10030AFA`），导致每帧泄漏一个表面引用。重建版 macOS 客户端退出时会因此报错「Direct3DDevice release unsuccessful」（[#35](https://github.com/kr4uzi/OpenBF2/issues/35)）。尚未在原版安装环境中确认这一症状。
- **OpenBF2** 恢复表面后立即释放保存的引用，使设备最后一次 `Release` 的返回值降至零。进入地图后通过游戏中的 QUIT 按钮退出，进程会返回状态码 0。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/RendDX9/BF2Render.cpp`、`Code/Tests/macos_metal_device/msaa.inc`，[#35](https://github.com/kr4uzi/OpenBF2/issues/35)

<a id="screenshots-are-saved-opaque-instead-of-with-the-back-buffers-alpha"></a>

### 保存不透明截图，忽略后缓冲区的 Alpha 通道

- **原版行为** `renderer.dumpScreen`（Print Screen 键）将后缓冲区复制到 A8R8G8B8 临时表面（`RendDX9.dll` `0x1000521A`，`CreateOffscreenPlainSurface` 使用格式 `0x15`），并保存为 `screenNNN.png` 和 `screenNNN.jpg`。32 位全屏模式的后缓冲区也采用 A8R8G8B8 格式（窗口模式使用桌面格式），其中的 Alpha 值存放渲染各阶段的数据。地形质量设为「高」时，所有 LOD 大于 0 的地形节点在低细节阶段（`Hi_Terrain` 第 3 遍，`Shared_PS_LowDetail` 位于 `Shaders_client.zip` 的 `TerrainShader_Shared.fx` 中）返回光照累积缓冲区的 Alpha 值，即第 7 遍（`DirectionalLightShadows`）写入的动态阴影项。同一着色器的另一分支返回 Alpha 1。因此，全细节节点范围以外受阴影覆盖的地形 Alpha 为 0。`.png` 保留了这个值，图片查看器中的中距离地形便出现形似灌木和棕榈树阴影的黑洞。同一帧的 `.jpg` 显示正常。
- **OpenBF2** 截图时以 X8R8G8B8 格式暂存，使 `.png` 完全不透明，颜色与 `.jpg` 相同。渲染过程和 `.jpg` 保持不变。
- **适用范围** 所有平台的客户端（Linux 自 [#36](https://github.com/kr4uzi/OpenBF2/issues/36) 起已采用此方法）。
- **源码与依据** `Code/BF2/RendDX9/RendDX9Draw.cpp`

<a id="terrain-colour-passes-no-longer-leave-black-patches-in-the-middle-distance"></a>

### 消除地形颜色渲染在中距离留下的黑斑

- **原版行为** `Terrain::drawMain` 在第 0 遍（`ZFillLightmap`，ZFUNC LESS）写入地形深度，随后 `Terrain::drawFinal` 以 ZFUNC LESSEQUAL 绘制各颜色阶段（`LowDiffuse`、`FullDetail`、`FullDetailMounten`、`FullDetailWithEnvMap`），关闭深度写入。其中 `FullDetail` 将颜色叠加到已清空的目标上。随游戏发布的 `TerrainShader_Hi.fx` 中，`Hi_VS_FullDetail` 和 `Hi_VS_FullDetailWithEnvMap` 在高度乘法之后加上 `vScaleTransY.zw`。`Shared_VS_ZFillLightmap`（位于 `TerrainShader_Shared.fx`）和其他所有地形渲染阶段都省略了该项，包括 `Hi_VS_FullDetailMounten`。引擎始终传入 `vScaleTransY = (yScale, 1, 0, 0)`，因此从数学上说加的是零。在会融合乘加运算的 GPU 上，额外运算改变了可融合的运算对，导致一次舍入的结果不同。颜色和深度对应的位置因而在最低几位上出现差异。落在已填充深度之后的颜色像素无法通过 LESSEQUAL 测试，露出清空后的目标，呈现为黑斑。几何渐变过渡带要减去的形变差值非零，因而能看出这一问题。Metal 和 Linux DXVK 上同样存在这一现象，使用融合乘加运算的 GPU 运行原版也受影响。在 Intel Iris Plus 655 上使用实际帧的常量、位置不变性和零深度偏移进行测量。两个受影响的颜色着色器在浮点深度下有 45,528 个像素中的 748 个测试失败，在 24 位深度下有 17,791 个中的 292 个失败。关闭快速数学优化后，失败数量不变。去掉这两处加零运算后，两组均无失败。原本就没有该项的 `LowDiffuse` 和 `FullDetailMounten` 也均无失败。
- **OpenBF2** 对任何模组中基名为 `TerrainShader_Hi.fx` 的文件（不区分大小写），解码源码后在内存中修正这些赋值语句。匹配时允许词元之间有空格和制表符。文件中没有相应赋值时静默保持原样。在 Windows D3DX 编译或捕获原生效果请求之前，根文件和包含文件的加载器共用同一套源码预处理流程。原生效果缓存键包括修正后的根文件和包含文件字节，因此不会复用基于未修正文本生成的条目。地形效果没有其他编译缓存。磁盘上的资源文件保持原样。地形颜色渲染不改动 `D3DRS_DEPTHBIAS`，沿用原版顺序。`renderWorldPassBegin` 绘制主体地形和水面（RendDX9 PE `0x100E0E50`），绘制完世界物体后，`renderWorldPassEnd` 绘制地形颜色及外围环带（`0x100E10C0`）。
- **适用范围** 所有客户端平台。仅影响渲染，原版服务器、未修改的原版客户端、网络协议及资源文件格式均不受影响。
- **源码与依据** `Code/BF2/RendDX9/ShaderSource.h`、`Code/BF2/RendDX9/ShaderManager.cpp`、`Code/BF2/RendDX9/Effect.cpp`

<a id="the-effect-parameter-snapshot-zeroes-its-description-before-the-query"></a>

### 获取效果参数快照时先将描述结构清零

- **原版行为** `Effect::snapshotParameterValues` 调用 `GetParameterDesc`，将结果写入未初始化的 `D3DXPARAMETER_DESC`，忽略返回值，再将 `desc.Bytes` 存为待提交值的大小（`RendDX9.dll` `0x1001E59B`、`0x1001E5AA`）。如果查询失败，例如句柄未绑定，大小就取决于栈上残留的数据，之后刷新时会将其传给 `SetValue`。重新绑定效果时会获取该快照。尚无证据表明原版实际运行时出现过查询失败。
- **OpenBF2** 先将描述结构清零，查询失败时记录的大小即为 0。查询成功时行为与原版一致。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/RendDX9/Effect.cpp`

<a id="an-atlas-index-tai-line-with-missing-numbers-reads-them-as-zero"></a>

### 图集索引（.tai）行内缺失的数值按零读取

- **原版行为** 纹理图集索引读取器（`RendDX9.dll` `0x10015970`）将每行的两个偏移量和尺寸读入四个未经初始化的浮点局部变量（`0x10015C45` 至 `0x10015CAF` 执行读取，从 `0x10015CB5` 开始复制到条目）。提取失败时目标变量保持原值（`msvcp71.dll` `0x7C3C0ABA`），因此若首行格式错误会存入栈上的垃圾数据，后续行出错则会存入上一行的值。
- **OpenBF2** 每行开始时都将四个数值设为零，该行未提供的数值便为零。格式正确的文件读取结果不变。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/RendDX9/TextureAtlas/TextureAtlas.cpp`

<a id="3d-water-animates-continuously-instead-of-jumping-at-every-cycle"></a>

### 三维水面动画连续播放，消除每个周期的跳变

- **原版行为** 对于三维水面，`Terrain::updateWaterConstants` 写入 `WaterCycleTime = frac(GlobalTime / waterAnimSpeed)`（`RendDX9.dll` `0x100DBB52`）。原版着色器 `RaShaderWaterBase.fx` 按 `WaterScroll * WaterCycleTime` 和 `WaterCycleTime * 10 + 0.7 u + 1.13 v` 偏移水面纹理，因此每当数值回绕时水面就会跳变。[B2BF/OpenBF2 #69](https://github.com/B2BF/OpenBF2/issues/69) 记录了原版的这一现象，提到的两张地图上每隔 25 至 30 秒就会跳变一次。
- **OpenBF2** 三维分支保留一份 `GlobalTime` 的双精度副本，在所有更新 `GlobalTime` 的地方同步推进。将副本除以 `waterAnimSpeed` 后，写入对 1000 个周期取模的结果。速度不变，数小时后才回绕一次，浮点常量也能保持精度。二维水面将该值用作 0 到 1 的帧混合因子，仍沿用原版逻辑。本项也适用于《特种部队》地图。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Geom/TerrainDraw.cpp`、`Code/BF2/RendDX9/BF2Render.cpp`，[#30](https://github.com/kr4uzi/OpenBF2/issues/30)，[B2BF/OpenBF2 #69](https://github.com/B2BF/OpenBF2/issues/69)

<a id="water-cells-beyond-the-256-entry-parameter-ring-are-skipped"></a>

### 跳过超出 256 项环形参数缓冲区的水面单元

- **原版行为** `Terrain::drawWaterCell`（`RendDX9.dll` `0x100DC400`）分配含 256 条对象参数记录的环形缓冲区，每条记录 548 字节。每绘制一个单元就用 `cursor++` 取出并填充一条记录，游标没有上限，只有网格绘制阶段会将其重置为 0。单遍绘制超过 256 个水面单元时就会越界写入。尚未在原版复现。[#33](https://github.com/kr4uzi/OpenBF2/issues/33) 预计极端视角下可能达到该上限。
- **OpenBF2** 游标达到 256 后，`drawWaterCell` 会在分配内存或访问环形缓冲区之前返回。该遍不再绘制超出上限的单元，因此极端视角下可能缺少部分水面，已排队的条目会保留。`drawWaterGrid` 仍像原来一样重置游标。此检查适用于所有模组。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Geom/TerrainDraw.cpp`、`Code/BF2/Geom/Terrain.h`、`docs/widescreen-hud.md`，[#33](https://github.com/kr4uzi/OpenBF2/issues/33)

<a id="new-rain-particles-start-with-cell-0-and-group-0"></a>

### 新建雨滴粒子的单元编号为 0，组编号为 0

- **原版行为** `RainManager::setParticleCount`（`RendDX9.dll` `0x10159F00`）扩充粒子向量时，填充值只写入位置，单元和组编号保留栈上的残值。`buildPointBuffer`（`0x10159960`）直接用单元编号作为 216 个单元计数器的索引，未检查边界。`setRenderMode` 在调用它之前没有先将粒子分散开。尚未确认原版实际运行时的调用顺序。
- **OpenBF2** 填充值的单元编号为 0，组编号为 0，因此在粒子分散前构建缓冲区时，会将这些粒子计入 0 号单元。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Geom/Rain/RainManager.h`

<a id="a-reissued-order-nametag-no-longer-writes-into-the-callers-stack"></a>

### 重新下达命令时，命令名牌不再写入调用方的栈

- **原版行为** 如果命令对应的条目已存在，`NametagManager::addTouchItem` 会在局部条目指针的地址上调用 `OrderNametagItem::setOrder`，本应传入的是条目对象本身（`RendDX9.dll` `0x10131103`，接收对象的重载中为 `0x101311DE`）。这样，`setOrder` 在 `+0xC0` 至 `+0xFF` 处的写入会落到上层调用方的栈帧中，接收对象的重载还会通过栈上 `+0x100` 处的字释放一个引用。条目仍保留旧命令。
- **OpenBF2** 该路径不再进行这次调用。已有条目像原版一样保留旧命令，也不会写入栈。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Geom/NametagManager.cpp`

<a id="the-swiff-line-strip-draw-is-bounded-to-its-scratch-array"></a>

### 将 Swiff 折线绘制限制在临时数组容量以内

- **原版行为** Swiff 绘制折线时将 `count` 个顶点变换后存入静态临时数组，每个顶点 12 字节，未限制 `count`（`RendDX9.dll` `0x101547B0`）。位于 `0x1025E9E0` 的数组至多为 0x1000 字节，可容纳 341 个顶点，因为重定位项引用的下一个静态对象位于 `0x1025F9E0`。过长的折线会覆盖数组后面的静态数据。尚未确定 Flash 播放器实际传入的最大顶点数。
- **OpenBF2** 使用可容纳 10002 个顶点的临时数组，并将数量限制在此容量内，超长折线会被截断。该容量由项目自行选定，大于原版容量，未从原版还原。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Geom/SwiffRender.cpp`

<a id="the-swiff-font-key-is-built-without-a-fixed-stack-buffer"></a>

### 构造 Swiff 字体键时去掉固定大小的栈缓冲区

- **原版行为** `SwiffRender` 的 `createFont` 槽位（`RendDX9.dll` `0x10152EE0`）用 `<name>_<size>` 将缓存键 `sprintf` 写入 256 字节的栈缓冲区。字体名达到约 250 个字符或更长时会溢出。尚未用随游戏发布的资源复现。
- **OpenBF2** 用 `std::string` 构造键，仅对数字使用有长度限制的格式化。原本能放进缓冲区的字体名所产生的键逐字节相同。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/GeomMisc/FontSystem/SwiffFont.cpp`

<a id="the-diffont-file-readers-start-from-zeroed-values"></a>

### DifFont 文件读取器从清零后的值开始读取

- **原版行为** `.dif` 字体读取器将数据读入未经初始化的局部变量。`readHeader`（`RendDX9.dll` `0x100A34D0`）无论是否成功读取，都会将字体名的首字节放回输入流。`readGlyphs`（`0x100A41B0`）和 `readKerning`（`0x100A4120`）则直接使用当前计数和字段值构造并插入一行。如果文件在首个字形行或字偶距行内结束，可能使用栈上残值构造条目。尚未用实际文件复现。
- **OpenBF2** 名称缓冲区、计数和行字段初值均为零。截断行使用零值或上一行的值构造，避免使用栈上残值。完整文件的解析结果不变。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/GeomMisc/FontSystem/SwiffFont.cpp`

<a id="memetextureapplycanvas-no-longer-writes-before-the-locked-pixels"></a>

### MemeTexture::applyCanvas 不再写入锁定像素区之前的内存

- **原版行为** `MemeTexture::applyCanvas`（`RendDX9.dll` `0x10088AA0`）遍历像素时错开了一个位置。七个操作循环都从最后一个像素开始，先退一步再写入，每个像素循环一次。因此写入范围从 n-2 到 -1，还会读取源数据中索引为 -1 的字节，最后一个像素则始终没有写入。索引 -1 处的写入落在锁定纹理数据之前的四个字节内。
- **OpenBF2** 所有构建都沿用从 n-2 到 0 的遍历，省去索引 -1 处的操作。最后一个像素仍与原版一样不写入。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/GeomMisc/MenuRend/MemeTexture.cpp`、`docs/macos-port.md`

<a id="menu-natives-split-list-and-server-row-ids-with-bounded-reads"></a>

### 菜单原生函数在拆分列表和服务器行 ID 时限制读取长度

- **原版行为** `getListEntries` 用 `sscanf` 的格式串 `"%s %s %s %s"` 将列表 ID 拆入四个 256 字节的全局缓冲区（`SwiffPlayer.dll` `0x10022783`）。五个处理服务器行的原生函数将 `<address> <queryPort> <hostPort>` 按格式串 `"%s %d %d"` 拆入 260 字节的栈缓冲区（辅助函数 `0x100508D0`，另见 `0x10051B82`、`0x100549D8`、`0x10054C31`）。若 ID 中的数字不足两个，就会使用未经初始化的数值。过长的字段会导致缓冲区溢出。尚无原版实际运行时出现超长 ID 的记录。
- **OpenBF2** 通过带边界检查的循环按空格拆分列表 ID，目标字符串在每次调用时初始均为空。行 ID 按 259 个字符的宽度读入已清零的缓冲区，缺失的数字按零处理。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/External/gameswf/SwiffPlayer/SwiffPlayer.cpp`、`Code/BF2/External/gameswf/SwiffPlayer/SwiffNativesRecovered.inl`

<a id="playerstatsgetfavouritename-bounds-its-name-table-index"></a>

### PlayerStats.getFavouriteName 检查名称表索引范围

- **原版行为** `dice.bf2.PlayerStats.getFavouriteName` 根据获取的统计记录中最常用项的索引查找装备包、载具和武器名称表。每个分支只判断索引是否为 -1，随后便将 `index * 28 + table` 当作字符串使用（`SwiffPlayer.dll` `0x1005B382`、`0x1005B40E`、`0x1005B49A`），所以其他越界索引都会读到表外。根据已还原的宿主代码，该索引来自统计服务的响应。尚未见到越界的响应。
- **OpenBF2** 任何超出表范围的索引，无论为负还是越过末尾，都与 -1 一样返回一个空格。范围内的索引行为与原版相同。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/External/gameswf/SwiffPlayer/SwiffPlayer.cpp`

<a id="leaderboard-natives-stay-inside-their-cache-and-request-tables"></a>

### 排行榜原生函数在缓存和请求表范围内操作

- **原版行为** 对于装备包、载具和武器，`SwiffPlayer.dll` 中的行构造函数（`0x10014230`、`0x10014464`、`0x10014694`）和 `getNumPlayersInLeaderboard`（`0x1005BEE0`）都直接按榜单编号索引排行榜缓存，不检查边界。后者的请求表（`0x100DDB58`）在第 26 项之后就是字符串字节。榜单编号超出缓存范围时，会把栈内存读作行或计数。没有活动档案时，玩家列表会发送未设置的档案 ID（`0x1002C1EA`）。尚未在随游戏发布的菜单中观测到。
- **OpenBF2** 组号大于 30 时不生成行，返回玩家数 0 和空日期。请求超出表内 26 项时不获取任何数据。表内仍与原版一样使用相邻条目。没有档案时，玩家列表将初始值设为 -1 并跳过该玩家。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/External/gameswf/SwiffPlayer/SwiffPlayer.cpp`

<a id="haptic-threshold-getters-search-only-the-three-threshold-names"></a>

### 触觉反馈阈值的读取函数只查找三个阈值名称

- **原版行为** `HapticSettings` 的 20 个阈值读取函数，例如 `getPhysicsSOLDIERTransition`（`SwiffPlayer.dll` `0x1003A570`），将名称与表中 13 个各占 28 字节的槽位逐一比较（上限 `0x16C` 位于 `0x1003A5DE`），但该表实际只含三个字符串（`0x100F3870`）。写入函数则查完三个就停止。其他名称还会与十个无关的全局数据槽位比较，一旦匹配，就将 3 至 12 的索引传给 `HapticSettings`。尚未在随游戏发布的菜单中观测到。
- **OpenBF2** 读取和写入函数都只查找这三个名称。其他名称得到 -1，即原版未找到匹配项时传入的级别。这三个名称的行为与原版相同。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/External/gameswf/SwiffPlayer/SwiffNativesRecovered.inl`

<a id="a-command-line-join-uses-the-password-value"></a>

### 命令行加入服务器时使用 +password 的值

- **原版行为** `BF2Engine::joinServer`（`BF2.exe` `0x405C10`）用菜单中的加入密码覆盖 `GSPassword` 设置，此设置此前由 `+password` 填入（`0x405D80` 至 `0x405DA7`）。只有菜单中的密码对话框会设置加入密码。原生函数 `joinCommandlineServer`（`SwiffPlayer.dll` `0x1004D740`）和随游戏发布的菜单影片都没有将命令行密码复制过去，因此 `+password` 会在通过 `+joinServer` 启动时丢失。尚未在原版复现被设有密码的服务器拒绝加入的情形。
- **OpenBF2** 原生函数 `joinCommandlineServer` 在加入前检查菜单中的加入密码，若为空就复制命令行密码。菜单中输入的密码仍优先。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/External/gameswf/SwiffPlayer/SwiffPlayer.cpp`、`Code/BF2/Game/Main/BF2Engine.cpp`

<a id="joining-without-a-cd-key-disconnects-instead-of-crashing"></a>

### 没有 CD 密钥时加入服务器会断开连接，避免崩溃

- **原版行为** `GameClient::handleChallenge`（`BF2.exe` `0x4D1CF0`）先转换保存的 CD 密钥，再检查结果。即使密钥为空，`translateCdKey`（`0x59F6A0`）仍会对它执行保护操作。`protect` 不为空字符串分配数据块，`writeHex` 却会通过空数据块指针读取（`0x5B040B`）。客户端收到首次质询时就发生异常，无法进入自身以原因码 7 断开连接的逻辑。依据来自二进制镜像，现象见于重建版 macOS 客户端，未经原版运行验证。
- **OpenBF2** 密钥为空时 `translateCdKey` 返回空字符串，从而触发 `handleChallenge` 已有的空密钥检查，客户端以原因码 7 断开连接。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Game/MatchMaking/Client/CdKeyStore.cpp`、`Code/Tests/macos_protected_data/protected_data_check.cpp`，[#59](https://github.com/kr4uzi/OpenBF2/issues/59)

<a id="activating-a-profile-without-characters-does-not-read-an-unconstructed-value"></a>

### 激活没有角色的档案时不再读取未构造的值

- **原版行为** `PlayerProfile::activateFirstCharacterProfile`（`BF2.exe` `0x7C0510`）未经判空便取得角色映射表的第一个节点，并将其值的名称传给查找函数。没有角色时，该节点是映射表的头节点，其值从未构造。调用方（`0x7BFCA0`，在还原源码中为 `Profile.activatePlayerProfile` 命令）会对找到的任何档案调用此函数，包括没有角色的档案。未在原版运行验证。
- **OpenBF2** 没有角色时传入空名称，查找不到匹配项，因而清除活动角色。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Menu/ProfileConsoleBindings.cpp`

<a id="the-spawn-map-node-initializes-the-flag-its-update-reads-first"></a>

### 出生地图节点初始化更新时首先读取的标志

- **原版行为** `Bf2MenuMapNode` 的构造函数（`BF2.exe` `0x780180`）从不写入 `+0x68D` 处的字节，但 `update` 在自行写入前就检查该字节（`0x77C48F`）。只有派生的小地图节点构造函数会将它清零。节点内存由 `bf_malloc` 分配，不会清零，原版就直接使用这块内存的残值。在 macOS 移植版中观察到，非零字节会使首次出生界面的地图始终保持小地图尺寸，缺少 DONE/SUICIDE 一行。原版未验证。
- **OpenBF2** 构造函数将该字节设为 false，与派生的小地图节点构造函数写入的值相同。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Menu/Bf2MenuMapNode.cpp`、`Code/BF2/Menu/Bf2MenuMapNode.h`

<a id="map-icons-are-drawn-for-texture-handles-with-the-top-bit-set"></a>

### 纹理句柄最高位置位时仍绘制地图图标

- **原版行为** `Bf2MenuMapNode::paintMapIcon`（`BF2.exe` `0x7746E0`）和对应的小地图版本（`0x7CF020`）将纹理句柄当作 32 位有符号数，若 `<= 0` 就直接返回，跳过绘制。句柄是纹理对象的地址（`Ref2System::loadTexture`，`0x7AD240`），而 `BF2.exe` 支持大地址，因此超过 2 GB 的地址会被视为无纹理。上游报告内存占用高时地图图标会消失，尚未复现。
- **OpenBF2** 两个函数都将句柄视为与指针等宽的无符号值，仅在其为 0 时直接返回。其他句柄检查，例如收集战略对象图标时的检查，仍按有符号值处理。
- **适用范围** 所有平台的客户端。两种检查仅对不小于 0x80000000 的 32 位句柄有差异。x86 客户端链接时没有启用大地址支持，64 位地址最高位也不会置位，因此目前用本源码树构建的所有客户端表现都没有变化。
- **源码与依据** `Code/BF2/Menu/Bf2MenuMapNode.cpp`、`Code/BF2/Menu/Bf2MiniMenuMapNode.cpp`，来自拉取请求 [B2BF/OpenBF2 #36](https://github.com/B2BF/OpenBF2/pull/36)

<a id="hudchataddplayermessage-drops-a-chat-message-that-has-no-player"></a>

### HudChat::addPlayerMessage 丢弃没有关联玩家的聊天消息

- **原版行为** `HudChat::addPlayerMessage`（`BF2.exe` `0x79F3E0`）只在查询玩家是否被忽略时（`0x79F3EF`）检查玩家指针是否为空，随后无条件调用玩家的 `getName`（`0x79F442`），所以没有关联玩家的消息会导致客户端崩溃。`HudChat::addMessage` 在消息类型为 1 时传入空玩家指针（`0x79E7D0`），尚未确认实际游戏能否进入这一分支或其他调用路径。
- **OpenBF2** 函数入口即丢弃没有关联玩家的消息。有关联玩家时行为不变。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Menu/HudChat.cpp`，[#30](https://github.com/kr4uzi/OpenBF2/issues/30)

<a id="incoming-voice-datagrams-shorter-than-their-trailer-are-rejected"></a>

### 拒绝长度不足以容纳尾部字段的入站语音数据报

- **原版行为** `BF2VoipClient::handleIncoming`（`BF2.exe` `0x451640`）从 `packet + length - 2` 读取发送方 ID，从再往前两个字节的位置读取帧戳。`VoipClient::handleIncoming`（`0x736F60`）以相同方式读取一个双字和一个字。两者都不检查长度，而接收循环会将所有至少一个字节的数据报交给它们。数据报长度小于各自尾部所需的 4 或 6 个字节时，读取就会越过接收缓冲区的起点，长度为零或负数的载荷也可能被交给播放逻辑。
- **OpenBF2** 两个解析器都会先检查数据报长度是否大于尾部长度、编解码器帧大小是否为正，以及载荷能否恰好分成整数个帧。任一条件不满足，都会在接触数据包之前返回 false。拒绝数据报时不改动发送方输出，也不通知播放模块或 HUD。携带完整帧的数据报仍按原方式解析。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Game/VoipClient/BF2VoipClient.cpp`、`Code/BF2/Game/VoipClient/VoipClient.cpp`、`Code/Tests/voip_client_runtime.cpp`，[#26](https://github.com/kr4uzi/OpenBF2/issues/26)

<a id="microphone-source-selection-sizes-its-value-buffer-by-items-and-channels"></a>

### 选择麦克风输入源时按选项数和声道数分配值缓冲区

- **原版行为** 将麦克风设为录音源的混音器代码（`BF2.exe` `0x735EA0`）为每个 MUX 选项分配一个 4 字节的条目，不检查分配结果，就将缓冲区传给 `mixerGetControlDetails`，请求 `cChannels * cMultipleItems` 个条目。除非控件对各声道统一设置，否则 `cChannels` 等于线路声道数。对于多声道线路上各声道独立的 MUX 控件，API 可能写到已分配区域之外。尚未在硬件上复现。
- **OpenBF2** 查询值时按选项数与声道数的乘积分配条目，分配失败则返回 false。随后查询列表文本用的缓冲区仍按原版大小分配，每个选项一个条目。
- **适用范围** Windows x86 和 x64 客户端。macOS 混音器后端没有 MUX 控件，Linux 没有混音器，均不会执行这次分配。
- **源码与依据** `Code/BF2/Game/VoipClient/VoipMixer.cpp`

<a id="server-logo-urls-cannot-leave-the-logo-cache"></a>

### 将服务器徽标 URL 的文件操作限制在徽标缓存目录内

- **原版行为** `ServerLogoManager::parseUrl`（`BF2.exe` `0x4C3550`）以 `/` 拆分徽标 URL，将每段都视为缓存路径的一部分，没有检查 `..` 或反斜杠。`ServerLogoManager::download`（`0x4C3120`）忽略 parseUrl 的返回值（调用点 `0x4C3164`），删除 `<home>\LogoCache\<directory><file>`，逐级创建目录，再将该 URL 的内容下载到其中。因此，服务器的赞助商或社区徽标 URL 可能导致删除和写入缓存文件夹外的文件。赞助商徽标甚至会在服务器浏览器中选中该服务器时就触发此行为（Luigi Auriemma，《Refractor 2 Client URL Directory Traversal》，bf2urlz，2010 年，针对 1.50 版报告）。
- **OpenBF2** 如果 URL 中有某一段仅含点和空格，或包含反斜杠或控制字符，parseUrl 就会拒绝该 URL。遇到被拒绝的 URL，download 在操作任何文件之前返回 false，getCachedPath 也照旧拒绝，因此不会显示徽标。其他 URL 的拆分与缓存方式不变，仍允许冒号（`host:port`）。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Menu/ServerLogoManager.cpp`、`Code/Tests/server_logo_url_runtime.cpp`

<a id="groundeffectbundle-plays-the-effect-of-the-ground-material-it-hits"></a>

### GroundEffectBundle 根据命中的地面材质播放效果

- **原版行为** GroundEffectBundle（原版中为坦克和火炮炮管上的 `geb_tank`，材质 66）在启动时向自身下方发射长度为 `maxTriggerDistance` 米的射线，查出命中物体表面或地形的材质（`BF2.exe` `0x646B60`，ELF `0x8202AB0`），但随后却向材质管理器请求单元格（自身材质，0）的效果（`BF2.exe` `0x646D05` 至 `0x646D1D`，ELF `0x8202CF6` 至 `0x8202D1F`）。因此，它始终播放该单元格对应的效果（原版为 `e_geb_tank_generic`），尽管 `materialManagerSettings.con` 已在单元格（66，n）中为水、沙、砾石、土、泥和树叶分别设定了效果。Project Reality 的一位模组开发者在 [B2BF#93](https://github.com/B2BF/OpenBF2/issues/93) 中报告了原版的这一问题。
- **OpenBF2** 查询单元格（自身材质，命中材质）。命中 Soldier 时，命中材质仍为 -1。与所有缺少专属单元格的材质一样，它会回退到（自身材质，0），因此这类命中播放的效果与原版相同。
- **适用范围** 所有平台的客户端。专用服务器从不创建该对象。
- **源码与依据** `Code/BF2/Game/Objects/Fx/GroundEffectBundle.cpp`

<a id="the-kit-shown-on-the-spawn-screen-is-requested-with-the-spawn"></a>

### 发送出生请求时一并请求出生界面显示的装备包

- **原版行为** 出生界面会跨回合、跨服务器保留上次选中的装备包（`HudKitSelection` 在 `BF2.exe` `0x7A1E10` 处重置时仍保留该选择），加入后仍显示为已选中，但服务器为新玩家分配的是 2 号装备包（`ServerGameLogic::_createPlayer`，Linux ia-32 服务器 `0x8101400`）。只有点击装备包（`HudKitSelection::selectKit`）或死亡后（`BF2HudManager::onSpawn`，`0x751560`）才会发送装备包选择。出生按钮（`BF2HudManager::setDone`，`0x74F180`）只发送出生组。因此，加入后首次出生用的是 2 号装备包，界面却可能显示其他装备包。已用原版客户端在原版和 OpenBF2 服务器上复现（[B2BF/OpenBF2 #34](https://github.com/B2BF/OpenBF2/issues/34)）。
- **OpenBF2** `setDone` 发送出生组之前，先用界面显示的装备包调用 `selectKit`。与点击操作一样，仅当玩家当前装备包与所选项不同时才发送请求，并带上玩家为该装备包选定的解锁等级。
- **适用范围** 所有平台的客户端。
- **源码与依据** `Code/BF2/Menu/BF2HudManager.cpp`

<a id="server"></a>

## 服务器

<a id="ai-radio-messages-consume-one-allowance"></a>

### 每条 AI 无线电消息只扣一次配额

- **原版行为** `GameServer::radioMessageFromPlayer` 在机器人提交消息时计数一次（BF2.exe `0x4C4FA8`，Windows 专用服务器 `0x443270`，Linux ia-32 `0x080AD2F0`），随后用该机器人自己的连接 ID 转发。`playerMessageEvent` 又计数一次（`0x4C8E9D`、`0x445F3D`、`0x080AEBE4`）。因此一条消息会消耗两个单位的配置配额。AI 直接发送事件的路径只在转发时计数。
- **OpenBF2** 通过玩家路径提交时，只检查 AI 发送方当前是否被禁言，不增加计数。转发已接受的消息时计数一次。
- **适用范围** 所有平台上服务器端的 AI 无线电消息提交逻辑。
- **原版客户端** 真人玩家的计数方式、无线电事件 ID、频道、载荷和线上传输格式均不变。未修改的客户端收到的无线电消息相同，机器人在发送配置所允许的消息条数后才达到上限。
- **源码与依据** `Code/BF2/Game/GameServer/GameServer.cpp`。

<a id="the-dedicated-server-rejects-ghost-updates-sent-by-a-client"></a>

### 专用服务器拒绝客户端发送的幽灵对象更新

- **原版行为** 专用服务器和客户端的 `GhostManager::processReceivedPacket` 实现相同（Linux ia-32 服务器 `0x8098780`，`bf2_w32ded.exe` `0x557F20`）。数据包的幽灵对象标志位置位时，它会存储发送方的逻辑帧编号，读取受控对象状态，最多解码 255 条幽灵对象记录。`readData` 将这些记录交给 `NetworkManager::setNetUpdate` 和 `disableObject` 处理。因此，修改过的客户端能向服务器传入对象状态。尚无复现记录。
- **OpenBF2** 在专用服务器构建中，幽灵对象标志位置位会使 `processReceivedPacket` 在解码或应用任何内容之前失败，服务器随即断开与该端的连接。只有一位、表示「无幽灵对象」的块仍按原样接受。客户端构建也能承载本地游戏，继续使用原版函数实现。
- **适用范围** 所有平台的专用服务器。
- **原版客户端** 原版客户端向远程服务器发送数据时从不将幽灵对象标志位置位。在 `BF2.exe` 中，`GhostManager::transmit`（`0x5BBB10`）只有在存在受控对象状态或待发送的幽灵对象时才会将该位置位，而只有 `GameServer` 和 `ServerConnection` 的代码会提供这些内容（即 `0x5B7390` 和 `0x5BAE70` 的调用方）。客户端加入时创建的连接两者都得不到，因此始终发送仅占一位的空块。
- **源码与依据** `Code/BF2/Game/Common/GhostManager.cpp`，[B2BF/OpenBF2 #1](https://github.com/B2BF/OpenBF2/issues/1)

<a id="the-linux-server-keeps-command-line-arguments-that-contain-spaces"></a>

### Linux 服务器保留包含空格的命令行参数

- **原版行为** Linux 服务器的 `main` 使用单个空格连接 `argv[1..]`，不加引号（Linux ia-32 服务器 `0x8052C70`）。选项解析器遇到未加引号的值时读到下一个空白字符，遇到带引号的值时读到结束引号（`SimpleParser::getKey`，`0x814A5F3`）。因此在 shell 中用引号括起的含空格路径仍会在空格处被截断，只有参数本身包含引号才能正常工作。这仅影响 Linux 镜像，Windows 服务器从 `WinMain` 获取命令行。
- **OpenBF2** Linux 入口点仅对原版会截断的参数在拼接前加上引号。具体条件为参数的空白字符后还有文本，参数不含选项词元（一个 `+`、名称，随后为空白字符或参数结尾），并且该参数和之前的参数都不含引号字符。在同样的引号条件下，空参数或全为空白的参数只要不是唯一的参数，就写成 `""`。这样既能按原版解析为空值，也能在 macOS 和 Linux 客户端从游戏内重启、再次拆分已存命令行时保留。其他参数均原样拼接，包括仅在末尾含空白的参数。因此，原版能处理的写法都仍按原版命令行解析，例如参数自带引号或一个参数包含多个选项。值末尾的空白也仍像原版一样被截去。含空白的值若包含选项词元，或之前有参数带引号字符，仍会像原版一样被截断。重启时仍有两种情况可能改变解析结果。其一是参数包含引号字符，拆分时会按 `CommandLineToArgvW` 的规则处理。其二是一个参数既包含选项，又包含表示空值的空白，例如将 `+password  +port 1` 整体作为一个参数传入。得益于「超过 255 个字符的选项值不再使解析器缓冲区溢出」这一修复，长度超过 255 个字符的值可以完整传入。`bf2_command_line_join_check` 通过还原的解析器将解析结果与原版命令行做比较，在 macOS 上还比较重启前后的往返结果。未在服务器或客户端上运行验证。
- **适用范围** Linux 服务器和使用同一入口点的 macOS 服务器。该辅助函数还用于没有原版对应实现的入口点，包括 macOS 和 Linux 客户端，以及重建版 Windows 控制台入口。
- **原版客户端** 此改动仅影响服务器进程读取自身命令行的方式。线上传输和客户端依赖的行为均不变。
- **源码与依据** `Code/BF2/Game/Main/BF2.cpp`、`Code/BF2/Game/Main/CommandLineJoin.h`、`Code/Tests/command_line_join_runtime.cpp`

<a id="client-and-server"></a>

## 客户端和服务器

<a id="windows-computer-names-keep-all-15-characters"></a>

### Windows 计算机名完整保留 15 个字符

- **原版行为** 传给 `GetComputerNameA` 的容量为 15（`BF2.exe` `0x004C4717`、`0x004C471E`，`bf2_w32ded.exe` `0x004428D0`，写入容量的位置为 `0x004428EF`）。15 个字符的计算机名加上终止符需要 16 字节，所以调用失败，缓存的名称变成 `"unknown"`（`BF2.exe` `0x004C4728` 至 `0x004C4740`）。若未配置服务器名称，`getServerName` 就会生成 `"BF2 server on unknown"`（`bf2_w32ded.exe` `0x0054D250`）。`SwiffHost::getComputerName` 也会对外提供缓存的名称。
- **OpenBF2** 传入缓冲区的完整容量 255 字节，保留全部 15 个字符。查询失败时仍将 `"unknown"` 写入缓存。
- **适用范围** Windows 客户端和服务器。
- **原版客户端** 默认服务器名称文本包含实际计算机名。已配置的服务器名称、协议字段、文件格式和游戏行为均不变。显式配置服务器名称时，原版客户端本就可以接受相同文本。
- **源码与依据** `Code/BF2/Core/SystemInfo.cpp`、`Code/BF2/Game/Utility/BuildNrUtil.cpp`、`Code/BF2/Menu/SwiffHost.cpp`

<a id="distributed-lightmap-jobs-start-numbering-at-zero"></a>

### 分布式光照贴图任务从零开始编号

- **原版行为** `DistributedLightRenderer` 的构造函数未写入位于 `+0x08` 的任务计数器（`BF2.exe` `0x46C350`，Linux ia-32 服务器 `0x080C15A0`、`0x080C1C20`）。首次读取出现在 `addObjectToJobQueue` 中（`BF2.exe` `0x46C20A`，Linux `0x080C2946`）。旧值用作入队工作项的 ID，随后计数器递增。因此首个光照贴图任务的编号取决于堆内存中的残值。尚未在原版光照贴图渲染集群中复现。
- **OpenBF2** 将计数器初始化为 0，每个新渲染器都从 0 开始为任务编号。
- **适用范围** 所有平台的客户端构建中，用于光照贴图渲染集群的客户端和服务器代码。重建版专用服务器镜像不含该实现，`bf2_w32ded.exe` 中也未识别出对应的构造函数。
- **原版客户端** 该计数器仅供内部队列记账使用。`assignWorkItem`（`BF2.exe` `0x46BA30`，Linux `0x080C3460`）在 4 号数据块中发送对象 ID 或地形块索引，任务 ID 不参与传输。数据块格式和内容均不变。
- **源码与依据** `Code/BF2/Game/DistributedLightRenderer/DistributedLightRenderer.cpp`

<a id="the-material-managers-unwritten-word-starts-at-zero"></a>

### 材质管理器中未赋值的字初始化为零

- **原版行为** `MaterialManager` 的构造函数没有写入 `+0x10` 处的字（Linux ia-32 服务器 `0x0810E480`、`0x0810E540`）。在该镜像的 `MaterialManager` 方法中未发现对该字的读取，因此无法确认最先使用它的代码，亦无证据表明它会引起游戏故障。Windows 的布局不同，`BF2.exe` `0x63C340` 和 `bf2_w32ded.exe` `0x5ED190` 在 `+0x10` 处初始化一个映射表的计数（`0x63C379`、`0x5ED1C9`），没有识别出相应的独立标量。
- **OpenBF2** 将保留的成员 `m_unknown10` 初始化为 0，避免其值不确定。其用途仍然未知，目前未证实存在可观察的行为变化。
- **适用范围** 所有平台的客户端和服务器。
- **原版客户端** 重建版源码树中没有代码读取该成员。材质选择、碰撞属性、保存的材质数据和网络消息均不变。
- **源码与依据** `Code/BF2/Physics/MaterialManager.cpp`

<a id="the-spawn-managers-unwritten-words-start-at-zero"></a>

### 出生管理器中未赋值的字初始化为零

- **原版行为** `SpawnManager` 的构造函数没有写入 `+0x14` 和 `+0x24` 处的字（Linux ia-32 服务器 `0x081124F0`、`0x081126B0`）。在该镜像的 `SpawnManager` 方法中未发现对这两个字的读取，因此无法确认最先使用它们的代码，亦无证据表明它们会引起游戏故障。Windows 构造函数（`BF2.exe` `0x6599A0`，`bf2_w32ded.exe` `0x611EE0`）使用不同的容器布局。出生组映射表始于 `+0x14`，映射 ID 表始于 `+0x24`，位于 `+0x20` 的组 ID 计数器从 1 开始。未识别出相应的独立标量。
- **OpenBF2** 将保留的成员 `m_unknown14` 和 `m_unknown24` 初始化为 0，避免其值不确定。两者用途仍然未知，目前未证实存在可观察的行为变化。独立的组 ID 计数器仍从 1 开始。
- **适用范围** 所有平台的客户端和服务器。
- **原版客户端** 重建版源码树中没有代码读取这些成员。出生组的分配、选择和复制均保持不变，包括发送给原版客户端的组 ID。
- **源码与依据** `Code/BF2/Game/GameLogic/SpawnSystem/SpawnManager.cpp`

<a id="option-values-longer-than-255-characters-no-longer-overrun-the-parsers-buffer"></a>

### 超过 255 个字符的选项值不再使解析器缓冲区溢出

- **原版行为** `SimpleParser::getKey` 在无引号和有引号的分支中都用 `strncpy` 将选项值复制到 256 字节的栈缓冲区，未按容量限制复制长度，复制完再写入终止符（Linux ia-32 服务器 `0x814A4F0`，缓冲区位于 `ebp-0x128`，复制位置为 `0x814A62B` 和 `0x814A6D0`。`BF2.exe` `0x45CB80`，复制位置为 `0x45CD4F` 和 `0x45CCCF`。`bf2_w32ded.exe` `0x43FB70`，复制位置为 `0x43FD6A` 和 `0x43FCDD`）。超过 255 个字符的值会越过缓冲区，写入栈帧的其他区域。在 Linux 镜像和 `BF2.exe` 中会写入后面的局部变量、保存的寄存器和返回地址。在 `bf2_w32ded.exe` 中首先写入栈安全 Cookie，函数返回前会比较该值（`0x75663F`，未查阅不匹配时的执行路径）。解析器读取进程命令行（`BF2Engine::parseParameters`，Linux ia-32 服务器 `0x8131EC0`，`BF2.exe` `0x409CA0`），在 `BF2.exe` 中还会读取菜单事件 5 的文本（`0x40BE55`），该文本由菜单发送并写入 `CommandLine.cmd`（`0x493B90`）。尚未在原版复现。
- **OpenBF2** `getKey` 直接从字符串本身取得值，省去缓冲区。与原版一样，值在首个 NUL 处结束，因此不超过 255 个字符的值与原版结果相同，更长的值则完整传入。查找选项、有引号分支中查找结束引号的逻辑，以及失败后保留已找到的选项 ID 的路径均不变。`bf2_command_line_join_check` 对不超过 255 个字符的值，将该函数与原版函数模型比较，同时在两个分支中都检查长度为 256、1000 和 4096 个字符的值。未在服务器或客户端中运行验证。
- **适用范围** 所有平台的客户端和服务器。
- **原版客户端** 仅影响进程读取自身命令行和客户端读取菜单提供的命令行。线上传输不变。
- **源码与依据** `Code/BF2/Game/Utility/SimpleParser.cpp`、`Code/Tests/command_line_join_runtime.cpp`

<a id="player-actions-received-before-the-connection-has-a-player-are-dropped-bf2null"></a>

### 丢弃连接绑定玩家前收到的玩家操作（BF2NULL）

- **原版行为** `PlayerActionManager::processRcvdPlayerActions` 只检查数量就解引用玩家指针（`bf2_w32ded.exe` `0x616F9F`，Linux ia-32 服务器 `0x809D9BD`），尽管调用方才刚刚对同一指针判过空（Linux ia-32 服务器 `0x809DAF1`）。客户端在连接尚未绑定玩家时发送操作块会导致服务器崩溃，见 BF2NULL 通告（[B2BF/OpenBF2 #27](https://github.com/B2BF/OpenBF2/issues/27)）。尚未复现崩溃。
- **OpenBF2** 未绑定玩家时丢弃收到的操作。函数返回 false，调用方忽略该返回值，已接收输入的最高序号保持不变。
- **适用范围** 所有平台的客户端和服务器。
- **原版客户端** 线上传输不变。仍按原方式从数据包读取操作块，之后也不会断开连接。此修复只影响原版服务器会崩溃的路径，原版客户端在没有玩家时也不会发送操作块，因此没有正常运行的会话依赖旧行为。
- **源码与依据** `Code/BF2/Game/Common/PlayerActionManager.cpp`，[B2BF/OpenBF2 #27](https://github.com/B2BF/OpenBF2/issues/27)

<a id="data-block-announcements-above-1-mib-are-refused"></a>

### 拒绝声明长度超过 1 MiB 的数据块

- **原版行为** `DataBlockManager::newDataBlock` 只确认没有正在处理的数据块，就按对端声明的 32 位长度分配内存（Linux ia-32 服务器 `0x808C7E0`，`new[]` 位于 `0x808C837`，`BF2.exe` `0x679C30` 和 `bf2_w32ded.exe` `0x617B80` 也相同）。`DataBlockEvent::deSerialize`（Linux ia-32 服务器 `0x806F9F0`）读取该长度时不检查范围，因此任何已连接的对端都能使接收方（包括服务器）尝试分配最多 4 GB 内存。
- **OpenBF2** `newDataBlock` 拒绝大于 `0x100000` 的长度，处理方式与已有数据块正在处理时一致。不分配内存，后续由 `addDataChunk` 丢弃该块的分片，连接保持打开。每个进程只记录首次拒绝。
- **适用范围** 所有平台的客户端和服务器。
- **原版客户端** 上限只适用于对端向接收方声明的数据块。原版客户端向服务器发送两类数据块，即客户端信息记录和远程控制台文本，两者都远小于 1 MiB。服务器发送的内容不变。发送方行为根据还原的客户端源码确定，未在已加入服务器的会话中测量。
- **源码与依据** `Code/BF2/Game/Common/DataBlockManager.cpp`、`Code/BF2/Game/Common/DataBlockManager.h`、`Code/Tests/datablock_cap_runtime.cpp`，[#30](https://github.com/kr4uzi/OpenBF2/issues/30)

<a id="game-event-readers-keep-wire-lengths-and-counts-inside-their-buffers"></a>

### 游戏事件读取器按缓冲区容量限制网络传入的长度和数量

- **原版行为** 七个 `deSerialize` 函数直接信任网络传入的长度或数量（以下地址均来自 Linux ia-32 服务器）。`PostRemoteEvent` `0x8077A70` 将最多 255 字节读入 52 字节的缓冲区。`ChangeSquadNameEvent` `0x806B500` 和 `ChallengeEvent` `0x806A870` 分别将最多 255 字节读入 32 和 16 字节的缓冲区，随后还写入一个 NUL。`StringBlockEvent` `0x807D530` 和 `DataBlockEvent` `0x806F9F0` 将最多 255 字节读入 63 字节的缓冲区。`PythonCommandEvent` `0x8078270` 将最多 15 个值读入仅容纳 4 个值的缓冲区。`ChangePlayerNameEvent` `0x806B0A0` 未强制写入终止符。`BF2.exe` 行为相同。
- **OpenBF2** 各读取器最多只存储缓冲区能容纳的数据，跳过多余的位以保持后续事件对齐，并为名称补上终止符。长度合规的事件仍按原方式读取，线上传输格式不变。
- **适用范围** 所有平台的客户端和服务器。哪一端接收事件，就由哪一端执行对应的读取器。
- **原版客户端** 读取器只在事件携带的数据超出缓冲区容量时才表现出差异。原版构造函数会限制发送的数据量，小队名和玩家名最多为 31 个字符加一个终止符，分片最多 63 字节，命令值最多 4 个（依据 `BF2.exe` 和 Linux 服务器）。`PostRemoteEvent` 的构造函数没有上限，但超过 52 字节的载荷会覆盖发送方自己的计数字节。因此原版客户端从不会发送这种事件，收到的内容也不变。未与原版客户端联机验证。
- **源码与依据** `Code/BF2/Game/Common/GameEvent.cpp`、`Code/BF2/Game/GameEvents/ChangeSquadNameEvent.cpp`、`Code/BF2/Game/GameEvents/StringBlockEvent.cpp`、`Code/BF2/Game/GameEvents/ChangePlayerNameEvent.cpp`、`Code/BF2/Game/GameEvents/ChallengeEvent.cpp`、`Code/BF2/Game/GameEvents/DataBlockEvent.cpp`、`Code/BF2/Game/GameEvents/PythonCommandEvent.cpp`

<a id="the-server-refuses-a-kit-the-players-team-does-not-have"></a>

### 服务器拒绝玩家所在阵营没有的装备包

- **原版行为** `GameServer::handleNetworkEvent` 通过掩码将客户端请求的装备包编号限制在 0 到 15（Linux ia-32 服务器 `0x80AC894`），`ServerGameLogic::selectKitAndUnlockLevel`（`0x80FBDA0`）不加检查就将它保存。原版地图为每个阵营注册的装备包编号为 0 到 6。下次出生时，`ServerGameLogic::spawnPlayer` 找不到该阵营与编号对应的装备包，就会触发错误「TBM: Unable to create the requested kit!」（`0x8100370`）。一旦输出 Error，进程就会结束。尚未复现。`bf2_w32ded.exe` 同样不经检查就保存装备包（`selectKitAndUnlockLevel` `0x4543E0`，与 Linux 镜像相同，虚表槽位紧接在 `selectTeam` 后面）。尚未查阅其请求掩码处理和 `spawnPlayer`。
- **OpenBF2** `selectKitAndUnlockLevel` 仅在玩家所在阵营编号为 0 到 2，且在 `spawnPlayer` 所读取的同一个装备包映射表中为该阵营注册了所选装备包时才保存请求。否则不保存任何内容并返回 false，原有装备包和解锁等级不变。接受的请求仍按原版方式保存。
- **适用范围** 所有平台上承载游戏会话的客户端和服务器。
- **原版客户端** 线上传输不变。未修改的客户端只发送其阵营 HUD 提供的装备包，1.50 版两个阵营的编号都是 0 到 6。服务器按自身记录的阵营进行检查，因此仍会照常接受。只有在请求玩家所在阵营没有的装备包时才会被拒绝，这需要使用修改过的客户端，或使用各阵营装备包列表有差异的模组。原版在这种情况下会于下次出生时结束进程。
- **源码与依据** `Code/BF2/Game/GameLogic/ServerGameLogic.cpp`，源自 [B2BF/OpenBF2 #9](https://github.com/B2BF/OpenBF2/issues/9)

<a id="the-server-refuses-a-team-outside-0-to-2"></a>

### 服务器拒绝 0 到 2 以外的阵营编号

- **原版行为** `GameServer::handleNetworkEvent` 将客户端请求的 32 位阵营编号（Linux ia-32 服务器 `0x80AC7F8`）传给 `ServerGameLogic::selectTeam`（`0x80FBC40`，`bf2_w32ded.exe` `0x455900`），`Player::setTeam`（`0x80F3410`）则会保存任意值。玩家更新时发送的值为阵营编号加 1，范围为 0 到 3。超出范围时，写入器会触发错误「(fatal error) Value out of bounds」（IO/BitStream.inl 第 59 行，`Player::getNetUpdate` `0x80EEA74`、`0x80F02AA`）。阵营 -1 可以通过更新，但尝试出生时（例如使用出生界面重置后的出生组 -1），会调用 `ScoreManager::getTeamScore`（`0x8107890`）查询该阵营的分数。该函数对 1 和 2 以外的所有阵营都会触发错误「TBM: Incorrect team number」。一旦输出 Error，进程就会结束。尚未复现。未查阅 Windows 服务器的更新写入器。
- **OpenBF2** 若阵营编号小于 0 或大于 2，`selectTeam` 会在任何更改发生之前返回 false，不切换阵营、不通知 Python，也不发送纠正事件。编号 0 到 2（包括阵营 0）按原版方式处理。
- **适用范围** 所有平台上承载游戏会话的客户端和服务器。
- **原版客户端** 线上传输不变。原版客户端仅通过 `HudKitSelection::selectTeam`（`BF2.exe` `0x7A2180`）请求阵营，不会发送 -1 或当前阵营编号。原版出生界面请求的是阵营 1 和 2（`spawnManager.setPlayerTeam 1` 和 `2`，见 `HudElementsSpawn.con`）。只有修改客户端或在控制台输入带有其他值的这条命令，才可能请求其他编号。每个被拒绝的值都会使原版服务器在下一次玩家更新或尝试出生时触发上述错误之一。只有实际输出 Error 才会结束进程（`Debug::~Debug`，Linux ia-32 服务器 `0x83C0580`，仅在输出消息的路径调用 abort）。尚未检查原版服务器默认过滤设置是否会输出这些错误，也未检查玩家能否在原版控制台输入这条命令。
- **源码与依据** `Code/BF2/Game/GameLogic/ServerGameLogic.cpp`、`Code/Tests/gamelogic_registries_runtime.cpp`

<a id="the-server-refuses-a-squad-request-for-another-team"></a>

### 服务器拒绝针对其他阵营的小队请求

- **原版行为** `JoinSquadEvent::executeServer` 将数据包中的阵营字节传给 `SquadManager::addToSquad`（Linux ia-32 服务器 `0x8075270`），`addToSquad`（`0x811CC20`）直接在该阵营中查找小队，没有与玩家的阵营比较。`ChangeSquadNameEvent::executeServer`（`0x806B7A0`）同样会重命名数据包所指阵营的小队，并让 `setSquadName` 将指定玩家加入该小队。因此，请求另一阵营的小队会将玩家加入其成员集合，但 `Squad::addToSquad`（`0x81198F0`）只设置玩家的小队编号，于是客户端会将该玩家显示在其所属阵营的同号小队中。当该小队没有玩家时，还会让其成为队长。之后移除玩家时会在玩家所属阵营的小队中操作，`removeFromSquad`（`0x811CF50`）找不到该玩家就返回。因此，另一阵营的小队会一直保留一个实际不属于它的成员，甚至在该玩家离开服务器之后也是如此。`setSquadName` 拒绝已有成员的小队，而重置回合会保留成员，所以直到服务器重启，该小队都无法再创建。客户端每次提供的又都是同一个小队，即编号最小的无玩家小队。这可能是「某些回合切换后无法创建小队」（[B2BF/OpenBF2 #37](https://github.com/B2BF/OpenBF2/issues/37)）的原因。客户端发送的是自己所知的阵营，在阵营变更（例如自动平衡调队）尚未传到客户端时，这个信息就已过时。尚未在原版复现。
- **OpenBF2** 两个处理函数都会在待加入的玩家存在且所属阵营与数据包指定的阵营不同时忽略请求。针对玩家所属阵营的请求按原版方式处理。
- **适用范围** 所有平台上承载游戏会话的客户端和服务器。
- **原版客户端** 线上传输不变。未修改的客户端会指定自身所属阵营（`HudSquad::joinSquad`、`BF2HudManager::createSquad`），因此其请求仍按原方式处理。只有使用过时或其他阵营信息的请求会被丢弃。此时客户端与其他被拒绝加入的情形一样，仍在小队之外，可以再次请求。
- **源码与依据** `Code/BF2/Game/GameEvents/JoinSquadEvent.cpp`、`Code/BF2/Game/GameEvents/ChangeSquadNameEvent.cpp`

<a id="only-the-squad-leader-is-told-that-a-member-left"></a>

### 仅向小队长显示成员离队通知

- **原版行为** 玩家离开小队时，`Squad::removeFromSquad` 向包括离队者在内的全体成员发送 HUD 事件 21（Linux ia-32 服务器 `0x8119D00`）。客户端的处理函数向同一阵营中已加入小队且并非离队者的所有接收者显示「#PLAYERNAME# has left your squad」（`BF2.exe` `0x75B0FE` 至 `0x75B176`）。因此，所有剩余成员都会收到通知，尽管只有队长需要这条消息（[B2BF/OpenBF2 #80](https://github.com/B2BF/OpenBF2/issues/80)）。BF2142 只通知队长。
- **OpenBF2** 服务器仅向离队者和小队长发送事件 21。客户端也只在本地玩家为小队长时显示该文本，因此连接原版服务器时也有相同行为。队长离队时，其他人都不会收到事件 21。成员随后仍会照常收到新队长事件（HUD 24）。踢人事件（HUD 20）仍发送给所有成员。
- **适用范围** 所有平台的客户端和服务器。
- **原版客户端** 事件 21 在其他成员的客户端上没有其他作用。`BF2HudManager` 是唯一的接收方，事件针对其他玩家时只会添加一行聊天文本（小队列表由各玩家自身的小队字段构建）。离队者和队长仍会收到该事件，离队者的客户端在收到自身 ID 时会关闭小队视图。因此，连接 OpenBF2 服务器的原版客户端只会少收到这条多余的消息。
- **源码与依据** `Code/BF2/Game/GameLogic/SquadManager/Squad.cpp`、`Code/BF2/Menu/BF2HudManagerHudEvents.cpp`、`Code/Tests/hud_hud_event_runtime.cpp`

<a id="player-names-keep-up-to-27-characters"></a>

### 玩家名最多保留 27 个字符

- **原版行为** 服务器将战队标签、一个空格和昵称拼成加入游戏的玩家名，`GameServer::createPlayerWithValidName` 只保留前 23 个字符（Linux ia-32 服务器 `0x80AFCA0`，常量 `0x17`），`GameServer::changePlayerName` 也是如此（`0x80B3460`）。客户端将标签限制为 6 个字符（`GlobalSettings::getNamePrefix`，`BF2.exe` `0x4B0A00`），GameSpy 唯一昵称最多有 20 个字符（`GP_UNIQUENICK_LEN` 为 21）。因此完整名称最多有 27 个字符，长名称在游戏、计分板和服务器查询中都会丢失末尾部分（[B2BF/OpenBF2 #59](https://github.com/B2BF/OpenBF2/issues/59)）。
- **OpenBF2** 两个函数都最多保留 27 个字符。重名时追加重试后缀 `_<id>`（最长为 `_255`）后，仍在玩家事件可传输的 31 个字符范围内。
- **适用范围** 所有平台上承载游戏会话的客户端和服务器。
- **原版客户端** 线上传输格式不变。`CreatePlayerEvent` 在 32 字节的字段中携带名称（31 个字符和一个终止符，见 Linux ia-32 服务器 `CreatePlayerEvent` 的 serialize 和 deSerialize），`ChangePlayerNameEvent` 最多携带 31 个字符，因此 24 到 27 个字符的名称能完整到达。在接收端，还原的客户端代码使用 `std::string` 存储玩家名，涉及玩家对象、计分板、小队列表、击杀和聊天消息，以及名牌（格式化缓冲区为 4096 字节）。回合结束时的读取器使用 256 字节的缓冲区，PunkBuster 客户端最多复制 32 字节到 33 字节的字段中。没有小于 28 字节的固定缓冲区用于存放玩家名。长名称在计分板和名牌中绘制时可能占用更宽的空间，这点未在原版客户端中检查。
- **源码与依据** `Code/BF2/Game/GameServer/GameServer.cpp`

<a id="content-errors-are-logged-without-ending-the-game"></a>

### 记录资源错误，保持游戏运行

- **原版行为** 有四项资源检查会输出 Error（Debug 类型 6），启用该错误输出时会结束进程。`BundleTemplate::addBundleChilds` 在非专用服务器模式的客户端上报告缺失的子项，但可选的 `S_` 声音除外（`BF2.exe` `0x62892C` 至 `0x6289DA`）。`KitTemplate::addBundleChilds` 会报告任意缺失的子项（`BF2.exe` `0x594A10`，`bf2_w32ded.exe` `0x55CA70`，Linux ia-32 服务器 `0x8185CE0`）。客户端的 `EventManager::postEvent` 各重载和节点的 `postEventNextUpdate` 遇到未注册的类别或 ID 时，在现有豁免规则之外会报告「Attempted use of unregistred event」（`BF2.exe` `0x68DB0E`、`0x68DCCB`、`0x68DE0B`）。`SoldierTemplate::makeScript` 报告「SoldierTemplate doesn't have makeScript implemented. Save failed...」（`BF2.exe` `0x5F4870`，Linux ia-32 服务器 `0x81B8C60`）。这些诊断之后已有相应的控制流程，分别会跳过缺失的子项、分发事件或将其排队，或返回 false 且不写入存档。进程终止会使这些失败处理路径无法完成。没有运行原版游戏复现。
- **OpenBF2** 这些检查仍用原文按 Error 级别写入常规分类日志与控制台，但不调用致命错误处理逻辑。在控制台尚未创建时，消息写入 stderr。整个进程生命周期内抑制重复消息。各模板检查点对每一对父项与缺失子项只报告一次，三个事件检查点对每个事件类别和 ID 组合合计只报告一次，士兵模板按模板名称各报告一次。现有的运行时专用服务器检查、可选声音豁免、事件豁免、子项 ID、分发顺序和保存失败结果均保留。其他 Error 诊断和所有尚未还原的边界都保持原有终止策略。
- **适用范围** 组合对象和事件检查适用于所有平台的客户端。装备包子项和士兵模板保存检查适用于所有平台的客户端及服务器。无平台特例。
- **原版客户端** 只有本地资源诊断发生变化。有效子项、事件载荷、注册项、数据包格式和存档格式均不变。主机按已有失败处理路径跳过不可用的装备包子项，拒绝保存士兵模板时仍返回 false 且不产生输出。客户端消息和协议状态转换均不变。
- **源码与依据** `Code/BF2/Core/ContentError.h`、`Code/BF2/Core/EventManager.cpp`、`Code/BF2/Game/Objects/Base/BundleTemplate.cpp`、`Code/BF2/Game/Objects/Game/KitTemplate.cpp`、`Code/BF2/Game/Objects/Game/SoldierTemplate.cpp`、`Code/Tests/content_errors_runtime.cpp`、`Code/Tests/content_errors_runtime.py`。

<a id="wrong-length-voice-challenge-datagram-is-dropped-instead-of-ending-the-server"></a>

### 丢弃长度错误的语音质询数据报，保持服务器运行

- **原版行为** `VoipServerConnection::HandlePacketChallengeString`（Linux ia-32 服务器 `0x8127600`，`bf2_w32ded.exe` `0x54AEA0`）对长度不为 10 的数据报触发 Error 诊断「BFVoipChallengeString packet length is invalid」，一旦输出 Error 就会结束进程（`Debug::~Debug`，Linux ia-32 服务器 `0x83C0580`）。语音通道是已绑定的 UDP 套接字，会读取任意发送方的数据，因此单个末字节为 104 的数据报就可能使服务器退出。尚未在原版服务器上复现。
- **OpenBF2** 长度不为 10 时静默返回，不写日志，因为为每个畸形数据报写一行本身就会造成日志泛滥。10 字节的质询仍按原版方式处理。
- **适用范围** 所有平台上承载游戏会话的客户端和服务器。
- **原版客户端** 质询在语音服务器和游戏服务器之间传输，游戏客户端不参与收发。10 字节的质询仍走原版路径。仅改变对畸形数据报的处理，将其忽略。
- **源码与依据** `Code/BF2/Game/GameServer/VoipServerConnection.cpp`

<a id="the-server-prints-the-internet-backend-failure-text-instead-of-a-pointer"></a>

### 服务器输出互联网后端连接失败的提示文本

- **原版行为** 无法初始化匹配服务时，`GameServer::init` 在 `ostringstream` 中构造文本「FATAL ERROR: Your server cannot communicate with the required internet backends...」，随后却通过 `operator<<(const void*)` 将流对象本身写入两处诊断输出（Linux ia-32 服务器 `0x80A72E1`、`0x80A73A3`，`bf2_w32ded.exe` `0x44AEF3`、`0x44AF74`，`BF2.exe` `0x4CFB03`、`0x4CFB84`）。服务器管理员看到的只有指针值。
- **OpenBF2** 两处诊断都输出实际文本（`message.str()`）。
- **适用范围** 所有平台上承载游戏会话的客户端和服务器。
- **原版客户端** 仅主机进程的控制台和日志文本发生变化，不向客户端发送任何内容。
- **源码与依据** `Code/BF2/Game/GameServer/GameServer.cpp`

<a id="firecomprequestfire-tolerates-a-firearm-without-a-player"></a>

### FireComp::requestFire 允许枪械没有关联玩家

- **原版行为** 当武器模板指定了要忽略的开火按键时，`FireComp::requestFire` 未检查空指针就调用枪械关联玩家的 `getCurrentFiringButton`（Linux ia-32 服务器 `0x82630C0`，在 `0x82630F2` 解引用，`BF2.exe` `0x6202A0`，在 `0x6202C0` 解引用），因此没有关联玩家的枪械会导致程序在此崩溃。未指定要忽略的按键时，完全不会读取玩家。尚未确认实际游戏中枪械在何种情况下没有关联玩家。
- **OpenBF2** 玩家指针为空时只跳过对忽略按键的比较。函数其余部分仍沿用原版没有忽略任何按键时的执行路径。
- **适用范围** 所有平台的客户端和服务器。
- **原版客户端** 客户端收发的内容均不变。有关联玩家时函数与原版一致，没有关联玩家时，服务器可在原版会崩溃的位置继续运行。
- **源码与依据** `Code/BF2/Game/Objects/Weapons/FireComponents/FireComp.cpp`，[#30](https://github.com/kr4uzi/OpenBF2/issues/30)

<a id="aiplayergetplayercontrolobjectid-tests-the-vehicle-for-null-before-using-it"></a>

### AIPlayer::getPlayerControlObjectId 使用载具前先检查空指针

- **原版行为** `AIPlayer::getPlayerControlObjectId` 获取玩家载具，未判空便读取载具的模板。Linux 镜像要到这之后才检查指针，为空则返回 -1（Linux ia-32 服务器 `0x83FC6C8`，检查位置 `0x83FC6D3`）。Windows 镜像完全没有检查（`bf2_w32ded.exe` `0x752F7B`，`BF2.exe` `0x82625B`）。因此玩家没有载具时就会触发异常。尚未确认执行此函数时，机器人对应的玩家能否处于没有载具的状态。
- **OpenBF2** 先检查载具指针，为空则返回 -1，与 Linux 镜像中较晚执行的检查所指定的返回值一致。其他行为相同。
- **适用范围** 所有平台上运行机器人的客户端和服务器。
- **原版客户端** 这是主机进程内部的 AI 接口代码。消息不变，主机在原版会触发异常的位置继续运行。
- **源码与依据** `Code/BF2/AI/AIInterface/BFKnowledge/AIPlayer.cpp`

<a id="saireleaseunitfromobject-skips-the-second-free-at-the-end-of-the-set"></a>

### SAI::releaseUnitFromObject 在集合末尾跳过第二次 free

- **原版行为** `BotInfo::removeAssigned` 移除单位并推进集合迭代器后，`SAI::releaseUnitFromObject` 再次读取迭代器的值，未检查是否已到末尾就对对应的机器人调用 `free`（Linux ia-32 `libaidll.so` `0x32D6D0`，重新读取位置为 `0x32D733`，调用位置为 `0x32D74F`）。当释放的是最后一个单位时，读取到的是集合头节点中的值，并将它用作机器人索引。尚不清楚 Windows AI 库是否也这样处理。
- **OpenBF2** 仅当迭代器尚未到达集合末尾时才调用 `free`。保留原版的特殊行为，即实际释放的是下一个已分配的单位，刚被移除的单位不会在此释放。
- **适用范围** 所有平台上运行机器人的客户端和服务器。
- **原版客户端** 此改动仅涉及主机进程内部的机器人战略状态记录，协议数据不变。
- **源码与依据** `Code/BF2/AI/AIDLL/AI/AIStrategic/SAI.cpp`

<a id="the-clusternodemanager-destructor-reads-the-chain-link-before-deleting-the-record"></a>

### ClusterNodeManager 析构函数在删除记录前读取链表指针

- **原版行为** 析构函数遍历哈希表中的寻路记录，删除每条记录后，再从已删除记录的 `+8` 处读取下一条记录的指针继续遍历，导致 AI 销毁时访问已释放的内存（Linux ia-32 `libaidll.so` `0x3201E0`，在 `0x32025B` 删除，在 `0x320269` 读取。`AIDLL_w32ded.dll` `0x10171350` 和 `AIDLL.dll` 的 `0x100DA4D2` 顺序相同）。
- **OpenBF2** 先读取链接指针，再删除节点和记录。遍历过程、释放的对象和计数器都不变。
- **适用范围** 所有平台上加载 AI 库的客户端和服务器。
- **原版客户端** 仅改变进程内部销毁 AI 时一次读取与一次释放的先后顺序，线上传输不变。
- **源码与依据** `Code/BF2/AI/AIDLL/AI/AIPathFinding/Cluster/ClusterNodeManager.cpp`

<a id="ai-control-point-queries-reject-missing-ids"></a>

### AI 控制点查询拒绝不存在的 ID

- **原版行为** `BFGame::getOwnerOfControlPoint`、`getControlPointTakeOverCounter` 和 `getControlPointInfo` 未检查是否到达末尾，就解引用控制点映射表中 `find` 的返回值（`BF2.exe` `0x8164E0`、`0x816520`、`0x816560`，Linux ia-32 `bf2` `0x83FF220`、`0x83FF270`、`0x83FF2C0`）。`AIStrategicArea::postLoadInit` 将脚本中指定的 ID 传给信息查询函数，并丢弃其返回值（`AIDLL.dll` `0x1006BB30`，调用位置 `0x1006BB81`，Linux ia-32 `libaidll.so` `0x337E20`）。ID 不存在时会读到映射表尾节点之外，可能导致地图加载时崩溃。已安装的 Highway Tampa 地图的 `server.zip` 中，`GameModes/gpm_cq/16/AI/StrategicAreas.ai` 是空文件，该层的 `GamePlayObjects.con` 则定义了控制点 101、103、104 和 109。其 `GameModes/sp1/16/AI/StrategicAreas.ai` 列出的是 602（`CPNAME_MC_SP16_hotel`）、604、603 和 601，这些编号都不属于征服模式图层，而 sp1/16 的游戏对象文件根本没有定义控制点。按名称排序时，酒店排在所有区域的首位，因此加载这些战略区域时首先遇到缺失的 ID 602。`AIStrategicArea::init` 本身不读取控制点对象。AIDLL.dll 在 `0x10065DEF` 载入缓存的 `IAITerrain` 指针，来源为 `0x10160E60`，在 `0x10065DF5` 解引用其虚表，在 `0x10065E04` 调用地形高度查询。随后读取寻路单例（`0x10065E1E`），查询正在使用的地图和多边形。加载后得到的位置和半径值无法使空地形指针变得安全。项目所有者的原生崩溃报告（`bf2_client-2026-11-24-235450.ips`，`init()+46`，`rdi=0`）确认了这次地形指针解引用。原版在这里同样需要有效的地形适配器。未检查就读取尾节点后仍能继续运行，属于依赖堆状态的未定义行为，无法据此推断原版对缺失区域的处理策略。
- **OpenBF2** 三个查询都会检查迭代器是否到达末尾。ID 不存在时，分别返回中立阵营 0、占领进度 0，或返回 false 并将位置、半径和活动状态的输出清零。已有 ID 仍实时查询，包括不会改变所属阵营的控制点的位置和半径。不向映射表插入条目，也不修改资源文件。明确定义失败时的输出，也能覆盖丢弃信息查询结果的 AI 调用方。信息查询返回的布尔值现在表示 ID 是否存在，`active` 仍表示该控制点能否改变所属阵营。原版直接返回 `active`，已有的所有生产调用方均丢弃了该布尔值。区域位置和半径辅助函数现在会传递存在性结果，固定阵营的主基地也就仍然有效。这是重建版各镜像之间有意调整的内部返回约定，签名、虚函数槽位和对象布局均不变。主程序和 AIDLL 需要一同重新构建。在开始任何加载后区域初始化工作之前，战略对象管理器会记录并移除 ID 不存在的控制点区域。它会解除两个邻居向量、名称表、当前选中项和类别条目中的关联，删除对应的路点和区域，并同步压紧对象与类别索引及保留路点的键。延迟创建的数组指针初始化为空，这样便能在未执行延迟构造工作的情况下销毁被拒绝的区域。压紧索引之前，先按旧索引清除调试图元。有边界的区域会保留。区域列表为空时，`SAI::update` 在进入战略和规划工作前就退出。重生与位置通知以及己方控制点检查也会拒绝空的最近区域。这样可以避免发布虚假的中立目标或命令机器人前往坐标原点。对 AI 侧使用方的审查涵盖区域归属与占领进度更新、能否占领、半径与命令定位、SAI 对已占领和可占领区域的查询、`VehicleUrgencyCalculator`、`BBPFireInfantery` 的全部三个旗帜处理分支、小队夺旗检查，以及 `BotSpawner` 使用的出生组控制点 ID。这些调用方使用保留下来的区域、带检查的 BFGame 查询，或本就会拒绝空的最近对象。战略存储类型和状态修正值，不存控制点 ID。其区域列表和机器人命令由管理器过滤后的清单填充。本项修复不会初始化缺失的地形适配器，有效区域仍需地形和寻路支持。
- **适用范围** 所有平台的客户端和服务器。根据上文的分类规则，此项属于各平台共用的原版问题修复，超出了单个原生平台分支遗漏处理逻辑的范围。
- **原版客户端** 此改动处理本地 AI 查询无效的情况。网络接口、控制点 ID、数据包、状态转换和文件格式均不改变。有效区域的几何数据、归属、占领资格以及与原版客户端的通信也不变。此修复不补充缺失的 AI 或导航资源。
- **源码与依据** `Code/BF2/AI/AIInterface/BFKnowledge/BFGame.cpp`、`Code/BF2/AI/AIDLL/AI/AIStrategicEntity/AIStrategicArea.cpp`、`AIStrategicObjectManager.cpp`、`Code/BF2/AI/AIDLL/AI/AIStrategic/SAI.cpp`、`Code/Tests/aidll/control_point_lookup_runtime.cpp`、`control_point_area_runtime.cpp`（无界面回归检查，`bf2_control_point_lookup_check`）。

<a id="boneanimationload-keeps-channel-samples-inside-the-declared-sample-block"></a>

### BoneAnimation::load 将通道采样限制在声明的采样块内

- **原版行为** `.baf` 加载器按声明的数量为每根骨骼分配 16 位采样，再依次处理七个通道，读取各自的数量并将相应数量的采样复制到当前偏移处。代码没有检查偏移量与数量之和是否超过声明的数量，因此格式错误的动画文件可能导致堆内存块溢出（Linux ia-32 服务器 `0x8338820`，复制位置 `0x8338D1F`，`BF2.exe` `0x7FD1F0` 中有相同的循环）。尚未用实际文件复现。
- **OpenBF2** 将每个通道的采样数限制在该骨骼采样块的剩余容量内，并按限制后的数量推进文件游标。各通道采样都能放进声明块的文件加载结果不变。
- **适用范围** 所有平台的客户端和服务器。
- **原版客户端** 仅改变对通道采样超出声明块的本地动画文件的解析方式。符合容量要求的文件加载结果相同，线上传输不变。
- **源码与依据** `Code/BF2/Animation/BoneAnimation/BoneAnimation.cpp`

<a id="the-skeleton-loader-keeps-a-bone-name-inside-its-256-byte-buffer"></a>

### 骨架加载器将骨骼名称限制在 256 字节的缓冲区内

- **原版行为** 第 2 版骨架加载器为每根骨骼读取一个 16 位名称长度，随后直接按该长度将字节读入 256 字节的栈缓冲区，不检查边界（Linux ia-32 服务器 `0x834AE10`，在 `0x834B0BB` 读取长度，在 `0x834B0DB` 读取名称）。长度超过 256 时会造成栈溢出，并且名称只能依靠文件自身的零字节终止。尚不清楚 Windows 镜像是否也这样处理。
- **OpenBF2** 最多向缓冲区读取 255 字节，在输入流中跳过名称的剩余部分，并补上字符串终止符。
- **适用范围** 所有平台的客户端和服务器。
- **原版客户端** 这里解析的是本地文件。随游戏发布的 20 个骨架（名称最长 19 字节，每个名称都自带零字节）加载结果相同，协议和文件格式均不变。
- **源码与依据** `Code/BF2/Animation/BoneAnimation/Skeleton.cpp`

<a id="console-run-and-include-free-the-script-buffer-on-a-short-read"></a>

### 控制台的 run 和 include 在读取不完整时释放脚本缓冲区

- **原版行为** `OldConsole::run` 和 `OldConsole::include` 通过 `new[]` 分配文件大小加 2 字节的空间。若 `File::read` 返回的字节数小于文件大小，它们就会设置「Could not read file: ...!」并返回 false，没有执行 `delete[]`，导致缓冲区泄漏（Linux ia-32 服务器中，`run` `0x844D980` 的相关路径始于 `0x844DB96`，`include` `0x844E9E0` 的相关路径始于 `0x844ED31`。`BF2.exe` 中为 `run` `0x6A11F0`、`include` `0x69DBA0`）。
- **OpenBF2** 两条失败路径都会在返回 false 前释放缓冲区。提示消息、恢复后的访问级别和返回值均不变。
- **适用范围** 所有平台的客户端和服务器。
- **原版客户端** 仅影响进程内存，收发行为不变。
- **源码与依据** `Code/BF2/IO/Console/Console.cpp`

<a id="toolgetasstring-no-longer-writes-past-its-string"></a>

### tool::getAsString 不再越过字符串边界写入

- **原版行为** `tool::getAsString` 构造 `std::string(getPtr())`，其长度来自 `strlen`，与流大小无关，随后在 `data + getSize()` 写入一个 NUL（Linux ia-32 服务器 `0x8329DE5`，`bf2_w32ded.exe` `0x6EF6F0`，`BF2.exe` `0x730D40`）。当流大小超过 C 字符串长度时，这次写入便会落在字符串存储区之外。该函数供 `Object.printScript` 和 `ObjectTemplate.printScript` 等使用。尚无证据表明原版中出现过这样的流。
- **OpenBF2** 返回 `std::string(getPtr(), getSize())`，恰好包含流中的全部字节。对于没有嵌入 NUL 的脚本，文本与原版一致，不会发生字符串越界写入。
- **适用范围** 所有平台的客户端和服务器。
- **原版客户端** 这里只构造控制台命令的返回文本。所有不含嵌入 NUL 的脚本生成的文本均相同，消息不变。
- **源码与依据** `Code/BF2/Scene/Object/ToolObject/ObjectTemplateAdm.cpp`

<a id="socketinet_ntop-no-longer-writes-one-byte-past-its-buffer"></a>

### socket.inet_ntop 不再向缓冲区末尾之外多写一个字节

- **原版行为** CPython 2.3.4 的 `socket_inet_ntop` 会将 `sizeof(ip) + 1` 字节清零。在 Linux ia-32 服务器的 `libdice_py.so`（`0xA9557`）中，对 17 字节的缓冲区清零了 18 字节，最后一个零会写入栈保护值的低字节。函数返回之前会检查该保护值（`0xA961D`），如果原先该字节非零，进程就会异常终止。amd-64 构建只会多写到填充区，Windows 的 `dice_py.dll` 中没有 `inet_ntop`。只有脚本调用 `socket.inet_ntop` 才会进入此路径，原版服务器脚本不调用它。
- **OpenBF2** POSIX 分支恰好清零 `sizeof(ip)` 字节。结果不变，传给 `inet_ntop` 的长度上限仍为 `sizeof(ip)`，包含终止符。
- **适用范围** Linux 和 macOS 上承载游戏会话的客户端和服务器。
- **原版客户端** 仅改变主机进程内部的 Python 套接字模块，游戏消息均不变。
- **源码与依据** `Code/BF2/External/python-embedded/py-src-2.3.4/Modules/socketmodule.c`、`Code/BF2/External/python-embedded/linux/README.md`

<a id="posix-mutexes-are-recursive"></a>

### POSIX 互斥锁支持递归加锁

- **原版行为** Linux 镜像使用 `pthread_mutex_init(p, NULL)` 创建 `dice::hfe::Mutex`，得到的是非递归互斥锁（Linux ia-32 服务器 `0x83D2CC0`），而共用代码会在同一线程上重复加锁。`CBF2VoipServer::Shutdown` 锁定其互斥锁（`0x84EC920`），随后调用 `ReleaseAllInstances`，后者再次锁定同一把锁（`0x84EC6CD`）。这条路径会导致线程自锁。Windows 语音服务器使用的临界区允许这种操作。尚无已知的原版卡死记录，Linux 服务器的 `main` 在退出时不会销毁游戏。
- **OpenBF2** 使用 `PTHREAD_MUTEX_RECURSIVE` 创建 POSIX 互斥锁，行为与 Windows 临界区一致。线程可再次锁定自己已经持有的互斥锁，其他线程仍像以前一样被排除在外。在 macOS 上关闭本地主机时曾观察到这种卡死，本项修复可避免这一问题。
- **适用范围** 仅限 POSIX 版（Linux 和 macOS）的客户端和服务器。
- **原版客户端** 仅涉及进程内部的锁行为，线上传输不变。
- **源码与依据** `Code/BF2/Core/Mutex.cpp`、`Code/Tests/mutex_runtime.cpp`、`Code/Tests/voip_server_shutdown_runtime.cpp`

<a id="win32-crash-dumps-are-written-no-doubled-separator-in-the-dump-name"></a>

### 修正 Win32 转储文件名中的重复分隔符，使崩溃转储能正常写入

- **原版行为** 崩溃处理程序将转储文件命名为 `<directory>` + `\bf2_v<build>.dmp`（`BF2.exe` `0x402000`），但目录名中的 `dmp` 之后已经有结尾分隔符（`0x6C6400`），因此路径中出现了重复分隔符。写入器（`0x433A90`）以 `\\?\<name>` 的形式打开文件，该前缀会关闭路径规范化。若 `CreateFileW` 失败，就跳过转储。Windows 11 上的探测结果表明，此类名称会返回 `ERROR_INVALID_NAME`。尚未观察到原版崩溃实例。`bf2_w32ded.exe` 存在相同代码（`0x401410`）。
- **OpenBF2** 当目录已经以分隔符结尾时，`crashDumpFileName` 不再追加分隔符，因此转储可以写入 `<Documents>\Battlefield 2` 下的 `dmp` 文件夹。
- **适用范围** Windows x86 和 x64 客户端及服务器。
- **原版客户端** 此修复只改变进程崩溃时写入的本地文件名称，线上传输不变。
- **源码与依据** `Code/BF2/Game/Main/BF2.cpp`、`Code/Tests/w64_crash_dump_runtime.cpp`，[#58](https://github.com/kr4uzi/OpenBF2/issues/58)
