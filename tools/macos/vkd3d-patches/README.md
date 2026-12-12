<a id="vkd3d-shader-patches-native-clients"></a>

# vkd3d-shader 补丁（原生客户端）

[CHOSEN, not recovered] 这些小补丁适用于 vkd3d-shader `vkd3d-2.1`（`fb7f9ff3c1f8d972ee6f1b8c6a92caf6c8ba1e10`），与 vkd3d 本身一样采用 LGPL-2.1-or-later 许可。
`tools/macos/nativefx/build-vkd3d.sh` 从 `out/third_party/vkd3d` 复制未经修改的源码，用 `patch -p1 -F0` 按顺序应用补丁，并在 `out/build/nativefx/vkd3d` 下构建 `libvkd3d-shader.a`。每个补丁的开头都有说明。

| 补丁 | 修复内容 |
| --- | --- |
| 0001 | vs_1_x 相对寻址原先写出了 vs_2_0 及以上才有的地址词元 |
| 0002 | sm2 texld 的坐标必须保持分量原序（分配和编码） |
| 0003 | vs_1_x frc 只允许写入 .y/.xy |
| 0004 | 允许用通用 `sampler` 实参传给有明确类型的采样器形参 |
| 0005 | 在 sm2 texld 前保留重新排列分量的复制操作 |
| 0006 | 在 sm1/2 texkill 前保留复制标量到各分量的操作（标量 clip） |
| 0007 | 常量折叠的中间结果出现无穷大（pow(0, n)）时仅发出警告 |
| 0008 | 将 CTAB 结构体成员表放在类型信息之后（MojoShader 布局检查） |
| 0009 | 在 sm1-3 寄存器分配前做局部公共子表达式消除（蒙皮矩阵加载） |
| 0010 | 像 d3dx9 一样将 pow(x, 2..4) 展开为乘法（雾效中负底数的符号） |
| 0011 | 对以 int 类型 uniform 限制次数的 SM2/3 循环，生成 `rep 255` 并保留循环体内的条件跳出 |
| 0012 | 若 uniform 退出判断后存在数组索引，用索引范围限制循环展开 |
| 0013 | 编译时移除调试日志通道宏 |
| 0014 | SM1/2 跳转转换。对所有配置应用 0012，扁平化存储遇到未定义的旧值时保留新值，避免读取尚未写入的临时寄存器 |
| 0015 | 使 d3dbc 符合 D3D9 验证器要求，处理未写入的临时寄存器读取、每条 vs 指令只用一个 c#、ps_2_0 分量重排及通过 mov 写入 oC/oDepth |
| 0016 | 消除公共子表达式时只比较已初始化的常量分量，使相同的骨骼矩阵相对加载可以共用寄存器 |
