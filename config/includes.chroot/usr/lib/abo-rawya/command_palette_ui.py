"""The palette as a window: typing, keyboard movement, and an honest footer.

Search and decision belong to `command_palette`; this file only shows them and
returns what was chosen. It runs nothing.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout

import command_palette as palette

FOOTER = "بحث بالاسم — ↑↓ للتنقل، Enter للفتح. الأمر اللي بيغيّر حاجة بيسأل قبل ما ينفّذ."
EMPTY = "مفيش حاجة بالاسم ده."


class PaletteDialog(QDialog):
    """Ctrl+K palette. `chosen` is an Entry or None; nothing is executed here."""

    def __init__(self, entries, parent=None, limit=8):
        super().__init__(parent)
        self._entries = palette.build(entries)
        self._limit = limit
        self.chosen = None
        self.setWindowTitle("بحث")
        self.setObjectName("Palette")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setMinimumWidth(560)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 16, 16, 12)
        outer.setSpacing(8)

        self.field = QLineEdit()
        self.field.setPlaceholderText("اكتب اسم شاشة أو أمر…")
        self.field.textChanged.connect(self.refresh)
        self.field.returnPressed.connect(self.open_current)
        outer.addWidget(self.field)

        self.results = QListWidget()
        self.results.setMinimumHeight(240)
        self.results.itemActivated.connect(lambda _item: self.open_current())
        outer.addWidget(self.results)

        self.footer = QLabel(FOOTER)
        self.footer.setObjectName("Muted")
        self.footer.setWordWrap(True)
        outer.addWidget(self.footer)

        self.refresh("")

    def refresh(self, text):
        self.results.clear()
        matches = palette.search(self._entries, text, self._limit)
        for entry in matches:
            mark = " ⚠" if palette.decide(entry) == "ask" else ""
            item = QListWidgetItem(entry.label + mark)
            item.setData(Qt.ItemDataRole.UserRole, entry.id)
            self.results.addItem(item)
        if matches:
            self.results.setCurrentRow(0)
        self.footer.setText(FOOTER if matches else EMPTY)

    def current(self):
        item = self.results.currentItem()
        if item is None:
            return None
        wanted = item.data(Qt.ItemDataRole.UserRole)
        for entry in self._entries:
            if entry.id == wanted:
                return entry
        return None

    def open_current(self):
        """Record the choice; a dangerous entry stays a question for the caller."""
        entry = self.current()
        if entry is None:
            return None
        self.chosen = entry
        if palette.decide(entry) == "ask":
            self.footer.setText("«" + entry.label + "» بيغيّر حاجة — محتاج تأكيد قبل التنفيذ.")
            return entry
        self.accept()
        return entry
