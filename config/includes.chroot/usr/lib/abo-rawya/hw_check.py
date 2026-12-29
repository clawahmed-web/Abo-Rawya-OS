"""Does this machine run Abo Rawya OS? One question, one honest answer.

The same verdict the web page shows, but read from the machine itself instead of
guessed from a browser: the CPU flags, the memory, the graphics cards, the
chassis type, Secure Boot and the free space. Every reader takes its root from
`ROOT`, so a test can point it at a fake tree and nothing here has to touch a
real machine to be checked.

    python3 hw_check.py            # a short answer
    python3 hw_check.py --json     # the same facts as JSON
"""
import json
import os
import re
import shutil
import sys

ROOT = ""

MIN_RAM_GB = 4
COMFORT_RAM_GB = 8
MIN_VRAM_GB = 4
MIN_FREE_GB = 24

OK, CAVEAT, NO = "ok", "caveat", "no"

NOT_ENOUGH_RAM = "الرام أقل من ٤ جيجا — النظام مايشتغلش."
TIGHT_RAM = "الرام كفاية بالعافية — التصفح والـVM مع بعض هيوجعوا."
NO_VIRT = "المعالج مش معلن إنه بيدعم الافتراضية."
NO_VM_MEMORY = "مفيش رام كفاية لتشغيل نظام جوه نظام."
NO_GPU = "مفيش كارت جرافيك منفصل مقروء."
WEAK_GPU = "ذاكرة الكارت أقل من ٤ جيجا."
LAPTOP_PASSTHROUGH = "لابتوب: تمرير الكارت مش مضمون (Optimus/MUX)."
NO_SPARE_GPU = "مفيش كارت تاني يتدي للـVM."
NO_DISK = "المساحة الفاضية أقل من ٢٤ جيجا."
SECURE_BOOT = "Secure Boot شغال: الإقلاع محتاج توقيع معروف."
SINGLE_CHANNEL = "شريحة رام واحدة: عرض الحزمة النص، وأرقام الألعاب تبقى حد أدنى."
UNKNOWN_SPACE = "المساحة الفاضية مش مقروءة — اكتبها أو اقراها بنفسك."
READY = "تمام."

LABELS = {
    "boot": "الإقلاع والتشغيل",
    "install": "التثبيت",
    "vm": "نظام جوه نظام",
    "games": "ألعاب",
    "passthrough": "تمرير كارت الشاشة",
}
MARKS = {OK: "ينفع", CAVEAT: "ينفع بتحفظ", NO: "ماينفعش"}
LAPTOP_CHASSIS = {"8", "9", "10", "14"}


def _path(*parts):
    return os.path.join(ROOT, *parts) if ROOT else os.path.join("/", *parts)


def _read(path, default=""):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return default


def cpu_facts():
    """The model, the thread count, and whether the flags name a hypervisor."""
    text = _read(_path("proc/cpuinfo"))
    model = ""
    match = re.search(r"^model name\s*:\s*(.+)$", text, re.M)
    if match:
        model = match.group(1).strip()
    flags = ""
    match = re.search(r"^flags\s*:\s*(.+)$", text, re.M)
    if match:
        flags = match.group(1)
    threads = text.count("processor\t:") or (os.cpu_count() or 0)
    words = flags.split()
    return {
        "model": model,
        "threads": threads,
        "virtualization": "vmx" in words or "svm" in words,
    }


def ram_facts():
    """Total memory, and how many sticks the machine reports."""
    text = _read(_path("proc/meminfo"))
    total_kb = 0
    match = re.search(r"^MemTotal:\s*(\d+)\s*kB", text, re.M)
    if match:
        total_kb = int(match.group(1))
    sticks = 0
    edac = _path("sys/devices/system/edac/mc")
    if os.path.isdir(edac):
        for slot in sorted(os.listdir(edac)):
            if _read(os.path.join(edac, slot, "dimm_label")).strip():
                sticks += 1
    return {"total_gb": round(total_kb / 1024 / 1024, 1), "sticks": sticks}


def gpu_facts():
    """Every card the kernel lists, with the memory it reports as its own."""
    cards = []
    base = _path("sys/class/drm")
    if not os.path.isdir(base):
        return cards
    for entry in sorted(os.listdir(base)):
        if not re.match(r"^card\d+$", entry):
            continue
        device = os.path.join(base, entry, "device")
        name = _read(os.path.join(device, "product_name")).strip()
        if not name:
            vendor = _read(os.path.join(device, "vendor")).strip()
            name = ("GPU " + vendor).strip() if vendor else "GPU " + entry
        vram = 0
        memory = _read(os.path.join(device, "mem_info_vram_total")).strip()
        if memory.isdigit():
            vram = round(int(memory) / 1024 ** 3, 1)
        cards.append({"name": name, "vram_gb": vram, "integrated": vram == 0})
    return cards


def laptop_facts():
    """A laptop chassis is the one thing that rules passthrough out by itself."""
    return _read(_path("sys/class/dmi/id/chassis_type")).strip() in LAPTOP_CHASSIS


