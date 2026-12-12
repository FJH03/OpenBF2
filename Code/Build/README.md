<a id="build-tools"></a>

# 构建工具

这里维护构建脚本和诊断工具。使用 CMake 构建服务器、客户端和编辑器时，先读[构建指南](../../docs/building.md)。回归测试夹具位于 [Code/Tests](../Tests)。

| 入口 | 用途 |
| --- | --- |
| `python/build_python.cmd [x86\|x64]` | 构建并检查 Windows 嵌入式 Python 库。 |
| `build.cmd` | 编译引擎并生成诊断链接报告。 |
| `ship.cmd` | 构建经过优化的专用服务器包。 |
| `renddx9.cmd`, `swiffplayer.cmd`, `bf2audio.cmd`, `textureatlasbuilder.cmd` | 构建客户端插件，`native` 选择重建宿主的 ABI。 |
| `aidll.cmd` | 构建独立的 AI 映像。 |
| `_bmcheck.cmd`, `bootrun.cmd` | 编译或运行有界的启动测试程序。 |
| `client_startup_trace.cmd` | 采集客户端启动诊断信息。 |
| `frontier_sweep.py` | 查找可能缺少可调用实现的声明。 |

`bf2audio_diff/` 和 `textureatlas_diff/` 包含对比测试程序和输入生成器。`bf2audio_smoke/` 和 `demo/` 提供专项启动检查。`pyfixture/` 提供诊断用的最小游戏模式夹具，不能作为正式游戏内容。

脚本默认将目标文件和二进制文件输出到本目录下被忽略的 `obj*` 和 `bin*` 目录。Python 按架构输出到 `Code/BF2/External/python-embedded/OBJ` 下的相应目录。并发构建时，按文档另行指定输出目录，将重建的二进制文件与原版游戏分开存放。

启动测试程序和 `/FORCE` 链接只供诊断。成功仅能证明实际执行的路径。正式启动检查请使用 CMake 的正式程序运行目标。
