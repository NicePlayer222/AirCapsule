# AirCapsule · 净化胶囊

**简体中文** · [English](README_EN.md)

[![Latest release](https://img.shields.io/github/v/release/NicePlayer222/AirCapsule?color=7156D9)](https://github.com/NicePlayer222/AirCapsule/releases/latest)
[![Release downloads](https://img.shields.io/github/downloads/NicePlayer222/AirCapsule/total?color=3866AC)](https://github.com/NicePlayer222/AirCapsule/releases)
[![Windows x64](https://img.shields.io/badge/platform-Windows%20x64-1674BA)](https://github.com/NicePlayer222/AirCapsule/releases/latest)
[![MIT License](https://img.shields.io/badge/license-MIT-8651AA)](LICENSE)

[**下载 Windows x64 免安装包**](https://github.com/NicePlayer222/AirCapsule/releases/download/v0.1.0/AirCapsule-v0.1.0-windows-x64.zip)　·　[最新版本](https://github.com/NicePlayer222/AirCapsule/releases/latest)　·　[设备支持与型号对照](docs/COMPATIBILITY.md)

在 Windows 桌面点一下，让小米空气净化器 2 提高风量。到点自动回到米家自动模式，也可以随时提前结束。

![从上到下为月光紫、霓虹夜、日落橘、薄荷绿。左列为待机，右列为运行中。](docs/themes.png)

## 快速开始

**目前仅支持小米空气净化器 2（`zhimi.airpurifier.m1`）。** 购买名称相同的机器也可能有不同的型号标识，详见[设备支持页](docs/COMPATIBILITY.md)。

1. 在 [Releases](https://github.com/NicePlayer222/AirCapsule/releases/latest) 的 Assets 中下载 `AirCapsule-v0.1.0-windows-x64.zip`，免装 Python。
2. 将 ZIP **完整解压**到本地文件夹，保留旁边的 `_internal` 目录。双击 `AirCapsule.exe`。
3. 首次使用按下方说明扫码。默认抽风 5 分钟，右键托盘图标可更改时长与配色。

首版使用 Windows 11 x64 验证，未进行代码签名。可用 PowerShell 的 `Get-FileHash .\AirCapsule-v0.1.0-windows-x64.zip -Algorithm SHA256` 与发布页校验值对比。

## 为什么做这个小工具

家里有一台小米空气净化器 2。在房间里抽烟时，有时已经闻到很明显的烟味，净化器还在低速运转。也许是摆放位置的影响，也许和传感器用了很多年有关，具体原因没有确定。

想临时加大风量时，打开米家调档很容易，难的是过几分钟还记得调回来。于是有了这枚桌面胶囊。按一下，风量逐步升高，圆环显示还剩多久。等倒计时结束，它会降速，把控制权交回自动模式。

这个工具只控制风量，不检测烟雾，也不能判断空气是否已经净化完毕。

## 米家扫码绑定，之后局域网控制

第一次使用，手机在米家 App 内确认登录即可。无需在电脑上填写小米账号、密码，也无需自己查找和复制 Token。已绑定的设备通常可以直接复用，电脑重启后重新打开程序即可。

<img src="docs/pairing.png" width="340" alt="米家扫码连接窗口，示例中的登录二维码已隐藏">

1. 先在手机米家 App 中添加净化器，确认能正常控制。扫码绑定目前支持**中国大陆区**。
2. 按快速开始或源码运行步骤启动 AirCapsule，电脑会显示小米登录二维码。
3. 打开手机米家 App 的「扫一扫」，扫描**自己电脑上**的二维码，核对登录提示并在手机上确认。请勿分享登录二维码。
4. 在电脑上选择净化器。多台同型号设备可对照米家「网络信息」里的 MAC 地址末尾。若 IP 地址缺失或已变化，按米家当前显示的局域网 IP 填写。
5. 点「验证并连接」。程序会核对型号、MAC 和设备状态，成功后显示胶囊。右键托盘图标可重新连接。

扫码时需要联网。程序通过小米账号服务临时取得登录会话，在本机读取家庭和设备列表，仅显示兼容的净化器。登录二维码、账号会话和云端设备列表不写入文件。程序使用 Windows DPAPI 加密保存所选设备的 miIO 令牌，IP 地址和界面偏好单独保存在本机。日常控制走局域网，无需持续登录云端。

若二维码过期，点击「刷新二维码」。若净化器重置、换网或令牌失效，重新绑定。扫码使用非官方适配的接口，可能随小米服务调整而变化。已有设备令牌的用户也可以选择「手动连接」，填写 IPv4 地址和 32 位十六进制 miIO Token。

## 从源码运行（可选）

- Windows 10/11，推荐 64 位 Python 3.12–3.14。开发与真机验证环境为 Windows 11、Python 3.14。
- 当前仅支持小米空气净化器 2（型号标识 `zhimi.airpurifier.m1`）。电脑和设备需要在同一可互访的局域网，使用 UDP 54321。
- 请勿同时运行其他会自动调档的程序。

下载并解压源码，在项目目录打开 PowerShell，执行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\AirCapsule.cmd
```

首次启动按上面的扫码步骤连接。以后双击 `AirCapsule.cmd` 即可。程序不会设置开机自启。

## 操作

| 操作 | 效果 |
| --- | --- |
| 点击左侧圆环、拨动右侧开关或按空格 | 开始抽风，再操作一次提前降速 |
| 拖动中间文字 | 移动面板，自动记住位置 |
| 点减号或按 Esc | 收到托盘，倒计时继续 |
| 单击托盘净化器图标 | 显示或收起面板 |
| 右键托盘图标 | 选择配色、时长、重新连接设备或退出 |

默认月光紫，另有霓虹夜、日落橘和薄荷绿。默认抽风 5 分钟，可选 1、3、5、10、15、20、30 分钟或自定义 1–120 分钟。改颜色立即生效，运行中改时长从下一次生效。

## 风量如何变化

正常低速起步时，约 12 秒内依次下发 1、2、4、6、8、9、10 档。最后 15 秒逐级降低，结束时返回自动模式。选择的时间包含这两段，改变总时长只影响中间的稳定运行时间。例如选 1 分钟，稳定段约 33 秒。设备报告的实际转速可能滞后。

- 通过收藏档位控制风量，目标为 10 档，程序限制最高下发 14 档。原收藏档位若高于 14，结束后不会重新写入该高档位。
- 启动前设备若已关机，会先开机。结束后保持开机并进入自动模式。
- 定时由电脑执行。请保持程序运行、电脑唤醒和局域网连通。若程序异常退出，再打开时会尝试恢复未完成的会话。恢复失败时请在米家手动切回自动模式。
- 配置和未完成的会话保存在 `%LOCALAPPDATA%\AirCapsule`。不要将这些文件上传至公开仓库或问题反馈区。

## 开发与致谢

在完成安装后运行 `.\.venv\Scripts\python.exe -m unittest -v`。测试使用模拟设备，不向真实设备发指令。

局域网通信模块 `miio_lan.py` 改编自 [WuY11111/purifier-bridge](https://github.com/WuY11111/purifier-bridge) 0.3.1，保留了[上游许可](LICENSE)，移除了扫描工具。界面使用 [PySide6](https://doc.qt.io/qtforpython-6/)，线条图标来自 [Lucide](https://lucide.dev/)，见[图标许可](glass/LICENSE)。字体使用系统本地字体，未分发字体文件。

扫码登录和云端设备列表读取改编自 [Piotr Machowski 的 Xiaomi-cloud-tokens-extractor](https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor)，见[原项目 MIT 许可](LICENSE.xiaomi-cloud)。AirCapsule 将扫码、设备筛选、局域网身份核验、加密保存和定时调速串成一套桌面操作流程。

本项目为独立开发的非官方工具，与小米公司无隶属关系。

## 开源许可

AirCapsule 采用 [MIT License](LICENSE) 开源。你可以使用、修改、分发和商用本项目。分发软件副本或其中的实质性部分时，请保留原有的版权声明和许可声明。

软件按现状提供，不附带任何担保。第三方组件各自适用的许可见上方「开发与致谢」。
