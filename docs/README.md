<a id="engine-documentation"></a>

# 引擎文档

先阅读[入门指南](getting-started.md)，再阅读[引擎架构](architecture.md)和[开发指南](development.md)。这些指南涵盖构建方法、引擎结构、贡献流程和验证要求。

<a id="guides"></a>

## 指南

| 主题 | 指南 |
| --- | --- |
| 首次构建和运行环境配置 | [入门指南](getting-started.md) |
| 工具链、构建目标和构建检查 | [构建指南](building.md) |
| 引擎各二进制模块、源码布局和生命周期 | [引擎架构](architecture.md) |
| 还原工作的前提条件、贡献规则和验证 | [开发指南](development.md) |
| 函数清单和客户端审查覆盖情况 | [重建进度](progress.md) |
| 载具炮管限位、离线主机练习和驾驶舱缩放的模组选项 | [模组配置指南](mod-features.md) |
| 按国家和军种分类的 MPR 装备接入情况 | [MPR 资产进度](mpr-asset-progress.md) |
| 在 Windows x64 上挂载 Project Reality 1.9 原版资产 | [PR 1.9 Win64 试挂](pr-win64-trial.md) |
| 原版错误行为的修复及新增修复的规则 | [原版修复说明](retail-fixes.md) |
| 编辑器控制台命令和脚本撤销操作 | [编辑器控制台指南](editor-console.md) |
| macOS 移植进度、规则及客户端和 Metal 尚未实现的部分 | [macOS 移植](macos-port.md) |
| 不依赖注册表的 CD 密钥配置、`Registry.con` 和 Windows `Registry.dat` 的兼容性约定 | [客户端注册信息文件](registry-file.md) |

<a id="macos-port"></a>

## macOS 移植

| 主题 | 文档 |
| --- | --- |
| 目录、写入的文件、`Registry.con` 和安装程序依赖的启动约定 | [macOS 写入路径](macos-write-paths.md) |
| Cocoa 宿主与输入设计、按键映射 | [S2.4 Cocoa 宿主与输入](macos-s2-4.md) |
| 本机回环测试框架、输入脚本、测试场景和单人模式运行 | [脚本化输入与回环测试框架](macos-c-input-script.md) |
| arm64 客户端应用包及负责人检查清单 | [arm64 客户端](macos-c-arm64-client.md) |
| 登录界面的 PREFIX 行及已保存档案的预选行为 | [档案前缀](macos-profile-prefix.md) |
| 按原始虚表槽位分派调用的规则和检查 | [原始虚表槽位](macos-c-raw-slots.md) |
| 特效请求语法、预构建及覆盖情况 | [特效变体组合](macos-c-fx-permutations.md) |
| AI 行为与行动计划的还原方案 | [AI 行为还原计划](macos-ai-behaviour-plan.md) |
| 由 `tools/macos/d3d9_inventory.py` 生成的 D3D9/D3DX 源码清单及审查结果 | [源码清单](macos-d3d9-inventory.md)、[审查记录](macos-r0-d3d9-inventory.md) |
| 对局录像的录制、回放及相关检查 | [对局录像](tracks/game/demo.md) |
| 游戏中未实现部分的补全记录 | [实现进度台账](tracks/game/frontier-closure.md) |
| 在原版中探测影片剪辑对象的原型 | [原型探测](tracks/game/swf-proto-retail-probe.md) |
| 将 `RendDX9_r.dll` 作为还原依据 | [rdebug 分析结果](tracks/rend/rdebug-findings.md) |
| 智能体各工作方向的规则 | [工作分工](tracks/README.md) |

macOS 和 Windows x64 的 Bink 视频说明与解码器放在一起，见 [`Code/BF2/External/ffmpeg-bink/README.md`](../Code/BF2/External/ffmpeg-bink/README.md)。

<a id="data-tables-read-by-tools"></a>

## 工具读取的数据表

以下文件是仓库内工具和测试的输入或默认输出。请仅使用相应工具修改这些文件。

- `ai-reconstruct/ledger.csv` 由 `Code/Tests/test_ai_static_init.py` 及 `tools/ai-reconstruct`、`tools/tracks/dbg` 下的脚本读取。相关文件还有 `ai-reconstruct/ledger-summary.md` 和 `ai-reconstruct/console-bindings.json`。对应工具为 `tools/ai-reconstruct/build_ledger.py` 和 `gen_console_bindings.py`。
- `tracks/rend/` 下的 `ledger.csv`、`ledger-summary.md`、`rdebug-map.csv`、`attribution.csv` 和 `attribution.md` 对应 `tools/tracks/rend_ledger.py`、`tools/tracks/attrib/` 和 `tools/tracks/pe_evidence.py`。
- `tracks/srv/ledger.csv` 和 `ledger-summary.md` 对应 `tools/tracks/srv_ledger.py`。`tracks/dbg/aidll_r_functions.csv` 对应 `tools/tracks/dbg/anchor_table.py`。
- `tracks/swf/` 下的 `ledger.csv`、`ledger-summary.md`、`swiffplayer-gameswf-functions.csv`、`s1-*.csv`、`s1-inputs.json`、`s2-scope.csv` 等表格及 `*-ledger-overrides.csv` 文件，对应 `tools/tracks/swf_align.py` 和 `tools/tracks/swf_ledger.py`。
- `tracks/client/ledger.csv` 和 `tracks/client/ledger-summary.md` 对应 `tools/tracks/client_ledger.py`。`tracks/markers.csv` 和 `progress.md` 由 `tools/tracks/progress.py` 生成，由 `tools/tracks/test_progress.py` 检查。进度工具会读取全部五份台账和渲染器的归属记录。

仓库工作规则以 [AGENTS.md](../AGENTS.md) 为准。第三方文档与相应依赖一起放在 `Code/BF2/External/` 下。验证命令见开发指南，测试框架位于 `Code/Tests/` 和 `Code/Build/`。编译通过、链接成功和运行时到达特定阶段分别代表不同的结果。下结论前，请先核实测试实际执行了哪些路径。

<a id="where-to-put-new-information"></a>

## 新增内容放在哪里

不要把分阶段的工作笔记放入仓库。阶段报告、调查报告、进度日志、交接笔记、智能体任务提示词、审计表和运行日志都属于工作材料。开发者以后还会用到的信息，应整理进相应指南，或连同原版证据写入相关代码旁的注释。禁止在代码中引用工作笔记。

这些指南用于长期说明如何构建引擎、查阅源码和修改引擎。函数和类的注释应聚焦于所有权、调用顺序、ABI 约束、不直观的行为及尚未解决的问题。公开文档必须直接说明约定或限制。临时实现边界的源码标记旁，应写明将其移除所需的实现和测试条件。指南应重点解释引擎如何工作，以及如何安全修改引擎。
