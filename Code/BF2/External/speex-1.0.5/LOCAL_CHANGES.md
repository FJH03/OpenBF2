<a id="speex-105-local-changes"></a>

# Speex 1.0.5 本地改动

<a id="provenance"></a>

## 来源

- 2026-11-13 从 `https://downloads.xiph.org/releases/speex/` 下载 Xiph.Org 官方发行包 `speex-1.0.5.tar.gz`。
- SHA-256 为 `fce83e97a795d87db84118ec45cea42691474949264e6978bc5a25482ea983b5`，与 Xiph 在同一目录发布的 `SHA256SUMS.txt` 一致。
- 采用 BSD 风格许可，见 `COPYING`。
- 选择此版本是因为 GameSpy Voice SDK 将版本锁定于此。Voice2 的 `changelog.txt` 在 2.07.02 下写有 “Fixed all VC6 projects to use Speex 1.0.5”，`Voice2/libspeex/libspeex.vcxproj` 列出 `..\speex-1.0.5\libspeex\*.c`。BF2.exe 静态链接的也是此版本。在 BF2.exe 中找到的 libspeex 1.0.5 数据表全都逐字节匹配（21 张表中找到 20 张）。其中包括文件偏移 0x57B8B0 处的 `cdbk_nb`，`exc_*`、`gain_cdbk_*`、`hexc_*`、`high_lsp_cdbk*`、`cdbk_nb_*` 码本和子带 QMF 滤波器 `h0`/`h1`。第 21 张表的情况见下文。

<a id="source-changes"></a>

## 源码改动

无。所有文件均与发行包逐字节一致。仅新增了 `LOCAL_CHANGES.md`。

<a id="build"></a>

## 构建

- OpenBF2 只编译 GameSpy Voice2 所需的 libspeex 编解码文件（见 CMake 和 MSVC 清单）。发行包自带的构建脚本（`configure`、`Makefile.*`、`win32/`）原样保留，绝不运行。
- **不定义 `SLOW_TRIG`。** 在 1.0.5 中，`math_approx.c` 仅在满足 `#ifdef SLOW_TRIG` 时才编译 `cos_sin[102]` 和 `speex_cos()`。`nb_celp.c` 也只在相同条件下将 `cos` 映射为 `speex_cos`。发行包和 GameSpy 项目都未定义它。
- 原版采用相同的默认构建方式。BF2.exe 不含 `cos_sin` 表，其 Speex 代码在 0x738000..0x752000 范围内有 12 处以 x87 内联指令 `fcos` 调用 CRT 的 `cos`（MSVC `/Oi` 内建函数）。以下是两个例子。
  - `0x73D021` 是 `nb_encoder_init` 的分析窗，计算 `.54 - .46*cos(M_PI*i/part1)`。常量 0.54 位于 `0x921AD8`，0.46 位于 `0x921AE0`，π 位于 `0x921AE8`。结果存入 `st->window[i]`。
  - `0x73EAB9` 位于 `nb_encode`，先在 `0x73EA9F` 调用 `lsp_enforce_margin(..., 0.05f)`，再原地执行 `interp_lsp[i] = cos(interp_lsp[i])`。

<a id="standard-math-note"></a>

## 标准数学库说明

原生构建调用平台 libm 的 `cos`（x64 用 SSE2，arm64 用 NEON 或标量），原版使用 x87 的 `fcos`。两者的浮点结果在最低几位可能有差异（窗函数系数和插值后的 LSP）。这遵循所有者对数值和 CRT 边界条目制定的标准数学库策略（2026-11-09），保留 CRT 的原生行为，不做模拟。Speex 比特流格式不受影响，音频帧仍与原版客户端及服务器兼容。
