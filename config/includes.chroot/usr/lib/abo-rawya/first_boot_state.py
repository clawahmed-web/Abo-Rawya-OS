"""Where the answers of a first start live, and whether this machine has had one.

`first_boot.Setup` owns the questions and refuses a wrong answer; it keeps nothing.
This module owns the file those answers go into: one record, written whole and
replaced in one step, so a machine that loses power mid-write comes back with the
setup it had rather than half of a new one. Nothing secret is ever written here -
the account is recorded as `{"set": True}` and never as a password.
"""
import json
import os
from pathlib import Path

FILE_NAME = "first-boot.json"
FORMAT = 1


def state_dir():
    """The folder the record lives in, beside the rest of the program's own files."""
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "abo-rawya"


def state_path():
    return state_dir() / FILE_NAME


def read(path=None):
    """The record, or None when this machine has never finished a first start."""
    target = Path(path) if path is not None else state_path()
    try:
        record = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict) or record.get("format") != FORMAT:
        return None
    if not isinstance(record.get("answers"), dict):
        return None
    return record


def complete(path=None):
    """Whether the first start is behind us, asked of the record and nothing else."""
    record = read(path)
    return bool(record and record.get("complete"))


def save(setup, path=None, now=None):
    """Write the answers as they stand, and say whether they are enough to finish."""
    if not hasattr(setup, "finish"):
        raise ValueError("a first start is what knows its own answers")
    result = setup.finish()
    record = {"format": FORMAT,
              "complete": bool(result["finished"]),
              "missing": list(result.get("missing") or []),
              "answers": setup.answers}
    target = Path(path) if path is not None else state_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    # Written beside the record and moved over it: a machine that dies mid-write
    # keeps the setup it had instead of a truncated file.
    scratch = target.with_name(target.name + ".new")
    scratch.write_text(json.dumps(record, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    os.replace(str(scratch), str(target))
    return record


def load_setup(path=None):
    """A Setup holding the answers already given, so a restart does not ask again."""
    import first_boot
    record = read(path)
    return first_boot.Setup((record or {}).get("answers") or {})
