"""The settings page: one row per real setting, and a save that really saves.

The words, the values and the rules belong to `settings_view`; this file draws
them and hands back what the owner asked to change. A save that fails says why
instead of looking like it worked, and a save that changes nothing says so.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton, QSpinBox, QVBoxLayout, QWidget)

import settings_view


class PathLabel(QLabel):
    """A folder path that is either whole or elided with a visible ellipsis.

    A line edit cuts a path mid-word with no sign that anything is missing, which
    reads as a broken path. This one keeps the full path in its tooltip and draws
    it elided, so a shortened path looks shortened.
    """

    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self.setObjectName("PathField")
        self.setMinimumWidth(520)
        self.setText(text)

    def setText(self, text):
        self._full = str(text or "")
        self.setToolTip(self._full)
        super().setText(self._full)

    def text(self):
        return self._full

    def resizeEvent(self, event):
        super().resizeEvent(event)
        metrics = self.fontMetrics()
        room = max(20, self.width() - 8)
        QLabel.setText(self, metrics.elidedText(self._full, Qt.TextElideMode.ElideMiddle, room))


class FieldRow(QWidget):
    """One setting: its name, the control that sets it, and nothing else."""

    def __init__(self, field, language, parent=None):
        super().__init__(parent)
        self.field = field
        self.setObjectName("SettingsRow")
        # A plain QWidget paints nothing from a stylesheet unless it is told to.
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(12)
        self.label = QLabel(field["label"])
        self.label.setObjectName("Value")
        row.addWidget(self.label, 0)
        row.addStretch(1)
        self.control = None
        self.edit = None
        if field["kind"] == "choice":
            holder = QWidget()
            line = QHBoxLayout(holder)
            line.setContentsMargins(0, 0, 0, 0)
            line.setSpacing(0)
            self.control = QComboBox()
            for value, name in field["options"]:
                self.control.addItem(name, value)
            index = self.control.findData(field["value"])
            if index >= 0:
                self.control.setCurrentIndex(index)
            # A styled combo with no arrow image is a field that does not say it
            # opens: the chevron is drawn as text so it is always there.
            self.chevron = QLabel("\u25be")
            self.chevron.setObjectName("Muted")
            self.chevron.setFixedWidth(16)
            self.chevron.setAlignment(Qt.AlignmentFlag.AlignCenter)
            line.addWidget(self.control, 1)
            line.addWidget(self.chevron, 0)
            self.control = holder
            self.combo = line.itemAt(0).widget()
        elif field["kind"] == "number":
            self.control = QSpinBox()
            self.control.setRange(int(field["minimum"]), int(field["maximum"]))
            self.control.setValue(int(field["value"]))
            self.control.setSuffix(field.get("suffix") or "")
        else:
            self.edit = PathLabel(str(field["value"]))
            self.edit.setMinimumWidth(520)
            holder = QWidget()
            line = QHBoxLayout(holder)
            line.setContentsMargins(0, 0, 0, 0)
            browse = QPushButton("...")
            browse.setObjectName("Ghost")
            browse.clicked.connect(self._browse)
            line.addWidget(self.edit, 1)
            line.addWidget(browse, 0)
            self.control = holder
        row.addWidget(self.control, 0)

    def _browse(self):
        folder = QFileDialog.getExistingDirectory(self, self.field["label"], self.edit.text())
        if folder:
            self.edit.setText(folder)

    def value(self):
        if self.field["kind"] == "choice":
            return self.combo.currentData()
        if self.field["kind"] == "number":
            return self.control.value()
        return self.edit.text().strip()


class SettingsPage(QWidget):
    """The page: the title, the rows, the save, and one honest status line."""

    def __init__(self, screen, on_save=None, language=None, parent=None):
        super().__init__(parent)
        self.setObjectName("SettingsPage")
        if language is None:
            try:
                import localization
                language = localization.load_language()
            except Exception:
                language = settings_view.DEFAULT_LANGUAGE
        self.language = settings_view.language_of(language)
        self.said = settings_view.words(self.language)
        self.screen = screen
        self.on_save = on_save
        box = QVBoxLayout(self)
        box.setContentsMargins(22, 18, 22, 22)
        box.setSpacing(10)
        self.title = QLabel(screen["title"])
        self.title.setObjectName("H1")
        box.addWidget(self.title)
        self.rows = []
        for field in screen["fields"]:
            row = FieldRow(field, self.language, self)
            box.addWidget(row)
            self.rows.append(row)
        actions = QHBoxLayout()
        self.save_button = QPushButton(self.said["save"])
        self.save_button.setObjectName("Primary")
        self.save_button.clicked.connect(self.save)
        actions.addWidget(self.save_button)
        actions.addStretch(1)
        box.addLayout(actions)
        self.status = QLabel("")
        self.status.setObjectName("Muted")
        self.status.setWordWrap(True)
        box.addWidget(self.status)
        box.addStretch(1)

    def values(self):
        return {row.field["id"]: row.value() for row in self.rows}

    def save(self):
        """Save what the rows say, and say what really happened."""
        try:
            changed = settings_view.save(self.values())
        except ValueError as error:
            message = str(error)
            if message == "not_a_folder":
                message = self.said["not_a_folder"]
            self.status.setText(message)
            return {}
        if not changed:
            self.status.setText(self.said["nothing"])
            return {}
        names = [self.said[key] for key in changed]
        line = self.said["saved"] + "، ".join(names) if self.language == "ar" \
            else self.said["saved"] + ", ".join(names)
        if "language" in changed:
            line += " — " + self.said["restart"]
        self.status.setText(line)
        if self.on_save is not None:
            self.on_save(changed)
        return changed


def build(screen, on_save=None, theme=None, language=None):
    """The page widget for a screen answer from `settings_view.screen`."""
    if not isinstance(screen, dict) or "fields" not in screen:
        raise ValueError("a settings screen is needed")
    page = SettingsPage(screen, on_save=on_save, language=language)
    if theme is not None:
        import app_chrome
        page.setStyleSheet(app_chrome.glass_qss(theme))
    return page
