<a id="ffmpeg-bink-decoders-vendored-subset"></a>

# FFmpeg Bink 解码器（仓库引入的子集）

macOS、Linux 和 Windows x64 客户端使用 FFmpeg 的 Bink 视频和 Bink 音频（DCT）解码器，播放 Battlefield 2 的 Bink 1 影片（`mods/*/Movies/*.bik`）。macOS/Linux 将解码器静态链接进 `bf2_client`，Windows x64 将其静态链接进 `RendDX9.dll`（`Code/Build/renddx9.cmd x64`）。Windows x86 保留 RAD Game Tools 的 `binkw32.dll`，不编译本目录内的任何文件。所有者分别于 2026-11-01（macOS）和 2026-11-07（x64）作出决策。集成和验证情况见下文。

<a id="how-the-game-uses-it"></a>

## 游戏中的调用方式

全部 Bink 调用都位于 `Code/BF2/GeomMisc/MenuRend/Video.cpp`（渲染器映像），声明在 `Code/RendDX9Abi/Bink.h`。`Video::open` 对路径列表中的每个条目调用 `BinkOpen`，并调用 `BinkGetSummary`。`Video::doFrame` 每帧依次运行 `BinkWait`、`BinkDoFrame`、加锁、`BinkCopyToBuffer(BINKSURFACE32 | BINKCOPYALL)`、解锁及 `BinkNextFrame`。`FrameNum` 回绕到 1 时，菜单影片会循环播放。片头影片（`FSMoviePlayer`）会设置声音系统，而菜单背景影片（SwiffRender 的 `?` 填充）不设置，因此与原版一样静音播放。

Windows x86 仍链接 RAD 的 `binkw32.dll`。macOS 和 Windows x64 定义 `BF2_BINK_PORT` 并链接 `[CHOSEN, not recovered]` 的替代实现，包括 `Code/RendDX9Abi/BinkFFmpeg.cpp`（容器、解码、时钟、颜色转换），以及 `BinkAudioCoreAudio.cpp`（AudioQueue，macOS）或 `BinkAudioDirectSound.cpp`（x64）。行为通过与原版 `binkw32.dll` 进行黑盒对比测得，从未反编译 binkw32，只使用其导出名称及调用语义。

- 颜色采用最近邻色度、整数表（亮度用 `floor`，色度用 `trunc`）和 BT.601 有限范围。对随游戏发行的全部七部影片共计 36 帧的比较结果与原版逐位一致。两部菜单影片为灰度（头标志 0x20000，色度平面为零），原版和移植版都显示灰度（R = G = B）。
- 时钟从首次 `BinkWait` 起按实际时间计时。有声时，滞后画面会追赶进度，音频欠载会在一段静音后重新开始。无声时，某帧若滞后超过约两个帧周期，就会丢弃累计延迟。`BinkPause(0)` 使当前帧在 1.25 个帧周期后到期。
- 音频与对应帧一起解码，循环时重新开始。`[CHOSEN]` 有声暂停后，原版会跳过约 0.8 秒的音频，移植版则平滑续播（所有者于 2026-11-07 决定）。

<a id="validation"></a>

## 验证

- 解码器使用 `bf2_bink_decode_test video <bik> <frame> <ref.yuv> [<ref.bgra>]`、`... loop <bik>` 和 `... audio <bik> <ref.f32le>`，对照用 `ffmpeg` 命令行工具从只读安装目录生成的参考数据。例如 `ffmpeg -i menu_loggedin.bik -vf "select=eq(n\,299)" -frames:v 1 -f rawvideo -pix_fmt yuv420p f300.yuv` 和 `ffmpeg -i Dice.bik -map 0:a:0 -f f32le -c:a pcm_f32le Dice.f32le`。从游戏提取的帧和音频保留在仓库之外。
- 黑盒测试程序 `Code/Tests/movies/bink_harness.cpp` 用一份源码构建两个版本。原版测试程序是 32 位 Windows 程序，加载 `binkw32.dll`，像 `Video.cpp` 一样驱动它。它使用模拟的 `IDirectSound`，播放游标跟随实际时间推进。移植版链接 `BinkFFmpeg.cpp` 并使用同一张理想化声卡（`--sysaudio` 使用真实后端）。可通过选项使播放卡住、暂停、延迟或循环。Windows 下用 `Code/Tests/movies/bink_harness.cmd` 构建，macOS 移植版用 CMake 目标 `bf2_bink_harness`。分析工具在 `tools/bink/` 下（`timing.py`、`bink_av.cpp`、`colour.py`、`fit_colour.py`）。

