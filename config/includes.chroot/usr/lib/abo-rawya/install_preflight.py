"""The four checks before an install, answered as one verdict.

The owner's rule is that power, space, backup and firmware are checked before
anything is installed. Each half already has its own reader; what was missing is
the place that puts them together and says, in one answer, whether the install
may start, should be looked at first, or must not start at all.

Four rules hold:

* Blocked is for a real hazard only: running on a battery under 40%, or less
  free space than the install needs.
* Attention is for what the owner should see before starting: on battery at all,
  no verified backup, an old backup, Secure Boot on, a firmware mode that is not
  UEFI, or a fact that could not be read.
* A fact that is missing is named, and it never counts as a pass.
* This module reads nothing and changes nothing. It is handed the facts.
"""
BLOCKED = "blocked"
ATTENTION = "attention"
READY = "ready"
VERDICTS = (BLOCKED, ATTENTION, READY)

LOW_BATTERY = 40
OLD_BACKUP_DAYS = 30

BAD_FACTS = "الفحص محتاج حقائق التثبيت."
BAD_POWER = "حالة الطاقة لازم تكون mapping."
BAD_STORAGE = "حالة المساحة لازم تكون mapping."
BAD_BACKUP = "حالة النسخة الاحتياطية لازم تكون mapping."
BAD_FIRMWARE = "حالة الـfirmware لازم تكون mapping."
BAD_BYTES = "المساحة لازم تكون رقم بايت صحيح."

BATTERY_LOW = "الجهاز على البطارية وتحت ٤٠٪، والتثبيت ممكن يقطع في النص."
NO_SPACE = "المساحة الحرة أقل من اللي التثبيت محتاجه."
ON_BATTERY = "الجهاز على البطارية؛ الأفضل توصيل الكهرباء الأول."
NO_BACKUP = "مفيش نسخة احتياطية متحققة."
OLD_BACKUP = "آخر نسخة احتياطية متحققة قديمة."
SECURE_BOOT = "Secure Boot شغال، وممكن يمنع الإقلاع بعد التثبيت."
NOT_UEFI = "الجهاز مش على UEFI."
UNKNOWN = "محتاج حقائق ناقصة: {}."
POWER_UNKNOWN = "الطاقة مش معروفة."

CHECKS = ("power", "storage", "backup", "firmware")


def _mapping(value, what):
    if not isinstance(value, dict):
        raise ValueError(what)
    return value


def _bytes(value, what):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(what)
    return value


def _percent(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0 or value > 100:
        raise ValueError("نسبة البطارية لازم تكون بين ٠ و١٠٠.")
    return value


def facts(state):
    """The four halves, checked once."""
    whole = _mapping(state, BAD_FACTS)
    clean = {}
    if "power" in whole:
        power = _mapping(whole["power"], BAD_POWER)
        clean["power"] = {"source": power.get("source") or "unreported",
                          "battery_percent": _percent(power.get("battery_percent"))}
    if "storage" in whole:
        storage = _mapping(whole["storage"], BAD_STORAGE)
        clean["storage"] = {"free_bytes": _bytes(storage.get("free_bytes"), BAD_BYTES),
                            "required_bytes": _bytes(storage.get("required_bytes"), BAD_BYTES)}
    if "backup" in whole:
        backup = _mapping(whole["backup"], BAD_BACKUP)
        age = backup.get("age_days")
        if age is not None and (isinstance(age, bool) or not isinstance(age, int) or age < 0):
            raise ValueError("عمر النسخة الاحتياطية لازم يكون عدد أيام.")
        clean["backup"] = {"verified": bool(backup.get("verified")), "age_days": age}
    if "firmware" in whole:
        firmware = _mapping(whole["firmware"], BAD_FIRMWARE)
        clean["firmware"] = {"mode": firmware.get("mode") or "unknown",
                             "secure_boot": bool(firmware.get("secure_boot"))}
    return clean


def check(state):
    """One verdict for the four checks, with what blocks it or needs a look."""
    clean = facts(state)
    missing = [name for name in CHECKS if name not in clean]
    blocking = []
    attention = []

    power = clean.get("power")
    if power:
        source = power["source"]
        percent = power["battery_percent"]
        if source == "battery":
            if percent is not None and percent < LOW_BATTERY:
                blocking.append(BATTERY_LOW)
            else:
                attention.append(ON_BATTERY)
        elif source == "unreported":
            attention.append(POWER_UNKNOWN)

    storage = clean.get("storage")
    if storage:
        if storage["free_bytes"] < storage["required_bytes"]:
            blocking.append(NO_SPACE)

    backup = clean.get("backup")
    if backup:
        if not backup["verified"]:
            attention.append(NO_BACKUP)
        elif backup["age_days"] is not None and backup["age_days"] > OLD_BACKUP_DAYS:
            attention.append(OLD_BACKUP)

    firmware = clean.get("firmware")
    if firmware:
        if firmware["secure_boot"]:
            attention.append(SECURE_BOOT)
        if firmware["mode"] != "uefi":
            attention.append(NOT_UEFI)

    if missing:
        attention.append(UNKNOWN.format("، ".join(missing)))

    verdict = BLOCKED if blocking else (ATTENTION if attention else READY)
    return {"verdict": verdict, "blocking": blocking, "attention": attention,
            "missing": missing, "can_start": verdict != BLOCKED,
            "line": describe(verdict, blocking, attention)}


def describe(verdict, blocking, attention):
    """One Arabic line for the panel."""
    if verdict not in VERDICTS:
        raise ValueError("الحكم مش معروف.")
    if verdict == READY:
        return "الفحص عدّى: التثبيت ممكن يبدأ."
    if verdict == BLOCKED:
        return "التثبيت مش هيبدأ: " + " ".join(blocking)
    return "قبل التثبيت: " + " ".join(attention)
