"""Which game is worth what, and what may honestly be claimed about it.

Every row answers three questions: does it start on Linux, is it blocked by its
anti-cheat, and where was the frame rate actually measured. A number taken
inside a VM is not a number for this machine, so the matrix refuses it rather
than printing something nobody can reproduce.
"""
import re

NOT_A_LIST = "المصفوفة لازم تبقى قائمة ألعاب."
NO_NAME = "اللعبة محتاجة اسم."
DUPLICATE = "نفس اللعبة مكررة في المصفوفة."
BAD_ANTICHEAT = "نوع الحماية لازم يبقى none أو eac أو battleye أو kernel أو custom."
BAD_STATE = "حالة التشغيل لازم تبقى works أو gold أو silver أو broken أو blocked."
KERNEL_BLOCKED = "حماية على مستوى الكيرنل: مفيش تشغيل على لينكس، مهما قال حد غير كده."
WINDOWS_NUMBER = "رقم الـFPS لازم يبقى مقاس bare metal، مش جوه VM ولا منقول من ويندوز."
BAD_FPS = "الـFPS لازم يبقى رقم موجب."
READY = "المصفوفة جاهزة."

ANTICHEAT = ("none", "eac", "battleye", "kernel", "custom")
STATES = ("works", "gold", "silver", "broken", "blocked")
BLOCKING = ("kernel",)
STATE_RANK = {"works": 0, "gold": 1, "silver": 2, "broken": 3, "blocked": 4}


def _name(value):
    if not isinstance(value, str) or not value.strip():
        return None, NO_NAME
    return re.sub(r"\s+", " ", value.strip()), None


def game(entry):
    """One row, or the reason it cannot stand in the matrix."""
    if not isinstance(entry, dict):
        raise ValueError("a row is a mapping")
    name, problem = _name(entry.get("name"))
    if problem:
        return {"ok": False, "reason": problem}
    anticheat = (entry.get("anticheat") or "none").strip().lower()
    if anticheat not in ANTICHEAT:
        return {"ok": False, "reason": BAD_ANTICHEAT}
    state = (entry.get("linux") or "").strip().lower()
    if state not in STATES:
        return {"ok": False, "reason": BAD_STATE}
    if anticheat in BLOCKING and state != "blocked":
        return {"ok": False, "reason": KERNEL_BLOCKED}

    measured = entry.get("fps")
    if measured is not None:
        if not isinstance(measured, (int, float)) or isinstance(measured, bool) or measured <= 0:
            return {"ok": False, "reason": BAD_FPS}
        where = (entry.get("measured_on") or "").strip().lower()
        if where != "bare-metal":
            return {"ok": False, "reason": WINDOWS_NUMBER}

    return {
        "ok": True,
        "reason": READY,
        "name": name,
        "anticheat": anticheat,
        "linux": state,
        "playable": state in ("works", "gold", "silver") and anticheat not in BLOCKING,
        "fps": measured,
        "measured_on": "bare-metal" if measured is not None else None,
        "needs_measurement": measured is None and state in ("works", "gold", "silver"),
    }


def matrix(entries):
    """Every row, ranked by what can actually be played, or refused whole."""
    if not isinstance(entries, list):
        return {"ok": False, "reason": NOT_A_LIST, "rows": []}
    rows = []
    seen = {}
    for entry in entries:
        result = game(entry)
        if not result["ok"]:
            return {"ok": False, "reason": result["reason"], "rows": []}
        key = result["name"].lower()
        if key in seen:
            return {"ok": False, "reason": DUPLICATE, "rows": []}
        seen[key] = result["name"]
        rows.append(result)
    rows.sort(key=lambda row: (not row["playable"], STATE_RANK[row["linux"]],
                               row["fps"] is None, -(row["fps"] or 0), row["name"].lower()))
    for position, row in enumerate(rows, start=1):
        row["rank"] = position
    return {"ok": True, "reason": READY, "rows": rows}


def measurement_plan(result):
    """The games still owed a bare-metal number, in matrix order."""
    if not isinstance(result, dict) or "rows" not in result or "ok" not in result:
        raise ValueError("a matrix has rows and an outcome")
    if not result["ok"]:
        return []
    return [row["name"] for row in result["rows"] if row["needs_measurement"]]


def line(result):
    """One line for the log."""
    if not isinstance(result, dict) or "ok" not in result:
        raise ValueError("a matrix has an outcome")
    if not result["ok"]:
        return "مصفوفة الألعاب: مرفوضة — %s" % result["reason"]
    playable = [row for row in result["rows"] if row["playable"]]
    measured = [row for row in playable if row["fps"] is not None]
    if not playable:
        return "مصفوفة الألعاب: %d لعبة، مفيش لعبة قابلة للتشغيل." % len(result["rows"])
    return "مصفوفة الألعاب: %d لعبة، %d قابلة للتشغيل، %d مقاسة bare metal." % (
        len(result["rows"]), len(playable), len(measured))
