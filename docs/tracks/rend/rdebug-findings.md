<a id="renddx9_r-the-2006-debug-asserts-renderer-as-evidence"></a>

# RendDX9_r 与 2006 年启用调试断言的渲染器证据

<a id="what-this-evidence-is-and-its-limits"></a>

## 证据的来源和局限

`RendDX9_r.dll` 是 DICE 为 BoosterPack2 构建的渲染器，链接于 2006-05-04（约为补丁 1.3 时期），
PDB 路径为 `D:\DiceCanada\BoosterPack2\bin\RendDX9_r.pdb`（未取得 PDB）。
它与原版 1.50 的 `RendDX9.dll` 源自同一源码树，早两年，构建时启用了断言和增量链接。
这份从游戏取得的只读证据位于 `out/rend-evidence/debug-r/`，严禁提交。

使用时遵循以下规则，标记含义同 AGENTS.md。

- **以 1.50 的指令为最终依据。** `_r` 函数体仅提供旧版本线索，不能证明 1.50 的实现。
  未读取 1.50 指令前，不得将 `_r` 的行为、字段偏移或虚表槽位直接用于 1.50 重建。
  例如 LightManager 虚表在 `_r` 中有 196 个槽位，1.50 中有 189 个，即使函数体相同，调用的槽位偏移也会不同。
- `_r` 的 `__FILE__` 可证实包含该 Debug 调用点的 `_r` 函数所在的**文件**。
  要用于 1.50 函数，必须经 `rdebug-map.csv` 匹配，且只能使用 `high` 配对。
  若文件与推测位置不符，按 AGENTS.md 以有实证的 `__FILE__` 为准。
  但从 1.3 到 1.50 期间文件也可能更名，因此出现矛盾时先审查，不自动移动文件。
- `_r` 断言表达式里的成员名（`mRenderView`、`m_tempBackBuffer` 等）采用 2006 年的拼写。
  字段名可作线索，偏移必须取自 1.50。
- 根据相邻 `_r` 函数推断的文件归属（`file_basis=neighbour`）标为 `[INFERRED]`。

<a id="what-_r-contains"></a>

## `_r` 的内容

- `.text` 为 4.2 MB（1.50 为 1.9 MB）。由于采用增量链接，调用和虚表槽位都经过 0x10001000.. 的 `jmp` 跳板。
  未进行相同代码折叠，每个模板实例都有独立函数体。导入同系列的 `_r` DLL，即 `memory_r.dll`、`pcregexp_r.dll` 和
  `textureatlasbuilder_r.dll`。只导出 `initDll`/`deinitDll`。RTTI 仅有六个 CRT/STL 类型描述符
  （`exception`、`bad_cast`、`logic_error`、`length_error`、`out_of_range`、`type_info`），
  没有类 RTTI 或符号。
- 共 178 条不同的 `Code/BF2/...` 源码路径，含 158 个 `.cpp` 和 20 个头文件或 `.inl`。1.50 自身保留 94 条。
- 有 2048 处 `dice::hfe::Debug` 调用。`_r` 调用未内联的 `Debug::Debug(type, file, line, func)`（0x1011D2B0）
  和 `Debug::~Debug`（0x1011D8F0）。布局为 `{type +0, std::string file +4,
  std::string func +0x20, int line +0x3C, ostringstream +0x40}`（MSVC 7.1 字符串，每个 0x1C）。
  1.50 保留的 288 处 Error/Info 调用使用相同的一对函数，位于 0x10074300/0x10074690。
  `_r` 按类型统计有 Assert 1189 处（另有类型 4 共 2 处）、DxAssert 38 处、Error 293 处（另有类型 7 共 7 处）、
  Warning 148 处、Info 75 处、Debug 267 处，另有 27 处的类型保存在寄存器中。
  `func` 参数携带断言表达式。共 553 个不同表达式，其中 309 个提及成员（`m_...` 或 `->`）。
  非断言位置携带写入流的消息字面量。主会话统计的约 268 条类似断言的字符串以字符串为单位，此处按调用点统计。
  主会话的 159 条 `.cpp` 路径与这里的 158 条一致，本表合并了一种拼写变体。
