<a id="external-dependencies"></a>

# 外部依赖

本目录存放随仓库提供的第三方库及其引擎集成代码。保留上游版权声明、许可证文件及源码布局。尽量缩小本地改动范围，并在对应依赖旁记录变更。

<a id="inventory"></a>

## 依赖清单

| 组件 | 位置与来源 | 用途 |
| --- | --- | --- |
| CPython 2.3.4 | `python-embedded/py-src-2.3.4/`，Python 2.3.4 源码发行包 | 嵌入式解释器，构建为 `dice_py.dll` 或 `libdice_py.so` |
| zlib 1.2.3 | `zlib-1.2.3/`，包含 minizip | 压缩、归档及嵌入式 Python |
| TinyXML | `TinyXML/`，上游 TinyXML 源码 | 通过引擎封装解析 XML |
| GameSpy SDK | `GameSpy/`，2007 年 12 月的 SDK，包含 qr2 3.04.00 | 网络服务集成 |
| gameswf 与 base | `gameswf/` 和 `base/`，Thatcher Ulrich 的 tu-testbed 2006 年 2 月 27 日快照 | SwiffPlayer 菜单播放 |
| Expat 1.95.0 | `expat/`，官方 `libexpat` 标签 `R_1_95_0`，未经修改的 MIT 许可源码（[来源和哈希](expat/README.md)）。[CHOSEN, not recovered] 用来替代 DICE 修改过的解析器 | SwiffPlayer XML |
| libogg 1.3.6 和 libvorbis 1.3.7 | `libogg-1.3.6/` 和 `libvorbis-1.3.7/`，Xiph.Org 源码 | BF2Audio 的 Ogg/Vorbis 解码 |
| Speex 1.0.5 | `speex-1.0.5/`，未经修改的 Xiph.Org 官方发行包，BSD 许可（[COPYING](speex-1.0.5/COPYING)、[来源、原版表匹配及构建说明](speex-1.0.5/LOCAL_CHANGES.md)） | VoIP 客户端的 GameSpy Voice2 编解码器（`gvSpeex.c`） |
| Dear ImGui | `imgui/`，`v1.92.9b-docking`，提交 `b48d1af` | 编辑器界面 |
| ImGuizmo | `ImGuizmo/`，标签 `1.10`，提交 `b796ac3` | 编辑器变换操纵器 |
| FFmpeg Bink 解码器 | `ffmpeg-bink/`，FFmpeg 7.1.1 的七个未修改文件及一个 OpenBF2 适配层（[README](ffmpeg-bink/README.md)），LGPL-2.1+ | macOS 和 Windows x64 上播放 Bink 影片（`RendDX9Abi/BinkFFmpeg.cpp`）。Windows x86 使用 RAD 的 `binkw32.dll` |
| meshoptimizer | `meshoptimizer/`，zeux/meshoptimizer 标签 `v1.3` 的 `src/meshoptimizer.h` 和 `src/stripifier.cpp`，未经修改，MIT 许可（[LICENSE](meshoptimizer/LICENSE.md)） | macOS 上实现的 D3DX 子集中的 `D3DXConvertMeshSubsetToSingleStrip`（`Platform/Gfx/Metal/D3DXMesh.cpp`） |

表中仅列出随仓库提供的输入，各可执行文件实际包含的 SDK 模块由各映像的构建清单选择。`BFMeme/` 和 `gameswf/SwiffPlayer/` 含有引擎专用代码，“上游库未经修改”的说明不适用于这些代码。

各组件以各自源码和许可证文件的条款为准。分发相应组件时，请一并保留 [Python 许可证](python-embedded/py-src-2.3.4/LICENSE)、[FFmpeg LGPL 声明](ffmpeg-bink/COPYING.LGPLv2.1)、[Dear ImGui 许可证](imgui/LICENSE.txt)、[ImGuizmo 许可证](ImGuizmo/LICENSE)、[meshoptimizer 许可证](meshoptimizer/LICENSE.md)及 [Speex 许可证](speex-1.0.5/COPYING)。其他依赖的声明见各自源码文件及随附的上游文档。

<a id="build-and-layout-contracts"></a>

## 构建和布局约定

<a id="embedded-python"></a>

### 嵌入式 Python

Windows 构建由 [build_python.cmd](../../Build/python/build_python.cmd) 管理。它编译仓库中的 CPython 源码和 zlib，将解释器命名为 `dice_py`，并提供调用它的 `pycheck` 程序。解释器的架构和运行库设置应与加载它的引擎匹配。Linux 集成位于 `python-embedded/linux/`。

### TinyXML

编译四个 TinyXML 实现文件时不要定义 `TIXML_USE_STL`。启用它会改变对外公开的字符串类型和函数签名。引擎使用 `TiXmlString`。仓库内版本的版本号常量与可用 API 并不完全对应，修改调用或更换库时请核对头文件。

`dice::hfe::XMLDocument`、`XMLNode` 和 `XMLAttribute` 是引擎的封装类型，其行为应与上游 TinyXML 实现分开考虑。

### GameSpy

此 SDK 比原版游戏依赖的版本更新。升级时需明确列出选用的构建输入和集成接口。持续维护的差异见[本地改动](GameSpy/LOCAL_CHANGES.md)。

<a id="gameswf-and-base"></a>

### gameswf 与 base

保持 `gameswf/` 和 `base/` 同级，并将 `Code/BF2/External/` 加入头文件搜索路径。两个库都使用 `base/...` 形式的包含路径，base 自身的源码也不例外。`base/tu_config.h` 包含本目录下由集成方维护的 `compatibility_include.h`。

[swiffplayer.cmd](../../Build/swiffplayer.cmd) 独立于专用服务器构建播放器。本地适配汇总在 [GAMESWF_DIVERGENCES.md](gameswf/GAMESWF_DIVERGENCES.md)。修改封装层时使用所附库提供的带类型接口。

<a id="audio-codecs"></a>

### 音频编解码器

[bf2audio.cmd](../../Build/bf2audio.cmd) 将选定的 Ogg/Vorbis C 文件编译进 BF2Audio。解码器是必需组件，缺失源码时会停止构建。[音频对比测试程序](../../Build/bf2audio_diff.cmd) 将解码器的 PCM 哈希差异与其他检查分开处理。

<a id="editor-ui"></a>

### 编辑器界面

Dear ImGui 和 ImGuizmo 仅供编辑器使用。编辑器 CMake 目标选取部分上游源码，包括 ImGui 核心、Win32/DX9 后端、字符串辅助函数和 ImGuizmo。游戏映像的全量编译检查不涉及它们。

更新仓库内的第三方库时，请记录确切的上游版本，对照该版本核实文件，保留原有声明，并在替换前审查本地改动。
