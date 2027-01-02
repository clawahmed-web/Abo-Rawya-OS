"""The owner's answer to an update that did not finish, where the next start reads it.

A window that names a choice and cannot take it is a dead end, so the answer the owner
gives is written down here, beside the marker, and the next login reads it:

* The record names the update it answers - the marker's from, to and start time - so an
  old answer cannot be applied to a different update.
* One choice is recorded: continuing on the version that is on the machine. Rolling back
  needs the update path that owns the files, and that path is not wired yet, so it is not
  offered as a button here and nothing pretends to do it.
* The write is `.new` then `os.replace`, the same as the marker: a power cut in the middle
  of recording a decision cannot leave half a decision.
"""
import json
import os
import time
from pathlib import Path

FORMAT = 1
FILE_NAME = "update-decision.json"
CONTINUE = "continue"
CHOICES = (CONTINUE,)

BAD_CHOICE = "القرار المعروف هنا هو الإكمال بالنسخة اللي على الجهاز."
BAD_MARKER = "القرار محتاج سجل التحديث اللي اتاخد عليه."


def path(config_home=None):
    """Where the decision lives: beside the marker, in the program's config folder."""
    base = config_home or os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")
    return Path(base) / "abo-rawya" / FILE_NAME


def _stamp(marker):
    if not isinstance(marker, dict):
        raise ValueError(BAD_MARKER)
    return {"from": marker.get("from"), "to": marker.get("to"),
            "started_at": marker.get("started_at")}


def record(choice, marker, config_home=None, now=None):
    """Write the owner's answer, tied to the update it answers."""
    if choice not in CHOICES:
        raise ValueError(BAD_CHOICE)
    body = dict(_stamp(marker), format=FORMAT, choice=choice,
                at=int(now if now is not None else time.time()))
    target = path(config_home)
    target.parent.mkdir(parents=True, exist_ok=True)
    scratch = target.with_suffix(target.suffix + ".new")
    scratch.write_text(json.dumps(body, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    os.replace(scratch, target)
    return body


def read(config_home=None):
    """The decision as it was left, or None when the owner has not answered."""
    target = path(config_home)
    try:
        body = json.loads(target.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        # A decision that cannot be read is not an answer: it is nothing to act on.
        return {"format": FORMAT, "unreadable": True}
    return body if isinstance(body, dict) else {"format": FORMAT, "unreadable": True}


def matches(decision, marker):
    """Whether this answer is about this update, and not about an older one."""
    if not isinstance(decision, dict) or not isinstance(marker, dict):
        return False
    if decision.get("unreadable"):
        return False
    for key in ("from", "to", "started_at"):
        if decision.get(key) != marker.get(key):
            return False
    return decision.get("choice") in CHOICES


def clear(config_home=None):
    """Remove the answer once it has been acted on."""
    try:
        path(config_home).unlink()
    except FileNotFoundError:
        return False
    return True
