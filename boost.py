import ipaddress
import os
import re
import time
from pathlib import Path

import miio_lan
import vault

DATA = Path(os.environ["LOCALAPPDATA"]) / "AirCapsule"
TITLE = "AirCapsule · 净化器"
LEVEL = 10
DURATION = 300
address = None


def connect():
    return miio_lan.MiioDevice(address, vault.read(), timeout=1.3)


def status(d):
    s = d.status()
    if s.get("power") not in ("on", "off") or not s.get("mode"):
        raise ValueError("Missing state")
    return s


def confirm(d, check):
    for delay in (0.25, 0.5, 1):
        time.sleep(delay)
        s = status(d)
        if check(s):
            return s
    raise RuntimeError("Device did not confirm")


def setup(settings, force=False):
    global address
    from PySide6.QtWidgets import (
        QDialog,
        QDialogButtonBox,
        QFormLayout,
        QLineEdit,
        QMessageBox,
    )

    address = settings.value("address", "")
    if not force and address and vault.path.exists():
        return True
    from pairing import PairDialog

    picker = PairDialog()
    if picker.exec():
        _, _, mac, token = picker.items[picker.devices.currentIndex()]
        try:
            bind(settings, picker.ip.text().strip(), token, mac)
            return True
        except Exception:
            QMessageBox.warning(None, "验证未通过", "请检查设备地址和局域网连接，旧绑定未被替换。")
            return False
        finally:
            picker.items.clear()
    if not picker.manual:
        return False
    dialog = QDialog()
    dialog.setWindowTitle("AirCapsule · 连接净化器")
    form = QFormLayout(dialog)
    ip = QLineEdit(address)
    key = QLineEdit()
    key.setEchoMode(QLineEdit.Password)
    key.setPlaceholderText("32 位十六进制设备令牌")
    form.addRow("局域网 IPv4", ip)
    form.addRow("miIO Token", key)
    from PySide6.QtWidgets import QLabel

    form.addRow(QLabel("连接成功后，令牌由 Windows DPAPI 加密保存在本机。"))
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    form.addRow(buttons)
    while dialog.exec():
        try:
            bind(settings, ip.text().strip(), key.text().strip())
            return True
        except Exception:
            QMessageBox.warning(
                dialog,
                "无法连接",
                "请检查局域网地址、设备令牌和型号。仅支持小米空气净化器 2 (m1)。",
            )
    return False


def bind(settings, ip, token, mac=None):
    global address
    host = ipaddress.IPv4Address(ip)
    if not any(
        host in ipaddress.IPv4Network(net)
        for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
    ):
        raise ValueError()
    if not re.fullmatch("[0-9A-Fa-f]{32}", token):
        raise ValueError()
    d = miio_lan.MiioDevice(str(host), token, timeout=1.3)
    info = d.info()
    if info.get("model") != "zhimi.airpurifier.m1":
        raise ValueError()
    if mac and info.get("mac", "").lower().replace("-", ":") != mac.lower().replace("-", ":"):
        raise ValueError()
    status(d)
    vault.store(token)
    address = str(host)
    settings.setValue("address", address)
    settings.sync()
