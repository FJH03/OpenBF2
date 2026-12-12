<a id="air-draft-effect-bundle"></a>

# 下洗气流特效包

客户端 `0x00900200` 处的字符串证实文件为 `Game/Objects/Fx/AirDraftEffectBundle.cpp`。
所有重建客户端平台均采用此处还原的客户端行为，实现仅在 `!DEDICATED` 下编译。
工厂仍在运行时检查是否为专用服务器。协议、内容格式和专用服务器行为均未改变。

使用 LLVM objdump 和 PE/ELF 节读取器直接读取证据。BF2 1.50 x86 客户端的 SHA-256 为
`2f08d8fced27d8512fc0d0681c33a0eb066947af08d156b191744cc89f4ac257`。
专用服务器的 PE 工厂 `0x005FE490` 和 ELF 工厂 `0x081F5180` 均返回空指针。
尽管工厂返回空指针，带符号的 Linux 服务器 ELF 仍包含该运行时类，构造函数为 `0x081F39F0`，
更新辅助函数为 `0x081F4300`，虚函数表为 `0x088A8FE0`。
可用其名称交叉核对客户端指令，存在差异的代码不能替代客户端实现。

| 客户端实现 | 地址 |
| --- | --- |
| 构造函数，分配大小 0x1D0 | 0x00646400 |
| 析构函数 / 带删除操作的包装函数 | 0x00646120 / 0x00646510 |
| init，转发到 SimpleObject::init | 0x005D3DB0 -> 0x00628090 |
| disableCachedObject | 0x00645F10 |
| destroy | 0x00646030 |
| getEngine | 0x00645920 |
| stopEffect | 0x006459C0 |
| handleMessage | 0x00645A00 |
| handleUpdate | 0x00645A50 |
| updateEffectProperties | 0x00645AB0 |
| setCurrentMaterial | 0x006461A0 |
| calculateCurrentDistanceAndEffectPosition | 0x00646540 |
| 模板的 createObject | 0x00646880 |
| handleVisualUpdate | 0x006468B0 |

带类型的成员保留构造函数中的顺序和所有权。映射表拥有各个节点。
disable/destroy 先销毁表内各值再清空表，析构函数不销毁这些值。
引擎为借用对象，当前特效是表内对象的别名，声音持有引用，固定声音节点则独立拥有。
客户端 +0x168（ELF +0x150）处未使用的区段仍明确标为未解决，不推定源码类型或含义。
采用原生 STL 和指针大小，不把原版分配大小视作原生布局。

射线使用绝对变换及 `startDistance + 5`。对象查询返回值被忽略。
即使命中对象仍查询地形，可能覆盖共用的命中点及法线。对象有材质且材质不为 -1 时选用对象材质，否则用地形材质。
距离与 startDistance 的有序 <= 比较接受相等值，拒绝 NaN。与发行版一致，地形材质是仅用于输出的局部变量。
当对象材质为 -1 且未命中地形时，不人为提供默认值。
运行时不读取 `maxDistance` 和 `engineInfluence`。
模板写出函数 `0x00645D80` 可区分这些字段。它收到位于主基址 +8 的次级 IConsoleSaveable 指针，
所以它从 +0x388 加载 maxDistance，对应主基址 +0x390，startDistance 的 +0x384 则对应主基址 +0x38C。
运行时未调整的模板读取偏移 +0x38C 与 ELF 中的 +0x2C8 均选中 startDistance。

切换材质时先停止并禁用旧特效，再重新激活缓存的特效或根据材质单元格创建新特效。
生命周期诊断读取 `EffectBundleTemplate::m_dist2E0.value`（客户端 +0x394），该值不同于采样所得的生命周期。
声音设置使用现有的强类型 `SoundObjectTemplate`/`ISoundObjectTemplate`、
`IBfSound`、`ISound` 和 `ObjectSoundNodeFixed` 接口。
后者的客户端表 `0x008F1A3C` 指向 `0x007D72E0`（绝对变换）和 `0x0080D430`（空速度）。
所拥有的节点跟随选定的特效，不跟随飞行器。音量和音高都读取特效包的强度字段。

