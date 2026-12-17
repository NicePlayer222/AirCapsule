# AirCapsule

[简体中文](README.md) · **English**

[![Latest release](https://img.shields.io/github/v/release/NicePlayer222/AirCapsule?color=7156D9)](https://github.com/NicePlayer222/AirCapsule/releases/latest)
[![Release downloads](https://img.shields.io/github/downloads/NicePlayer222/AirCapsule/total?color=3866AC)](https://github.com/NicePlayer222/AirCapsule/releases)
[![Windows x64](https://img.shields.io/badge/platform-Windows%20x64-1674BA)](https://github.com/NicePlayer222/AirCapsule/releases/latest)
[![MIT License](https://img.shields.io/badge/license-MIT-8651AA)](LICENSE)

[**Download for Windows x64**](https://github.com/NicePlayer222/AirCapsule/releases/download/v0.1.0/AirCapsule-v0.1.0-windows-x64.zip) · [Latest release](https://github.com/NicePlayer222/AirCapsule/releases/latest) · [Device compatibility](docs/COMPATIBILITY_EN.md)

Give your Mi Air Purifier 2 a temporary boost from your Windows desktop. AirCapsule gradually increases airflow, shows the remaining time, and returns the purifier to Auto when the timer ends. You can finish early with a click.

![Moonlight Purple, Neon Night, Sunset Orange and Mint Green. Idle on the left, running on the right.](docs/themes.png)

## Quick start

**Only the Mi Air Purifier 2 with model ID `zhimi.airpurifier.m1` is supported.** Check the [model list](docs/COMPATIBILITY_EN.md) before downloading. The app interface is in Simplified Chinese. QR pairing currently supports the **Mainland China** region in Xiaomi Home.

1. Download `AirCapsule-v0.1.0-windows-x64.zip` from [Releases](https://github.com/NicePlayer222/AirCapsule/releases/latest). The Windows build includes Python.
2. Extract the entire ZIP. Keep the `_internal` folder next to `AirCapsule.exe`, then double-click the EXE.
3. Follow the pairing instructions below. Click the ring or switch to start a five-minute boost. Right-click the system tray icon to change the duration or theme.

The first release was tested on Windows 11 x64 and is unsigned. To verify the download, run `Get-FileHash .\AirCapsule-v0.1.0-windows-x64.zip -Algorithm SHA256` in PowerShell and compare the result with the checksum on the release page.

## Why I built it

Sometimes I could smell cigarette smoke in the room while my purifier was still running at low speed. I couldn't tell whether the placement or the age of the sensor had anything to do with it. Turning the fan up in Xiaomi Home was easy. Remembering to turn it back down was the tricky part.

AirCapsule handles the timing. It controls airflow only. It cannot detect smoke or tell you when the air is clean.

## Pair with Xiaomi Home

Pairing requires internet access. After pairing, the app controls the purifier over your local network. Keep the PC and purifier on the same network with UDP port 54321 reachable. Avoid running another fan controller at the same time.

<img src="docs/pairing.png" width="340" alt="Xiaomi Home pairing window with the login QR code hidden">

1. Add the purifier to Xiaomi Home (Mi Home) and check that you can control it from your phone.
2. Open AirCapsule. In Xiaomi Home, use **扫一扫** (Scan) to scan the code on **your own PC**. Review the sign-in request on your phone and confirm it. Keep the QR code private.
3. Select your purifier. If you have several, match the last digits of the MAC address under **网络信息** (Network information) in Xiaomi Home. If the IP address is missing or out of date, enter the current local IPv4 address.
4. Click **验证并连接** (Verify and connect). AirCapsule checks the model, MAC address and device status before showing the desktop widget.

If the code expires, click **刷新二维码** (Refresh QR code). If you already have a device token, choose **手动连接** (Manual connection) and enter the local IPv4 address and 32-character hexadecimal miIO token. QR sign-in uses an unofficial integration that may change with Xiaomi's services.

You don't need to type your Xiaomi account password into AirCapsule. It uses a temporary session to read your homes and devices and shows only compatible purifiers. It keeps the QR code, account session and cloud device list in memory. It saves the selected device token locally using Windows DPAPI encryption and stores the IP address and preferences separately.

Normally, you can reopen the app after a restart without scanning again. If you reset the purifier, change networks or lose access, right-click the tray icon and select **连接其他设备…** (Connect another device) to pair again.

## Run from source (optional)

On Windows 10 or 11, use 64-bit Python 3.12–3.14. Development and device testing used Windows 11 and Python 3.14. Open PowerShell in the project directory and run the following commands.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\AirCapsule.cmd
```

After the first pairing, double-click `AirCapsule.cmd` to launch. The app does not enable automatic startup.

## Controls

| Action | Result |
| --- | --- |
| Click the ring, toggle the switch or press Space | Start a boost or begin slowing down early |
| Drag the center text | Move the widget and save its position |
| Click the minus sign or press Esc | Hide the widget in the system tray while the timer continues |
| Click the tray icon | Show or hide the widget |
| Right-click the tray icon | Choose a theme (**配色**), duration (**抽风时长**), device or Exit (**退出**) |

Moonlight Purple is the default theme. Neon Night, Sunset Orange and Mint Green are also available. Theme changes apply immediately.

The default duration is 5 minutes. Choose 1, 3, 5, 10, 15, 20 or 30 minutes, or select **自定义…** (Custom) for any whole number from 1 to 120. Changes during a boost apply to the next run.

## How the timer works

From a low starting speed, AirCapsule steps through Favorite levels 1, 2, 4, 6, 8, 9 and 10 over about 12 seconds. It steps down during the last 15 seconds and returns to Auto. Both ramps count toward the total, so a one-minute boost holds the target for about 33 seconds. Reported RPM can lag behind level changes.

- The target is level 10. The app never requests a level above 14, even when restoring a previous Favorite setting.
- If the purifier is off, AirCapsule turns it on. It stays on in Auto after the boost.
- The PC runs the timer. Keep the app open, the PC awake and the network connected. If the app exits unexpectedly, it tries to recover the unfinished session when reopened. If recovery fails, switch to Auto in Xiaomi Home.
- Settings and unfinished session data live in `%LOCALAPPDATA%\AirCapsule`. Keep these files out of public repositories and issue reports.

## Development and credits

After installing the source dependencies, run `.\.venv\Scripts\python.exe -m unittest -v`. The tests use simulated devices.

- Local control adapts `miio_lan.py` from [WuY11111/purifier-bridge](https://github.com/WuY11111/purifier-bridge) 0.3.1, with network discovery removed. See the [upstream license](LICENSE).
- QR sign-in and device listing adapt [Piotr Machowski's Xiaomi-cloud-tokens-extractor](https://github.com/PiotrMachowski/Xiaomi-cloud-tokens-extractor). See its [MIT license](LICENSE.xiaomi-cloud).
- The interface uses [PySide6](https://doc.qt.io/qtforpython-6/) and [Lucide](https://lucide.dev/) icons under the [icon license](glass/LICENSE). Fonts come from your system.

AirCapsule is an independent project with no affiliation with Xiaomi.

## License

AirCapsule is distributed under the [MIT License](LICENSE). You may use, modify and distribute it, including commercially. Include the copyright and permission notices in all copies or substantial portions of the software.

The software is provided as is, without warranty. Third-party components retain their respective licenses.
