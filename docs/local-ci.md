<a id="local-checks-before-a-pull-request"></a>

# 提交拉取请求前的本地检查

在占用 GitHub Actions 运行时间前，先在本地执行 Linux 构建和打包流程。
这是[议题 #47](https://github.com/kr4uzi/OpenBF2/issues/47) 中的开发工具，不改变引擎行为。

通常依次**提交、验证、推送、准备拉取请求（PR）**。

```sh
python3 tools/ci/local-ci.py run
git push -u origin your-branch
python3 tools/ci/local-ci.py prepare-pr
```

`prepare-pr` 会补跑缺少的检查，确认已推送的分支仍与测试过的提交一致，
然后打开 GitHub 的 PR 表单，由你审阅和提交。如果已有 PR，则打开现有页面。
该命令不会推送代码、创建 PR、触发 Actions 或发布版本。加入 `--no-browser` 可只打印链接。

<a id="what-runs"></a>

## 执行内容

首版运行于 Linux x86-64，需要 Python 3.10 或更高版本、Git、已登录的 GitHub CLI（`gh`）、
受支持的容器引擎，以及足够存放 SDK、引擎、安装程序和发布包的磁盘空间。
运行器的固定配置位于 `tools/ci/runner-config.json`。首次运行时会下载或构建所需的工具和容器镜像。
所有缓存和生成文件都保存在 `out/local-ci/` 下。

默认容器引擎是 Podman。可设置 `OPENBF2_CI_ENGINE=docker` 改用本地 Docker 守护进程。
一次性任务容器拥有运行嵌套 Podman 所需的权限，但不会挂载宿主机守护进程的套接字。

工具在本地以 `linux_only=true` 调用实际的 CI 入口工作流，依次覆盖服务器和客户端任务、
图形安装程序、包审查，以及直至 Linux 打包任务的本地产物上传和下载。
它使用正式工作流定义，不另写一套构建流程。耗时较长的构建前会先运行一组小型预检，
沿用版本固定的代码检出、产物和缓存操作。预检覆盖跨任务传输、首次缓存未命中后再次命中，
以及使用小型可执行文件进行的常规和冷启动嵌套容器构建。
预检只检查运行器机制，完整 SDK 构建流程仍需独立验证。

即使本地 Linux 检查通过，Windows 和 macOS 上的执行、正式签名与公证、GitHub 服务策略以及实际游戏体验
仍属**未验证**。工具不会向 `act` 提供正式凭据或发布事件。
签名和平台配置仍需在合适的主机上审查并验证。

```sh
# 检查运行器设置和构建产物兼容性，不构建引擎。
python3 tools/ci/local-ci.py preflight

# 显示当前输入对应的已保存结果，不执行构建。
python3 tools/ci/local-ci.py status

# 不使用已保存的 SDK 构建缓存，直接运行 SDK 构建流程。
python3 tools/ci/local-ci.py run --fresh-sdk
```

首次 SDK 缓存未命中时，耗时可能远高于后续运行。修改 SDK 构建流程后，工具自动要求成功完成一次冷构建。
仅通过预检不能放行推送或 PR。

<a id="frozen-revisions-and-results"></a>

## 固定版本与验证结果

参与验证的输入必须已经提交。工具会在独立工作副本中，将拟推送的提交与解析出的目标分支版本合并后测试。
遇到合并冲突会在本地停止。直接推送到 `main` 时，只测试拟推送的提交本身。
构建期间原分支可以继续前进，不会改变正在测试的版本。

验证结果与拟推送的提交、目标版本、运行器和工具配置以及检查范围绑定。
安装程序版本和工作流均取自固定的源码版本。上述任何输入发生变化都需重新验证。
若对相同输入重新检查时失败或中断，新结果会取代此前通过的记录。

每次调用都会在 `out/local-ci/runs/` 下保留 JSON 报告、便于阅读的摘要和日志。
检查通过表示规定的 Linux 工作流已完成。报告还会列出未验证的路径。
这些报告仅供开发者在本地参考，不具有签名证明或 GitHub 必须通过的检查的效力。

中断验证时，工具会停止相关进程组和自己创建的任务容器。中断的运行不会产生通过记录。
依赖缓存会保留，下次手动运行时可复用已完成的下载和构建。

默认目标为选定推送远端（通常是 `origin`）的 `main` 分支。
若要向其他仓库或分支提交 PR，请对每条命令使用相同的目标参数。

```sh
python3 tools/ci/local-ci.py run --target-repo OWNER/REPO --base TARGET --remote origin
python3 tools/ci/local-ci.py prepare-pr --target-repo OWNER/REPO --base TARGET --remote origin
```

`--branch NAME` 可选择其他本地分支，无需切换工作副本。
若本地和远端分支名称不同，可使用 `--revision SHA --head-branch NAME` 指定要验证的提交及远端分支名。
推送检查会在需要时提示这种写法。

<a id="optional-push-guard"></a>

## 可选的推送前检查

```sh
python3 tools/ci/local-ci.py install-hook
```

此钩子需手动安装，只对当前仓库克隆及其关联工作树生效。当前检出的分支须包含相应工具，钩子才能运行。
安装时不会覆盖已有钩子或 `core.hooksPath` 配置。
若要接入现有钩子，请在仓库根目录调用 `python3 tools/ci/local-ci.py pre-push "$@"`，
保留 Git 经标准输入传来的引用列表，并将非零退出码传回 Git。

Git 推送时会运行此检查，包括从 VS Code 发起的推送。
每次更新分支均以实际要推送的 SHA 为准，不以当前检出的 `HEAD` 为准。
检查范围包括 `main` 和已有未关闭 PR 的分支。
常规备份推送、删除分支和推送标签不会触发本仓库现有的 CI，因而无需验证结果。

结果缺失或过期时，钩子会阻止推送并打印应执行的完整命令，不会自行启动构建。
查询 GitHub 出错时，由于无法判断推送是否会触发 CI，也会阻止推送。恢复 GitHub 访问后请重试。

直接在 GitHub 创建 PR 会绕过本地工具。钩子也由开发者自愿安装，可用 Git 的 `--no-verify` 跳过。
其作用是防止意外推送未经验证的提交，无法阻止主动绕过。最终跨平台检查仍由托管 CI 完成。

工具自带的轻量回归测试使用临时仓库和合成输入，不触发托管 CI，也不编译引擎。

```sh
python3 -m unittest discover -s Code/Tests -p 'test_local_ci*.py'
```
