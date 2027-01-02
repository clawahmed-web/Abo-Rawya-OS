"""The health page drawn: the readings, their bars, and the history it took.

The numbers, the words and the history belong to `health_view`; this file paints
them. Two rules shape the drawing:

- A reading that is not there is drawn as "unknown" with no bar, never as a zero,
  because a zero is a number the machine never said.
- Every row has the same shape: the name alone on the leading edge, then what the
  reading says on the trailing edge. A name that sometimes carries a number and
  sometimes does not is a page you have to re-read to understand.
"""
from PyQt6.QtCore import QPoint, QRect, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPolygon
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

import health_view


class Sparkline(QWidget):
    """The samples this page took, drawn against their own range, with both ends named."""

    LEFT = 46
    TOP = 12
    BOTTOM = 14
    RIGHT = 10

    def __init__(self, chart=None, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(150)
        self.set_chart(chart or health_view.chart([]))

    def set_chart(self, chart):
        if not isinstance(chart, dict):
            raise ValueError("a chart is the mapping health_view.chart returns")
        self.chart = chart
        self.update()

    def set_values(self, values, language=None):
        """A convenience for callers that hold the raw samples."""
        self.set_chart(health_view.chart(values, language or "en"))

    def _plot(self):
        return QRect(self.LEFT, self.TOP,
                     max(1, self.width() - self.LEFT - self.RIGHT),
                     max(1, self.height() - self.TOP - self.BOTTOM))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        chart = self.chart or {}
        plot = self._plot()
        muted = QColor(200, 214, 240, 150)
        painter.setPen(QPen(QColor(255, 255, 255, 26), 1))
        painter.drawRect(plot)

        if not chart.get("has_line"):
            painter.setPen(muted)
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             chart.get("empty") or "-")
            return

        points = chart["points"]
        # The axis comes from the chart, not from the pixels: both ends are
        # written next to the line, so the drawing and the words must agree.
        low, high = float(chart["bounds_low"]), float(chart["bounds_high"])
        if high - low <= 0:
            low, high = low - 1, high + 1
        painter.setPen(QPen(QColor(255, 255, 255, 22), 1))
        for share in (0.0, 0.5, 1.0):
            y = plot.top() + int(plot.height() * share)
            painter.drawLine(plot.left(), y, plot.right(), y)

        # Both ends of the axis, written where they are, so the line can be read.
        small = QFont(self.font())
        small.setPointSizeF(max(7.0, self.font().pointSizeF() - 2))
        painter.setFont(small)
        painter.setPen(muted)
        painter.drawText(QRect(0, plot.top() - 6, self.LEFT - 6, 14),
                         Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                         chart["axis_high"])
        painter.drawText(QRect(0, plot.bottom() - 7, self.LEFT - 6, 14),
                         Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                         chart["axis_low"])

        polygon = []
        for index, value in enumerate(points):
            x = plot.left() + int(plot.width() * index / max(1, len(points) - 1))
            share = (float(value) - low) / (high - low)
            y = plot.bottom() - int(plot.height() * max(0.0, min(1.0, share)))
            polygon.append(QPoint(x, y))
        painter.setPen(QPen(QColor(122, 209, 154, 235), 1.8))
        painter.drawPolyline(QPolygon(polygon))

        # The point the line ends on is the reading the page is showing right now.
        last = polygon[-1]
        painter.setPen(QPen(QColor(122, 209, 154, 255), 1))
        painter.setBrush(QColor(122, 209, 154, 255))
        painter.drawEllipse(last, 3, 3)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QColor(232, 240, 255, 235))
        # The value belongs to the point it describes: it is written right beside
        # the last dot, not somewhere else along the line where it would be read
        # against the wrong value.
        metrics = painter.fontMetrics()
        text = chart["last_text"]
        width = metrics.horizontalAdvance(text) + 4
        height = metrics.height()
        x = last.x() + 9
        if x + width > plot.right() - 2:
            x = last.x() - 9 - width
        y = last.y() - 9 - height
        if y < plot.top() + 2:
            y = last.y() + 9
        if y + height > plot.bottom():
            y = plot.bottom() - height
        painter.drawText(QRect(x, y, width, height),
                         Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, text)


class ReadingRow(QWidget):
    """One reading: its name on the leading edge, what it says on the trailing one."""

    def __init__(self, row, parent=None):
        super().__init__(parent)
        self.setObjectName("SettingsRow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.row = row
        box = QHBoxLayout(self)
        box.setContentsMargins(12, 8, 12, 8)
        box.setSpacing(10)
        self.label = QLabel(row["label"])
        self.label.setObjectName("Value")
        box.addWidget(self.label, 0)
        box.addStretch(1)
        self.detail = QLabel(row.get("detail") or "")
        self.detail.setObjectName("Muted")
        box.addWidget(self.detail, 0)
        self.value = QLabel(row["value"])
        self.value.setObjectName("H2")
        box.addWidget(self.value, 0)


class HealthPage(QWidget):
    """The page: title, the four readings, the chart, and where the numbers came from."""

    def __init__(self, screen, language=None, parent=None):
        super().__init__(parent)
        self.setObjectName("HealthPage")
        if language is None:
            try:
                import localization
                language = localization.load_language()
            except Exception:
                language = health_view.DEFAULT_LANGUAGE
        self.language = health_view.language_of(language)
        self.said = health_view.words(self.language)
        box = QVBoxLayout(self)
        box.setContentsMargins(22, 18, 22, 22)
        box.setSpacing(10)
        self.title = QLabel(screen["title"])
        self.title.setObjectName("H1")
        box.addWidget(self.title)
        self.rows = []
        for row in screen["rows"]:
            widget = ReadingRow(row, self)
            box.addWidget(widget)
            self.rows.append(widget)
        chart = screen.get("chart") or health_view.chart([])
        self.chart_title = QLabel(chart["title"])
        self.chart_title.setObjectName("Muted")
        box.addWidget(self.chart_title)
        self.spark = Sparkline(chart, self)
        box.addWidget(self.spark, 1)
        self.history_line = QLabel(screen["history_line"])
        self.history_line.setObjectName("Muted")
        box.addWidget(self.history_line)
        self.source = QLabel(screen["source"])
        self.source.setObjectName("Muted")
        box.addWidget(self.source)

    def update_screen(self, screen):
        """Draw a newer reading: the same widgets, the numbers that changed."""
        for widget, row in zip(self.rows, screen["rows"]):
            widget.row = row
            widget.value.setText(row["value"])
            widget.detail.setText(row.get("detail") or "")
        chart = screen.get("chart")
        if chart:
            self.chart_title.setText(chart["title"])
            self.spark.set_chart(chart)
        self.history_line.setText(screen["history_line"])
        return screen


def build(screen, theme=None, language=None):
    if not isinstance(screen, dict) or "rows" not in screen:
        raise ValueError("a health screen is needed")
    page = HealthPage(screen, language=language)
    if theme is not None:
        import app_chrome
        page.setStyleSheet(app_chrome.glass_qss(theme))
    return page
