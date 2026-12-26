"""Record how long desktop actions really take on the machine that runs them.

Every window writes one JSON line the first time it is shown, measuring from
process start, so the numbers come from the user's own computer instead of a
guess made on a build machine. Nothing here may break the app: every failure is
swallowed and the log is capped.
"""
import json
import os
import time
from pathlib import Path

_START = time.monotonic()
MAX_BYTES = 512 * 1024


def log_path():
    base = Path(os.environ.get("XDG_STATE_HOME") or (Path.home() / ".local/state"))
    return base / "abo-rawya" / "navigation.log"


def record(action, milliseconds, **extra):
    try:
        path = log_path()
        if path.exists() and path.stat().st_size > MAX_BYTES:
            path.replace(path.with_suffix(".log.old"))
        path.parent.mkdir(parents=True, exist_ok=True)
        row = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "action": action,
               "ms": round(float(milliseconds), 1)}
        row.update(extra)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        return True
    except OSError:
        return False


def since_start(action, **extra):
    """Log one action measured from this process's start."""
    return record(action, (time.monotonic() - _START) * 1000, **extra)


def watch(window, action=None):
    """Log the first time a window is shown, then stay out of the way."""
    name = action or type(window).__name__
    original = window.showEvent
    state = {"done": False}

    def showEvent(event):
        if not state["done"]:
            state["done"] = True
            since_start(name)
        return original(event)

    window.showEvent = showEvent
    return window