<a id="provenance"></a>

## 来源

- 取自 ffmpeg.org 的 FFmpeg 7.1.1 官方发行包（`ffmpeg-7.1.1.tar.xz`，SHA-256 为 `733984395e0dbbe5c046abda2dc49a5544e7e0e1e2366bba849222ae9e3a03b1`）。
- 下列文件逐字节原样复制，表中列出每个副本的 SHA-256。

| 文件 | SHA-256 |
| --- | --- |
| `libavcodec/bink.c` | `e132ee588345c9f7675c3fa0f58b3b40eb1a355839734188ab2be49e9f63b2d0` |
| `libavcodec/binkaudio.c` | `031808c16afec24009a5b47f74d2ff00eb52406b0bb4e85544b0ad44354258e6` |
| `libavcodec/binkdata.h` | `e549d4f3df3debd0de047593db32ce9d671de210475c76aefd1a741b815b4080` |
| `libavcodec/binkdsp.c` | `2e23cb9d22c5353aa8a1d37dbaf5844cb4a2bac9bee2d42a321ed31db7c3b604` |
| `libavcodec/binkdsp.h` | `f5cc98c60913a070fbd3f4674153b92db271ce1235066ae1228b23e4aad894ff` |
| `libavcodec/wma_freqs.c` | `c8992e806736dd708015c2121bf1773e4c4bbf3201840cbdf7f6c5f3754ee46c` |
| `libavcodec/wma_freqs.h` | `aeef407a065e961f18176fb17918c403f69686e6eb84d717bd688b1511789a56` |
| `COPYING.LGPLv2.1` | `b634ab5640e258563c536e658cad87080553df6f34f62269a21d554844e58bfe` |
| `LICENSE.md` | `cb48bf09a11f5fb576cddb0431c8f5ed0a60157a9ec942adffc13907cbe083f2` |

未对 FFmpeg 文件做本地修改。未引入 FFmpeg 构建系统、configure 脚本、汇编代码或 libavutil/libavcodec/libavformat 的其余部分。

<a id="the-shim-openbf2-port-code"></a>

## 适配层（OpenBF2 移植代码）

`shim/` 专为 OpenBF2 编写，未取自 FFmpeg。它替代这两个解码器依赖的 FFmpeg 基础设施。

- 用与 FFmpeg 头文件同名的单行转发文件（`avcodec.h`、`get_bits.h`、`libavutil/tx.h` 等）引入 `shim/ffbink_shim.h`，使 FFmpeg 源码无需修改即可编译。
- `ffbink_shim.h` / `ffbink_shim.c` 提供带边界检查的小端位读取器、单级小端 VLC 表、引用计数帧及缓冲区、bink.c 选用的 C 语言块和像素辅助函数（`clear_block`、`fill_block`、`put_pixels8/16`）、日志、对齐内存分配，以及逆 DCT（DCT-III，基于 FFT，缩放与 FFmpeg 的 `AV_TX_FLOAT_DCT` 一致）。
- `ffbink.h` 提供精简的 C 接口（音视频的打开、解码、刷新和关闭），供 `Code/RendDX9Abi/BinkFFmpeg.cpp` 使用。后者实现游戏调用的 Bink API，并自行读取 `.bik` 容器。
- 编译器移植适配（2026-11-07）在 macOS 上使用 GCC/clang 属性，MSVC 下使用 `__forceinline`、`_BitScanReverse`、`__declspec(align)`、`__declspec(noreturn)` 和 `_USE_MATH_DEFINES`。Windows 下用 `InitOnceExecuteOnce` 实现 `ff_thread_once`，并使用 `_aligned_malloc`/`_aligned_free`。MSVC 以 C11 编译 FFmpeg 文件（`/std:c11 /O2`）。

