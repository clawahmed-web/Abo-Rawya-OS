"""The path a download takes, from the moment it is named to the moment it opens.

`download_gate` answers what a file is and what may happen next. This module is the
path itself: a download is recorded with where it came from, the gate is asked, a
scan verdict is attached when one arrives, and the owner's answer is recorded. The
rules, and they are the whole design:

* A download with no source is not a download. Nothing says where the file came
  from, so it is refused before anything else is asked.
* A file bigger than the limit is asked about rather than allowed quietly.
* A good scan never opens a file by itself. The owner's own answer does, and only
  when the gate said the file may be asked about.
* A record that is waiting for a scan does not take an owner's answer, and a record
  that is waiting for the owner does not take a verdict: each state has one way out.
* Nothing here downloads, scans or opens anything. It records the path and who
  decided what.
"""
import download_gate as gate

PENDING = "pending"
WAITING_SCAN = "waiting_scan"
WAITING_OWNER = "waiting_owner"
ALLOWED = "allowed"
REFUSED = "refused"

LIMIT_BYTES = 4 * 1024 ** 3

BAD_NAME = "الملف محتاج اسم."
BAD_SOURCE = "التحميل محتاج مصدر: من غير مصدر مفيش ملف."
BAD_SIZE = "الحجم لازم يكون رقم صحيح مش سالب."
BAD_ANSWER = "الرد لازم يكون أيوه أو لأ."
WRONG_STATE = "الحالة «{}» مابتاخدش الخطوة دي."
NO_SOURCE = "«{}» من غير مصدر، فمش هينزل أصلًا."
TOO_BIG = "«{}» أكبر من الحد ({} بايت)، فالسؤال قبل التنزيل."
NEEDS_SCAN = "«{}» مستني نتيجة الفحص قبل أي قرار."
SCANNED = "«{}» الفحص {}، والحالة بقت «{}»."
VERDICT_WORD = {gate.GOOD: "عدّى", gate.BAD: "قال إنه خطر"}
ALLOWED_LINE = "«{}» مسموح، والقرار قرار المالك."
REFUSED_LINE = "«{}» مرفوض، ومش هيتفتح."


def _name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(BAD_NAME)
    return value.strip()


def _source(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(BAD_SOURCE)
    return value.strip()


def _verdict(value):
    if not isinstance(value, str) or value.strip().lower() not in (gate.GOOD, gate.BAD):
        raise ValueError(gate.BAD_VERDICT)
    return value.strip().lower()


def _size(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(BAD_SIZE)
    return value


def _record(name, source, size, verdict, state, steps, reason):
    return {"name": name, "source": source, "size": size, "verdict": verdict,
            "state": state, "steps": list(steps), "reason": reason}


def _state_for(decision):
    if decision["needs_scan"]:
        return WAITING_SCAN
    if decision["action"] == gate.ASK:
        return WAITING_OWNER
    if decision["action"] == gate.OPEN:
        return ALLOWED
    return REFUSED


def begin(name, source, size=None):
    """Open the path for one download and ask the gate what it is."""
    cleaned = _name(name)
    origin = _source(source)
    counted = _size(size)
    decision = gate.decide(cleaned)
    state = _state_for(decision)
    steps = ("gate:{}".format(decision["action"]),)
    reason = decision["reason"]
    if state != REFUSED and counted is not None and counted > LIMIT_BYTES:
        state = WAITING_OWNER
        steps = steps + ("size_over_limit",)
        reason = TOO_BIG.format(cleaned, LIMIT_BYTES)
    return _record(cleaned, origin, counted, None, state, steps, reason)


def attach_verdict(record, verdict):
    """Record what the scanner said, and let the gate decide again."""
    if not isinstance(record, dict) or "state" not in record:
        raise ValueError(WRONG_STATE.format("?"))
    if record["state"] != WAITING_SCAN:
        raise ValueError(WRONG_STATE.format(record["state"]))
    decision = gate.decide(record["name"], verdict)
    state = _state_for(decision)
    steps = tuple(record.get("steps") or ()) + ("scan:{}".format(decision["action"]),)
    reason = SCANNED.format(record["name"], VERDICT_WORD[_verdict(verdict)], state)
    return _record(record["name"], record["source"], record.get("size"),
                   _verdict(verdict), state, steps, reason)


def answer(record, allow):
    """Record the owner's answer to a question the gate asked."""
    if not isinstance(record, dict) or "state" not in record:
        raise ValueError(WRONG_STATE.format("?"))
    if record["state"] != WAITING_OWNER:
        raise ValueError(WRONG_STATE.format(record["state"]))
    if not isinstance(allow, bool):
        raise ValueError(BAD_ANSWER)
    steps = tuple(record.get("steps") or ()) + ("owner:{}".format("yes" if allow else "no"),)
    if allow:
        return _record(record["name"], record["source"], record.get("size"),
                       record.get("verdict"), ALLOWED, steps, ALLOWED_LINE.format(record["name"]))
    return _record(record["name"], record["source"], record.get("size"),
                   record.get("verdict"), REFUSED, steps, REFUSED_LINE.format(record["name"]))


def state_of(record):
    """Where the path stopped."""
    if not isinstance(record, dict) or "state" not in record:
        raise ValueError(WRONG_STATE.format("?"))
    return record["state"]


def may_open(record):
    """True only when the owner's own answer, or the gate's open, allows it."""
    return state_of(record) == ALLOWED


def describe(record):
    """One Arabic line for the panel."""
    if not isinstance(record, dict) or "reason" not in record:
        raise ValueError("الوصف محتاج قرار.")
    return record["reason"]
