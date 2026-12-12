<a id="tests-and-fixtures"></a>

# 测试与夹具

先看[开发指南](../../docs/development.md)中的验证命令。`syntaxcheck.cmd` 检查引擎翻译单元，CMake 目标 `bf2_run_checks` 和 `bf2_editor_run_checks` 构建并运行专项测试套件。各 `.cmd` 文件构建对应的组件夹具。`aidll/` 验证 AI 映像，`tier2/` 和 `tier3/` 涵盖内容加载与载具行为。

夹具可提供带类型的观察器或正式翻译单元的隔离副本。这些仅用于测试，不能替代正式实现。报告实际覆盖的路径，把生成物保存在独立的构建目录中。运行时检查必须显式指定 16567 以外的端口。

部分检查需要另行提供原版内容或已构建的目标文件。

- 将 `BF2_EDITOR_KARKAND_DIR` 设为已解压的原版 `Strike_at_Karkand` 关卡目录，启用编辑器可选的地形和细节贴图检查。
- 飞行器回归测试优先使用 `tier2/run.py`。旧版 `aircraft_runtime.cmd` 观察器需要 `BF2_BUILD_OUT` 和 `BF2_AIRCRAFT_FIXTURE_DIR`。后者应包含已插桩的 `bootmain.cpp` 及 `stock_expectations.tsv`，输出也写入此夹具目录。
- `effect_stock_d3d_runtime.cmd` 要求 `BF2_EFFECT_FIXTURE_DIR` 内含匹配该夹具的 `native_obj` 构建结果及 `stock_PortedMenuShader.fx`。结果写入该目录的 `d3d_runtime` 子目录。

游戏内容和原版二进制文件应放在源码树之外。缺少可选内容时，相应检查会报告跳过。必需的外部输入缺失时，脚本将失败。

其他组件夹具还有以下输入要求。

- `collision_teardown_runtime.cmd` 需要指向已完成的专用服务器构建的 `BF2_BUILD_OUT`，以及指向原版 `flagpole.collisionmesh` 的绝对路径 `BF2_COLLISION_MESH`。结果写入 `BF2_BUILD_OUT/collision_teardown_runtime`。
- `hud_atlas_snapshot_runtime.cmd` 要求 `BF2_HUD_ATLAS_FIXTURE_DIR` 的 `native_obj/` 中包含与夹具匹配的原生渲染器构建产物（49 个翻译单元）。这组文件必须包含 `49_QuadDrawer.obj`、`15_TextureManager.obj` 和 `binkw32.lib`。D3DX 链接自 `Code\Build\dxsdk.cmd` 找到的 2005 年 4 月版 DirectX SDK。夹具在链接时提供自己的 TextureManager 实现。结果写入该夹具目录下的 `atlas_snapshot_runtime/`。

并发运行时，夹具和输出均使用各自独立的目录。两个脚本遇到必需输入缺失时都会报告并在编译前退出。