视觉回调将无符号的过期帧更新为渲染器帧序号 +130。共用的 `getCurrentFrame` 辅助函数
`0x006447B0` 已加上 100。过期条件为严格的 `currentFrame > expiryFrame`。
进入和退出消息 4/5 仅在非递归调用时控制标志 0x1000。引擎停止时立即停止粒子和声音特效。
属性按 Speed、Altitude、Engine 的顺序取用，将区间宽度依次乘以 Engine、Altitude、Speed，
再加上区间下限。声音限幅函数 `0x00402EE0` 将无序输入映射到零。
此处遵循其他已还原特效代码的浮点表达式和有序比较惯例。

客户端继承空的 `initNetworkableComp` 实现（`0x0083D270`，仅一条 ret）。
现有共用 SimpleObject 采用非空的 ELF 实现，因此该客户端类提供已证实的空覆盖，不更改共用基类。
其余部分保留现有原生基类 ABI，包括继承来的声明。

下表为主表 `0x00900060`。除析构函数、初始化、禁用、销毁、视觉更新、更新和消息处理外，
所有目标均与客户端 SimpleObject 表 `0x008FC4C0` 相同。
各名称已对照 ELF 表核实，并考虑 ELF 多出一个析构条目。
原生实现使用带类型的继承，不使用此表中的字节偏移。

