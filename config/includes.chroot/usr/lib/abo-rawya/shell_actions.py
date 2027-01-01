"""What the palette offers and what happens when something is chosen.

The list of things, and the one rule that matters: a state-changing choice asks
before anything runs, and nothing runs until an answer comes back confirmed.
The actual work is a callable handed in by the shell, so this file starts nothing.
"""
import command_palette as palette


def entries_for(apps=None, pages=(), commands=()):
    """Apps from the hub's own list, then pages, then commands."""
    entries = []
    if apps:
        entries.extend(palette.from_hub_apps(apps))
    for item in pages:
        entries.append(palette.Entry(item[0], item[1], tuple(item[2]) if len(item) > 2 else (),
                                     "screen"))
    for item in commands:
        dangerous = len(item) > 3 and item[3] is True
        entries.append(palette.Entry(item[0], item[1], tuple(item[2]) if len(item) > 2 else (),
                                     "command", dangerous))
    return palette.build(entries)


def find(entries, entry_id):
    for entry in entries:
        if entry.id == entry_id:
            return entry
    return None


def activate(entries, entry_id, confirmed=False, executor=None):
    """Return (verdict, result). "ask" never calls the executor."""
    entry = find(entries, entry_id)
    if entry is None:
        return "missing", None
    if palette.decide(entry, confirmed=confirmed) == "ask":
        return "ask", None
    if executor is None:
        return "run", None
    return "run", executor(entry)
