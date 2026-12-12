<a id="swiffplayer-expat-substitute"></a>

# SwiffPlayer 的 Expat 替代实现

[CHOSEN, not recovered] 所有者于 2026-11-08 决定用官方 libexpat 1.95.0 替代 DICE 修改过的 Expat，并记录这一选择。原版 `SwiffPlayer.dll` 链接的是修改过的 C++ 解析器，准确源码已无法取得。James Clark 的 1.x 发行站点已消失且没有存档。
swf 工作线对照公开发行版本进行了鉴别，原版与检查过的所有公开版本都不同。例如 `namingBitmap` 含 328 个字而非常见的 320 个，xmlrole 使用较早的角色编号。本项依赖来自上游公开源码，未还原 DICE 源码，也没有与原版精确匹配。

已知行为差异在于 XML 名称字符分类。原版多出位图第 40 页（第 320–327 个字），U+30xx 对应的名称页表项引用该页。加上名称字符、名称起始字符页表项的差异，原版允许更多码点。鉴别报告对完整基本多文种平面（BMP）的比较显示，原版多认定 385 个名称起始字符、402 个名称字符，官方 1.95.0 表中没有独有的此类字符。替代实现保留上游分类。旧版角色编号在内部也有所不同。尚不能断言解析器完全等价或已列出所有行为差异。

<a id="source-and-license"></a>

## 来源与许可

- 源码位于 <https://github.com/libexpat/libexpat/tree/R_1_95_0>。
- 标签为 `R_1_95_0`（官方 1.95.0 版）。
- 归档文件位于 <https://github.com/libexpat/libexpat/archive/refs/tags/R_1_95_0.tar.gz>。
- 归档 SHA-256 为 `0d0ea80686a51330e34f541dde726c7bb4914fe0cbbd167fb8f724d160400846`。
- 采用 MIT（Expat）许可，版权属于原作者 Thai Open Source Software Center Ltd 和 Clark Cooper。须保留 [COPYING](COPYING) 及全部源码声明。归档中其他位置的旧 C++ 文件未引入仓库。

仅复制了 `expat/COPYING` 及 `expat/lib/` 下所需的源码和头文件。所有上游文件均未改动。复制前，对下列每个文件都从所有者提供的归档中用 `tar -xOf` 提取，经管道传给 `shasum -a 256`，再与只读解压目录核对。仓库中的副本也已核实。未复制或执行上游的任何测试、文档或构建脚本。

