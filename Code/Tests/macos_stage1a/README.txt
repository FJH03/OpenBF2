OpenBF2 第 1a 阶段 M2 验证 [TEMP] [CHOSEN, not recovered]

1. 将整个 stage1a 目录复制到 M2 上可写的 APFS 位置，放在 Battlefield 2 安装目录之外。
   无需 Command Line Tools。
2. 打开终端，用 cd 进入复制好的目录，运行下列命令。
   chmod +x run.sh
   /usr/bin/arch -arm64 /bin/bash ./run.sh "$HOME/Applications/Battlefield 2.app/Contents/SharedSupport/prefix/drive_c/Battlefield 2"
   cat results.txt
3. 把 results.txt、python.log、aidll.log 和生成的 server.log（如有）发给协调人。
   遇到未实现边界或运行失败，请保留完整日志。

输出直接写入 results.txt。克隆和冒烟检查可能需要一些时间。
服务器启动后，server.log 会包含完整的实时终端输出。

第一个参数是只读的原版内容根目录。脚本用 cp -Rc 在 APFS 上将 mods/、python/ 和
pylib-2.3.4.zip 克隆到本目录的 root/ 下。克隆失败的文件保留在 clone.XXXXXX 中，不会使用。
原版游戏文件不会被写入。脚本只修改克隆副本和本软件包的日志、配置。
请将软件包放在 APFS 上，文件系统不支持克隆时会明确报错。

脚本会记录 uname -m、hw.model、产物中的各架构切片及依赖、每项检查的退出码和每份日志末尾 50 行。
它用暂存的 copy_reg.py/types.py 文件运行 dice_py_check_run 的检查程序，再检查真实 AI 加载器
（仅检查导出和私有全局变量，不调用 initDll）。若 sandbox-exec 无法应用配置，或 UDP 16890/29911
被占用，则拒绝启动服务器。

服务器采用里程碑 1 的沙箱配置，仅允许向回环地址发送数据，禁用 DNS，只读访问原版内容，
严格禁止绑定端口 16567。配置显式指定离线回环端口 16890、查询端口 29911，禁用 VoIP、
排名服务和录像，使用 dalian_plant/gpm_cq/16。本次不要求测试 AI 或机器人。
expect 提供 ncurses 所需的终端，持续读取输出 60 秒后输入 quit。过早退出或 30 秒内无法退出都算失败。
若超时，仅终止本次运行启动的进程并报告。请查看 server.log，确认是否到达地图加载或游玩阶段。
仅凭退出码无法证明游戏可玩。

若隔离失败，切勿移除沙箱包装或直接运行服务器。
预演 Intel 切片时，请运行下列命令。
   /usr/bin/arch -x86_64 /bin/bash ./run.sh '/path/to/Battlefield 2'
将 Intel 结果与所有者在原生 arm64 上的结果分开保存。

从仓库构建 macos-universal 后，使用下列命令重现此软件包。
   bash Code/Tests/macos_stage1a/package.sh out/build/s1a-arm64
暂存包中不含任何专有游戏内容。
