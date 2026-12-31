"""A template drawn as the page it would become, before anyone commits to it.

`theme_catalog` holds the hundred templates as data: colours, corner, motion and
density. This module draws one of them as a small page — the background, the accent
bar, the title in the owner's own words and a few block placeholders at the density
the template promises — so a template can be looked at instead of guessed from its
name.

Rules:

* Every colour on the page comes from the template entry. Nothing is invented here,
  so a preview cannot show a page the template would not produce.
* The corner and the density are drawn, not described: a sharp template has square
  blocks, a roomy one has more space between them.
* The preview draws only. It stores nothing, applies nothing and writes no file
  unless the caller asks for the pixmap.
"""
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QWidget

import theme_catalog

CORNER = {"sharp": 0, "soft": 8, "round": 16}
LINES = {"compact": 2, "normal": 3, "roomy": 4}
PADDING = {"compact": 10, "normal": 14, "roomy": 20}
PAGE = (420, 300)
BAR = 10
BAD_THEME = "المعاينة محتاجة قالب معروف."
BAD_SIZE = "المقاس لازم يكون أكبر من صفر."


def find(identifier):
    """The template entry this preview is for."""
    if not isinstance(identifier, str) or not identifier.strip():
        raise ValueError(BAD_THEME)
    for entry in theme_catalog.catalogue():
        if entry["id"] == identifier.strip():
            return entry
    raise ValueError(BAD_THEME)


def plan(identifier, size=PAGE):
    """What the preview will draw, as numbers, before anything is painted."""
    entry = find(identifier)
    if not isinstance(size, (tuple, list)) or len(size) != 2 or min(int(size[0]), int(size[1])) <= 0:
        raise ValueError(BAD_SIZE)
    width, height = int(size[0]), int(size[1])
    pad = PADDING[entry["density"]]
    return {"entry": entry, "size": (width, height), "corner": CORNER[entry["radius"]],
            "lines": LINES[entry["density"]], "padding": pad,
            "bar": QRectF(0, 0, width, BAR),
            "title": QRectF(pad, BAR + pad, width - 2 * pad, pad + 18),
            "blocks": [QRectF(pad, BAR + 2 * pad + 30 + index * (pad + 18),
                              width - 2 * pad, 18) for index in range(LINES[entry["density"]])]}


class ThemePreview(QWidget):
    def __init__(self, identifier, size=PAGE, title="", parent=None):
        super().__init__(parent)
        self.data = plan(identifier, size)
        self.title = title or self.data["entry"]["name"]
        self.setFixedSize(self.data["size"][0], self.data["size"][1])
        self.setAccessibleName("معاينة قالب: " + self.data["entry"]["name"])
        self.setToolTip(self.data["entry"]["name"] + " — " + self.data["entry"]["id"])

    def paintEvent(self, event):
        entry = self.data["entry"]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor(entry["colors"]["background"]))
        painter.fillRect(self.data["bar"], QColor(entry["colors"]["accent"]))
        font = QFont(self.font())
        font.setPixelSize(18)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QPen(QColor(entry["colors"]["text"])))
        painter.drawText(self.data["title"], Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                         self.title)
        for block in self.data["blocks"]:
            painter.setPen(QPen(QColor(entry["colors"]["accent"])))
            painter.setBrush(QColor(entry["colors"]["text"]))
            painter.drawRoundedRect(block, self.data["corner"], self.data["corner"])
        painter.end()


def render(identifier, title="", size=PAGE):
    """The preview as a picture, for a test to look at and for a panel to show."""
    widget = ThemePreview(identifier, size, title)
    try:
        return widget.grab()
    finally:
        widget.close()
