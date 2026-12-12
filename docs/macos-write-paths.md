<a id="macos-client-directories-written-files-and-launch-contract"></a>

# macOS 客户端的目录、写入文件与启动契约

本文面向负责安装和启动 macOS 客户端二进制程序（`bf2_client`）的工具，例如安装应用。
文中列出客户端使用的目录、创建或写入的全部文件，以及启动器必须执行和严禁执行的操作。

客户端遵循 Windows 原版 Battlefield 2 1.5 的行为。原版将大部分内容写入游戏文件夹（工作目录），
配置档案和部分用户缓存写入 `Documents\Battlefield 2`。macOS 使用下文的支持根目录代替 `Documents\Battlefield 2`。

<a id="directories"></a>

## 目录

| 名称 | 位置 | 用途 |
| --- | --- | --- |
| 支持根目录 | `~/Library/Application Support/OpenBF2` | 按用户保存数据，对应 `Documents\Battlefield 2`。`~` 代表 `$HOME`，若未设置 `HOME`，则使用账号的主目录。 |
| 配置档案 | `<support root>/Profiles` | 玩家配置档案与全局设置。 |
| 游戏数据版本目录（游戏文件夹） | `<support root>/GameData/<generation>` | 一份已安装的游戏数据副本。**客户端的工作目录**，客户端会在此写入文件。 |
| FxNative | `<support root>/FxNative` | 客户端的原生着色器缓存。有意放在游戏数据版本目录之外，以便重装后保留。 |

如果支持根目录不存在，客户端会自行创建（权限 0700）。
在 `<support root>/GameData` 下，客户端只写入启动时使用的游戏数据版本目录。客户端也从不写入安装应用自己的文件夹。

引擎通过自身文件层写入时，会将支持根目录后的全部名称或整个相对路径转换为小写
（例如 `mods/bf2/settings/usersettings.con`）。`Profiles/` 下的名称保留大小写。
客户端直接打开的文件保留下列名称的精确拼写。

<a id="what-the-client-writes"></a>

## 客户端写入的内容

<a id="in-the-generation-working-directory"></a>

### 游戏数据版本目录（工作目录）内

| 路径 | 写入时机 | 可否重新生成 | 备注 |
| --- | --- | --- | --- |
| `Client.lock` | 每次启动 | 可以 | 用于持有单实例锁的空文件（协作式 `flock`）。客户端退出或异常终止时释放锁，文件不会被移除。除非传入 `+multi 1`，在同一版本目录中启动第二个客户端会失败。客户端运行期间切勿删除。 |
| `RendDX9Rebuilt.log` | 每次启动时重写 | 可以 | 始终开启的渲染器诊断日志，方便报告缺陷。 |
| `mods/<mod>/settings/*.con`（例如 `usersettings.con`） | 保存设置时 | 部分可以 | 引擎按原版方式使用相对路径保存游戏设置。删除会将这些设置重置为发行版默认值。 |
| `ragdollconstraints.inc` | 仅通过调试控制台命令 `ragDoll.save` | 可以 | 开发者工具输出。 |
| `timedemo_report.txt` | 仅在运行 timedemo 时 | 可以 | 基准测试输出。 |

该版本目录中出现的其他文件均为引擎通过相对路径写入，方式与原版写入游戏文件夹相同。

<a id="in-the-support-root"></a>

### 支持根目录内

| 路径 | 写入时机 | 可否重新生成 | 备注 |
| --- | --- | --- | --- |
| `Profiles/` | 首次启动及配置档案或设置变化时 | **不可以** | 包含 `Global.con`、每个档案一个文件夹（`0001/`、…、`Default/`）、`Default/demos/`、`BattleCommoDefaultUserSettings.con`。这些都是用户数据。若缺少 `Default` 档案和 `Global.con`，客户端会自行创建。 |
| `mods/<mod>/cache/{<adapter GUID>}_3153_<n>/*.cfx` | 编译特效时 | 可以 | 原版的已编译特效缓存，原版同样将它保存在 `Documents\Battlefield 2` 下。可安全删除，代价是需要重新编译。`<mod>` 通常为 `bf2`，特种部队资料片使用 `xpack`。 |
| `FxNative/` | 编译特效时 | 可以，但较慢 | 原生着色器缓存。重建时会在下一次游戏中造成数分钟卡顿，重装和更新时应保留。可以安全删除，但代价较高。 |
| `screenshots/` | 玩家截图时 | **不可以**（用户内容） | |
| `logocache/` | 服务器发送徽标时 | 可以 | |
| `ProtectedData.key` | 首次使用受保护数据时 | **不可以** | 替代 Windows DPAPI 的每用户随机密钥。创建时只授予所有者访问权限。删除后将无法读取以前受保护的值。 |
| `Registry.con` | **客户端从不写入** | 不适用 | Windows 注册表的纯文本替代文件（CD 密钥）。客户端仅读取，详见下文。 |

<a id="what-the-launcher-must-do"></a>

## 启动器必须执行的操作

