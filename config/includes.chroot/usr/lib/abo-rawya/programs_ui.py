"""The programs window: the header, then one honest row per program.

The words, the counts and the five states belong to `programs_view`, which owns
them and answers them without a window. This file draws what it is given: it
does not count programs, does not decide a state and does not write a label. The
one thing it does own is colour, because a tone is a name in the view model and a
colour is paint.

There is no button here that installs, removes or refreshes: this is the reading.
A row that the machine could not answer says so and keeps the reason, so a screen
that is missing information looks missing rather than looking fine.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

# The only place a tone becomes a colour. A tone nobody defined falls back to the
# neutral grey instead of borrowing a meaning it was not given.
TONE = {"ok": "#7ad19a", "warn": "#f2c14e", "neutral": "#9aa4b8"}
FALLBACK_TONE = "#9aa4b8"

# A dot is a tone in one of two shapes. The shape is a meaning and the view model
# names it; here it becomes paint. A hollow dot is a ring of the tone's colour with
# the page showing through the middle, so "not on this machine" reads as an empty
# place rather than as a quiet yes.
DOT_SIZE = 8
DOT_RING = 2
FALLBACK_DOT = "filled"


def dot_style(tone, shape):
    """The stylesheet for one dot: the tone's colour in the shape it was given."""
    colour = TONE.get(tone, FALLBACK_TONE)
    if shape == "hollow":
        return "background:transparent;border:{}px solid {};border-radius:{}px;".format(
            DOT_RING, colour, DOT_SIZE // 2)
    return "background:{};border:0;border-radius:{}px;".format(colour, DOT_SIZE // 2)


class ProgramRow(QFrame):
    """One program: a dot for its tone, its name, and the state's own label."""

    def __init__(self, row, parent=None):
        super().__init__(parent)
        self.setObjectName("ProgramRow")
        # See-through, so the glass the page sits on shows through the row instead
        # of a solid slab: the row is content, the frost is the material.
        self.setStyleSheet(
            "#ProgramRow{background:rgba(16,24,44,120);border:1px solid rgba(255,255,255,26);"
            "border-radius:10px;}")
        self.row = row
        box = QHBoxLayout(self)
        box.setContentsMargins(12, 8, 12, 8)
        box.setSpacing(10)

        self.dot = QLabel(self)
        self.dot.setObjectName("Dot")
        self.dot.setFixedSize(DOT_SIZE, DOT_SIZE)
        self.dot.setStyleSheet(dot_style(row.get("tone"),
                                         row.get("dot", FALLBACK_DOT)))
        box.addWidget(self.dot, 0, Qt.AlignmentFlag.AlignTop)

        self.name_label = QLabel(row.get("name") or "")
        self.name_label.setObjectName("Value")
        # The dot leads the line, so the name starts right after it: at the leading
        # edge of the row, which is the left in English and the right in Arabic.
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignVCenter)
        box.addWidget(self.name_label, 1)

        self.state_label = QLabel(row.get("label") or "")
        self.state_label.setObjectName("Muted")
        box.addWidget(self.state_label, 0)

        reason = row.get("reason")
        if isinstance(reason, str) and reason:
            self.dot.setToolTip(reason)
            self.state_label.setToolTip(reason)


class ProgramsScreen(QWidget):
    """The screen: the header line the view model wrote, then every row it sent."""

    def __init__(self, view, parent=None):
        super().__init__(parent)
        self.setObjectName("ProgramsScreen")
        # The direction comes from the window, which takes it from the language:
        # an English window reads left to right, an Arabic one right to left.
        if not isinstance(view, dict) or "header" not in view or "rows" not in view:
            raise ValueError("a screen is what programs_view.screen returned")
        self.view = view
        box = QVBoxLayout(self)
        # Room under the last row, so a list longer than the page ends on a whole
        # row instead of cutting one in half at the window's edge.
        box.setContentsMargins(22, 18, 22, 22)
        box.setSpacing(10)

        self.header = QLabel(view["header"])
        self.header.setObjectName("H1")
        self.header.setWordWrap(True)
        box.addWidget(self.header)

        self.rows = []
        for row in view["rows"]:
            widget = ProgramRow(row, self)
            box.addWidget(widget)
            self.rows.append(widget)
        box.addStretch(1)


def build(view, parent=None):
    """The screen, ready to be put in a page."""
    return ProgramsScreen(view, parent)
