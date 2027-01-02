"""The window a start shows when an update needs the owner's word.

`update_at_start` answers what the start found; this module draws it, and every line on
it comes from that answer. The window never rolls back, never clears a marker and never
picks for the owner.

Three rules:

* A choice that is offered is a choice that works. The one button that decides writes the
  answer where the next start reads it (`update_decision`); the button that decides
  nothing says so in its own words.
* The rollback is not offered as a button, because the path that would carry it out is not
  wired yet, and the window says exactly that instead of showing a button that does
  nothing.
* Nothing is invented here: the line, the record path and the state all come from the
  answer, so a test can compare the two.
"""
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import interrupted_update
import localization

TITLE_INTERRUPTED = "تحديث ماخلصش"
TITLE_UNKNOWN = "تحديث محتاج قرارك"
TITLE = "التحديث"

RECORD_NOTE = "قرارك بيتكتب في الملف ده، والدخول اللي بعده بيقراه:"
RECORD_NOTE_ELSEWHERE = ("القرار مش من هنا؛ ولما مسار التحديث يتوصّل، بيتكتب في الملف ده:")
NOTHING_ALONE = "مفيش حاجة هتتعمل لوحدها."

CONTINUE_BUTTON = "إكمال بالنسخة اللي على الجهاز"
KEEP_BUTTON = "سيبها زي ما هي"
CLOSE = "تمام"


def title_for(state):
    """The window's title for a state: an unfinished update is not an unknown one."""
    if state == interrupted_update.INTERRUPTED:
        return TITLE_INTERRUPTED
    if state == interrupted_update.UNKNOWN:
        return TITLE_UNKNOWN
    return TITLE


def _short(path_text):
    """The record's path with the home folder written as ~, the way an owner reads it."""
    text = str(path_text or "")
    home = str(Path.home())
    if home and text.startswith(home):
        return "~" + text[len(home):]
    return text


def _label(text, card, name):
    label = QLabel(text, card)
    label.setObjectName(name)
    label.setWordWrap(True)
    label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
    return label


def build(result, theme=None, language=None, on_continue=None, on_close=None):
    """The window for one answer from `update_at_start.check`.

    `on_continue` is the owner's answer - it is called before the window closes, and the
    caller writes it down. `on_close` is a plain close, and it decides nothing.
    """
    if not isinstance(result, dict):
        raise ValueError("النافذة محتاجة نتيجة التحقق من التحديث.")
    state = result.get("state")
    window = QWidget()
    window.setObjectName("UpdateDecisionWindow")
    if theme is not None:
        import app_chrome
        window.setStyleSheet(theme.stylesheet() + app_chrome.glass_qss(theme))
    window.setWindowTitle(title_for(state))
    window.resize(760, 460)
    outer = QVBoxLayout(window)
    outer.setContentsMargins(40, 36, 40, 36)
    row = QHBoxLayout()
    row.addStretch(1)
    card = QFrame(window)
    card.setObjectName("Card")
    card.setMaximumWidth(680)
    card.setMinimumWidth(560)
    card.setStyleSheet(
        "QFrame#Card{background:rgba(255,255,255,12);"
        "border:1px solid rgba(255,255,255,26);border-radius:18px;}")
    inside = QVBoxLayout(card)
    inside.setContentsMargins(26, 22, 26, 22)

    window.title_label = _label(title_for(state), card, "UpdateDecisionTitle")
    inside.addWidget(window.title_label)
    window.line_label = _label(result.get("line") or "", card, "UpdateDecisionLine")
    inside.addWidget(window.line_label)

    # What each choice means, so the owner reads it before he presses anything.
    window.meanings = []
    for text in result.get("meanings") or ():
        label = _label("• " + str(text), card, "UpdateDecisionMeaning")
        inside.addWidget(label)
        window.meanings.append(label)

    window.note_label = _label(NOTHING_ALONE, card, "UpdateDecisionNote")
    inside.addWidget(window.note_label)
    note = (RECORD_NOTE if state == interrupted_update.INTERRUPTED
            else RECORD_NOTE_ELSEWHERE)
    inside.addWidget(_label(note, card, "UpdateDecisionRecordNote"))
    # A path is left-to-right by nature: drawn inside an Arabic sentence it comes out
    # split and reordered, so it gets its own line in its own direction.
    window.path_label = QLabel(_short(result.get("record_path")), card)
    window.path_label.setObjectName("UpdateDecisionPath")
    window.path_label.setWordWrap(True)
    window.path_label.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
    window.path_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
    inside.addWidget(window.path_label)

    window.buttons = []

    def make_button(text, handler, name, primary):
        button = QPushButton(text, card)
        button.setObjectName(name)
        if primary:
            button.setDefault(True)

        def pressed():
            if handler is not None:
                handler()
            window.close()

        button.clicked.connect(pressed)
        window.buttons.append(button)
        return button

    window.continue_button = None
    if state == interrupted_update.INTERRUPTED:
        window.continue_button = make_button(CONTINUE_BUTTON, on_continue,
                                             "UpdateDecisionContinue", True)
        window.close_button = make_button(KEEP_BUTTON, on_close,
                                          "UpdateDecisionClose", False)
        inside.addWidget(window.continue_button, 0, Qt.AlignmentFlag.AlignLeft)
        inside.addWidget(window.close_button, 0, Qt.AlignmentFlag.AlignLeft)
    else:
        window.close_button = make_button(CLOSE, on_close, "UpdateDecisionClose", False)
        inside.addWidget(window.close_button, 0, Qt.AlignmentFlag.AlignLeft)
    window.keep_button = window.close_button

    row.addWidget(card, 0)
    row.addStretch(1)
    outer.addStretch(1)
    outer.addLayout(row, 0)
    outer.addStretch(1)
    localization.apply_direction(window, language)
    localization.apply_font(window, language)
    return window
