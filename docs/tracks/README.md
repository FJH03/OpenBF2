<a id="work-tracks-after-the-ai-subproject-shared-rules"></a>

# AI 子项目结束后的工作分组与共同规则

仓库所有者于 2026-11-03 决定结束 AI 子项目。围绕原版 1.50 的剩余工作分组进行。
各组沿用 AI 子项目的组织方式，分别使用独立会话和工作树。主协调会话把各组通过检查的版本合入
`mac-metal`，并按需为所有者启动手动试玩会话。

| 工作组 | 会话名 | 分支 / 工作树 | 负责范围（只在这些路径编辑） | 启动次序 |
|---|---|---|---|---|
| rend 渲染器与 Apple 芯片 | `rend-track` | `rend-track` | `Code/BF2/RendDX9`、`RendMisc`、`Geom`、`GeomMisc`（同步 PR #60 后生效，2026-11-03 决定）、`Scene`、`Platform/Gfx`、Metal 桥接层、`tools/macos/nativefx`、`Code/Tests/macos_c_arm64`、`Code/StaticPlugins`（`__APPLE__` 退出时的反初始化，2026-11-04） | 立即启动，优先处理 |
| srv 服务器、网络与稳定性 | `srv-track` | `srv-track` | `Game/GameServer`、`IO`、`Platform` 中的网络、线程及进程代码、`Core/Thread*`、`Core/Mutex`、`Core/SystemInfo`、`Core/Timer`、`Core/PluginDll`、`Core/Module`、`Core/ModuleRegistry`（2026-11-03 决定） | 第二批 |
| game 游戏玩法和界面中未还原的边界 | `game-track` | `game-track` | `Game`（不含 GameServer、DemoRecorder、MatchMaking、Persistence）、`Menu`（不含 HudVoip）、`Physics`、`Sound`、`Animation`、`Core`（不含 srv 的文件）、`External/BFMeme`、`External/gameswf`（不含 VoIP 原生函数） | 第三批 |
| feat 录像、VoIP、PunkBuster | `feat-track` | `feat-track` | `Game/DemoRecorder`、`VoipServer`、`Menu/HudVoip`、Swiff 的 VoIP 原生函数、PunkBuster 接口 | 等待所有者决定（见该组 START） |
| online 排名、统计与 GameSpy | `online-track` | `online-track` | `Game/MatchMaking`、`Game/Persistence`、GameSpy SDK 衔接代码 | 最后 |
| swf 完整还原 SwiffPlayer 的 gameswf | `swf-track` | `swf-track` | `External/gameswf`（不含 `SwiffPlayer/` 原生函数和 VoIP 原生函数）、`External/base`（工作期间从 game 组接手，所有者于 2026-11-05 决定） | rend 报告达到 100% 后 |

所有者于 2026-11-05 暂时取消了逐字节一致的构建目标，将来可能重启。届时仍以仓库外保留的 AI 子项目构建匹配计划为范本。
行为必须精确一致的要求（第 3 条）继续有效。

<a id="rules-for-every-track"></a>

## 各组通用规则

1. **分支管理。** 在本组分支工作。代理使用 `<track>-<tag>` 子工作树和 `<track>/<tag>` 分支，
   由组会话合入本组分支。不得直接提交到 `main`、`mac-metal` 或 `mac/c-asan-heap`。
   **严禁推送**（所有者于 2026-11-02 要求，在明确许可前不得推送到 origin）。
2. **及时同步。** 主会话报告 `mac-metal` 的新分支头后，在下一位代理开始前将 `mac-metal` 合入本组分支。
   从旧版本分出的代理工作树曾让所有者再次遇到已修复的问题。
3. **忠实还原。** 尽可能贴近原版，只为处理器架构或平台差异做改动。在没有额外代价时保留原有翻译单元和函数结构，
   为日后可能重启的构建匹配工作留余地。平台代码用 `#if` 隔开，并标为 `[CHOSEN, not recovered]`。
   遵守 AGENTS.md 的证据规则。其他重建项目仅供参考，禁止复制其代码。不得提交从游戏中提取的内容。
4. **归属范围。** 只编辑上表中本组负责的路径。需要跨组修改时，请通知负责该路径的组会话，抄送主会话，并记入本组
   `HANDOFF.md`。多个组都要改的共享头文件由主会话决定。`Game/Common/GhostManager.cpp` 仍归 game 组，
   srv 组涉及其中 `io::NetworkManager` 弱符号成员的改动须通过 game-track（2026-11-03 决定）。
5. **清单与进度，确保工作可恢复。** 每组维护 `docs/tracks/<track>/ledger.csv`，负责的每个二进制函数占一行。
   列为 `image,address,size,symbol,file,status,commit`，状态取 `todo|done|stop|skip|chosen`。
   使用 `tools/tracks/` 下的脚本生成，范本为 `tools/ai-reconstruct/build_ledger.py`。进度日志和组内其他笔记一起放在仓库外（第 11 条），
   每次合并记录一行，写明日期、正在工作的代理和接下来的事项。恢复工作时先读本页、本组启动说明、进度日志和交接笔记，
   用 `git worktree list` 检查尚未合并的 `<track>-*` 工作树，再继续工作。
   [客户端审查清单](client/ledger.csv)记录客户端行为的审查结论，自动生成的[进度页](../progress.md)汇总全部五份函数清单。
