"""The backups page drawn: where the file is, how big it is, and whether it still holds.

The words, the numbers and the verdict belong to `backup_view`; this file paints
them and gives the page the one button that writes a backup. The button says what
it did afterwards, including when it failed - a page that stays quiet after a
failed write would be the worst kind of confident.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget)

import backup_view


class Row(QWidget):
    """One line of the backup's description: a name on the leading edge, its value after."""

    def __init__(self, row, parent=None):
        super().__init__(parent)
        self.setObjectName("SettingsRow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        box = QHBoxLayout(self)
        box.setContentsMargins(12, 8, 12, 8)
        box.setSpacing(10)
        self.label = QLabel(row.get("label") or "")
        self.label.setObjectName("Value")
        box.addWidget(self.label, 0)
        box.addStretch(1)
        self.value = QLabel(row.get("value") or "")
        self.value.setObjectName("H2")
        box.addWidget(self.value, 0)


class BackupPage(QWidget):
    """The page: title, the last backup, its verdict, and the button that makes one."""

    def __init__(self, screen, on_backup=None, language=None, parent=None):
        super().__init__(parent)
        self.setObjectName("BackupPage")
        if language is None:
            try:
                import localization
                language = localization.load_language()
            except Exception:
                language = backup_view.DEFAULT_LANGUAGE
        self.language = backup_view.language_of(language)
        self.said = backup_view.words(self.language)
        self.on_backup = on_backup
        box = QVBoxLayout(self)
        box.setContentsMargins(22, 18, 22, 22)
        box.setSpacing(10)
        self.title = QLabel(screen["title"])
        self.title.setObjectName("H1")
        box.addWidget(self.title)
        self.where = QLabel(screen["where"])
        self.where.setObjectName("Muted")
        self.where.setWordWrap(True)
        box.addWidget(self.where)
        self.empty = QLabel(screen["empty"])
        self.empty.setObjectName("Muted")
        self.empty.setWordWrap(True)
        box.addWidget(self.empty)
        self.rows = []
        self.rows_box = QVBoxLayout()
        self.rows_box.setSpacing(4)
        box.addLayout(self.rows_box)
        self.verdict = QLabel(screen.get("verdict", ""))
        self.verdict.setObjectName("Value")
        self.verdict.setWordWrap(True)
        box.addWidget(self.verdict)
        self.status = QLabel("")
        self.status.setObjectName("Muted")
        self.status.setWordWrap(True)
        box.addWidget(self.status)
        self.button = QPushButton(self.said["make"])
        self.button.setObjectName("Primary")
        self.button.setMaximumWidth(240)
        self.button.clicked.connect(self.make_backup)
        # A full-width button looks like a banner; it sits on the leading side.
        box.addWidget(self.button, 0, Qt.AlignmentFlag.AlignRight if self.language == "ar"
                      else Qt.AlignmentFlag.AlignLeft)
        self.source = QLabel(screen["source"])
        self.source.setObjectName("Muted")
        box.addWidget(self.source)
        box.addStretch(1)
        self.update_screen(screen)

    def _clear(self):
        for widget in self.rows:
            widget.setParent(None)
            widget.deleteLater()
        self.rows = []

    def update_screen(self, screen):
        """Draw a newer state: the rows are rebuilt, the words that do not change stay."""
        self._clear()
        for row in screen["rows"]:
            widget = Row(row, self)
            self.rows_box.addWidget(widget)
            self.rows.append(widget)
        self.empty.setText(screen["empty"])
        self.empty.setVisible(bool(screen["empty"]))
        verdict = screen.get("verdict", "")
        self.verdict.setText(verdict)
        self.verdict.setVisible(bool(verdict))
        # A backup that no longer matches its record is not a quiet note.
        self.verdict.setObjectName("Value" if screen["state"] == "ok" else "Error")
        self.where.setText(screen["where"])
        self.screen = screen
        return screen

    def make_backup(self):
        """Ask the owner of the writing to make one, then say what really happened."""
        if self.on_backup is None:
            return None
        try:
            made = self.on_backup()
        except Exception as error:  # the page must not die on a full disk
            self.status.setText(self.said["failed"].format(error))
            return None
        if made is None:
            self.status.setText(self.said["failed"].format(""))
            return None
        shown = backup_view._value(made["path"], self.language)
        self.status.setText("{} · {} · {} {}".format(
            shown, self.said["size_value"].format(made["bytes"]),
            self.said["digest"],
            backup_view._value(made["sha256"][:32] + "…", self.language)))
        return made


def build(screen, on_backup=None, theme=None, language=None):
    if not isinstance(screen, dict) or "rows" not in screen:
        raise ValueError("a backup screen is needed")
    page = BackupPage(screen, on_backup=on_backup, language=language)
    if theme is not None:
        import app_chrome
        page.setStyleSheet(app_chrome.glass_qss(theme))
    return page