| 文件 | 归档中的 SHA-256 | 解压文件及仓库副本的 SHA-256 |
| --- | --- | --- |
| COPYING | `0e5a15440a08015d814b5fee7c1aac9f6c56ee6fc8e8288cba1eef5abd259bfc` | `0e5a15440a08015d814b5fee7c1aac9f6c56ee6fc8e8288cba1eef5abd259bfc` |
| xmlparse.c | `a0aa5a78b63dd74372332e491a57d464070952a09c286d0b24f276b373abbda9` | `a0aa5a78b63dd74372332e491a57d464070952a09c286d0b24f276b373abbda9` |
| xmltok.c | `bc9b77523e30046e2985ea000baccbbb58735c56824c8ca5b7ffe9d3f34d7ab1` | `bc9b77523e30046e2985ea000baccbbb58735c56824c8ca5b7ffe9d3f34d7ab1` |
| xmltok_impl.c | `035e5fde53aacfd38b4dd499ab5bc0d64eb8574b305e24177a44d3358cde481d` | `035e5fde53aacfd38b4dd499ab5bc0d64eb8574b305e24177a44d3358cde481d` |
| xmltok_ns.c | `a02dac0b291801fe427f7642e63e55cf319e047b19539e246bea7d10293d948c` | `a02dac0b291801fe427f7642e63e55cf319e047b19539e246bea7d10293d948c` |
| xmlrole.c | `744268a80b6f328afddc6d09142d56f8e4ecad686e755b81e8f5b14cc97a221a` | `744268a80b6f328afddc6d09142d56f8e4ecad686e755b81e8f5b14cc97a221a` |
| expat.h | `69aaf81d7f0b1ad7cfb99c70392421f52a6c2610c46b71f39d57cf43e9d152a5` | `69aaf81d7f0b1ad7cfb99c70392421f52a6c2610c46b71f39d57cf43e9d152a5` |
| xmlrole.h | `552324a96e741a748e29be322b48329c21427d19d0961ee69229bab608ca193b` | `552324a96e741a748e29be322b48329c21427d19d0961ee69229bab608ca193b` |
| xmltok.h | `0d436cbd3a3f313aeb7ab4601af3ae917f560abd24f70728625207d4250fae04` | `0d436cbd3a3f313aeb7ab4601af3ae917f560abd24f70728625207d4250fae04` |
| xmltok_impl.h | `577149bf7372ad62e8ad3e36ba82686c90efac0b694a19270c7b728999af7a39` | `577149bf7372ad62e8ad3e36ba82686c90efac0b694a19270c7b728999af7a39` |
| ascii.h | `00455fbd18eff9b9d444da082f9710189042c2b6d3907f3f863300aff9d1e484` | `00455fbd18eff9b9d444da082f9710189042c2b6d3907f3f863300aff9d1e484` |
| asciitab.h | `bfcf3aeff5a7ab136b54e86bd54dfe79ef610ebc792ff13a1dc0f0575e5912d4` | `bfcf3aeff5a7ab136b54e86bd54dfe79ef610ebc792ff13a1dc0f0575e5912d4` |
| iasciitab.h | `d8d1746408ac696427578ffd3491fb1714dec19bc58a39aca5cc142ba3114f92` | `d8d1746408ac696427578ffd3491fb1714dec19bc58a39aca5cc142ba3114f92` |
| latin1tab.h | `e46ab81b6bd03431b5878b8cc2db1098aa9eeaa8068a52f63fb2ec29a286f05e` | `e46ab81b6bd03431b5878b8cc2db1098aa9eeaa8068a52f63fb2ec29a286f05e` |
| nametab.h | `63a71bfd650c5a883aa630a042ec1636307773988ae648305c90c0036aa0335b` | `63a71bfd650c5a883aa630a042ec1636307773988ae648305c90c0036aa0335b` |
| utf8tab.h | `1e941e1bd2c5a94c8e4c269f3ec419c6ccbfa5008a186e3451d8f372429406b6` | `1e941e1bd2c5a94c8e4c269f3ec419c6ccbfa5008a186e3451d8f372429406b6` |

<a id="openbf2-integration"></a>

## OpenBF2 集成

`config.h` 是 OpenBF2 独立维护的文件，[CHOSEN, not recovered]。构建将本目录加入解析器头文件搜索路径，让上游的 `<config.h>` 指向此文件。它选用本机字节序、标准内存函数、窄字符 UTF-8 回调，并按原版观察结果禁用命名空间处理和参数实体/DTD 支持。不强行改写任何上游文件。三个 C 翻译单元为 `xmlparse.c`、`xmltok.c` 和 `xmlrole.c`。`xmltok_impl.c` 和 `xmltok_ns.c` 是被包含的片段，禁止独立编译。

CMake 构建 `bf2_expat_static` 并链接到 macOS 的 SwiffPlayer 和客户端。`Code/Build/swiffplayer.cmd` 对 MSVC x86/x64 都使用 `/TC` 和 `lib.exe`。每次编译 C 源码均选择 `DEDICATED=0` 并强制包含 `Core/BuildConfig.h`。
`gameswf_xml.cpp` 中的原生 C++ 外观层保留已核实的创建、保存处理器和加载 XML 的调用顺序，将解析器持有的状态及回调适配到 C API。它没有复刻原版解析器的布局和含 30 个槽位的虚接口。
所有平台都采用已还原的 XML 加载行为。传入非最终输入块，只有解析结果为 1 时状态才为 0，在 onData 之前释放解析器，即使解析失败也传入 String 类型的源参数。现有 S3 的 String、对象图和虚拟机桥接仍是主动选定的实现。引入此依赖不会在动作层启用 XML 工厂，发布工厂及集成原生清理逻辑仍需维护者完成。