- 每处调用的文件、行号、表达式、写入流的字面量、所属 `_r` 函数和匹配的 1.50 函数都记在 `rdebug-asserts.csv` 中。
  这份已归档的工作表有 2048 行，其中 1988 行 `status` 为 `ok`，其余记录参数回溯中止原因。

<a id="editorrenddx9dll-2006-05-15"></a>

### EditorRendDX9.dll (2006-05-15)

编辑器版本（`D:\bf2editor\bin\EditorRendDX9.pdb`，6 MB）没有额外符号，只导出 `initDll`/`deinitDll`，
RTTI 描述符也是同样的六个。共 160 条路径，其中两条是 `_r` 中没有的
`RendDX9/TextureAtlas/EditorTextureAtlasBuilder/{EditorTextureAtlas,Packer}.cpp`。
它缺少 `_r` 中的 20 条路径，包括 Rain、Lightning、所有 `XpLight*`、`LightMerger`、`SkinnedMeshRenderer`、
`Scroller`、`RaQuadPatchAdapter`、`DecalShadowManager` 和 `RenderStats`。
它属于较早或独立的分支，无法覆盖 `_r` 的全部内容。Debug 函数对位于 0x10160140/0x10160780，共 1855 处调用。
以下是 `_r` 中没有的 26 个断言表达式及其文件和行号。

    ShaderManager.cpp:147 pD3DXEffect; :274 iRead == iFileSize && !pStream->getAvailableBytes()
    StateManager.cpp:692 Sampler < 8;  StateManager.h:88 SIZE < (1<<(8*sizeof(Inx)))
    FSQuadDrawer.cpp:363 m_nextOffset/4 < 32;  RaShader.cpp:352 0
    BundledMeshTemplate.cpp:1193..1220 m_paramParaboloidZValues, m_paramParaboloidValues,
        m_paramLightPosition, m_paramAlphaThreshold;  BundledMesh.cpp:951 m_shadow
    Terrain.cpp:2271 sizeof(indices[0]) == sizeof(U16);  StaticMesh.cpp:702 viewMat && projMat
    SkinnedMesh.cpp:1309 bf2renderer->m_pGBuffers[0];  NametagManager.cpp:2041 it != m_items.end()
    RoadEditable.cpp:2594 pPoints;  LightManagerGetSets.cpp:518 true;  TerrainEditable.cpp:2783 1
    DecalRenderer.cpp:604 (m_prevIndex + batchCount) < MaxDecalCountTotal;
        :620 m_decalBatchCount < MaxDecalBatchCount
    DecalObject.cpp:1015 decal->m_geomVertexCount < MaxProjectedVertexCount; :1086, :1093 (lod/face)
    ShaderManager.cpp:894, EffectManager.cpp:1078 ((HRESULT)(hr) >= 0)

尚未逐函数匹配。使用 `debug_sites.py`，指定构造函数 `0x10160140`、析构函数 `0x10160780` 即可列出调用点。

<a id="function-match-docstracksrendrdebug-mapcsv"></a>

## 函数匹配（`docs/tracks/rend/rdebug-map.csv`）

列为 `addr_150,addr_r,confidence,method,file,line_range,file_basis`。
`file` 表示 `_r` 文件（相对于 `Code/BF2/`）。`file_basis` 取 `site` 或 `neighbour`。
前者表示 `_r` 函数自身有 `__FILE__` 位置，`line_range` 记录其行号。
后者表示两侧最近的有实证的 `_r` 函数同属一个 `.cpp`，标为 `[INFERRED]`。

锚点按以下顺序使用（见 `tools/tracks/rdebug/match.py`）。先看两个映像的 Debug 位置（文件、类型、消息），
再看每个映像中各自只有一个函数引用的 C 字符串，然后看只有一个使用方的导入项。
接着根据关联虚表的同一槽位、被调函数对齐、唯一未匹配的调用方、链接顺序检查（两个构建都保留目标文件次序），
以及空缺中已匹配被调函数集合相等的情况传播。
`high` 要求两条独立证据一致且没有冲突投票。单一锚点为 `medium`，弱证据为 `low`（仅供审查）。
如果虚表或被调函数配对的 `_r` 地址超出相邻高置信度锚点界定的范围，降为 `medium`。

