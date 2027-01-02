"""The update screen, drawn: the six steps, their state, and the reason it stopped.

`update_page` answers as data - the steps, the verdict and the reason in the words of the
module that refused. This module draws that answer and decides nothing:

* A step's state is shown, not implied: done, running, waiting, failed, refused and not
  needed each have their own word and their own colour, so a running step never looks
  like a finished one.
* The run button is enabled only when the page says the update may run, and the owner's
  word is what makes it say that.
* The refusal line is shown whole, with the name of the module that said no.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QVBoxLayout, QWidget)

import localization
import update_page

TITLE = "تحديث النظام"
WORD_LABEL = "كلمة المالك (رقم النسخة الجديدة):"
WORD_PLACEHOLDER = "اكتب رقم النسخة"
RUN = "نفّذ التحديث"
STEPS_TITLE = "خطوات التحديث"
NOTHING = "مفيش تحديث معروض."

STATE_WORDS = {
    update_page.DONE: "تم",
    update_page.RUNNING: "جاري",
    update_page.WAITING: "مستني",
    update_page.FAILED: "فشل",
    update_page.REFUSED: "مرفوض",
    update_page.SKIPPED: "مش محتاج",
}

STATE_COLOURS = {
    update_page.DONE: "#7ee2a8",
    update_page.RUNNING: "#ffd166",
    update_page.WAITING: "rgba(255,255,255,110)",
    update_page.FAILED: "#ff8a8a",
    update_page.REFUSED: "#ff8a8a",
    update_page.SKIPPED: "rgba(255,255,255,90)",
}


def badge_qss(state):
    """The state's own colour, so a running step never reads as a finished one."""
    colour = STATE_COLOURS.get(state, "rgba(255,255,255,110)")
    weight = "600" if state in (update_page.RUNNING, update_page.FAILED,
                                update_page.REFUSED) else "400"
    return ("QLabel{color:%s;font-weight:%s;border:1px solid %s;"
            "border-radius:8px;padding:1px 8px;}" % (colour, weight, colour))


def build(page, theme=None, language=None, on_word=None, on_run=None):
    """The screen for one answer from `update_page.screen`."""
    if not isinstance(page, dict):
        raise ValueError("الشاشة محتاجة صفحة التحديث.")
    window = QWidget()
    window.setObjectName("UpdateScreen")
    if theme is not None:
        import app_chrome
        window.setStyleSheet(theme.stylesheet() + app_chrome.glass_qss(theme))
    window.resize(860, 620)
    outer = QVBoxLayout(window)
    outer.setContentsMargins(28, 24, 28, 24)

    card = QFrame(window)
    card.setObjectName("Card")
    card.setStyleSheet(
        "QFrame#Card{background:rgba(255,255,255,12);"
        "border:1px solid rgba(255,255,255,26);border-radius:18px;}")
    inside = QVBoxLayout(card)
    inside.setContentsMargins(26, 22, 26, 22)

    window.title_label = QLabel(TITLE, card)
    window.title_label.setObjectName("UpdateTitle")
    inside.addWidget(window.title_label)

    window.verdict_label = QLabel(page.get("line") or NOTHING, card)
    window.verdict_label.setObjectName("UpdateVerdict")
    window.verdict_label.setWordWrap(True)
    window.verdict_label.setStyleSheet(
        "color:%s;" % ("#ff8a8a" if not page.get("may_run") else "rgba(255,255,255,200)"))
    inside.addWidget(window.verdict_label)

    window.word_label = QLabel(WORD_LABEL, card)
    window.word_label.setObjectName("UpdateWordLabel")
    inside.addWidget(window.word_label)
    window.word_field = QLineEdit(card)
    window.word_field.setObjectName("UpdateWord")
    window.word_field.setPlaceholderText(WORD_PLACEHOLDER)
    window.word_field.setText(str(page.get("word_text") or ""))
    if on_word is not None:
        window.word_field.textChanged.connect(on_word)
    inside.addWidget(window.word_field)

    window.run_button = QPushButton(RUN, card)
    window.run_button.setObjectName("UpdateRun")
    window.run_button.setEnabled(bool(page.get("may_run")))
    # A disabled button must not invite the click: dimmer, not just unclickable.
    window.run_button.setStyleSheet(
        "QPushButton#UpdateRun:disabled{background:rgba(255,255,255,22);"
        "color:rgba(255,255,255,95);border:1px solid rgba(255,255,255,40);}")
    if on_run is not None:
        window.run_button.clicked.connect(lambda: on_run(window.word_field.text()))
    inside.addWidget(window.run_button, 0, Qt.AlignmentFlag.AlignLeft)

    window.steps_title = QLabel(STEPS_TITLE, card)
    window.steps_title.setObjectName("UpdateStepsTitle")
    inside.addWidget(window.steps_title)

    window.step_rows = []
    for step in page.get("steps") or []:
        row = QWidget(card)
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        text = QLabel("{}. {}".format(step["index"], step["text"]), row)
        text.setWordWrap(True)
        text.setObjectName("UpdateStepText")
        badge = QLabel(STATE_WORDS.get(step["state"], step["state"]), row)
        badge.setObjectName("UpdateStepBadge")
        badge.setStyleSheet(badge_qss(step["state"]))
        note = QLabel(step.get("note") or "", row)
        note.setObjectName("UpdateStepNote")
        note.setWordWrap(True)
        line.addWidget(text, 1)
        line.addWidget(badge, 0)
        inside.addWidget(row)
        if note.text():
            inside.addWidget(note)
        window.step_rows.append({"row": row, "text": text, "badge": badge, "note": note})

    outer.addWidget(card)
    localization.apply_direction(window, language)
    localization.apply_font(window, language)
    return window
