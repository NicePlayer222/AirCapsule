import math
import queue
import sys
import threading
import time
from pathlib import Path

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    QRectF,
    QSettings,
    Qt,
    QTimer,
    QVariantAnimation,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication,
    QInputDialog,
    QMenu,
    QSystemTrayIcon,
    QWidget,
)

import boost as b
import breeze as m

P = Path(__file__).resolve().parent


def icon(name, color):
    return QSvgRenderer(
        (P / "glass" / (name + ".svg"))
        .read_bytes()
        .replace(b"currentColor", color.encode())
        .replace(b'width="2"', b'width="1.7"')
    )


# background stops, ink, secondary, accent, highlighted switch
THEMES = {
    "月光紫": ("#F6F4FF", "#BABDFF", "#211D4C", "#49436C", "#6046DD", "#9162F8"),
    "霓虹夜": ("#232144", "#191731", "#FCF8FF", "#D7CEF7", "#B7A1FF", "#FF71D6"),
    "日落橘": ("#FFF6E9", "#FFC4B1", "#45202E", "#79434C", "#CF4661", "#FF9658"),
    "薄荷绿": ("#F0FFFA", "#BCE7DE", "#13292E", "#365659", "#00896E", "#1DBF90"),
}


def tray_icon(theme):
    # Rounded purifier body, clean-air vents and status light.
    pix = QPixmap(128, 128)
    pix.fill(Qt.transparent)
    q = QPainter(pix)
    q.setRenderHint(QPainter.Antialiasing)
    q.setPen(Qt.NoPen)
    g = QLinearGradient(16, 0, 112, 128)
    g.setColorAt(0, QColor(THEMES[theme][5]))
    g.setColorAt(1, QColor(THEMES[theme][4]).darker(150))
    q.setBrush(g)
    q.drawRoundedRect(QRectF(4, 4, 120, 120), 34, 34)
    q.setBrush(QColor("#ffffff"))
    q.drawRoundedRect(QRectF(32, 23, 64, 82), 17, 17)
    q.setBrush(QColor(THEMES[theme][4]).darker(125))
    q.drawRoundedRect(QRectF(43, 35, 42, 9), 4.5, 4.5)
    q.drawEllipse(QPointF(64, 62), 9, 9)
    for x in (47, 58, 69, 80):
        q.drawEllipse(QPointF(x, 86), 3, 3)
    q.end()
    return QIcon(pix)


