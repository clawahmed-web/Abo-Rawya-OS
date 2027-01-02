"""The window a first start shows: the questions, on the program's own glass.

The questions belong to `first_boot`, the record to `first_boot_state`, the drawing
to `first_boot_ui`. This module puts that page in a window the launcher can show
before the hub exists, and closes itself when the setup is finished.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

import first_boot_ui
import window_title


def build(setup, theme=None, language=None, on_finish=None):
    """A window holding the setup page, with the page itself still reachable."""
    window = QWidget()
    window.setObjectName("FirstBootWindow")
    # The title bar says what this window is. Without it Qt names the window after
    # the script that opened it, and the owner reads `first_boot_launch.py` at the
    # top of his own operating system.
    window_title.apply(window, window_title.FIRST_START, language)
    if theme is not None:
        import app_chrome
        window.setStyleSheet(theme.stylesheet() + app_chrome.glass_qss(theme))
    # A short screen must scroll rather than cut: the question, its answers and the
    # button that moves on all have to stay reachable on a small laptop.
    area = QScrollArea(window)
    area.setObjectName("FirstBootScroll")
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    area.setStyleSheet(
        "QScrollArea{background:transparent;border:none;}"
        "QScrollArea > QWidget > QWidget{background:transparent;}"
        "QScrollBar:vertical{background:transparent;width:10px;margin:8px 2px;}"
        "QScrollBar::handle:vertical{background:rgba(255,255,255,70);"
        "border-radius:3px;min-height:36px;}"
        "QScrollBar::handle:vertical:hover{background:rgba(255,255,255,140);}"
        "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;"
        "background:transparent;}"
        "QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{"
        "background:transparent;}")
    body = QWidget()
    body.setObjectName("FirstBootBody")
    outer = QVBoxLayout(body)
    outer.setContentsMargins(40, 40, 40, 40)
    row = QHBoxLayout()
    row.addStretch(1)
    # The questions sit on a surface of their own, the way every other page does:
    # words floating on the window background read as an unfinished screen.
    card = QFrame(body)
    card.setObjectName("Card")
    card.setMaximumWidth(760)
    card.setMinimumWidth(620)
    card.setStyleSheet(
        "QFrame#Card{background:rgba(255,255,255,12);"
        "border:1px solid rgba(255,255,255,26);border-radius:18px;}")
    inside = QVBoxLayout(card)
    inside.setContentsMargins(26, 22, 26, 22)
    # The card already decides how wide the questions are, so the page is drawn as
    # itself and the card keeps the answers at its top instead of floating them.
    column = first_boot_ui.build(setup, language=language, on_finish=on_finish)
    column.setMinimumWidth(560)
    inside.addWidget(column)
    inside.addStretch(1)
    row.addWidget(card, 0)
    row.addStretch(1)
    # The card is as tall as its questions: a full-height card around three lines
    # looks like a page that failed to load.
    outer.addStretch(1)
    outer.addLayout(row, 0)
    outer.addStretch(1)
    area.setWidget(body)
    box = QVBoxLayout(window)
    box.setContentsMargins(0, 0, 0, 0)
    box.addWidget(area)
    # The window answers for the page it shows, the way the shell's panel does.
    window.page = getattr(column, "page", column)
    window.column = column
    window.card = card
    window.area = area
    return window
