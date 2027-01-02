"""The activity log drawn: one card per entry, newest first, with the trail's verdict.

The entries, the count and the words belong to `activity_log`; this file paints
them. The chain's verdict is drawn above the list, because a trail that no longer
verifies changes how everything under it should be read.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout,
                             QWidget)

import activity_log


class EntryRow(QFrame):
    """One entry: what happened and when on the first line, the details under it."""

    def __init__(self, row, parent=None):
        super().__init__(parent)
        self.setObjectName("SettingsRow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.row = row
        box = QVBoxLayout(self)
        box.setContentsMargins(12, 8, 12, 8)
        box.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(10)
        self.action = QLabel(row["action"] or "-")
        self.action.setObjectName("Value")
        top.addWidget(self.action, 0)
        top.addStretch(1)
        self.when = QLabel(row["at"])
        self.when.setObjectName("Muted")
        # The row says the time on the clock; the trail's own value stays one
        # hover away for anyone auditing rather than reading.
        self.when.setToolTip(row.get("at_raw") or row["at"])
        self.action.setToolTip(row.get("action_raw") or row["action"])
        top.addWidget(self.when, 0)
        box.addLayout(top)
        self.detail = QLabel(row["detail"])
        self.detail.setObjectName("Muted")
        self.detail.setWordWrap(True)
        box.addWidget(self.detail)


class ActivityPage(QWidget):
    """The page: title, the trail's verdict, the count, and the entries themselves."""

    def __init__(self, screen, language=None, parent=None):
        super().__init__(parent)
        self.setObjectName("ActivityPage")
        if language is None:
            try:
                import localization
                language = localization.load_language()
            except Exception:
                language = activity_log.DEFAULT_LANGUAGE
        self.language = activity_log.language_of(language)
        self.said = activity_log.words(self.language)
        box = QVBoxLayout(self)
        box.setContentsMargins(22, 18, 22, 22)
        box.setSpacing(8)
        self.title = QLabel(screen["title"])
        self.title.setObjectName("H1")
        box.addWidget(self.title)
        self.chain = QLabel(screen["chain_line"])
        self.chain.setObjectName("Muted" if screen["chain_state"] == "ok" else "Value")
        self.chain.setWordWrap(True)
        box.addWidget(self.chain)
        self.count = QLabel(screen["count_line"])
        self.count.setObjectName("Muted")
        box.addWidget(self.count)
        self.empty = QLabel(screen["empty_line"])
        self.empty.setObjectName("Muted")
        self.empty.setWordWrap(True)
        box.addWidget(self.empty)
        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.list = QWidget()
        self.list_box = QVBoxLayout(self.list)
        self.list_box.setContentsMargins(0, 0, 0, 0)
        self.list_box.setSpacing(4)
        self.rows = []
        self._fill(screen["rows"])
        self.list_box.addStretch(1)
        self.scroll.setWidget(self.list)
        box.addWidget(self.scroll, 1)
        self.source = QLabel(screen["source"])
        self.source.setObjectName("Muted")
        box.addWidget(self.source)

    def _fill(self, rows):
        for row in rows:
            widget = EntryRow(row, self.list)
            self.list_box.addWidget(widget)
            self.rows.append(widget)

    def update_screen(self, screen):
        """Draw a newer trail: the verdict and the count change, the list is rebuilt."""
        self.chain.setText(screen["chain_line"])
        self.chain.setObjectName("Muted" if screen["chain_state"] == "ok" else "Value")
        self.count.setText(screen["count_line"])
        self.empty.setText(screen["empty_line"])
        for widget in self.rows:
            widget.setParent(None)
            widget.deleteLater()
        self.rows = []
        self._fill(screen["rows"])
        return screen


def build(screen, theme=None, language=None):
    if not isinstance(screen, dict) or "rows" not in screen:
        raise ValueError("an activity screen is needed")
    page = ActivityPage(screen, language=language)
    if theme is not None:
        import app_chrome
        page.setStyleSheet(app_chrome.glass_qss(theme))
    return page
