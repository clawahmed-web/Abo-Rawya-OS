"""Two design directions for the island, drawn side by side for review.

This is a render harness, not the running widget: it draws with the same
primitives the island uses (superellipse corners, glass, gradient border,
shadow, halo) so the two directions can be judged against each other on one
camera. Nothing here ships in the image.
"""
import math
import os
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PyQt6.QtGui import (QColor, QFont, QImage, QLinearGradient, QPainter,  # noqa: E402
                         QPainterPath, QPen, QRadialGradient)
from PyQt6.QtWidgets import QApplication  # noqa: E402

import bubble  # noqa: E402
from mascot_render import mascot_pixmap, shaded_pixmap  # noqa: E402

W, H = 1280, 520
ACCENT = QColor("#7b6cf6")
ACCENT_SOFT = QColor("#9d92ff")
SECONDARY = QColor("#5fd3d8")
TEXT = QColor("#eef2ff")
MUTED = QColor("#9aa4c8")


def glass(painter, rect, radius, hover=False):
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    shadow = bubble.shadow_image(int(rect.width()), int(rect.height()), radius, 32)
    painter.drawImage(rect.topLeft() + QPointF(-32, -32 + 10), bubble._tint(shadow, 120))
    near = bubble.shadow_image(int(rect.width()), int(rect.height()), radius, 8)
    painter.drawImage(rect.topLeft() + QPointF(-8, -8 + 2), bubble._tint(near, 80))

    path = bubble.path_from_points(bubble.squircle_points(rect, radius))
    fill = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    fill.setColorAt(0.0, QColor(30, 32, 40, 190))
    fill.setColorAt(1.0, QColor(16, 17, 22, 205))
    painter.fillPath(path, fill)

    border = QLinearGradient(rect.topLeft(), rect.bottomLeft())
    border.setColorAt(0.0, QColor(255, 255, 255, 82 if hover else 72))
    border.setColorAt(1.0, QColor(255, 255, 255, 16))
    painter.setPen(QPen(border, 1))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(path)

    inset = bubble.path_from_points(bubble.squircle_points(rect.adjusted(1, 1, -1, -1),
                                                           max(1, radius - 1)))
    painter.setPen(QPen(QColor(255, 255, 255, 30), 1))
    painter.drawPath(inset)
    return path


def progress_ring(painter, rect, radius, fraction):
    points = bubble.squircle_points(rect.adjusted(1, 1, -1, -1), radius - 1)
    painter.setPen(QPen(QColor(255, 255, 255, 40), 2))
    painter.drawPath(bubble.path_from_points(points))
    arc = bubble.arc_path(points, fraction)
    glow = QColor(ACCENT)
    glow.setAlpha(90)
    painter.setPen(QPen(glow, 5))
    painter.drawPath(arc)
    painter.setPen(QPen(ACCENT_SOFT, 2))
    painter.drawPath(arc)


def avatar(painter, centre, size, species="white_cat", form="normal"):
    """The companion in its lens: lit glass, a standing shadow, a solid animal."""
    radius = size / 2
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    halo = QRadialGradient(QPointF(centre), radius * 1.5)
    halo.setColorAt(0.0, QColor(95, 211, 216, 70))
    halo.setColorAt(1.0, QColor(95, 211, 216, 0))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(halo)
    painter.drawEllipse(QPointF(centre), radius * 1.5, radius * 1.5)

    # The lens itself: light pooling at the top-left, deeper toward the base.
    lens = QRadialGradient(QPointF(centre.x() - radius * 0.34, centre.y() - radius * 0.42),
                           radius * 1.9)
    lens.setColorAt(0.0, QColor(255, 255, 255, 40))
    lens.setColorAt(0.45, QColor(255, 255, 255, 16))
    lens.setColorAt(1.0, QColor(12, 14, 22, 60))
    painter.setBrush(lens)
    painter.drawEllipse(QPointF(centre), radius, radius)

    # Keep the floor shadow inside the glass.
    clip = QPainterPath()
    clip.addEllipse(QPointF(centre), radius - 0.5, radius - 0.5)
    painter.save()
    painter.setClipPath(clip)
    floor = QRadialGradient(QPointF(centre.x(), centre.y() + radius * 0.52), radius * 0.62)
    floor.setColorAt(0.0, QColor(0, 0, 0, 130))
    floor.setColorAt(0.55, QColor(0, 0, 0, 62))
    floor.setColorAt(1.0, QColor(0, 0, 0, 0))
    painter.setBrush(floor)
    painter.drawEllipse(QPointF(centre.x(), centre.y() + radius * 0.52),
                        radius * 0.62, radius * 0.26)
    painter.restore()

    pixmap = shaded_pixmap(species, form, int(size * 0.78))
    if pixmap is not None and not pixmap.isNull():
        painter.drawPixmap(int(centre.x() - pixmap.width() / 2),
                           int(centre.y() - pixmap.height() / 2), pixmap)

    # A thin lighter rim above, so the glass reads as a dome and not a disc.
    painter.setBrush(Qt.BrushStyle.NoBrush)
    rim = QLinearGradient(centre.x(), centre.y() - radius, centre.x(), centre.y() + radius)
    rim.setColorAt(0.0, QColor(255, 255, 255, 170))
    rim.setColorAt(0.45, QColor(95, 211, 216, 90))
    rim.setColorAt(1.0, QColor(95, 211, 216, 120))
    painter.setPen(QPen(rim, 1.2))
    painter.drawEllipse(QPointF(centre), radius, radius)

    top = QLinearGradient(centre.x(), centre.y() - radius, centre.x(), centre.y())
    top.setColorAt(0.0, QColor(255, 255, 255, 60))
    top.setColorAt(1.0, QColor(255, 255, 255, 0))
    painter.setPen(QPen(top, 2.4))
    painter.drawArc(QRectF(centre.x() - radius + 2, centre.y() - radius + 2,
                           (radius - 2) * 2, (radius - 2) * 2), 30 * 16, 120 * 16)


