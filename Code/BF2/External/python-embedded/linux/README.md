<a id="linux-embedded-python"></a>

# Linux 嵌入式 Python

本目录将 CPython 2.3.4 与随仓库提供的 zlib 1.2.3 一起构建成 Linux x86-64 用的 `libdice_py.so`，支持独立的解释器检查和仓库根项目的引擎构建。macOS 移植也沿用这份构建描述，配合 [../macos](../macos/README.md) 中 Darwin 的 `pyconfig.h` 生成 `libdice_py.dylib`。引擎目标见公开的[构建指南](../../../../../docs/building.md#linux-and-wsl)。

<a id="build-and-check"></a>

## 构建与检查

在 Linux 或 WSL 上，从仓库根目录执行下列命令。需要 CMake 3.21 或更新版本、Ninja 以及 GCC 或 Clang。

```sh
cmake -S Code/BF2/External/python-embedded/linux -B "$HOME/bf2py-build" \
      -G Ninja -DCMAKE_BUILD_TYPE=RelWithDebInfo
cmake --build "$HOME/bf2py-build" --target dice_py dice_py_check
cmake --build "$HOME/bf2py-build" --target dice_py_check_run
```

在 WSL 下，将构建目录放在 Linux 文件系统中。独立构建的输出目录默认为 `<build>/bin_linux`，可用 `BF2_DICE_PY_OUTPUT_DIR` 覆盖。根项目将库放在 `bf2` 旁。可执行文件和检查程序的运行时搜索路径均使用 `$ORIGIN`。

| 目标 | 用途 |
| --- | --- |
| `dice_py` | 构建 `libdice_py.so` |
| `dice_py_check` | 构建 C++14 解释器检查程序 |
| `dice_py_check_lib` | 将 `copy_reg.py` 和 `types.py` 暂存到构建树中 |
| `dice_py_check_run` | 用这些暂存的模块运行检查 |

检查覆盖解释器初始化和终止、指针及数据导出、内置模块导入、zlib 压缩解压往返，以及回环 UDP 收发。程序绑定临时端口，拒绝 16567。检查不涉及从压缩的标准库 ZIP 导入、动态扩展加载或游戏启动路径。独立检查期间可能出现前缀搜索和模块弃用警告。

暂存模块及其生成的字节码均位于 `<build>/dice_py/check/lib`，保持仓库中的 `Lib/` 目录干净。

<a id="build-contracts"></a>

## 构建约定

[CMakeLists.txt](CMakeLists.txt) 从 [pythoncore.files](../../../../Build/python/pythoncore.files) 推导源码清单，用 Unix 对应实现替换 Windows 的模块表、路径查找和动态加载器。Linux 模块表以 `posix` 替代 `nt`，省略 `msvcrt`。64 位构建还按上游的 64 位排除规则去除 `audioop`、`imageop`、`rgbimg` 和 `yuvconvert`。

从压缩 ZIP 导入依赖 zlib，因此必须包含它。共享库链接时使用 `--no-undefined`。系统依赖包括线程、动态加载、数学库，以及 libc 不提供 `openpty` 时所需的 `libutil`。

保留 GNU C90 方言、`-fno-strict-aliasing`、`-fwrapv`、PIC 和默认符号可见性。目标固定使用 `-O2 -g`，定义 `Py_BUILD_CORE`、`NDEBUG` 和 `BF2_HAVE_ZLIB`。库和检查程序都定义 `DEDICATED=1` 并强制包含引擎的 `BuildConfig.h`。各编译器特有的宽松编译选项均在使用前探测。

<a id="configuration-and-local-changes"></a>

## 配置与本地改动

仓库中的 [pyconfig.h](pyconfig.h) 针对小端 Linux x86-64，使用 LP64 类型、16 字节的 `fpos_t`、UCS-2 Unicode、线程和 pymalloc。CMake 拒绝其他架构。在不同 ABI 上应重新运行 configure，不能直接套用这份配置。

重新生成时，先将仓库中的第三方源码复制到空的临时目录，在那里运行 `CC='gcc -std=gnu89' ./configure`。在当前 GCC 下，旧版 configure 的探测程序要求使用该方言。若用默认方言，可能误判类型大小和平台特性。将生成的头文件放回此处前先做审查。切勿在仓库内的第三方源码树中运行 configure。

构建有意将 `sys.platform` 报告为 `linux2`。默认按 `/usr/local` 下的 Python 2.3 搜索路径，`VPATH` 为空。引擎在解释器初始化后设置游戏内容路径。

仓库中的解释器在 [Modules/zipimport.c](../py-src-2.3.4/Modules/zipimport.c) 有一项本地 LP64 修正。`PyObject_CallFunction(decompress, "Oi", raw_data, -15)` 对 `int` 参数使用 `i`。原来的 `l` 格式在 LP64 上要求更宽的 `long`，可能导致从压缩 ZIP 导入时出现 `OverflowError`。升级源码时保留此补丁。仓库源码与上游发行版并非逐字节一致。

请随解释器保留[上游 Python 许可证](../py-src-2.3.4/LICENSE)及源码声明。

[CHOSEN, not recovered] 所有者要求的 macOS N1 修复将 `Modules/socketmodule.c:socket_inet_ntop` 中 POSIX 缓冲区初始化的范围限制为 `sizeof(ip)`，消除了原先 `sizeof(ip) + 1` 导致的一字节栈越界写入。Windows 分支保持原样。升级源码时保留这项修正。
