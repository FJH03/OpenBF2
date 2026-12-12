适用于 M2 的 OpenBF2 arm64 软件包 [TEMP] [CHOSEN, not recovered]

包内含启用了渲染器的 macOS 客户端（bf2_client）、专用服务器（bf2）、libdice_py、
AI 映像（libaidll）、arm64 版 CPU 和 GPU 检查程序，以及在沙箱中让本地服务器与客户端互连的回环测试工具副本。
全部程序均在 Intel Mac 上交叉编译。包内不含游戏内容，只读访问你的 Battlefield 2 目录，
每次运行都会克隆到 out/loopback/run-*/ 下，绝不写入原目录。

完整操作步骤、手动游玩检查表和观察事项见仓库的 docs/macos-c-arm64-client.md
（“Owner instructions (M2)”一节）。简要步骤如下。

1. 将包解压到与游戏同卷的可写目录。避开游戏目录、桌面、文稿和下载目录，例如 ~/OpenBF2-m2。
      mkdir -p ~/OpenBF2-m2 && tar -xzf openbf2-arm64-*.tgz -C ~/OpenBF2-m2
      xattr -dr com.apple.quarantine ~/OpenBF2-m2/openbf2-arm64
   run.sh 也会清除隔离标记，并为签名验证失败的二进制文件重新签名。
   测试工具使用随包提供的 Python（python/，便携版 CPython），无需 Xcode 或 Command Line Tools。
   若打包时未附带 Python，将改用 Command Line Tools 的 python3（“xcode-select --install”）
   或 BF2_PYTHON=/path/to/python3。
2. 在已登录的桌面会话中打开终端，运行时会弹出窗口。
      cd ~/OpenBF2-m2/openbf2-arm64
      /usr/bin/arch -arm64 /bin/bash ./run.sh --content "<Battlefield 2 folder>" gate    # 先运行，约 15 分钟
   gate 依次运行三个标准场景（infantry-range、render-view-dalian、render-view-ocs）和 map2 重载，
   并将渲染视图与 Intel 参考图对比。由于 GPU 不同，超出 Intel 阈值的视图只作提示。
   运行时不要碰鼠标或键盘。完成后通过隔空投送发回 results.tgz。其他模式如下。
      /usr/bin/arch -arm64 /bin/bash ./run.sh preflight
      /usr/bin/arch -arm64 /bin/bash ./run.sh all          # 检查及两次脚本运行，约 15 分钟
      /usr/bin/arch -arm64 /bin/bash ./run.sh play 10      # 手动游玩，约 10 分钟
   如果游戏不在 "~/Applications/Battlefield 2.app/Contents/drive_c/Battlefield 2"，
   请加 --content '/path/to/Battlefield 2'（含 mods/、python/、pylib-2.3.4.zip 的目录）。
3. 通过隔空投送发回软件包目录里的 results.tgz。各模式都会把截至当时的所有采集结果重新打包，
   其中不含游戏内容。

运行模式（./run.sh --help）
  gate       先执行 arm64 检查，再运行 Intel 路线的验收场景，包括 infantry-range、
             render-view-dalian、render-view-ocs 及 map2 重载。results.txt 按次列出 [FRONTIER]
             数量、崩溃报告、脚本是否跑完，以及各视图相对于 reference/baselines/ 的对比指标。
             对比 PNG 位于 results/compare/。
  preflight  检查隔离标记、签名（codesign -v，失败时重新临时签名）、arm64 架构、
             MANIFEST.sha256、Python 3.7+（随包的 python/）、expect/sandbox-exec 和内容目录。
  checks     运行 dice_py_check、bf2_aidll_loader_check、bf2_native_vtable_check、
             bf2_meme_dispatch_check（虚表审计的运行时部分）、macos_gfx_forward 和
             macos_metal_device。包括 CPU、启用 MTL_DEBUG_LAYER=1 的 GPU，以及必须以退出码 134
             中止的三种未实现边界模式。
  smoke      在大连（合作模式）启动服务器和客户端，16 个机器人，使用 play-combat 输入脚本，
             持续 200 秒，机器人仅出生。这是该路线的验收运行。通过条件为 200 秒后客户端仍在运行、
             服务器正常退出、无崩溃报告，且未触及 Intel 验收时没遇到过的 [FRONTIER]。
  smoke-ai   同上，但每帧执行完整的机器人 AI 更新（机器人会移动，可能瞄不准）。
  play [MIN] 服务器和客户端配 16 个机器人，无输入脚本，由你手动游玩。约每分钟截一张图，
             最多 20 张。可从游戏菜单离开或等待时间结束。
  collect    仅重新生成 results.tgz
测试工具的额外参数放在 -- 之后，例如 ./run.sh play 10 -- --video-high --fullscreen

脚本和手动游玩均在 sandbox-exec 下运行，只使用回环 UDP 127.0.0.1:16890 和 29911，
禁止其他网络访问及端口 16567，仅允许写入本目录的 out/。首次运行会将所有特效原生编译到
out/fx-native-cache（这也是测试的一部分），后续运行复用缓存。旧的 out/loopback/run-* 目录可随时删除。

文件包括 bin/（检查程序和夹具）、out/build/arm64/bin_macos/（游戏映像）、
tools/macos/loopback/（测试工具副本，仅有的一处改动见 reference/loopback.py.diff）、
python/（来自 python-build-standalone 的便携版 CPython，许可见 python/lib/python3.*/LICENSE.txt）、
reference/（Intel 验收运行触及的未实现边界集合）、artifacts.txt（架构、哈希、依赖）和 MANIFEST.sha256。
