"""The one place the desktop builds the engine's connection.

Three modules know different things: `engine_gateway` sends one question,
`call_pace` judges whether a call may go, and `pace_ledger` remembers what was
spent. This one joins them, so the desktop has a single call to make instead of
three to keep in step, and so the ledger path is decided in one place rather than
passed around by hand.

Three promises hold here:

* The folder is the app's own. `prepare()` creates the state folder when it is
  missing, so the first run works, and refuses a path that is a file, so a typo
  cannot write a ledger on top of something else.
* The clock is handed in. The panel and the tests pass their own; the default is
  the machine's clock.
* Nothing is sent here. `session()` hands back a gateway the caller uses, and the
  caller still brings the one function that makes the request.
"""
import os
import time

import call_pace
import engine_gateway
import pace_ledger

STATE_FOLDER = (".local", "state", "abo-rawya")
LEDGER_NAME = "calls.jsonl"

NOT_A_HOME = "مجلد المستخدم لازم يبقى نص."
NOT_A_FOLDER = "مسار الحالة لازم يبقى مجلد."
NOT_A_CLOCK = "الساعة لازم تبقى دالة بترجّع الوقت."


def default_path(home=None):
    """Where this user's call ledger lives."""
    if home is None:
        home = os.path.expanduser("~")
    if not isinstance(home, str) or not home.strip():
        raise ValueError(NOT_A_HOME)
    return os.path.join(home.strip(), *STATE_FOLDER, LEDGER_NAME)


def prepare(path):
    """Make sure the folder holding the ledger exists, and hand the path back."""
    if not isinstance(path, str) or not path.strip():
        raise ValueError(pace_ledger.NOT_A_PATH)
    path = path.strip()
    folder = os.path.dirname(os.path.abspath(path))
    if os.path.exists(folder):
        if not os.path.isdir(folder):
            raise ValueError(NOT_A_FOLDER)
        return path
    os.makedirs(folder, mode=0o700)
    return path


def clock():
    """The machine's clock, in whole seconds."""
    return int(time.time())


def _clock(now):
    if now is None:
        return clock
    if not callable(now):
        raise ValueError(NOT_A_CLOCK)
    return now


def session(url, key, post, path=None, home=None, now=None):
    """A gateway that asks the ledger before every call and writes down what it cost."""
    where = prepare(path or default_path(home))
    book = pace_ledger.Ledger(where)
    read_clock = _clock(now)
    engine = engine_gateway.Gateway(
        url, key, post,
        gate=lambda kind: book.gate(kind, read_clock()),
        record=lambda neurons, kind: book.record(neurons, kind, read_clock()),
    )
    engine.ledger_path = where
    return engine


def status(path=None, home=None, now=None):
    """What the panel shows: may a call go now, what is left, and what was unreadable."""
    where = prepare(path or default_path(home))
    book = pace_ledger.Ledger(where)
    moment = _clock(now)()
    reading = book.read()
    return {
        "path": where,
        "gate": call_pace.pace(reading["calls"], moment, call_pace.CHAT),
        "remaining": call_pace.remaining(reading["calls"], moment),
        "broken": reading["broken"],
    }