覆盖情况如下。

| 统计项目 | 配对数 |
|---|---:|
| 1.50 函数（Ghidra 排除跳转桩后有 9762 个，另有 1374 个只能通过虚表到达，见下文） | 11134 |
| 全部置信度的已匹配函数 | 4293 |
| `high` | 2294 |
| `medium` / `low` | 1609 / 390 |
| 清单中匹配的 RendDX9 条目（共 9762 项） | 3646（其中 2076 项为 high） |
| 有 `high` 配对的 `todo` 条目 | 1360 |
| 获得 `_r` 文件实证的 `todo` 条目（`high`，自身有 `__FILE__` 位置） | 266 |
| 其中清单原无文件 / 与相邻推断一致 / 与推断不符 | 146 / 78 / 42 |
| 有 `high` 配对且由相邻函数限定 `_r` 文件的 `todo` 条目（`[INFERRED]`） | 360 |

核对结果表明，1.50 函数自身带有 1.50 `__FILE__` 位置的 176 个 `high` 配对在两个映像中的文件名全都一致，
`medium` 配对也有 11/11 一致。3903 个高、中置信度配对中有 39 个超出最近高置信度邻项的链接顺序范围，其中没有 `high`。
按方法类别抽查时，指令数、常量和浮点数集合都匹配。

还发现清单存在缺口。Ghidra 自动分析未为 1.50 中 1374 个仅经虚表到达的入口创建函数。
其中包括一些小型虚读取函数，如 DebugTorusMesh.cpp 已引用的 0x10091B10。
`ledger.csv` 缺少这些函数，映射表有 647 行属于这一类（218 行为 high）。`features.py` 按虚表槽位目标识别它们。

以下命令可复现结果。所有输出均在 Git 忽略的 `out/` 下。


    G="$GHIDRA_INSTALL_DIR/support/analyzeHeadless"
    $G out/rend-ghidra/proj-r renddx9r -import out/rend-evidence/debug-r/RendDX9_r.dll \
        -scriptPath tools/tracks/ghidra -postScript ExportFunctions.java out/rend-ghidra/RendDX9_r
    awk -F'\t' 'NR>1{print $1}' out/rend-ghidra/RendDX9_r/functions.tsv > out/rend-evidence/renddx9r-list.txt
    $G out/rend-ghidra/proj-r renddx9r -process RendDX9_r.dll -noanalysis -readOnly -scriptPath tools/tracks/ghidra \
        -postScript DecompPE.java out/rend-evidence/renddx9r-list.txt out/rend-evidence/RendDX9_r 60
    objdump -d --x86-asm-syntax=intel --no-show-raw-insn out/rend-evidence/debug-r/RendDX9_r.dll > out/rend-evidence/RendDX9_r.s
    R=tools/tracks/rdebug; E=out/rend-evidence; GAME=".../Battlefield 2/RendDX9.dll"
    python3 $R/debug_sites.py $E/debug-r/RendDX9_r.dll $E/RendDX9_r.s out/rend-ghidra/RendDX9_r/functions.tsv out/rdebug/sites_r.csv
    python3 $R/debug_sites.py "$GAME" $E/RendDX9.s out/rend-ghidra/RendDX9/functions.tsv out/rdebug/sites_150.csv 0x10074300 0x10074690
    RENDDX9_150="$GAME" python3 $R/match.py out out/rdebug/map.csv out/rdebug/sites_r.csv out/rdebug/sites_150.csv out/rdebug/asserts.csv
    python3 tools/tracks/rend_ledger.py --rdebug      # adds the r_file column (high, own site)

`rend_ledger.py --rdebug` 追加 `r_file` 列。不加此开关时，清单和汇总与上一版脚本的输出逐字节一致。

<a id="open-items"></a>

## 待解决事项

<a id="objectdrawerflushdeferredgeometry-150-0x100f8c00"></a>

