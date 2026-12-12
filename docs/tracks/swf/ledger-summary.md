# SwiffPlayer S1 函数清单

[CHOSEN, not recovered] 本分析工具采用自主设计。S1 分类独立于后续还原工作。经审查的完成状态覆盖项保留标识符和状态（1916 项为 done），提交字段留空。

负责人在 2026-11-09（`swf-hashsize`）给出了以下处理意见。原版客户端正常的 24 位、就近舍入模式下，22 个容量相关条目已完成。
5 个 GC/收集器条目因功能齐全而保留引用计数所有权。13 个数值或 CRT 条目继续使用标准数学库和原生 CRT，不模拟 x87。
这 18 项均为 `[CHOSEN, not recovered]`。104 个 (d) 类条目“归属未明，无引用记录”，最终状态为 `unattributed`，
既未断言已还原，也未断言不可达。容量表和上限见 `Code/BF2/External/base/hash_capacity.h`。

| 状态 | 行数 |
|---|---:|
| done | 1916 |
| chosen | 78 |
| unattributed | 104 |
| todo | 67 |
| stop | 3 |
| 合计 | 2168 |

## 覆盖率和分类

**第二轮 85% 验收目标未达到。** B 区至少要有 1840/2164 项同时具备名称和分类。目前有 823 项（38.0%），还差 1017 项。unknown 占比必须低于 15%。

| 分类 | B 区行数 | 占比 |
|---|---:|---:|
| unchanged | 54 | 2.5% |
| changed | 65 | 3.0% |
| new | 10 | 0.5% |
| inline | 695 | 32.1% |
| unknown | 1340 | 61.9% |

已命名 1988 项，已分类 824 项，两者兼备 823 项。另有 E 区 4 行，单独统计。

命名和函数体分类互相独立。unchanged 要求按发布配置明确比对源码和反编译结果的结构、调用和字面量，它无法证明构建产物一致。changed 记录观察到的差异及主要原因代码。new 表示 r586 中没有与所审查职责对应的函数。inline 包括编译出的模板、默认实现和编译器生成的转接代码。推断模板用途时保留类型实参未定的状态，也不据此断言行为未变。证据不足时保留 unknown。

模板符号标明操作，并尽可能注明观察到的步长。模板实参和 DICE 原始符号拼写仍待还原。归入头文件只表明定义位置，原始翻译单元仍未确定。所有原始源文件路径归属都标为 [INFERRED]。base/ 大致对应 2004 年 5 月发布的版本。

## 已审查样本

同一分析人员有针对性地选取了 255 项比对源码和反编译结果，纠正了最初的 12 项命名或分类错误（4.7%）。本次为自查，未做独立随机抽样，也无法据此限定总体误差。第一轮发现两个错误锚点（String 构造函数和 ref_counted::drop_ref）。第二轮纠正了四个标反的 char/wchar_t 重载标签，并在改过的 character 根槽位区块中撤回六个缺乏依据的名称。仍无法判定的比对结果保留为 unknown。规则样例计入本次审查，自动推导的实例不计入人工审查。

| 指令数区间 | B 区行数 | 审查数 | 未知数 |
|---|---:|---:|---:|
| 1-10 | 872 | 94 | 513 |
| 11-30 | 590 | 67 | 395 |
| 31-100 | 550 | 74 | 334 |
| 101-300 | 124 | 15 | 73 |
| 301-1000 | 25 | 3 | 22 |
| >1000 | 3 | 1 | 3 |

额外审查的导出条目位于原始清单键范围之外，包括 0x1006DD90。上表未将其计入任何区间。

## 各方法的结果

链接顺序审计检查了 105 对相邻的非内联锚点，发现 24 处逆序。允许空位的动态规划算法给出 70 个提案，其中 0 个满足字面量或被调函数条件以及局部分差阈值，其余仍为候选。源码序列不含类体内的定义。原版中的空缺不能证明代码由 DICE 新增，源码中的空缺也不能证明发生内联。