def secure_boot():
    """Secure Boot on, as the firmware variable says."""
    text = _read(_path("sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c"))
    return text.endswith("\x01")


def free_space(path=None):
    """Free gigabytes on the filesystem the caller names."""
    target = path or _path("")
    try:
        usage = shutil.disk_usage(target)
    except OSError:
        return 0
    return round(usage.free / 1024 ** 3, 1)


def machine_facts(space_path=None):
    """Everything the verdict needs, gathered once."""
    return {
        "cpu": cpu_facts(),
        "ram": ram_facts(),
        "gpu": gpu_facts(),
        "laptop": laptop_facts(),
        "free_gb": free_space(space_path),
        "secure_boot": secure_boot(),
    }


def classify(machine):
    """A verdict per purpose, each with the reason it got that verdict."""
    if not isinstance(machine, dict):
        raise ValueError("a machine is a mapping")
    ram = float(machine.get("ram", {}).get("total_gb") or 0)
    all_cards = list(machine.get("gpu", []))
    cards = [card for card in all_cards if card.get("vram_gb", 0) > 0]
    best = max((card["vram_gb"] for card in cards), default=0)
    notes = []

    boot = {"level": OK, "reason": READY}
    if ram < MIN_RAM_GB:
        boot = {"level": NO, "reason": NOT_ENOUGH_RAM}
    elif ram < COMFORT_RAM_GB:
        boot = {"level": CAVEAT, "reason": TIGHT_RAM}
    if machine.get("secure_boot"):
        notes.append(SECURE_BOOT)

    virtual = {"level": OK, "reason": READY}
    if not machine.get("cpu", {}).get("virtualization"):
        virtual = {"level": NO, "reason": NO_VIRT}
    elif ram < COMFORT_RAM_GB:
        virtual = {"level": CAVEAT, "reason": NO_VM_MEMORY}

    games = {"level": OK, "reason": READY}
    if not cards:
        games = {"level": NO, "reason": NO_GPU}
    elif best < MIN_VRAM_GB:
        games = {"level": CAVEAT, "reason": WEAK_GPU}

    passthrough = {"level": OK, "reason": READY}
    # Passthrough needs a second card, and an integrated card reports no memory of
    # its own, so the split looks at every card rather than only the measured ones.
    discrete = [card for card in all_cards if not card.get("integrated")]
    integrated = [card for card in all_cards if card.get("integrated")]
    if machine.get("laptop"):
        passthrough = {"level": NO, "reason": LAPTOP_PASSTHROUGH}
    elif not discrete or not integrated:
        passthrough = {"level": NO, "reason": NO_SPARE_GPU}

    install = {"level": OK, "reason": READY}
    free = float(machine.get("free_gb") or 0)
    if 0 < free < MIN_FREE_GB:
        install = {"level": NO, "reason": NO_DISK}
    elif free == 0:
        notes.append(UNKNOWN_SPACE)

    if int(machine.get("ram", {}).get("sticks") or 0) == 1 and ram >= MIN_RAM_GB:
        notes.append(SINGLE_CHANNEL)

    return {
        "boot": boot,
        "vm": virtual,
        "games": games,
        "passthrough": passthrough,
        "install": install,
        "notes": notes,
        "ok": boot["level"] != NO and install["level"] != NO,
    }


def summary(verdict):
    """One line: what the machine can do, and the notes it carries."""
    if not isinstance(verdict, dict) or "notes" not in verdict:
        raise ValueError("a verdict is a classification result")
    if verdict["ok"]:
        return "الخلاصة: الجهاز ينفع يشغّل أبو راوي أو إس، و%d ملاحظة." % len(verdict["notes"])
    blocked = [LABELS[key] for key in ("boot", "install") if verdict[key]["level"] == NO]
    return "الخلاصة: ماينفعش على الجهاز ده زي ما هو — %s." % "، ".join(blocked)


def report(machine, verdict=None):
    """The whole answer as text, one purpose per line."""
    verdict = verdict or classify(machine)
    lines = ["الجهاز: %s، %d خيط، %.1f جيجا رام، %.1f جيجا فاضية%s" % (
        machine.get("cpu", {}).get("model") or "معالج غير معروف",
        int(machine.get("cpu", {}).get("threads") or 0),
        float(machine.get("ram", {}).get("total_gb") or 0),
        float(machine.get("free_gb") or 0),
        "، لابتوب" if machine.get("laptop") else "")]
    for key in ("boot", "install", "vm", "games", "passthrough"):
        part = verdict[key]
        lines.append("  %s: %s — %s" % (LABELS[key], MARKS[part["level"]], part["reason"]))
    for note in verdict["notes"]:
        lines.append("  ملاحظة: " + note)
    lines.append(summary(verdict))
    return "\n".join(lines)


def main(argv):
    machine = machine_facts()
    verdict = classify(machine)
    if "--json" in argv:
        print(json.dumps({"machine": machine, "verdict": verdict}, ensure_ascii=False, indent=2))
    else:
        print(report(machine, verdict))
    return 0 if verdict["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
