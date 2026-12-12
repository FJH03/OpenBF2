<a id="novint-falcon-archived"></a>

# Novint Falcon（已归档）

`[CHOSEN, not recovered]` 此目录保存重建的 Novint Falcon 支持代码，所有映像均不编译它。所有者已决定停止支持 Falcon（[议题 #17](https://github.com/kr4uzi/OpenBF2/issues/17)），代码留在此处供参考。后来 Windows 为支持 PunkBuster 重新发布了 x86 客户端，其中 Falcon 仍已归档。若恢复相关集成，x86 客户端就能重新加载该 32 位 DLL（见“恢复支持”一节）。

<a id="what-it-was"></a>

## 原有功能

原版 `BF2.exe` 通过厂商 SDK `NovintHFX.dll` 驱动三自由度触觉控制器 Novint Falcon。原版静态导入该 DLL，因此即使未连接 Falcon，也需要该 DLL。游戏主要在两处使用它。

- **输入设备。** `FalconDevice` 是 DirectInput 设备管理器的 `IDFFalcon` 设备（`IAdvancedInputDevice`，27 个槽位，无析构函数槽位）。它轮询位置与按钮，在菜单中移动指针（`g_falconMouseMode`）。游戏中它维持一个“控制盒”弹簧效果，每次置位 `g_falconControlBoxDirty` 时根据 `HapticSettings` 重新创建。
- **力反馈。** 游戏侧约有 140 行代码创建并更新 HFX 效果，包括摄像机的 `ShakeForce`、士兵及载具的 `CraftPhysics`、士兵的 `Recoil`、武器/士兵/装备包的 `RecoilPunch` 和 `Damage` 包络。在进入菜单、死亡、使用自由摄像机以及进出载具时，这些代码还会将六个持续效果归零。

`HapticSettings`（`Haptic.con`、菜单的力反馈页和档案文件）属于原版档案数据，**没有**归档，仍按原版逻辑加载、保存和应用。士兵切换控制盒配置的逻辑（`Game/Objects/Game/SoldierHapticProfile.cpp` 中的 `applyHapticProfile` 和 `hapticProfileForEntered`）也保留了，因为它会写入 `HapticSettings`。

`NovintHFX.dll` 只有 32 位版本。原生 x64 客户端（[议题 #7](https://github.com/B2BF/OpenBF2/issues/7)）始终无法加载它。macOS 和 Linux 客户端从未支持 Falcon。

<a id="retail-addresses-bf2exe-150"></a>

## 原版地址（BF2.exe 1.50）

| 项目 | 地址 |
| --- | --- |
| `FalconDevice::~FalconDevice` | `0x6A50D0` |
| `FalconDevice::updateCurrentState` | `0x6A52A0`（ELF `0x8499C80`，编译时已移除采样循环） |
| `g_falconDevice` | `ds:0xA03940` |
| `g_falconMouseMode`（初始为 1） | `ds:0x978FC4` |
| `g_falconControlBoxDirty`（初始为 true） | `ds:0x978FC8` |
| 六个力反馈效果 `g_hapticForceTargets` | `ds:0x9EBEC8`、`0x9EBECC`、`0x9EBF00`、`0x9EBF04`、`0x9EBF08`、`0x9EBF0C` |
| 控制盒效果、采样缓冲区 | `ds:0xA03944`、`ds:0xA03918` |
| SDK 构造函数完成后写入 `FalconControlBoxParams` 虚表 | `0x6A58A1`（虚表 `0x9116E0`） |
| `MainMenuLogic::activate` 将力归零 | `0x4A3490..0x4A3535` |
| `Camera::handleUpdate` ShakeForce | `0x5A3F4F..0x5A41D7` |
| `Soldier` 构造函数 / `onExit` / `onEnter` 切换控制盒 | `0x5AC764..0x5AC90B`、`0x5AB5E6..0x5AB83A`、`0x5ACC99..0x5ADE14` |
| `Soldier::handlePlayerInput` Recoil / CraftPhysics | `0x5AE335..0x5AE72B`, `0x5AECE8..0x5AF3F6` |
| `PlayerControlObject::handleUpdate` CraftPhysics | `0x5FAC8C..0x5FBCDB` |
| `GenericFireArm::postFire` 装备包的 RecoilPunch | `0x5E2A98..0x5E2CDA` |
| `SoldierBasedRecoilComp::postFire` RecoilPunch | `0x609318..0x609690` |
| `WeaponBasedRecoilComp::postFire` RecoilPunch | `0x60A077..0x60A4FE` |
| `GameLogicDamage::serverGiveDamage` 的 Damage 包络 | `0x5E6566..0x5E66A2` |
| `GameLogic` 击杀逻辑末尾将力归零 | `0x4ED60B..0x4ED6C2` |
| `FreeCamera::handlePlayerInput` 将力归零 | `0x63EC73..0x63ED26` |
| `BF2Engine::renderMenu` 鼠标模式 | `0x40BD44..0x40BD57` |

更多地址见归档源码中的注释。

<a id="contents"></a>

## 目录内容

保留各文件相对于 `Code/BF2`（源码）和 `Code/Tests`（检查）的原路径。

| 文件 | 原用途 |
| --- | --- |
| `IO/Input/FalconDevice.h`, `FalconDevice.cpp` | 设备、效果实现和全局变量 |
| `IO/Input/FalconHaptics.h` | 供游戏调用的效果辅助函数 |
| `External/NovintHFX/NovintHFX.h`, `NovintHFX.def` | SDK ABI 头文件及 x86 导入库定义 |
| `Game/Objects/Game/SoldierHapticForces.h`, `.cpp` | 为 `SoldierHapticProfile` 提供力反馈输入（`HapticWeaponAccess`、`updateSoldierRecoilForce`、`updateSoldierCraftPhysics`、`updateVehicleCraftPhysics`） |
| `Tests/falcon_update_runtime.cpp`, `Tests/novint_fake/windows.h` | `bf2_falcon_update_check`（Mac，模拟 SDK） |
| `Tests/falcon_device_runtime.cpp`, `.cmd` | 在 MSVC x86 下对照原版 DLL 检查 |
| `Tests/falcon_vtable_restore.cmd` | 用 MSVC 检查 SDK 构造函数执行后本地虚表的写入 |
| `Tests/msvc_x86_layout/novint_x86_layout.cpp`, `include/windows.h` | `bf2_novint_msvc_x86_layout`（clang，MSVC x86 ABI） |
| `Tests/soldier_haptic_profile_runtime.cpp` | 原来的 `bf2_soldier_haptic_profile_check`，含力反馈输入检查（现行检查保留配置切换部分） |

<a id="what-replaced-it"></a>

## 归档后的行为

各调用点现在的行为与原版具备 `NovintHFX.dll` 但未连接 Falcon 时相同。`FalconDevice::init` 失败，`g_falconDevice` 保持为空，各效果辅助函数在检查空指针时返回。由于全局变量仅由 `FalconDevice` 读取，相关写入也已移除。每个调用点都有注释指向本文。

| 位置 | 现状 |
| --- | --- |
| `IO/Input/DX8InputDeviceManager.cpp` `open` | 不再打开 `IDFFalcon`，其标志位一直为零（与 `NativeInputDeviceManager` 相同） |
| `Menu/MainMenuLogic.cpp` `activate` | 不写鼠标模式，不执行力归零 |
| `Menu/BetweenRoundsLogic.cpp` `activate`, `Menu/BF2HudManagerInit.cpp`, `Menu/BF2HudManagerUpdate.cpp` `update`, `Game/Main/BF2Engine.cpp` `renderMenu` | 不写鼠标模式 |
| `Game/Objects/Game/Soldier.cpp` 构造函数、`onExit`、`onEnter` | 仅调用 `applyHapticProfile`（不设置脏标记，不执行归零） |
| `Game/Objects/Game/Soldier.cpp` `handlePlayerInput` (Recoil, CraftPhysics) | 已移除 |
| `Game/Objects/Game/PlayerControlObject.cpp` `handleUpdate` (CraftPhysics) | 已移除 |
| `Game/Objects/Base/Camera.cpp` `handleUpdate` (ShakeForce) | 已移除，与 ELF 一致 |
| `Game/Objects/Base/FreeCamera.cpp` `handlePlayerInput` | 不执行力归零 |
| `Game/Objects/Weapons/GenericFireArm.cpp`, `RecoilComponents/SoldierBasedRecoilComp.cpp`, `WeaponBasedRecoilComp.cpp` `postFire` (RecoilPunch) | 已移除 |
| `Game/GameLogic/GameLogicDamage.cpp` (Damage) | 仍计算注视方向输入，与 ELF 一致，不产生力反馈效果 |
| `Game/GameLogic/GameLogic.cpp` 击杀逻辑末尾 | 不执行力归零 |
| `Game/Main/BF2ClientSeams.h` | 移除 `g_hapticForceTargets` |
| `Code/Tests/camera_shake_runtime.cpp`、`hud_lifecycle_runtime.cpp`、`client_startup_runtime.cpp`、`input_dx8_module_runtime.cpp` 及 DX8 输入的 `.cmd` 检查 | 不再检查 Falcon 预期值，不链接 `NovintHFX.lib` |
| `Game/Objects/Weapons/GenericFireArm.h` | 移除友元 `HapticWeaponAccess` |

`Menu/BF2HudManagerInput.cpp`（绝对位置指针）和 `Game/Main/BF2FrameInterpolator.cpp`（摄像机插值）中的通用 `IDFFalcon` 查询仍保留。现在它们始终找不到设备，走原版无 Falcon 的分支。原版控制映射和档案使用 `IDFFalcon`/`IDTFalcon` 枚举值、控制设置名 `CONTROLLER_IDFFalcon` 及控制映射词元，因此保留这些名称。

所有映像都不再导入 `NovintHFX.dll`，所有构建都不再暂存它（包括 x86 和 x64 的客户端及编辑器）。

<a id="restoring"></a>

## 恢复支持

1. 用 `git revert` 撤销提交 “Archive the Novint Falcon integration”。也可以将上面列出的文件移回原路径，并按表恢复各调用点。
2. 在 Windows x86 上，恢复根目录 `CMakeLists.txt` 中的导入库及暂存步骤（`bf2_novint_imports`、`lib /def:NovintHFX.def /machine:x86` 和复制 `NovintHFX.dll`），并恢复 `Code/Tools/BF2Editor/CMakeLists.txt` 中的对应配置。将 `FalconDevice.cpp` 重新加入客户端源码清单、`Code/Build/build.cmd` 和 `Code/Tests/syntaxcheck.cmd`。
3. 只有 x86 客户端可加载这个 32 位 DLL。对于 x64 或 macOS，议题 #17 提出基于 libnifalcon 构建 64 位 `NovintHFX` 替代实现的方案，调校时需有一台能正常使用的 Falcon。
