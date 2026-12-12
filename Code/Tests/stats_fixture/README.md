<a id="local-stats-fixture"></a>

# 本地统计测试夹具

该测试服务向重建客户端的 BFHQ 页面提供指定的统计数据。它监听 `127.0.0.1`，不写文件，也不发起外部请求。

<a id="run"></a>

## 运行

在仓库根目录执行下列命令。

```powershell
python Code/Tests/stats_fixture/bf2_stats_fixture.py --score 20 --weapon 0 --kills 5 --deaths 6
```

`--help` 列出全部选项。`--selftest` 打印玩家、奖项和排行榜的示例响应后退出。武器 0 对应突击步枪，兵种 1 为突击兵，地图 0 为 Kubra Dam。

在 macOS 上，使用 `"*"` 项为 `test.openbf2` 的服务提供方配置文件（`+onlineProviderConfig`，见[在线服务](../../../docs/building.md#online-services)）和仅供测试的名称重定向库（`Code/Tests/name_redirect/README.md`）启动本地构建的客户端。

```sh
printf '{"schema": 1, "provider": "Local test", "services": {"*": "test.openbf2"}}\n' > "$PWD/test-provider.json"
OPENBF2_TEST_REDIRECT_DOMAIN=test.openbf2 \
OPENBF2_TEST_REDIRECT_HTTP_PORT=18123 \
DYLD_INSERT_LIBRARIES=out/build/<tag>/test_tools/libbf2_test_name_redirect.dylib \
out/build/<tag>/bin_macos/bf2_client +onlineProviderConfig "$PWD/test-provider.json" +noSound 1
```

统计服务主机 `BF2Web.gamespy.com` 将解析为 `BF2Web.test.openbf2`，再解析到 `127.0.0.1`，端口 80 的请求转到夹具。登录、浏览服务器和加入服务器各有自己的 `*.test.openbf2` 名称，夹具不提供这些服务。请按客户端正常流程登录。玩家统计数据会缓存一小时，修改夹具数值后请重启客户端。

`bf2_swiff_leaderboard_check`（CMake，macOS）在端口 18124 启动此夹具，用它检查菜单宿主的排行榜缓存和奖项缓存。

<a id="responses"></a>

## 响应

| 端点 | 夹具数据 |
| --- | --- |
| `getplayerinfo.aspx` | 客户端使用的三种玩家统计查询 |
| `getawardsinfo.aspx?pid=N` | 使用原版目录 ID 的九个示例奖项，传入 `--no-awards` 时返回空列表 |
| `getleaderboard.aspx` | 全局分页及指定玩家所在行，涵盖得分、团队、兵种、载具和武器榜 |
| `getunlocksinfo.aspx?pid=N` | 引擎的 14 个解锁项 ID。前 `--unlocks-available` 个可选（`n`），`--selected-unlock` 指定的 ID 初始为已选（`s`），其余不可用 |
| `selectunlock.aspx?pid=N&id=I` (POST) | 在当前进程中将该解锁项标为已选并记录表单正文 |
| `getbackendinfo.aspx` | `H ver now`，传入 `--ranked` 时为 `H ver rnk now`，后跟每个解锁项的虚构名称和描述 |
| `getrankinfo.aspx?pid=N` | `rank chng decr` 分别对应 `--rank`、`--promoted`、`--demoted` |
| `ranknotification.aspx?pid=N` | 清除当前进程中的晋升或降级状态 |
| `searchforplayers.aspx` | 夹具玩家和生成的排行榜玩家。`where=x` 精确匹配，`where=a` 部分匹配 |
| `VerifyPlayer.aspx` | 采用服务器验证解析器可读取的布局，使用 `--verify-result` |
| `createplayer.aspx` (POST) | 记录表单正文并返回 `OK` |
| 其他端点 | `E 404` |

排行榜默认有 57 名玩家，夹具玩家排第 42，玩家 ID 为 1。分别用 `--lb-size`、`--lb-position` 和 `--lb-pid` 修改。测试客户端高亮行时，将 `--lb-pid` 设为客户端的档案 ID。

<a id="format-constraints"></a>

## 格式约束

玩家信息响应依次包含 `O`、成对的 `H asof`/`D <time>`、表头、数据行和结尾的 `$ n $`。收藏查询按位置读取列，必须保持顺序。不可用的键直接省略，避免输出空的制表符分隔字段，客户端分词器会合并这些空字段。

奖项使用 `award level when first` 列。排行榜在列名和数据行之前包含 `H size asof`/`D <size> <asof>`。夹具发送 `deathsby`，而客户端按 `detahsby` 读取载具和武器的这一列，因此显示值始终为零。

解锁项响应在两个计数之前放置解锁解析器会跳过的 13 个词元（`H pid nick asof`、对应数据行、`H enlisted officer`、`D`）。军衔响应的表格紧跟 `O`。VerifyPlayer 的布局未经原版抓包确认，按解析器读取的词元位置放置档案 ID、已验证的昵称和结果。

这些响应仅为测试数据，无法验证排名服务器的统计处理流程。
