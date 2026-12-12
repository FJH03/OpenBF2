<a id="local-act-compatibility"></a>

# 本地 act 兼容性

这些补丁适用于 `runner-config.json` 指定的确切上游版本，用于实现 [OpenBF2 #47](https://github.com/kr4uzi/OpenBF2/issues/47) 讨论的本地运行器。

- Upload-artifact v7 发送可选的 protobuf 字段，并使用不带填充的 base64 URL 签名。补丁在保留 HMAC 和过期检查的同时接受这些编码。
- `OPENBF2_ACT_NO_CONFIG=1` 禁用隐式加载的 `.actrc` 文件。包装脚本显式传入每个选项，防止用户或仓库配置悄悄注入凭据或改变待测作业的选择。
- `OPENBF2_ACT_FROZEN_SHA` 只为完全匹配该 SHA 的检出操作启用本地替代，包括 `ref: ${{ github.sha }}`。未发布的提交和合成的合并提交因此可以直接运行，无需从 GitHub 获取。安装程序仓库仍按工作流锁定的版本正常检出。
- `OPENBF2_ACT_PUBLIC_CHECKOUT=1` 用占位符满足检出操作必填的令牌输入。包装脚本显式传入空的 act 令牌，并通过命令级 Git 配置清空 Git 访问 GitHub 时使用的 Authorization 请求头。公开仓库匿名获取，私有安装程序仓库则会失败。

包装脚本使用锁定的源码前，先构建并运行兼容性测试。锁定的上游版本提供等效行为、且移除对应补丁后能通过产物及快照预检时，即可删除该补丁。