已审查的虚表映射覆盖 5 张主表和 234 个槽位，其中 32 个明确保留为空缺。导出结果有 238 个候选，其中 73 个含 B 区条目。由于存在次级表、拆分表和 DICE 新增的槽位，不能只按数量确定所属类。vtwrites 提示可能存在构造或析构函数，无法据此区分两者。

形态精确匹配的模板审计检查了 345 对实例与规则，其中 0 对未通过约束检查。根据字段和控制流的结构约定，新增 211 个推断用途。通过明确的原生值、键和成员设置三元组识别出 68 项绑定。形态哈希和成员绑定都不足以说明函数体未变。

人工排查尚未完成，仍有 432 个超过 30 条指令的未知条目。s1-open.csv 按大小排列剩余工作。不得为了达到 85% 的目标而仅凭顺序或大小命名。

## 各翻译单元的归属和原版地址范围

统计包含按邻近关系推断归属的条目。下表给出各条目起始地址的最小值和最大值，并不表示其中所有 COMDAT 均属于该翻译单元。内联头文件和未定位代码单列。s1-order.csv 记录每组已检查的连续锚点。

| 文件 | B 区行数 | 已命名 | 未知 | 首地址 | 末地址 | 逆序数 |
|---|---:|---:|---:|---|---|---:|
| (unplaced) | 107 | 7 | 100 | 0x1006DB10 | 0x100AA540 | 0 |
| Code/BF2/External/base/container.cpp | 7 | 7 | 6 | 0x1006E3B0 | 0x1006EBC0 | 0 |
| Code/BF2/External/base/container.h | 763 | 719 | 251 | 0x1006E510 | 0x100AA0A0 | 0 |
| Code/BF2/External/base/smart_ptr.h | 94 | 94 | 42 | 0x1006EC50 | 0x100A7BD0 | 0 |
| Code/BF2/External/base/tu_config.h | 5 | 5 | 1 | 0x1006DB40 | 0x1006DBB0 | 0 |
| Code/BF2/External/base/tu_file.cpp | 31 | 31 | 0 | 0x1006DCB0 | 0x1006E380 | 1 |
| Code/BF2/External/base/tu_file.h | 21 | 21 | 20 | 0x1006DC10 | 0x100A4F40 | 0 |
| Code/BF2/External/base/utf8.cpp | 2 | 2 | 1 | 0x1006E6A0 | 0x1006E980 | 0 |
| Code/BF2/External/base/utility.h | 8 | 8 | 2 | 0x1006DC90 | 0x100A4F20 | 0 |
| Code/BF2/External/gameswf/gameswf.h | 28 | 28 | 27 | 0x1006EB70 | 0x100A4850 | 0 |
| Code/BF2/External/gameswf/gameswf_action.cpp | 182 | 174 | 145 | 0x1006FB10 | 0x100A9BE0 | 8 |
| Code/BF2/External/gameswf/gameswf_action.h | 34 | 34 | 33 | 0x1006ECB0 | 0x100A8CC0 | 0 |
| Code/BF2/External/gameswf/gameswf_button.cpp | 26 | 26 | 5 | 0x100A1BE0 | 0x100A3CB0 | 3 |
| Code/BF2/External/gameswf/gameswf_button.h | 10 | 10 | 6 | 0x100A1C70 | 0x100A2840 | 0 |
| Code/BF2/External/gameswf/gameswf_dlist.cpp | 14 | 14 | 14 | 0x100A7800 | 0x100A82A0 | 0 |
| Code/BF2/External/gameswf/gameswf_dlist.h | 6 | 6 | 6 | 0x10071500 | 0x100A7EB0 | 0 |
| Code/BF2/External/gameswf/gameswf_font.cpp | 15 | 15 | 13 | 0x100A01A0 | 0x100A1BB0 | 2 |
| Code/BF2/External/gameswf/gameswf_font.h | 14 | 14 | 14 | 0x10084D60 | 0x100A5BB0 | 0 |
| Code/BF2/External/gameswf/gameswf_fontlib.cpp | 35 | 35 | 35 | 0x100A47F0 | 0x100A7480 | 1 |
| Code/BF2/External/gameswf/gameswf_impl.cpp | 311 | 291 | 205 | 0x1006F0E0 | 0x10084B20 | 7 |
| Code/BF2/External/gameswf/gameswf_impl.h | 119 | 119 | 102 | 0x1006ED60 | 0x100A7740 | 0 |
| Code/BF2/External/gameswf/gameswf_log.cpp | 3 | 3 | 1 | 0x1009AF40 | 0x1009AF90 | 0 |
| Code/BF2/External/gameswf/gameswf_morph2.cpp | 5 | 5 | 4 | 0x1009F5D0 | 0x1009FDB0 | 0 |
| Code/BF2/External/gameswf/gameswf_profile.h | 2 | 2 | 2 | 0x10084CF0 | 0x10084D10 | 0 |
| Code/BF2/External/gameswf/gameswf_render.cpp | 39 | 39 | 38 | 0x1009A3F0 | 0x1009AE90 | 0 |
| Code/BF2/External/gameswf/gameswf_shape.cpp | 62 | 60 | 61 | 0x100963C0 | 0x10099670 | 0 |
| Code/BF2/External/gameswf/gameswf_shape.h | 12 | 12 | 11 | 0x10075BD0 | 0x1009F5A0 | 0 |
| Code/BF2/External/gameswf/gameswf_sound.cpp | 11 | 11 | 10 | 0x1009E8F0 | 0x1009F530 | 0 |
| Code/BF2/External/gameswf/gameswf_stream.cpp | 21 | 19 | 20 | 0x1009D210 | 0x1009D6A0 | 1 |
| Code/BF2/External/gameswf/gameswf_stream.h | 1 | 1 | 1 | 0x1009F5B0 | 0x1009F5B0 | 0 |
| Code/BF2/External/gameswf/gameswf_string.cpp | 20 | 20 | 18 | 0x1008D670 | 0x1009C140 | 0 |
| Code/BF2/External/gameswf/gameswf_styles.cpp | 14 | 14 | 14 | 0x100A3D10 | 0x100A4750 | 0 |
| Code/BF2/External/gameswf/gameswf_styles.h | 9 | 9 | 9 | 0x10086550 | 0x100A3DA0 | 0 |
| Code/BF2/External/gameswf/gameswf_tesselate.h | 1 | 1 | 1 | 0x10096410 | 0x10096410 | 0 |
| Code/BF2/External/gameswf/gameswf_text.cpp | 63 | 63 | 58 | 0x10072300 | 0x10089D50 | 1 |
| Code/BF2/External/gameswf/gameswf_timers.cpp | 7 | 7 | 6 | 0x10075E30 | 0x1007E210 | 0 |
| Code/BF2/External/gameswf/gameswf_types.cpp | 39 | 39 | 36 | 0x1009D800 | 0x1009E7B0 | 0 |
| Code/BF2/External/gameswf/gameswf_types.h | 2 | 2 | 2 | 0x1006EBD0 | 0x10084D40 | 0 |
| Code/BF2/External/gameswf/gameswf_xml.cpp | 21 | 21 | 20 | 0x1008B200 | 0x100A93E0 | 0 |

