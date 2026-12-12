<a id="login-prefix-row-and-saved-profile-preselection-on-macos"></a>

# macOS 登录界面的 PREFIX 行与已保存档案的预选

这是 ui-prefix3 调查的后续工作。所有者的 macOS LOGIN 对话框显示的账号列表没有选中项，
也没有 PREFIX 输入框和 SELECT ACCOUNT 按钮。
原版会高亮已保存的离线档案，同时显示这两个控件。

<a id="what-the-movie-needs"></a>

## 影片需要的条件

原版 `mainMenu.swf` 只在账号精灵 402 的特定帧中放置 `prefixField`（InputField 精灵 336，`LOGIN_prefix`）
和 SELECT ACCOUNT 按钮，这些帧为 `offline`/`online`。
用户点击某行后，或 ColumnList（精灵 42）预选某行后，`selectProfile(obj)` 到达这些帧。
预选要求原生 `getListEntries("localProfiles")` 返回的相应行元数据中有 `selected=1`。
原生代码标记目录与 `GlobalSettings.defaultUser` 相同的行（SwiffPlayer.dll `0x10026E45`）。
因此，缺失 PREFIX 行和 SELECT ACCOUNT 按钮是同一症状。
构建列表时没有已保存的默认用户。

<a id="root-cause"></a>

## 根本原因

1. `UnixFileSystem::fixUnixPath` 只保留绝对路径 `clientDataDirectory()` 前缀的大小写，剩余部分全部转成小写。
   因此全新的 macOS 主目录中会创建 `Profiles/default/profile.con` 和 `Profiles/global.con`（所有者的安装恰为这两个名称）。
2. `LocalProfileManager::getLocalProfiles` 枚举出实际目录名 `default`。
   `validateProfileFiles` 对默认目录进行区分大小写的比较，要求等于 `"Default"`（BF2.exe `0x4A8596`）。
   `default` 没有 General.con，因此判为无效并被过滤，`m_hasDefaultProfile` 保持为假。
3. 随后 `init` 每次启动都运行 `createDefaultProfile`。
   在加载 Global.con 之前，它的 `saveCurrentProfile` 就根据内存中的 GlobalSettings 写入 Global.con，
   导致保存的默认用户变为空。只有稍后登录才会恢复。
4. 构建登录列表时默认用户为空，没有预选项，账号精灵停在未选中帧。

Windows 客户端文件系统从不把名称转为小写，原版因此保留 `Default`，不会出现以上问题。
此前环回截图没有显示问题，因为测试框架会把内容中的 `Profiles/Local/Default` 复制到运行主目录，
实际安装没有这一步。

<a id="change"></a>

## 改动

macOS 客户端的 `fixUnixPath` 保留 `<clientDataDirectory>/Profiles/` 下路径的大小写（`[CHOSEN, not recovered]`），与 Windows 客户端一致。
数据目录下其他位置的内容路径仍转为小写。

所有者于 2026-11-14 决定，若已有安装由早期构建创建了 `Profiles/default`，则保留该小写名称
（APFS 不区分大小写，后续写入仍会落入此目录），由所有者一次性将其改名为 `Default`。
不增加迁移代码。

Profiles/ 下现在按代码中的拼写保留大小写的名称包括 `Default` 目录、`Global.con`、`Profile.con`、`General.con`、`ServerSettings.con`、`Audio.con`、`Video.con`、
`Haptic.con`、`Controls.con`、`DemoBookmarks.con` 和地图列表。
在默认不区分大小写的 APFS 卷上，现有小写文件用任一拼写仍能找到，磁盘上保留原名。
在区分大小写的卷上，将无法找到早期构建写入的安装文件
（例如 `0001/profile.con` 和 `0001/Profile.con` 不同，导致档案验证失败），须重命名文件或从头开始。

<a id="harness-and-covering-check"></a>

## 测试框架与覆盖检查

`[TEMP]` 环回选项模拟真实安装，不复制内容中的 `Profiles/Local/Default`。
`--default-profile none` 模拟首次启动（由客户端创建目录），`--default-profile default` 模拟早期构建写入的安装，
`--profiles-from RUN_DIR` 从前一次运行留下的 Profiles 开始（同一安装的第二次启动）。
覆盖检查使用一个全新主目录启动两次。

```sh
python3 -I tools/macos/loopback/loopback.py --build-dir BUILD --no-server \
  --default-profile none --input-script profile-first-start
python3 -I tools/macos/loopback/loopback.py --build-dir BUILD --no-server \
  --default-profile none --profiles-from out/loopback/run-FIRST --input-script profile-second-start
```

首次启动创建 `Profiles/Default`，脚本选中离线档案行并登录，保存 `defaultUser "0001"`。
第二次启动的 `second-start` 截图必须在未点击的情况下显示该行已预选，
同时出现 PREFIX 输入框和 SELECT ACCOUNT，Global.con 仍须保留 `"0001"`。
`scripts/profile-login.txt` 截取连接画面。

<a id="evidence"></a>

## 证据

所有运行均采用 800x600、`scripts/profile-login.txt` 和 `BF2_SWIFFPLAYER_ASLOG=1`。

| 构建 | 运行 | 运行后的 Profiles | 启动时的登录画面 |
| --- | --- | --- | --- |
| 改动前 | 从内容复制 Default（旧测试框架） | `Default`、`defaultUser "0001"` | 有 PREFIX，该行选中，有 SELECT ACCOUNT |
| 改动前 | `--default-profile default` | `default`、`defaultUser ""` | 未选中，无 PREFIX（所有者的画面） |
| 改动前 | 新主目录，首次启动并登录 | `default`、`defaultUser "0001"` | 未选中（符合首次启动预期） |
| 改动前 | 同一主目录，第二次启动 | `default`、`defaultUser ""` | 未选中，无 PREFIX 和 SELECT ACCOUNT |
| 改动后 | 新主目录，首次启动并登录 | `Default`、`defaultUser "0001"` | 未选中（符合首次启动预期） |
| 改动后 | 同一主目录，第二次启动 | `Default`、`defaultUser "0001"` | 有 PREFIX，该行选中，有 SELECT ACCOUNT |

首次启动无法预选任何档案，原版也一样。`createDefaultProfile` 在使用任何档案之前就保存了仍为空的全局设置。

<a id="connecting-screen-timing"></a>

## 连接画面时长

SELECT ACCOUNT 跳到根时间轴的 `connectingProfile` 帧，显示消息（精灵 410，`SPECIAL_connecting`）和 38 帧的进度条动画（精灵 409，30 fps）。
动画第 37 帧跳至 `connectingProfile2`，同步调用 `Profile.loginOfflineAccount`（或 `loginOnlineAccount*`），随后 `gotoPage` 移除消息。
可见时长约为 37/30 秒加上阻塞登录时间。macOS 上离线档案实测动画 1.25 秒、登录 4 ms。
离线登录不访问网络。在线登录还会阻塞等待 GameSpy 可用性检查（超时 2000 ms，重试一次），
以及阻塞模式下的 `gpConnectUniqueNick` 和 `gpGetInfo`。
原版界面停留更久是因为这些阻塞调用（Windows 应用档案和视频设置，在线档案访问 GameSpy），
与影片本身无关。
