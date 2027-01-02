"""The first-boot screen drawn: one question, the answers it accepts, and the way on.

The questions and the rules belong to `first_boot`, the words to `first_boot_view`;
this file draws one step, records the answer through `Setup.answer`, and moves on.
It offers no password field at all, and it never says the engine is ready.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QCheckBox, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QVBoxLayout, QWidget)

import first_boot
import first_boot_view

# A line of setup text stays readable up to about this width; past it the eye loses
# the end of the sentence on the way back to the next one.
MAX_COLUMN_WIDTH = 680


class FirstBootPage(QWidget):
    """The setup as a page: the current question, its answers, and the progress."""

    def __init__(self, setup, language=None, on_finish=None, parent=None):
        super().__init__(parent)
        self.setObjectName("FirstBootPage")
        if language is None:
            try:
                import localization
                language = localization.load_language()
            except Exception:
                language = first_boot_view.DEFAULT_LANGUAGE
        self.language = first_boot_view.language_of(language)
        self.said = first_boot_view.words(self.language)
        if not isinstance(setup, first_boot.Setup):
            raise ValueError("a first-boot page needs the setup that owns the questions")
        self.setup = setup
        self.on_finish = on_finish
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(22, 18, 22, 22)
        self.box.setSpacing(10)
        self.title = QLabel("")
        self.title.setObjectName("H1")
        self.box.addWidget(self.title)
        self.progress = QLabel("")
        self.progress.setObjectName("Muted")
        self.box.addWidget(self.progress)
        self.question = QLabel("")
        self.question.setObjectName("H2")
        self.question.setWordWrap(True)
        self.box.addWidget(self.question)
        self.answers = QWidget()
        # The answers sit on the surface they are drawn on: a plain container here
        # paints the theme's window colour as a bar across the card.
        self.answers.setStyleSheet("background: transparent;")
        self.answers_box = QVBoxLayout(self.answers)
        self.answers_box.setContentsMargins(0, 0, 0, 0)
        self.answers_box.setSpacing(6)
        self.box.addWidget(self.answers)
        self.message = QLabel("")
        self.message.setObjectName("Error")
        self.message.setWordWrap(True)
        self.box.addWidget(self.message)
        self.rows_box = QVBoxLayout()
        self.rows_box.setSpacing(4)
        self.box.addLayout(self.rows_box)
        self.rows = []
        bottom = QHBoxLayout()
        bottom.addStretch(1)
        self.next_button = QPushButton(self.said["next"])
        self.next_button.setObjectName("Primary")
        self.next_button.clicked.connect(self.advance)
        bottom.addWidget(self.next_button)
        self.box.addLayout(bottom)
        self.note = QLabel("")
        self.note.setObjectName("Muted")
        self.note.setWordWrap(True)
        self.box.addWidget(self.note)
        self.box.addStretch(1)
        self.controls = {}
        self.refresh()

    # --- drawing one step -------------------------------------------------
    def _clear_answers(self):
        for widget in self.controls.values():
            widget.setParent(None)
            widget.deleteLater()
        self.controls = {}

    def _clear_rows(self):
        for widget in self.rows:
            widget.setParent(None)
            widget.deleteLater()
        self.rows = []

    def _button(self, value, label):
        button = QPushButton(label)
        button.setObjectName("Ghost")
        button.clicked.connect(lambda: self.answer(value))
        self.answers_box.addWidget(button, 0, Qt.AlignmentFlag.AlignLeft
                                   if self.language == "en" else Qt.AlignmentFlag.AlignRight)
        self.controls[value] = button
        return button

    def _draw_answers(self, screen):
        step = screen["step"]
        if step == "region":
            field = QLineEdit()
            field.setPlaceholderText("Africa/Cairo")
            self.answers_box.addWidget(field)
            self.controls["field"] = field
            return
        if step == "account":
            # No password field: the owner sets his own password where it belongs.
            self._button("set", self.said["account_done"])
            return
        if step == "privacy":
            telemetry = QCheckBox(self.said["privacy_telemetry"])
            crashes = QCheckBox(self.said["privacy_crashes"])
            for box in (telemetry, crashes):
                self.answers_box.addWidget(box)
            self.controls["telemetry"] = telemetry
            self.controls["crash_reports"] = crashes
            return
        for value, label in screen["options"]:
            self._button(value, label)

    def refresh(self):
        screen = first_boot_view.screen(self.setup, self.language)
        self.screen = screen
        self._clear_answers()
        self._clear_rows()
        self.title.setText(screen["title"])
        self.progress.setText(screen["progress"])
        self.question.setText(screen["question"])
        self.note.setText(screen["note"])
        self.next_button.setText(self.said["finish"] if screen["finished"] else self.said["next"])
        if screen["finished"]:
            for row in screen["rows"]:
                label = QLabel("{}  {}".format(row["label"], row["value"]))
                label.setObjectName("Value")
                self.rows_box.addWidget(label)
                self.rows.append(label)
        else:
            self._draw_answers(screen)
        return screen

    # --- taking an answer -------------------------------------------------
    def answer(self, value):
        """Record one answer through the setup, then show the next question."""
        step = self.screen["step"]
        try:
            if step == "privacy":
                value = {"telemetry": bool(self.controls["telemetry"].isChecked()),
                         "crash_reports": bool(self.controls["crash_reports"].isChecked())}
            elif step == "account":
                value = {"set": True}
            elif step == "region":
                value = self.controls["field"].text().strip()
            self.setup.answer(step, value)
        except ValueError as error:
            self.message.setText(str(error))
            return None
        self.message.setText("")
        return self.refresh()

    def advance(self):
        """The button: take the typed answer, or finish and say what is still owed."""
        if self.screen["finished"]:
            return self.on_finish() if self.on_finish else None
        if self.screen["step"] in ("region", "privacy", "account"):
            return self.answer(self.controls["field"].text() if "field" in self.controls else None)
        self.message.setText(self.said["missing"].format(", ".join(self.setup.missing())))
        return None


def build(setup, theme=None, language=None, on_finish=None, center=False):
    """The page, or the page in a column on a wide window.

    A setup question is one short line and a few answers. Stretched across a whole
    desktop it leaves a field of empty glass with the words pushed into a corner, so
    the window asks for `center=True` and gets the questions in a readable column.
    """
    page = FirstBootPage(setup, language=language, on_finish=on_finish)
    if theme is not None:
        import app_chrome
        page.setStyleSheet(app_chrome.glass_qss(theme))
    if not center:
        return page
    column = QWidget()
    column.setObjectName("FirstBootColumn")
    outer = QVBoxLayout(column)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.addStretch(1)
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.addStretch(1)
    page.setMaximumWidth(MAX_COLUMN_WIDTH)
    # The column takes the room it is offered up to its limit: sized to its longest
    # line instead, a question wraps into three words a line in the middle of a window.
    page.setMinimumWidth(min(MAX_COLUMN_WIDTH, 560))
    row.addWidget(page, 1)
    row.addStretch(1)
    outer.addLayout(row, 0)
    outer.addStretch(1)
    column.page = page
    return column