### ObjectDrawer::flushDeferredGeometry（1.50 0x100F8C00）

- `_r` 0x102311F0 对应同一函数，位于 `Geom/ObjectDrawer.cpp`，唯一断言在第 719 行。
  映射表按被调函数和顺序将其列为 `medium`。直接阅读指令后可判定为 `high`。
  除断言前导代码外指令匹配，对头节点位于 +0x14 的树同样正向遍历，对头节点位于 +0x20 的树同样反向遍历。
  每次遍历都以 `(this+0x28, this+0x2C, 1)` 为参数调用 `[[node+0x14]]+0x18`，两次遍历结束后才清空两棵树。
  两处调用方 0x10231830/0x102318E0 对应 1.50 的 0x100F8DE0/0x100F8F30。
- `+0x28` 处的断言是 `mRenderView != 0`，因此 2006 年的字段名是 `mRenderView`，前缀 `m` 后无下划线。
  `+0x2C` 是遮挡体参数，名称未知。
- ObjectDrawer.cpp 中其他位置都没有提及树成员名。两处 Error 消息为 `updateVisible() must be
  drawn before this!`（第 598 和 638 行，`_r` 0x10231EA0/0x1022F710）。
  构造函数 0x102327E0（第 55 行，`bRet`）用头节点分配函数 0x1022F250 构造两棵树，并设置 `+0x64 = 60.0f`。
  性能分析字符串为 `ObjectDrawer_UpdateVisible`/`objectDrawerUpdates`。
- **`_r` 同样没有插入操作。** `_r` 未折叠相同代码，所以各节点类型有独立的辅助函数。
  该类型的头节点分配、单节点删除、区间删除和递归删除函数依次位于 0x1022F250、0x1022FB40、0x10230F80、0x1022F110。
  整个映像有 11 处通过池分配器 0x100F3920 分配 0x1C 字节的节点。这个节点类型只有头节点分配函数，
  没有带值的 `_Buynode` 或 `_Insert`。值占 12 字节（+0x0C..+0x17，映射指针位于 +0x14），
  两个构建均没有代码向其中写入。因此也无法从 `_r` 还原键类型和比较器。1.3 构建中没有向这两棵树填充内容的地方，
  支持将其视为废弃容器。1.50 是否仍然如此需要检查 1.50 自身，若存在插入则必为新增代码。

<a id="geometrytemplatemanager-slots-0x2c-0x1015d940-and-0x30-0x1015d430"></a>

### GeometryTemplateManager 槽位 +0x2C（0x1015D940）与 +0x30（0x1015D430）

- `_r` 的同一虚表在 0x104A7A38，有 25 个槽位。+0x2C 位于 `_r` 0x102CA220，+0x30 位于 0x102C9010，
  除地址外指令与 1.50 一致。+0x2C 返回静态 `std::vector`（0x1052A3FC），atexit 清理函数为 0x1040F580。
  +0x30 返回静态空 `std::string`（0x1052A3DC），并弹出一个未读取的栈字。
- `_r` 中没有相关断言、元素访问或对这两个静态变量的其他引用。与 1.50 一样，vector 清理函数只释放存储空间，
  不循环调用元素析构函数。因此元素类型可平凡析构（指针或 POD）。这只限定范围，无法确定具体类型。
- 两者均在 `Geom/GeometryTemplateManager.cpp` 的一组函数之间（按邻近关系标为 `[INFERRED]`）。
  该文件第 187-335 行的调用点在 0x102C96D0/0x102CA2A0，对应槽位 +0x50 和 +0x3C。
  `_r` 的 +0x34/+0x38 保留两个不同的空函数体（0x101DF0F0/0x101DF100），1.50 将其折叠到 0x100C7EF8。

<a id="light-update-helper-0x100f2740-called-by-rendererrenderframe-at-0x1002fbed"></a>

### 光照更新辅助函数 0x100F2740（由 Renderer::renderFrame 在 0x1002FBED 调用）