| PE 槽位 | 客户端目标 | 对应方法 |
| --- | --- | --- |
| +0x000 | 0x005C5CB0 | Object::addRef() |
| +0x004 | 0x005D1610 | Object::getRef() |
| +0x008 | 0x005C5CC0 | Object::release() |
| +0x00C | 0x00546770 | Object::queryInterface(unsigned int) const |
| +0x010 | 0x005466D0 | Object::getClassID() const |
| +0x014 | 0x00646510 | AirDraftEffectBundle::~AirDraftEffectBundle() |
| +0x018 | 0x00720890 | IObject::getWeakPtr() |
| +0x01C | 0x005D3DB0 | AirDraftEffectBundle::init() |
| +0x020 | 0x00645F10 | AirDraftEffectBundle::disableCachedObject() |
| +0x024 | 0x00628130 | SimpleObject::enableCachedObject() |
| +0x028 | 0x00433140 | IObject::getObjectCacheID() |
| +0x02C | 0x0071D4E0 | Object::setObjectCacheID(unsigned int) |
| +0x030 | 0x00646030 | AirDraftEffectBundle::destroy(bool) |
| +0x034 | 0x005466A0 | IObject::forceDestroy() |
| +0x038 | 0x005466E0 | Object::isObjectDestroyed() |
| +0x03C | 0x005466F0 | Object::setObjectInDestroyList(bool) |
| +0x040 | 0x00546700 | Object::getObjectInDestroyList() const |
| +0x044 | 0x006CBA10 | IObject::setGridCullerObject(CullerObject*) |
| +0x048 | 0x00689460 | IObject::getGridCullerObject() const |
| +0x04C | 0x006D8770 | IObject::setLatencyCullerObject(CullerObject*) |
| +0x050 | 0x00689490 | IObject::getLatencyCullerObject() const |
| +0x054 | 0x007201D0 | Object::setComponent(unsigned int, IBase*) |
| +0x058 | 0x0071F3B0 | Object::queryComponent(unsigned int, unsigned int) |
| +0x05C | 0x0071D680 | Object::updateFlags(unsigned int, unsigned int) |
| +0x060 | 0x0071D520 | Object::getName() const |
| +0x064 | 0x0071D530 | Object::setName(std::string const&) |
| +0x068 | 0x0071DB10 | Object::getAbsolutePosition() const |
| +0x06C | 0x0071E530 | Object::setAbsolutePosition(Vec3 const&) |
| +0x070 | 0x00682C50 | Object::getAbsolutePositionSecondary() const |
| +0x074 | 0x0071E5B0 | Object::setAbsolutePositionSecondary(Vec3 const&) |
| +0x078 | 0x00682C60 | Object::getRotationSecondary() |
| +0x07C | 0x005468E0 | Object::setRotationSecondary(Vec3 const&) |
| +0x080 | 0x0071DB50 | Object::getAbsoluteTransformation() const |
| +0x084 | 0x0071E7C0 | Object::getInvAbsoluteTransformation() const |
| +0x088 | 0x0071E5E0 | Object::setAbsoluteTransformation(Mat4 const&) |
| +0x08C | 0x0071DB90 | Object::getVisualAbsoluteTransformation() const |
| +0x090 | 0x0071EBB0 | Object::getVisualBoundingRadius() const |
| +0x094 | 0x0071D8B0 | Object::getPhysicBoundingRadius() const |
| +0x098 | 0x007D3950 | Object::getBoundingRadiusModifier() const |
| +0x09C | 0x0071E820 | Object::getFullBoundingBox() |
| +0x0A0 | 0x0071E890 | Object::getMineBoundingBox() |
| +0x0A4 | 0x006468B0 | AirDraftEffectBundle::handleVisualUpdate(float, float) |
| +0x0A8 | 0x005AB2A0 | Object::handleFrameUpdate(float) |
| +0x0AC | 0x00645A50 | AirDraftEffectBundle::handleUpdate(float, unsigned int) |
| +0x0B0 | 0x00627F30 | SimpleObject::handleCollision(IObject*, Vec3 const&, Vec3 const&, Vec3 const&, int, int, CollisionFaceInfo*, CollisionFaceInfo*) |
| +0x0B4 | 0x0071D600 | Object::updateGeometry() |
| +0x0B8 | 0x00751A30 | Object::getUpdateFrequency() const |
| +0x0BC | 0x005C1670 | Object::getUpdateFrequencyType() const |
| +0x0C0 | 0x0063F8F0 | Object::setUpdateFrequencyType(UpdateFreqencyType) |
| +0x0C4 | 0x006273D0 | SimpleObject::getGeometryPart() const |
| +0x0C8 | 0x00720770 | IObject::hasCollisionLod(int) const |
| +0x0CC | 0x00546760 | SimpleObject::getMaterial() const |
| +0x0D0 | 0x0071D570 | Object::SetActiveLod(ObjectLodType) |
| +0x0D4 | 0x005466C0 | IObject::getNetworkable() const |
| +0x0D8 | 0x00504C60 | SimpleObject::getDecalObject() const |
| +0x0DC | 0x0071DAD0 | Object::getRelativePosition() const |
| +0x0E0 | 0x0071E6A0 | Object::setRelativePosition(Vec3 const&) |
| +0x0E4 | 0x0071DAF0 | Object::getRelativeTransformation() const |
| +0x0E8 | 0x0071E730 | Object::setRelativeTransformation(Mat4 const&) |
| +0x0EC | 0x006CFB80 | Object::getChild() const |
| +0x0F0 | 0x0071ED00 | Object::addChild(IObject*) |
| +0x0F4 | 0x0071DA00 | Object::removeChild(IObject*) |
| +0x0F8 | 0x0071D9C0 | Object::resetCachedRootParents() |
| +0x0FC | 0x005B74B0 | Object::handlePlayerInput(IPlayer*, io::PlayerInput const&, float, unsigned int) |
| +0x100 | 0x00645A00 | AirDraftEffectBundle::handleMessage(TemplateMessage, IPlayer*, bool) |
| +0x104 | 0x0071DBB0 | Object::getInputId() const |
| +0x108 | 0x0071DBA0 | Object::setInputId(char) |
| +0x10C | 0x0071DBC0 | Object::getChildId() const |
| +0x110 | 0x0071DBD0 | Object::setChildId(char) |
| +0x114 | 0x00546710 | Object::getAlpha() |
| +0x118 | 0x00546720 | Object::getLayer() |
| +0x11C | 0x005464C0 | Object::setLayer(unsigned char) |
| +0x120 | 0x00546730 | Object::getGroup() |
| +0x124 | 0x00546740 | Object::setGroup(unsigned char) |
| +0x128 | 0x0071DC00 | Object::setIsOvergrowth(bool) |
| +0x12C | 0x0071DC10 | Object::getIsOvergrowth() |
| +0x130 | 0x0071DC20 | Object::setNotInAI(bool) |
| +0x134 | 0x00504BF0 | Object::getNotInAI() const |
| +0x138 | 0x0071DD00 | Object::setLightSourceMask(int) |
| +0x13C | 0x0071DD20 | Object::getLightSourceMask() const |
| +0x140 | 0x00546750 | Object::getDisableChildren() |
| +0x144 | 0x0071DD40 | Object::setDisableChildren(bool) |
| +0x148 | 0x006273F0 | SimpleObject::getArmorInfo() |
| +0x14C | 0x005AB2B0 | IObject::isCreatedByLocalPlayer() const |
| +0x150 | 0x007207E0 | IObject::internal_assignNewObjectID() |
| +0x154 | 0x00720760 | IObject::destroyObject() |
| +0x158 | 0x0071DAB0 | Object::addSibling(IObject*) |
| +0x15C | 0x0071EE00 | Object::removeSibling(IObject*) |
| +0x160 | 0x0071E3D0 | Object::setParent(IObject*) |
| +0x164 | 0x0071DBE0 | Object::makeScript(io::IStream*) |
| +0x168 | 0x0071DBF0 | Object::getLayerId() const |
| +0x16C | 0x0071D660 | Object::setLayerId(char) |
| +0x170 | 0x00627EF0 | Object::updateFlagsRecursive(unsigned int, unsigned int) |
| +0x174 | 0x0083D270 | SimpleObject::initNetworkableComp() |

