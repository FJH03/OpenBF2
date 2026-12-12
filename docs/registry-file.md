<a id="client-registry-file"></a>

# 客户端注册表文件

`[CHOSEN, not recovered]` 原版 BF2 从 Windows 注册表
（`HKEY_LOCAL_MACHINE\SOFTWARE\Electronic Arts\EA Games\<product>`）读取 CD 密钥和语言。
写入该位置需要管理员权限。OpenBF2 客户端还会读取每个用户自己的文件，使安装程序可以在不提升权限的情况下提供密钥。
Windows 安装程序有两种模式。默认仅为当前用户安装，无需管理员权限，使用本文件。
若选择为所有用户安装，则需要管理员权限并使用注册表，详见[为所有用户安装](#all-users-installs)。
客户端只读取该文件，从不创建或修改它。

| 平台 | 文件 | 保护方式 | 格式说明 |
| --- | --- | --- | --- |
| macOS 及将来的 POSIX 客户端 | `<support root>/Registry.con` | 无加密（权限模式为 0600） | [macOS 写入路径](macos-write-paths.md#registrycon-syntax) |
| Windows | `%LOCALAPPDATA%\OpenBF2\Registry.dat` | DPAPI，仅当前用户 | 见本页 |

两个平台用同一份代码解析文本（`Code/BF2/Core/Registry.cpp`，声明见 `Core/RegistryFile.h`）。
专用服务器不读取这两种文件。

<a id="windows-registrydat"></a>

## Windows 上的 `Registry.dat`

Windows 安装程序负责写入此文件。安装程序是独立项目，需遵守本节的约定。

- **路径**为 `<LocalAppData>\OpenBF2\Registry.dat`。`<LocalAppData>` 指运行游戏的用户的已知文件夹
  `FOLDERID_LocalAppData`（通常与 `%LOCALAPPDATA%` 相同，例如 `C:\Users\<name>\AppData\Local`）。
  若 `OpenBF2` 文件夹不存在，安装程序会创建它。使用用户默认的访问控制列表（ACL）即可。
- **明文**采用 [`Registry.con` 语法](macos-write-paths.md#registrycon-syntax)，
  每个值一行 `HIVE\registry\path\value-name = value`，编码为 UTF-8。
  键和值都应使用 ASCII，值的字节会原样传给游戏。写入时不要加字节顺序标记（读取时会跳过开头的一个 UTF-8 BOM）。
  换行符可用 CRLF 或 LF。末尾的 NUL 字节会被忽略，因此也可将 C 字符串连同终止符一起加密。
  请填写 CD 密钥明文，不要使用经 DPAPI 加密的 `x9392` 值。下面用虚构密钥举例。

  ```text
  HKEY_LOCAL_MACHINE\SOFTWARE\Electronic Arts\EA Games\Battlefield 2\ergc = FAKE-0000-1111-2222-3333
  HKEY_LOCAL_MACHINE\SOFTWARE\Electronic Arts\EA Games\Battlefield 2 Special Forces\ergc = FAKE-XPCK-4444-5555-6666
  ```

- **加密**时，以将要运行游戏的用户身份对上述字节原样调用 `CryptProtectData`。
  - 标志为 `CRYPTPROTECT_UI_FORBIDDEN`，不加 `CRYPTPROTECT_LOCAL_MACHINE`，作用域仅为当前用户。
  - 不提供额外熵（`pOptionalEntropy = NULL`）。若加密时提供了额外熵，客户端将无法解密，并按文件不可读处理。
  - 描述字符串任意，客户端忽略它。

  .NET 的 `ProtectedData.Protect(bytes, null, DataProtectionScope.CurrentUser)` 可生成同样格式的数据块。
  即使安装程序已提升权限，仍须以目标用户身份加密和写入，不能以管理员账户执行此操作。
  客户端无法解密其他用户的数据块。
- **文件内容**为 `DATA_BLOB` 的原始字节，不加文件头，也不做额外编码。文件最大为 64 KiB。
- **读取**时，客户端每次查询注册表（`Registry::getString`，用于游戏本体和各资料片的 CD 密钥 `ergc`，
  以及 `Language`）都会依次执行以下步骤。
  1. 读取文件并解密（`CryptUnprotectData`、`CRYPTPROTECT_UI_FORBIDDEN`、不提供额外熵），
     先查询具名值 `HKEY_LOCAL_MACHINE\SOFTWARE\Electronic Arts\EA Games\<product>\<name>`，
     再查询默认值 `...\<product>\<name>\@`。返回最先找到的值。
  2. 若未找到，则完全按原版方式读取注册表（x64 下为 32 位 `WOW6432Node` 视图）。
     注册表中也没有相应值时，仍使用原版默认值。

  文件缺失时不提示。若文件存在却无法读取或解密，客户端会写一行不含实际值的日志
  （`Registry.dat: unreadable, using the registry`），然后查注册表。
  文件中缺少某个值不算错误。例如文件只有 CD 密钥时，`Language` 仍从注册表读取。
  读取结果不缓存，变更在下一次查询时生效。诊断消息从不包含实际值。
- **删除**文件后会恢复原版注册表行为。卸载程序应删除该文件，仅当 `OpenBF2` 文件夹为空时才删除该文件夹。

<a id="all-users-installs"></a>

### 为所有用户安装

为所有用户安装需要管理员权限。此模式不会写入文件，而是按原版布局将密钥写入注册表，
使本机所有账户都能读取。

- CD 密钥是 `HKEY_LOCAL_MACHINE\SOFTWARE\Electronic Arts\EA Games\<product>`
  （`Battlefield 2`、`Battlefield 2 Special Forces`）下名为 `ergc` 的 `REG_SZ` 值。
  使用两个客户端都会读取的 32 位注册表视图，在 64 位 Windows 上即 `WOW6432Node`。
- 值可以是密钥明文，也可以是 `x9392` 后接 DPAPI 数据块的小写十六进制表示。
  对**包含末尾 NUL** 的密钥文本调用 `CryptProtectData`，标志为
  `CRYPTPROTECT_LOCAL_MACHINE | CRYPTPROTECT_UI_FORBIDDEN`，不提供额外熵，确保各账户都能解密。
  现有 CD 密钥处理代码（`Game/MatchMaking/Client/CdKeyStore.cpp` 中的 `translateCdKey`）
  会按原版方式移除标记并解密数据块。

运行游戏的用户若在自己的 `Registry.dat` 中设置了对应值，则优先使用该值。

<a id="testing"></a>

### 测试

`tools/windows/new-registry-dat.ps1` 可写入采用相同加密方式的测试文件。仅可使用虚构密钥。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools\windows\new-registry-dat.ps1 -CdKey FAKE-0000-1111-2222-3333
```

`-XpackCdKey` 添加《特种部队》的密钥。`-InputFile` 加密已有的 `Registry.con` 文本。
`-Path` 可将文件写入客户端默认读取位置以外的路径。也可使用以下等效的单行命令。

```powershell
Add-Type -AssemblyName System.Security; $t = 'HKEY_LOCAL_MACHINE\SOFTWARE\Electronic Arts\EA Games\Battlefield 2\ergc = FAKE-0000-1111-2222-3333'; New-Item -ItemType Directory -Force "$env:LOCALAPPDATA\OpenBF2" | Out-Null; [IO.File]::WriteAllBytes("$env:LOCALAPPDATA\OpenBF2\Registry.dat", [Security.Cryptography.ProtectedData]::Protect([Text.Encoding]::ASCII.GetBytes($t), $null, 'CurrentUser'))
```

MSVC 检查目标 `bf2_registry_dat_check`（`Code/Tests/registry_dat_check.cpp`，属于 `bf2_run_checks`）
用 `CryptProtectData` 加密虚构密钥，再通过正式版读取代码读回并核对。
`bf2_registry_dat_script` 运行上述脚本，并用同一项检查读取脚本生成的文件。
