"""The language the owner picked, kept for the next start.

The owner asked that the desktop remember the language he chose instead of asking
again every time, and that Arabic open the interface from right to left. This
module holds the two languages the image ships, reads whatever was saved without
falling over, and answers which way the interface runs. It writes nothing itself:
the caller keeps the settings it returns.
"""
DEFAULT = "ar"
LANGUAGES = ("ar", "en")
NAMES = {"ar": "العربية", "en": "English"}
RIGHT_TO_LEFT = ("ar", "he", "fa", "ur")
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)
SETTING = "language"
RTL = "rtl"
LTR = "ltr"


def normalize(value):
    """The plain language code behind a tag like ar-EG or EN."""
    if not isinstance(value, str):
        raise ValueError("a language is written as text")
    text = value.strip().replace("_", "-").split("-")[0].lower()
    if not text:
        raise ValueError("a language cannot be empty")
    if text not in LANGUAGES:
        raise ValueError("{} is not one of the languages the image carries".format(text))
    return text


def clean(settings):
    """The saved language, or the default when nothing usable was saved."""
    if not isinstance(settings, dict):
        raise ValueError("the settings must be a mapping")
    try:
        return normalize(settings.get(SETTING))
    except ValueError:
        return DEFAULT


def direction(code):
    """Which way the interface runs for a language."""
    language = normalize(code)
    return RTL if language in RIGHT_TO_LEFT else LTR


def name(code):
    """The language's own name, as the menu shows it."""
    return NAMES[normalize(code)]


def set_language(settings, code):
    """Change the language, or say that it is already the one in use."""
    current = clean(settings)
    wanted = normalize(code)
    if wanted == current:
        return {"state": REFUSED, "language": current, "previous": current,
                "direction": direction(current), "restart": False,
                "reason": "already in {}".format(NAMES[current])}
    return {"state": OK, "language": wanted, "previous": current,
            "direction": direction(wanted), "restart": True,
            "reason": "{} instead of {}".format(NAMES[wanted], NAMES[current])}


def remember(settings, code):
    """The settings with this language kept in them, ready to be saved by the caller."""
    if not isinstance(settings, dict):
        raise ValueError("the settings must be a mapping")
    kept = dict(settings)
    kept[SETTING] = normalize(code)
    return kept


def offers():
    """Every language the menu should list, with its name and its direction."""
    return [{"code": code, "name": NAMES[code], "direction": direction(code)}
            for code in LANGUAGES]


def describe(result):
    """One short English sentence describing a language change."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned change")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
