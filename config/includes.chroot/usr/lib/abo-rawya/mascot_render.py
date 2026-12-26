"""Draw the owner's mascot artwork without its studio background.

The approved pack ships flat, white-background crops and the owner will not
produce transparent versions. Inside the island that white would read as a card
behind the animal, so the background is removed at draw time and the pack files
are left exactly as they are.

Only background that touches the image edge is removed, which is what keeps
white fur inside the animal (white cat, white tiger, husky) intact.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap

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


def clear_cache():
    _CACHE.clear()
