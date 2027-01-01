"""A notification as a card above the bar: its text, its actions, and where it sits.

`notification_plan` owns the questions (which notifications are worth showing, how
they read in one line, how loud they are, whether they may interrupt). This file
draws one of them and answers where the card goes. It claims no name on the bus
and sends nothing: the desktop's notification service is still the one that
delivers, and this card is what the bar would show if the owner wants it there.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel,
                             QPushButton, QVBoxLayout, QWidget)
from PyQt6.QtGui import QColor

import notification_plan

TONE_COLOUR = {"ok": "#7ad19a", "accent": "#8f7cf5", "bad": "#f2705d"}
CARD_WIDTH = 360
MARGIN = 12


def place(card_size, window_size, bar_rect, margin=MARGIN):
    """Where the card sits: above the bar, inside the window, on the reading's side.

    ``card_size`` and ``window_size`` are (width, height); ``bar_rect`` is
    (x, y, width, height) of the floating bar. The card never leaves the window and
    never covers the bar: it is lifted above it by the margin.
    """
    for name, value in (("card_size", card_size), ("window_size", window_size)):
        if not isinstance(value, tuple) or len(value) != 2:
            raise ValueError("a size is a (width, height) pair")
        if any(type(part) is not int or part < 0 for part in value):
            raise ValueError("a size is whole numbers")
    if not isinstance(bar_rect, tuple) or len(bar_rect) != 4:
        raise ValueError("a bar is an (x, y, width, height) tuple")
    if any(type(part) is not int for part in bar_rect):
        raise ValueError("a bar is whole numbers")
    if type(margin) is not int or margin < 0:
        raise ValueError("a margin is a whole number")

    window_w, window_h = window_size
    card_w, card_h = card_size
    bar_x, bar_y, bar_w, bar_h = bar_rect
    x = bar_x + bar_w - card_w
    x = max(margin, min(x, window_w - card_w - margin))
    y = bar_y - card_h - margin
    if y < margin:
        y = margin
    return (x, y)


class ActionButton(QPushButton):
    """One action from the notification, with its id kept for the caller."""

    def __init__(self, label, parent=None):
        super().__init__(label, parent)
        self.action_id = label
        self.setObjectName("NoticeAction")
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class NotificationCard(QFrame):
    """The card: a tone strip, the app, the summary, the body and the actions."""

    def __init__(self, notification, parent=None):
        if not isinstance(notification, notification_plan.Notification):
            raise ValueError("a card belongs to a notification")
        super().__init__(parent)
        self.notification = notification
        self.setObjectName("NoticeCard")
        self.setFixedWidth(CARD_WIDTH)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        # The card carries its own look: a notification is drawn by this module, so
        # its buttons must not fall back to the desktop's default ones.
        self.setStyleSheet(
            "#NoticeCard{background:rgba(18,26,48,235);"
            "border:1px solid rgba(255,255,255,55);border-radius:14px;}"
            "#NoticeApp{color:rgba(190,205,235,190);font-size:11px;}"
            "#NoticeSummary{color:#ffffff;font-size:14px;font-weight:600;}"
            "#NoticeBody{color:rgba(214,224,242,215);font-size:12px;}"
            "#NoticeAction{background:rgba(255,255,255,26);color:#eaf1ff;"
            "border:1px solid rgba(255,255,255,60);border-radius:8px;"
            "padding:5px 12px;font-size:12px;}"
            "#NoticeAction:hover{background:rgba(255,255,255,48);"
            "border-color:rgba(255,255,255,110);}"
            "#NoticeAction:pressed{background:rgba(255,255,255,18);}")
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(30)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 110))
        self.setGraphicsEffect(shadow)

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 14, 0)
        row.setSpacing(12)
        self.strip = QFrame(self)
        self.strip.setObjectName("NoticeTone")
        self.strip.setFixedWidth(4)
        self.strip.setStyleSheet("background:{};border:0;".format(
            TONE_COLOUR[notification_plan.tone(notification)]))
        row.addWidget(self.strip)

        box = QVBoxLayout()
        box.setContentsMargins(0, 12, 0, 12)
        box.setSpacing(6)
        self.app = QLabel(notification.app)
        self.app.setObjectName("NoticeApp")
        self.summary = QLabel(notification.summary)
        self.summary.setObjectName("NoticeSummary")
        self.summary.setWordWrap(True)
        box.addWidget(self.app)
        box.addWidget(self.summary)
        self.body = None
        if notification.body.strip():
            self.body = QLabel(notification.body)
            self.body.setObjectName("NoticeBody")
            self.body.setWordWrap(True)
            box.addWidget(self.body)
        self.actions = []
        if notification.actions:
            buttons = QHBoxLayout()
            buttons.setSpacing(8)
            for action in notification.actions:
                button = ActionButton(action, self)
                self.actions.append(button)
                buttons.addWidget(button)
            buttons.addStretch(1)
            box.addLayout(buttons)
        row.addLayout(box, 1)


def build(notification):
    """The card widget for one notification."""
    return NotificationCard(notification)