启动前须完成以下步骤。

- 安装相应版本的游戏数据，确保**用户对该目录有写权限**。客户端会在其中写入文件。
- 若要启用在线游戏，写入包含一个或多个 CD 密钥的 `<support root>/Registry.con`，权限为 0600。
  客户端从不创建或更改该文件。每个值占一行，格式为 `path\name = value`。

  ```text
  HKEY_LOCAL_MACHINE\SOFTWARE\Electronic Arts\EA Games\Battlefield 2\ergc = YOUR-CD-KEY
  HKEY_LOCAL_MACHINE\SOFTWARE\Electronic Arts\EA Games\Battlefield 2 Special Forces\ergc = YOUR-XPACK-KEY
  ```

- 无需创建其他内容。客户端会创建支持根目录、`Profiles/` 及默认档案。

<a id="registrycon-syntax"></a>

### `Registry.con` 语法

每条记录的格式为 `HIVE\registry\path\value-name = value`。根键可用 `HKEY_LOCAL_MACHINE` 和 `HKEY_CURRENT_USER`，不接受缩写。
反斜杠按字面写一个，不转义。末尾的 `@` 表示该键的默认值（无名称），
因此 CD 密钥子键的备用值也可写成
`HKEY_LOCAL_MACHINE\SOFTWARE\Electronic Arts\EA Games\Battlefield 2\ergc\@ = YOUR-CD-KEY`。

- 具名值优先于子键默认值，即使具名值显式为空也一样。
- 根键、路径和值名称按 ASCII 不区分大小写匹配。值文本保留原大小写和字节。
- 第一个 `=` 分隔键和值。两侧首尾的空格、制表符及回车会去掉。
  右侧为空表示值存在且为空字符串。引号按字面处理，无转义和行内注释。
- 空行及以 `#` 或 `;` 开头的行会被忽略。接受 LF、CRLF 和末尾无换行的文件，
  也接受文件开头的一个 UTF-8 字节顺序标记。重复条目采用最后一个有效值。
- 若没有 `=`、根键未知、内嵌 NUL、值名称为空或使用双反斜杠，则忽略该行，
  并在 stderr 只报告行号。诊断绝不会包含值。
- 每次查找均重新打开文件，不使用缓存。缺少文件或键时沿用 Windows 缺键结果
  （`Language` 默认为 `English`，`ergc` 默认为空字符串）。请使用明文密钥，不要使用经 DPAPI 保护的 `x9392` 值。

尽管扩展名是 `.con`，该文件仅保存数据，不能作为引擎控制台脚本执行。
Windows 客户端从受 DPAPI 保护的 `Registry.dat` 中读取相同文本（见[客户端注册表文件](registry-file.md)）。

**严禁执行以下操作。**

- 更新、修复或重新安装游戏数据时删除 `Profiles/`、`screenshots/`、`ProtectedData.key` 或 `Registry.con`。
  同样应保留 `FxNative/`（见上文）。
- 严格检查游戏数据版本目录中是否仅有发行文件。目录中出现额外文件是正常的（见第一个表）。
  校验应只覆盖发行文件，忽略额外文件，特别是 `Client.lock`、`RendDX9Rebuilt.log` 和 `mods/*/settings/`。
- 客户端仍在某版本目录中运行时删除或替换该目录。`Client.lock` 在整个会话期间都被持有。

可以提供“清除缓存”操作，清理 `.cfx` 和 `FxNative` 两种缓存。客户端会重新构建它们。

<a id="launch-contract"></a>

## 启动契约

- **工作目录**设为游戏数据版本目录 `<support root>/GameData/<generation>`。所有相对路径都以此为基准，包括游戏数据和写出的文件。
- **HOME** 照常继承用户的主目录。客户端据此确定支持根目录。
  指定其他 `HOME` 会改变所有用户数据的位置，隔离测试运行就采用这种方式。
- **参数**使用常规 BF2 命令行，例如 `+modPath mods/bf2`、`+fullscreen 0|1` 和 `+multi 1`（跳过单实例检查）。
- **客户端读取的环境变量**均为可选项，启动器通常应全部留空不设置。

  | 变量 | 作用 |
  | --- | --- |
  | `HOME` | 用于确定支持根目录（见上文）。 |
  | `BF2_FX_NATIVE_CACHE` | 覆盖 `FxNative` 的位置（绝对路径）。为空或未设置时使用 `<support root>/FxNative`。 |
  | `BF2_RENDDX9_FRONTIER` | 设为 `continue` 后，渲染器触及不支持的路径时继续运行。客户端默认会中止以暴露问题，并将原因记入 `RendDX9Rebuilt.log`。 |
  | `PYTHONPATH`、`PYTHONCASEOK` | 由嵌入式 Python 2.3 读取。**不要设置这两个变量**，外部的 `PYTHONPATH` 可能破坏游戏脚本。 |
  | 未在此列出的 `BF2_*` 名称 | 开发者诊断和测试钩子（跟踪、输入脚本、截图）。请保持未设置。 |
