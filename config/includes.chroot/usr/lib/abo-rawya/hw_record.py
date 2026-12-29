"""A machine written down once, so a later test knows what it ran on.

A compatibility answer without the BIOS and kernel it was measured on is a rumour.
This record keeps those two versions with the hardware facts, gives the whole thing
one digest, and compares a later machine against it so a changed BIOS or kernel
shows up as a change instead of being assumed harmless.
"""
import hashlib
import json
import re

NO_BIOS = "إصدار الـBIOS ناقص."
NO_KERNEL = "إصدار النواة ناقص."
BAD_VERSION = "الإصدار بحروف وأرقام ونقط وشرطات بس."
NO_CPU = "اسم المعالج ناقص."
NO_RAM = "حجم الرام مطلوب."
BAD_RAM = "حجم الرام لازم يبقى رقم موجب."
BAD_GPU = "كروت الشاشة لازم تبقى قائمة أسماء."
NOT_A_RECORD = "السجل لازم يبقى قاموس."
READY = "السجل جاهز."
SAME = "نفس الجهاز."
DRIFTED = "الجهاز اتغيّر."
DIFFERENT = "جهاز تاني خالص."
NOT_COMPARABLE = "مفيش سجلين صالحين للمقارنة."

VERSION = re.compile(r"^[0-9A-Za-z][0-9A-Za-z.\-]*$")
IDENTITY = ("cpu", "ram_gb", "gpu")
FIRMWARE = ("bios", "kernel")


def _version(value, problem):
    if not isinstance(value, str) or not value.strip():
        return None, problem
    text = value.strip()
    if not VERSION.match(text):
        return None, BAD_VERSION
    return text, None


def record(facts):
    """A machine, or the reason it cannot be written down."""
    if not isinstance(facts, dict):
        raise ValueError("a record is a mapping")
    bios, problem = _version(facts.get("bios"), NO_BIOS)
    if problem:
        return {"ok": False, "reason": problem}
    kernel, problem = _version(facts.get("kernel"), NO_KERNEL)
    if problem:
        return {"ok": False, "reason": problem}
    cpu = facts.get("cpu")
    cpu = cpu.strip() if isinstance(cpu, str) else ""
    if not cpu:
        return {"ok": False, "reason": NO_CPU}
    ram = facts.get("ram_gb")
    if isinstance(ram, bool) or not isinstance(ram, (int, float)) or ram <= 0:
        return {"ok": False, "reason": BAD_RAM if ram is not None else NO_RAM}
    gpu = facts.get("gpu") or []
    if not isinstance(gpu, list) or not all(isinstance(item, str) and item.strip() for item in gpu):
        return {"ok": False, "reason": BAD_GPU}

    body = {
        "bios": bios,
        "kernel": kernel,
        "cpu": cpu,
        "ram_gb": ram,
        "gpu": sorted(item.strip() for item in gpu),
    }
    canonical = json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    body["digest"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    body["ok"] = True
    body["reason"] = READY
    return body


def compare(reference, current):
    """What changed between two records, and whether it is the same machine."""
    if not isinstance(reference, dict) or not isinstance(current, dict):
        raise ValueError("two records are mappings")
    if not reference.get("ok") or not current.get("ok"):
        return {"ok": False, "reason": NOT_COMPARABLE, "changes": [], "verdict": None}

    changes = []
    for field in ("bios", "kernel"):
        if reference[field] != current[field]:
            changes.append({"field": field, "was": reference[field], "now": current[field]})
    same_machine = all(reference[field] == current[field] for field in IDENTITY)
    if not same_machine:
        verdict = DIFFERENT
    elif changes:
        verdict = DRIFTED
    else:
        verdict = SAME
    return {
        "ok": True,
        "reason": verdict,
        "verdict": verdict,
        "changes": changes,
        "same_machine": same_machine,
        "retest_needed": bool(changes) and same_machine,
        "same_digest": reference["digest"] == current["digest"],
    }


def line(result):
    """One line for the log."""
    if not isinstance(result, dict) or "ok" not in result:
        raise ValueError("a result has an outcome")
    if not result["ok"]:
        return "سجل العتاد: مرفوض — %s" % result["reason"]
    if "verdict" in result:
        if result["verdict"] == SAME:
            return "سجل العتاد: نفس الجهاز ونفس الإصدارات."
        if result["verdict"] == DIFFERENT:
            return "سجل العتاد: جهاز مختلف — المقارنة مش صالحة."
        fields = ", ".join(change["field"] for change in result["changes"])
        return "سجل العتاد: نفس الجهاز، اتغيّر %s — محتاج إعادة قياس." % fields
    return "سجل العتاد: %s، نواة %s، %s جيجا رام." % (
        result["bios"], result["kernel"], result["ram_gb"])