def text(painter, rect, value, size, weight=QFont.Weight.Normal, colour=TEXT,
         align=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, spacing=0):
    font = QFont(painter.font())
    font.setPixelSize(size)
    font.setWeight(weight)
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    painter.setFont(font)
    painter.setPen(colour)
    painter.drawText(rect, int(align), value)


def bar(painter, rect, fraction, colour=ACCENT, track=QColor(255, 255, 255, 26)):
    radius = rect.height() / 2
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(track)
    painter.drawRoundedRect(rect, radius, radius)
    filled = QRectF(rect.x(), rect.y(), max(radius * 2, rect.width() * fraction), rect.height())
    painter.setBrush(colour)
    painter.drawRoundedRect(filled, radius, radius)


def dot_activity(painter, x, y, colour=SECONDARY):
    for index in range(3):
        alpha = 220 - index * 70
        painter.setBrush(QColor(colour.red(), colour.green(), colour.blue(), alpha))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(x + index * 9, y), 2.2, 2.2)


def direction_a(painter, rect, expanded):
    """A true island: almost nothing on it, and what is there is quiet."""
    radius = 28 if expanded else rect.height() / 2
    glass(painter, rect, radius)
    if not expanded:
        progress_ring(painter, rect, radius, 0.42)
        avatar(painter, QPointF(rect.x() + 34, rect.center().y()), 34)
        text(painter, QRectF(rect.x() + 60, rect.y(), 120, rect.height()), "RAWYA", 13,
             QFont.Weight.DemiBold, TEXT, spacing=1.4)
        dot_activity(painter, rect.right() - 52, rect.center().y())
        text(painter, QRectF(rect.right() - 44, rect.y(), 34, rect.height()), "42%", 11,
             QFont.Weight.Medium, MUTED)
        return

    avatar(painter, QPointF(rect.x() + 44, rect.y() + 46), 46)
    text(painter, QRectF(rect.x() + 76, rect.y() + 26, 220, 20), "RAWYA", 14,
         QFont.Weight.DemiBold, TEXT, spacing=1.6)
    text(painter, QRectF(rect.x() + 76, rect.y() + 46, 220, 18), "Ubuntu image · 42%", 11,
         QFont.Weight.Normal, MUTED)

    inner = QRectF(rect.x() + 20, rect.y() + 78, rect.width() - 40, 54)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255, 9))
    painter.drawRoundedRect(inner, 14, 14)
    text(painter, QRectF(inner.x() + 14, inner.y() + 8, 300, 16), "ubuntu-24.04.iso", 12,
         QFont.Weight.Medium, TEXT)
    text(painter, QRectF(inner.right() - 60, inner.y() + 8, 46, 16), "42%", 11,
         QFont.Weight.Medium, ACCENT_SOFT, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    bar(painter, QRectF(inner.x() + 14, inner.y() + 32, inner.width() - 28, 5), 0.42)

    y = inner.bottom() + 18
    primary = QRectF(rect.x() + 20, y, 132, 34)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(ACCENT)
    painter.drawRoundedRect(primary, 12, 12)
    text(painter, primary, "Workspace", 12, QFont.Weight.DemiBold, QColor("#ffffff"),
         Qt.AlignmentFlag.AlignCenter)
    quiet = QRectF(primary.right() + 10, y, rect.width() - 40 - 132 - 10, 34)
    painter.setBrush(QColor(255, 255, 255, 10))
    painter.drawRoundedRect(quiet, 12, 12)
    text(painter, quiet, "Mascot   Files   Design", 12, QFont.Weight.Normal, MUTED,
         Qt.AlignmentFlag.AlignCenter)


def direction_b(painter, rect, expanded):
    """A glass control panel: more on it, arranged so nothing competes."""
    radius = 26 if expanded else rect.height() / 2
    glass(painter, rect, radius)
    if not expanded:
        avatar(painter, QPointF(rect.x() + 30, rect.center().y()), 30)
        text(painter, QRectF(rect.x() + 54, rect.y(), 110, rect.height()), "RAWYA", 12,
             QFont.Weight.DemiBold, TEXT, spacing=1.2)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 10))
        painter.drawRoundedRect(QRectF(rect.right() - 96, rect.y() + 10, 80, rect.height() - 20), 12, 12)
        text(painter, QRectF(rect.right() - 96, rect.y() + 10, 80, rect.height() - 20), "3 tasks", 10,
             QFont.Weight.Medium, MUTED, Qt.AlignmentFlag.AlignCenter)
        return

    avatar(painter, QPointF(rect.x() + 46, rect.y() + 48), 48)
    text(painter, QRectF(rect.x() + 80, rect.y() + 28, 240, 20), "RAWYA", 15,
         QFont.Weight.Bold, TEXT, spacing=1.8)
    text(painter, QRectF(rect.x() + 80, rect.y() + 50, 260, 18), "Abo Rawya OS · live session", 11,
         QFont.Weight.Normal, MUTED)

    for index, (label, value) in enumerate((("CPU", "18%"), ("RAM", "42%"), ("Disk", "61%"))):
        cell = QRectF(rect.x() + 20 + index * 92, rect.y() + 80, 84, 44)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 8))
        painter.drawRoundedRect(cell, 12, 12)
        text(painter, QRectF(cell.x() + 10, cell.y() + 6, 64, 14), label, 9,
             QFont.Weight.Medium, MUTED)
        text(painter, QRectF(cell.x() + 10, cell.y() + 22, 64, 16), value, 12,
             QFont.Weight.DemiBold, TEXT)

    block = QRectF(rect.x() + 20, rect.y() + 136, rect.width() - 40, 62)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(255, 255, 255, 9))
    painter.drawRoundedRect(block, 14, 14)
    text(painter, QRectF(block.x() + 14, block.y() + 8, 260, 16), "ubuntu-24.04.iso", 12,
         QFont.Weight.Medium, TEXT)
    text(painter, QRectF(block.right() - 70, block.y() + 8, 56, 16), "42%", 11,
         QFont.Weight.Medium, SECONDARY, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    bar(painter, QRectF(block.x() + 14, block.y() + 30, block.width() - 28, 5), 0.42, SECONDARY)
    text(painter, QRectF(block.x() + 14, block.y() + 40, 300, 14), "1.4 GB of 3.2 GB · 2 min left", 9,
         QFont.Weight.Normal, MUTED)

    y = block.bottom() + 16
    primary = QRectF(rect.x() + 20, y, 128, 32)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(ACCENT)
    painter.drawRoundedRect(primary, 11, 11)
    text(painter, primary, "Workspace", 12, QFont.Weight.DemiBold, QColor("#ffffff"),
         Qt.AlignmentFlag.AlignCenter)
    for index, label in enumerate(("Mascot", "Files", "Design")):
        quiet = QRectF(primary.right() + 8 + index * 76, y, 70, 32)
        painter.setBrush(QColor(255, 255, 255, 8))
        painter.drawRoundedRect(quiet, 11, 11)
        text(painter, quiet, label, 11, QFont.Weight.Normal, MUTED, Qt.AlignmentFlag.AlignCenter)


def background(painter):
    gradient = QLinearGradient(0, 0, W, H)
    gradient.setColorAt(0.0, QColor("#0d1526"))
    gradient.setColorAt(1.0, QColor("#243a5e"))
    painter.fillRect(0, 0, W, H, gradient)
    glow = QRadialGradient(QPointF(W * 0.5, -120), 620)
    glow.setColorAt(0.0, QColor(90, 120, 220, 60))
    glow.setColorAt(1.0, QColor(90, 120, 220, 0))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(glow)
    painter.drawEllipse(QPointF(W * 0.5, -120), 620, 620)


def compose(name, drawer, collapsed_size, expanded_size):
    image = QImage(W, H, QImage.Format.Format_ARGB32)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    background(painter)

    cw, ch = collapsed_size
    ew, eh = expanded_size
    middle = H * 0.54
    collapsed = QRectF(W * 0.25 - cw / 2, middle - ch / 2, cw, ch)
    expanded = QRectF(W * 0.68 - ew / 2, middle - eh / 2, ew, eh)
    drawer(painter, collapsed, False)
    drawer(painter, expanded, True)

    text(painter, QRectF(0, collapsed.top() - 34, W * 0.5, 20), "COLLAPSED", 10,
         QFont.Weight.Medium, QColor(255, 255, 255, 90), Qt.AlignmentFlag.AlignHCenter)
    text(painter, QRectF(W * 0.5, expanded.top() - 34, W * 0.5, 20), "EXPANDED", 10,
         QFont.Weight.Medium, QColor(255, 255, 255, 90), Qt.AlignmentFlag.AlignHCenter)
    painter.end()
    target = Path("/downloads/island") / name
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(str(target))
    print("wrote", target, image.width(), image.height())


def main():
    app = QApplication.instance() or QApplication([])
    compose("direction-a.png", direction_a, (300, 56), (400, 208))
    compose("direction-b.png", direction_b, (300, 56), (420, 268))
    return 0


if __name__ == "__main__":
    sys.exit(main())
