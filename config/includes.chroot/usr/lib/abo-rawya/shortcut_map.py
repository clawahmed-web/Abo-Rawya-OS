"""The desktop's own shortcuts: one key, one action, and a conflict that is said out loud.

The owner asked for shortcuts to the five places he works in — Workspace, Mascot
Studio, Runtime, Design and Files — and for them to be changeable. This module is
the table: which key opens what, whether a key is already taken before it is
given to something else, and what to do when a saved table carries a conflict.

It binds nothing at the window manager level and writes nothing: it answers about
the table it is given.
"""
WORKSPACE = "workspace"
MASCOT_STUDIO = "mascot-studio"
RUNTIME = "runtime"
DESIGN = "design"
FILES = "files"
ACTIONS = (WORKSPACE, MASCOT_STUDIO, RUNTIME, DESIGN, FILES)
DEFAULTS = {
    WORKSPACE: "Super+W",
    MASCOT_STUDIO: "Super+M",
    RUNTIME: "Super+R",
    DESIGN: "Super+D",
    FILES: "Super+F",
}
MAX_KEY = 32
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)


def _result(state, bindings, reason="", **extra):
    if state not in STATES:
        raise ValueError("unknown state")
    result = {"state": state, "bindings": dict(bindings), "reason": reason}
    result.update(extra)
    return result


def _key(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a shortcut must be text")
    if len(value.strip()) > MAX_KEY:
        raise ValueError("the shortcut is too long")
    return value.strip()


def clean(bindings):
    """Keep only the five known actions, with a valid key each, defaulting the rest."""
    if not isinstance(bindings, dict):
        raise ValueError("the shortcuts must be a mapping")
    table = {}
    for action in ACTIONS:
        value = bindings.get(action)
        table[action] = DEFAULTS[action]
        if isinstance(value, str) and value.strip():
            table[action] = _key(value)
    return table


def conflicts(bindings):
    """Return the keys that two actions share, with both actions named."""
    table = clean(bindings)
    seen = {}
    for action in ACTIONS:
        seen.setdefault(table[action], []).append(action)
    return [{"key": key, "actions": actions} for key, actions in seen.items()
            if len(actions) > 1]


def resolve(bindings, key):
    """The action a key opens, or nothing when it opens nothing."""
    wanted = _key(key)
    table = clean(bindings)
    for action in ACTIONS:
        if table[action] == wanted:
            return action
    return None


def rebind(bindings, action, key):
    """Give an action a new key, unless that key already opens something else."""
    if action not in ACTIONS:
        raise ValueError("that is not one of the desktop's actions")
    table = clean(bindings)
    wanted = _key(key)
    holder = resolve(table, wanted)
    if holder is not None and holder != action:
        return _result(REFUSED, table,
                       "{} already opens {}".format(wanted, holder), holder=holder)
    if table[action] == wanted:
        return _result(REFUSED, table, "{} already opens {}".format(wanted, action))
    previous = table[action]
    table[action] = wanted
    return _result(OK, table, "{} now opens with {}".format(action, wanted),
                   action=action, previous=previous, key=wanted)


def describe(result):
    """Return one short English sentence describing a shortcut change."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned change")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
