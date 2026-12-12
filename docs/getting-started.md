<a id="getting-started"></a>

# 入门指南

BF2Rebuilt 正在重建《战地 2》1.50 引擎，目前尚未完成。建议先编译已还原的源码，再运行专项检查。用 `/FORCE` 生成的可执行文件仍可能包含尚未解析的调用，不能据此认定服务器、客户端或编辑器能完整运行一次会话。

本项目的代码可以独立构建。构建客户端或编辑器还需要 DirectX 9 SDK。

<a id="pick-your-starting-point"></a>

## 按任务选择构建环境

| 任务 | 构建环境 | 相关阅读 |
| --- | --- | --- |
| 还原引擎行为或验证原版内存布局 | MSVC x86 | [Windows x86](building.md#windows-x86) |
| 开发 Windows 原生专用服务器 | MSVC x64 | [Windows x64](building.md#windows-x64) |
| 开发 Linux 原生专用服务器 | Linux x86-64 | [Linux 与 WSL](building.md#linux-and-wsl) |
| 开发 macOS 原生专用服务器或移植 Mac 客户端 | macOS、AppleClang | [macOS](building.md#macos) 和 [macOS 移植说明](macos-port.md) |
| 开发重建版客户端或其 DLL | MSVC x86、原生插件 ABI | [客户端与插件](building.md#client-and-plugins) |
| 开发原生 64 位客户端 | MSVC x64 | [原生 x64 客户端](building.md#native-x64-client) |
| 开发编辑工具 | MSVC x86 | [编辑器](building.md#editor)和[控制台命令](editor-console.md) |

64 位服务器和客户端中，含指针的数据结构采用平台原生布局。验证原版类的大小和成员偏移时，请使用 x86。插件脚本的 `native` 参数选择与重建版宿主匹配的 x86 构建，`x64` 参数选择 64 位构建。

<a id="first-successful-check"></a>

## 完成首次构建检查

安装 MSVC、Windows SDK、CMake 3.21 或更高版本以及 Ninja。打开 **Visual Studio x86 开发人员终端**，进入仓库根目录并运行以下命令。

```powershell
cmake --preset msvc-x86 -B out/build/local-x86
cmake --build out/build/local-x86 --target bf2_recovered
cmake --build out/build/local-x86 --target bf2_run_checks
```

这些命令会编译引擎静态库，并对位流、ABI、对象序列化以及对象与物理系统运行专项检查。无需启动服务器。各平台的构建方法、可执行文件的依赖项、输出位置和运行环境配置见[构建指南](building.md)。

`Code\Build` 和 `Code\Tests` 下的批处理脚本通过 `Code\Build\vsdevcmd.cmd` 初始化 Visual Studio 开发环境。可以将环境变量 `BF2_VSDEVCMD` 设为本机 `VsDevCmd.bat` 的路径，也可以让脚本通过 `vswhere` 自动检测。详见 [Windows 环境要求](building.md#windows-prerequisites)。

<a id="find-your-way-around"></a>

## 熟悉项目

阅读[引擎架构](architecture.md)，了解启动流程、内容加载和各二进制模块的边界。修改引擎行为前，再阅读[开发指南](development.md)和 [AGENTS.md](../AGENTS.md)。这两份文档说明了证据要求、智能体需要访问的工具、验证流程和提交前必须完成的人工审查。

不同架构和不同贡献者应使用各自独立的构建目录。请保留原版游戏安装目录作为参考，将重建版的构建产物放在其他目录。测试服务器时，请使用独立配置和未占用的端口，将 **16567** 留给人工交互测试。