## DICE 新增函数簇

下表只统计经审查的 new 条目。夹在其中的辅助函数和 unchanged、changed 函数不沿用簇的分类。两端地址分别取第一行和最后一行的起始地址。

| 首地址 | 末地址 | 文件 | 新增行数 |
|---|---|---|---:|
| 0x1006F820 | 0x1006F820 | Code/BF2/External/gameswf/gameswf_impl.cpp | 1 |
| 0x10077910 | 0x10077910 | Code/BF2/External/gameswf/gameswf_timers.cpp | 1 |
| 0x10080010 | 0x10080010 | Code/BF2/External/gameswf/gameswf_impl.cpp | 1 |
| 0x1009BB10 | 0x1009BB10 | Code/BF2/External/gameswf/gameswf_string.cpp | 1 |
| 0x100A2010 | 0x100A3020 | Code/BF2/External/gameswf/gameswf_button.cpp | 4 |
| 0x100A8530 | 0x100A8530 | Code/BF2/External/gameswf/gameswf_xml.cpp | 1 |
| 0x100A95A0 | 0x100A95A0 | Code/BF2/External/gameswf/gameswf_action.cpp | 1 |

## 变更原因统计

每个 changed 条目只统计一项观察到的主要原因，其他差异保留在 reason 字段。

