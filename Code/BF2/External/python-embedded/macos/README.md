<a id="macos-embedded-python"></a>

# macOS 嵌入式 Python

本目录包含 `libdice_py.dylib` 的 Darwin 版 `pyconfig.h`。该动态库是 macOS 专用服务器移植版所用的嵌入式 CPython 2.3.4。原版没有 macOS 服务器，此移植是应所有者要求作出的平台改动，属于 `[CHOSEN, not recovered]`。
构建描述与 Linux 共用，位于 [../linux/CMakeLists.txt](../linux/CMakeLists.txt)。CMake 在 Darwin 上运行时会选用本目录的 `pyconfig.h`。移植工作的总体情况见 [docs/macos-port.md](../../../../../docs/macos-port.md)。

<a id="build-and-check"></a>

## 构建与检查

在仓库根目录使用根项目构建，库将放到 `bf2` 旁。

```sh
cmake --preset macos-x64
cmake --build out/build/macos-x64 --target dice_py dice_py_check_run
```

若要同时构建两个架构切片，请改用 `cmake --preset macos-universal` 并构建 `out/build/macos-universal`。这个 `[CHOSEN, not recovered]` 预设会传入 `CMAKE_OSX_ARCHITECTURES="arm64;x86_64"`。每个切片分别按编译器架构宏选择 `VA_LIST_IS_ARRAY` 的覆盖值，与运行配置命令的宿主无关。原生 arm64 运行仍需由所有者在 M2 上验证。

也可像 Linux 一样单独构建。

```sh
cmake -S Code/BF2/External/python-embedded/linux -B out/build/dice_py-macos \
      -G "Unix Makefiles" -DCMAKE_BUILD_TYPE=RelWithDebInfo -DCMAKE_OSX_SYSROOT=macosx
cmake --build out/build/dice_py-macos --target dice_py_check_run
```

库的安装名为 `@rpath/libdice_py.dylib`。`bf2` 和 `dice_py_check` 都使用运行时搜索路径 `@loader_path`，相当于 Mach-O 中的 `$ORIGIN`。

<a id="differences-from-the-linux-build"></a>

## 与 Linux 构建的差异

| 项目 | macOS | 原因 |
| --- | --- | --- |
| `pyconfig.h` | 仓库内 Darwin x86_64 的 configure 输出，另加两项已标注的覆盖设置 | 见 `pyconfig.h` 顶部的来源说明。 |
| `HAVE_BROKEN_POSIX_SEMAPHORES` | 手动定义 | Darwin 将 `_POSIX_SEMAPHORES` 定义为 `-1`，`sem_init` 会以 `ENOSYS` 失败。若不覆盖，2.3 的线程模块会用它构建每一把锁。 |
| `VA_LIST_IS_ARRAY` | 仅在 arm64 上取消定义 | arm64 Darwin 的 `va_list` 为指针。参考机为 x86_64，此配置尚未测试。 |
| `Modules/_localemodule.c` | 使用 `-U__APPLE__` 编译 | 其 Apple 分支需要 framework 构建提供的 `macglue.h` 和 Carbon 工具箱衔接代码。禁用该分支后使用与 Linux 相同的通用 POSIX 实现。 |
| `sys.platform` | 与 Linux 一样为 `linux2` | 游戏脚本是按 `win32` 和 `linux2` 编写的。保留 Linux 值即可沿用原版 Linux 服务器的执行路径。 |
| `--no-undefined` | 不传入 | `ld64` 已经会拒绝 dylib 中的未定义符号。 |
| SDK 根目录 | 预设中设置 `CMAKE_OSX_SYSROOT=macosx` | 否则 Apple clang 会优先搜索 `/usr/local/include`（Homebrew）。运行 configure 时也用了相同的 SDK 根目录。 |

`dice_py_check_run` 在 macOS 15.7 x86_64 上已通过初始化、64 位指针往返、40 个内置模块、zlib 和回环 UDP 检查。由于引擎自行设置 `sys.path`，会出现与 Linux 相同的前缀搜索警告。

<a id="posix-publication-s210"></a>

## POSIX 数据发布（S2.10）

[CHOSEN, not recovered] `Python/ceval.c` 对待处理调用队列索引、工作标志及生产者的非阻塞锁使用 C11 原子操作。尝试加锁失败时沿用原有的拒绝返回值（-1），在嵌套信号处理器中也一样。顺序一致性保证消费者读取前队列条目已发布，生产者复用前该条目已退出使用。
`ceval.c` 和 `Objects/longobject.c` 在 POSIX 上每次访问 `_Py_Ticker` 都使用 `__atomic`，导出的标量声明保持不变。`Objects/obmalloc.c` 通过 C11 原子操作先发布内存区向量，再发布计数，并按上游要求保留旧向量。这些改动也适用于 Linux。Windows 分支保持不变。

`Code/Tests/s2_10_threads` 中的专项检查以四个并发生产者向真实库提交 40,000 个回调。
