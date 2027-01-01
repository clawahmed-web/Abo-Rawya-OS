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
        # The title bar takes the window's direction instead of forcing one, so an
        # English window puts the name on the left and the buttons on the right.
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

        The digits follow the interface language like every other word in the
        window: an Arabic window shows ٩:٠٥ ص, not 9:05 AM. The island's clock
        already reads that way at the same size, so one window is not allowed two
        clock styles.
        """
        self.clock.setText(chrome.clock_text(datetime.datetime.now()))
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

    def set_picture(self, pixmap):
        """Put a picture behind the window (a test or the desktop chooser does this)."""
        self._pixmap = QPixmap(pixmap) if pixmap is not None else None
        self.update()

    def picture(self):
        """The wallpaper as it is drawn in this window, or None when there is none.

        The glass asks for this: what it blurs has to be the pixels the window
        actually paints behind the panel, not some other copy of the picture.
        """
        if self._pixmap is None or self._pixmap.isNull() or self.width() <= 0:
            return None
        fit = chrome.cover_fit((self._pixmap.width(), self._pixmap.height()),
                               (self.width(), self.height()))
        return self._pixmap.scaled(fit["size"][0], fit["size"][1],
                                   Qt.AspectRatioMode.IgnoreAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation)

    def paintEvent(self, event):
        painter = QPainter(self)
        if self._pixmap is None or self._pixmap.isNull():
            return  # nothing painted: the desktop behind the window shows through
        fit = chrome.cover_fit((self._pixmap.width(), self._pixmap.height()),
                               (self.width(), self.height()))
        scaled = self._pixmap.scaled(fit["size"][0], fit["size"][1],
                                     Qt.AspectRatioMode.IgnoreAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
        painter.drawPixmap(fit["offset"][0], fit["offset"][1], scaled)


class Backdrop(QWidget):
    """The window's own glass: a rounded, translucent layer behind everything."""

    def __init__(self, radius=16, parent=None):
        super().__init__(parent)
        self._radius = radius
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(*chrome.glass_color("backdrop")))
        painter.drawRoundedRect(self.rect(), self._radius, self._radius)


class ChromeWindow(QWidget):
    """A frameless window: wallpaper behind, title bar on top, content between."""

    def set_page(self, page):
        """Name the page in the title bar: the title follows the page it shows."""
        self._page_name = page or ""
        self.title_bar.title.setText(chrome.title_for(self._app_name, self._page_name))
        return self.title_bar.title.text()

    def __init__(self, app_name, page="", picture=None, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        # Real transparency, not a pale fill: the window paints no background of
        # its own, so what is behind it (the desktop) is what you see through the
        # glass layers. Windows also wants a blur-behind call for acrylic; that is
        # in `enable_blur_behind` and is not available on every platform.
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        # The language decides the direction of the whole window, not just the words:
        # title, window buttons, scrollbars and column order all follow it.
        import localization
        right_to_left = localization.load_language() == "ar"
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if right_to_left
                                else Qt.LayoutDirection.LeftToRight)
        self._app_name = app_name
        self._page_name = page
        self.backdrop = Backdrop(parent=self)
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
        self.backdrop.setGeometry(0, 0, self.width(), self.height())
        self.backdrop.lower()
        super().resizeEvent(event)


def enable_blur_behind(window):
    """Ask Windows for real backdrop blur behind the window.

    Returns True only when the call was made and the platform accepted it. Every
    other platform returns False and the window keeps its plain translucency, so
    a caller can say which of the two it got instead of guessing.
    """
    if window is None:
        raise ValueError("Blur needs a window")
    try:
        import ctypes

        class _Policy(ctypes.Structure):
            _fields_ = [("AccentState", ctypes.c_int), ("AccentFlags", ctypes.c_int),
                        ("GradientColor", ctypes.c_uint), ("AnimationId", ctypes.c_int)]

        class _Data(ctypes.Structure):
            _fields_ = [("Attribute", ctypes.c_int), ("Data", _Policy),
                        ("SizeOfData", ctypes.c_size_t)]

        accent = _Data()
        accent.Attribute = 19  # ACCENT_ENABLE_ACRYLICBLURBEHIND
        accent.Data.AccentState = 4
        accent.Data.AccentFlags = 2
        accent.Data.GradientColor = 0x0A0F1E32
        accent.SizeOfData = ctypes.sizeof(accent)
        handle = int(window.winId())
        for attribute in (19, 20):  # try the window, then the policy variant
            answer = ctypes.windll.user32.SetWindowCompositionAttribute(
                handle, ctypes.byref(accent)) if attribute == 19 else 0
            if answer:
                return True
        return False
    except (AttributeError, OSError, ValueError):
        return False
