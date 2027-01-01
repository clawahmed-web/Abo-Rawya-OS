"""The chrome as widgets: a title bar and a wallpaper layer behind the content.

Text, geometry and drawing only. No window is created here and no page logic is
touched: the shell puts these around whatever it already shows.
"""
import datetime

from PyQt6.QtCore import QPoint, QTimer, Qt
from PyQt6.QtGui import QColor, QPainter, QPen, QPixmap
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import app_chrome as chrome


class GlyphButton(QPushButton):
    """A window button that draws its own icon, so it never reads as an empty box."""

    ICON = QColor("#dbe4f7")
    HOVER = QColor(255, 255, 255, 28)
    DOWN = QColor(255, 255, 255, 46)

    def __init__(self, kind, parent=None):
        super().__init__(parent)
        if kind not in ("minimise", "maximise", "close"):
            raise ValueError("A window button is minimise, maximise or close")
        self.kind = kind
        self.setFixedSize(34, 26)
        self.setObjectName("WindowButton")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip({"minimise": "تصغير", "maximise": "تكبير", "close": "قفل"}[kind])

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self.underMouse():
            painter.fillRect(self.rect(), self.DOWN if self.isDown() else self.HOVER)
        pen = QPen(self.ICON, 1.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        x, y, w, h = 11, 8, 12, 10
        if self.kind == "close":
            painter.drawLine(x, y, x + w, y + h)
            painter.drawLine(x + w, y, x, y + h)
        elif self.kind == "minimise":
            painter.drawLine(x, y + h, x + w, y + h)
        else:
            painter.drawRect(x, y, w, h)


class TitleBar(QWidget):
    """App name, the page, a live clock and the three window buttons."""

    def __init__(self, app_name, page="", parent=None):
        super().__init__(parent)
        self.setObjectName("TitleBar")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setFixedHeight(chrome.bar_height(900))
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 6, 10, 6)
        row.setSpacing(10)
        self.title = QLabel(chrome.title_for(app_name, page))
        self.title.setObjectName("H2")
        row.addWidget(self.title)
        row.addStretch(1)
        self.clock = QLabel("")
        self.clock.setObjectName("Muted")
        row.addWidget(self.clock)
        self.buttons = {}
        for name in ("close", "maximise", "minimise"):
            button = GlyphButton(name)
            self.buttons[name] = button
            row.addWidget(button)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.tick)
        self._timer.start(20000)
        self.tick()
        self._press = None

    def tick(self):
        """Keep the clock live: it is read again, not remembered from build time.

        Latin digits on purpose: at this size the Arabic-Indic five (٥) reads as
        a zero (٠), and a clock nobody can read is worse than a Latin one.
        """
        self.clock.setText(chrome.clock_text(datetime.datetime.now(), arabic=False))
        return self.clock.text()

    def mousePressEvent(self, event):
        self._press = (event.globalPosition().x(), event.globalPosition().y())

    def mouseMoveEvent(self, event):
        if self._press is None or self.window() is None:
            return
        move = (event.globalPosition().x(), event.globalPosition().y())
        offset = chrome.drag_offset(self._press, move)
        window = self.window()
        window.move(window.pos() + QPoint(round(offset[0]), round(offset[1])))
        self._press = move

    def mouseReleaseEvent(self, event):
        self._press = None


class WallpaperLayer(QWidget):
    """A picture that covers the window behind everything else."""

    def __init__(self, picture=None, parent=None):
        super().__init__(parent)
        self._pixmap = QPixmap(picture) if picture else None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):
        painter = QPainter(self)
        if self._pixmap is None or self._pixmap.isNull():
            painter.fillRect(self.rect(), QColor("#101a2e"))
            return
        fit = chrome.cover_fit((self._pixmap.width(), self._pixmap.height()),
                               (self.width(), self.height()))
        scaled = self._pixmap.scaled(fit["size"][0], fit["size"][1],
                                     Qt.AspectRatioMode.IgnoreAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
        painter.drawPixmap(fit["offset"][0], fit["offset"][1], scaled)


class ChromeWindow(QWidget):
    """A frameless window: wallpaper behind, title bar on top, content between."""

    def __init__(self, app_name, page="", picture=None, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.wallpaper = WallpaperLayer(picture, self)
        self.title_bar = TitleBar(app_name, page, self)
        self.title_bar.buttons["close"].clicked.connect(self.close)
        self.title_bar.buttons["minimise"].clicked.connect(self.showMinimized)
        self.title_bar.buttons["maximise"].clicked.connect(self.showMaximized)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self.title_bar)
        self.body = QVBoxLayout()
        self.body.setContentsMargins(18, 14, 18, 18)
        outer.addLayout(self.body, 1)

    def resizeEvent(self, event):
        self.wallpaper.setGeometry(0, 0, self.width(), self.height())
        super().resizeEvent(event)
