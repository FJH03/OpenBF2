<a id="c-raw-slots-raw-vtable-slot-dispatch-across-the-native-image-boundary"></a>

# c-raw-slots 跨原生映像边界的裸虚函数槽位分派

[CHOSEN, not recovered] 这是 macOS 移植工作。MSVC 路径保持不变。
所有修改都位于非 MSVC 分支，或只用 `#if defined(_MSC_VER)` 包围原有 MSVC 代码而不改动其中任何词法单元。

<a id="the-bug"></a>

## 缺陷

环回加入（见[测试框架](macos-c-input-script.md#harness-overview)）在 `GameLogic::load` 中崩溃，
调用链为 `ArmorGLComp::init` → `geometryGetGeomCount` → `StaticMesh::setLod`。在 macOS 上，几何体实例来自静态渲染器映像。
这些实例的函数表显式按 **PE 顺序**排列（Geom/NativeGeometrySlots.h，a1）。
游戏代码的非 MSVC 分支却按 **ELF** 偏移访问。
例如 getGeomCount 在 ELF 中的 +0x78 对应序号 30，按 PE 顺序实际是 `setLod`，
正确条目为序号 29 的 `getGeomCount`。这属于 a1 所说的“原始几何选择器”问题，
出现在 a1 未覆盖的游戏代码中。

<a id="rule-applied-coordinator-decision"></a>

## 采用的规则（协调人决定）

在 macOS 上，跨映像调用经由真实原生接口声明（带类型的虚调用），或经审计检查的具名适配器。
PE 和 ELF 偏移仅在注释中作为证据保留，并限于 MSVC/ELF 分支使用。

<a id="changes"></a>

## 改动

- **几何体实例操作**在 `Game/Objects/GeometryPartAccess.h` 中新增 22 项具名操作。
  - `setFov`、`getFov`、`getBoundingRadius`、`setGeometryTransform`、`setBoneTransforms`、`gatherUsedBones`、`setExcludedPart`
  - `setSubgeom`、`getSubgeom`、`getSubgeomCount`、`setUvTranslation`、`setUvTransformation`
  - `setOwnerObject`、`updateFlags`、`setNextGeometry`、`getNextGeometry`、`setFirstPerson`
  - `setLightSourceMask`、`getLightSourceMask`
  - 另有现有的部件、LOD 和模板操作。

  静态原生构建从 `Geom/NativeGeometrySlots.h` 选用具名序号。
  MSVC 保留 PE 偏移，其他非 MSVC 构建保留调用处记录的 ELF 偏移。
  已转换的调用方包括 ArmorGLComp、Kit、Camera、Bundle、SimpleObject、AntennaObject、
  AnimatedBundle、DestroyableWindowsBundle、Rotor、Soldier、SoldierAnimation、MaskObject、
  TargetComp、GenericFireArm、SingleFireComp、DefaultZoomComp、GenericProjectile、Object 和
  ObjectManager。剩余的裸调用辅助函数（`vslot`、`bundleVslot`、`simpleVslot`、`objectRawSlot`）现在仅限 MSVC 使用，
  因此遗漏的原生调用方会编译失败。
- **SoldierAnimation +0x60 的含义已从二进制确认。** 游戏将其当作 `handleMessage(TemplateMessage, void*)` 调用。
  RendDX9 的 SkinnedMesh +0x60（0x101A67E0）执行 `cmp byte [ebp+0xC],0`，随后将 `part` 或 -1 存入 +0x17C。
  因此实际为 `setExcludedPart(int, byte flag)`，原生调用传入载荷的低字节作为标志。
- **几何体模板**方面，`SimpleObject::createGeometry`、`SimpleObjectTemplate::getAnchorPos` 和 `lookupTracerGeometryTemplate`
  现在使用带类型的 `IGeometryTemplateManager::getTemplate`，条件为 `!DEDICATED && BF2_STATIC_PLUGINS`。
  这是 a1 已审计的 `geometry-registry` 视图，原始 [0x18/4] 只是碰巧正确。
- **ClassManager getSingletonAs（渲染器 → 宿主）**确有缺陷。
  RoadEditable、UndergrowthSystemLoad 和 OverGrowth 调用 `[0x4C/4]`，
  这在原生 Itanium 宿主表中是序号 19 的 `getSingleton`，应调用序号 20 的 `getSingletonAs`。
  `HfeAbi.h` 现在为原生版本声明带类型的 `getSingletonAs(const HostString&, unsigned)`，MSVC 保留 `reserved_getSingletonAs`。
  `class-manager` 配对检查仍通过（27 个槽位）。

<a id="gate"></a>

## 检查

- `tools/macos/raw_slot_scan.py` 在 `bf2_vtable_audit` 中作为 `raw-slot-dispatch` 检查对运行。
  - 扫描所有从对象加载函数表的操作（`*reinterpret_cast<void***>(x)`、`(*(void***)x)`）。
    范围为 `Code/BF2` 下非 MSVC 可达的代码，不含 External。
    通过实际求值判定仅限 MSVC 的分支，不作猜测。
  - 与已审查的 `tools/macos/raw_slot_baseline.tsv` 比较，每行含路径、规范化代码及分类。
  - 新增位置或基准行对应的位置消失都会导致检查失败。
  - 反例测试添加一处裸分派后，检查失败并报告“new raw slot dispatch in non-MSVC code”。
- `geometry-selectors` 检查现固定核验 BundledMesh、StaticMesh、SkinnedMesh 及 MeshParticleMesh 表中
  35 组角色与提供方配对（以前只检查 8 个 Bundled 角色）。

<a id="inventory-158-baseline-sites"></a>

## 基准清单中的 158 个位置

| 分组 | 位置数 | 状态 |
| --- | ---: | --- |
| Game/Scene/Physics/Menu/Core | 20 | 已逐行分类 |
| 渲染器映像（Geom、GeomMisc、RendDX9、RendMisc） | 138 | 已清点，**尚未逐项审查** |

游戏端的 20 行按以下情况分类。

- **macOS 上正确**的有后期处理框架序号（a1 native_post）、EnvMap 管理器和模板
  （真实 C++ 提供方，声明顺序前面没有析构函数）以及几何适配器本身。
- **macOS 上不可达**的情况包括
  - 模板管理器查找的非 macOS 分支，
  - 专用服务器对空接收者的复现，
  - `IResourcePriority`，没有原生提供方响应。
- **仅用于调试且未验证提供方**的有 DebugCounterManager、Zipline/SoldierResponse 调试绘制
  和 CollisionMeshTemplate 调试网格。

渲染器抽查结果如下。

- ClassManager 的调用位置曾有错误，已修正。
- `BF2Render` 的雾调用使用 PE 序号 46–51 访问引擎 `ObjectManager`。
  它们位于虚析构函数（+0x11C）之前，因此按声明顺序是正确的，但仍是裸调用。
- `StaticMesh` 对对象模板的 +0xF0/+0xF4 访问尚未审查。

**待办工作**为审查渲染器的 138 行。涉及引擎（BF2 映像）对象的访问可能在反向调用中出现同类缺陷，
应替换为带类型的调用。

<a id="validation"></a>

## 验证

- `bf2_client`（渲染器 ON）和 `bf2` 构建成功。
  `bf2_vtable_audit` 检查 135 对，0 项失败（`raw-slot-dispatch` 158、`geometry-selectors` 35、`class-manager` 27）。
- **环回测试**（`--build c-raw-slots --client-seconds 120`）得到以下结果。
  - `GameLogic::load` 崩溃已消失。
  - 客户端加载 `dalian_plant`（着色器、模板、粒子系统），在 120 秒内运行 1,900 多个更新及显示帧，
    未崩溃或触及新的未实现边界。
  - 结束时服务器仍显示 `Players: 0/64 (1 connecting)`。加入流程未完成，客户端停在加载画面。
  - 尚未定位加载线程的等待位置。因另一代理的服务器占用 UDP 16890，后期 lldb 断点检查未能运行。
