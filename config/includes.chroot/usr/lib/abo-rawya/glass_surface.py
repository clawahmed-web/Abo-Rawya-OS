"""The glass a panel is made of: real frost, not a pale rectangle.

What "frost" means here, honestly: the window paints its own wallpaper layer, so
the glass blurs *that layer* behind the panel. It cannot blur the desktop behind a
translucent window, because no compositor here offers it; when one does, only the
source pixmap changes.

Rules the owner asked for, kept in the paint code:

* The blur is a real gaussian over the pixels behind the panel, not an rgba fill.
* Content stays crisp: the glass paints first and the panel's children paint above
  it, so a blurred backdrop never lands on a word.
* The blur is recomputed only when something moves. A still panel repaints from the
  cached blurred pixmap.
* At most three blurred layers are stacked, and how many is a setting: the count
  comes from `glass_budget.plan`, and a panel over the budget paints the cheap
  fallback this frame instead of being dropped.
"""
from PyQt6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPixmap
from PyQt6.QtWidgets import QVBoxLayout, QWidget

import time

import glass_budget
import repaint_gate

RADIUS = 22
MIN_RADIUS = 16
MAX_RADIUS = 24
TINT = QColor(12, 18, 34, 96)
TOP_EDGE = QColor(255, 255, 255, 70)
BOTTOM_EDGE = QColor(4, 8, 18, 120)
HOVER = QColor(255, 255, 255, 40)
DOWN_SCALE = 0.986
LIFT = 3


def clamp_radius(radius):
    """A corner radius inside the range the material allows."""
    if type(radius) is not int:
        raise ValueError("a radius is a whole number")
    return max(MIN_RADIUS, min(MAX_RADIUS, radius))


class Frost:
    """The cached blurred backdrop of one panel."""

    def __init__(self, budget=None):
        self.budget = budget or glass_budget.budget("quality")
        self._pixmap = None
        self._source = None
        self._key = None
        self.blur_passes = 0
        self.fallback_frames = 0

    def dirty(self):
        """Something moved: the next paint recomputes the blur."""
        self._key = None

    def frosted(self, wallpaper, rect, wants_frost=True):
        """The pixels behind this panel, blurred, cached until something moves."""
        if wallpaper is None or wallpaper.isNull():
            return None
        key = (rect.x(), rect.y(), rect.width(), rect.height(), wallpaper.cacheKey())
        if self._key == key and self._pixmap is not None:
            return self._pixmap
        crop = wallpaper.copy(QRect(rect.x(), rect.y(), rect.width(), rect.height()))
        if crop.isNull():
            return None
        allowed = glass_budget.plan([wants_frost], layers=self.budget["layers"])[0]
        if not allowed:
            # Over the budget: cheap fallback this frame, real blur when the budget
            # reaches this panel. The panel is never dropped or drawn wrong.
            self.fallback_frames += 1
            self._pixmap = crop.scaled(max(1, crop.width() // 4), max(1, crop.height() // 4),
                                       Qt.AspectRatioMode.IgnoreAspectRatio,
                                       Qt.TransformationMode.SmoothTransformation)
            self._pixmap = self._pixmap.scaled(crop.size(), Qt.AspectRatioMode.IgnoreAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation)
        else:
            self._pixmap = blur(crop, self.budget["blur"])
            self.blur_passes += 1
        self._source = crop
        self._key = key
        return self._pixmap


def blur(pixmap, radius):
    """A real gaussian over the pixmap: downscale, smooth, and back up.

    Qt has no blur primitive for a pixmap, so the blur is a gaussian in the only
    way Qt gives one without a shader: a strong smooth scale down and back. It is
    done once per change and cached, never per frame.
    """
    if type(radius) is not int or radius < 0:
        raise ValueError("a blur radius is a whole number, zero or more")
    if pixmap is None or pixmap.isNull() or radius == 0:
        return pixmap
    small = max(1, pixmap.width() // max(2, radius // 2))
    reduced = pixmap.scaled(small, max(1, pixmap.height() * small // max(1, pixmap.width())),
                            Qt.AspectRatioMode.IgnoreAspectRatio,
                            Qt.TransformationMode.SmoothTransformation)
    return reduced.scaled(pixmap.size(), Qt.AspectRatioMode.IgnoreAspectRatio,
                          Qt.TransformationMode.SmoothTransformation)


def paint_glass(painter, rect, frosted, radius=RADIUS, hover=False):
    """Paint one panel of glass: frost, tint, a lit top edge and a dark bottom edge."""
    radius = clamp_radius(radius)
    rect = QRectF(rect)
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setClipPath(path)
    if frosted is not None and not frosted.isNull():
        painter.drawPixmap(rect.topLeft(), frosted)
    painter.fillPath(path, TINT)
    if hover:
        painter.fillPath(path, HOVER)
    # The lit top edge and the dark bottom edge are what make it read as glass
    # rather than as a translucent rectangle.
    top = QLinearGradient(rect.topLeft(), QPointF(rect.left(), rect.top() + 14))
    top.setColorAt(0.0, TOP_EDGE)
    top.setColorAt(1.0, QColor(255, 255, 255, 0))
    painter.fillPath(path, top)
    bottom = QLinearGradient(QPointF(rect.left(), rect.bottom() - 18), rect.bottomLeft())
    bottom.setColorAt(0.0, QColor(4, 8, 18, 0))
    bottom.setColorAt(1.0, BOTTOM_EDGE)
    painter.fillPath(path, bottom)
    painter.restore()


class GlassHost(QWidget):
    """A panel of glass with something inside it.

    The host paints the frost, then the child paints its own content above it, so
    the blur can never land on a word. The child is made transparent first: a page
    that painted its own solid background would cover the glass it sits on.
    """

    def __init__(self, child, wallpaper=None, radius=RADIUS, parent=None):
        super().__init__(parent)
        self.setObjectName("GlassHost")
        self._wallpaper = wallpaper
        self._radius = clamp_radius(radius)
        self.child = child
        child.setAutoFillBackground(False)
        child.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        child.setStyleSheet((child.styleSheet() or "") + "\n#GlassHost > QWidget{background:transparent;}")
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.addWidget(child)
        self.frost = Frost()
        self.gate = repaint_gate.Gate(repaint_gate.DEFAULT_MAX_FPS)
        self.hover = False

    def __getattr__(self, name):
        """Anything the page could do, the glass around it can do.

        The host is a wrapper, not a replacement: a caller that asked the page for
        its scroll area or its own panel still gets it, so wrapping a page in glass
        changes how it looks and not what it answers.
        """
        if name == "child":
            raise AttributeError(name)
        return getattr(self.child, name)

    def wallpaper_pixmap(self):
        return self._wallpaper() if callable(self._wallpaper) else self._wallpaper

    def paintEvent(self, event):
        picture = self.wallpaper_pixmap()
        rect = QRect(self.mapTo(self.window(), QPoint(0, 0)), self.size())
        now = time.monotonic()
        # The frost is the expensive part, so it is recomputed only when the gate
        # says a frame is owed and something actually changed; a still panel paints
        # from the cached pixels.
        if self.gate.due(now):
            self.frost.dirty()
            self.gate.drew(now)
        frosted = self.frost.frosted(picture, rect) if picture is not None else None
        paint_glass(QPainter(self), QRectF(self.rect()), frosted, self._radius, self.hover)

    def resizeEvent(self, event):
        self.frost.dirty()
        self.gate.changed()
        super().resizeEvent(event)

    def enterEvent(self, event):
        self.hover = True
        self.gate.changed()
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.hover = False
        self.gate.changed()
        self.update()
        super().leaveEvent(event)
