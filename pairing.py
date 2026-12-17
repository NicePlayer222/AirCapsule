"""Pair one supported purifier. QR images and cloud responses stay in memory."""

import threading
from queue import Queue

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from xiaomi_qr import XiaomiCloudConnector


class PairDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AirCapsule · 米家扫码连接")
        self.setFixedWidth(400)
        self.setStyleSheet("""
        QDialog {background:#f5f4ff;}
        QLabel {color:#333051;font:14px 'Microsoft YaHei UI';}
        QLabel#title {font:bold 21px 'Microsoft YaHei UI';color:#292449;}
        QLabel#qr {background:#fff; border-radius:18px;}
        QPushButton {padding:9px 15px;border-radius:13px;background:#e7e4fc;color:#40347d;}
        QPushButton#primary {background:#6445db;color:white;}
        QComboBox,QLineEdit {background:white;color:#202035;padding:8px;}
        """)
        self.manual = False
        self.items = []
        self.cancel = threading.Event()
        self.events = Queue()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)
        title = QLabel("用米家 App 扫码连接")
        title.setObjectName("title")
        layout.addWidget(title)
        layout.addWidget(QLabel("中国大陆区  ·  小米空气净化器 2"))
        self.qr = QLabel("正在加载二维码…")
        self.qr.setObjectName("qr")
        self.qr.setFixedSize(252, 252)
        self.qr.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.qr, 0, Qt.AlignCenter)
        self.message = QLabel("打开米家「扫一扫」，扫码并在手机上确认登录。请勿转发登录二维码。")
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.devices = QComboBox()
        self.ip = QLineEdit()
        self.ip.setPlaceholderText("净化器局域网 IPv4 地址")
        for widget in (self.devices, self.ip):
            layout.addWidget(widget)
            widget.hide()
        self.devices.currentIndexChanged.connect(self.select)
        note = QLabel(
            "登录后读取设备列表，仅在本机加密保存所选净化器的设备令牌。无需输入小米账号密码。"
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        row = QHBoxLayout()
        manual = QPushButton("手动连接")
        manual.clicked.connect(self.fallback)
        self.go = QPushButton("刷新二维码")
        self.go.setObjectName("primary")
        self.go.clicked.connect(self.next_step)
        row.addWidget(manual)
        row.addWidget(self.go)
        layout.addLayout(row)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(150)
        self.finished.connect(self.close_session)
        self.refresh()

    def close_session(self, *args):
        self.cancel.set()
        self.timer.stop()
        self.qr.clear()

    def fallback(self):
        self.manual = True
        self.reject()

    def next_step(self):
        if self.items:
            self.accept()
        else:
            self.refresh()

    def select(self, i):
        if i >= 0:
            self.ip.setText(self.items[i][1])

    def refresh(self):
        self.cancel.set()
        stop = self.cancel = threading.Event()
        events = self.events = Queue()
        self.qr.setText("正在加载二维码…")

        def worker():
            client = XiaomiCloudConnector()
            try:
                image = client.image()
                if stop.is_set():
                    return
                events.put(("image", image))
                if not client.authorize(stop):
                    events.put(("error", "二维码已失效，请刷新后重试。"))
                    return
                if stop.is_set():
                    return
                events.put(("signed", None))
                devices = list(client.purifiers(stop))
                if not stop.is_set():
                    events.put(("devices", devices))
            except Exception:
                events.put(("error", "连接失败，请检查网络或改用手动连接。"))
            finally:
                client._session.close()

        threading.Thread(target=worker, daemon=True).start()

    def poll(self):
        while not self.events.empty():
            event, data = self.events.get()
            if event == "image":
                image = QPixmap()
                if not image.loadFromData(data):
                    self.qr.setText("二维码加载失败，请刷新。")
                    continue
                self.qr.setPixmap(
                    image.scaled(228, 228, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                )
            elif event == "signed":
                self.qr.setText("已登录，正在查找净化器…")
            elif event == "error":
                self.qr.setText(data)
            elif event == "devices":
                if not data:
                    self.qr.setText("未找到支持的净化器。\n请确认账号和米家地区。")
                    continue
                self.items = data
                self.qr.hide()
                self.message.setText("选择要绑定的净化器。若地址不正确，请按米家「网络信息」填写。")
                for name, ip, mac, _ in data:
                    self.devices.addItem(f"{name}  ·  {mac[-5:]}")
                self.devices.show()
                self.ip.show()
                self.go.setText("验证并连接")
                self.adjustSize()
