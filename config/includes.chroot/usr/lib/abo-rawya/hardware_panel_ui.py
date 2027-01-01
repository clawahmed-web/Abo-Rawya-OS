"""The hardware panel as a window: the devices, their drivers, and what needs a look.

The reading, the naming and the verdict all belong to other modules
(`pci_sysfs`, `hardware_panel`, `hardware_view`). This file draws the panel it is
given and nothing else. There is no button here that loads, installs or removes a
driver: the panel is a reading, and a reading does not act.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
                             QVBoxLayout, QWidget)
from PyQt6.QtGui import QColor

TONE = {"covered": "#7ad19a", "kernel_module": "#f2c14e", "no_driver": "#f2705d"}


class DeviceRow(QFrame):
    """One device: a dot for its verdict, its name, and the reason in words."""

    def __init__(self, row, parent=None):
        super().__init__(parent)
        self.setObjectName("DeviceRow")
        self.setStyleSheet("#DeviceRow{border-bottom:1px solid rgba(255,255,255,26);}")
        self.row = row
        box = QHBoxLayout(self)
        box.setContentsMargins(12, 8, 12, 8)
        box.setSpacing(10)
        self.dot = QLabel(self)
        self.dot.setObjectName("Dot")
        self.dot.setFixedSize(8, 8)
        self.dot.setStyleSheet("background:{};border-radius:4px;".format(
            TONE.get(row["verdict"], "#9aa4b8")))
        self.dot.setToolTip(row["reason"])
        # The dot leads the line, so it sits where the reading starts: on the right
        # in a right-to-left window, never floating at the far edge.
        box.addWidget(self.dot, 0, Qt.AlignmentFlag.AlignTop)
        # One line per device: the name, then what the kernel says about its
        # driver, exactly as `hardware_view.line` words it.
        self.label = QLabel(row["line"])
        self.label.setObjectName("Value")
        self.label.setWordWrap(True)
        box.addWidget(self.label, 1)
        self.name_label = self.label


class HardwarePanel(QWidget):
    """The panel: a title, one summary line, what needs a look, then every device."""

    def __init__(self, panel, parent=None, language=None):
        super().__init__(parent)
        self.setObjectName("HardwarePanel")
        # The direction comes from the window, which takes it from the language.
        import hardware_view
        if language is None:
            try:
                import localization
                language = localization.load_language()
            except Exception:
                language = hardware_view.DEFAULT_LANGUAGE
        self.language = hardware_view.language_of(language)
        said = hardware_view.words(self.language)
        self.panel = panel
        box = QVBoxLayout(self)
        box.setContentsMargins(22, 18, 22, 18)
        box.setSpacing(10)

        self.title = QLabel(panel["title"])
        self.title.setObjectName("H1")
        box.addWidget(self.title)

        self.summary = QLabel(panel["summary"])
        self.summary.setObjectName("Muted")
        self.summary.setWordWrap(True)
        box.addWidget(self.summary)

        attention = panel.get("attention") or []
        self.attention_title = QLabel(said["attention"] if attention else said["clear"])
        self.attention_title.setObjectName("H2")
        box.addWidget(self.attention_title)

        self.rows = []
        for row in panel.get("rows") or []:
            widget = DeviceRow(row, self)
            box.addWidget(widget)
            self.rows.append(widget)

        self.note = QLabel(panel.get("note") or "")
        self.note.setObjectName("Muted")
        self.note.setWordWrap(True)
        box.addWidget(self.note)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 90))
        self.setGraphicsEffect(shadow)

    def attention_rows(self):
        """The rows whose verdict is not covered, in the order they are drawn."""
        return [widget for widget in self.rows if widget.row["verdict"] != "covered"]


def build(panel, theme=None, language=None):
    """The panel widget for a panel answer from `hardware_view`.

    With a theme the panel wears the same glass as the rest of the shell; without
    one it still draws, which is what the offscreen tests use.
    """
    if not isinstance(panel, dict) or "rows" not in panel:
        raise ValueError("a panel answer is needed")
    widget = HardwarePanel(panel, language=language)
    if theme is not None:
        import app_chrome
        widget.setStyleSheet(app_chrome.glass_qss(theme))
    return widget
