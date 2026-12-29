"""What sits on the dock, in which order, and which of them is running.

The dock is the owner's own row of apps. This module holds the rules for it and
nothing else: which apps are pinned, the order they appear in, and whether each
one is running right now. It reads and writes plain data, so the same rules can be
tested without a screen.

Three rules:

* The owner's order is the order. Nothing is re-sorted behind their back, and a
  pin keeps the place it was given.
* An app is on the dock once. Pinning something already there changes nothing.
* Nothing is written to a disk here. ``to_dict`` and ``from_dict`` hand plain
  data to whoever owns the file, and a version that is not known is refused
  instead of guessed at.
"""
FORMAT = 1
PIN_LIMIT = 24


def _clean_id(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("an app id is text")
    return value.strip()


def _clean_list(pins):
    if pins is None:
        return []
    if not isinstance(pins, (list, tuple)):
        raise ValueError("pins are a list")
    cleaned = []
    for item in pins:
        app = _clean_id(item)
        if app not in cleaned:
            cleaned.append(app)
    return cleaned


def pin(pins, app, position=None):
    """Put ``app`` on the dock, at the end unless a place is named."""
    current = _clean_list(pins)
    app = _clean_id(app)
    if app in current:
        return current
    if position is None or position >= len(current):
        current.append(app)
    else:
        if isinstance(position, bool) or not isinstance(position, int) or position < 0:
            raise ValueError("a position is a whole number from zero")
        current.insert(position, app)
    if len(current) > PIN_LIMIT:
        raise ValueError("the dock holds {} apps".format(PIN_LIMIT))
    return current


def unpin(pins, app):
    """Take ``app`` off the dock. Something that is not there is not an error."""
    current = _clean_list(pins)
    app = _clean_id(app)
    return [item for item in current if item != app]


def move(pins, app, to_index):
    """Move ``app`` to ``to_index``, keeping everything else in order."""
    current = _clean_list(pins)
    app = _clean_id(app)
    if app not in current:
        raise ValueError("{} is not on the dock".format(app))
    if isinstance(to_index, bool) or not isinstance(to_index, int):
        raise ValueError("a position is a whole number")
    if to_index < 0 or to_index >= len(current):
        raise ValueError("a position is inside the dock")
    rest = [item for item in current if item != app]
    rest.insert(to_index, app)
    return rest


def is_pinned(pins, app):
    return _clean_id(app) in _clean_list(pins)


def indicators(pins, running):
    """One entry per dock app in order, then any running app that is not pinned.

    A running app that the owner did not pin still shows up, at the end, so the
    dock does not hide something that is open.
    """
    order = _clean_list(pins)
    live = _clean_list(running)
    rows = [{"app": app, "pinned": True, "running": app in live} for app in order]
    rows.extend({"app": app, "pinned": False, "running": True} for app in live if app not in order)
    return rows


def to_dict(pins):
    return {"format": FORMAT, "pins": _clean_list(pins)}


def from_dict(data):
    """Read what ``to_dict`` wrote. Anything else is refused, not repaired."""
    if not isinstance(data, dict):
        raise ValueError("the dock record is a mapping")
    if data.get("format") != FORMAT:
        raise ValueError("this dock record is not format {}".format(FORMAT))
    return _clean_list(data.get("pins"))
