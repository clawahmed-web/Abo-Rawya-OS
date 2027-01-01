"""The cards as a window: title, value, who said it, and the button that opens it.

The reading and the honesty about missing sources belong to `home_cards`; this
file only draws the states it is given.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont
from PyQt6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QGridLayout, QLabel,
                             QPushButton, QVBoxLayout, QWidget)

import home_cards as cards_owner


MIN_CARD_WIDTH = 220


class CardWidget(QFrame):
    def __init__(self, state, parent=None, language=cards_owner.DEFAULT_LANGUAGE):
        super().__init__(parent)
        said = cards_owner.words(language)
        self.setMinimumWidth(MIN_CARD_WIDTH)
        self.setObjectName("Card")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        # The card is glass, so it needs an edge to sit on: the shadow lifts it
        # off the wallpaper instead of letting it melt into it.
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(26)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 90))
        self.setGraphicsEffect(shadow)
        box = QVBoxLayout(self)
        box.setContentsMargins(16, 14, 16, 14)
        box.setSpacing(6)
        title = QLabel(state.title)
        title.setObjectName("H2")
        box.addWidget(title)
        value = QLabel(said["unknown"] if not state.known else str(state.value))
        value.setObjectName("Muted" if not state.known else "Value")
        if state.known:
            font = value.font()
            font.setPixelSize(19)
            font.setBold(True)
            value.setFont(font)
        value.setWordWrap(True)
        box.addWidget(value)
        note = QLabel(state.reason if not state.known else said["source_prefix"] + state.source)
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

    def __init__(self, cards, readers, parent=None, columns=3, language=None):
        super().__init__(parent)
        # The page speaks the window's language, and the direction comes with it:
        # the window takes it from the language, so the page must not force one of
        # its own. Without a language it asks the module that owns the choice.
        if language is None:
            try:
                import localization
                language = localization.load_language()
            except Exception:
                language = cards_owner.DEFAULT_LANGUAGE
        self.language = cards_owner.language_of(language)
        said = cards_owner.words(self.language)
        self.states = cards_owner.build(cards, readers, self.language)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 20)
        outer.setSpacing(12)
        head = QLabel(said["overview"])
        head.setObjectName("H1")
        outer.addWidget(head)
        self._cards = [CardWidget(state, language=self.language) for state in self.states]
        self._grid = QGridLayout()
        self._grid.setSpacing(12)
        outer.addLayout(self._grid)
        self._columns = columns
        self._place(columns)
        needing = cards_owner.attention(self.states)
        if needing:
            line = said["needs_a_look"] + said["list_sep"].join(state.title for state in needing)
        else:
            line = said["all_clear"]
        footer = QLabel(line)
        footer.setObjectName("Muted")
        footer.setWordWrap(True)
        outer.addWidget(footer)
        outer.addStretch(1)

    def _place(self, columns):
        for card in self._cards:
            self._grid.removeWidget(card)
        for index, card in enumerate(self._cards):
            self._grid.addWidget(card, index // columns, index % columns)
        for column in range(max(columns, 1)):
            self._grid.setColumnStretch(column, 1)

    def resizeEvent(self, event):
        columns = cards_owner.columns_for(self.width() - 40, MIN_CARD_WIDTH, 12)
        if columns != self._columns:
            self._columns = columns
            self._place(columns)
        super().resizeEvent(event)
