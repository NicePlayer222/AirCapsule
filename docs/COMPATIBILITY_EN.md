# Device compatibility

[简体中文](COMPATIBILITY.md) · **English** · [Back to the English README](../README_EN.md)

**AirCapsule v0.1.0 supports only the Mi Air Purifier 2 with model ID `zhimi.airpurifier.m1`.** Products with the same retail name can have different model IDs. Both QR and manual pairing check the exact ID before enabling fan control.

## Check your device

1. Confirm that Xiaomi Home can control the purifier. QR pairing currently reads devices in the Mainland China region.
2. Scan the code and select your device. AirCapsule verifies the model, MAC address and status over your local network.
3. If the list is empty, check the account, region and model. Manual pairing uses the same model check. Do not change the model ID to bypass it.

## Model list

This table covers selected models with published identifiers. **Only the first row is supported.** Similar control commands do not guarantee compatibility.

| Product | Model ID | AirCapsule v0.1.0 |
| --- | --- | --- |
| Mi Air Purifier 2 (mini) | `zhimi.airpurifier.m1` | **Supported and tested on hardware** |
| Mi Air Purifier 2 (FJY4006CN) | `zhimi.airpurifier.v2` | Similar interface, unverified |
| Mi Air Purifier mini | `zhimi.airpurifier.m2` | Similar interface, unverified |
| 2S | `zhimi.airpurifier.mc1` | Similar interface, unverified |
| Pro | `zhimi.airpurifier.v6`, `zhimi.airpurifier.v7` | Similar interface, unverified |
| Super / Super 2 | `zhimi.airpurifier.sa1`, `zhimi.airpurifier.sa2` | Similar interface, unverified |
| 3 / 3H | `zhimi.airpurifier.ma4`, `zhimi.airpurifier.mb3` | Requires MIoT integration |
| 3C | `zhimi.airpurifier.mb4`, `zhimi.airp.mb4a` | Requires MIoT integration |
| Pro H | `zhimi.airpurifier.va1`, `zhimi.airpurifier.vb2` | Requires MIoT integration |
| 4 | `zhimi.airp.mb5`, `zhimi.airp.mb5a` | Requires MIoT integration |
| 4 Pro | `zhimi.airp.va2`, `zhimi.airp.vb4` | Requires MIoT integration |
| 4 Lite | `zhimi.airp.rmb1` | Requires MIoT integration |
| Other models and newer series | Not individually reviewed | Unsupported |

## Why the exact model matters

AirCapsule uses the miIO command `get_prop` to read device status and `set_mode` and `set_level_favorite` to adjust airflow. Models that share these commands can still differ in their level ranges, RPM reporting and behavior when returning to Auto. Some newer purifiers use MIoT, where the service and property IDs for Favorite level vary by model.

Hardware testing on the m1 covered local status readings, gradual speed changes, a full five-minute cycle, early stopping, hiding the widget in the tray and returning to Auto. RPM readings can lag behind speed changes.

The model names come from the [Home Assistant Xiaomi Home device list](https://www.home-assistant.io/integrations/xiaomi_miio/). For the protocol groups, see python-miio's [legacy miIO implementation](https://github.com/rytilahti/python-miio/blob/9a00e0888ef85f8d8d84888cabd9e46d1b0a18df/miio/integrations/zhimi/airpurifier/airpurifier.py) and [MIoT mappings](https://github.com/rytilahti/python-miio/blob/9a00e0888ef85f8d8d84888cabd9e46d1b0a18df/miio/integrations/zhimi/airpurifier/airpurifier_miot.py).

## Request another model

[Open a device support request](https://github.com/NicePlayer222/AirCapsule/issues/new?title=Device%20support%3A%20) with the product name, model ID, Xiaomi Home region and firmware version. Omit login QR codes, tokens, account details, IP and MAC addresses, serial numbers and unredacted logs.
