"""A theme that travels: exported as one text, checked before it is used, and undone.

The owner asked to be able to take a theme out of the desktop and bring it back,
and to get his old one back when the one he brought in is wrong. This module does
those three things. It builds the text, it checks every part of a text it is given
before anything is applied, and it keeps the previous themes so one step back is
always possible.

It writes no file. The caller saves the text and keeps the history it is handed.
"""
import json
FORMAT = 1
ROLES = ("background", "surface", "text", "accent", "warning", "danger")
MAX_NAME = 60
MAX_TEXT = 40000
HISTORY_LIMIT = 5
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)
HEX = "0123456789abcdef"


def _name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a theme needs a name")
    text = value.strip()
    if len(text) > MAX_NAME:
        raise ValueError("the theme name is too long")
    return text


def _colour(role, value):
    if not isinstance(value, str):
        raise ValueError("{} is a colour written as text".format(role))
    text = value.strip().lower()
    if not text.startswith("#") or len(text) not in (4, 7):
        raise ValueError("{} is not a colour like #1a2b3c".format(role))
    if any(ch not in HEX for ch in text[1:]):
        raise ValueError("{} is not a colour like #1a2b3c".format(role))
    return text


def validate(theme):
    """The theme, cleaned, or a reason why it cannot be used."""
    if not isinstance(theme, dict):
        raise ValueError("a theme is a mapping")
    colours = theme.get("colours")
    if not isinstance(colours, dict):
        raise ValueError("a theme needs its colours")
    kept = {}
    for role in ROLES:
        if role not in colours:
            raise ValueError("the theme is missing {}".format(role))
        kept[role] = _colour(role, colours[role])
    font = theme.get("font", "")
    if font is not None and not isinstance(font, str):
        raise ValueError("the font is written as text")
    return {"name": _name(theme.get("name")), "colours": kept,
            "font": (font or "").strip()[:MAX_NAME]}


def export_bundle(theme):
    """The theme as one text, ready to be saved or sent to another machine."""
    clean = validate(theme)
    payload = {"format": FORMAT, "name": clean["name"], "colours": clean["colours"],
               "font": clean["font"]}
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def import_bundle(text):
    """A theme read back from a text, or a refusal that names what is wrong."""
    if not isinstance(text, str) or not text.strip():
        return {"state": REFUSED, "theme": None, "reason": "the text is empty"}
    if len(text) > MAX_TEXT:
        return {"state": REFUSED, "theme": None, "reason": "the text is too long"}
    try:
        payload = json.loads(text)
    except ValueError:
        return {"state": REFUSED, "theme": None, "reason": "the text is not a theme"}
    if not isinstance(payload, dict):
        return {"state": REFUSED, "theme": None, "reason": "the text is not a theme"}
    if payload.get("format") != FORMAT:
        return {"state": REFUSED, "theme": None,
                "reason": "this theme was written by another version"}
    try:
        clean = validate(payload)
    except ValueError as problem:
        return {"state": REFUSED, "theme": None, "reason": str(problem)}
    return {"state": OK, "theme": clean, "reason": "{} read".format(clean["name"])}


def keep(history, theme):
    """The history with this theme at its front, bounded to the last few."""
    if not isinstance(history, (list, tuple)):
        raise ValueError("the history must be a list")
    clean = validate(theme)
    kept = [clean]
    for older in history:
        if isinstance(older, dict) and older != clean:
            kept.append(older)
    return kept[:HISTORY_LIMIT]


def rollback(history):
    """The theme to go back to, or a refusal when there is nothing to go back to."""
    if not isinstance(history, (list, tuple)):
        raise ValueError("the history must be a list")
    older = [item for item in history[1:] if isinstance(item, dict)]
    if not older:
        return {"state": REFUSED, "theme": None, "history": list(history),
                "reason": "there is no earlier theme to go back to"}
    return {"state": OK, "theme": older[0], "history": list(older),
            "reason": "back to {}".format(older[0].get("name", "the earlier theme"))}


def describe(result):
    """One short English sentence describing an import or a rollback."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned result")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