不包含 Bink 音频的 RDFT 变体（`binkaudio_rdft`）。`av_tx_init` 拒绝 `AV_TX_FLOAT_RDFT`，遇到此类音轨会在 `BinkOpen` 中具名的 `[FRONTIER]` 处停止。Battlefield 2 随附的影片均不含此类音轨（全部为 `binkaudio_dct`）。`BinkOpen` 拒绝 Bink 2（`KB2`）文件，因为 FFmpeg 的解复用器也不解码它们。

<a id="linux-output"></a>

## Linux 输出

原生 Linux 客户端通过 `BF2_LINUX_CLIENT` 使用相同解码器，由 `RendDX9Abi/BinkAudioSDL.cpp` 通过 SDL3 输出浮点 PCM。这是[议题 #36](https://github.com/kr4uzi/OpenBF2/issues/36) 下的 [CHOSEN, not recovered] 集成，未修改 FFmpeg 源码或 `.bik` 格式。SDL 不提供精确的 DAC 游标，因此用 SDL 已消耗的帧数减去一个设备缓冲区的帧数估计播放位置。暂停时冻结时钟，销毁流时确保在释放影片音源前其回调已停止。

安装 SDL3 开发文件后，可用以下命令构建独立的 Linux 检查程序。

```sh
cmake -S Code/Tests/linux_audio -B out/linux-audio-check -G Ninja
cmake --build out/linux-audio-check
ctest --test-dir out/linux-audio-check --output-on-failure
```

生命周期测试使用 SDL 的虚拟驱动和 OpenAL Soft 的空后端，无法证明能听到声音。同目录的 `bf2_linux_bink_decode` 支持上文所述的 video、loop 和 audio 命令。验证影片的实际声音及同步情况仍需运行客户端。

<a id="licence"></a>

## 许可

FFmpeg 文件采用 GNU 宽通用公共许可证 2.1 版或（由你选择）任何更高版本，见 `COPYING.LGPLv2.1`、`LICENSE.md` 和每个文件顶部的声明。版权仍归声明列出的 FFmpeg 作者所有，包括 Konstantin Shishkov、Peter Ross、Daniel Verkamp 等。这些文件均不属于 FFmpeg 仅采用 GPL 的部分。

OpenBF2 仓库整体采用 GPL-3，可与 LGPL-2.1-or-later 代码组合并静态链接（LGPL 2.1 第 3 节允许按 GPL 使用相关代码）。这适用于链接这些文件的映像，即 macOS/Linux 的 `bf2_client` 和 Windows x64 的 `RendDX9.dll`。分发这些二进制文件的人也必须提供这些文件的对应源码（由于整体适用 GPL-3，还需提供整个程序的对应源码）。本仓库已提供相关源码，分发时请一并保留 `COPYING.LGPLv2.1` 和 `LICENSE.md`。Windows x86 构建不含这些文件。适配层文件属于 OpenBF2，适用仓库的许可证。

<a id="updating"></a>

## 更新

从较新的 FFmpeg 版本复制同样的七个文件，更新上表哈希，运行 `bf2_bink_decode_test` 及黑盒测试程序（见上文“验证”），再用 MSVC 构建 `renddx9.cmd x64`。若解码器开始使用更多 libavutil 或 libavcodec 功能，请扩展适配层，切勿编辑 FFmpeg 文件。
