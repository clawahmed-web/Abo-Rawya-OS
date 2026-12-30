"""Where the pacing ledger lives on the machine, and what the clock says.

`call_pace` judges; this module keeps the record it judges and reads the clock the
desktop would otherwise have to supply by hand. The ledger is one small JSON object
per line, appended and never rewritten, so a crash costs the last line and not the
whole day.

Three promises hold here:

* The ledger is the caller's file. It is opened only at the path it was given, and
  nothing else on the disk is touched.
* A broken line does not stop the engine. It is counted and skipped, because a
  ledger that refuses to be read would block every call for the rest of the day.
* Nothing is judged here. The pace, the caps and the reasons all come from
  `call_pace`, so there is one place that decides and one place that remembers.
"""
import json
import os
import time

import call_pace

NOT_A_PATH = "السجل محتاج مسار ملف."
NO_FOLDER = "مجلد السجل مش موجود."
NOT_A_RECORD = "السطر ده مش نداء صالح."


def _path(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(NOT_A_PATH)
    path = value.strip()
    folder = os.path.dirname(os.path.abspath(path))
    if not os.path.isdir(folder):
        raise ValueError(NO_FOLDER)
    return path


def _moment(now):
    if now is None:
        return int(time.time())
    if isinstance(now, bool) or not isinstance(now, int) or now < 0:
        raise ValueError(call_pace.BAD_NOW)
    return now


class Ledger(object):
    """One file of calls, and the two answers the gateway asks for."""

    def __init__(self, path):
        self.path = _path(path)

    def __repr__(self):
        return "Ledger(path={!r})".format(self.path)

    def lines(self):
        """Every line in the file, without judging any of them."""
        if not os.path.exists(self.path):
            return []
        with open(self.path, "r", encoding="utf-8") as handle:
            return handle.read().splitlines()

    def read(self):
        """The calls that can be judged, and how many lines could not be."""
        calls = []
        broken = 0
        for line in self.lines():
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except ValueError:
                broken += 1
                continue
            if not isinstance(item, dict):
                broken += 1
                continue
            ts = item.get("ts")
            neurons = item.get("neurons")
            kind = item.get("kind", call_pace.CHAT)
            if isinstance(ts, bool) or not isinstance(ts, int) or ts < 0:
                broken += 1
                continue
            if isinstance(neurons, bool) or not isinstance(neurons, (int, float)) or neurons < 0:
                broken += 1
                continue
            if kind not in call_pace.KINDS:
                broken += 1
                continue
            calls.append({"ts": ts, "neurons": float(neurons), "kind": kind})
        return {"calls": calls, "broken": broken}

    def calls(self):
        """Only the calls, for a caller that does not care about broken lines."""
        return self.read()["calls"]

    def record(self, neurons, kind=call_pace.CHAT, now=None):
        """Write one call down, and hand it back as it was written."""
        if isinstance(neurons, bool) or not isinstance(neurons, (int, float)) or neurons < 0:
            raise ValueError("عدد النيورونات رقم من صفر.")
        if kind not in call_pace.KINDS:
            raise ValueError(call_pace.BAD_KIND)
        item = {"ts": _moment(now), "neurons": float(neurons), "kind": kind}
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(item, sort_keys=True) + "\n")
        return dict(item)

    def gate(self, kind=call_pace.CHAT, now=None):
        """Whether a call of this kind may go now, from what the file says."""
        return call_pace.pace(self.calls(), _moment(now), kind)

    def remaining(self, now=None):
        """What is left of the day, of the benchmark share and of the minute."""
        return call_pace.remaining(self.calls(), _moment(now))

    def today(self, now=None):
        """The calls already written down since midnight UTC."""
        return call_pace.today(self.calls(), _moment(now))