class Panel(QWidget):
    def __init__(self):
        super().__init__(None, Qt.Tool | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle(b.TITLE)
        self.setFixedSize(266, 78)
        self.setMouseTracking(True)
        self.setAccessibleName("空气净化器，空格切换，Esc 收到托盘")
        self.settings = QSettings(str(b.DATA / "panel.ini"), QSettings.IniFormat)
        self.minutes = max(1, min(120, int(self.settings.value("minutes", 5))))
        self.total = self.minutes * 60
        self.cancel = threading.Event()
        self.running = False
        self.exiting = False
        self.mode = "read"
        self.s = None
        self.busy = False
        self.error = False
        self.end = 0
        self.results = queue.Queue()
        self.phase = 0.0
        self.hover = False
        self.down = None
        self.drag = False
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(300)
        self.anim.setEasingCurve(QEasingCurve.InOutCubic)
        self.anim.valueChanged.connect(self.frame)
        self.tray = QSystemTrayIcon(self)
        theme = self.settings.value("theme", "月光紫")
        self.set_theme(theme if theme in THEMES else "月光紫")
        self.menu = QMenu()
        self.menu.addAction("显示面板", self.reveal)
        self.action = self.menu.addAction("读取中…", self.switch)
        self.menu.addSeparator()
        self.options()
        self.menu.addSeparator()
        self.quit_action = self.menu.addAction("退出", self.quit)
        self.menu.aboutToShow.connect(self.menu_state)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.activated)
        self.tray.show()
        self.tick = QTimer(self)
        self.tick.timeout.connect(self.pulse)
        self.tick.start(150)
        self.motion = QTimer(self)
        self.motion.timeout.connect(self.update)

        area = QApplication.primaryScreen().availableGeometry()
        self.move(area.right() - 298, area.top() + 80)
        pos = self.settings.value("position")
        if pos is not None and any(
            screen.availableGeometry().contains(self.rect().translated(pos))
            for screen in QApplication.screens()
        ):
            self.move(pos)
        self.reveal()

    def frame(self, v):
        self.phase = float(v if v is not None else self.running)
        self.update()

    def animate(self):
        self.anim.stop()
        self.anim.setStartValue(float(self.phase))
        self.anim.setEndValue(float(self.running))
        self.anim.start()

    def activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            if self.isVisible() and not self.isMinimized():
                self.fold()
            else:
                self.reveal()

    def reveal(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()
        if not self.busy:
            self.request(False)

    def fold(self):
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.hide()
        else:
            self.showMinimized()
        self.motion.stop()

    def closeEvent(self, e):
        e.ignore()
        self.fold()

    def menu_state(self):
        self.sync_options()
        self.action.setText(self.caption())
        self.action.setEnabled(not self.busy or (self.running and self.mode != "down"))
        self.quit_action.setText("恢复自动并退出" if self.running else "退出")

    def quit(self):
        if not self.busy:
            QApplication.quit()
            return
        self.exiting = True
        self.cancel.set()

    def switch(self):
        if self.running:
            self.cancel.set()
        elif not self.busy:
            self.request(not self.error)

    def request(self, run):
        if self.busy:
            return
        self.busy = True
        self.error = False
        self.running = run
        if run:
            self.total = self.minutes * 60
        self.mode = "up" if run else "read"
        self.cancel.clear()
        self.animate()

        def emit(stage, end, s):
            self.results.put((stage, end, s))

        def worker():
            try:
                s = m.cycle(self.cancel, emit, self.total) if run else m.recover(b.connect())
                emit("idle", 0, s)
            except Exception:
                emit("error", 0, None)

        threading.Thread(target=worker, daemon=True).start()

    def pulse(self):
        while not self.results.empty():
            self.mode, self.end, self.s = self.results.get()
            if self.mode in ("idle", "error"):
                self.running = self.busy = False
                self.error = self.mode == "error"
                self.animate()
                if self.error and m.receipt.exists():
                    self.tray.showMessage("净化器", "恢复未确认，将自动重试。请检查米家。")
                    QTimer.singleShot(10000, self.retry)
                elif self.exiting:
                    QApplication.quit()
            self.update()
        if self.isVisible() and not self.isMinimized() and self.busy:
            if not self.motion.isActive():
                self.motion.start(33)
        else:
            self.motion.stop()
        self.tray.setToolTip("净化器 · " + self.title_text() + " · " + self.caption())

    def retry(self):
        if self.error and not self.busy and m.receipt.exists():
            self.request(False)

    def title_text(self):
        if self.error:
            return "连接待确认"
        if self.running:
            n = max(0, math.ceil(self.end - time.monotonic())) if self.end else self.total
            return f"{n // 60:02d}:{n % 60:02d}"
        if self.busy:
            return "连接中"
        if self.s["power"] == "off":
            return "已关机"
        return {"auto": "自动模式", "favorite": "收藏模式", "silent": "睡眠模式"}.get(
            self.s["mode"], "已连接"
        )

    def caption(self):
        if self.error:
            return "点击重试"
        if self.running:
            if self.mode == "down":
                return "柔和降速"
            if self.mode == "up":
                return "渐进加速"
            return "抽风中 · 10 档"
        return "读取设备" if self.busy else f"抽风 {self.minutes} 分钟"

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.fold()
        elif e.key() in (Qt.Key_Space, Qt.Key_Return) and not e.isAutoRepeat():
            self.switch()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        pt = e.position()
        if pt.x() >= 230:
            self.fold()
        elif pt.x() <= 70 or pt.x() >= 158:
            self.down = pt
            self.drag = False
            self.anim.stop()
        else:
            self.windowHandle().startSystemMove()

    def moveEvent(self, e):
        if hasattr(self, "settings") and self.isVisible() and not self.isMinimized():
            self.settings.setValue("position", self.pos())

    def mouseMoveEvent(self, e):
        pt = e.position()
        self.hover = 158 <= pt.x() < 230
        self.setCursor(Qt.PointingHandCursor if pt.x() <= 70 or pt.x() >= 158 else Qt.SizeAllCursor)
        if self.down is not None and self.down.x() >= 158 and abs(pt.x() - self.down.x()) > 5:
            self.drag = True
            self.phase = max(0.0, min(1.0, (pt.x() - 183) / 26))
        self.update()

    def mouseReleaseEvent(self, e):
        if self.down is None:
            return
        self.down = None
        if self.rect().contains(e.position().toPoint()) and (
            not self.drag or (self.phase > 0.5) != self.running
        ):
            self.switch()
        self.animate()

    def leaveEvent(self, e):
        self.hover = False
        self.update()

    def set_theme(self, name):
        self.theme = name
        self.settings.setValue("theme", name)
        self.icons = [
            icon("wind", THEMES[name][4]),
            icon("fan", THEMES[name][4]),
            icon("minus", THEMES[name][3]),
        ]
        self.tray.setIcon(tray_icon(name))
        self.update()

    def duration(self, n):
        if n == 0:
            n, ok = QInputDialog.getInt(
                self, "抽风时长", "分钟（含加速和降速）", self.minutes, 1, 120
            )
            if not ok:
                return
        self.minutes = n
        self.settings.setValue("minutes", n)
        self.update()

    def configure(self):
        if not self.busy and b.setup(self.settings, True):
            self.request(False)

    def options(self):
        colors = self.menu.addMenu("配色")
        times = self.menu.addMenu("抽风时长")
        self.color_actions = {}
        self.time_actions = {}
        for name in THEMES:
            action = colors.addAction(name)
            action.setCheckable(True)
            action.triggered.connect(lambda checked=False, k=name: self.set_theme(k))
            self.color_actions[name] = action
        for n in (1, 3, 5, 10, 15, 20, 30, 0):
            action = times.addAction(f"{n} 分钟" if n else "自定义…")
            action.setCheckable(True)
            action.triggered.connect(lambda checked=False, k=n: self.duration(k))
            self.time_actions[n] = action
        self.config_action = self.menu.addAction("连接其他设备…", self.configure)
        self.time_menu = times

    def sync_options(self):
        for k, a in self.color_actions.items():
            a.setChecked(k == self.theme)
        for k, a in self.time_actions.items():
            a.setChecked(k == self.minutes or (k == 0 and self.minutes not in self.time_actions))
        self.time_menu.setTitle(
            f"抽风时长 · {self.minutes} 分钟" + ("（下次生效）" if self.running else "")
        )
        self.config_action.setEnabled(not self.busy and not m.receipt.exists())

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        light, shade, ink, sub, accent, hot = THEMES[self.theme]
        dark = self.theme == "霓虹夜"

        def fill(x, y, w, h, r, col):
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            p.drawRoundedRect(QRectF(x, y, w, h), r, r)

        def text(y, h, s, size, col, bold=False):
            numeric = ":" in s
            f = QFont()
            f.setFamilies(
                ["Bahnschrift", "Segoe UI Variable Display"]
                if numeric
                else ["MiSans", "Source Han Sans SC", "Noto Sans SC", "Microsoft YaHei UI"]
            )
            f.setPixelSize(size)
            f.setWeight(QFont.DemiBold if bold else QFont.Normal)
            f.setLetterSpacing(QFont.AbsoluteSpacing, 0.6 if bold else 0.2)
            p.setFont(f)
            p.setPen(QColor(col))
            p.drawText(QRectF(74, y, 94, h), Qt.AlignVCenter | Qt.AlignLeft, s)

        now = time.monotonic()
        a = self.phase
        # A single antialiased silhouette. Leave the shadowless exterior fully transparent.
        p.setCompositionMode(QPainter.CompositionMode_Source)
        p.fillRect(self.rect(), Qt.transparent)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        bg = QLinearGradient(10, 0, 235, 105)
        for t, base, opacity in ((0, shade, 232), (0.46, light, 234), (1, shade, 212)):
            c = QColor(base)
            c.setAlpha(opacity)
            bg.setColorAt(t, c)
        fill(1, 1, 264, 76, 38, bg)
        p.save()
        p.translate(39, 39)
        fill(-24, -24, 48, 48, 24, QColor(255, 255, 255, 22 if dark else 116))
        ring = QRectF(-24, -24, 48, 48)
        muted = QColor(accent)
        muted.setAlpha(58)
        p.setPen(QPen(muted, 2.6))
        p.drawEllipse(ring)
        if self.busy:
            grad = QLinearGradient(-22, -22, 22, 22)
            grad.setColorAt(0, QColor(hot))
            grad.setColorAt(1, QColor(accent))
            arc = QPen(grad, 3)
            arc.setCapStyle(Qt.RoundCap)
            p.setPen(arc)
            if self.end:
                p.drawArc(ring, 1440, -int(5760 * max(0, self.end - now) / self.total))
            else:
                p.drawArc(ring, int(now * 320 * 16), -1280)
        if self.running:
            p.rotate(now * 115 % 360)
        self.icons[int(self.running)].render(p, QRectF(-13, -13, 26, 26))
        p.restore()
        text(11, 31, self.title_text(), 22 if self.running else 17, ink, True)
        text(40, 23, self.caption(), 12, sub)
        g = QLinearGradient(166, 22, 226, 56)
        for t, color in ((0, accent), (1, hot)):
            off = QColor(sub)
            on = QColor(color)
            rgb = [round(v * (1 - a) + w * a) for v, w in zip(off.getRgb()[:3], on.getRgb()[:3])]
            g.setColorAt(t, QColor(*rgb, min(255, int(105 + 150 * a + 24 * self.hover))))
        fill(166, 22, 60, 34, 17, g)
        x = 169 + 26 * a
        fill(x, 26, 28, 28, 14, QColor(20, 15, 58, 40))
        fill(x, 25, 28, 28, 14, QColor("#ffffff"))
        self.icons[2].render(p, QRectF(233, 30, 18, 18))
        p.end()


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    name = "AirCapsule-" + Path.home().name
    client = QLocalSocket()
    client.connectToServer(name)
    if client.waitForConnected(300):
        client.disconnectFromServer()
        return
    server = QLocalServer()
    if not server.listen(name):
        return
    b.DATA.mkdir(parents=True, exist_ok=True)
    if not b.setup(QSettings(str(b.DATA / "panel.ini"), QSettings.IniFormat)):
        return
    panel = Panel()

    def show():
        server.nextPendingConnection().deleteLater()
        panel.reveal()

    server.newConnection.connect(show)
    app.exec()
    panel.tray.hide()


if __name__ == "__main__":
    main()
