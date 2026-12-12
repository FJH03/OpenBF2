<a id="macos-shader-pipeline-experiment"></a>

# macOS 着色器管线实验

**供开发人员对照，客户端不使用。** 这项可选的早期实验位于客户端构建之外。正式编译器采用原生特效编译路径（见[构建指南](../../../docs/building.md#macos)）。原生依赖构建脚本从不调用本目录中的工具。

[CHOSEN, not recovered] 这是按所有者要求开展的实验（S0 着色器原型）所用的独立工具，没有引擎目标依赖它。

在仓库根目录运行，使用已准备好的 `out/third_party/` 和 `out/fx-sample/src/`。不会下载或安装任何东西、启动服务器或写入游戏内容。

```sh
sh tools/macos/shaderproto/build.sh
python3 tools/macos/shaderproto/sweep.py
python3 tools/macos/shaderproto/permutations.py
python3 tools/macos/shaderproto/entries.py
python3 tools/macos/shaderproto/sweep.py --source Code/Tests/macos_shaderproto --output out/shaderproto/controls
```

该 CMake 项目使用 Unix Makefiles，只构建 Objective-C++ 测试程序。库构建到 `out/third_party/build/`，测试程序构建到 `out/build/s0-shader-proto/`。`build.sh` 用本机 MinGW Wine IDL 编译器生成上游头文件。若可执行文件已移动，请设置 `WIDL`。

下面的命令处理包含引用文件和可选宏定义的单个特效。

```sh
out/build/s0-shader-proto/shaderproto out/fx-sample/src/SwiffMenu.fx out/fx-sample/src out/shaderproto/one PSVERSION=20
```

包含文件解析器将 `shaders/`、`mods/bf2/shaders/` 及 `mods/xpack/shaders/` 映射到指定的已解压资源包，忽略大小写。这是原型的搜索策略，未实现引擎的模组分层机制。缺失包含文件时会明确报错。输入文件始终保持原样。批量处理不同变体时请分别设置 `--output`，默认输出为 `out/shaderproto/results.csv`。

每个特效都会输出 JSON 结果和诊断信息。在相应阶段成功后，还会写出 FX 二进制文件、参数/渲染遍次/状态的数值清单，以及每个着色器对象对应的 `.metal` 文件。各遍次状态中的着色器对象索引将遍次关联到共享的着色器对象。特效 API 先使用 BYTECODE 解析回调，完整解析特效后才翻译成 MSL。运行时 Metal 编译检查库中是否存在指定入口。此处不测试绘制、渲染管线或特效执行。

CSV 的 `stage_reached` 表示最后**尝试**的阶段。四个 `*_ok` 列记录成功情况，某阶段失败后，后续阶段均保持 false。没有可编程着色器的元数据无法通过翻译和 Metal 阶段。每项输入都在子进程中处理，因此编译器触发陷阱不会中断采集。完整诊断见 `effects/<filename>/stderr.log` 和 `compile.log`。源码哈希、命令和宏定义都保留在 `out/` 下，游戏内容绝不加入 Git。

`permutations.py` 使用当前的 `MetaFx::generateShader` 算法及引擎宏定义表，根据 `.mfx` 字面量和注解构造三个包装文件。此过程与不指定宏的批量检查分开。`entries.py` 逐一测试 SwiffMenu 中直接写明的着色器入口和配置组合，绕过 FX 序列化和特效解析。其结果绝不能计入完整特效的成功数。

直接诊断下游阶段可使用以下命令。

```sh
out/build/s0-shader-proto/shaderproto --shader vs_1_1 VSShape out/fx-sample/src/SwiffMenu.fx out/fx-sample/src out/shaderproto/swiff-vertex
out/build/s0-shader-proto/shaderproto --shader ps_2_0 Pixel Code/Tests/macos_shaderproto/control.fx Code/Tests/macos_shaderproto out/shaderproto/control-pixel
```

`--shader` 选择 HLSL → D3D 字节码路径，并启用 vkd3d 文档中的兼容选项 `allow-half-globals`。此模式中 `parse_ok` 表示着色器字节码解析结果，特效解析不在其中。JSON 会明确记录模式。特效模式始终使用默认编译器选项和 `fx_2_0` → `TARGET_FX`。

只有每个输出的着色器都能编译成 Metal 库并找到入口，测试程序才返回 0。失败返回 1，用法或 I/O 错误返回 2，编译器陷阱则保留原信号。无论着色器结果如何，Python 采集器完成采集即返回 0，验收时需查看 CSV 和汇总计数。`Code/Tests/macos_shaderproto/` 中的合成夹具用于对照验证工具，不能替代游戏内容。
