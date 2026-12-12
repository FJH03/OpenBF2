<a id="editor-console"></a>

# 编辑器控制台

编辑器通过引擎控制台提供编辑操作。Console 面板、批处理脚本和撤销历史都使用相同的命令绑定。
环境准备见[编辑器构建指南](building.md#editor)，设计见[编辑器架构](architecture.md#the-editor)。

编辑器通过 `mainConsoleObjects` 注册自己的命令组，例如 `EditorSelection.*` 和 `EditorObject.*`。
引擎另有一组 `Editor.*` 命令，属于共享的 `ModuleToolObject` 代码，仍待还原。
下列编辑器专用绑定不实现该命令组。

<a id="run-an-edit"></a>

## 执行编辑操作

打开关卡后，可用以下命令选中一个当前存在的对象，将它向上移动一米，再撤销此次移动。

```text
EditorSelection.select 1234
EditorSelection.translate 0/1/0
EditorHistory.undo
```

将 `1234` 换成现有对象 ID。控制台还可将模板名或 `template:n` 解析为对象引用。
`n` 是该模板当前的根对象按 ID 排序后从零开始的序号。
若要用模板引用替代数字 ID，请先确认对应绑定接受该写法。

修改命令成功时通常返回空文本。查询和部分编辑操作成功时会返回有用的信息，所以 Console 面板有输出不一定是错误。
命令被拒绝时会报告原因，例如引擎解析错误、命令未知或参数数量不正确。

批量操作时，可用 `+runConFileAndClose <script>` 运行控制台文件。
指定的 `+save...AndClose` 操作会在脚本完成后执行。可用的保存开关见编辑器的 `+help` 输出。

<a id="understand-undo"></a>

## 撤销机制

撤销记录包含控制台脚本。例如，回放变换时先激活对象，再设置完整矩阵。

```text
EditorObject.activate 1234
Object.absoluteTransformation [1/0/0/0][0/1/0/0][0/0/1/0][10/20/30/1]
```

撤销脚本保存旧矩阵，重做脚本保存新矩阵。使用完整矩阵可以同时保留缩放、位置和旋转。
激活操作会设置引擎的 `Object.*` 游标，激活失败时清空游标。

历史回放使用 `runConsoleScript`，遇到首个编辑器错误或控制台返回任何非空文本时都会停止。
因此回放脚本必须使用成功时无输出的设置命令，不能使用查询命令。交互式执行器 `runConsoleLine` 则允许显示成功信息。

如果某个操作既非编辑器命令也非属性查询，就无法预知它对历史记录的影响。
Console 面板和批处理执行器会在执行这类操作时清空历史，防止回放过时的撤销记录。
目录中列出的编辑器命令不一定都能撤销，以下说明会标出立即写入和使用专门回放方法的操作。

<a id="command-catalogue"></a>

## 命令目录

命令按工作流程分组。服务接口声明见 [EditorConsole.h](../Code/Tools/BF2Editor/Framework/EditorConsole.h)，
准确签名和其他命令以 [EditorConsole.cpp](../Code/Tools/BF2Editor/Framework/EditorConsole.cpp) 中的当前绑定为准。

以下代码块只描述语法，不能作为完整脚本直接运行。尖括号标出参数，`|` 分隔可选项或同一组中的方法。
出现首个完整命令名后，后面的简写方法名沿用该命令组，直到出现另一个完整命令名。
括号内说明行为。字符串参数含空格时请加引号。

<a id="objects-and-selection"></a>

### 对象与选择

选择命令作用于当前编辑会话。像素坐标相对于编辑器窗口，向量使用斜杠分隔的世界坐标。
旋转角按偏航、俯仰、滚转的顺序给出，单位为度。

```text
EditorObject.activate <id>            将引擎当前对象（“Object.*” 游标）设为对象 #id

EditorSelection.clear | select <id> | add <id> | pickAt <x> <y> | pickAdd <x> <y> |
                selectTemplate <name> | info

EditorSelection.translate <x/y/z> | rotate <yaw/pitch/roll> | setPosition <x/y/z> |
                setRotation <yaw/pitch/roll>       （可撤销，角度单位与 Object.rotation 相同，均为度）

EditorSelection.setLayer <n>                       （可撤销，修改 Object.layer）

EditorObject.create <template> <x/y/z> <yaw/pitch/roll> <layer>   （可撤销）

EditorObject.placeAt <template> <x> <y>   （可撤销，在窗口像素 x, y 下方的表面创建）

EditorSelection.delete | duplicate | snapToGround                  （可撤销）

EditorSelection.box | boxAdd | boxToggle <x0> <y0> <x1> <y1>      （窗口像素坐标定义的矩形）

EditorSelection.replace <template> | copyTransform | pasteTransform | snapToGrid <step>

EditorClipboard.copy | cut | paste | pasteAt <x/y/z>

EditorSelection.setProperty <group | disableChildren | notInAI | isOvergrowth | lightSourceMask |
                             controlPointId> <value>

EditorSelection.groupNew | ungroup | selectGroup   （Object.group，前两项可撤销）

EditorSelection.anchorInfo | alignStamp | align | raiseByAnchor   （锚点，后两项可撤销） | setAnchor <x/y/z> | anchorToBox <bottom|origin|corner0..7> | resetAnchor
                （模板的锚点，可撤销）以及 EditorGizmo.pivot <0 object | 1 anchor> |
                anchorMode <0|1> （移动操纵器用于移动锚点）
```

<a id="history-and-replay"></a>

### 历史记录与回放

用面向用户的编辑命令创建历史记录。已保存的历史脚本通过 `recreate`、`remove`、
`applyChange` 和 `applyEdit` 等方法回放。

```text
EditorHistory.undo | redo | clear

EditorObject.recreate <id> <template> <matrix> <layer> | remove <id>   （用于回放历史记录）
```

<a id="camera-gizmo-and-panels"></a>

### 相机、操纵器和面板

这些命令控制导航和编辑器主界面。混用不同命令组的宿主命令在切换分组时保留完整命令名。

```text
EditorCamera.frameSelection

EditorGizmo.mode <0 select | 1 move | 2 rotate> | space <0 world | 1 local>

EditorView.markers <0|1> | combatAreas <0|1>       （游戏标记和战斗区域）

EditorView.panel <name> <0|1>                      (Log, Engine, Resources, Selection, Objects,
                                                     History, Console, Layers, Profiler)

EditorCamera.mode <0 free | 1 top-down | 2 orbit | 3 follow the terrain> | setPosition <x/y/z> |
             resetPosition | setSpeed <m/s> | resetSpeed | info | addBookmark | toggleBookmark |
             bookmark <1|2> | bookmarks   （原版宿主的两个相机位置书签）

EditorClipboard.pasteInPlace | EditorCamera.fromSelection | EditorLevel.snapAllToGround | saveLists |
             levels | open <level> | EditorView.pauseUpdate <0|1> | levelViewDistance <0|1>   （补列原命令目录遗漏的宿主命令）

EditorTools.customCommands | setCustomCommand <1..3> <line> | setCustomFile <1..3> <file> |
             runCustomCommand <1..3> | runCustomFile <1..3>   （原版宿主的自定义命令）
```

### 相机和预览转台的角度

编辑器以度为单位，零偏航朝向 +Z，正偏航转向 +X，正俯仰向上。连续旋转后，
`EditorCamera.info` 和书签记录等效朝向，偏航保持在 (−180°, 180°]，不记录圈数。
鼠标俯仰限制在 ±89°。切换到环绕模式时，如果中心在相机正上方或正下方，则保留原偏航。

`EditorPreview.turntable` 使用启动或刷新预览时的模型轴和当前转角重建朝向，
保留轴的缩放和模型的当前位置。转速可正可负，设为 0 时停止。相机和转台共用
[`Rotation.h`](../Code/BF2/Math/Rotation.h) 中的数学函数。

Win64 客户端的本地自由摄像机也使用这套角度累加算法。水平输入绕世界竖轴旋转，
垂直输入绕相机右轴旋转，俯仰可连续越过竖直方向。外部设置新朝向时会重新读取角度。
这项主动改动不影响跟随镜头、游戏录像的角度记录或 `Object.rotation` 的读写规则。

<a id="levels-and-layers"></a>

### 关卡和图层

保存会写入关卡数据，打包则生成供游戏安装使用的关卡归档。
`saveAs` 以新名称复制已保存的关卡，并可打开副本。
`create` 与原版编辑器的 Create new terrain 一样，在已打开关卡的同级目录创建新关卡。
除相应命令列明的差异外，生成文件与原版编辑器逐字节一致。图层可见性和锁定状态控制编辑器视图。

```text
EditorLayer.hide <n> | show <n> | lock <n> | unlock <n> | select <n>   （编辑器视图）

EditorLevel.status | save                          （关卡对象文件）

EditorLevel.preview | previewAll | previewDiff <n> | writePreview | dropPreview
             （新增。按编号预览保存时将写入的文件及其替换对象，previewAll 对应重新保存。
             预览不写磁盘，将结果保留为待保存内容。previewDiff 将文件 n 与磁盘文件比较，
             文本显示统一格式的差异，其他文件显示大小。若预览后未发生改动，writePreview 写入待保存内容，
             否则会拒绝写入）

EditorLevel.backups | restore <name|#n>
             （新增。每次将整个关卡作为一次操作保存。先将要替换的每个文件连同清单备份至
             bf2editor/Backups/<mod>/<level>/<date and time>/。若写入失败，会还原已替换的文件，
             避免关卡只保存一部分。backups 从新到旧列出备份，#0 为最新一次。
             restore 撤销指定保存及其后的全部保存，将关卡恢复到该次保存前的状态。
             恢复本身也作为一次带备份的保存执行。所有改动须先保存，随后编辑器会重启并打开该关卡。
             Options 默认保留最近 10 次备份）

EditorLevel.pack <mod folder>                      （打包供游戏使用的关卡 client.zip / server.zip）

EditorLevel.saveAs <name> <open 0|1>               （将已保存的关卡复制到 Levels/<name>，可选择随后打开）

EditorLevel.create <name> <size/scale/height/lowResSize|default> <open 0|1>
             （在 Levels/<name> 创建新关卡。高度图为默认高度的平面，所有地块使用
             bf2editor/Content/Terrain 中的原版默认纹理，并生成关卡脚本和 terraindata.raw。
             default 使用原版对话框的 1024/2/25/256。与原版有所区别的部分如下。
             Sky.con 保留 Init.con 调用时使用的大小写，地图说明和光照图集索引使用占位文字，
             地块纹理名保持小写，每个地块都生成黑色低细节贴图，编辑器贴图到首次保存地形时生成，
             地形 LOD 数据块取自当前打开关卡的 terraindata.raw。
             另新增空的 gpm_cq 16 玩法图层，缺少它时游戏和本编辑器都无法加载关卡。
             选择 open 1 后，编辑器将重启并打开该图层）

EditorLevel.layers | switchLayer <mode> <size> | duplicateLayer <mode> <size>

EditorGameplayLayers.overview | compare <mode> <size> | compareNone   （显示每个图层的控制点和战斗区域，可在当前图层旁显示另一图层）

EditorLevelSettings.list <group|all> | get <key> | set <key> <value> | spawnCameraFromView
               （可撤销，回放用 apply <key> <value> | unset <key>）

EditorLayer.status | list | add <name> | rename <id> <name> | filters <id> <"modes"> <"players"> | disable <id>
             <0|1> | active <id> | remove <id> [move|delete]   （沿用原版图层模型，以 Editor/Layer.con 和
             Editor/GamePlayObjects.con 为准，保存时从中生成各游戏模式文件。回放用 applyLayers）
```

<a id="gameplay-and-sound"></a>

### 玩法与声音

玩法命令可创建或编辑关卡自有模板、战斗区域、环境音和补给关系。命令目录也标出了撤销回放使用的底层方法。

```text
EditorTemplate.set <template> <property> <value> | apply <..same..> | remove <template> <key> |
               lines <template>                    （关卡文件定义的模板）

EditorGameplay.create <kind> <name> <x/y/z> | createHere <kind> <name> |
               createEffectArea <name> <effect> <x/y/z> | createEffectAreaHere <name> <effect>
               （可撤销，创建有独立模板的生成器、出生点、控制点、触发器或效果区域） | rename <template> <new name>   （可撤销，重命名模板及其对象，回放用 applyRename <from> <to>）

EditorCombatArea.list | info <name> | create <name> <x/y/z> <size> | createHere <name> <size> |
               delete <name> | movePoint <name> <index> <x> <z> | insertPoint <name> <index> <x> <z> |
               removePoint <name> <index> | set <name> <team|vehicles|layer|usedByPathFinding|inverted>
               <n> | manager <use|timeAllowedOutside|damage> <value> | select <name> <point> |
               deselect     （可撤销，回放用 sync <name> | syncManager）

EditorSound.list | info <name> | move <name> <x/y/z> | create <name> <file> <x/y/z> |
               createHere <name> <file> | delete <name> | select <name> | deselect
               （可撤销，回放用 apply <name> <x/y/z> | remove <name> | restore <name>）

EditorGameplay.supplyGroups | groupControlPoints | ungroupControlPoints | connectSupply <team> <supply> <group> |
             disconnectSupply <group>   （编辑所选控制点模板上的补给线和控制点组，
             可撤销，回放用 applyGroup / applySupply）
```

<a id="object-templates-materials-and-animation"></a>

### 对象模板、材质和动画

这些工具分别编辑相应的模板、材质、动画或向导数据。若某组列出保存命令，请使用该组的命令保存。
各操作的说明会注明回放命令。

```text
EditorMaterial.status | list | info <id> | cells <id> | cell <a> <b> | set <id> <property> <value> |
             add <name> | addAs <name> <id> <type> | remove <id> | addCell <a> <b> | removeCell <a> <b> |
             setDamageMod <a> <b> <value> | setTemplate <a> <b> <effect|decal|sound> <index> <name|""> |
             save | extract   （材质编辑器。原地编辑 Common/Material 下的两个文件并实时作用于引擎。
             可撤销，回放用 applyEdit <id> <before|after>）

EditorAnimation.systems | open <path> | status | tree | list <kind> | select <kind> <name> | selected |
             set <property> <value> | unset <property> | setSystem <property> <value> | unsetSystem <property> |
             addTrigger <type> <name> | addBundle <name> | addValueHolder <name> <"min normal max"> |
             addAnimation <.baf> | addEvent <name> | removeAnimation <.baf> | removeEvent <name> |
             setStart <animation|event> <name> <seconds> | setLength <.baf> <seconds> | link <child|bundle>
             <name> | unlink <child|bundle> <name> | delete | timeline [bundle] | joints <folder> [list] |
             copySystems <template> <source template> | point <template> <1p|3p|seat> <path> | save
             （动画编辑器。针对选中对象原地编辑 .inc 文件。可撤销，回放用 applyEdit <id> <before|after>）

EditorObjectTemplate.files <template> | lines <template> | engineValue <template> <property> |
                set <template> <property[#index]> <value> |
                remove <template> <property[#index]> | children <template> | addChild <template> <child>
                <x/y/z> | moveChild <template> <child[#n]> <x/y/z> <yaw/pitch/roll> | removeChild
                <template> <child[#n]> | components <template> | componentClasses | addComponent
                <template> <class> | removeComponent <template> <class> | show <template> | new <class>
                <name> [folder] | clone <template> <name> [folder] | newChild <parent> <class> <name>
                <x/y/z> | inherit <template> <source> | rename <template> <new name> | changeType
                <template> <class> | fixes <template> （为可摧毁对象补齐缺失的网络同步信息或 Armor，与原版对象编辑器相同） | save
                （对象编辑器。原地编辑模板的 .tweak / .con 文件。set 和 remove 可撤销，
                回放用 applyEdit <id> <before|after>）

EditorPreview.show <template> | refresh | reset | frame | turntable <deg/s> | camera <n> | info | clear
                （对象编辑器预览器。在关卡旁显示该模板的对象、网格、包围范围和中心。
                该对象不会保存，也不可拾取）

EditorPreview.showParts <0|1> | parts | pick <n|-1> | movePart <n> <x/y/z> | turnPart <n> <degrees>
                （新增。在视图中显示预览对象的各部件。子对象按模板指定的位置显示，
                标出座位、相机和每个座位的士兵出口。setSoldierExitLocation 和 altSoldierExitPosition
                使用座位坐标系，按引擎放置士兵的方式上移半米。
                点击部件标记可选中，使用操纵器移动它，或在旋转模式下转动子对象。
                松开鼠标时，写入子对象的 setPosition / setRotation 或座位出口配置行，
                记为一次可撤销编辑并重新生成预览。movePart 和 turnPart 分别按世界偏移量移动部件、
                绕世界坐标的竖直轴旋转部件）

EditorWizard.load | rules | run <category> | items | tick <index|"label"> <0|1> | execute | prompt |
                answer <text> | cancel | check <row> <0|1> | checklistOk  （对象向导。对选中对象树应用原版规则文件，解决问题时直接修改模板文件）
```

<a id="terrain-and-vegetation"></a>

### 地形与植被

地形笔画和植被绘制有专门的回放记录。以下命令区分世界坐标、扇区索引和序列化配置。

```text
EditorTerrain.info | height <x> <z> | brush <mode|size|strength|raise|lower|height> <value> |
              stroke <x> <z> <ticks> | strokeSecondary <x> <z> <ticks> | tool <0|1> |
              exportHeightmaps <directory> | sectors | sector <x> <z> <0|1> |
              importSurrounding <raw file> | smoothEdges <width> <amplitude> <falloff> | seaLevel <h>
              （回放用 applyChange <id> <before|after>、applySector <x> <z> <0|1> 和 applySeaLevel <h>）

EditorTerrain.view | technique <n>   （可编辑地形的显示方式。0 颜色贴图和光照贴图，1 网格，
              2 地形等高网格，3 细节图层，4 低矮植被叠加，5 高大植被材质，
              6 高大植被阴影，7 基础绘制。5 和 6 要求关卡包含高大植被）

EditorTerrain.brush mode overgrowth | brush overgrowth <material|shadow> | brush material <1..15> |
              brush shadow <0..255>   （高大植被笔刷。一个按钮绘制关卡的植被材质或阴影贴图，
              另一个按钮擦除。不可撤销） | generateOvergrowth
              （根据编辑器暂存目录中的贴图重新生成植物。保存关卡时写入高大植被文件，
              包括贴图和重新生成的碰撞脚本。仅在植被类型改变时写入图集。
              打开关卡时与原版编辑器一样，以编辑器模式载入高大植被。
              标记为 isOvergrowth 的静态对象（如卡坎德的棕榈树）按对象本身绘制，
              植物根据贴图生成。游戏通过 OvergrowthCollision.con 创建的对象不会出现在编辑器的关卡中）

EditorTerrain.showSector <x> <z> <0|1> | shownSectors   （控制主地块周围绘制的扇区，x 和 z 范围为 -1..1。
              打开关卡时显示标记为已修改的扇区，保存地形时这些扇区会编入游戏的外围地形环。
              此命令仅影响视图，是否保存由 EditorTerrain.sector 决定）

EditorTerrain.compile   （将绘制的贴图写入暂存目录，再按原版编辑器保存地形的方式在其中编译地形。
              Levels/<level>/terraindata.raw 包含每个地块的顶点、边界和细节图层（取自编辑器细节贴图），
              还包含标记为已修改的外围扇区和剔除器。扇区按原版保存规则由 Heightdata.con 的
              setModified 或 EditorTerrain.sector 指定，新建关卡没有此类扇区。
              LOD 块和文件头的其他值取自关卡原文件。
              对上次编译后绘制过的地块，生成游戏需要的纹理。细节贴图由编辑器细节贴图尺寸减半得到，
              若地块绘制编号大于 2 的图层则用 R5G6B5，否则用 DXT1。低细节贴图按渲染器规则生成，
              红色通道记录低细节类型 1，蓝色通道记录类型 2，尺寸减半至 256，使用带 mip 的 DXT1。
              颜色贴图也使用带 mip 的 DXT1。某个图层的低细节类型改变时，重建全部地块的低细节贴图。
              类型未知时一律不重建，见 EditorGround。
              此命令不改动关卡文件。若高度、绘制内容或地表属性改变，EditorLevel.save 会编译并复制文件，
              高度改变时连同高度图一起复制。
              与原版不同，只有绘制过的地块才会生成新纹理。原版会根据原版关卡未附带的编辑器贴图，
              重写全部地块的纹理和外围扇区的低细节贴图。纹理由编辑器自带的编码器生成，不调用 nvdxt。
              绘制过的地块直接使用编辑器颜色贴图，原版则会将地块连同道路一起渲染到颜色贴图。
              保存修改过的高度需要 +editableTerrain 1）

EditorTerrain.brush mode paint | brush paints <detail|color|both> | brush layer <0..5> |
              brush colorSource <texture|color> | brush color <r/g/b>   （绘制笔刷，笔画写到渲染器的编辑贴图中） | merge <detail|color|both|-> |
              clearEdits <detail|color|both|->   （保留或丢弃上次合并以来的笔画。- 表示使用笔刷当前设置。
              保存关卡会把绘制的贴图写入关卡的 Editor 目录并编译地形，使游戏能显示绘制结果，
              详见 EditorTerrain.compile。未合并的细节笔画也会保存。随后清除这些笔画，
              对应地块会被标记为已修改，下次保存的结果就不含这些笔画。
              渲染器保存时会将颜色笔画提交到颜色贴图，之后无法用 clearEdits 清除）

EditorGround.layers | set <layer> <property> <value> | misc <property> <value> | removeLayer <layer>
              （Editor/GroundProperties.con 随关卡保存。可撤销，回放用 apply <layer> <property> <value>。
              图层属性包括 detailTexture、colorTexture、color <r/g/b>、material、topTiling、
              sideTiling <x/y>、yOffset、planeMap <0|1>、colorTiling <x/y>、lowDetailType、envMap <0|1>。
              misc 或图层 -1 的属性为 farTopTilingHi、farTopTilingLow、farSideTiling <x/y>、
              farYOffset、lodSwitchDistance。材质与远景设置会写入文件，暂未应用到渲染器。
              使用图层纹理绘制颜色及擦除颜色均需要该图层的颜色纹理。低细节贴图中的 lowDetailType
              取值为 0 无、1 红色、2 蓝色。新增处理如下。若所有图层都没有低细节类型
              （编译后的地形不保存这些类型，原版关卡也不附带此文件），打开关卡时会尝试从已编译的
              细节和低细节贴图还原类型。如果推算结果与贴图不够吻合，类型就保持未知，
              保存时保留关卡原有的低细节贴图）

EditorUndergrowth.info | tool <0|1> | material <id> | radius <m> | paint <x> <z> | erase <x> <z>
              （密度图为 Undergrowth.raw，回放用 applyChange <id> <before|after>） |
              setting <key> <value> | materialHeight <id> <value> | type <id> <type> <key> <value>
              （配置文件为 Undergrowth.cfg，回放用 applyConfig <id> <before|after>）
```

原版编辑器保存地形时会丢失原版关卡的图层。为避免此问题，以下两项行为有意作了调整。
关卡缺少 `Editor/GroundProperties.con` 时，从 `terraindata.raw` 中已编译的地形图层初始化地表属性。
原版会从空图层开始，保存后的 `terraindata.raw` 也就没有图层名称。
关卡没有编辑器细节贴图时，编辑器会转换关卡中已编译的细节贴图，并放入暂存目录。
原版会从整个地形只使用同一图层的默认贴图开始。
保存绘制过的贴图时，会保留关卡原文件中高度图的材质（声音、效果和抓地力）。
原版保存时从图层材质重新生成这些数据，会将原版关卡的相应数据清零。关卡原文件只在保存时改动。

<a id="roads-and-splines"></a>

### 道路和样条

关卡加载时同时打开可编辑道路。先加载模组的道路模板（对象归档或模组独立对象目录中各个
`Objects/Roads/Splines/<name>.con` 的 `if v_arg1 == BF2Editor` 分支），
再加载关卡的 `Editor/Splines.con` 和 `Editor/Roads.con`。
每条道路都是渲染器在样条上使用模板创建的可编辑道路，由道路队列绘制。
打开时默认使用原版编辑器最初显示的 ghost 快速预览。编辑可撤销，回放用 `applyEdit <id> <before|after>`。

```text
EditorRoad.info | splines | roads | templates | spline <id> | road <name> | template <name>
              （查询。template 返回保存时将写入的脚本）

EditorRoad.splineCreate | splineCreateAs <id>   （创建空样条。新样条默认把新增和移动的点吸附到地面，吸附模式为 3） | splineAdd <id> <x/y/z> |
              splineInsert <id> <index> <x/y/z> | splineMove <id> <index> <x/y/z> |
              splineRemovePoint <id> <index> | splineSet <id> <snapModes|lineWidth|stepSize> <value> |
              splinePoint <id> <index> <speed|delay|direction|sound> <value> |
              splineDelete <id>   （连同样条上的道路一起删除）
              （吸附位为 1 新增点、2 移动点、4 曲线采样点、8 带状网格边缘。
              道路从第二个点延伸至倒数第二个点，至少需要四个点才能生成）

EditorRoad.templateCreate <name> | templateCreateFrom <name> <template> |
              templateSet <name> <width|maxTesselatedError|blendFactor|priority|material|
              fadeOffDistance|texture0|texture1|mirror0|mirror1|scale0|scale1> <value> |
              templateDelete <name>   （纹理 0 为主图层）

EditorRoad.create <name> <spline id> <template> [<noise seed>] |
              set <road> <textureScaleOffset|persistence|range|octaves|priority|fadeStartLeft|
              fadeStartRight|fadeEndLeft|fadeEndRight|seed|spline|template> <value> |
              rename <road> <name> | delete <road>
              （新道路沿用原版道路处理器的边缘噪声，持续度为 0.2，范围 -0.15..0.15，三个倍频层）

EditorRoad.build <road|*> <final|ghost>   （控制绘制的道路，状态不保存，打开道路时默认使用 ghost 预览）

EditorRoad.apply <road>   （对应原版 Apply spline。通过可编辑高度图簇，将道路覆盖范围内的地面调至路面高度，
              范围按模板宽度外加 2 米和噪声范围确定。随后重新生成道路，整个过程记为一次可撤销地形变更。
              编辑器渲染器沿用 2006 版编辑器的 8 位目标。1.50 版代码在当前显卡上使用浮点目标，却未写入高度。
              投影目标按道路尺寸确定，不使用显卡所能提供的最大纹理，后者在 32 位编辑器上会因内存不足
              而读回失败，导致整个矩形被压平到道路最低点。复制失败时会尝试更小的目标。
              若道路存在起伏但投影仍只返回单一高度，操作会被拒绝并撤销）

EditorRoad.splineCopy [<id>] | splinePaste   （原版复制与粘贴操作。粘贴时渲染器将样条连同设置和点属性
              向侧面偏移 1 米复制，每粘贴一次再偏移 1 米。新样条会成为当前样条，可撤销）
EditorRoad.splineMark [<id> <point>] | splineMerge [<id> <point>]   （原版合并操作。先标记一条样条的连接点，
              再将其与指定样条或当前样条在指定点合并。如果该点不是后一条样条的起点，
              则把已标记样条的点接在后一条的末端，标记点为起点时保持原顺序，否则反转，然后移除已标记样条。
              若该点是后一条样条的起点，则把后一条的点接在已标记样条的末端，并移除后一条。
              整个过程记为一次可撤销编辑。若待移除的样条上有道路，须先断开道路连接）

EditorRoad.activeTemplate <template> | connect <name> [<template>] | disconnect   （原版 Connect 和 Disconnect。
              在当前样条上使用当前模板或指定模板创建具名道路，失败时提示
              "No active spline!" 或 "No active RoadTemplate!"。移除当前样条上的道路时，
              若无道路则提示 "Spline has no road!"。两项操作均可撤销）
EditorRoad.refresh   （按模板重新生成全部道路，与原版 RefreshRoads 一致）
EditorRoad.cleanFolder [0|1]   （沿用原版 Clean Road Folder 的查找方式，报告关卡 Roads/*.mesh 中
              既没有可编辑道路生成、也未由 CompiledRoads.con 加载的网格。原版会打开删除界面，
              对于原版关卡会列出所有道路。此处传入 1 时将文件移至 Roads/Unused，不删除任何文件）

EditorRoad.tool <0|1> | activeSpline <id|-1> [<point>] | showSplines <0|1>
              （视图中的道路工具。点击地面向当前样条添加点，无当前样条时新建。
              按住一个点会选中所在样条并拖动该点，Ctrl+单击或 Delete 删除点，
              在当前样条曲线附近 Alt+单击可插入点。每个操作均可撤销。
              样条绘制为曲线和点。Roads 面板列出样条、道路、模板及其设置）

EditorRoad.save   （仅保存道路。所有可编辑道路都重新编译，即使未修改也一样。
              EditorLevel.save、+saveRoadAndClose 和 +saveAndClose 在道路变化时写入）

SplineManager.CreateInstance | SetId | SetControlPointSnapModes | setLineWidth | setStepSize |
              AddControlPoint <x/y/z> | SetSpeed | SetDelay | SetDirection | SetSound | End
Road.CreateInstance "<name>" <spline id> "<template>" [<seed>] | SetTextureScaleOffset |
              SetPersistance | SetRange | SetOctaves | Prio | FadeDistAtStartLeft | FadeDistAtStartRight |
              FadeDistAtEndLeft | FadeDistAtEndRight
RoadTemplate.CreateInstance | SetName | SetWidth | SetMaxTesselatedError | SetBlendFactor |
              SetFadeOffDistance | SetPrio | SetMaterial | SetIsPrimaryTexture <1|0>
RoadTemplateTexture.SetTextureFile | SetMirror | SetScale
              （原版编辑器写入三个文件的命令，各自构建最近开始定义的样条、道路或模板。
              不可撤销。不接受 SelectSpline、Undo 等原版界面命令）
```

保存时按照原版写入方式生成 `Editor/Splines.con` 和 `Editor/Roads.con`，通过渲染器编译每条道路
（生成 `CompiledRoads.con` 中的条目和 `Roads/<road>_compiled.mesh`），
并将每个改动过的模板脚本连同 `_compiled.con` 和 `_compiled.dat` 写入模组的独立对象目录。
与原版的区别如下。

- `CompiledRoads.con` 保留关卡内其他已编译道路。原版只根据可编辑道路重写该文件，
  由于原版关卡没有附带可编辑源文件，这会导致每个原版关卡的该文件被清空。
- 模板仅在发生变化时写入。从未包含可编辑道路的关卡不会生成道路文件。
- 每个编译网格都会生成 1.50 编译流程遗漏的分块表。
  每块由连续三角形组成，最多 1024 个三角形、半对角线最长 32 米，各有独立包围球。
- 样条结束时若未调用 `SetId`，使用下一个空闲 ID。

此外，模板的淡出距离偏离默认值时，模板脚本会保存 `RoadTemplate.SetFadeOffDistance`。
原版从不写入该值，因此下次编译模板时该值会恢复默认。现在将道路应用到地形的操作也可以撤销。

<a id="play-testing"></a>

### 试玩

士兵模式允许以本地玩家身份在当前关卡中行走。士兵、其套件和驾驶的载具都不会成为关卡的一部分。
此模式运行客户端游戏逻辑，因此对象不会受到伤害，也不会重生。

```text
EditorPlayTest.soldier | leave | info | kit <team> <kit>   （在相机位置生成使用关卡套件的士兵，leave 返回编辑器相机，
              相机位置设在士兵眼部）

EditorPlayTest.drive | driveTemplate <template>   （让士兵驾驶所选对象生成器对应的载具，或在士兵面前创建载具让其驾驶） |
              hold <input> <value> <steps>   （让某项玩家输入保持指定步数，供脚本使用）

EditorPlayTest.weapon <template>   （原版对象编辑器的武器测试。在相机位置生成未配备套件的士兵，
              为其配发并持有 GenericFireArm 模板对应的武器。鼠标左键开火，R 换弹。
              若已启用士兵模式，会重新启动该模式。开火和弹药组件运行时会读取模板，
              因此通过 EditorObjectTemplate.set 设置的射速或换弹时间会立即作用于手持武器。
              弹匣容量变更须重新测试才能生效。info 显示当前武器的弹数、弹匣和换弹情况）
```

选中武器模板时，Object templates 面板会显示 Test this weapon，旁边列出射速、换弹时间、
弹匣容量和弹匣数量。挂载对象归档时，原版武器只读。请调整克隆出的副本或模组自己的独立武器文件。

<a id="the-hud-and-the-hud-editor"></a>

### HUD 与 HUD 编辑器

此功能为新增功能，原版编辑器将 HUD 脚本交给独立工具处理。
除非启动时传入 `+hud 0`，编辑器都会加载游戏 HUD（`Menu/HUD/HudSetup/HudSetupMain.con`）。
渲染器在士兵模式中按游戏内的方式绘制 HUD，其他模式仅在开启预览时绘制。
通过 View > HUD editor 打开面板。编辑操作通过撤销历史修改 HUD 脚本，能安全实时应用的修改会立即生效，
并在保存关卡时写入。

```text
EditorHud.info | preview <0|1>   （无需进入士兵模式即可以游戏内模式绘制 HUD） |
              set <variable> <value>   （预览时将 HUD 变量固定为给定值，"-" 取消固定）

EditorHud.select <part> | node <part>   （指定面板和视图显示的部件。预览时将控制显示的行固定为真。
              可查看该部件的类型、脚本行号、矩形、命令行及显示条件）

EditorHud.rect <part> <x/y/width/height> | setRow <part> <n> <words> | addRow <part> <method> <words> |
              removeRow <part> <n>   （各操作均可单独撤销。依次为设置创建命令中的矩形、
              修改第 n 行的参数、在部件自有命令之后添加新行和删除一行） | changes   （列出被修改的脚本）

EditorHud.setLine | insertLine <script> <line> <text> | removeLine <script> <line>   （历史记录使用的命令。
              文本采用百分号编码，避免通过控制台时丢失空格和引号）

EditorTest.mouseToHud <part> <0 centre | 1 size handle>   （将鼠标移至视图中部件的轮廓处）
```

矩形使用 HUD 的 800x600 画布，以父节点角落为坐标原点。
位置、大小、颜色、淡入淡出时间、纹理、旋转和文本会立即应用到当前 HUD。
其他命令行（显示变量、特效、字体）和已删除的行在下次启动编辑器时生效。
两个滑动区域（`BottomLeftAnimate` 和 `BottomRightAnimate`，包含士兵生命值和弹药条）
的位置由游戏自身的 HUD 代码决定，需要玩家对象。请在士兵模式中编辑这两处的部件。
按 Esc 释放鼠标，轮廓会跟随部件在游戏中的实际位置。

保存关卡时，会将每个修改过的脚本写入挂载在其所在目录且包含该脚本的所有归档。
游戏客户端读取 `Menu_client.zip`，编辑器会在它之前挂载 `Menu_server.zip`。
重写各归档时，其他条目会按原样复制。替换期间引擎会先卸载这些归档，之后按原顺序重新挂载。
只允许写入当前关卡所属模组内的归档。若 HUD 来自另一个模组的归档，会拒绝写入并说明原因。

<a id="libraries-bundles-and-brushes"></a>

### 资源库、对象组合和笔刷

对象组合和笔刷保存在编辑器配置的资源库中。修改笔刷定义会立即写入文件。
放置对象组合、盖印和擦除均可撤销。

```text
EditorLibrary.info | folder <path | default>       （对象组合和笔刷的存储位置）

EditorBundle.list | info <name> | save <name> | saveOver <name> | place <name> <x/y/z> <yaw> |
             placeHere <name> <yaw> | group <0|1> | delete <name>      （放置操作可撤销）

EditorBrush.list | info <name> | select <name> | define <name> | addSelection | addItem <template> |
            set <key> <value> | item <index> <key> <value> | removeItem <index> | delete <name> |
            seed <n> | tool <0|1> | eraseRadius <m> | stamp <x/y/z> | erase <x/y/z>
            （编辑笔刷后立即写入笔刷文件。每次盖印或擦除均可撤销）
```

<a id="lighting-and-effects"></a>

### 光照和特效

光照预设通过可撤销的关卡设置应用。生成光照后立即写入结果。
特效预览属于临时对象，从不随关卡保存。

```text
EditorLight.presets | apply <preset> | save <name> | resetToLevel | sunFromCamera <1|-1> |
             flareFromCamera <1|-1>   （原版宿主的光照预设。通过可撤销的关卡设置应用，
             可根据相机视角确定太阳或眩光方向）

EditorLighting.groundHemi <resolution> <x/y/z> <size> | minimap <resolution> | envMaps  （地面半球光照贴图、编辑器小地图图像、环境贴图，立即写入）

EditorLighting.lightmaps <quality 0..3> <parts> <-|nearest|resume|nearest+resume>
                （按原版 Compile > Generate Lightmaps 方式进行光线追踪，
                渲染器的光照贴图生成器使用分辨率 0.25、0.5、1 或 2。
                <parts> 以 + 连接多个选项。primary、secondary 或 both 对应地形，
                使用 BF2Editor 运行关卡的 Editor/TerrainLight.con（原版编辑器地形预设）来布光。
                关卡缺少该文件时，采用原版编辑器为新关卡写入的预设。
                主地块写入 Lightmaps/，外围地块写入 Editor/Lightmaps/。需启用 +editableTerrain 1。
                objects 或 selected 对应全部或所选静态对象，按每个网格的 Meshes/<mesh>.samples 追踪。
                编辑器与原版一样，将 bf2editor/LightmapSamples*.zip 挂载到 Objects，
                游戏归档中没有这些文件。按 Editor/ObjectLight.con 或上述新关卡预设布光。
                High 与原版一样，以分辨率 1 追踪对象。
                先将关卡图集切分为独立光照贴图，再用关卡 Editor/Lightmaps/Objects 中的单张贴图覆盖，
                让本次没追踪到的对象保留原有贴图。随后重新打包游戏读取的图集
                （StaticMeshRenderer.loadAllLightMapFilesDLL 将 LightmapAtlas.tai 和各页写入 Lightmaps/Objects/），
                追踪生成的独立光照贴图则写入 Editor/Lightmaps/Objects/。
                报告旧图集中不再由新索引引用的页面。Resume 保留 Logs/LightmapGeneration.log。
                需要编辑器渲染器，它绑定了 2006 年版编辑器的 lightmapGeneration 对象和
                terrain.drawPrimaryLightmaps / drawSurroundingLightmaps。立即写入，不可撤销）

EditorLighting.cleanLightmaps <0|1>  （按模板和截断后的位置匹配，报告 Lightmaps/Objects 中没有对象使用的光照贴图，
                以及 LightmapAtlas.tai 不再引用的图集页面。传入 1 时移入 Lightmaps/Objects/Unused，
                不删除任何文件）

EditorEffect.preview <template> | play | stop | pause | clear | info  （对象编辑器的特效模式。
                在视图中心创建不保存的预览。play/stop/pause 作用于选定的特效对象，未选中时作用于预览）
```

<a id="mod-and-object-archives"></a>

### 模组与对象归档

这些命令管理模组的独立对象文件和归档。打开其他模组时，编辑器会重启并载入新模组。

```text
EditorObjects.status | extract | pack <mod folder>  （模组的对象归档和独立 Objects 目录）

EditorMod.list | create <name> | open <name>     （模组管理器，open 使编辑器重启并打开指定模组）
```

<a id="add-or-maintain-a-binding"></a>

## 添加或维护命令绑定

`IEditorCommands` 是打开的关卡所用的服务接口，由编辑会话实现。
`registerEditorConsole` 借用该实现，并将带标记的绑定注册到引擎注册表。
必须保证实现对象一直存活到 `unregisterEditorConsole` 执行。注销时会移除绑定并清空会话指针。
测试输入、试玩和主界面面板的回调各有独立的所有者。

命令解析和控制台注册保留在 `EditorConsole.cpp`，编辑行为则放入相应会话或模块。
通过提供的结果或错误文本报告拒绝原因。区分返回标签或查询结果的普通命令与成功时无输出的回放命令。

为可撤销操作记录能精确恢复修改前后状态的脚本。验证正向和反向回放以及失败报告。
会立即写入文件的命令应在文档和界面上说明。编辑器输出仍须能由原版游戏加载，详见编辑器架构说明。

此接口为编辑器专用且依赖引擎，因此不包含在独立于引擎的 `bf2_editor_checks` 目标中。
