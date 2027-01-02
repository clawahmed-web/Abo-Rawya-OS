"""The window a start shows when an update needs the owner's word.

`update_at_start` answers what the start found; this module draws it. The window says
what happened, names the two things the owner can do, and closes. It never rolls back,
never clears a marker and never picks for him: a screen that quietly repairs an update
is a screen that loses a system quietly.

Two rules:

* Every line on the window comes from the answer, so a test can compare the two and
  nothing is invented here.
* One button, and it only closes. The decision is the owner's, taken where a rollback
  can actually be written, not by clicking a login window.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

import interrupted_update
import localization

TITLE_INTERRUPTED = "تحديث ماخلصش"
TITLE_UNKNOWN = "تحديث محتاج قرارك"
TITLE = "التحديث"
NOTE = "مفيش حاجة هتتعمل لوحدها. القرار قرارك."
CLOSE = "تمام"


def title_for(state):
    """The window's title for a state: an unfinished update is not an unknown one."""
    if state == interrupted_update.INTERRUPTED:
        return TITLE_INTERRUPTED
    if state == interrupted_update.UNKNOWN:
        return TITLE_UNKNOWN
    return TITLE


def build(result, theme=None, language=None, on_close=None):
    """The window for one answer from `update_at_start.check`."""
    if not isinstance(result, dict):
        raise ValueError("النافذة محتاجة نتيجة التحقق من التحديث.")
    window = QWidget()
    window.setObjectName("UpdateDecisionWindow")
    if theme is not None:
        import app_chrome
        window.setStyleSheet(theme.stylesheet() + app_chrome.glass_qss(theme))
    window.setWindowTitle(title_for(result.get("state")))
    window.resize(720, 420)
    outer = QVBoxLayout(window)
    outer.setContentsMargins(40, 36, 40, 36)
    row = QHBoxLayout()
    row.addStretch(1)
    card = QFrame(window)
    card.setObjectName("Card")
    card.setMaximumWidth(640)
    card.setMinimumWidth(520)
    card.setStyleSheet(
        "QFrame#Card{background:rgba(255,255,255,12);"
        "border:1px solid rgba(255,255,255,26);border-radius:18px;}")
    inside = QVBoxLayout(card)
    inside.setContentsMargins(26, 22, 26, 22)

    window.title_label = QLabel(title_for(result.get("state")), card)
    window.title_label.setObjectName("UpdateDecisionTitle")
    window.title_label.setWordWrap(True)
    window.title_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    inside.addWidget(window.title_label)

    window.line_label = QLabel(result.get("line") or "", card)
    window.line_label.setObjectName("UpdateDecisionLine")
    window.line_label.setWordWrap(True)
    window.line_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
    inside.addWidget(window.line_label)

    window.option_labels = []
    for option in result.get("options") or ():
        label = QLabel("• " + str(option), card)
        label.setObjectName("UpdateDecisionOption")
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        inside.addWidget(label)
        window.option_labels.append(label)

    window.note_label = QLabel(NOTE, card)
    window.note_label.setObjectName("UpdateDecisionNote")
    window.note_label.setWordWrap(True)
    window.note_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
    inside.addWidget(window.note_label)

    window.close_button = QPushButton(CLOSE, card)
    window.close_button.setObjectName("UpdateDecisionClose")
    window.close_button.clicked.connect(lambda: (on_close and on_close()) or window.close())
    inside.addWidget(window.close_button, 0, Qt.AlignmentFlag.AlignLeft)

    row.addWidget(card, 0)
    row.addStretch(1)
    outer.addStretch(1)
    outer.addLayout(row, 0)
    outer.addStretch(1)
    localization.apply_direction(window, language)
    localization.apply_font(window, language)
    return window
