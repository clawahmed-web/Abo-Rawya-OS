"""An update that started and never finished, found at the next start.

A machine loses power in the middle of an update, or the update itself fails after the
files were swapped. The next start has to know that, and has to know it from something
that survives the power cut rather than from the version number alone.

The marker is one small file written before anything is swapped and cleared after the
update finishes. At the next start it answers one question: did the update finish?

Four rules hold:

* No marker means no update was running. That is the ordinary case and it is not a
  fault to report.
* A marker and a running version equal to the marker's target means the update did
  finish and only the marker is stale: the answer is to clear it, never to roll back
  a working system.
* A marker and a running version equal to the marker's "from" means the update did
  not finish: the answer is the rollback plan `update_transaction.rollback` owns, and
  the snapshot behind it is checked by `snapshot_verify` first.
* A marker and a version that is neither is unknown. It is reported as unknown and
  the owner is asked; nothing is guessed and nothing is rolled back on a guess.

The marker is written to `.new` and `os.replace`d, so a power cut in the middle of
writing the marker cannot leave half a marker. Nothing here writes a package, swaps a
file or rolls anything back: it says what happened and which plan answers it.
"""
import json
import os
import time
from pathlib import Path

import snapshot_verify
import update_transaction

FORMAT = 1
FILE_NAME = "update-in-progress.json"
FINISHED = "finished"
INTERRUPTED = "interrupted"
UNKNOWN = "unknown"
QUIET = "quiet"

BAD_RECORD = "سجل التحديث لازم يكون فيه النسخة القديمة والجديدة."
BAD_PATH = "مسار السجل لازم يكون مسار ملف."


def marker_path(config_home=None):
    """Where the marker lives: the same config folder the rest of the program uses."""
    base = config_home or os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")
    return Path(base) / "abo-rawya" / FILE_NAME


def begin(current, target, snapshot, config_home=None, now=None):
    """Write the marker before anything is swapped."""
    # The versions are the owner's to validate: a marker with "beta" in it would be a
    # marker nobody can compare against anything.
    update_transaction.version(current)
    update_transaction.version(target)
    record = {"format": FORMAT,
              "from": str(current).strip(),
              "to": str(target).strip(),
              "snapshot": snapshot if isinstance(snapshot, dict) else {},
              "started_at": int(now if now is not None else time.time())}
    path = marker_path(config_home)
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_suffix(path.suffix + ".new")
    scratch.write_text(json.dumps(record, ensure_ascii=False, sort_keys=True),
                       encoding="utf-8")
    os.replace(scratch, path)
    return record


def read(config_home=None):
    """The marker as it was left, or None when no update was running."""
    path = marker_path(config_home)
    try:
        body = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        # A marker that cannot be read is not "no update": it is an answer of its own.
        return {"format": FORMAT, "unreadable": True}
    if not isinstance(body, dict):
        return {"format": FORMAT, "unreadable": True}
    return body


def clear(config_home=None):
    """Remove the marker once the update is known to have finished."""
    path = marker_path(config_home)
    try:
        path.unlink()
    except FileNotFoundError:
        return False
    return True


def _same(left, right):
    """Two version texts that mean the same version: 1.4 and 1.4.0.0 are equal."""
    a = update_transaction.version(left)
    b = update_transaction.version(right)
    width = max(len(a), len(b))
    return a + (0,) * (width - len(a)) == b + (0,) * (width - len(b))


def verdict(marker, running, actual_snapshot=None):
    """What the next start should say, and which plan answers it.

    `actual_snapshot` is the snapshot's contents as they really are, for
    `snapshot_verify.verify`. When it is not given, the snapshot is not claimed to be
    verified and the answer says so instead of promising a rollback.
    """
    if marker is None:
        return {"state": QUIET, "action": "none", "rollback": None,
                "line": "مفيش تحديث كان شغال، فمفيش حاجة تتعمل."}
    if marker.get("unreadable"):
        return {"state": UNKNOWN, "action": "ask", "rollback": None,
                "line": "فيه سجل تحديث مابقاش مقروء؛ محتاج قرار المالك قبل أي حاجة."}
    before = marker.get("from")
    after = marker.get("to")
    if not isinstance(before, str) or not isinstance(after, str):
        # A marker with the wrong shapes in it is a marker nobody can compare against
        # anything: that is unknown, and an unknown at start asks rather than raises.
        return {"state": UNKNOWN, "action": "ask", "rollback": None,
                "line": "سجل التحديث ناقص أو مش بالشكل الصح؛ محتاج قرار المالك قبل أي حاجة."}
    now = str(running).strip()
    if _same(now, after):
        return {"state": FINISHED, "action": "clear", "rollback": None,
                "line": "التحديث لـ{} خلص فعلًا؛ السجل بس اللي فضل، ويتشال.".format(after)}
    if _same(now, before):
        rollback = update_transaction.rollback({"from": before, "to": after,
                                                "snapshot": marker.get("snapshot")})
        checked = None
        if actual_snapshot is not None:
            body = marker.get("snapshot") or {}
            if isinstance(body, dict) and body.get("entries"):
                checked = snapshot_verify.verify(body, actual_snapshot)
        if checked is not None and not checked["ok"]:
            return {"state": INTERRUPTED, "action": "ask", "rollback": rollback,
                    "snapshot_ok": False,
                    "line": "التحديث ماخلصش، واللقطة نفسها مش مطابقة؛ محتاج قرار المالك."}
        if checked is None:
            return {"state": INTERRUPTED, "action": "rollback", "rollback": rollback,
                    "snapshot_ok": None,
                    "line": "التحديث ماخلصش والنسخة الشغالة {}؛ الخطة جاهزة، واللقطة "
                            "ماتفحصتش في النداء ده، والكتابة بقرار المالك.".format(before)}
        return {"state": INTERRUPTED, "action": "rollback", "rollback": rollback,
                "snapshot_ok": checked["ok"],
                "line": "التحديث ماخلصش والنسخة الشغالة {}، واللقطة مطابقة؛ الخطة جاهزة "
                        "والكتابة بقرار المالك.".format(before)}
    return {"state": UNKNOWN, "action": "ask", "rollback": None,
            "line": "النسخة الشغالة {} مش من التحديث ده؛ محتاج قرار المالك.".format(now)}


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or answer.get("state") not in (QUIET, FINISHED, INTERRUPTED, UNKNOWN):
        raise ValueError("حالة التحديث مش معروفة.")
    return answer.get("line") or ""
