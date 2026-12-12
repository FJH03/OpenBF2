<a id="local-mojoshader-changes"></a>

# MojoShader 本地改动

[CHOSEN, not recovered] 应所有者要求开发的 macOS 工具。补丁只应用到当前工作树中的上游副本，绝不修改引擎或提供的上游源码。基于 MojoShader ad5dff84830c2863c841f4b1f4e3df78c705b383，沿用其 zlib 许可（该源码中的 `LICENSE.txt`）。这些改动已在源码中标注，上游版权和许可声明原样保留。本地补丁贡献也使用同一 zlib 许可。

`0001-metal-sm1-texture-inputs.patch` 将 1.4 之前的像素着色器隐式纹理寄存器加入属性列表。现有生成器已经从 `input.tN` 初始化可修改的 `tN` 局部变量，但普通 TEX 不声明该属性，导致成员缺失，或阶段输入缺失且采样器后留有多余的逗号。补丁让现有属性生成器输出 `user(texcoordN)`，由原有收尾逻辑生成阶段输入。着色器指令不变。

`0002-effect-shader-references.patch` 处理类型为 1 的 FX2 大型着色器对象，即参数名及其可选的固定数组下标。保留参数和元素信息，在每次 CommitChanges 时解析当前着色器，避免将名称交给字节码解析器。还会在出错清理或克隆时跳过未初始化的着色器槽位，并修复符号数为零时的选择器循环。现有 `is_preshader` 字段用 2 表示参数引用（1 仍表示真正的选择器预着色器），读取时必须区分。对照包括 `shader-references.fx`、`reference_runtime.c`、`check-coverage.py` 中的反例变异，以及实际的 BundledMesh、StaticMesh 和 SkinnedMesh 特效。

`0003-metal-sm1-texture-operations.patch` 实现 TEXCRD/TEXCOORD 和 SM1.4 的 TEXLD，涵盖隐式坐标与采样器、由目标指定纹理阶段、依赖临时寄存器的坐标、源分量重排、`_dz`/`_dw` 除法及目标掩码。1.4 之前的 TEXCOORD 会重新加载插值器并钳制其值，SM1.4 的 TEXCRD 直接复制，不做这种钳制。采样器映射仍可选择立方体或体积纹理，默认保持 2D。对照包括 `sm1-texture-operations.fx` 及 `check-coverage.py` 中三个独立的 SM1.1、SM1.2 和投影对照。原有 751 份 MSL 源码全部逐字节一致，并再次通过 Metal 编译。

`0004-effect-state-expressions.patch` 修复非字面量渲染状态和采样器状态（包括空采样器引用）读取无效对象索引的问题。它在 `effectValue` 中保留 FX2 表达式类型及其持有的数据，克隆时深复制，删除时释放。这会改变本地 MojoShader 的 C 结构体布局，须同时重新构建辅助程序和库。引擎 ABI 不变。
`effectparse` 会报告这些值需要求值器。在受影响的状态生效时调用 BeginPass 或 CommitChanges，将输出带完整限定名的 `[FRONTIER]`，刷新 stderr 后中止，绝不发布臆造的字面量值。只有实现带类型的表达式求值并通过运行时验证后，才能移除该中止点。
对照包括 `state-expressions.fx`、`check-coverage.py` 中的数据及克隆检查和预期的未实现边界中止，以及在 ASan 下解析全部 222 个成功的夹具和样本特效。保留表达式图并不代表能执行状态。

构建时应用补丁禁止模糊匹配。已应用的补丁须通过反向试运行才会接受，其他源码偏差都会导致构建失败。工具构建目录的 `patches.json` 记录全部四个修改过的源码文件及补丁哈希。不会重写生成的 MSL。这些补丁覆盖默认样本集快照，无法涵盖 Direct3D 着色器的所有特性。上游特效解析器仍不适合处理任意不可信输入。

`0005-metal-array-uniform-define.patch` 针对落在相对寻址数组内的浮点常量，去掉 Metal 配置生成的 `#define cN uniforms.uniforms_float4[i]` 末尾的 `;`。这些宏用在表达式中（`r0.w = r0.y + -c1.w;`），分号会提前结束语句，导致 Metal 报错 “assigning to 'float' from incompatible type 'float4'” 和 “expected expression”。在 c-fx-permutations 预构建中，这个问题导致 3,227 个 BundledMesh 库中的 464 个失败（`ARRAYBASE_0` 处的蒙皮骨骼数组）。非数组分支本就生成不带分号的宏。指令生成保持不变。

`0006-metal-log-abs.patch`（来自原生编译包 c-native-fx）。Direct3D 9 的 `log` 为 log2(|src|)，与 `rsq` 同样使用 |src|。Metal 配置此前生成 log2(src)，将 pow(x, y) 展开为 exp(y * log(x)) 时，若 x 为负数就会得到 NaN。D3DX 的 vs_1_1 代码和 vkd3d 的 pow 展开都依赖 D3D9 的语义。

`0007-metal-vs1-expp.patch`（c-native-fx）。vs_1_x 的 `expp` 写入 x = 2^floor(s)、y = s - floor(s)、z = 2^s、w = 1。Metal 配置此前对所有分量都生成 exp2(s)，但 D3DX 在 vs_1_1 中将 `frac()` 编译为 `expp .y`（用于 Decals 的实例索引和 SwiffMenu 的 sin/cos 范围缩减），导致这些着色器的计算结果错误。从 vs_2_0 开始，expp 仍为标量 exp2。