- `_r` 0x10227470 对应同一函数。两者都有 348 条指令，除了地址和两个虚槽位偏移外完全相同。
  对同一接收对象的 LightManager 虚表，1.50 调用 `+0x208`/`+0x200`，`_r` 调用 `+0x224`/`+0x21C`。
  虚表在 1.50 中有 189 个槽位，在 `_r` 中有 196 个。该函数在 `_r` 的 renderFrame（0x1008C180，`high` 配对）中位于相同位置。
  前面的调整跳板也匹配，即 `_r` 0x10227460 = 1.50 0x100F2730（`high`）。
- 函数在 `_r` 的 `Geom/LightManager.cpp` 连续区段（0x10224350..0x1022CE10）内，
  因此归入 `Geom/LightManager.cpp`（按邻项 `[INFERRED]`，没有自身位置证据）。
  清单推测为 `Geom/XpLightManager.cpp`。因空缺区间无法一一对应，匹配器漏掉了这对函数。
  它调用的两个读取函数各有 11 条指令且没有断言（`_r` 0x102C6F60/0x102C6F70），仍未命名。
- `_r` 中附近的 LightManager 类归属 `Geom/LightManager.cpp`，可排除 `XpLightManager.cpp`，其方法有自身位置证据。
  enableLight 0x100F2CA0（`_r` 0x1022A2E0）在第 1196/1197 行，断言为 `m_lightSources.find(pLight) !=
  m_lightSources.end()` 和 `m_activeLightSources.find(pLight) == m_activeLightSources.end()`。
  disableLight 0x100F2BB0（`_r` 0x10229670）位于第 1223 行，loadSimpleShadowMaps 0x100F3B20 在第 1326-1377 行。
  一对光源注册函数（`pLight->getClassID() == CID_LightSource`，第 761/792/804 行）也在该文件。
  成员名为 `m_lightSources` 和 `m_activeLightSources`。`_r` 还有 `Geom/LightManagerGetSets.cpp`、
  `LightManagerUpdates.cpp`、`LightManagerUtils.cpp`、`LightMerger.cpp`，以及单独存放 `XpLightManager::` 方法的 `Geom/XpLightManager.cpp`。

<a id="inferred-placements-in-codebf2renddx9-geom-geommisc"></a>

### Code/BF2/RendDX9、Geom 和 GeomMisc 中标记为 `[INFERRED]` 的文件归属

已检查 85 个文件头部的 `[INFERRED]` 文件归属说明。

- **已获实证**（`_r` 中存在相同路径）的有 `Geom/DecalSystem/DecalManager.h`、
  `Geom/DecalSystem/DecalRenderer.cpp`（文件名原标为 `[CHOSEN]`）、`Geom/NameTagRenderer.cpp`
  （`_r` 中拼作 `NametagRenderer.cpp`）、`Geom/NametagManager.h`、`Geom/SkyDome.cpp`、
  `Geom/StaticMeshTemplate.h`、`Geom/TerrainEditableGetSets.cpp`、`GeomMisc/DebugTextWriter.cpp`、
  `GeomMisc/FontSystem/FontSystem.cpp`、`RendDX9/PostProductionFrameWork.cpp`、`RendDX9/StateManager.cpp`。
- **存在矛盾**（`_r` 中文件名相同，目录不同）的有以下几项。
  `Geom/SwiffRender.cpp` → `Geom/SwiffRender/SwiffRender.cpp`（同目录还有 `Scroller.cpp` 和 `TextureCacheManager.cpp`），
  `GeomMisc/MenuRend/FSMoviePlayer.cpp` → `GeomMisc/FSMoviePlayer.cpp`，
  `GeomMisc/MenuRend/Video.cpp` → `Geom/VideoRender/Video.cpp`（VideoTarget::create 0x1015A6D0 → `Geom/VideoRender/VideoTarget.cpp`），
  `GeomMisc/OverlayTexture.cpp` → `GeomMisc/FontRenderer/OverlayTexture.cpp`（setTexture 0x10088100，有自身位置证据）。
- `Geom/LightningManager.cpp` / `WeatherManager.cpp`（“无 `__FILE__`”）在 `_r` 中可见的相关文件有
  `Geom/Lightning/Lightning.cpp` 和 `Geom/Rain/RainManager.cpp`。本次没有匹配到 1.50 函数体，仍为 `[INFERRED]` 候选。
