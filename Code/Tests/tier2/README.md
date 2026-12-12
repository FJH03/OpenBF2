<a id="vehicle-regression-harness"></a>

# 载具回归测试工具

这些测试观察器使用隔离的 x86 引擎目标文件清单，沿 `BF2::init -> BF2Engine::startGame -> GameServer` 路径加载原版地图，使用非合作的 `gpm_cq/64`。正式构建清单不包含这些观察器。

<a id="run"></a>

## 运行

在仓库根目录执行以下命令。

```powershell
$vehicleBuild = Join-Path $PWD 'Code/Build/obj_vehicle_regression'
$vehicleRuns = Join-Path $PWD 'Code/Build/vehicle_regression'
$env:BF2_BUILD_OUT = $vehicleBuild
cmd /c Code\Build\build.cmd
Remove-Item Env:BF2_BUILD_OUT
python Code/Tests/tier2/run.py --build-out $vehicleBuild --out $vehicleRuns
```

分开存放引擎构建结果和测试输出。引擎清单必须来自已完成的编译，使用前先排查编译失败。必须有原版游戏内容和 `dice_py.dll`。按安装位置指定 `--game-dir` 和 `--vcvars`。运行程序使用 Python 标准库。

可多次指定 `--case` 选择用例，例如 `--case lav_tow`。将 `aircraft.tsv` 和 `floating.tsv` 放在运行程序旁。这两个文件存放预期值，请勿当作生成的报告。

| 用例 | 覆盖范围 |
| --- | --- |
| `bodies` | 对象方法和属性 |
| `aircraft` | 原版属性、调节器、机轮边界和停放中的飞行器 |
| `floating` | 海平面、浮力、油门与转向 |
| `z8_float`, `uh60_float`, `mi17_float` | 模拟玩家进入载具、物理量为有限值、载具序列化 |
| `lav_tow` | 映射输入触发发射、物理量为有限值、弹体及载具序列化 |
| `parachute_water`, `parachute_land` | 离开载具、开伞、附着、摄像机输入和着陆 |
| `moving_exit` | 离开地面载具时的生命值保留 |
| `su34_exit`, `su34_copilot` | 离开载具时的动量及副驾驶开火 |
| `collision` | 伤害计算、接触抑制、穿透和载具接触 |
| `commander` | 补给品飞行、着陆、序列化及炮击 |
| `sidewinder`, `archer`, `friendly` | 跟踪敌方目标，排除友军 |

<a id="isolation-and-results"></a>

## 隔离与结果

清空 `BF2_*` 环境变量后，向每个子进程显式传入测试输入。生成的配置会禁用 AI 和外部服务，同时设置 `sv.maxPlayers 64` 和 `+maxPlayers 64` 以选择预期的地图层。

游戏与查询端点默认为 `127.0.0.1:16986` 和 `127.0.0.2:29886`。运行程序检查端口可用性，验证回环套接字，拒绝使用端口 16567。可用 `--port` 和 `--query-port` 指定其他空闲端口。用例必须完成关闭并立即重新绑定游戏端口才算通过。

`results.json` 记录退出状态、帧数、端口、输入和日志路径。只要选中的任一用例失败，运行程序就返回非零值。插桩只改独立的源码副本。若定位点缺失或不唯一，构建会失败。链接失败后不能复用旧的可执行文件。

运行程序使用诊断性的 `/FORCE` 链接。通过的用例只覆盖观察到的路径。模拟玩家和隔离的序列化检查无法验证原版客户端连接、客户端表现、重连、地图重载或有玩家在线时服务器长期运行的稳定性。
