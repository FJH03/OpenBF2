<a id="widescreen-hud-and-rendering-fixes"></a>

# 宽屏 HUD 与渲染修复

本项客户端改动源自 [OpenBF2 议题 #33](https://github.com/kr4uzi/OpenBF2/issues/33) 的提议，
标记为 `[CHOSEN, not recovered]`，属于主动调整，不作为 BF2 1.50 原版行为的还原记录。

<a id="credit"></a>

## 致谢

HUD 设计、原版节点列表、更宽的视野上限和水面缓冲区保护均来自
[marekzajac97/BF2-HUD-fix](https://github.com/marekzajac97/BF2-HUD-fix)，
查阅版本为 [af6cbe6](https://github.com/marekzajac97/BF2-HUD-fix/tree/af6cbe6ab4bb0947c84b595e3cb3bf5ec5e1d75b)。
该项目注明其灵感源于 BadSanta12345 的 Alpha Project HUD 修复。
BF2-HUD-fix 和本仓库都采用 GPL-3.0。本项目保留署名，并对其处理规则做了适配。
直接从源码构建时无需原项目的 ASI 加载器、固定地址钩子和二进制包装层。

<a id="use-and-scope"></a>

## 使用方法与适用范围

重建版客户端启动原版 `mods/bf2` 时自动应用该布局，因切换模组重启时也会应用。
《特种部队》和自定义模组使用各自的布局。详见[议题 #45 中的决定](https://github.com/kr4uzi/OpenBF2/issues/45#issuecomment-6984306389)。

原版 BF2 根据当前像素视口加宽 HUD 投影，高度保持为 600 个逻辑单位。
宽高比为 4:3 或更窄时保留 800×600 投影。该改动不影响前端菜单，也不改写归档文件。
世界标记和高 DPI 下的行为不在本次范围内，须在原生客户端上另做目视验收。

以下两项渲染器改动适用于所有模组。

- `RenderView::setAdjustedFov` 将宽屏上限从 16:9 提至 2560:1080。
  1920×1080 下结果不变。2560×1080 下保留请求的垂直视野，不再乘以 0.75。
  更宽的屏幕仍会缩小垂直视野，例如 3840×1080 时系数从 1/2 改为 2/3。
  5:4 及更窄屏幕的原有行为不变，未引入参考项目可选的 `fov_scale`。
- `Terrain::drawWaterCell` 在当前绘制轮次填满 256 项的参数缓冲区后跳过其余网格单元，
  保留排队中的条目，不回绕写入，也不越界。超出的单元不会绘制，因此达到上限时可能缺失部分水面。
  `drawWaterGrid` 仍在每轮绘制时重置游标。

<a id="implementation-contracts"></a>

## 实现约定

- `HudWidescreen.cpp` 负责每个 System 的布局规则、原版节点列表和模组判断。
  HUD 关闭或销毁时清除其状态，重新创建后从头初始化。
- `Ref2System` 在 HUD 输入、动画和绘制前读取当前渲染视图。最小化时遇到零尺寸或无效视口，
  保留上次有效宽度。System 根节点仍使用设计时的 800×600，中央面板和准星保持原坐标。
- `Bf2HudBuilder` 在原版 Chat 锚点处创建左右同级节点，并将指定的原版分组挂到新的父节点下。
  可移动的分割组改为 800×600 的变换节点。尺寸按原生画布设置，避免照搬参考项目钩子中宽高对调的构造参数。
- `TransformNode` 和 `Bf2TransformNode` 的绘制、遍历和命中测试共用一个可选的边界过滤器。
  此过滤器不修改节点原始几何数据，重复计算边界时，偏移量不会随帧数或分辨率变更而累积。
- 小地图收起时通过动画移动到右侧锚点，展开时仍以屏幕中心为目标。准星最大偏移沿用原有限制和设计时的水平中心。

本次没有新增虚方法、对象字段、数据包字段或文件格式。Ref2System 的刷新辅助函数为非虚函数。
布局回调属于原生辅助实现，游戏内 HUD 挂接前保持禁用，其他 UI 系统不会启用它。
Node 尾部未知槽位和接口发布时的未实现处保持原样，包括 `node-native-prefix-publication`、
`node-suffix-call-frontiers` 和 `bf2-picture-native-accessors`。本次改动未补写缺失的原版函数体。

<a id="files-for-local-review"></a>

## 本地审查涉及的文件

以下路径相对于仓库根目录。

| 文件 | 职责 |
| --- | --- |
| `Code/BF2/Menu/HudWidescreen.{h,cpp}` | HUD 布局规则、署名、原版节点列表和生命周期 |
| `Code/BF2/Game/Main/BF2Engine.cpp` | 启动时根据当前模组选择 HUD 布局规则 |
| `Code/BF2/Menu/Ref2System.{h,cpp}` | 刷新视口、设置投影和清理状态 |
| `Code/BF2/Menu/BF2HudManager{Init,Input,Update}.cpp` | 挂接 HUD、在动画和输入前刷新、扩大指针活动边界 |
| `Code/BF2/Menu/Bf2HudBuilder.cpp` | 创建具名锚点并设置父子关系 |
| `Code/BF2/External/BFMeme/TransformLayout.h`, `TransformNode.cpp` | 原生边界过滤接口和遍历时共用的计算 |
| `Code/BF2/Menu/Bf2TransformNode.cpp` | HUD 命中测试使用相同规则 |
| `Code/BF2/Menu/Bf2MenuMapNode.cpp`, `HudAmmo.cpp` | 收起时的小地图锚点和准星限位坐标 |
| `Code/BF2/RendMisc/RenderView.cpp`, `Code/Tests/render_view_runtime.cpp` | 更宽的视野上限和现有夹具的预期结果 |
| `Code/BF2/Geom/TerrainDraw.cpp`, `Terrain.h` | 水面缓冲区容量保护和游标约定 |
| `CMakeLists.txt`, `Code/Tests/syntaxcheck.cmd` | 客户端源码清单、显式语法检查和布局规则测试目标 |
| `Code/Tests/hud_widescreen_policy.cpp` | 几何与生命周期夹具 |
| `docs/building.md`, `docs/widescreen-hud.md` | 使用方法、署名、约定和验收范围 |

<a id="validation"></a>

## 验证

布局规则测试目标无需游戏资源，涵盖自动选择原版、按模组启用、独立的 HUD 生命周期、尺寸改变和最小化处理，
并核对 4:3、5:4、16:10、16:9、2560×1080 和 32:9 下画布、边缘和全屏区域的标准几何数据。
其中的 System 标识和回调存储只为测试搭建，未运行渲染器、构建脚本、事件遍历或游戏对局。

现有 MSVC x86 夹具 `Code/Tests/render_view_runtime.cmd` 检查调整后的视野，
包括 2560:1080、32:9，以及保持原样的窄屏行为。

```sh
cmake --preset linux-x64 -B out/build/hud-review -DBUILD_TESTING=ON
cmake --build out/build/hud-review --target bf2_hud_widescreen_check
ctest --test-dir out/build/hud-review -R '^bf2_hud_widescreen_check$' --output-on-failure
```

提交前须构建原生客户端及匹配的渲染器，使用真实原版资源，按以上各种宽高比检查画面和输入。
检查聊天、兵力值、弹药、小队与 VOIP 列表、警告、小地图，以及展开、出生和指挥官地图。
测试指针能否移至屏幕两侧边缘并点击。检查武器最大偏移、TV 叠加层、白屏效果、分辨率切换、HUD 重载和模组重启。
比较原版与一个未适配模组的表现。若需本地服务器，请显式配置 16567 以外的空闲端口。

检查 16:9、2560:1080 和 32:9 下的世界摄像机，包括变焦视角。
选择水域较大的地图，在宽视野下运行水面网格绘制流程。检查缓冲区到达上限时是否缺失水面。
仅做 CPU 检查无法验证画面覆盖情况，也不会执行 GPU 提交流程。

Linux 布局规则检查和单个编译单元的编译无法验证原生客户端完整运行、原版 x86 ABI 兼容性或画面正确性。
提交 PR 前请分别记录 MSVC x86、x64 和原生客户端实机对局的结果。

<a id="local-draft-validation"></a>

### 本地草稿验证

这份未提交的草稿以拉取后的 `main` 版本 `70641c25daddb6f2280e22cbf22f9894ec424493` 为基础。

- GNU C++14/Linux 环境下，布局规则目标构建成功，CTest 通过（共 761 项断言，含多帧重复检查）。
- 在独立的 `linux-x64` 构建目录中，`bf2` 和 `dice_py_check` 通过严格链接，涵盖 `libaidll.so` 和
  `libdice_py.so`。该项只覆盖专用服务器构建，未编译完整客户端或执行 HUD 渲染。
- 九个受影响的客户端编译单元在 `DEDICATED=0` 并强制包含正式头文件的条件下通过 Linux 语法检查。
  `BF2Engine.cpp` 和 `HudAmmo.cpp` 在 Linux 上遇到 Windows 专有声明问题，未修改的版本也产生相同错误。
  最后调整锚点顺序后重新检查了修改过的构建器。
- MinGW x64 还通过了 `HudAmmo.cpp` 以及布局规则和节点文件的语法检查。仍需单独进行 MSVC 验证。
  `BF2Engine.cpp` 会拒绝不兼容的 CRT/STL ABI，`Ref2System.cpp` 与已有 CRT 兼容性定义冲突。
  正式代码的兼容性检查保持不变。
- 后续修改的 `RenderView.cpp` 和 `TerrainDraw.cpp` 使用 `DEDICATED=0`、`BF2_IMAGE_RENDDX9` 和
  `BF2_STATIC_PLUGINS=1` 通过 GNU/Linux 及 MinGW x64 语法检查。检查使用已有图形声明并覆盖两个平台分支，
  未验证 MSVC 插件 ABI。现有 x86 RenderView 夹具已更新，因本地没有 MSVC 而未运行。
  水面缓冲区保护也尚未进行运行时验证。
- `git diff --check` 通过。未执行 Windows 或 macOS 原生客户端构建，也未运行渲染器、
  真实 HUD 脚本构建、点击与事件遍历、游戏对局或服务器。未打开服务器端口。上文列明的未实现处仍保留。

构建和语法检查日志位于本地 `out/build/hud-review/` 目录下。
