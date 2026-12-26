"""Draw the owner's mascot artwork without its studio background.

The approved pack ships flat, white-background crops and the owner will not
produce transparent versions. Inside the island that white would read as a card
behind the animal, so the background is removed at draw time and the pack files
are left exactly as they are.

Only background that touches the image edge is removed, which is what keeps
white fur inside the animal (white cat, white tiger, husky) intact.
"""
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import (QColor, QImage, QLinearGradient, QPainter, QPixmap,
                         QRadialGradient)

import mascot_assets

DEFAULT_THRESHOLD = 236
MAX_WORK_SIZE = 192
_CACHE = {}


def mask_background(image, threshold=DEFAULT_THRESHOLD):
    """Return the image with its edge-connected flat background made transparent."""
    if image.format() != QImage.Format.Format_ARGB32:
        image = image.convertToFormat(QImage.Format.Format_ARGB32)
    width, height = image.width(), image.height()
    if width < 1 or height < 1:
        return image
    stride = image.bytesPerLine()
    data = bytearray(image.bits().asstring(image.sizeInBytes()))

    def background(x, y):
        index = y * stride + x * 4
        return min(data[index], data[index + 1], data[index + 2]) >= threshold

    seen = bytearray(width * height)
    stack = []
    for x in range(width):
        for y in (0, height - 1):
            if background(x, y):
                stack.append((x, y))
    for y in range(height):
        for x in (0, width - 1):
            if background(x, y):
                stack.append((x, y))

    while stack:
        x, y = stack.pop()
        index = y * width + x
        if seen[index]:
            continue
        seen[index] = 1
        if not background(x, y):
            continue
        data[y * stride + x * 4 + 3] = 0
        if x > 0:
            stack.append((x - 1, y))
        if x + 1 < width:
            stack.append((x + 1, y))
        if y > 0:
            stack.append((x, y - 1))
        if y + 1 < height:
            stack.append((x, y + 1))

    result = QImage(bytes(data), width, height, stride, QImage.Format.Format_ARGB32)
    return result.copy()


def mascot_pixmap(species, form, size):
    """Transparent-background pixmap for the species and mode, or None."""
    key = (species, form, int(size))
    if key in _CACHE:
        return _CACHE[key]
    source = mascot_assets.pixmap(species, form)
    if source is None or source.isNull():
        _CACHE[key] = None
        return None
    work = min(max(int(size) * 4, 96), MAX_WORK_SIZE)
    image = source.toImage().scaled(work, work, Qt.AspectRatioMode.KeepAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation)
    image = mask_background(image)
    image = image.scaled(int(size), int(size), Qt.AspectRatioMode.KeepAspectRatio,
                         Qt.TransformationMode.SmoothTransformation)
    pixmap = QPixmap.fromImage(image)
    _CACHE[key] = pixmap
    return pixmap


def shade_volume(image):
    """Give the flat artwork a rounded body: light above, shade below.

    Every stroke is composited SourceAtop, so it only lands on pixels the
    animal already owns. The silhouette, and therefore the size, never change;
    a background is never introduced.
    """
    if image.isNull():
        return image
    image = image.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    width, height = image.width(), image.height()
    if width < 2 or height < 2:
        return image
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
    painter.setPen(Qt.PenStyle.NoPen)

    # Key light from above: bright crown, neutral middle, shadowed base.
    body = QLinearGradient(0.0, 0.0, 0.0, float(height))
    body.setColorAt(0.00, QColor(255, 255, 255, 118))
    body.setColorAt(0.34, QColor(255, 255, 255, 26))
    body.setColorAt(0.55, QColor(255, 255, 255, 0))
    body.setColorAt(0.74, QColor(0, 0, 0, 44))
    body.setColorAt(1.00, QColor(0, 0, 0, 112))
    painter.fillRect(0, 0, width, height, body)

    # Volume: darken toward the silhouette edge, as a sphere does.
    edge = QRadialGradient(QPointF(width * 0.46, height * 0.40), max(width, height) * 0.62)
    edge.setColorAt(0.00, QColor(0, 0, 0, 0))
    edge.setColorAt(0.58, QColor(0, 0, 0, 0))
    edge.setColorAt(1.00, QColor(0, 0, 0, 120))
    painter.setBrush(edge)
    painter.drawEllipse(QPointF(width / 2.0, height / 2.0), width * 0.62, height * 0.62)

    # Specular sheen on the crown, offset toward the light.
    sheen = QRadialGradient(QPointF(width * 0.35, height * 0.25), max(1.0, width * 0.27))
    sheen.setColorAt(0.00, QColor(255, 255, 255, 190))
    sheen.setColorAt(0.50, QColor(255, 255, 255, 54))
    sheen.setColorAt(1.00, QColor(255, 255, 255, 0))
    painter.setBrush(sheen)
    painter.drawEllipse(QPointF(width * 0.35, height * 0.25), width * 0.27, width * 0.27)

    # A single catchlight on the eye, small enough to read as glass.
    glint = QRadialGradient(QPointF(width * 0.365, height * 0.44), max(1.0, width * 0.075))
    glint.setColorAt(0.00, QColor(255, 255, 255, 225))
    glint.setColorAt(0.70, QColor(255, 255, 255, 150))
    glint.setColorAt(1.00, QColor(255, 255, 255, 0))
    painter.setBrush(glint)
    painter.drawEllipse(QPointF(width * 0.365, height * 0.44), width * 0.075, width * 0.075)
    painter.end()
    return image


def shaded_pixmap(species, form, size):
    """The mascot with body lighting, so it reads as solid rather than flat."""
    key = ("shaded", species, form, int(size))
    if key in _CACHE:
        return _CACHE[key]
    flat = mascot_pixmap(species, form, size)
    if flat is None or flat.isNull():
        _CACHE[key] = None
        return None
    pixmap = QPixmap.fromImage(shade_volume(flat.toImage()))
    _CACHE[key] = pixmap
    return pixmap


def clear_cache():
    _CACHE.clear()
