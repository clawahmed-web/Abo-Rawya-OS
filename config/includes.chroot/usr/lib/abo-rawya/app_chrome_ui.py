"""The chrome as widgets: a title bar and a wallpaper layer behind the content.

Text, geometry and drawing only. No window is created here and no page logic is
touched: the shell puts these around whatever it already shows.
"""
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QColor, QPainter, QPixmap
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import app_chrome as chrome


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
        self.clock = QLabel("٣:٤٥ م")
        self.clock.setObjectName("Muted")
        row.addWidget(self.clock)
        self.buttons = {}
        for name, label in (("close", "✕"), ("maximise", "▢"), ("minimise", "—")):
            button = QPushButton(label)
            button.setObjectName("WindowButton")
            button.setFixedSize(30, 26)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.buttons[name] = button
            row.addWidget(button)
        self._press = None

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
