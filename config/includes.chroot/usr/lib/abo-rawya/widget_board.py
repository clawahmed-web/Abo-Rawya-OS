"""The five widgets the owner asked for: which are on, in what order, at what size.

The owner asked for a clock, the weather, his calendar, his tasks and his notes on
the desktop, arranged the way he wants. This module is that arrangement. It keeps
an ordered list, refuses a widget that is already there, refuses a size that is not
one of the three, and says which widgets still need something before they can show
anything (a place for the weather, an account for the calendar and the tasks).

It stores nothing and draws nothing. The caller keeps the list it returns.
"""
WIDGETS = ("clock", "weather", "calendar", "tasks", "notes")
LABELS = {
    "clock": "Clock",
    "weather": "Weather",
    "calendar": "Calendar",
    "tasks": "Tasks",
    "notes": "Notes",
}
SIZES = ("small", "medium", "large")
DEFAULT_SIZE = "medium"
NEEDS = {
    "clock": (),
    "weather": ("place",),
    "calendar": ("calendar account",),
    "tasks": ("tasks account",),
    "notes": (),
}
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)


def _widget(value):
    if not isinstance(value, str) or value.strip() not in WIDGETS:
        raise ValueError("that is not one of the five widgets")
    return value.strip()


def _size(value):
    if not isinstance(value, str) or value.strip() not in SIZES:
        raise ValueError("a widget is small, medium or large")
    return value.strip()


def _result(state, board, reason="", **extra):
    if state not in STATES:
        raise ValueError("unknown state")
    result = {"state": state, "board": list(board), "reason": reason}
    result.update(extra)
    return result


def clean(board):
    """Only the five widgets, once each, in the order given, with a real size."""
    if not isinstance(board, (list, tuple)):
        raise ValueError("the widgets must be a list")
    kept = []
    seen = set()
    for item in board:
        if not isinstance(item, dict):
            raise ValueError("each widget is a mapping with a name")
        try:
            name = _widget(item.get("widget"))
        except ValueError:
            continue
        if name in seen:
            continue
        size = DEFAULT_SIZE
        try:
            size = _size(item.get("size"))
        except ValueError:
            size = DEFAULT_SIZE
        seen.add(name)
        kept.append({"widget": name, "size": size})
    return kept


def active(board):
    """The widgets that are on, in the order they sit in."""
    return [item["widget"] for item in clean(board)]


def size_of(board, widget):
    """The size a widget is drawn at."""
    wanted = _widget(widget)
    for item in clean(board):
        if item["widget"] == wanted:
            return item["size"]
    return None


def add(board, widget, size=DEFAULT_SIZE, position=None):
    """Turn a widget on, unless it is already on."""
    table = clean(board)
    name = _widget(widget)
    if name in active(table):
        return _result(REFUSED, table, "{} is already on the desktop".format(LABELS[name]))
    wanted = _size(size)
    entry = {"widget": name, "size": wanted}
    if position is None or position >= len(table):
        table.append(entry)
    elif position < 0:
        table.insert(0, entry)
    else:
        table.insert(int(position), entry)
    return _result(OK, table, "{} on, {}".format(LABELS[name], wanted),
                   widget=name, size=wanted)


def remove(board, widget):
    """Turn a widget off, unless it is not on."""
    table = clean(board)
    name = _widget(widget)
    if name not in active(table):
        return _result(REFUSED, table, "{} is not on the desktop".format(LABELS[name]))
    table = [item for item in table if item["widget"] != name]
    return _result(OK, table, "{} off".format(LABELS[name]), widget=name)


def resize(board, widget, size):
    """Give a widget another size, unless it is already that size."""
    table = clean(board)
    name = _widget(widget)
    wanted = _size(size)
    if name not in active(table):
        return _result(REFUSED, table, "{} is not on the desktop".format(LABELS[name]))
    if size_of(table, name) == wanted:
        return _result(REFUSED, table, "{} is already {}".format(LABELS[name], wanted))
    for item in table:
        if item["widget"] == name:
            item["size"] = wanted
    return _result(OK, table, "{} now {}".format(LABELS[name], wanted),
                   widget=name, size=wanted)


def move(board, widget, position):
    """Move a widget to a place in the row, counting from zero."""
    table = clean(board)
    name = _widget(widget)
    if name not in active(table):
        return _result(REFUSED, table, "{} is not on the desktop".format(LABELS[name]))
    if isinstance(position, bool) or not isinstance(position, int):
        raise ValueError("a place is a whole number")
    if position < 0 or position >= len(table):
        return _result(REFUSED, table,
                       "there is no place {} in a row of {}".format(position, len(table)))
    if active(table)[position] == name:
        return _result(REFUSED, table, "{} is already in place {}".format(LABELS[name], position))
    entry = next(item for item in table if item["widget"] == name)
    table = [item for item in table if item["widget"] != name]
    table.insert(position, entry)
    return _result(OK, table, "{} moved to {}".format(LABELS[name], position),
                   widget=name, position=position)


def waiting(board):
    """What each widget on the desktop still needs before it can show anything."""
    missing = []
    for name in active(board):
        for need in NEEDS[name]:
            missing.append({"widget": name, "needs": need})
    return missing


def describe(result):
    """One short English sentence describing a change to the row."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned change")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
