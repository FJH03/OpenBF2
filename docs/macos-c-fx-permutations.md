<a id="effect-request-set-static-enumeration-prebuild-and-coverage"></a>

# 效果请求集的静态枚举、预构建和覆盖范围

按当前策略，客户端没有 Wine 路径。r2-no-wine 已从客户端和构建流程中移除 Wine 缓存路径。下文涉及 Wine 和缓存的命令及结果仅为开发期间进行参考对照的历史记录，客户端不使用。当前请采用[原生编译](building.md#macos)。

[CHOSEN, not recovered] 这是项目所有者要求的 macOS 移植工具（见 [macos-port.md](macos-port.md)）。未改动引擎源码、已还原的函数体或 MSVC x86 路径。工具读取本源码树中的还原代码和只读游戏资源。所有生成内容（请求、根文件、缓存和日志）均保存在 Git 忽略的 `out/` 下。未运行游戏、客户端、服务器或任何移植版。

此工作包记录的 macOS 效果路径以缓存为基础。缓存未命中时会记录请求并报告失败。工作包确定引擎针对随游戏发布的资源会生成哪些请求，提前构建这些请求，并统计其中有多少能通过 D3DX、MojoShader 和 Metal。

<a id="tools"></a>

## 工具

| 文件 | 用途 |
| --- | --- |
| `tools/macos/d3dxfx/enumerate_requests.py` | 静态遍历。从源码读取引擎表和调用点，从 `Platform/Gfx/Metal/Device.cpp` 读取 Metal 能力，直接读取 Shaders 归档。写出 `requests.json`（去重后的请求）、`groups.json`（按配置和效果记录按顺序尝试的着色器规格）、`jobs.json`（构建缓存清单）、`summary.json`，以及根文件和 `RaDefines.fx` 的精确字节内容。 |
| `tools/macos/d3dxfx/prebuild.py` | 通过 `build-cache.py` 逐轮构建引擎实际能触及的尝试链前缀（第 r 轮处理每个尚未解决的组的第 r 次尝试）。将拒绝类别写入 `state.json` 和 `summary.json`。 |
| `tools/macos/d3dxfx/validate_requests.py` | 用生产版捕获逻辑重新计算键，并与 s2 加载器请求及 s1b/s1c 清单对照。 |
| `tools/macos/d3dxfx/build-cache.py` | 每个任务可以自带 `virtual_root`（每种配置一份 `RaDefines.fx`）。`--parallel N` 在同一个全新 Wine 前缀中轮转执行 `fxcompile` 分块任务（先用空批次完成初始化），并用 N 个线程捕获和发布。结果列出生成每个键的所有清单任务（`aliases`）。每次运行使用的 `fxcompile.exe` 副本都像 `BF2.exe` 1.50 一样标为支持大地址（PE 特征 0x12E）。固定版本的产物不变。 |
| `tools/macos/d3dxfx/dev-route-limits.json` | 供 c-native-fx 使用，列出开发路径无法编译的 8 个 SkinnedMesh 变体（缺口 3）。 |
| `tools/macos/d3dxfx/patches/0005-metal-array-uniform-define.patch` | 修复 MojoShader 的 Metal 输出。在采用相对寻址的数组中，`#define cN uniforms.uniforms_float4[i]` 之后不能有 `;`。此修复会改变转换器标识。 |

```sh
sh tools/macos/d3dxfx/build-runtime-tools.sh
mkdir -p out/c-fx/corpus && unzip -oq ".../mods/bf2/Shaders_client.zip" -d out/c-fx/corpus   # include corpus for capture
python3 tools/macos/d3dxfx/enumerate_requests.py --classes client,conditional,unrecovered --output out/c-fx/requests
python3 tools/macos/d3dxfx/prebuild.py --requests out/c-fx/requests --cache out/c-fx/cache-all \
  --work out/c-fx/prebuild-all --parallel 4 --metal          # every config; --config ID to restrict
# (the measured run used out/c-fx/requests-v2; --max-rounds 4 stops before gap 3's chains)
python3 tools/macos/d3dxfx/enumerate_requests.py --caps s1b-sm2 --config L3S1F3T3 --output out/c-fx/requests-s1b-sm2
python3 tools/macos/d3dxfx/validate_requests.py --requests out/c-fx/requests-s1b-sm2 --config L3S1F3T3 \
  --corpus out/c-fx/corpus --s2 out/fx-cache-s2-v1 --s1b out/d3dxfx-s1c/jobs.json
```

枚举器本身只就地读取 ZIP 文件。需要解压出样本集的原因是 `bf2_fx_cache_tool capture` 从一个扁平目录中解析包含文件。

<a id="request-key-grammar"></a>

## 请求键生成规则

s2 缓存键对以下内容计算 SHA-256，涵盖根文件字节、规范化宏集合、编译器标志、DLL 哈希、转换器标识，以及字面量 include 的传递闭包（写法、类型、父文件、回调返回的精确字节）。引擎只形成四种请求。下文均依据已还原的源码，行号对应提交 9844a04。

```text
request      := ra_metadata | ra_direct | ra_generated | legacy
config       := lighting(1..3) shadows(0|1) filter(1..3) terrain(1..3)   + device caps, mod
ra_attempts  := [ (VSMODEL, PSMODEL, _FORCE_1_4_SHADERS_, _FORCE_1_3_SHADERS_=0, LOWPSMODEL=ps_1_4, PSVERSION) ]
                in engine order, stop at the first created effect with a valid technique
ra_direct    := root = file bytes of shaders/RaShader<name>.fx, macros = ra_attempt, flags 0x100,
                includes via Ra include (RaDefines.fx -> virtual text(lighting, filter, caps))
ra_generated := root = MetaFx wrapper(family, permutation), same macros/flags/includes as ra_direct
ra_metadata  := root = .mfx bytes + NUL, macros = {_FORCE_1_4_SHADERS_}, flags 0x100, no include
legacy       := root = file bytes of shaders/<Name>.fx, macros = ShaderManager vector(filter, terrain, caps),
                flags 0x100, includes via ShaderManager include (physical files only)
```

<a id="who-asks-and-when"></a>

### 请求方和发起时机

| 类型 | 请求方 | 代码 |
| --- | --- | --- |
| ra_direct | 每次应用视频选项时调用 `raLoadAllShaders(table, 3)`，通过 `findFiles("shaders/")` 保留名称中含 `rashader` 和 `.fx`、不含 `common` 的文件，并排除三个主文件。名称取去掉扩展名后 `rashader` 之后的部分。`findOrCreateShader` 立即构建，因为 `GSDeferredShaderPermutation` 默认为 false，且基址 `+0x102` 处从不写入。还包括 `"default"`。 | `Ra/EffectManager.cpp:1851`、`:1865`、`Ra/RaShader.cpp:1537`、`:1589`、`BF2Render.cpp:4264` |
| ra_metadata | `raLoadAllShaders` 的标志 1。对每个 `.mfx` 调用 `loadMetaFx`，随后 `MetaFx::parse` → `generate()` 调用 `D3DXCreateEffectCompiler`，仅用于反射（从不调用 `CompileEffect`）。 | `Ra/EffectManager.cpp:657`、`Ra/RaShaderPermutator.cpp:752`、`:771` |
| ra_generated | 首次加载模板时，`bundledMeshInitTechniques`、`skinnedMeshInitTechniques`、`staticMeshInitTechniques` → `staticMeshBuildTechniqueMasks`。凡是位集合通过画质掩码的生成变体，都用 `getShader(prefix + name, true)` 注册并立即构建。**与地图资源无关**。地图材质只在已注册的着色器中选择（缺失的组合回退到 `Default`，见 `BundledMeshTemplate.cpp:615`）。 | `Geom/StaticMeshTemplate.cpp:252`、`:396`、`Geom/BundledMeshTemplate.cpp:607`、`Geom/SkinnedMesh.cpp:308` |
| legacy | 固定的 `shaderManagerGetEffect` 调用点（见下表）。每个转为小写并去掉模组路径的键只编译一次。 | `ShaderManager.cpp:742`、`Effect.cpp:1061` |

<a id="ra-profile-attempts-raeffectmanagercpp1317-loop-at-1511"></a>

### Ra 着色器规格的尝试顺序（`Ra/EffectManager.cpp:1317`，循环位于 `:1511`）

宏数组为 `VSMODEL, PSMODEL, _FORCE_1_4_SHADERS_, _FORCE_1_3_SHADERS_=0,
LOWPSMODEL=ps_1_4, PSVERSION`。外层循环依次使用 `vs_1_1, vs_2_0`，内层循环依次使用 `ps_1_3, ps_1_4,
ps_2_a, ps_2_b, ps_2_0`（`PSVERSION` 为 13/14/21/22/20）。跳过低于 `kMinPsVersion`（`:1148`）的行，ATI 不支持任意分量重排时跳过 `ps_2_a`，NVIDIA 上跳过 `ps_2_b`。仅在像素着色器版本低于 2.0 或设置了调试或强制字节时，`_FORCE_1_4_SHADERS_` 为 1。Metal 设备报告 VS/PS 3.0，厂商为 0（`Device.cpp:25`，`GetAdapterIdentifier` 以零填充），因此全部**十次**尝试均符合条件，顺序为 `vs_1_1/ps_1_3, vs_1_1/ps_1_4, vs_1_1/ps_2_a, vs_1_1/ps_2_b, vs_1_1/ps_2_0, vs_2_0/...`。一旦 `D3DXCreateEffect` 得到的效果能通过 `FindNextValidTechnique` 找到可用技术，引擎就停止尝试。标志方面，`g_noPreshader` 为 1，因此使用 0x100。若 `m_byte62` 置位，创建标志再加上 0x800。编译失败被拒绝本就是引擎可容忍的情况（`continue`）。因此在 macOS 上，被拒绝的键仍然未命中，引擎会像在 Windows 上一样继续下一次尝试。

<a id="virtual-radefinesfx-raeffectmanagercpp385-1702"></a>

### 虚拟 `RaDefines.fx`（`Ra/EffectManager.cpp:385`、`:1702`）

Ra 的 include 处理器对 `shaders/RaDefines.fx` 和 `mods/xpack/shaders/RaDefines.fx` 返回 `shaderDefines + debugDefines`，字节内容与 `rebuildShaderDefines` 输出的完全一致，**包括行尾空格**（`"#define RAPATH %i \n"`），但两个 `MAX_ANISOTROPY` 行没有行尾空格。输入包括厂商、设备能力中的 SM30/SM20、`RAPATH`（即 Renderer `+0x6CC` 处的值）、Alpha 转覆盖率（多重采样启用状态及探测结果）、A2M 代码（`0x%X`），以及结合设备各向异性限制的纹理过滤质量 `quality[7]`。以下为 Metal 设备（无多重采样，仅缩小过滤支持各向异性，MaxAnisotropy 为 16）在质量 3 下的内容。

```text
#define NVIDIA 0
#define ATI 0
#define SM30 1
#define SM20 1
#define RAPATH 0 ␠
#define HASALPHA2MASK 0 ␠
#define Alpha2Mask PointSize ␠
#define A2MEnable 0x0 ␠
#define A2MDisable 0x0 ␠
#define FILTER_STM_DIFF_MIN ANISOTROPIC ␠
#define FILTER_STM_DIFF_MAG LINEAR ␠
#define FILTER_STM_DIFF_MAX_ANISOTROPY 2
#define FILTER_BM_DIFF_MIN ANISOTROPIC ␠
#define FILTER_BM_DIFF_MAG LINEAR ␠
#define FILTER_BM_DIFF_MAX_ANISOTROPY 4
#define FILTER_STM_NORM_MIP LINEAR ␠
#define FILTER_BM_NORM_MIP LINEAR ␠
```

`RAPATH` 由光照质量决定。`quality[2]` 为 1/2/3 时，分别将 `+0x6CC` 设为 3/1/0，光照为 1 时还会强制关闭动态阴影（`VideoOptions.cpp:418`）。`RaShaderBM.fx`、`RaShaderSM.fx` 和 `RaShaderSTM.fx` 都会检查 `RAPATH`。共有 3 档光照 × 3 档过滤 = **9** 种不同文本。

<a id="generated-permutations-rarashaderpermutatorcpp"></a>

### 生成的着色器变体（`Ra/RaShaderPermutator.cpp`）

- 字面量名称由引擎将正则表达式 `^const\s+(bool|int|dword)\s+(\w+)\s+:\s+LITERAL.*` 直接用于 `.mfx` 的原始行（`:360`）得到，与 D3DX 反射无关。
- `GenerateStructs`、`<struct>Base`、每个字面量上名为 `<struct>` 的注解、`GenerateShaderPermutations`、`GenerateShaderModifiers`、`DeprecationList` 均为 D3DX 字符串数组（`readStringArrays`、`readDeprecationList`，`:929`）。每个基础变体 p 先生成名称 `p`，再为每个修饰符 m 生成 `p|m`（`:771`）。BM 为 32 × 33 = 1,056，SM 为 12 × 7 = 84，STM 为 19 × 10 = 190。
- 包装源码的字节序列（`generateShader`，`:1006`）以 `\n` 换行。依次写入 `//`、`// AutoGenerated shader file <m_name><clean>`、`//`、空行、`// Shader setting `、每个字面量的 `#define <LITERAL> 0|1`、`static const dword <literal> = 0|1;`，随后对每个有成员的结构写入 `\nstring <S>[] = {\n\t"a",\n\t"b"\n};`（先列出基础成员，再列出各启用字面量的注解，重复项以首次出现为准），然后是 `#define NUM_LIGHTS 1 `、`#define NUM_TEXSETS n`、针对 `T<X>2D` 成员的 `#define Tex<X>Ind i` 和 `\n#include "shaders/<RaShaderXX>.fx"`。`m_name` 是带模组前缀且去掉扩展名的名称，即 `mods/bf2/shaders/RaShaderBM`。`clean` 删除 `_` 和 `|`。
- 注册时（`Geom/StaticMeshTemplate.cpp:252`），bits 由各清理后词元在对应系列表中的索引按位或得到（BM 使用 `kBits`，SM 使用 `kSkinnedMeshShaderBitNames`，STM 使用 `kStaticMeshShaderBitNames`）。位集合重复时保留第一个名称（`:1163`）。掩码向量为 `[~0, ~row0, ~(row0|row1), ...]`，补齐至 4 项，索引取 `+0x6CC`。未启用动态阴影时，掩码还会移除 `hasshadow`（适用于 BM/SM。STM 表中该项名为 `shadow`，因此 STM 不受影响）。满足 `(mask & bits) == bits` 时才构建变体。
- 效果名为 `shaders/rashader` + lowercase(prefix + clean) + `.fx`，从内存文件 `mods/bf2/shaders/RaShader<XX><clean>.fx` 读取（`readEffectFile`，`:1004`）。

| 注册的变体 | 光照 3（`RAPATH 0`） | 光照 2（`RAPATH 1`） | 光照 1（`RAPATH 3`） |
| --- | ---: | ---: | ---: |
| BM，阴影开 / 关 | 1,056 / 576 | 528 / 288 | - / 32 |
| SM，阴影开 / 关 | 84 / 36 | 28 / 12 | - / 3 |
| STM（忽略阴影设置） | 190 | 110 | 20 |

<a id="legacy-effects-shadermanagercpp197-742-effectcpp1061"></a>

### 旧版效果（`ShaderManager.cpp:197`、`:742`、`Effect.cpp:1061`）

宏列表从含 120 项的 `ShaderManagerDefines.inc` 表开始，进行九处替换，然后依次加入 `A2MEnable`/`A2MDisable`（`%X`）、`_FORCE_1_4_SHADERS_`、`_FORCE_1_3_SHADERS_`、过滤设置块（`quality[7]`）、三个 mip 过滤器和两个地形宏（`quality[0]` 为 1 时不添加，为 2 时采用中档，为 3 时采用高档）。共 131 至 135 个宏，没有重复。标志为 0x100（非 NVIDIA）。根文件内容为文件原始字节。`mods/xpack/...` 名称会通过 `FileManager::stripModPath` 解析到挂载的 Shaders 归档。include 使用物理文件（`SwiffMenu` 等使用归档中占位的 `RaDefines.fx`）。不同的宏向量共 3 × 3 = 9 种。

| 类别 | 效果 |
| --- | --- |
| 客户端（19） | BundledMesh、Decals、Font、FSQuadDrawer、LoadingScreen、MeshParticleMesh、Nametag、NonScreenAlignedParticles、Particles、PortedFontShader、PortedMenuShader、RoadCompiled、SkinnedMesh、SkyDome、StaticMesh、SwiffMenu、TerrainShader、Trail、Undergrowth |
| 有条件使用（2） | LightManager_r3x0（`GSRenderPath` 为 2，默认 3，见 `BF2Render.cpp:1334`）、DebugLineGraph（调试图表） |
| 未还原（4） | Rain、Lightning、PostProduction_nv3x、DebugD3DXMeshShapeShader。在原版 `RendDX9.dll` 中存在对应字符串，尚未还原调用方 |
| 编辑器（5，未构建） | SplineShader、Road、LightGeom、QuadGeom、TerrainEditorShader |

归档根目录中还有九个效果，已还原的代码和原版 DLL 都从未引用它们的名称，包括 DebugCircleShader、DebugSphereShader、PointSpriteParticles、PostProduction_r3x0、SimpleAlphaBlendShader、TerrainUGShader、TreeBillboard、TreeMesh、TreeMeshBillboardGenerator。s1b 的清单曾将它们作为候选项编译。

<a id="settings-that-do-not-change-the-request-set"></a>

### 不改变请求集的设置

动态光照 `quality[3]` 只会新增 `Leafpointlight*` 注册项，目录扫描已经构建了这些项。几何、效果、纹理质量和视距均不影响任何编译器输入。调试宏、`GSQuickShaderPermutation`、强制字节和部分精度默认关闭，不列入枚举。

<a id="enumeration-result"></a>

## 枚举结果

共 45 种配置（光照 × 阴影 × 过滤 × 地形，光照 1 不启用阴影）。

| | 每种配置（最大值，L3S1） | 全部 45 种配置去重后 |
| --- | ---: | ---: |
| 效果组 | 1,387（3 个元数据、29 个直接请求、1,330 个生成变体、25 个旧版效果） | 6,634（第 0 顺位的请求） |
| 所有尝试（上限） | 13,618 | 64,288 |
| 不同的根源码 | | 1,387 |
| 不同的 `RaDefines.fx` | | 9 |

去重请求数为 `ra_direct` 2,530 个、`ra_generated` 61,530 个、`ra_metadata` 3 个、`legacy` 225 个。去重依据是键的输入是否相同。如果某个根文件的字面量 include 闭包从不触及 `RaDefines.fx`（只有 `RaShaderDefault.fx` 如此），九种 `RaDefines.fx` 文本就共用同一个键。资源检查显示，唯一挂载的着色器来源是 `Shaders_client.zip`（109 个文件，明文，无混淆魔数）。其他模组和地图归档均不含 `.fx`/`.dfx`/`.mfx`，`mods/bf2/shaders/` 为空。只有一个固定的 Ra 名称无法解析，即 `Water`（扩展包专用，`getShader` 返回默认着色器，不编译）。

<a id="grammar-validation"></a>

## 生成规则验证

以 `--caps s1b-sm2`（s1b 的 SM2 快照）运行枚举器后，使用 `validate_requests.py` 进行以下验证。

| 对照项 | 结果 |
| --- | --- |
| s2 加载器请求（`out/fx-cache-s2*/requests/*.request`，48 个） | 所有 28 个旧版请求（BundledMesh、Font、SwiffMenu，其中 12 个显式以标志 0 存储）都能从枚举得到的根文件、宏和 include 闭包重现**逐字节相同的键**。全部 9 个 Ra 请求（`RaShaderWaterDistant2D`）的根文件和宏均匹配，仅 `RaDefines.fx` 字节不同。另外 11 个为合成对照项，没有对应的引擎根文件。 |
| s1c `jobs.json`（270 次尝试） | 19 次旧版、174 次直接 Ra 和 54 次生成变体的尝试中，宏和标志完全一致。生成的包装源码语义一致（宏、字面量、数组、include 相同），字节有差异。所有 Ra 任务的 `RaDefines.fx` 均有差异。另外 20 个旧版输入不属于客户端类别（2 个有条件使用、4 个未还原、5 个编辑器专用、9 个从未引用名称）。 |
| 三个 `.mfx` 的 D3DX 反射结果 | 每个字符串数组的元素数和字面量集合均与 `fxcompile` 的反射日志匹配。 |

因此 s1b/s2 的 Ra 预热从未产生引擎会查找的键。s1b 写入的 `#define K V\n` 没有行尾空格，且使用了自己的包装格式。枚举器的字节与 `rebuildShaderDefines` 和 `generateShader` 一致。使用 Metal 设备能力后，旧版值也会变化（`SM30 1`，放大过滤为 `LINEAR`）。

<a id="build-and-coverage"></a>

## 构建与覆盖范围

<a id="one-configuration-l3s1f3t3-lighting-shadows-filter-terrain-all-high"></a>

### 单一配置 L3S1F3T3（光照、阴影、过滤和地形均为高）

运行 `prebuild.py --config L3S1F3T3`，使用 Intel i7-8569U（4 核）、BF2 应用包自带的 Wine 及 BF2 的 `d3dx9_25.dll`。第 0 至 2 轮使用一个 `fxcompile` 进程，之后各轮使用四个进程。编译器结果不依赖转换器，因此下表在应用补丁 0005 之后仍然有效（见下文 Metal 部分）。

| 轮次（尝试） | 任务数 | 已发布 | 实际耗时 |
| --- | ---: | ---: | ---: |
| 0 `vs_1_1/ps_1_3` | 1,387 | 82 | 242 秒 |
| 1 `vs_1_1/ps_1_4` | 1,302 | 166 | 266 秒 |
| 2 `vs_1_1/ps_2_a` | 1,136 | 1,116 | 1,392 秒 |
| 3 `vs_1_1/ps_2_b` | 20 | 12 | 133 秒 |
| 4 至 9（八个 SM 变体，全部剩余尝试） | 每轮 8 个 | 0 | 1,580 秒 |

1,387 组中有 1,376 组成功，其中第 0 次尝试成功 82 组，第 1 次 166 组，第 2 次 1,116 组，第 3 次 12 组。引擎针对该配置形成 **3,893 个请求**（各组从首次尝试至首次成功的所有请求），约为 13,618 次尝试上限的 28%。因此在 Metal 设备能力下，引擎会为大部分 Ra 效果选用 `vs_1_1` 搭配 `ps_2_a`，与 Windows 上任何支持 SM3 的显卡一样。某组若提前成功，规格循环就不会执行到 `vs_2_0`。

D3DX 拒绝 2,517 次。引擎均会继续下一次尝试（`compileEffect` 中的 `continue`），因而能继续运行。

| 类别 | 次数 | 引擎行为 |
| --- | ---: | --- |
| X4502 纹理坐标或寄存器引用超出模型范围 | 796 | 继续下一次尝试 |
| X4532 表达式无法映射（包括 ps_1_3 上的 `tex2Dproj`） | 429 | 继续下一次尝试 |
| X4512 在常规表达式中使用纹理坐标 `.w`（ps_1_x） | 356 | 继续下一次尝试 |
| X4510 采样器数量超出模型上限 | 296 | 继续下一次尝试 |
| X4500 程序过于复杂，超出 ps_1_4 能力 | 257 | 继续下一次尝试 |
| X4520 同时读取纹理坐标和采样（ps_1_x） | 190 | 继续下一次尝试 |
| X4516 采样器共用纹理坐标（ps_1_x） | 94 | 继续下一次尝试 |
| X4507 常量寄存器上限 / X4523 依赖读取 | 14 / 14 | 继续下一次尝试 |
| X4521 临时寄存器耗尽 | 8 | 继续下一次尝试 |
| `CompileEffect` 中的 E_OUTOFMEMORY | 60 | 继续下一次尝试，见缺口 3 |
| 「There were no techniques」（`.mfx`） | 3 | 引擎并不编译此类文件，见缺口 1 |

按类型统计，全部 25 个旧版效果均在唯一一次尝试中发布。直接 Ra 效果在第 0 次尝试成功 21 个，第 1 次 4 个，第 2 次 4 个（3D 水面效果）。生成变体在第 0 至 3 次尝试分别成功 36 / 162 / 1,112 / 12 个，另有 8 个始终失败。所有编译成功的结果均已解析、转换并发布（发布失败数为 0）。

在 Intel Iris Plus Graphics 655 上验证 Metal（`metal-compile`、`newLibraryWithSource`），1,376 个条目含 3,227 个 MSL 库。应用补丁 0005 前，**2,763 个编译成功，464 个失败**，失败都源于同一缺陷。对于相对寻址数组内的常量（BundledMesh 骨骼调色板），MojoShader 的 Metal 后端生成 `#define c1 uniforms.uniforms_float4[1];`，末尾的分号破坏了 `r0.w = r0.y + -c1.w;`。补丁移除了这个分号。随后重新构建一个原先失败的条目，2/2 个库编译通过。由于补丁更改了转换器标识，下文的完整集合从头重新构建。

<a id="the-whole-set-all-45-configurations"></a>

### 完整集合的全部 45 种配置

对 `out/c-fx/requests`（全部配置）运行 `prebuild.py --parallel 4 --metal`，使用应用了补丁 0005 的全新缓存。

| 轮次（尝试） | 任务数 | 已发布 | 实际耗时 |
| --- | ---: | ---: | ---: |
| 0 `vs_1_1/ps_1_3` | 6,634 | 667（+3） | 337 秒 |
| 1 `vs_1_1/ps_1_4` | 5,964 | 1,488 | 330 秒 |
| 2 `vs_1_1/ps_2_a` | 4,476 | 4,416 | 1,988 秒 |
| 3 `vs_1_1/ps_2_b` | 60 | 36 | 477 秒 |
| **合计** | **17,134** | **6,607** | **52 分钟** |

（+3）指三个 `.mfx` 元数据任务（`ra_metadata` RaShaderSM/STM/BM）发布了仅含反射信息的记录。2026-11-12 重跑第 0 轮时将它们计入，总数为 670。它们不代表 D3DX 是否接受编译，因此 `refusal_table.py` 会将其排除。重跑中其余 6,631 个拒绝键与 `d3dx-refusals.txt` 完全一致（结果差异数为 0）。

<a id="ati1-the-same-set-on-an-amd-mac-2026-11-12"></a>

### ATI=1 时 AMD Mac 上的同一请求集（2026-11-12）

适配器按项目所有者决定报告真实 GPU 厂商，因此 AMD Mac 生成 `ATI 1` 请求（涉及 Ra 的 `RaDefines.fx` 和 ShaderManager 的宏集合）。已重新生成这些请求并合入同一张表。

```sh
python3 tools/macos/d3dxfx/enumerate_requests.py --caps metal-ati --classes client,conditional,unrecovered \
  --output out/c-fx/requests-ati
python3 tools/macos/d3dxfx/prebuild.py --requests out/c-fx/requests-ati --corpus out/c-fx/corpus \
  --cache out/c-fx/cache-ati --work out/c-fx/prebuild-ati --parallel 4 --max-rounds 4
sh tools/macos/nativefx/build.sh        # out/build/nativefx/tool/nativefx (refusal-keys)
python3 tools/macos/d3dxfx/refusal_table.py --state out/c-fx/prebuild-ati/state.json \
  --requests out/c-fx/cache-ati/requests --merge-with Code/BF2/Platform/Gfx/Effect/data/d3dx-refusals.txt \
  --note "..." --output Code/BF2/Platform/Gfx/Effect/data/d3dx-refusals.txt
```

| 轮次（尝试） | 任务数 | 已发布 | 实际耗时 |
| --- | ---: | ---: | ---: |
| 0 `vs_1_1/ps_1_3` | 6,634 | 565（含 3 条元数据记录） | 268 秒 |
| 1 `vs_1_1/ps_1_4` | 6,069 | 1,593 | 184 秒 |
| 2 `vs_1_1/ps_2_a` | 4,476 | 4,416 | 936 秒 |
| 3 `vs_1_1/ps_2_b` | 60 | 36 | 208 秒 |

第 0 轮比 ATI=0 少发布 105 个任务。这 105 个全部是 RaShaderSM 的 ps_1_3 变体，因原版中的 `#if PSVERSION == 13 && ATI` / `FOOBAR` 检查被 D3DX 以 X3000 拒绝（按组统计，531 组仅在 ATI=0 时发布，没有仅在 ATI=1 时发布的组）。合并新增 17,151 个键（1 个已存在且相同，无冲突），总计 34,198 个键。针对不支持任意分量重排的 ATI 硬件跳过 ps_2_a 的规则始终不会生效，因为 Metal 设备能力设置了 PS20Caps 的第 0 位。

第 3 轮后剩余 24 组，分别是三种高光照质量的 `RaDefines.fx` 文本各自对应的八个 SkinnedMesh 变体（缺口 3）。本轮结束后即停止。单一配置的运行已经表明十次尝试全部失败，第 4 至 9 次尝试还会增加 144 个请求，按 8 组耗时 1,580 秒推算，还要花约 80 分钟执行注定失败的编译。

| 统计项目 | 数值 |
| --- | ---: |
| 形成的请求（唯一键） | 17,134（另有 144 个未运行，见上文） |
| 已编译并发布 | 6,607，即除 3 个元数据组和 24 个 SM 组外的全部效果组 |
| D3DX 拒绝 | 10,527 次，包括 X4502 3,516 次、X4512 1,764 次、X4532 1,542 次、X4520 1,014 次、X4500 1,014 次、X4510 906 次、X4516 444 次、X4507 93 次、X4523 90 次、E_OUTOFMEMORY 84 次、X4521 57 次、无渲染技术 3 次 |
| 已解析并转换为 MSL | 6,607 / 6,607（发布失败数为 0） |
| 编译成功的 Metal 库 | **17,471 / 17,471**（`newLibraryWithSource`，34 秒，无警告） |
| 每种配置的请求数 | 192（L1S0）至 3,845（L3S1），45 种配置合计 82,224 |

按类型看，每次 D3DX 拒绝（包括 `E_OUTOFMEMORY`）都会让 `compileEffect` 继续下一次尝试，与 Windows 完全相同。macOS 现在将被拒绝的键保存为拒绝记录（缓存格式 2），因此缓存已预热时不会再写入记录。耗尽全部十次尝试的组得不到效果（缺口 10）。元数据类别见缺口 1。旧版效果只有一次尝试，失败会在 ShaderManager 缓存中留下一个未绑定的 `Effect`（`ShaderManager.cpp:797`）。本次没有失败。

<a id="size"></a>

### 大小

| 部分 | 大小 | 运行时是否需要 |
| --- | ---: | --- |
| `entries/*/entry.bin`（独立完整包） | 312 MiB | 是 |
| `binary/`（FX2 输入索引，每个条目对应两个，分别使用原标志和 `| 0x800`） | 625 MiB | 是，供引擎的 `.cfx` 路径使用 |
| `entries/` 附属文件（FX2、描述、MSL、反射） | 573 MiB | 否 |
| `requests/`（17,158 份可重放快照） | 476 MiB | 否 |
| **缓存总计** | **2.0 GiB**（运行需 0.94 GiB） | |
| 构建器工作目录 | 3.4 GiB | 否，构建后删除 |

按单个配置统计（条目加二进制索引），L3S1F3T3 约 195 MiB，默认配置 L2S1F2T2 约 100 MiB，L1S0F2T2 约 18 MiB。每条 `binary/` 记录都复制了对应的条目。如果改为保存对源条目的引用，运行时缓存可降到约 0.33 GiB。

<a id="policy"></a>

## 策略

项目所有者已决定（2026-10-31，见 `docs/macos-port.md`「效果编译策略」），最终客户端**无需 Wine** 即可运行。在客户端内原生编译着色器（将 vkd3d-shader 作为库，使用自己的效果解析器，通过 MojoShader 转换到 MSL），不分发预构建缓存。因此本工作包的 Wine 缓存仅用于**开发和参考对照**，不随产品提供。原生路径（c-native-fx）可沿用以下结论和数据。

- **请求集与地图资源无关。** 所有请求均来自引擎的固定列表、Shaders 归档的目录扫描和 `.mfx` 元数据。模板初始化时会构建每个已注册的变体，无论地图是否使用它。逐地图处理没有收益，原生编译器也会遇到同样的 6,634 组。
- **只依赖两对设置。** Ra 效果取决于光照和过滤，对应 9 种 `RaDefines.fx` 文本，阴影设置从中选取子集。旧版效果取决于过滤和地形。加载时进行原生编译也可以按同样方式生成自己的缓存键。
- **规模。** 工作量最大的配置（L3S1F3T3）需要尝试编译 3,845 次，其中 2,469 次是引擎预期的拒绝。原生路径必须拒绝同样的尝试。过于宽松的编译器会让引擎选定被 D3DX 拒绝的 `ps_1_3`/`ps_1_4` 变体，导致效果与参考结果不同。
- **使用对照基准。** `enumerate_requests.py` 列出每个请求及其精确字节，`prebuild.py` 给出每个请求的 D3DX 结果（已发布的 FX2/MSL 或拒绝类别），原生输出可与这些结果对照。
- 缺口 3 中的 **8 个 SkinnedMesh 变体**完全无法通过开发路径生成。已在 `tools/macos/d3dxfx/dev-route-limits.json` 中为 c-native-fx 列出。

开发时，使用 `prebuild.py --parallel 4` 构建完整对照集需要 52 分钟（运行时缓存为 0.94 GiB），单一配置对应的部分不超过 195 MiB。

<a id="cache-format-2-refusal-and-reflection-records"></a>

## 缓存格式 2 的拒绝记录和反射记录

[CHOSEN, not recovered] 这些功能在第一份报告之后为开发路径添加。

| 记录 | 写入时机 | 运行时行为（`Platform/Gfx/Metal/Effect.cpp`） |
| --- | --- | --- |
| 拒绝记录，`refused/<key>.bin` | D3DX9_25 拒绝请求（状态为「ok」以外的任意值）时写入，保存 `D3DXCreateEffectCompiler` 和 `CompileEffect` 的 HRESULT 及错误文本 | `load` 返回 `Error::Refused`，**不记录请求**。`D3DXCreateEffect` 返回 D3DX 的 HRESULT 和错误缓冲区。若 D3DX 已解析源码，`D3DXCreateEffectCompiler` 会成功，随后编译器的 `CompileEffect` 失败，给出 D3DX 的 HRESULT 和文本。引擎继续尝试下一个规格，与使用 D3DX 时完全相同。 |
| 仅反射记录，`entries/<key>/entry.bin` | 源码可解析，但 `CompileEffect` 以「There were no techniques」失败（三个 `.mfx`）。构建器为同一源码添加一个合成技术后编译，生成该 FX2 的描述，移除该技术，再发布不带 FX2 的描述 | `D3DXCreateEffectCompiler` 返回具备完整反射信息的编译器，包括字符串数组及其元素（`GetParameterElement` + `GetString`）、字面量注解及其字符串数组元素。`CompileEffect` 与 D3DX 一样失败。`MetaFx::generate` 不再中止。 |

配套改动包括 `bf2_fx_cache_tool publish-refused`、`publish-reflection` 和 `retarget`。`build-cache.py` 发布两种记录，并支持 `--retarget`。`Entry` 新增 `kind`、两个 HRESULT 和日志。外观接口的 `GetString` 现在会解析字符串数组元素，以前 MetaFx 会在没有任何错误报告的情况下读到空字符串。

**缓存格式或转换器变更会使程序停止，并在消息中说明修复方法。** 当前缓存格式为 2（`CacheVersion`，写入 `identity.json` 的 `version` 字段）。补丁 0005 改变了转换器标识，而键的结构又包含格式版本，因此本次改动之前构建的所有缓存均须重建，旧缓存一律无法加载。客户端指向旧缓存时，会在首个效果处停止并显示以下消息。

```text
[FRONTIER] BF2FX_CACHE_STALE reached: <cache> has cache format 1, this client needs 2 (...).
Rebuild every recorded request with: python3 tools/macos/d3dxfx/build-cache.py --retarget --cache "<cache>" --work out/fxc-retarget
```

`--retarget` 读取每个 `requests/*.request` 快照（仍能读取格式 1 的请求封装），改写工具链标识，删除旧 `entries/`、`binary/`、`refused/`，再通过 Wine 重建所有快照。在 `out/fx-cache-s2-v1` 的副本上实测，11/11 个请求重建成功。受影响的缓存如下。

- 本工作树和克隆工作树中的 `out/fx-cache-s2-*`（s2 夹具）使用前须重新指定目标。G4 效果 GPU 测试现在按内容查找 SwiffMenu/Font 请求，不依赖键。
- **c-asan-heap 的 `out/fx-cache`**（供其客户端运行使用）此次未改动。本分支合并后，该客户端会在 `BF2FX_CACHE_STALE` 处停止，直到在相应工作树中执行 `build-cache.py --retarget --cache out/fx-cache`。该命令只向那个工作树的 `out/` 下写入。
- 默认位置为 `~/Library/Application Support/OpenBF2/FxCache`。由于 `build-cache.py` 只向工作树的 `out/` 下写入，请在那里构建并将 `BF2_FX_CACHE` 指向该目录。
- 本工作包的 `out/c-fx/cache-all`（格式 1）也受影响。其编译器结果仍然有效，上文数据即使用该缓存测得。

验证时，s2 CPU 测试集在重新指定目标的缓存上通过了 827 项检查，缓存含一条拒绝记录和三条反射记录。新增合成检查包括拒收缺少 HRESULT 的拒绝记录、拒绝时不记录请求、没有 FX2 别名的反射记录，以及请求封装版本不匹配。G4 GPU 测试（`macos_metal_device --effect`）通过，覆盖两条创建路径上与 D3DX 完全一致的拒绝失败行为且 `requests.txt` 保持不变，BundledMesh 的 `.mfx` 反射（32 个变体字符串、首尾元素文本、一个字面量的 `reqVertexElement` 注解元素），以及缓存格式过旧时的停止逻辑。

<a id="gaps"></a>

## 缺口

以下情况尚无法通过静态遍历预测，或目前缓存还不能容纳。

1. **元数据反射已在开发路径解决。** 使用上文的仅反射记录。无法创建编译器对象时，`MetaFx::generate` 会中止（`RaShaderPermutator.cpp:771`）。原生路径从自己的解析器获取这些信息，`enumerate_requests.metafx` 对三个文件均重现了 D3DX 的数组和字面量计数。
2. **技术验证。** 离线时，已发布的效果一律视为有效。若 G4 验证器拒绝某项渲染技术，引擎会继续下一次尝试。那些键在枚举上限中，但未预构建，会被记录为未命中。
3. **Wine 下始终无法编译的 SkinnedMesh 变体。** 在光照为高时（`RAPATH 0`，启用 `RaShaderSM.fx` 中的 `_USEHEMIMAP_ && RAPATH == 0`），八个 SM 变体，即 `hasnormalmap|usehemimap` 搭配 `objspacenormalmap`、`hasenvmap`、`hashemiocclusion` 的任意组合且**不含** `hasshadow`，十次尝试均因 `CompileEffect` 返回 `E_OUTOFMEMORY` 而失败，每次耗时 1 至 4 分钟。对应的带阴影变体则在 `vs_1_1/ps_2_b` 下成功。即使使用全新的大地址感知宿主（4 GiB）也无济于事。尚无已知记录表明原版 BF2 会丢失这些材质，因此更可能与 Wine 的堆或地址空间行为有关，推断为非引擎主动拒绝 [INFERRED]。这是**开发路径的限制**，已在 `tools/macos/d3dxfx/dev-route-limits.json` 中列出，供原生路径参考。使用开发缓存且光照为高时，这些蒙皮网格不会绘制任何内容。
4. **设备输入。** 键依赖 Metal 设备能力（`Device.cpp`），包括着色器版本、厂商 0、MaxAnisotropy、缩小及放大过滤的各向异性，以及无多重采样。`HASALPHA2MASK` 和 A2M 代码假定透明抗锯齿探测没有结果（`RendDX9Init.cpp:1495`，检查 `ATOC` 格式并执行 GPU 渲染探测）。任何设备能力或探测变化都会改写所有 Ra 和旧版键。修改 `Device.cpp` 后须重新运行枚举器。
5. **旧版 `RAPATH`。** 已还原的 `updateShaderDefines` 传入字面量 `"0"`，尽管注释引用了 `itoa(g_Renderer[1740])`（`ShaderManager.cpp:214`）。如果修正还原实现，光照 1 和 2 的旧版键会发生变化（3 倍旧版集合）。
6. **未枚举的项目**包括调试宏（控制台的 `disable*`、`showChannel`）、强制 1.4 着色器、`GSQuickShaderPermutation`、部分精度、NVIDIA/ATI 厂商路径、设备重置后的重新启动（相同的尝试链）。每项都对应不同的宏或 `RaDefines.fx` 文本。
7. **扩展包和模组。** `mods/xpack` 会改变 `m_name`（包装源码字节）、水面着色器名称和归档。已有 `--mod`/`--mod-name xpack`，但未执行对应构建。对 `mods/<mod>/shaders/` 下的散装覆盖文件直接拒绝，不对其建模。
8. **未还原的调用方。** Rain、Lightning、PostProduction_nv3x 和 DebugD3DXMeshShapeShader 仅根据 `RendDX9.dll` 中的字符串预构建。字符串扫描无法发现未还原代码中运行时拼接的名称（如 `"Shaders/" + "SkinnedMesh"`）。
9. **引擎的 `.cfx` 缓存。** 首次成功编译后，引擎写入 `@HOME@/mods/bf2/cache/<adapter GUID>_3153_<filter>/<stem>.cfx`，此后使用其中的 FX2 字节创建效果。s2 发布流程已为 FX2 输入建立索引（原标志和 `| 0x800`）。`.cfx` 目录不区分光照，因此更改光照会复用较早的构建，与 Windows 一样。
10. **未命中的开销。** 对于所有尝试均不可用的 Ra 效果，系统不将其缓存为空值。`RaShader::begin`（`RaShader.cpp:1138`）每次绘制都会重新构建，重试全部十次。使用拒绝记录后，这些尝试只需低成本地返回拒绝，无需记录未命中。原生路径无法编译的内容也一样。