与 SimpleObject 共用的次级 `IConsoleSaveable` 表位于 `0x008EDFB8`，各槽位依次为
+0x00 `0x005C6050` addRef、+0x04 `0x005C6060` getRef、+0x08 `0x005C6070` release、
+0x0C `0x005F1DB0` queryInterface 和 +0x10 `0x0071E900` makeScript。
编译器负责原生次级基类的指针调整。

在内存中直接读取原版 BF2 的 `Objects_client.zip` 和 `Objects_server.zip`，未解压到磁盘或改动文件。
两者均在 `Effects/vehicles/ADE/ade_heliDraft/` 下定义 `ade_heliDraft`，
材质为 62，maxDistance 为 10，startDistance 为 20，engineInfluence 为 0.85。
其特效属性使用高度和引擎强度。引用它的飞行器有 AH-1Z（`ahe_ah1z`）、Mi-28（`ahe_havoc`）、
Z-10（`ahe_z10`）、Z-8（`chthe_z8`）、Mi-17（`the_mi17`）、UH-60（`usthe_uh60`）及 F-35B（`air_f35b`）。
六架直升机都将它挂在主旋翼上，F-35B 则将其挂在直升机引擎之下。
`Common_client.zip/Material/materialManagerSettings.con` 将材质 62 的各单元格分别指定为
`e_ade_helidraft_generic`、`_water`、`_Sand`、`_Gravel`、`_Grass`、`_Dirt`、`_mud` 和 `_Leaf`。
默认声音为 `S_AirDraft`，水面使用 `S_WaterDraft`。缺少单元格条目时，现有材质管理器回退到 (62, 0)。

`Code/Tests/air_draft_effect_runtime.py <macos-build-dir>` 使用带类型的夹具观察器，
编译真实的新类、工厂和 EffectProperties。添加 `--sanitize` 即可使用 AddressSanitizer。
夹具覆盖查询顺序、材质缓存选择、命中位置、距离与 NaN 判断、对齐分派、属性、过期及生命周期所有权。
仅能证明这些边界，未验证粒子渲染、音频播放或游戏体验。仍须在运行时验证借助真实管理器新建特效和声音、
遍历真实引擎及物理对象、全部飞行器、Windows/Linux 和原生 arm64。未引入新的具名边界。
