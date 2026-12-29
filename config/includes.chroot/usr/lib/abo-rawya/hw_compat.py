"""What this machine can and cannot do, said out loud before anybody tries.

The classification is honest about the difference between "works", "works with a
caveat" and "does not work here". A machine that cannot do something is told so
with a reason, instead of being discovered the hard way.
"""

OK = "ok"
CAVEAT = "caveat"
NO = "no"

MIN_RAM_GB = 4
COMFORT_RAM_GB = 8
MIN_VRAM_GB = 4
MIN_FREE_GB = 24

NOT_ENOUGH_RAM = "الرام أقل من الحد اللي النظام بيشتغل بيه."
TIGHT_RAM = "الرام كفاية بالعافية — التصفح والـVM مع بعض هيوجعوا."
SINGLE_CHANNEL = "شريحة رام واحدة: عرض الحزمة النص، والأرقام في الألعاب تبقى حد أدنى."
NO_VIRT = "المعالج مش معلن إنه بيدعم الافتراضية."
NO_VM_MEMORY = "مفيش رام كفاية لتشغيل نظام جوه نظام."
NO_GPU = "مفيش كارت جرافيك مقروء."
WEAK_GPU = "الكارت أضعف من إنه يشيل ألعاب بقياس معتبر."
LAPTOP_PASSTHROUGH = "لابتوب: الـpassthrough مش مضمون (Optimus/MUX/ACPI) — مرفوض."
NO_SPARE_GPU = "مفيش كارت تاني يتدي للـVM — الـhost هيبقى من غير شاشة."
NO_DISK = "المساحة الفاضية أقل من اللي التثبيت محتاجه."
SECURE_BOOT = "Secure Boot شغال: الإقلاع محتاج توقيع معروف."
READY = "الجهاز ينفع للأغراض المعلّمة."


def _number(value, field, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("a %s is a number" % field)
    if value < minimum:
        raise ValueError("a %s is not negative" % field)
    return value


def _machine(device):
    if not isinstance(device, dict):
        raise ValueError("a machine is a mapping")
    cpu = device.get("cpu") or {}
    ram = device.get("ram") or {}
    gpus = device.get("gpu") or []
    if not isinstance(cpu, dict) or not isinstance(ram, dict):
        raise ValueError("cpu and ram are mappings")
    if not isinstance(gpus, list):
        raise ValueError("gpu is a list")
    cleaned_gpus = []
    for card in gpus:
        if not isinstance(card, dict):
            raise ValueError("a card is a mapping")
        cleaned_gpus.append({
            "name": str(card.get("name") or "").strip(),
            "vram_gb": _number(card.get("vram_gb", 0), "vram_gb"),
            "integrated": bool(card.get("integrated")),
        })
    return {
        "laptop": bool(device.get("laptop")),
        "cpu": {
            "model": str(cpu.get("model") or "").strip(),
            "threads": int(_number(cpu.get("threads", 0), "threads")),
            "virtualization": bool(cpu.get("virtualization")),
        },
        "ram": {
            "total_gb": _number(ram.get("total_gb", 0), "total_gb"),
            "sticks": int(_number(ram.get("sticks", 0), "sticks")),
        },
        "gpu": cleaned_gpus,
        "free_gb": _number(device.get("free_gb", 0), "free_gb"),
        "secure_boot": bool(device.get("secure_boot")),
    }


def classify(device):
    """A verdict per area, each with the reason it got that verdict."""
    machine = _machine(device)
    ram = machine["ram"]["total_gb"]
    cards = [card for card in machine["gpu"] if card["vram_gb"] > 0]
    best = max((card["vram_gb"] for card in cards), default=0)
    notes = []

    boot = {"level": OK, "reason": READY}
    if ram < MIN_RAM_GB:
        boot = {"level": NO, "reason": NOT_ENOUGH_RAM}
    elif ram < COMFORT_RAM_GB:
        boot = {"level": CAVEAT, "reason": TIGHT_RAM}
    if machine["secure_boot"]:
        notes.append(SECURE_BOOT)

    virtual = {"level": OK, "reason": READY}
    if not machine["cpu"]["virtualization"]:
        virtual = {"level": NO, "reason": NO_VIRT}
    elif ram < COMFORT_RAM_GB:
        virtual = {"level": CAVEAT, "reason": NO_VM_MEMORY}

    games = {"level": OK, "reason": READY}
    if not cards:
        games = {"level": NO, "reason": NO_GPU}
    elif best < MIN_VRAM_GB:
        games = {"level": CAVEAT, "reason": WEAK_GPU}

    passthrough = {"level": OK, "reason": READY}
    discrete = [card for card in cards if not card["integrated"]]
    integrated = [card for card in cards if card["integrated"]]
    if machine["laptop"]:
        passthrough = {"level": NO, "reason": LAPTOP_PASSTHROUGH}
    elif not discrete or not integrated:
        passthrough = {"level": NO, "reason": NO_SPARE_GPU}

    install = {"level": OK, "reason": READY}
    if machine["free_gb"] < MIN_FREE_GB:
        install = {"level": NO, "reason": NO_DISK}

    if machine["ram"]["sticks"] == 1 and ram >= MIN_RAM_GB:
        notes.append(SINGLE_CHANNEL)

    return {
        "boot": boot,
        "vm": virtual,
        "games": games,
        "passthrough": passthrough,
        "install": install,
        "notes": notes,
        "ok": all(part["level"] != NO for part in (boot, install)),
    }


def line(verdict):
    """One line for the log."""
    if not isinstance(verdict, dict) or "notes" not in verdict:
        raise ValueError("a verdict is a classification result")
    blocked = [name for name in ("boot", "install", "vm", "games", "passthrough")
               if verdict[name]["level"] == NO]
    if not blocked:
        return "توافق: مفيش مانع، %d ملاحظة." % len(verdict["notes"])
    return "توافق: ممنوع في %s، %d ملاحظة." % ("، ".join(blocked), len(verdict["notes"]))
