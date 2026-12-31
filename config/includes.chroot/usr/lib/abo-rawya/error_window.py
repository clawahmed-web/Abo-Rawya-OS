"""The error panel, drawn. The window shows what `error_panel` decided.

`error_panel` answers the question "what does this window look like" as data: a
title, a headline, the blocks, the buttons and a size. This module is the drawing:
one label per block, one button per entry in the answer, and nothing decided here.

Two rules:

* The window never invents text. Everything it shows comes from the panel data, so
  a test can compare the two.
* The two buttons that touch the outside world are injected: copying goes through a
  clipboard the caller passes, and opening the folder goes through a launcher the
  caller passes. Nothing starts a process by itself.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import error_panel
from localization import apply_direction, apply_font, bridge as _bridge, load_language as _load_language

BAD_REPORT = "النافذة محتاجة تفاصيل الخطأ."


def _t(text):
    return _bridge(text, _load_language())


class ErrorWindow(QWidget):
    def __init__(self, report, launcher=None, clipboard=None):
        super().__init__()
        self.data = error_panel.panel(report)
        self.launcher = launcher
        self._clipboard = clipboard
        self.message = None
        self.setWindowTitle(self.data["title"])
        self.resize(self.data["width"], self.data["height"])
        self.setMinimumHeight(self.data["height"])
        layout = QVBoxLayout(self)
        self.title_label = QLabel(self.data["title"])
        self.title_label.setWordWrap(True)
        layout.addWidget(self.title_label)
        self.headline_label = QLabel(self.data["headline"])
        self.headline_label.setWordWrap(True)
        layout.addWidget(self.headline_label)
        self.block_labels = []
        for block in self.data["blocks"]:
            heading = QLabel(block["heading"])
            body = QLabel(block["body"])
            body.setWordWrap(True)
            layout.addWidget(heading)
            layout.addWidget(body)
            self.block_labels.append((heading, body))
        self.message_label = QLabel("")
        self.message_label.setWordWrap(True)
        layout.addWidget(self.message_label)
        row = QHBoxLayout()
        self.buttons = {}
        for button in self.data["buttons"]:
            widget = QPushButton(button["label"])
            widget.clicked.connect(lambda _=False, chosen=button: self.press(chosen))
            row.addWidget(widget)
            self.buttons[button["id"]] = widget
        layout.addLayout(row)
        apply_font(self, _load_language())
        apply_direction(self, _load_language())

    def clipboard(self):
        if self._clipboard is not None:
            return self._clipboard
        return QApplication.clipboard()

    def press(self, button):
        """What each button does, taken from the answer rather than assumed."""
        if not isinstance(button, dict) or "id" not in button:
            raise ValueError(BAD_REPORT)
        if button["id"] == error_panel.COPY:
            self.clipboard().setText(self.data["copy_text"])
            self.message_label.setText(_t("تم نسخ الشرح."))
            return True
        if button["id"] == error_panel.OPEN_FOLDER:
            path = button.get("path")
            if not path:
                raise ValueError(BAD_REPORT)
            if self.launcher is None:
                self.message_label.setText(_t("مفيش طريقة لفتح المكان في الجلسة دي."))
                return False
            self.launcher(path)
            self.message_label.setText(_t("اتفتح المكان."))
            return True
        if button["id"] == error_panel.CLOSE:
            self.close()
            return True
        raise ValueError(BAD_REPORT)

    def labels(self):
        """Every line of text this window shows, for a test to compare."""
        found = [self.title_label.text(), self.headline_label.text()]
        for heading, body in self.block_labels:
            found.extend([heading.text(), body.text()])
        return found
