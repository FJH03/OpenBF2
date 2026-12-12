<a id="renderer-inventory-handoff"></a>

# 渲染器清单交接

[CHOSEN, not recovered] 这是为所有者要求的 macOS 移植所做的只读分析，
遵循 [macos-port.md](macos-port.md#frontier-for-milestone-3-a-metal-renderer) 中的路线 1。
基线为 `df2262e`，分支为 `mac/r0-d3d9-inventory`。未修改引擎源码、已还原行为、ABI、平台分支或参考安装。
未尝试从二进制还原。此源码清单不需要 IDA/Ghidra 证据。

<a id="result"></a>

## 结果

[macos-d3d9-inventory.md](macos-d3d9-inventory.md) 包含接口与方法数量、常量、D3DX 分组、
调用较多的文件、原始指针跨界位置、单独统计的外部源码、未解决示例和建议的接口分组。
方案首先为 Windows D3D9 后端保留现有各个方法和参数，然后再实现 Metal。

指定目录树共有 **812 个词法调用位置**，其中 **515 个为 D3D9/COM 调用或未解决的候选位置**，
**297 个为 D3DX 调用**。其中 **776 个**属于渲染器的源码、头文件及内联文件集，
**36 个**属于同级的 TextureAtlasBuilder DLL（28 个 D3D9、8 个 D3DX）。
扫描器还单列出目录树外的 **382 个**调用位置，未计入渲染器总数。
外部源码包括编辑器工具、夹具和供应商后端，其中有一个 Xbox 后端，不能当作 D3D9 渲染器依赖。

扫描器涵盖直接 COM 调用、本地 SDK 接口前缀、特效槽位适配器、直接的原始特效调用、
ID3DXInclude 回调及两处动态加载的 D3DXCreateEffectCompiler 调用。
它也扫描未启用的平台和编辑器分支、头文件及内联文件，不展开模板实例或包含文件。
参数保留字符串与数字字面量、枚举、类型转换及表达式。
额外生成的常量和引擎转发辅助函数 CSV 保留状态 ID 及标志，
因为只看最终设备调用中的变量参数会看不到这些值。

<a id="reproduction-and-artifacts"></a>

## 复现与产物

可从任意目录使用 Python 3 运行仓库脚本。

```sh
python3 tools/macos/d3d9_inventory.py
```

只使用 Python 标准库，无需 SDK、编译数据库、已安装的软件包、游戏内容、参考二进制文件或网络访问。
`--out` 和 `--report` 可覆盖输出位置。`out/` 下的输出有意由 Git 忽略，协调人可重新生成，无需暂存生成的数据。

| 文件 | 内容 |
| --- | --- |
| `tools/macos/d3d9_inventory.py` | 确定性扫描器和报告生成器 |
| `docs/macos-d3d9-inventory.md` | 生成的清单及接口设计建议 |
| `docs/macos-r0-d3d9-inventory.md` | 本验证及交接记录 |
| `out/inventory/d3d9_calls.csv` | 每个 D3D9/COM 调用或未解决的候选位置一行 |
| `out/inventory/d3dx_calls.csv` | 每个 D3DX 调用一行，包括槽位分派 |
| `out/inventory/d3d9_constants.csv` | 代码词法单元出现的位置及源码位置 |
| `out/inventory/d3d9_crossings.csv` | 带类型声明、不透明注解、指针叠加和无类型成员候选项 |
| `out/inventory/d3d9_wrapper_calls.csv` | 补充的引擎转发调用参数，不计入 COM 总数 |
| `out/inventory/manifest.json` | 已扫描源码的哈希、根目录、总数和采样种子 |
| `out/inventory/coverage.json` | 独立检查成员语法、特效槽位和导入名称的覆盖率 |
| `out/inventory/spot_checks.csv` | 以 1509 为种子抽样的二十行 |
| `out/inventory/spot_checks.txt` | 样本行对应的带编号原始源码摘录 |
| `out/inventory/validation.json` | 本地重复运行结果及产物哈希 |

<a id="validation"></a>

## 验证

- 连续两次完整扫描生成的报告、CSV、源码清单和样本摘录逐字节一致。
  在这台 Intel Mac 上每次运行约需 4–5 秒，共扫描了 299 个源文件。
  精确耗时和输出哈希保存在 `out/inventory/validation.json`。
- 内存中的专项 C++ 夹具检查 11 个调用，覆盖忽略注释和自由函数声明、数组接收者、显式转换、
  字符串字面量参数、SDK 前缀别名、特效与缓冲区裸分派以及未解决的接收者。
  所有断言均通过，未写入夹具引擎源码。
- 对用 `random.Random(1509)` 抽出的 20 行逐一查看源码行及接收者声明或契约。
  **20/20 行的位置、接口与方法、参数均匹配**。
  覆盖纹理和表面操作、设备状态及格式检查、网格锁定、特效参数调用、着色器汇编和 IUnknown 释放。
  MetaFx 的注解辅助函数接收 ID3DXEffectCompiler 结果，并非 ID3DXEffect，
  分类依据源码中的 `MetaFx::generate -> readStringArrays`。
- 对照 D3DX 导入定义和 RenderQueues、ShaderManager、StaticMesh、SkinnedMesh、
  EffectManager 及 RaShaderPermutator 中的原始分派形式检查源码调用覆盖率。
  据此捕获动态编译器调用、内联缓冲区槽位签名、特效记录绑定器及包含回调。
  可复现的 `coverage.json` 检查发现**大写字母开头的成员调用中没有未匹配位置**，
  覆盖 **136/136** 个原始 `d3dxSlot` 分派和 **全部 30 个**名称在 `D3dx9_25.def` 中对应的调用位置。
- 唯一涉及执行的改动是离线 Python 分析工具，因此未进行 C++ 构建或服务器测试。
  未验证渲染器启动、Windows D3D9 后端行为、GPU 输出、游戏体验或 Metal 路径。

<a id="open-boundaries"></a>

## 未解决的边界

**仍有十个位置未解决**，清单按文件和行号全部列出。
其中八处是 `self->buffer` 调用，位于 `BufferManager.cpp` 中，顶点和索引包装器均声明了该成员名。
词法解析器有意不推断外层函数的所属类型，仍保留方法名和完整参数。
另两处是 ShaderManager 的模板化特效遍历，槽位由调用方传入。
源码用 `D3dxOnLostDeviceFn` / `0x114` 及 `D3dxOnResetDeviceFn` / `0x118` 实例化这些遍历。
实际分派行仍记作 `slot:dynamic`，不按实例个数倍增。

该工具不具备 C++ 编译器的能力。跨文件名称解析只做无歧义的词法声明匹配，不执行重载或成员查找。
所有 void 指针成员均保留为候选，其中一部分是引擎对象或虚函数表。
对于整数编码的资源指针、无类型或注解证据的别名，以及任意宏或裸虚表分派，
扫描器无法证明已穷尽所有情况。报告明确指出了 StateManager 纹理单元和 void 指针资源镜像。
协调人在设计接口边界时应审查不透明候选项及这十条未解决记录，
将生命周期和查询行为与绘制和状态调用一并考虑。

现有正式代码未实现边界保持不变，包括 `RW-56` 的渲染器叠加层、`Effect::~Effect`、
ShaderManager 的状态特效提交分支及 RaStreamDataEditable 资源跟踪器注册和移除。
清单涵盖当前源码调用，无法补充尚未编写的函数体内的调用。
Windows 包装器验证及后续 Metal 实现仍有待完成。
