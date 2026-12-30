"""How fast the engine may call the gateway, and when it has to wait.

The free tier has a ceiling: ten thousand neurons a day, reset at midnight UTC,
and the owner asked that the chat keeps its share of it. This module answers one
question before every call — may it go now, how long to wait, or is it refused —
from the calls already recorded. It sends nothing, waits for nothing and counts
nothing itself; the caller brings the ledger and takes the answer.
"""
CHAT = "chat"
BENCHMARK = "benchmark"
KINDS = (CHAT, BENCHMARK)

MIN_GAP_S = 3
PER_MINUTE = 6
DAY_NEURONS = 10000
BENCHMARK_NEURONS = 5000
DAY_S = 86400

ALLOWED = "allowed"
WAIT = "wait"
REFUSED = "refused"

NOT_A_LIST = "النداءات لازم تبقى قائمة."
NOT_A_CALL = "كل نداء محتاج وقت وعدد نيورونات."
BAD_KIND = "النوع يا شات يا بنشمارك."
BAD_NOW = "الوقت لازم يبقى ثواني صحيحة."


def _whole(value, what):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(what)
    if value < 0:
        raise ValueError(what)
    return value


def _amount(value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(what)
    if value < 0:
        raise ValueError(what)
    return float(value)


def _now(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(BAD_NOW)
    if value < 0:
        raise ValueError(BAD_NOW)
    return value


def _kind(value):
    if value not in KINDS:
        raise ValueError(BAD_KIND)
    return value


def _calls(value):
    if not isinstance(value, (list, tuple)):
        raise ValueError(NOT_A_LIST)
    out = []
    for item in value:
        if not isinstance(item, dict):
            raise ValueError(NOT_A_CALL)
        ts = _whole(item.get("ts"), NOT_A_CALL)
        neurons = _amount(item.get("neurons"), NOT_A_CALL)
        kind = _kind(item.get("kind", CHAT))
        out.append({"ts": ts, "neurons": neurons, "kind": kind})
    return out


def day_start(now):
    """Midnight UTC of the day this moment falls in, in seconds."""
    return _now(now) - (_now(now) % DAY_S)


def today(calls, now):
    """The calls recorded since midnight UTC, up to this moment."""
    start = day_start(now)
    now = _now(now)
    return [c for c in _calls(calls) if start <= c["ts"] <= now]


def spent(calls, now, kind=None):
    """Neurons used since midnight UTC, all calls or one kind."""
    if kind is not None:
        _kind(kind)
    return sum(c["neurons"] for c in today(calls, now)
               if kind is None or c["kind"] == kind)


def _window(calls, now, seconds):
    now = _now(now)
    return [c for c in calls if now - seconds < c["ts"] <= now]


def pace(calls, now, kind=CHAT):
    """Whether a call may go now, and if not, how long until it may."""
    now = _now(now)
    kind = _kind(kind)
    ledger = _calls(calls)
    for call in ledger:
        if call["ts"] > now:
            raise ValueError(NOT_A_CALL)
    used_today = spent(ledger, now)
    if used_today >= DAY_NEURONS:
        return {"allowed": False, "state": REFUSED, "wait_s": day_start(now) + DAY_S - now,
                "reason": "حصة اليوم خلصت، والعدّاد بيتصفّر ٠٠:٠٠ UTC"}
    if kind == BENCHMARK and spent(ledger, now, BENCHMARK) >= BENCHMARK_NEURONS:
        return {"allowed": False, "state": REFUSED, "wait_s": 0,
                "reason": "البنشمارك وقف عند سقفه عشان الشات يفضل له نصيب"}
    if ledger:
        last = max(c["ts"] for c in ledger)
        if now - last < MIN_GAP_S:
            return {"allowed": False, "state": WAIT, "wait_s": last + MIN_GAP_S - now,
                    "reason": "فاصل صغير بين النداءين"}
    minute = _window(ledger, now, 60)
    if len(minute) >= PER_MINUTE:
        oldest = min(c["ts"] for c in minute)
        return {"allowed": False, "state": WAIT, "wait_s": oldest + 60 - now,
                "reason": "الحد في الدقيقة اتعدّى"}
    return {"allowed": True, "state": ALLOWED, "wait_s": 0, "reason": "الطريق فاضي"}


def remaining(calls, now):
    """What is left of the day, of the benchmark cap, and of this minute."""
    now = _now(now)
    ledger = _calls(calls)
    return {
        "neurons_left": max(0, DAY_NEURONS - spent(ledger, now)),
        "benchmark_left": max(0, BENCHMARK_NEURONS - spent(ledger, now, BENCHMARK)),
        "calls_left_this_minute": max(0, PER_MINUTE - len(_window(ledger, now, 60))),
    }


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or answer.get("state") not in (ALLOWED, WAIT, REFUSED):
        raise ValueError("الإجابة مش معروفة.")
    if answer["state"] == ALLOWED:
        return "ممكن نبعت دلوقتي."
    if answer["state"] == WAIT:
        return "استنى {} ثانية: {}.".format(answer.get("wait_s", 0), answer.get("reason", ""))
    return "مش هينفع دلوقتي: {}.".format(answer.get("reason", ""))
