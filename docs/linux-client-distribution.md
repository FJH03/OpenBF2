<a id="linux-client-distribution"></a>

# Linux 客户端发行

Linux 应用将原生 SDL3/DXVK 客户端与 `kr4uzi/openbf2-setup` 的图形安装程序及启动器打包在一起。
这是[议题 #36](https://github.com/kr4uzi/OpenBF2/issues/36#issuecomment-6932201666)
中有意选定的构建和发行策略，未声称还原原版实现。游戏行为、协议和内容格式保持不变。

应用包名为 `openbf2-linux-x86_64-client.tar.gz`。现有的 `openbf2-linux.zip` 专用服务器包
保留原名及内容。此任务尚未验证 Linux ARM64、原生 musl、AppImage/Flatpak 封装和游戏模式认证。
后续验证封装时将使用这份便携应用。

<a id="build-boundary"></a>

## 构建边界

[build.yml](../.github/workflows/build.yml) 中 `linux` 矩阵的客户端任务检出事件对应的确切引擎提交，
将 setup 固定在 `3045c93ddc2c90c8547490f7f0e1f1120c7720e8`。
该版本提供 Qt 前端、SDL 麦克风后端和显式构建根目录审计，将诊断用临时配置与正式应用隔离，
修复了 GCC 15 的文本读取器查找问题，支持完整版（Complete Edition），并通过
`+onlineProviderConfig <file>` 向客户端传递在线服务配置。它也可以直接使用计算机上已经安装的
Battlefield 2 1.50。Qt 运行时增加了 QtNetwork 和 `tls/libqopensslbackend.so` 插件，
用于通过 URL 下载服务提供方文件。该插件在运行时加载宿主的 libssl。
setup 自身的打包器负责检查其[产物契约](https://github.com/kr4uzi/openbf2-setup/blob/3045c93ddc2c90c8547490f7f0e1f1120c7720e8/docs/linux-distribution.md)。
本仓库提供引擎及运行时输入，无需重复实现安装程序。

基线为通用 x86-64 和 glibc 2.35，在 Ubuntu 22.04 OCI 镜像中构建。
SDK 使用 GCC 15.2.0、Rust 1.90.0 和 Boost 1.89.0。引擎沿用 C++14，保留现有独立的 C++17 特效库，
setup 使用自己的 C++23 契约。这是各自的构建要求，用户的计算机上无需安装编译器。

[Containerfile](../tools/linux/release/Containerfile)、
[sdk-sources.json](../tools/linux/release/sdk-sources.json) 和
[build-sdk.py](../tools/linux/release/build-sdk.py) 定义了固定的 SDK 输入。
编译器包、运行时包和从源码构建的依赖均记录实际版本和哈希值。编译器版本不能用来推断动态链接运行时的软件包版本。
所有共享组件都来自同一基线构建环境。GPU 驱动、libc 及明确划归宿主窗口系统的部分仍由受支持的宿主提供。
SDK 构建 GNU readelf 2.46，用于检查 SDL 的标准 FDO 依赖注记，基线系统自带的旧版读取器会拒绝这些注记。
库的构建和暂存仍使用现有链接器及 strip 工具。构建 SDK 时，会在打包前确认每个已安装的运行时 ELF 的注记均可检查。
宿主还需提供能正常工作的桌面和音频环境，包括 ALSA 配置和设备服务。随包提供客户端库并不会安装这些服务。

CI 按构建配方和固定的源码版本缓存导出的 SDK OCI 归档。客户端编译前即保存构建好的 SDK，
即使后续客户端或 setup 构建失败，也不会丢失已成功构建的依赖。
[镜像标识辅助工具](../tools/linux/release/sdk-image.py) 会验证归档清单及镜像配置，并拒绝有歧义的元数据。
两个产物均记录 OCI 清单摘要。镜像配置摘要只用于选定本地要运行的那个镜像。
无需将 SDK 发布到镜像仓库，也不需要仓库凭据。更改 SDK 构建配方会使缓存失效。

<a id="engine-and-runtime-inputs"></a>

## 引擎与运行时输入

[build-client.sh](../tools/linux/release/build-client.sh) 在 SDK 内运行。引擎和 setup 均须检出已提交的版本，
工作区保持干净，并使用全新的输出目录。脚本构建打过补丁的原生特效依赖，配置 `linux-client`，
严格链接 `bf2_client`，随后在无游戏介质的环境中运行 `bf2_linux_client_checks`。
脚本启用 `BF2_FRONTIER_DEFAULT_CONTINUE`，遵循 Windows/macOS 发行包对插件套件诊断陷阱的现行策略。
显式指定 `BF2_RENDDX9_FRONTIER=abort` 仍会启用该陷阱，常规开发构建仍默认中止。
这项设置不会补齐任何尚未实现的边界。

随后，[stage-artifacts.py](../tools/linux/release/stage-artifacts.py) 用 SDK 的来源目录生成两组输入。

| 输入 | 包含内容 |
| --- | --- |
| 引擎 | `bin/bf2_client`、Python/AI 库、DXVK Native、SDL3、OpenAL、动态音频根库及其非宿主依赖闭包，以及引擎声明和来源记录 |
| setup 运行时 | Qt 库与平台插件、SDL 及其非宿主依赖闭包，以及运行时声明和来源记录，含静态使用的 Boost 与 Rust SDK 输入 |

暂存工具只检查 ELF 元数据，不执行输入文件，也不使用 `ldd`。
由于只查看可执行文件的链接依赖无法确定显式加载的库，它还会纳入 DXVK/OpenAL/PulseAudio/ALSA 等这类库。
SONAME 别名会落为普通文件。工具剥离暂存副本的符号，并设置相对于 `$ORIGIN` 的运行时路径。
原始构建产物不变。两组输入共有的文件必须逐字节相同。

setup 的审计工具检查架构、glibc 版本上限、符号版本提供方、库依赖闭包、相对加载路径、文件清单和依赖来源。
`SETUP_ARTIFACT_BUILD_ROOTS_FILE` 提供一份本地 JSON 列表，列出实际的引擎和 SDK 源码及构建根目录。
setup 补入自己的源码、构建及 SDK 根目录。借助这些具体前缀，可以发现泄漏的构建路径，
同时允许 SDL 和 ALSA 在运行时使用合法的临时文件路径。两个产物和最终应用都不包含这份根目录文件。

在调用离线发行入口前，构建过程会把 setup 锁定的 Cargo 输入取到新检出的 setup 工作区内
已忽略的 `out/linux-release-cargo` 缓存中。该目录位于 Rust 源路径前缀重映射范围内。
setup 编译并测试图形界面，嵌入引擎，安装到暂存目录树，审计合并后的程序包，
并运行离屏 `--check-client` 检查及图形界面冒烟检查。它写出归档及按相对文件名记录的 SHA-256 校验文件。
发行工作流在附加产物前检查校验值、预期的应用文件和基线元数据。

GitHub 将矩阵任务分为 **Linux x64 server** 和 **Linux x64 client**。
产物 `packages-linux-x64` 和 `packages-linux-client` 会交给下游 **Linux package** 任务。
该任务组装服务器 ZIP，验证未改动的客户端归档校验值、引擎与 setup 版本及基线，
随后分别发布 `release-linux` 和 `release-linux-client` 产物。两个矩阵任务均成功后才会执行汇总。

<a id="local-reproduction"></a>

## 在本地复现

验证发行包时，单独检出一份已提交的版本。相邻的 setup 工作区可能有所有者的笔记或正在进行的改动，
请勿清理或覆盖。请重新检出一份并固定到前文给出的 setup 版本。用以下命令构建并导出 SDK。

```sh
podman build --format oci --layers \
  --build-arg SDK_SOURCE_REVISION=<engine-commit> \
  --tag localhost/openbf2-linux-sdk:ci \
  --file tools/linux/release/Containerfile tools/linux/release
podman save --format oci-archive --output /absolute/scratch/sdk.oci \
  localhost/openbf2-linux-sdk:ci
python3 tools/linux/release/sdk-image.py /absolute/scratch/sdk.oci
```

用返回的 `image_id` 运行容器，将 `reference` 作为第四个构建参数。
显式绑定引擎、setup 及临时工作目录。结果目录此时必须尚不存在。

```sh
podman run --rm \
  --volume /absolute/engine:/work/engine:rw \
  --volume /absolute/setup:/work/setup:rw \
  --volume /absolute/scratch:/work/release:rw \
  <image_id> bash /work/engine/tools/linux/release/build-client.sh \
  /work/engine /work/setup /work/release/result <reference>
```

首次构建 SDK 要编译图形和界面依赖，开销很大。后续构建可以复用未改动的导出镜像。
构建日志和缓存产物应放在隔离的临时目录或输出目录，切勿放进游戏内容或源码目录。

<a id="user-files-and-validation-limits"></a>

## 用户文件与验证范围

将归档解压到用户拥有的应用目录，启动 `OpenBF2/bin/OpenBF2`。可选的 `--install-desktop`
操作会在用户菜单里安装入口。用户自行提供受支持的 BF2 介质和补丁，归档和 CI 均不含游戏内容、配置档案或密钥。
固定版本的 setup 支持完整版介质并附带内容验证清单，安装程序仍负责识别介质及验证补丁。

替换应用时会保留 `$XDG_DATA_HOME/OpenBF2`（通常为 `~/.local/share/OpenBF2`）。
配置档案、密钥、安装记录及各代可写游戏数据仍保存在这里。
原生特效缓存使用 `$XDG_CACHE_HOME/openbf2/FxNative`，通常为 `~/.cache/openbf2/FxNative`。
启动器运行客户端时以所选的可写内容版本为工作目录，不会覆盖任何原版游戏安装。

构建和打包检查只验证产物契约以及选定的 CPU 和界面路径。它们无法证明每个 Linux 系统上均能用真实介质安装、
通过硬件麦克风采集、用 GPU 渲染、加入服务器或游玩。
[Linux 指南](linux-vulkan-client.md) 记录了开发版客户端在 Steam Deck 上进行的本地机器人试玩。
请使用生成的发行包重新验收，记录校验值、版本、操作系统、显示后端及 GPU。
代理运行任何本地服务器测试时均须显式使用 16567 以外的空闲端口。
Windows/macOS SDK 检查仍与 Linux 打包检查分开。
