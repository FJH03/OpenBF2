<a id="gameswf-xml-fixture"></a>

# gameswf XML 测试夹具

[TEMP] [CHOSEN, not recovered] 使用正式的 gameswf XML 对象、String 实现、文件读取器和 Expat 替代实现进行原生集成检查。不使用游戏内容、GPU 或网络。若链接从 SwiffPlayer 静态库额外引入游戏 UI 的原生函数，macOS 目标会提供仅供测试的 ClientHost 符号。每个这样的符号被调用时都会输出带完整限定名的 `[FRONTIER]`，刷新 stderr 后中止。因此通过的 XML 测试不可能涉及光标或键盘输入。正式宿主和 SwiffPlayer 源码未改动。待夹具链接不再引入这些原生函数时，移除此测试辅助实现。

在已配置的 macOS 客户端构建目录中运行以下命令（启用 CTest 注册）。

```sh
cmake -S . -B out/build/swf-s3-expat3 -DBUILD_TESTING=ON
cmake --build out/build/swf-s3-expat3 -j4 --target bf2_gameswf_xml_check
ctest --test-dir out/build/swf-s3-expat3 -R '^bf2_gameswf_xml_check$' --output-on-failure
```

CTest 在该构建目录内提供临时文件名。夹具只写入并删除这个文件。检查涵盖短字符串和小文件、元素/文本/属性之间的关联、标签不匹配、非最终分块的输入不完整、状态映射、String 的 onData 数据与接收者，以及打开失败时 load 结果保持原样、onData 接收 undefined。发生解析错误时，仍会向 onData 传递已定义的源 String。
这仅验证原生 XML 集成，不会在虚拟机中注册 XML 工厂，也无法证明菜单或游戏流程通过验收、解析器与原实现等价。

源码使用 C++14。MSVC x86/x64 运行验证仍由维护者负责。
