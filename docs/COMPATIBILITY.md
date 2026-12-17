# 设备支持与兼容性

**简体中文** · [English](COMPATIBILITY_EN.md) · [返回首页](../README.md)

**v0.1.0 仅支持小米空气净化器 2 的 `zhimi.airpurifier.m1`。** 同一商品名可能对应不同型号。扫码列表和手动绑定都会校验完整型号，未适配的机型不会收到调速指令。

## 怎么判断自己的设备能不能用

1. 在米家中确认净化器在线。AirCapsule 的扫码入口目前读取中国大陆区账号下的设备。
2. 扫码后选择对应设备。程序会通过局域网再核对型号、MAC 地址和当前状态。
3. 如果列表为空，先核对米家账号、地区和型号。请勿通过改写标识绕过检查。手动连接使用相同的型号限制。

## 型号对照

下面列出公开资料能确认的部分型号。「待验证」和「需适配」均表示**当前版本不可用**。

| 产品 | 设备标识 | AirCapsule v0.1.0 |
| --- | --- | --- |
| 空气净化器 2（mini） | `zhimi.airpurifier.m1` | **支持，已真机验证** |
| 空气净化器 2（FJY4006CN） | `zhimi.airpurifier.v2` | 同类控制接口，待验证 |
| 空气净化器 mini | `zhimi.airpurifier.m2` | 同类控制接口，待验证 |
| 2S | `zhimi.airpurifier.mc1` | 同类控制接口，待验证 |
| Pro | `zhimi.airpurifier.v6`、`zhimi.airpurifier.v7` | 同类控制接口，待验证 |
| Super / Super 2 | `zhimi.airpurifier.sa1`、`zhimi.airpurifier.sa2` | 同类控制接口，待验证 |
| 3 / 3H | `zhimi.airpurifier.ma4`、`zhimi.airpurifier.mb3` | 需适配 MIoT |
| 3C | `zhimi.airpurifier.mb4`、`zhimi.airp.mb4a` | 需适配 MIoT |
| Pro H | `zhimi.airpurifier.va1`、`zhimi.airpurifier.vb2` | 需适配 MIoT |
| 4 | `zhimi.airp.mb5`、`zhimi.airp.mb5a` | 需适配 MIoT |
| 4 Pro | `zhimi.airp.va2`、`zhimi.airp.vb4` | 需适配 MIoT |
| 4 Lite | `zhimi.airp.rmb1` | 需适配 MIoT |
| 其他机型及更新系列 | 未逐一核对 | 未支持 |

## 为什么不能只按代数判断

AirCapsule 当前通过 miIO 的 `get_prop` 读取状态，使用 `set_mode` 和 `set_level_favorite` 调档。即使同样支持这些指令，收藏档位范围、转速反馈和恢复行为也要在对应设备上核实。部分新机型使用 MIoT 属性，连收藏档位的服务和属性编号也因机型而异。

m1 的实测覆盖了局域网读取、渐进升降档、完整五分钟定时、提前停止、托盘隐藏及恢复自动模式。实际转速反馈存在延迟。此处记录的是 AirCapsule 的验证范围。

型号名称参考 [Home Assistant 的 Xiaomi Home 设备列表](https://www.home-assistant.io/integrations/xiaomi_miio/)。控制接口分组参考 python-miio 的 [传统 miIO 实现](https://github.com/rytilahti/python-miio/blob/9a00e0888ef85f8d8d84888cabd9e46d1b0a18df/miio/integrations/zhimi/airpurifier/airpurifier.py) 和 [MIoT 属性映射](https://github.com/rytilahti/python-miio/blob/9a00e0888ef85f8d8d84888cabd9e46d1b0a18df/miio/integrations/zhimi/airpurifier/airpurifier_miot.py)。

## 希望适配其他机型？

欢迎[提交设备支持请求](https://github.com/NicePlayer222/AirCapsule/issues/new?title=Device%20support%3A%20)。请提供商品名、型号标识、米家地区和固件版本。不要提交登录二维码、设备令牌、账号、IP、MAC、序列号或未脱敏的日志。
