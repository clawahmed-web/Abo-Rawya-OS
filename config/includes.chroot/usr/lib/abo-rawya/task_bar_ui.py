"""The floating bar as widgets: capsules, the clock, and the card above them.

The readings come from `system_status` and the wording from `task_bar`. This file
only draws, and it re-reads on a timer, so a number on the bar is never a
leftover from when the window opened.
"""
import datetime

from PyQt6.QtCore import QPoint, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPolygon
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

import app_chrome as chrome
import system_status
import task_bar as owner

BAR_HEIGHT = chrome.task_bar_height(900)
CARD_SPACE = 132
MARGIN = 20
TONE_COLOURS = {
    owner.OK: QColor("#5ee08a"),
    owner.WARN: QColor("#f5c451"),
    owner.BAD: QColor("#f2796f"),
    owner.ACCENT: QColor("#9c8cff"),
}


class Ring(QWidget):
    """The pill's little ring: it fills with the share and takes the tone."""

    def __init__(self, pill, parent=None):
        super().__init__(parent)
        self._pill = pill
        self.setFixedSize(18, 18)

    def sizeHint(self):
        """The ring's size, so a capsule measured before it is laid out is not short."""
        from PyQt6.QtCore import QSize
        return QSize(18, 18)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 46))
        painter.drawEllipse(2, 2, 14, 14)
        pen = QPen(TONE_COLOURS[self._pill.tone], 3.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        share = max(float(self._pill.share), 0.06)
        painter.drawArc(2, 2, 14, 14, 90 * 16, -int(360 * 16 * share))


class Mark(QWidget):
    """The small mark at the start of the bar: a rounded tile with a ring in it."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(30, 30)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 40))
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 9, 9)
        pen = QPen(QColor("#ffffff"), 2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(8, 8, 14, 14, 40 * 16, 280 * 16)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#9c8cff"))
        painter.drawEllipse(13, 13, 5, 5)


class PillWidget(QWidget):
    """One capsule: a ring, a value, and a hover that asks for the card."""

    hovered = pyqtSignal(object)

    def __init__(self, pill, parent=None):
        super().__init__(parent)
        self.pill = pill
        self.setObjectName("BarPill")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hover = False
        self.setToolTip(pill.label + ": " + pill.value + " " + pill.caption)
        row = QHBoxLayout(self)
        row.setContentsMargins(11, 5, 12, 5)
        row.setSpacing(7)
        self.ring = Ring(pill)
        row.addWidget(self.ring)
        self.value = QLabel(pill.value)
        self.value.setObjectName("BarValue")
        font = self.value.font()
        font.setPixelSize(14)
        font.setBold(True)
        self.value.setFont(font)
        # The reading reads in the order the language reads: English puts the name
        # first ("Memory 1.6 GB free"), Arabic puts the number first.
        import localization
        from PyQt6.QtCore import Qt as _Qt
        english = localization.load_language() != "ar"
        # The capsule itself follows the language too, so the reading is not laid
        # out right to left inside a left-to-right window.
        self.setLayoutDirection(_Qt.LayoutDirection.LeftToRight if english
                                else _Qt.LayoutDirection.RightToLeft)
        if english:
            row.removeWidget(self.value)
        self.name = QLabel(pill.label)
        self.name.setObjectName("BarName")
        name_font = QFont()
        name_font.setPixelSize(10)
        self.name.setFont(name_font)
        # The value is in both languages. It went missing in Arabic because this
        # branch only added the name and the caption, and a capsule that says
        # "الذاكرة فاضية" without a number is worse than one that says nothing.
        row.addWidget(self.name)
        row.addWidget(self.value)
        self.caption = QLabel(pill.caption)
        self.caption.setObjectName("BarCaption")
        small = self.caption.font()
        small.setPixelSize(11)
        self.caption.setFont(small)
        row.addWidget(self.caption)
        # A capsule is as wide as what is written in it: a clipped unit ("1.6 G")
        # is a wrong number, so the width comes from the measured text, not from
        # whatever the layout happened to give it.
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        # Measured from the widgets that are actually in the capsule, not from a
        # sum of guesses: a few pixels short cuts a unit off the number ("↓ 150 B"
        # instead of "↓ 150 B/s"), and the unit is part of the reading.
        self.setFixedWidth(self._needed())
        self.setFixedHeight(34)

    def _needed(self):
        """The width the capsule needs, measured on the fonts it is drawn with."""
        row = self.layout()
        margins = row.contentsMargins()
        texts = [(self.name, self.name.text()), (self.value, self.value.text()),
                 (self.caption, self.caption.text())]
        width = (margins.left() + margins.right() + self.ring.width()
                 + row.spacing() * 3 + 8)
        for widget, text in texts:
            # The bounding rectangle, not the advance: with an arrow and a slash in
            # a right-to-left capsule the advance under-measures and the last
            # character of the unit falls off.
            metrics = widget.fontMetrics()
            width += max(metrics.horizontalAdvance(text),
                         metrics.boundingRect(text).width()) + 6
        # The layout's own answer as a floor: in a right-to-left capsule the ring
        # and the margins are placed the other way round, and a sum of guesses
        # came up a few pixels short, which cut the "/s" off the number.
        return max(96, width, row.sizeHint().width() + 6)

    def _resize(self):
        """Measure again now: the font may have changed since the capsule was built."""
        wanted = self._needed()
        if wanted != self.width():
            self.setFixedWidth(wanted)

    def showEvent(self, event):
        super().showEvent(event)
        # Measured again once it is on screen: the stylesheet may hand the labels a
        # font the constructor did not have, and a capsule a few pixels short cuts
        # the unit off its own number.
        wanted = self._needed()
        if wanted != self.width():
            self.setFixedWidth(wanted)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self._hover:
            painter.setPen(QPen(QColor(255, 255, 255, 120), 1.0))
            painter.setBrush(QColor(255, 255, 255, 54))
        else:
            painter.setPen(QPen(QColor(255, 255, 255, 46), 1.0))
            painter.setBrush(QColor(*chrome.glass_color("pill")))
        radius = self.height() / 2
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), radius, radius)

    def showEvent(self, event):
        super().showEvent(event)
        # Once the fonts are resolved, the layout knows better than the estimate
        # did: take its width if it is larger, so nothing is ever cut.
        wanted = self.layout().sizeHint().width()
        if wanted > self.width():
            self.setFixedWidth(wanted)

    def set_hover(self, on):
        """The pill that opened the card says so, like the one under the pointer."""
        self._hover = bool(on)
        self.update()

    def enterEvent(self, event):
        self.hovered.emit(self.pill)

    def leaveEvent(self, event):
        self.hovered.emit(None)


class HoverCard(QFrame):
    """The card that opens above a pill: a title, then rows of real numbers."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("HoverCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        box = QVBoxLayout(self)
        box.setContentsMargins(14, 12, 14, 12)
        box.setSpacing(6)
        self.title = QLabel("")
        self.title.setObjectName("H2")
        box.addWidget(self.title)
        self.rows = QVBoxLayout()
        self.rows.setSpacing(4)
        box.addLayout(self.rows)
        box.addStretch(1)
        self._arrow = None

    def set_arrow(self, x):
        """Where the little arrow points, in this card's own coordinates."""
        self._arrow = x
        self.update()

    ARROW = 10

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        body = self.rect().adjusted(0, 0, -1, -self.ARROW - 1)
        radius = 14
        painter.setPen(QPen(QColor(255, 255, 255, 55), 1.0))
        painter.setBrush(QColor(*chrome.glass_color("hover_card")))
        painter.drawRoundedRect(body, radius, radius)
        if self._arrow is None:
            return
        x = max(radius + 6, min(self.width() - radius - 6, int(self._arrow)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPolygon(QPolygon([QPoint(x - 9, body.bottom() - 1),
                                      QPoint(x + 9, body.bottom() - 1),
                                      QPoint(x, body.bottom() + self.ARROW)]))

    def fill(self, title, rows):
        self.title.setText(title)
        while self.rows.count():
            item = self.rows.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        for name, value in rows:
            line = QWidget()
            line.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            row = QHBoxLayout(line)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(8)
            key = QLabel(name)
            key.setObjectName("Muted")
            row.addWidget(key)
            row.addStretch(1)
            number = QLabel(value)
            number.setObjectName("Value")
            row.addWidget(number)
            self.rows.addWidget(line)


class BarRow(QWidget):
    """The capsule itself: the mark, the pills, and the clock at the end."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("BarRow")
        self.setFixedHeight(BAR_HEIGHT)
        # The bar reads in the language's direction: the mark leads, the clock trails.
        import localization
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft
                                if localization.load_language() == "ar"
                                else Qt.LayoutDirection.LeftToRight)
        row = QHBoxLayout(self)
        row.setContentsMargins(26, 8, 16, 8)
        row.setSpacing(9)
        self.mark = Mark(self)
        row.addWidget(self.mark)
        self._row = row
        self.pills = []
        self.natural = 0
        self._widths = []
        self._all = []
        self._on_hover = None
        self.hidden = None
        self.clock = QLabel("")
        self.clock.setObjectName("BarClock")
        clock_font = self.clock.font()
        clock_font.setPixelSize(13)
        self.clock.setFont(clock_font)
        row.addStretch(1)
        row.addSpacing(12)
        row.addWidget(self.clock)

    def set_pills(self, pills, on_hover):
        """Build every capsule the readings allow; `trim` decides what is shown."""
        for widget in self.pills:
            self._row.removeWidget(widget)
            widget.hide()
            widget.deleteLater()
        if self.hidden is not None:
            self._row.removeWidget(self.hidden)
            self.hidden.hide()
            self.hidden.deleteLater()
            self.hidden = None
        self.pills = []
        self._all = list(pills)
        self._on_hover = on_hover
        for index, pill in enumerate(self._all):
            widget = PillWidget(pill)
            widget.hovered.connect(on_hover)
            self._row.insertWidget(1 + index, widget)
            # Measured once the capsule is in the row: a width taken before the
            # stylesheet reached it cuts the "/s" off the number in Arabic.
            widget._resize()
            self.pills.append(widget)
        # The width the bar wants, before anything is left out, so the window can
        # give it that room and only then decide what does not fit.
        self._widths = [widget.width() for widget in self.pills]
        # The clock and the mark are part of the bar's width too: a bar measured
        # without them runs the last capsule into the clock.
        clock_room = self.clock.fontMetrics().horizontalAdvance(self.clock.text() or "00:00 AM") + 12
        self.natural = (sum(self._widths) + 9 * max(0, len(self._widths) - 1)
                        + clock_room + self.mark.width() + 18)
        return self.pills

    def trim(self, room):
        """Show as many capsules as fit, always the core three, and count the rest."""
        if not getattr(self, "_all", None):
            return 0
        widths = self._widths
        keep = min(3, len(widths))
        total = sum(widths[:keep]) + 9 * max(0, keep - 1)
        while keep < len(widths) and total + widths[keep] + 9 <= room:
            total += widths[keep] + 9
            keep += 1
        hidden = len(widths) - keep
        if keep != len(self.pills) or (hidden and self.hidden is None) or (not hidden and self.hidden is not None):
            for widget in self.pills:
                self._row.removeWidget(widget)
                widget.hide()
                widget.deleteLater()
            if self.hidden is not None:
                self._row.removeWidget(self.hidden)
                self.hidden.hide()
                self.hidden.deleteLater()
                self.hidden = None
            self.pills = []
            for index, pill in enumerate(self._all[:keep]):
                widget = PillWidget(pill)
                widget.hovered.connect(self._on_hover)
                self._row.insertWidget(1 + index, widget)
                self.pills.append(widget)
            if hidden:
                self.hidden = QLabel("+" + str(hidden))
                self.hidden.setObjectName("BarClock")
                self._row.insertWidget(1 + len(self.pills), self.hidden)
        return hidden

    def set_clock(self, text):
        self.clock.setText(text)
        self.clock.adjustSize()
        # The clock is part of the bar's width, and it changes every minute: a bar
        # measured against the old text keeps a width its own clock no longer fits.
        clock_room = self.clock.fontMetrics().horizontalAdvance(text or "00:00 AM") + 12
        self.natural = (sum(self._widths) + 9 * max(0, len(self._widths) - 1)
                        + clock_room + self.mark.width() + 18)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        radius = self.height() / 2
        body = self.rect().adjusted(0, 0, -1, -1)
        painter.setPen(QPen(QColor(255, 255, 255, 64), 1.0))
        painter.setBrush(QColor(*chrome.glass_color("bar")))
        painter.drawRoundedRect(body, radius, radius)
        # A thin sheen along the top edge, so the capsule reads as glass and not
        # as a slab. It stays in the top two pixels and never crosses the text.
        painter.setPen(QPen(QColor(255, 255, 255, 46), 1.0))
        painter.drawLine(int(body.x() + radius), int(body.y() + 1),
                         int(body.right() - radius), int(body.y() + 1))


class FloatingBar(QWidget):
    """The bar, floating: the card's room above, the capsule underneath.

    The card is placed by hand rather than in a layout, so opening it never
    pushes the capsule around or changes the bar's height.
    """

    def __init__(self, parent=None, clock=None):
        super().__init__(parent)
        self._now = clock or datetime.datetime.now
        self._previous_cpu = None
        self._facts = {}
        self._hovered = None
        self._max_width = None
        self.setObjectName("FloatingBar")
        self.setFixedHeight(BAR_HEIGHT + CARD_SPACE)
        self.row = BarRow(self)
        self.card = HoverCard(self)
        self.card.setFixedWidth(268)
        self.card.hide()
        self.row.set_pills(owner.pills(self._read()), self._on_hover)
        self.updateGeometry()
        self.adjustSize()
        self.row.set_clock(owner.clock_label(self._now()))
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.refresh)
        self._timer.start(2000)
        QTimer.singleShot(250, self.refresh)

    def _chrome(self):
        """The mark, the clock and the padding: everything that is not a capsule."""
        return 30 + self.row.clock.sizeHint().width() + 26 + 16 + 18

    def _room(self):
        """What is left for capsules: the bar's own width minus the mark and the clock."""
        if self.width() <= 0:
            return 10 ** 6
        return max(120, self.width() - self._chrome())

    def showEvent(self, event):
        super().showEvent(event)
        self._place()

    def sizeHint(self):
        from PyQt6.QtCore import QSize
        return QSize(max(self.row.natural + self._chrome(), 420), BAR_HEIGHT + CARD_SPACE)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._place()

    def set_room(self, width):
        """The most the window can give the bar; the bar takes what it needs of it."""
        self._max_width = max(240, int(width))
        self._place()

    def _place(self):
        wanted = self.row.natural + self._chrome()
        limit = getattr(self, "_max_width", None)
        if limit is None:
            # Nobody told the bar its room, so the window is the limit: a bar that
            # grows past the window loses its own clock at the edge.
            parent = self.parentWidget()
            limit = None if parent is None else max(240, parent.width() - 40)
        width = wanted if limit is None else min(wanted, limit)
        if width != self.width():
            self.setFixedWidth(width)
        # A width that changed after the window placed the bar leaves it off-centre,
        # and the end that falls outside is the clock. The bar keeps itself centred.
        parent = self.parentWidget()
        if parent is not None and parent.width() > 0:
            centred = (parent.width() - self.width()) // 2
            if self.x() != centred:
                self.move(centred, self.y())
        self.row.setGeometry(0, CARD_SPACE, self.width(), BAR_HEIGHT)
        self.row.trim(self._room())
        self.card.setGeometry(0, 0, self.card.width(), CARD_SPACE)
        self.card.move(max(0, min(self.width() - self.card.width(),
                                  self.card.x())), 0)

    def _ask_cpu_again(self, delay=600, tries=3):
        """Read the processor once more, soon, without holding up the first paint."""
        if getattr(self, "_cpu_again_asked", False):
            return
        if getattr(self, "_cpu_again_tries", 0) >= tries:
            return          # a machine that cannot report a share is not asked forever
        self._cpu_again_tries = getattr(self, "_cpu_again_tries", 0) + 1
        self._cpu_again_asked = True
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(delay, self._read_cpu_again)

    def _read_cpu_again(self):
        # One read, through the same path the bar uses: reading twice in a row here
        # (once for the facts, once for the refresh) leaves the second, empty reading
        # as the answer, because its two samples are a millisecond apart.
        self._cpu_again_asked = False
        try:
            self.refresh()
        except Exception:
            return None
        return None

    def _read(self):
        status = system_status.read_status()
        net_now = self._read_network()
        self._net_facts = self._network_rate(net_now)
        try:
            with open("/proc/stat", "r", encoding="ascii") as handle:
                times = system_status.cpu_times(handle.read())
        except OSError:
            times = None
        cpu = system_status.cpu_percent(self._previous_cpu, times) if self._previous_cpu else None
        if times is not None:
            self._previous_cpu = times
        if cpu is None and times is not None:
            # A share needs two readings far enough apart to be one, and the bar is
            # painted before the second tick: the first bar of a start would say
            # "unknown" where a number belongs. Asking again shortly after, without
            # blocking the paint, gives the bar its number within half a second.
            self._ask_cpu_again()
        free_disk, total_disk = status.disk_free_gb, status.disk_total_gb
        disk_percent = None
        if free_disk is not None and total_disk:
            disk_percent = round(100 * (total_disk - free_disk) / total_disk)
        import os
        self._facts = {
            "net_down_bps": self._net_facts.get("down"),
            "net_up_bps": self._net_facts.get("up"),
            "net_interface": self._net_facts.get("interface"),
            "battery_percent": status.battery_percent,
            "charging": status.charging,
            "brightness_percent": system_status.brightness(),
            "free_ram_gb": status.memory_free_gb,
            "memory_total_gb": status.memory_total_gb,
            "memory_percent": status.memory_percent,
            "cpu_percent": cpu,
            "cores": os.cpu_count(),
            "free_disk_gb": free_disk,
            "disk_total_gb": total_disk,
            "disk_percent": disk_percent,
        }
        return self._facts

    def refresh(self):
        """Read again: the numbers on the bar are this second's, not the build's."""
        facts = self._read()
        pills = owner.pills(facts)
        if [pill.id for pill in pills] != [widget.pill.id for widget in self.row.pills]:
            # A reading that appeared or disappeared changes which capsules exist,
            # so the row is rebuilt rather than patched.
            self.row.set_pills(pills, self._on_hover)
            self.updateGeometry()
            self.adjustSize()
            self._place()
            self.card.hide()
        else:
            for widget, pill in zip(self.row.pills, pills):
                widget.pill = pill
                widget.value.setText(pill.value)
                widget.caption.setText(pill.caption)
                widget.ring._pill = pill
                widget.ring.update()
        self.row.set_clock(owner.clock_label(self._now()))
        # A longer clock takes room from the capsules: measure again after it is set,
        # or the bar keeps a width it can no longer fit inside.
        self._place()
        if self.card.isVisible() and self._hovered is not None:
            self._fill_card(self._hovered)
        return pills

    def _on_hover(self, pill):
        for candidate in self.row.pills:
            candidate.set_hover(pill is not None and candidate.pill.id == pill.id)
        if pill is None:
            self.card.hide()
            return
        self._hovered = pill
        self._fill_card(pill)
        self.card.show()
        self.card.raise_()
        widget = None
        for candidate in self.row.pills:
            if candidate.pill.id == pill.id:
                widget = candidate
        if widget is None:
            return
        # Centre the card on the pill it belongs to, keep it inside the window,
        # and let the arrow point at the pill wherever the card had to stop.
        centre = widget.mapTo(self, widget.rect().center()).x()
        card_w = self.card.width()
        left = centre - card_w // 2
        window = self.window()
        left_in_window = self.x() + left
        left_in_window = max(0, min(window.width() - card_w, left_in_window))
        self.card.move(left_in_window - self.x(), 0)
        self.card.set_arrow(centre - self.card.x())

    def _fill_card(self, pill):
        title, rows = owner.card_for(pill, self._facts)
        self.card.fill(title, rows)

    def _read_network(self):
        """The counters and the moment they were read, so a rate has a real span."""
        import time
        try:
            with open("/proc/net/dev", "r", encoding="ascii") as handle:
                counters = system_status.network_bytes(handle.read())
        except OSError:
            counters = {}
        return counters, time.monotonic()

    def _network_rate(self, reading):
        """Bytes per second since the previous reading, on the busiest interface."""
        counters, moment = reading
        previous = getattr(self, "_net_previous", None)
        self._net_previous = reading
        if previous is None or not counters:
            return {}
        was, then = previous
        seconds = moment - then
        if seconds <= 0:
            return {}
        rates = system_status.network_rate(was, counters, seconds)
        if not rates:
            return {}
        name = max(rates, key=lambda key: rates[key][0] + rates[key][1])
        down, up = rates[name]
        return {"down": down, "up": up, "interface": name}

    def facts(self):
        return dict(self._facts)

    def pill_values(self):
        return [(widget.pill.label, widget.value.text()) for widget in self.row.pills]
