"""The programs screen's view model: what the window shows, with no window in it.

The programs window asks two questions of a list of rows that `package_read`
already produced: what does the header say, and what does each row say. This
module answers both and imports nothing from Qt, so the same answers can be
drawn by the glass window, printed in a report, or checked in a test.

Rules:

* The words on the screen are decided here, once. A state that is not one of
  the five `package_states` owns is refused, not given a colour: a sixth state
  invented at the last moment is a lie with a nice label.
* A count of zero is not printed. The header names only what is actually there,
  so a row that exists is never hidden behind a wall of zeroes.
* Rows keep the order they were asked in. The screen does not sort programs
  behind the owner's back.
* The tone is a name, not a colour. Which colour a tone gets is the window's
  business; this module only says which of the four meanings applies.
"""
import package_states

STATE_LABELS = {
    "installed": "مثبّت",
    "available": "متاح",
    "missing": "مش موجود",
    "unknown": "مش معروف",
    "blocked": "موقوف",
}

STATE_TONES = {
    "installed": "ok",
    "available": "warn",
    "missing": "neutral",
    "unknown": "neutral",
    "blocked": "warn",
}

# The header names the counts in this order, whatever order the rows arrive in.
HEADER_ORDER = ("installed", "available", "missing", "blocked", "unknown")

_COUNT_WORDS = {
    "installed": ("مثبّتة", "مثبّتة"),
    "available": ("متاحة", "متاحة"),
    "missing": ("مش موجود", "مش موجود"),
    "blocked": ("موقوف", "موقوفة"),
    "unknown": ("مش معروف", "مش معروفة"),
}


def arabic_digits(number):
    """A whole number written the way the screen writes numbers."""
    if type(number) is not int:
        raise ValueError("a count is a whole number")
    if number < 0:
        raise ValueError("a count is not negative")
    return str(number).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))


def programs_word(number):
    """Arabic counts programs the way Arabic counts them."""
    if type(number) is not int or number < 0:
        raise ValueError("a count is a whole number")
    if number == 1:
        return "برنامج واحد"
    if number == 2:
        return "برنامجين"
    if 3 <= number <= 10:
        return arabic_digits(number) + " برامج"
    return arabic_digits(number) + " برنامج"


def counts_line(rows):
    """The header line: how many programs, then only the counts that are not zero."""
    counts = package_states.summary(rows)
    total = len(rows)
    parts = [programs_word(total)]
    for state in HEADER_ORDER:
        count = counts[state]
        if count == 0:
            continue
        one, many = _COUNT_WORDS[state]
        word = one if count == 1 else many
        parts.append(arabic_digits(count) + " " + word)
    return " — ".join(parts)


def _checked(row):
    if not isinstance(row, dict):
        raise ValueError("a row is a mapping")
    name = row.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("a row names its program")
    state = row.get("state")
    if state not in package_states.STATES:
        raise ValueError("a row has one of the five states")
    return name.strip(), state


def row_view(row):
    """One row as the screen shows it: the name, the label, the tone, the reason."""
    name, state = _checked(row)
    view = {
        "name": name,
        "state": state,
        "label": STATE_LABELS[state],
        "tone": STATE_TONES[state],
    }
    reason = row.get("reason")
    if isinstance(reason, str) and reason.strip():
        view["reason"] = reason.strip()
    return view


def screen(rows):
    """Everything the window needs for one list of programs, in one answer."""
    if not isinstance(rows, (list, tuple)):
        raise ValueError("rows are a list")
    return {
        "counts": package_states.summary(rows),
        "header": counts_line(rows),
        "rows": [row_view(row) for row in rows],
    }
