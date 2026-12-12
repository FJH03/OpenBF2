<a id="test-only-host-name-redirect-macos"></a>

# 仅用于测试的主机名重定向（macOS）

`name_redirect.c` 是测试工具，不属于任何游戏映像或发布包，严禁随产品分发。它让本地构建的 `bf2` 或 `bf2_client` 通过在线服务主机名访问本地测试服务，无需改动 `/etc/hosts` 或 DNS。

游戏使用原版在线主机名 `<service>.gamespy.com`。若服务提供方配置文件（`+onlineProviderConfig <file>`，见[在线服务](../../../docs/building.md#online-services)）的 `"*"` 项指定了一个域名，则每个主机名都会解析为 `<service>.<domain>`。例如 `BF2Web.<domain>`、`gpcm.<domain>`、`gpsp.<domain>` 和 `battlefield2.master.<domain>`。该库替换加载它的进程中的 `getaddrinfo`、`gethostbyname` 和 `connect`。

| 变量 | 作用 |
| --- | --- |
| `OPENBF2_TEST_REDIRECT_DOMAIN` | 该域名和所有以 `.<domain>` 结尾的名称都解析到 `127.0.0.1`。其余名称照常使用系统解析器。未设置时该库不执行任何操作。 |
| `OPENBF2_TEST_REDIRECT_HTTP_PORT` | 可选。将到 `127.0.0.1:80` 的 TCP 连接改到这里指定的回环端口。统计服务的 Web 请求使用端口 80，普通权限进程无法监听 `127.0.0.1:80`。 |
| `OPENBF2_TEST_REDIRECT_LOG` | 设为 `1` 时，每次重定向名称或连接都会向 stderr 写一行日志。 |

请使用不存在的域名，如 `test.openbf2`，以免未加载此库的进程误连真实主机。

<a id="build"></a>

## 构建

```sh
cmake --build out/build/<tag> --target bf2_test_name_redirect
```

库写入 `out/build/<tag>/test_tools/libbf2_test_name_redirect.dylib`，位于 `bin_macos` 之外。默认构建不包含该目标。

<a id="run"></a>

## 运行

为测试域名写一个服务提供方配置文件，再用它启动游戏。

```sh
printf '{"schema": 1, "provider": "Local test", "services": {"*": "test.openbf2"}}\n' > "$PWD/test-provider.json"
OPENBF2_TEST_REDIRECT_DOMAIN=test.openbf2 \
OPENBF2_TEST_REDIRECT_HTTP_PORT=18080 \
DYLD_INSERT_LIBRARIES=out/build/<tag>/test_tools/libbf2_test_name_redirect.dylib \
out/build/<tag>/bin_macos/bf2_client +onlineProviderConfig "$PWD/test-provider.json" +noSound 1
```

`DYLD_INSERT_LIBRARIES` 只对未启用强化运行时的二进制文件有效，本地构建符合条件。已签名的发布版本会忽略它。

<a id="under-sandbox-exec"></a>

### 在 `sandbox-exec` 下运行

`/usr/bin/sandbox-exec` 是受保护的系统程序，系统启动它时会移除 `DYLD_*` 变量，因此它启动的游戏进程看不到这些变量。应在 `sandbox-exec` 之后通过 `/usr/bin/env` 设置。

```sh
/usr/bin/sandbox-exec -f profile.sb /usr/bin/env \
    DYLD_INSERT_LIBRARIES=$PWD/out/build/<tag>/test_tools/libbf2_test_name_redirect.dylib \
    OPENBF2_TEST_REDIRECT_DOMAIN=test.openbf2 \
    out/build/<tag>/bin_macos/bf2_client +onlineProviderConfig "$PWD/test-provider.json"
```

回环测试工具（`tools/macos/loopback/loopback.py`）通过 `--name-redirect <domain>` 实现上述操作。该选项不执行构建，请先构建 `bf2_test_name_redirect`。它还会向运行目录写入配置文件 `online-provider.json`（`"*"` 的值为该域名），并在两条命令行中加入 `+onlineProviderConfig <that file>`。相应沙箱配置允许读取该文件，仅通过回环地址访问 GameSpy 服务端口和 `--name-redirect-http-port` 指定的 HTTP 端口。

无界面检查 `bf2_persistence_stats_check` 和 `bf2_swiff_leaderboard_check` 会在自身进程内替换解析器，不需要此库。
