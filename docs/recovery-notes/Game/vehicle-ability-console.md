<a id="vehicle-kit-ability-activation"></a>

# 启用载具内的兵种能力

`Player::updateAbility` 实现乘坐载具时可用的医疗兵、支援兵和工兵能力。
首先要求所占用控制对象的 `getAutoUseAbility()` 为真。第一次半径扫描收集附近已有人占用的座位，
并将这些玩家的默认士兵对象追加到能力目标列表。这样，即使友军士兵挂在载具上，
被普通的仅搜索根对象的查询排除，医疗兵分支仍能治疗他们。

对应字段 `PlayerControlObjectTemplate::m_autoUseAbility` 默认为假。重建代码中已有字段、构造函数、序列化器、运行时读取方法及能力循环，
却缺少控制台属性 `ObjectTemplate.autoUseAbility`，导致载具脚本无法启用此行为。
扫描本地原版 `Objects_server.zip` 发现 86 条将该属性设为 1 的命令，其中 85 条位于 `Vehicles`/`Weapons` 之下，1 条位于 `freecontent` 之下。
医疗兵装备的载具作用半径、强度及材质命令已经注册。

扫描使用 `mods/bf2/Objects_server.zip`，SHA-256 为 `8b515b84732b97756e8e429991e5ca427c6351df469f2642199b52258d56f3b8`。
例如，`Vehicles/Land/USJEP_HMMWV/USJEP_HMMWV.tweak` 为 `usjep_hmmwv`、`USJEP_HMMWV_CupolaBase`、`USJEP_HMMWV_Codriver` 和 `USJEP_HMMWV_Rear_Passenger` 启用了该属性。
Vodnik 和 Nanjing 的座位也选择启用。

`ModuleWorldObjTemplGame.cpp` 中的修正通过已有友元 `GameTemplateConsoleAccess` 恢复该属性。
不带参数时返回整数 0 或 1，传入一个整数参数时保存 `value != 0` 的结果。
仅在活动模板实现 `CID_PlayerControlObjectTemplate` 时可用，无取值范围限制。
此改动使用已有字段，未改变公开方法、布局、数据包或资源格式。

<a id="original-evidence"></a>

## 原始证据

在 IDA 中以只读方式打开以下 BF2 1.50 原版专用服务器映像，检查绑定注册、执行器指令及能力路径。

- ELF32 `ia-32`，MD5 为 `aa94014ed5d4308fb86655f5c890b59f`。
- PE32 `bf2_w32ded.exe`，MD5 为 `3ca127b1be4275196af93347714707f9`。

| 契约 | ELF32 | PE32 |
| --- | --- | --- |
| 属性标识 | `autoUseAbility` 字符串 `88FD6D6`，注册 `858F805`，`ConsoleClass1083` 表 `8906688` | 构造函数 `4B8400`，实例 `85A440`，初始化器 `75FCD0` |
| 参数及返回值均为整数，参数个数 0–1 | 注册 `858F857–858F8AF`，解析器 `863C9D0` | 构造函数 `4B8400`，解析器 `4B84F0` |
| 活动 PCO 模板检查 | `863C8C0` | `4C67C0` |
| 写入时将非零值归一化，读取时将存储的字节作为 int 返回 | 执行器 `863CB40`，在 `863CB80` 写入模板 `+2EA`，在 `863CBA4` 读取 | 执行器 `4B8550`，在 `4B85A1` 写入模板 `+3E6` |
| 载具能力处理 | `Player::updateAbility` `80EA840` | `4794E0`，自动使用为假时的判断位于 `479565–47956D` |

PE 的占用者扫描调用 `getOccupingPlayer`（`479728`），随后调用 `getDefaultVehicle`（`479733`），
在 `4797C7` 处将士兵实体追加到第二次扫描。医疗兵装备 5 选取同队士兵，在 `479B44` 处执行治疗，
将强度分摊给符合条件的目标。ELF 包含相同的两次扫描和占用者插入操作。
这些行为已有实现，只因配置绑定缺失而无法启用。

存储字段虽为布尔类型，控制台仍特意使用 `int`，原版接受 2、-1 等输入并将其视为启用。
布尔解析器无法保留此契约。