6. **报告通过前须完成以下检查。**
   - 在本组工作树中运行 `cmake --build out/build/<track> --target bf2_client bf2 bf2_aidll bf2_vtable_audit`。
     按集成构建方式配置，包括 `-DBF2_FX_NATIVE_DEPS=<nativefx build>`（见 `docs/building.md`）和
     `-DCMAKE_EXPORT_COMPILE_COMMANDS=ON`。**必须**指定 `-DCMAKE_OSX_ARCHITECTURES=x86_64`。
     2026-11-04 观察到，缺少渲染器时客户端在登录阶段的 `HudInformationAdapter::setMapStatic` 中崩溃（this=0）。
     虚表审计必须保持零失败。新构建目录可选用 ccache（`-DCMAKE_C_COMPILER_LAUNCHER=ccache
     -DCMAKE_CXX_COMPILER_LAUNCHER=ccache`）。在现有目录中启用会触发一次重建。缓存目标文件的调试信息和
     `__FILE__` 中可能含其他工作树的路径，因此不能凭日志路径判断构建来自哪个工作树。不得通过 brew 安装或升级软件，
     2026-11-03 曾因此损坏 cmake。
   - 冒烟测试运行 `python3 tools/macos/loopback/loopback.py --build <track> --ai --bots 16 --ai-spawn-only
     --input-script play-combat --client-seconds 200`。客户端须运行至超时，且没有新增 `[FRONTIER]`。
   - 录像测试运行 `python3 tools/macos/loopback/demo_cycle.py --build-dir out/build/<track>`。
     服务端带 8 个 Bot 录制 60 秒，再由客户端回放，必须输出 `demo_cycle: PASS`。
   - 运行本组 START 规定的专项测试。
7. **运行方式。** 只通过 `tools/macos/loopback/` 运行，使用离线沙箱和端口 16890/29911，严禁使用 16567。
   全机锁让各次运行串行执行，排队属正常现象。游戏安装目录只读。脚本运行结果以日志为准。
   **复杂机制由所有者手动测试**，包括载具、飞行、救人、占点、聊天及菜单。准备好会话和简短的编号检查表，
   请主会话启动，也可以在本组会话中直接联系所有者。
8. **共享工具串行使用（所有者于 2026-11-03 决定）。** 所有组共用 rea MCP/Ghidra 会话和 `tools/tracks/`。
   同一时间只能有一个组改动共享工具或运行 Ghidra 分析。需要其他组的工具或导出结果时，等该组将其提交到 mac-metal 后再导入已提交版本。
9. **资源限额。** 各组共用账号额度。除主会话外，最多同时运行 2 个组会话，每组同时最多运行 1 位代理。日志要筛选，禁止整份输出。
10. **合并后清理（所有者于 2026-11-04 决定）。** 2026-11-04 06:06，约 20 个已完成工作的代理工作树各占用约 1.5 GB
    构建目录，导致磁盘耗尽，所有会话均报 ENOSPC。本组分支合入代理分支后立即按顺序处理。
    先用 `git merge-base --is-ancestor <branch> HEAD` 核实分支已合并，并确认工作树中 `out/` 以外没有未提交的改动。
    接着把笔记引用的运行目录中的材料复制到本组工作树的 `out/evidence-runs/`，包括 client.log、client.result、
    client.command.txt、几张关键的呈现画面 PNG 和所有相关打包产物。最后运行 `git worktree remove --force <track>-<tag>`，
    保留分支。每批代理启动前用 `df -h ~` 检查，至少保留约 20 GB 空间，不得让已完成的代理工作树堆积。
    占用磁盘的主要是构建目录和工作树。回环测试运行目录大多是 APFS 克隆，清理后释放的空间很少。
    只移除本组已合并且没有未提交改动的工作树。
11. **分项笔记放在仓库外（所有者于 2026-11-14 决定）。** 分项报告、进度日志、交接笔记、代理任务提示和进度文件、
    审计表及运行日志都属于工作材料，放在仓库外，禁止放入 `docs/`。`docs/` 只保留 `docs/README.md` 所列指南，
    以及已提交工具和测试读写的数据表。开发者以后需要的内容写到相应代码旁的注释中，随附原版证据，或写进上述指南。
    禁止从代码中引用笔记。报告前用 `git status` 确认 `docs/` 下没有新增文件。

<a id="communication-same-as-the-ai-subproject"></a>

## 沟通方式（与 AI 子项目相同）

- **即时沟通**直接发消息给对应的会话名，可以是主会话，也可以是表中各组的会话。
- **长期记录**写入本组交接笔记。笔记分为“主会话或其他组的请求”（Requests from main / other tracks，由发送方按 R1、R2 等编号追加）
  和“向主会话的报告”（Reports to main，记录本组可合并的版本和发现）两部分。笔记按第 11 条随其他组内笔记放在仓库外，永不提交。
- **请求主会话合并**时发消息说明本组分支、提交哈希、改动内容和检查结果，包括构建、审计、冒烟测试、本组专项测试及运行目录。
  主会话经 `mac/c-asan-heap` 合并，重新执行构建、审计和冒烟测试，再快进本地 `mac-metal` 并回复新的分支头。
- **暂缓合并。** 如果已报告通过的版本出现回归，立即向主会话发出“hold <hash>”，与 AI 会话处理 e2 的做法相同。
