"""Turning the shortcut table into the two files the desktop reads.

`shortcut_map` decides which key opens which place. This module is the step after
it: one launcher entry per place, and the shortcut file that points each key at
that launcher. It builds text and hands it back. It writes nothing, installs
nothing and starts nothing, so a plan that would be wrong is refused before any
file exists.

A plan is refused when the table carries a conflict, because two places cannot
share one key, and when a place has no command behind it.
"""
from shortcut_map import ACTIONS, clean, conflicts

OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)

LABELS = {
    "workspace": "Abo Rawya Workspace",
    "mascot-studio": "Abo Rawya Mascot Studio",
    "runtime": "Abo Rawya Runtime",
    "design": "Abo Rawya Design Studio",
    "files": "Files",
}
COMMANDS = {
    "workspace": "/usr/bin/abo-rawya-workspace",
    "mascot-studio": "/usr/bin/abo-rawya-mascot-studio",
    "runtime": "/usr/bin/abo-rawya-runtime",
    "design": "/usr/bin/abo-rawya-design",
    "files": "/usr/bin/dolphin",
}
ICONS = {
    "workspace": "folder-templates",
    "mascot-studio": "applications-graphics",
    "runtime": "applications-system",
    "design": "applications-graphics",
    "files": "system-file-manager",
}
SHORTCUT_FILE = "kglobalshortcutsrc"
NO_KEY = "none"


def _action(action):
    if action not in ACTIONS:
        raise ValueError("that is not one of the desktop's places")
    return action


def entry_name(action):
    """The launcher file name for one place."""
    return "abo-rawya-{}.desktop".format(_action(action))


def desktop_entry(action):
    """The text of one launcher entry, as the desktop menu reads it."""
    action = _action(action)
    lines = [
        "[Desktop Entry]",
        "Type=Application",
        "Version=1.0",
        "Name={}".format(LABELS[action]),
        "Comment=Open {}".format(LABELS[action]),
        "Exec={}".format(COMMANDS[action]),
        "Icon={}".format(ICONS[action]),
        "Terminal=false",
        "StartupNotify=true",
        "Categories=System;Utility;",
        "X-Abo-Rawya-Place={}".format(action),
    ]
    return "\n".join(lines) + "\n"


def desktop_entries():
    """Every launcher entry, keyed by file name, in the order the places are listed."""
    return {entry_name(action): desktop_entry(action) for action in ACTIONS}


def shortcut_lines(bindings):
    """The shortcut file's sections for the five places, with the current keys."""
    table = clean(bindings)
    blocks = []
    for action in ACTIONS:
        blocks.append("[services][{}]".format(entry_name(action)))
        blocks.append("_launch={}".format(LABELS[action]))
        blocks.append("{key}={label},{none},{label}".format(
            key=table[action], label=LABELS[action], none=NO_KEY))
        blocks.append("")
    return blocks


def shortcut_config(bindings):
    """The whole shortcut file as text, ending with one newline."""
    return "\n".join(shortcut_lines(bindings)).rstrip("\n") + "\n"


def key_for(bindings, action):
    """The key that opens one place."""
    return clean(bindings)[_action(action)]


def plan(bindings):
    """The files to install, or a refusal that names why nothing can be installed."""
    table = clean(bindings)
    shared = conflicts(table)
    if shared:
        first = shared[0]
        return {"state": REFUSED, "files": {}, "bindings": table,
                "reason": "{} opens {} as well".format(
                    first["key"], " and ".join(first["actions"]))}
    missing = [action for action in ACTIONS if not COMMANDS.get(action)]
    if missing:
        return {"state": REFUSED, "files": {}, "bindings": table,
                "reason": "{} has no command behind it".format(missing[0])}
    files = {"usr/share/applications/" + name: text
             for name, text in desktop_entries().items()}
    files["etc/skel/.config/" + SHORTCUT_FILE] = shortcut_config(table)
    return {"state": OK, "files": files, "bindings": table,
            "reason": "{} places on {} keys".format(len(ACTIONS), len(set(table.values())))}


def describe(result):
    """One short English sentence describing a plan."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned plan")
    if result["state"] == OK:
        return "Ready: {}.".format(result["reason"])
    return "Not installed: {}.".format(result["reason"])