- 其余 70 条文件级归属判断（主要是头文件、控制台及 `.inl` 拆分）在 `_r` 中都没有对应路径，继续保留 `[INFERRED]`。

带 PE 地址的函数级归属如下。除特别注明外，均为 `high` 配对且 `_r` 函数自身有位置证据。

- `RendDX9/BF2Render.cpp:5651` 的 selectShaderArchive 0x10042CD0（“放在唯一调用方旁边”）在 `_r` 中位于 `RendDX9/Ra/RaShaderServer.cpp`。
- `RendDX9/RendDX9Draw.cpp:185` 附近的截图函数中，0x10005640 归属一致（RendDX9Draw.cpp），
  但执行截图的 rendererCaptureScreen 0x10005200 在 `_r` 中位于 `RendDX9/RendDX9.cpp`。
- `Geom/QuadPatch.cpp` 中的 TerrainCuller 函数体（0x100E2D80..0x100E68B0）对应 `_r` 0x102086A0..0x1020DAB0，
  没有自身位置证据。在两个映像中，这段代码都位于 `Geom/Terrain.cpp` 最后一个调用点之后、`Geom/BundledMeshTemplate.cpp` 之前，
  离 `QuadPatch.cpp` 很远。后者第 1671 行的 Error 位于 1.50 0x101885E0 和 `_r` 0x102FF8B0。
  归属尚无实证。链接顺序指向 `Terrain.cpp` 或无断言的 `TerrainCuller.cpp`，与 `QuadPatch.cpp` 不符。
- 以下是标为 `[INFERRED]`/`[CHOSEN]` 的 `.inl` 或头文件拆分及其函数体在 `_r` 中的翻译单元。
  - ParticleRendererTrail.inl → `Geom/ParticleSystem/TrailRenderer.cpp`。
  - ParticleRendererGpu.inl、ParticleRendererCallbacks.h → `ParticleSystemRenderer.cpp`。
  - ParticleRendererNsa.inl → `NSAParticleSystemRenderer.cpp`（中置信度）。
  - ParticleTemplateResources.h → `ParticleSystemTemplate.cpp` / `NSAParticleSystemTemplate.cpp`。
  - BundledMeshMaterial.h（0x100E9520/0x100E9840）→ `Geom/BundledMeshTemplate.cpp`。
  - BundledMeshDraw.cpp 0x10104F70 → `Geom/BundledMesh.cpp`（中置信度）。
  - StaticMesh.cpp:2629 0x100E29D0 → `Geom/Terrain.cpp`（相邻推断）。

以下为清单中未标推断的 `done`/`stop` 条目，其文件归属与有自身位置证据的 `high` 配对相矛盾。
供协调者跟进，完整列表由 `rend_ledger.py --rdebug` 生成。

- `Geom/XpLightManager.cpp` 的 LightManager 方法实际分属 `Geom/LightManager.cpp`、`LightManagerGetSets.cpp` 和
  `LightManagerUpdates.cpp`（enable/disableLight、setDynamicShadowsEnabled 0x1015CEC0、buildShadowCandidateSet 0x10164DC0）。
  fillNormalCubeMip 0x101C3B00 属于 `RendMisc/BumpmapUtil.cpp`。
- `Geom/TerrainDraw.cpp` 中有 7 个函数体位于 `Geom/Terrain.cpp`，包括 drawMain 0x100E0940、lockDynamicIndexBuffer 0x100D8570 等。
- `Geom/NametagManagerUpdate.inl` 中 5 个函数体位于 `Geom/NametagManager.cpp`。
  `NameTagRendererDraw.inl` 中 2 个函数体位于 `Geom/NametagRenderer.cpp`。
- `Geom/UndergrowthSystemLoad.cpp` 中有 3 个函数体位于 `Geom/UndergrowthSystem.cpp`。
  saveDat 0x10146610 在 `io/StreamUtil.inl`（内联辅助函数位置）。
