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

# The owner's rule: the interface opens in English and Arabic is a choice, so both
# sets of words are here and complete, and English is what you get by default.
WORDS = {
    "en": {
        "installed": "Installed",
        "available": "Available",
        "missing": "Not installed",
        "unknown": "Unknown",
        "blocked": "Blocked",
        "program": ("program", "programs"),
        "counts": {
            "installed": ("installed", "installed"),
            "available": ("available", "available"),
            "missing": ("not installed", "not installed"),
            "blocked": ("blocked", "blocked"),
            "unknown": ("unknown", "unknown"),
        },
    },
    "ar": {
        "installed": "مثبّت",
        "available": "متاح",
        "missing": "مش موجود",
        "unknown": "مش معروف",
        "blocked": "موقوف",
        "program": ("برنامج", "برامج"),
        # The count words describe برامج, a non-human plural, so they are feminine
        # singular at every number. The row label is separate and describes one
        # program, which is masculine: a program is "مش موجود", a count is "٣٣ مش
        # موجودة".
        "counts": {
            "installed": ("مثبّتة", "مثبّتة"),
            "available": ("متاحة", "متاحة"),
            "missing": ("مش موجودة", "مش موجودة"),
            "blocked": ("موقوفة", "موقوفة"),
            "unknown": ("مش معروفة", "مش معروفة"),
        },
        "programs_label": "البرامج",
    },
}
DEFAULT_LANGUAGE = "en"

STATE_LABELS = {state: WORDS["ar"][state] for state in
                ("installed", "available", "missing", "unknown", "blocked")}

STATE_TONES = {
    "installed": "ok",
    "available": "warn",
    "missing": "neutral",
    "unknown": "neutral",
    "blocked": "warn",
}

# The dot's shape is a meaning, so it is decided here with the tone and not by the
# window: a program that is not on the machine is a ring with nothing inside, and
# everything else is a filled dot. The window turns this name into paint.
STATE_DOTS = {
    "installed": "filled",
    "available": "filled",
    "missing": "hollow",
    "unknown": "filled",
    "blocked": "filled",
}

# The header names the counts in this order, whatever order the rows arrive in.
HEADER_ORDER = ("installed", "available", "missing", "blocked", "unknown")

_COUNT_WORDS = WORDS["ar"]["counts"]


def arabic_digits(number):
    """A whole number written the way the screen writes numbers."""
    if type(number) is not int:
        raise ValueError("a count is a whole number")
    if number < 0:
        raise ValueError("a count is not negative")
    return str(number).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))


def _language(language):
    if language not in WORDS:
        raise ValueError("a language is one of " + ", ".join(WORDS))
    return language


def digits_for(number, language=DEFAULT_LANGUAGE):
    """Numbers follow the language of the words around them, not the other way.

    The owner likes Arabic-Indic digits in the counters, and that stays: the bar's
    counters are number formatting and are not touched by the interface language.
    A sentence in English is written with the digits English is written with.
    """
    return arabic_digits(number) if _language(language) == "ar" else str(number)


def programs_word(number, language=DEFAULT_LANGUAGE):
    """The word for a number of programs, in the language asked for."""
    if type(number) is not int or number < 0:
        raise ValueError("a count is a whole number")
    language = _language(language)
    if language == "en":
        return "{} {}".format(number, WORDS["en"]["program"][0] if number == 1
                              else WORDS["en"]["program"][1])
    if number == 1:
        return "برنامج واحد"
    if number == 2:
        return "برنامجين"
    if 3 <= number <= 10:
        return arabic_digits(number) + " برامج"
    # Eleven and up takes the counted noun in the singular accusative: ٤٧ برنامجًا.
    return arabic_digits(number) + " برنامجًا"


def counts_line(rows, language=DEFAULT_LANGUAGE):
    """The header line: how many programs, then only the counts that are not zero."""
    language = _language(language)
    counts = package_states.summary(rows)
    total = len(rows)
    if language == "ar":
        # Arabic counts read as a label and a number: "البرامج: ٤٧ — مثبّتة: ١٤".
        # Written that way the line is correct at 1, 2, 3-10 and 11 and above,
        # where a counted noun would need three different forms.
        said = WORDS["ar"]
        parts = [said["programs_label"] + ": " + arabic_digits(total)]
        for state in HEADER_ORDER:
            count = counts[state]
            if count == 0:
                continue
            parts.append(said["counts"][state][1] + ": " + arabic_digits(count))
        return " — ".join(parts)
    parts = [programs_word(total, language)]
    for state in HEADER_ORDER:
        count = counts[state]
        if count == 0:
            continue
        one, many = WORDS[language]["counts"][state]
        word = one if count == 1 else many
        parts.append(digits_for(count, language) + " " + word)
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


def row_view(row, language=DEFAULT_LANGUAGE):
    """One row as the screen shows it: the name, the label, the tone, the dot."""
    name, state = _checked(row)
    view = {
        "name": name,
        "state": state,
        "label": WORDS[_language(language)][state],
        "tone": STATE_TONES[state],
        "dot": STATE_DOTS[state],
    }
    reason = row.get("reason")
    if isinstance(reason, str) and reason.strip():
        view["reason"] = reason.strip()
    # Where the answer came from travels with it: dpkg and the package cache are
    # two different questions, and the screen must be able to say which answered.
    source = row.get("source")
    if isinstance(source, str) and source.strip():
        view["source"] = source.strip()
    return view


def screen(rows, language=DEFAULT_LANGUAGE):
    """Everything the window needs for one list of programs, in one answer."""
    if not isinstance(rows, (list, tuple)):
        raise ValueError("rows are a list")
    language = _language(language)
    return {
        "counts": package_states.summary(rows),
        "header": counts_line(rows, language),
        "rows": [row_view(row, language) for row in rows],
    }