<a id="scope-and-validation"></a>

## 范围与验证

手持医疗包和地面医疗包的效果走不同路径。手持医疗包的半径查询（`825AB30` / `5A51E0`）
用仅限根对象的标志 `01000400`，只对降落伞作特殊处理。
地面医疗包补给（`82916D0` / `5B8290`）选用候选对象父链中的第一个装甲组件。
已检查的实现与原版相符。此次只恢复载具内的兵种能力，没有把手持或地面的医疗包扩展为治疗所有载具乘员的新策略。

受改动的编译单元在 `DEDICATED=1` 和 `DEDICATED=0` 下均通过 MSVC x86 真实头文件语法检查，
使用 C++14、宽松模式并强制包含 `Core/BuildConfig.h`。

Linux x86-64 专用服务器引擎重新构建并严格链接成功，`dice_py_check_run` 目标通过。
专项夹具 `Code/Tests/auto_use_ability_runtime.py` 将实际专用服务器引擎目标文件与入口目标文件的独立副本链接，
副本中的 `main` 符号已重命名。它运行自己的测试入口，无需启动服务器或替换正式方法。
使用真实控制台注册、整数解析器、模板工厂和运行时读取方法，全部 28 项检查通过。
覆盖默认值、0/1/2/-1 归一化、读取结果、活动模板限制和拒绝过多参数。
只换入保存的修复前模块目标文件就会在缺少注册项的检查中失败。

在 Linux 上通过 Ninja 完成专用服务器严格构建后，可从仓库执行以下命令运行专项夹具，
输出目录须位于构建目录之外。

```sh
engine_build="$HOME/bf2-linux-build"
fixture_out="$HOME/bf2-auto-use-ability-test"
mkdir -p "$fixture_out"
ninja -C "$engine_build" -t commands bf2 | tail -n 1 > "$fixture_out/link-command.txt"
python3 Code/Tests/auto_use_ability_runtime.py \
    --engine-build "$engine_build" --output "$fixture_out/after" \
    --link-command "$fixture_out/link-command.txt"
```

构建必须导出 `compile_commands.json`。要重复失败对照，先保留修复前的模块目标文件，
再重新构建修复版本。用 `--module-object` 传入保留的文件路径，并使用单独的夹具输出目录。

另一次正式路径运行到达 `BF2::init -> BF2Engine::startGame -> GameServer::startServer/loadPath`，
使用复制的原版内容、`strike_at_karkand gpm_cq 32`，禁用 AI、互联网、PunkBuster、VOIP 和自动录制，
环回游戏端口为 17693，查询端口为 30693。调试器观察到属性设置函数执行 86 次，
每次都根据输入 1 写入真值，包括 HMMWV 和 Vodnik 座位。
地图在 6.7 秒时加载到 100%，随后运行 15.2 秒，再通过控制台正常退出。
进程在 22.45 秒时成功退出，两个测试端口均通过立即重新绑定 UDP/TCP 的检查。
这验证了原版内容读取和空服生命周期，尚未验证玩家加入后的会话。

本地回归日志和正式运行证据保留在 `out/vehicle-ability-console-20261003/fixture` 和 `out/vehicle-ability-console-20261003/runtime` 下。
Linux 构建位于 `bf2-linux-bundle-nullcall/build`，控制台测试输出为 `bf2-auto-use-ability-fixture-20261003/{before,after}`，使用复制内容的运行目录为 `bf2-vehicle-ability-runtime-20261003`。

修复前的模块源码保存在本地 `out/vehicle-ability-console-20261003/ModuleWorldObjTemplGame.before.cpp`，SHA-256 为 `f234f7a79e72d836a074c058d7acfd02d3157c4124bafb01eaaaa2acfc9755a6`。

改动的文件包括 `ModuleWorldObjTemplGame.cpp`、控制台夹具的 `.cpp`/`.py` 文件（位于 `Code/Tests`）及本证据记录。
此次修正未新增或移除任何未实现边界。

现有半径查询实现和玩家调度已生效。将这些查询描述为空桩的旧注释已经过时。
本次未移除无关边界标记，也未改动地面补给箱自身的层级限制。
仍须在玩家已加入的会话中验证治疗行为，才能确认端到端游戏效果。
