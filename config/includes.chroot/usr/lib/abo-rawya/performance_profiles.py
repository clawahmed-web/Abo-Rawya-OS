"""A profile for the machine that is actually in front of the owner.

The system runs on very different machines: a laptop with one memory stick and
an entry graphics card, a desktop with plenty of both, a machine with no
graphics at all. One set of settings for all of them either wastes a good
machine or makes a small one crawl. This module reads the facts about the
machine and picks the profile, and says why — it changes no setting itself.

Four rules hold:

* The profile comes from the facts, not from the model name. Memory, the number
  of memory sticks, the graphics card and the disk are what decide.
* One stick of memory is its own fact. A machine running single-channel is
  slower than the same memory in two sticks, and the profile says so instead of
  pretending the total is all that matters.
* A fact that is missing is not guessed: the answer comes back as unknown, with
  what is missing named, and no profile is applied.
* This module writes nothing. It answers with the settings the caller applies.
"""
ECONOMY = "economy"
BALANCED = "balanced"
PERFORMANCE = "performance"
PROFILES = (ECONOMY, BALANCED, PERFORMANCE)

OK = "ok"
UNKNOWN = "unknown"
STATES = (OK, UNKNOWN)

BAD_FACTS = "ملف الأداء محتاج حقائق الجهاز."
BAD_RAM = "الذاكرة لازم تكون رقم صحيح بالجيجابايت."
BAD_STICKS = "عدد شرائح الذاكرة لازم يكون ١ أو ٢ أو أكتر."
BAD_GPU = "كرت الشاشة لازم يكون مذكور أو صريح إن مفيش."
BAD_DISK = "القرص لازم يكون ssd أو hdd."
MISSING = "محتاج حقائق ناقصة: {}."

SETTINGS = {
    ECONOMY: {
        "animations": False,
        "effects": "minimal",
        "vm_memory_gb": 2,
        "background_index": False,
        "browser_tabs": "few",
    },
    BALANCED: {
        "animations": True,
        "effects": "normal",
        "vm_memory_gb": 4,
        "background_index": True,
        "browser_tabs": "many",
    },
    PERFORMANCE: {
        "animations": True,
        "effects": "full",
        "vm_memory_gb": 8,
        "background_index": True,
        "browser_tabs": "many",
    },
}


def _whole(value, what):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(what)
    return value


def facts(machine):
    """The facts the choice is built on, checked once."""
    if not isinstance(machine, dict):
        raise ValueError(BAD_FACTS)
    ram = machine.get("ram_gb")
    sticks = machine.get("ram_sticks")
    gpu = machine.get("gpu")
    disk = machine.get("disk")
    clean = {}
    if ram is not None:
        clean["ram_gb"] = _whole(ram, BAD_RAM)
    if sticks is not None:
        clean["ram_sticks"] = _whole(sticks, BAD_STICKS)
    if gpu is not None:
        if not isinstance(gpu, str) or not gpu.strip():
            raise ValueError(BAD_GPU)
        clean["gpu"] = gpu.strip()
    if disk is not None:
        if disk not in ("ssd", "hdd"):
            raise ValueError(BAD_DISK)
        clean["disk"] = disk
    return clean


def choose(machine):
    """The profile for this machine, or what is missing to pick one."""
    clean = facts(machine)
    missing = [name for name in ("ram_gb", "ram_sticks", "gpu", "disk") if name not in clean]
    if missing:
        return {"state": UNKNOWN, "profile": None, "missing": missing,
                "settings": {}, "reasons": [],
                "line": MISSING.format("، ".join(missing))}

    profile = _pick(clean)
    reasons = []
    if profile == ECONOMY:
        if clean["ram_gb"] <= 8:
            reasons.append("الذاكرة ٨ جيجا أو أقل، فالإعداد الاقتصادي هو اللي ينفع.")
        if clean["gpu"].lower() == "none":
            reasons.append("مفيش كرت شاشة، فالإعداد الاقتصادي هو اللي ينفع.")
        if clean["disk"] == "hdd":
            reasons.append("القرص ميكانيكي، فالإعداد الاقتصادي هو اللي ينفع.")
    elif profile == PERFORMANCE:
        reasons.append("الذاكرة ١٦ جيجا أو أكتر على شريحتين وفيه كرت شاشة، فالإعداد الكامل ينفع.")
    else:
        reasons.append("الجهاز وسط، فالإعداد المتوازن هو الأنسب.")

    if clean["ram_sticks"] == 1 and clean["ram_gb"] >= 16:
        reasons.append("الذاكرة شريحة واحدة، فالقناة المفردة أبطأ من نفس الحجم على شريحتين.")
    if clean["gpu"].lower() == "none":
        reasons.append("مفيش كرت شاشة، فالمؤثرات بتقل.")
    if clean["disk"] == "hdd":
        reasons.append("القرص ميكانيكي، فالخلفية بتقل عشان القرص يفضل مستجيب.")

    return {"state": OK, "profile": profile, "missing": [], "reasons": reasons,
            "settings": dict(SETTINGS[profile]),
            "line": describe(profile, clean)}


def _pick(clean):
    if clean["ram_gb"] <= 8 or clean["gpu"].lower() == "none" or clean["disk"] == "hdd":
        return ECONOMY
    if clean["ram_gb"] >= 16 and clean["ram_sticks"] >= 2:
        return PERFORMANCE
    return BALANCED


def describe(profile, clean):
    """One Arabic line for the panel."""
    if profile not in PROFILES:
        raise ValueError("الملف مش معروف.")
    if profile == ECONOMY:
        line = "الإعداد الاقتصادي: مؤثرات أقل وذاكرة أقل للـVM."
    elif profile == PERFORMANCE:
        line = "الإعداد الكامل: مؤثرات كاملة و٨ جيجا للـVM."
    else:
        line = "الإعداد المتوازن: مؤثرات عادية و٤ جيجا للـVM."
    if clean.get("ram_sticks") == 1:
        line += " الذاكرة شريحة واحدة، فالرفع لشريحتين هيفرق."
    return line
