<a id="staged-boot-harness-binaries"></a>

# 启动测试程序的二进制暂存目录

这里是 [bootrun.cmd](../bootrun.cmd) 默认的二进制输出目录。该脚本依据已有的引擎目标文件清单链接 `bf2_w32ded.exe`，并把 `dice_py.dll` 放在旁边。

先用 [build_python.cmd](../python/build_python.cmd) 构建 CPython，再构建引擎，最后运行启动测试程序。目标文件、导入库、调试符号、映射文件及日志均放入 `BF2_BUILD_OUT` 指定的目标文件输出目录（默认 `Code/Build/obj`）。

测试程序以游戏内容目录为工作目录，以便解析 `mods/` 和 `python/`。请将重建的二进制文件与原版游戏安装目录分开。此目录只暂存构建输出，不存放游戏资源。

<a id="python-and-runtime-linkage"></a>

## Python 与运行库链接

Windows 测试程序以 `dice_py.dll` 的形式使用 CPython 2.3.4。该 DLL 必须与可执行文件同目录、架构一致。测试程序、引擎和 Python 都使用共享的 MSVC 运行库（`/MD`）。

此 DLL 配置下请保持 `Py_NO_ENABLE_SHARED` 未定义。CPython 的调用方头文件会请求 `python23.lib`。构建脚本用 `/NODEFAULTLIB:python23.lib` 禁用这一默认库，明确链接 `dice_py.lib`。必须安装匹配的 Visual C++ 运行库。

`bootrun.cmd` 使用诊断性的 `/FORCE` 链接。运行结果只验证实际走过的路径，生成可执行文件并不能证明正式链接完整。
