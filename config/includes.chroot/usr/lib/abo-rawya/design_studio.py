"""Design Studio: the layers of one page, where they sit, and which one a click lands on.

The owner asked for a place to design his own pages. This module is the page model
under it: an ordered list of layers, each with a kind, a place and a size, drawn
from the back to the front. It adds and removes layers, moves and resizes them,
brings one forward or sends it back, and says which layer sits under a click.

It refuses a layer that would fall off the page, a duplicate name, a size that is
nothing, and a move onto a layer that is not there. It draws nothing itself: the
canvas paints the list it is given, in order.
"""
KINDS = ("text", "image", "shape", "group")
CANVAS_WIDTH = 1920
CANVAS_HEIGHT = 1080
MAX_LAYERS = 200
MAX_NAME = 60
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)


def _number(value, what):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("{} is a whole number".format(what))
    return value


def _name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a layer needs a name")
    text = value.strip()
    if len(text) > MAX_NAME:
        raise ValueError("the layer name is too long")
    return text


def _layer(value):
    if not isinstance(value, dict):
        raise ValueError("a layer is a mapping")
    kind = value.get("kind")
    if kind not in KINDS:
        raise ValueError("{} is not a kind of layer".format(kind))
    width = _number(value.get("width"), "the width")
    height = _number(value.get("height"), "the height")
    if width <= 0 or height <= 0:
        raise ValueError("a layer needs a size")
    x = _number(value.get("x", 0), "the left edge")
    y = _number(value.get("y", 0), "the top edge")
    if x < 0 or y < 0 or x + width > CANVAS_WIDTH or y + height > CANVAS_HEIGHT:
        raise ValueError("{} falls off the page".format(_name(value.get("name"))))
    return {"name": _name(value.get("name")), "kind": kind, "x": x, "y": y,
            "width": width, "height": height}


def _result(state, layers, reason="", **extra):
    if state not in STATES:
        raise ValueError("unknown state")
    result = {"state": state, "layers": list(layers), "reason": reason}
    result.update(extra)
    return result


def clean(layers):
    """The layers, checked, in drawing order, each name used once."""
    if not isinstance(layers, (list, tuple)):
        raise ValueError("the layers must be a list")
    kept = []
    seen = set()
    for item in layers:
        layer = _layer(item)
        if layer["name"] in seen:
            continue
        seen.add(layer["name"])
        kept.append(layer)
    if len(kept) > MAX_LAYERS:
        raise ValueError("a page holds at most {} layers".format(MAX_LAYERS))
    return kept


def names(layers):
    """The layer names, from the back to the front."""
    return [layer["name"] for layer in clean(layers)]


def find(layers, name):
    """One layer by name, or nothing when the page has no such layer."""
    wanted = _name(name)
    for layer in clean(layers):
        if layer["name"] == wanted:
            return layer
    return None


def add(layers, layer):
    """Put a new layer at the front, unless the name is already used."""
    table = clean(layers)
    fresh = _layer(layer)
    if len(table) >= MAX_LAYERS:
        return _result(REFUSED, table, "the page is full")
    if find(table, fresh["name"]) is not None:
        return _result(REFUSED, table, "{} is already on the page".format(fresh["name"]))
    table.append(fresh)
    return _result(OK, table, "{} added".format(fresh["name"]), name=fresh["name"])


def remove(layers, name):
    """Take a layer off the page, unless it is not there."""
    table = clean(layers)
    wanted = _name(name)
    if find(table, wanted) is None:
        return _result(REFUSED, table, "{} is not on the page".format(wanted))
    table = [item for item in table if item["name"] != wanted]
    return _result(OK, table, "{} removed".format(wanted), name=wanted)


def move(layers, name, x, y):
    """Move a layer, unless the new place takes it off the page."""
    table = clean(layers)
    wanted = _name(name)
    layer = find(table, wanted)
    if layer is None:
        return _result(REFUSED, table, "{} is not on the page".format(wanted))
    left = _number(x, "the left edge")
    top = _number(y, "the top edge")
    if (left < 0 or top < 0 or left + layer["width"] > CANVAS_WIDTH
            or top + layer["height"] > CANVAS_HEIGHT):
        return _result(REFUSED, table, "{} would fall off the page".format(wanted))
    if layer["x"] == left and layer["y"] == top:
        return _result(REFUSED, table, "{} is already there".format(wanted))
    for item in table:
        if item["name"] == wanted:
            item["x"] = left
            item["y"] = top
    return _result(OK, table, "{} moved".format(wanted), name=wanted, x=left, y=top)


def resize(layers, name, width, height):
    """Give a layer another size, unless it is nothing or it leaves the page."""
    table = clean(layers)
    wanted = _name(name)
    layer = find(table, wanted)
    if layer is None:
        return _result(REFUSED, table, "{} is not on the page".format(wanted))
    new_width = _number(width, "the width")
    new_height = _number(height, "the height")
    if new_width <= 0 or new_height <= 0:
        return _result(REFUSED, table, "{} needs a size".format(wanted))
    if layer["x"] + new_width > CANVAS_WIDTH or layer["y"] + new_height > CANVAS_HEIGHT:
        return _result(REFUSED, table, "{} would fall off the page".format(wanted))
    if layer["width"] == new_width and layer["height"] == new_height:
        return _result(REFUSED, table, "{} is already that size".format(wanted))
    for item in table:
        if item["name"] == wanted:
            item["width"] = new_width
            item["height"] = new_height
    return _result(OK, table, "{} resized".format(wanted), name=wanted,
                   width=new_width, height=new_height)


def to_front(layers, name):
    """Draw a layer over everything else."""
    table = clean(layers)
    wanted = _name(name)
    layer = find(table, wanted)
    if layer is None:
        return _result(REFUSED, table, "{} is not on the page".format(wanted))
    if table[-1]["name"] == wanted:
        return _result(REFUSED, table, "{} is already in front".format(wanted))
    table = [item for item in table if item["name"] != wanted]
    table.append(layer)
    return _result(OK, table, "{} in front".format(wanted), name=wanted)


def to_back(layers, name):
    """Draw a layer under everything else."""
    table = clean(layers)
    wanted = _name(name)
    layer = find(table, wanted)
    if layer is None:
        return _result(REFUSED, table, "{} is not on the page".format(wanted))
    if table[0]["name"] == wanted:
        return _result(REFUSED, table, "{} is already at the back".format(wanted))
    table = [item for item in table if item["name"] != wanted]
    table.insert(0, layer)
    return _result(OK, table, "{} at the back".format(wanted), name=wanted)


def under(layers, x, y):
    """The frontmost layer a click at this point lands on, or nothing."""
    left = _number(x, "the click across")
    top = _number(y, "the click down")
    for layer in reversed(clean(layers)):
        if (layer["x"] <= left < layer["x"] + layer["width"]
                and layer["y"] <= top < layer["y"] + layer["height"]):
            return layer
    return None


def describe(result):
    """One short English sentence describing a change to the page."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned change")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
