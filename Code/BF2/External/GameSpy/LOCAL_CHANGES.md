<a id="gamespy-sdk-local-changes"></a>

# GameSpy SDK 本地改动

本源码树使用 2007 年 12 月的 GameSpy SDK。qr2 的[变更日志](qr2/changelog.txt)标明其版本为 3.04.00。请保留上游声明，并让源码中的集成改动易于识别。

| 文件和函数 | 本地改动 | 原因 |
| --- | --- | --- |
| `Voice2/gvOSXAudio.c` 的 `gviHardwareStartDevice` | `[CHOSEN, not recovered]` 播放启动失败时，先释放设备互斥锁，再停止采集。 | 停止方法会获取同一把不可递归的互斥锁。回滚时必须在未持锁的情况下进入，确保启动返回 false 之前已停止采集、移除对应的 IO 回调并清除采集标志。 |
| `Voice2/gvOSXAudio.c` 的 `gviHardwareCaptureIOProc`, `gviHardwarePlaybackIOProc` | `[CHOSEN, not recovered]` 两个 IO 回调均尝试以非阻塞方式获取设备互斥锁。遇到争用时，丢弃当前采集片段或将全部播放输出缓冲区静音。转换器失败时也释放播放锁。 | CoreAudio 在 HAL IO 上下文中运行 IO 回调。若阻塞等待设备互斥锁，就会与持有这把锁并等待该上下文的 `AudioDeviceStart` 死锁。 |
| `Voice2/gvOSXAudio.c` 的 `gviHardwareListDevices` | `[CHOSEN, not recovered]` 以 HAL 数组长度限制设备 ID 索引，以调用者提供的容量限制输出数量。 | 上游循环将两个上限用反了。跳过设备或遇到不可用设备时可能越界读取 HAL 数组，也可能在找到默认输入前就结束枚举。 |
| `serverbrowsing/sb_serverbrowsing.c` 的 `ServerBrowserAuxUpdateIP` | 在启动并追加新服务器前检查是否已有相同服务器地址。 | 避免在同步等待前将刚加入的服务器误判为与自身重复而拒绝。 |
| `qr2/qr2.c` 的 `qr2_init_socketA` | 将 `denyresp2_ip_callback` 与其他回调一起初始化为 `NULL`。 | 已启用的查询解析钩子不能调用未初始化的函数指针。 |
| `common/gsPlatformSocket.h` 的 `_MACOSX` 套接字调用宏 | 仅对 C 翻译单元应用 `socklen_t` 类型转换宏。 | `connect(s,a,al)` 一类宏会改写包含该 SDK 的引擎源码中同名的 C++ 成员函数。引擎传入的本就是 `socklen_t`。仅影响 macOS 移植。 |
| `common/gsAvailable.c` 的 `GSIStartAvailableCheckA`, `GSIAvailableCheckThink` | `[CHOSEN, not recovered]` 一次检查若在未得到响应的情况下结束（主机名解析失败或两次尝试均超时），同一进程中的后续检查立即以相同结果 `GSIACAvailable` 结束。 | 游戏每次使用服务前都会重新检查，包括客户端启动时的八个服务器列表、每次登录和每次服务器启动。主机名能解析但主机无响应时，每次检查要等两次，每次 2 秒，客户端启动时共耗时 32 秒。 |
| `gp/gpiConnect.c` 的 `gpiStartConnect`、`gp/gpiSearch.c` 的 `gpiStartProfileSearch` | `[CHOSEN, not recovered]` 将两条主机查找错误信息中的 “mananger” 改为 “manager”。 | `ProfileManager::reportError` 会将 Battlefield 2 原版所用 SDK 版本的文本（“Could not resolve connection manager host name.”、“Could not resolve search manager host name.”）映射到本地化的连接失败消息。 |
| `serverbrowsing/sb_serverlist.c` 的 `ServerListConnect` | `[CHOSEN, not recovered]` 连接主服务器列表时使用非阻塞模式并限时 5 秒（`SB_CONNECT_TIMEOUT`），随后恢复原来的阻塞模式。超时返回 `sbe_connecterror`。 | 若域名解析到一个始终不响应的地址，SDK 的阻塞式 `connect` 会等到操作系统 TCP 超时（macOS 为 75 秒，Windows 约 21 秒），期间菜单冻结。 |
| `gp/gpi.h`, `gp/gpiConnect.c` 的 `gpiStartConnect`, `gpiCheckConnect`、`gp/gpiSearch.c` 的 `gpiProcessSearch` | `[CHOSEN, not recovered]` 连接管理器或搜索管理器若在 5 秒（`GPI_CONNECT_TIMEOUT`）后仍未完成连接，则判为失败。登录返回 `GP_LOGIN_CONNECTION_FAILED`（“The server has not answered the connection.”），搜索返回 `GP_SEARCH_TIMED_OUT`。 | 原因同上，Battlefield 2 以阻塞方式运行这些操作。 |
| `ghttp/ghttpConnection.h`, `ghttp/ghttpProcess.c` 的 `ghiDoConnecting` | `[CHOSEN, not recovered]` 连接若在 5 秒（`GHI_CONNECT_TIMEOUT`）后仍未完成，以 `GHTTPConnectFailed` 结束请求。 | 原因同上，大多数统计请求都会阻塞。 |
| `gp/gpiConnect.c` 的 `gpiStartConnect` | `[CHOSEN, not recovered]` 在线状态服务的 UDP 层绑定临时端口（`gsUdpEngineInitialize(0, …)`），不再从 `GPI_PEER_PORT` 6500 到之后的 99 个端口中选择。登录时报告系统选定的端口。见[议题 #56](https://github.com/kr4uzi/OpenBF2/issues/56)。 | 在所有接口上显式绑定固定端口时，Windows Defender 防火墙会弹出提示。绑定端口 0 时无提示（在 Windows 11 虚拟机中验证，只有固定端口产生安全事件 5031）。Battlefield 2 不发送对等消息，套接字不需要入站流量。原版所用 SDK 还没有 UDP 层，其对等监听使用临时端口的 TCP 套接字。 |
| `common/gsPlatformSocket.{h,c}` 中新增的 `gsiSetHostRedirect`、`gsiRedirectHostname`、`gsiGetHostByName`，以及下列文件中的主机名查找操作。`common/gsAvailable.c`、`common/gsPlatformUtil.c`（两个解析线程分支、`getaddrinfo` 分支和同步分支）、`qr2/qr2.c`、`gcdkey/gcdkeys.c`、`gstats/gstats.c`、`natneg/natneg.c`、`natneg/NATify.c`、`gp/gpiConnect.c`、`gp/gpiSearch.c`、`serverbrowsing/sb_serverlist.c` 和 `ghttp/ghttpProcess.c` | `[CHOSEN, not recovered]` 每次查找服务名都经过 `gsiRedirectHostname`。未安装重定向时返回原名，查找行为不变。安装后可返回替代名称（点分十进制 IPv4 地址由系统直接返回，无需 DNS），或返回 `NULL` 让查找失败。 | `+onlineProviderConfig` 指定的服务提供方文件（`Game/MatchMaking/OnlineProvider.h`）在进程内将原版名称解析到其他位置，同时保留原版名称及 HTTP Host 请求头。重定向函数自行按域名标签将各名称映射为地址或另一主机名，SDK 只传入名称，并在每次查找时解析返回的名称。以下操作不走重定向：`gsPlatformSocket.c` 的 `getlocalhost`（本机名）、`gt2/gt2Utility.c`（与在线状态服务一起链接，但只接收对等地址，从不接收服务名），以及没有任何映像编译的 `chat` 和 `pinger`。 |

客户端与专用服务器的集成都可以使用这些共享的 SDK 文件。

原生 Linux 客户端新增 `Voice2/gvSDLAudio.{c,h}`，由 `gvMain.c` 中的 `BF2_LINUX_CLIENT` 选择。还在 `gv.h` 末尾追加 `GVHardwareSDL`，保留原有枚举值。此平台集成属于[议题 #36](https://github.com/kr4uzi/OpenBF2/issues/36) 下的 [CHOSEN, not recovered] 改动。它打开 SDL3 的默认播放和录音设备，在游戏线程通过 `gvThink` 和采集调用将数据送入 SDK 现有的自定义设备编解码器及音源路径。SDL 在自己的线程上处理设备格式转换，SDK 的滤波、混音和编码仍在游戏线程。播放队列约 100 毫秒，每次处理采集时最多保留一秒的数据。
设备故障会输出到 stderr，并拒绝启用或断开设备。切换编解码器时在替换回调前清空播放音源，改变语音质量时复用 SDL 流。更改 PCM 帧大小或采样率前必须关闭设备。原有 Windows/macOS 后端及网络包格式保持不变。Linux 系统混音器控制仍不可用，各设备的语音音量通过 SDK 软件增益调节。

`Code/Tests/linux_audio` 无需麦克风或网络即可检查 SDL 虚拟设备生命周期、Raw 和 Speex 包缓冲区、滤波器接收者、设备不可用时的失败及清理行为。

S2.10 新增下列仅适用于 POSIX 的改动，均属 [CHOSEN, not recovered]。

- `common/{linux,macosx}/gsThread*.c` 使用顺序一致的原子自增和自减，返回更新后的值。原来的 SDK 会触发断言并返回 1。
- `common/gsCore.c` 对初始化及关闭标志的读写和引用计数的读取使用顺序一致的原子操作。C 结构体布局和任务列表临界区保持不变。
- `natneg/natneg.c` 中的 `NNProcessData` 在读取魔数和类型前拒绝短于基础包头的输入。紧凑布局的载荷原本就用 `memcpy` 复制。

服务域名使用 SDK 自带的 `GSI_DOMAIN_NAME`（`gamespy.com`）。游戏从不修改它或 SDK 的主机名变量，所有名称保持原版形式，仅在 `gsiRedirectHostname` 中重定向。升级 SDK 时必须保留原版名称格式（`OnlineProvider.cpp` 列出的标签，包括 `sb_serverlist.c` 的主服务器索引哈希，其对 `battlefield2` 的结果为 `ms14`），并依照上表让每个新增的主机名查找都经过 `gsiRedirectHostname`（`gsiGetHostByName`）。

更改 SDK 版本时，须检查这些集成所用的接口和行为。
