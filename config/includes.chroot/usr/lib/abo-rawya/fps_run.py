"""A frame rate is a fact only when it says where and how it was measured.

One run is one line: the game, the settings, the card and its driver, the average
and the slow frames, and where it happened. A run inside a VM is refused, because
that number is not a number for this machine, and a slow-frame figure above the
average is refused because it cannot be true.
"""
import hashlib
import json
import re

NO_GAME = "اسم اللعبة ناقص."
NO_GPU = "اسم الكارت ناقص."
NO_DRIVER = "إصدار التعريف ناقص."
NO_AVG = "متوسط الـFPS مطلوب."
NO_LOW = "أبطأ ١٪ مطلوب."
BAD_NUMBER = "الأرقام لازم تبقى أرقام موجبة."
LOW_ABOVE_AVG = "أبطأ ١٪ مابيبقاش أعلى من المتوسط."
NOT_BARE_METAL = "القياس لازم يبقى bare metal، مش جوه VM ولا منقول."
BAD_PRESET = "الإعداد لازم يبقى low أو medium أو high أو ultra أو custom."
BAD_MINUTES = "القياس لازم يبقى دقيقة على الأقل."
BAD_RESOLUTION = "الدقة بالشكل 1920x1080."
NOT_A_MAPPING = "القياس لازم يبقى قاموس."
DIFFERENT_GAME = "مقارنة بين لعبتين مختلفتين."
DIFFERENT_SETTINGS = "المقارنة محتاجة نفس الإعدادات."
READY = "القياس متسجل."
PRESETS = ("low", "medium", "high", "ultra", "custom")
RESOLUTION = re.compile(r"^[0-9]{3,5}x[0-9]{3,5}$")


def _number(value, problem):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        return None, problem
    return float(value), None


def _text(value, problem):
    if not isinstance(value, str) or not value.strip():
        return None, problem
    return value.strip(), None


def run(record):
    """One measurement, or the reason it cannot be recorded."""
    if not isinstance(record, dict):
        raise ValueError("a run is a mapping")
    game, problem = _text(record.get("game"), NO_GAME)
    if problem:
        return {"ok": False, "reason": problem}
    gpu, problem = _text(record.get("gpu"), NO_GPU)
    if problem:
        return {"ok": False, "reason": problem}
    driver, problem = _text(record.get("driver"), NO_DRIVER)
    if problem:
        return {"ok": False, "reason": problem}
    average, problem = _number(record.get("avg_fps"), NO_AVG)
    if problem:
        return {"ok": False, "reason": problem}
    low, problem = _number(record.get("low_fps"), NO_LOW)
    if problem:
        return {"ok": False, "reason": problem}
    if low > average:
        return {"ok": False, "reason": LOW_ABOVE_AVG}
    where = (record.get("measured_on") or "").strip().lower()
    if where != "bare-metal":
        return {"ok": False, "reason": NOT_BARE_METAL}
    preset = (record.get("preset") or "").strip().lower()
    if preset not in PRESETS:
        return {"ok": False, "reason": BAD_PRESET}
    resolution = (record.get("resolution") or "").strip().lower()
    if not RESOLUTION.match(resolution):
        return {"ok": False, "reason": BAD_RESOLUTION}
    minutes, problem = _number(record.get("minutes"), BAD_MINUTES)
    if problem or minutes < 1:
        return {"ok": False, "reason": BAD_MINUTES}

    body = {
        "game": game,
        "gpu": gpu,
        "driver": driver,
        "avg_fps": round(average, 1),
        "low_fps": round(low, 1),
        "preset": preset,
        "resolution": resolution,
        "minutes": round(minutes, 1),
        "measured_on": "bare-metal",
    }
    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    body["digest"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    body["ok"] = True
    body["reason"] = READY
    return body


def compare(first, second):
    """Two runs of the same game and settings, with what changed."""
    if not isinstance(first, dict) or not isinstance(second, dict):
        raise ValueError("two runs are mappings")
    if not first.get("ok") or not second.get("ok"):
        return {"ok": False, "reason": "مفيش قياسين صالحين للمقارنة."}
    if first["game"].lower() != second["game"].lower():
        return {"ok": False, "reason": DIFFERENT_GAME}
    if first["preset"] != second["preset"] or first["resolution"] != second["resolution"]:
        return {"ok": False, "reason": DIFFERENT_SETTINGS}
    return {
        "ok": True,
        "reason": READY,
        "game": first["game"],
        "avg_delta": round(second["avg_fps"] - first["avg_fps"], 1),
        "low_delta": round(second["low_fps"] - first["low_fps"], 1),
        "driver_changed": first["driver"] != second["driver"],
        "same_digest": first["digest"] == second["digest"],
    }


def line(result):
    """One line for the log."""
    if not isinstance(result, dict) or "ok" not in result:
        raise ValueError("a result has an outcome")
    if not result["ok"]:
        return "قياس ألعاب: مرفوض — %s" % result["reason"]
    if "avg_delta" in result:
        return "قياس ألعاب: %s، المتوسط %+.1f، أبطأ ١٪ %+.1f%s." % (
            result["game"], result["avg_delta"], result["low_delta"],
            "، التعريف اتغيّر" if result["driver_changed"] else "")
    return "قياس ألعاب: %s %.1f متوسط، %.1f أبطأ ١٪، %s %s." % (
        result["game"], result["avg_fps"], result["low_fps"], result["preset"], result["resolution"])
