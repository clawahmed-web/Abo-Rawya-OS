"""The cards as a window: title, value, who said it, and the button that opens it.

The reading and the honesty about missing sources belong to `home_cards`; this
file only draws the states it is given.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QFrame, QGridLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import home_cards as cards_owner


class CardWidget(QFrame):
    def __init__(self, state, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        box = QVBoxLayout(self)
        box.setContentsMargins(16, 14, 16, 14)
        box.setSpacing(6)
        title = QLabel(state.title)
        title.setObjectName("H2")
        box.addWidget(title)
        value = QLabel("غير معروف" if not state.known else str(state.value))
        value.setObjectName("Muted" if not state.known else "Value")
        if state.known:
            font = value.font()
            font.setPixelSize(19)
            font.setBold(True)
            value.setFont(font)
        value.setWordWrap(True)
        box.addWidget(value)
        note = QLabel(state.reason if not state.known else "المصدر: " + state.source)
        note.setObjectName("Muted")
        note.setWordWrap(True)
        box.addWidget(note)
        box.addStretch(1)
        if state.action:
            button = QPushButton(state.action)
            button.setObjectName("Danger" if state.dangerous else "Ghost")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            box.addWidget(button)


class CardsPanel(QWidget):
    """Home page: the cards, then one line for what needs a look."""

    def __init__(self, cards, readers, parent=None, columns=3):
        super().__init__(parent)
        self.states = cards_owner.build(cards, readers)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setSpacing(12)
        head = QLabel("نظرة عامة")
        head.setObjectName("H1")
        outer.addWidget(head)
        grid = QGridLayout()
        grid.setSpacing(12)
        for index, state in enumerate(self.states):
            grid.addWidget(CardWidget(state), index // columns, index % columns)
        outer.addLayout(grid)
        needing = cards_owner.attention(self.states)
        if needing:
            line = "محتاج نظرة: " + "، ".join(state.title for state in needing)
        else:
            line = "كله تمام — مفيش حاجة محتاجة نظرة."
        footer = QLabel(line)
        footer.setObjectName("Muted")
        footer.setWordWrap(True)
        outer.addWidget(footer)
        outer.addStretch(1)