| 原因 | B 区行数 |
|---|---:|
| extra-call | 23 |
| missing-call | 6 |
| literal | 4 |
| branch | 6 |
| signature | 8 |
| dice-member | 18 |

## 修订后的工作量估算（PROBE 第 5 节）

按探测报告中的速率和实测分类计算，(54 unchanged + 695 inline)/400 + (65 changed + 10 new)/150 = 2.37 个代理工作日。余下 1340 个 unknown 按每天 400 个和 120 个分别估算，函数部分需要 **5.7-13.5 个代理工作日**。再加上原估算中工具开发的 1-2 天和菜单验证的 2-3 天，合计 **8.7-18.5 个代理工作日**。其中未包括 E 区尚未覆盖的工作及单独引入第三方源码的工作。内联函数也占用时间。

按每个代理工作日 8 小时估算，unchanged/inline 每个函数 1.2 分钟，changed/new 每个 3.2 分钟，unknown 每个 1.2-4.0 分钟。函数工作的加权平均值为 1.3-3.0 分钟。以上速率仅用于规划，未实测还原耗时。大型虚拟机、文本和形状处理函数可能耗时更长。S2 须校准这些数值。现有分布不足以按 65/35 外推。

## 边界、来源与 S2

保留全部 2164 个 B 区清单键和 4 行 E 区条目。有导出记录时，size 取导出的函数体大小。csv_size 为清单中含填充的大小，ninstr 保留 PROBE 的指令数。0x10095609 是解释器跳转表数据，在清单中按 unknown 保留。s1-boundaries.csv 保留 48 个跳转桩的判定和 Ghidra 额外识别的 28 个起始地址，这些地址不计作额外的 B 区键。

边界审计共 104 行，源码树引用共 83 处。引用入口检查和函数身份判定分别进行。导出数据含 2142 个 B 区起始地址，E 区仅有 79 个。s1-inputs.json 记录当前输入可用性、反编译文本、规则和工具的指纹。S1 名称对齐本身不说明实现已还原。S2 使用经验证的 Ghidra 工程只读副本。相关证据、已完成的子集和验证局限见 s2-progress.md。

s2-scope.csv 包括 button 翻译单元（0x100A1BE0-0x100A3B70）、root/sprite/button 虚调用目标、鼠标、事件和动作辅助函数、它们在 B 区的直接被调函数以及解释器。共享继承目标只列一次，附上纳入范围的全部理由。身份未明的槽位和函数体明确保留。间接分发和回调的影响仍需审查指令。这份试点清单尚未证明覆盖全程序调用图的完整闭包。

原版 sprite 处理鼠标时先记录子项数量，再在迭代过程中重新读取显示列表存储区。S2 须检查回调引起的修改和退出对话框，禁止擅自加入空列表保护。尚未执行运行时路径。

## 复现步骤

```sh
python3 -I tools/tracks/swf_align.py
python3 -I tools/tracks/swf_ledger.py
python3 -I tools/tracks/test_swf_ledger.py
python3 -I tools/tracks/swf_ledger.py --require-coverage
```

同时完成命名和分类的条目不足 85% 时，可选的覆盖率检查会失败。单元测试仅验证工具约定，不能据此判定还原精度或游戏可玩性。未做 C++ 构建、游戏运行、安装、联网、提交或推送。正式代码中的未还原边界均保留。