- `Geom/SkinnedMesh.cpp` 中的 findShaderForBits 0x1010EFF0 和 skinnedMeshInitShadowState 0x1010FD00
  属于 `Geom/SkinnedMeshTemplate.cpp`。1.50 在 0x1010EFF0 处的 Debug 调用点已经给出了这个文件名。
- `Geom/StaticMesh.cpp` 中的光照贴图命名辅助函数 0x10197F00/0x10198010/0x10198410 属于 `Geom/StaticMeshLightmapGeneration.cpp`。
- `GeomMisc/FontSystem/FontSystem.cpp` 中的 FontPorted 0x10087560/0x100876A0/0x10087A90 属于 `GeomMisc/FontRenderer/PortedFontRend.cpp`。
  `SwiffFont.cpp` 中的 FontRenderer::init 0x100A1240 位于 `GeomMisc/FontSystem/FontRenderer.cpp`，
  FontSystem::loadFont 0x100A0480 位于 `FontSystem.cpp`，DifFont::load 0x100A4420 位于 `Font.cpp`。
- `RendDX9/RendDX9Init.cpp` 中设备监听器的广播 0x10002530/0x10002590/0x10002600 属于 `RendDX9/DeviceStateServer.cpp`，
  registerRenderPathListener 0x1000D170 属于 `RenderPathServer.cpp`。
- `RendDX9/BufferManager.cpp` 中的 vertexBufferUnlock/BindStream 属于 `RendDX9/VertexBuffer.cpp`，indexBufferLock 属于 `IndexBuffer.cpp`。
- `RendDX9/StateManager.cpp` 中的 rendererDrawIndexedPrimitive/DrawPrimitive 0x10005820/0x10005870 属于 `RendDX9/RendDX9Draw.cpp`。
- `RendDX9/RenderQueues.cpp` 中的 raShaderConstantsConstructInPlace 0x10038BF0 属于 `Ra/RaGlobalShadingSettings.cpp`，
  createRaShaderConstants 0x1003ACA0 属于 `Ra/RaShaderManager.cpp`。
- `Geom/Terrain.cpp` / `Terrain.h` 中 TerrainRawReader 的 read/seek/tell 0x10075E20/40/50 属于 `IO/FileUtil.cpp`。
  0x1013A260（清单中的 `TerrainRawReader::writeU32`）属于 `Geom/RoadTemplate.cpp`，该地址的清单符号可疑。
- 其余单项中，queryReadOcclusionResult 0x10004050 属于 `RendDX9/Query.cpp`，
  `SkyDome.cpp` 引用的 renderFrame 地址 0x1002F7E0 属于 `BF2Render.cpp`，OverGrowth::generateAtlas 属于 `OverGrowth.cpp`，
  acquireGeometry 0x1015EE40 属于 `Overgrowth/Growth.cpp`，QuadPatchDetailLayer::load 0x101BB7C0 属于 `Geom/DetailChart.cpp`，
  particleSystemType1ResolveGeometry 0x10179080 属于 `MeshParticleSystemTemplate.cpp`。

<a id="is-the-ida-database-needed"></a>

## 是否需要 IDA 数据库

第 1 至 4 步无需数据库。上述资料全部取自 DLL 本身。读取 `RendDX9_r.dll.i64` 的价值仅在于查看所有者于 2025-10-10
手动修改的函数名称、注释和类型。如协调者需要，最有用的导出项是名称列表。
在 Boot Camp 虚拟机中用 IDC 脚本通过 `get_next_func` 遍历，将名称不以 `sub_` 开头的每个函数以及所有非默认全局名称按
`address<TAB>name` 格式输出。尽可能同时导出用户注释（`get_cmt`）。
将 TSV 复制到 `out/rend-evidence/debug-r/`，然后通过 `match.py` 的映射把这些名称关联到 1.50 地址。

<a id="ida-databases-i64"></a>

## IDA 数据库（.i64）

所有者于 2026-11-04 确认，`RendDX9_r.dll.i64` 和 `BF2_r.exe.i64` 数据库几乎没有人工处理的内容（无有意义的重命名），
相对 `RendDX9_r.dll` 本身没有提供额外信息，可忽略。
