"""Where an install would go, and what it would cost the disk already there.

Nothing here touches a disk. It reads what the disks say, then either returns a
plan the owner can look at before anything happens, or refuses with a reason.
The caller does the reading and the writing; this module only decides.
"""

MIN_FREE_BYTES = 24 * 1024 ** 3

NO_DISKS = "مفيش قرص مقروء، فمفيش خطة تثبيت."
BITLOCKER = "القرص مشفّر بـBitLocker — مفيش تصغير من غير مفتاح الاسترداد."
NOT_ENOUGH = "المساحة الفاضية أقل من اللي التثبيت محتاجه."
NEEDS_CHOICE = "القرص ده هو اللي ويندوز بيقلع منه — التصغير محتاج اختيار صريح من المالك."
READY = "الخطة جاهزة للعرض على المالك قبل أي كتابة."


def _size(value):
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError("a size is a whole number of bytes")
    return value


def _disk(row):
    if not isinstance(row, dict):
        raise ValueError("a disk is a mapping")
    device = row.get("device")
    if not isinstance(device, str) or not device.strip():
        raise ValueError("a disk has a device")
    partitions = row.get("partitions") or []
    if not isinstance(partitions, list):
        raise ValueError("partitions are a list")
    cleaned = []
    for part in partitions:
        if not isinstance(part, dict):
            raise ValueError("a partition is a mapping")
        name = part.get("device")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("a partition has a device")
        cleaned.append({
            "device": name.strip(),
            "mount": (part.get("mount") or "").strip(),
            "fs": (part.get("fs") or "").strip().lower(),
            "size_bytes": _size(part.get("size_bytes") or 0),
            "free_bytes": _size(part.get("free_bytes") or 0),
        })
    return {
        "device": device.strip(),
        "size_bytes": _size(row.get("size_bytes") or 0),
        "removable": bool(row.get("removable")),
        "boots_windows": bool(row.get("boots_windows")),
        "partitions": cleaned,
    }


def _room(disk):
    """The most room this disk could give up without moving anything else."""
    return max([p["free_bytes"] for p in disk["partitions"]] or [0])


def _room_partition(disk):
    best = None
    for part in disk["partitions"]:
        if best is None or part["free_bytes"] > best["free_bytes"]:
            best = part
    return best


def plan(disks, context=None, needed_bytes=MIN_FREE_BYTES, owner_acknowledged=False):
    """Return a plan, or the reason there isn't one."""
    if not isinstance(disks, list):
        raise ValueError("disks is a list")
    needed = _size(needed_bytes)
    cleaned = [_disk(row) for row in disks]
    context = context or {}
    if not isinstance(context, dict):
        raise ValueError("context is a mapping")

    record = {
        "ok": False,
        "reason": NO_DISKS,
        "target": None,
        "action": None,
        "needed_bytes": needed,
        "free_bytes": 0,
        "steps": [],
        "warnings": [],
        "risks": [],
    }
    if not cleaned:
        return record

    if context.get("bitlocker"):
        record["reason"] = BITLOCKER
        record["risks"].append("التصغير وويندوز مقفول ممكن يخلّي القرص ما يتقريش.")
        return record

    ranked = sorted(cleaned, key=lambda d: (_room(d), d["size_bytes"]), reverse=True)
    target = ranked[0]
    room = _room(target)
    record["target"] = target["device"]
    record["free_bytes"] = room

    if target["boots_windows"] and not owner_acknowledged:
        record["reason"] = NEEDS_CHOICE
        record["risks"].append("القرص اللي ويندوز بيقلع منه — أي تصغير فيه بيغيّر ترتيب الإقلاع.")
        return record

    if room < needed:
        record["reason"] = NOT_ENOUGH
        record["warnings"].append(
            "محتاج %d جيجا والموجود %d جيجا." % (needed // 1024 ** 3, room // 1024 ** 3)
        )
        return record

    host = _room_partition(target)
    record["ok"] = True
    record["reason"] = READY
    record["action"] = "shrink"
    record["steps"] = [
        "تصغير %s بمقدار %d جيجا" % (host["device"], needed // 1024 ** 3),
        "إنشاء قسم جديد في المساحة اللي فضلت على %s" % target["device"],
        "تركيب النظام الجديد على القسم الجديد",
        "تسجيل الخطة والنتيجة بعد التثبيت",
    ]
    if target["removable"]:
        record["warnings"].append("القرص ده قابل للفصل — لو اتفصل في النص التثبيت بيسيب أثر ناقص.")
    if context.get("efi") and not any(p["fs"] in ("vfat", "fat32") for p in target["partitions"]):
        record["warnings"].append("مفيش قسم EFI على القرص ده، والإقلاع UEFI.")
    if context.get("secure_boot"):
        record["warnings"].append("Secure Boot شغال — التوقيع لازم يبقى معروف قبل الإقلاع.")
    record["risks"].append("التصغير بيحصل على قرص شغال عليه ويندوز؛ النسخة الاحتياطية قبلها مش رفاهية.")
    return record


def line(record):
    """One line for the log."""
    if not isinstance(record, dict) or "ok" not in record:
        raise ValueError("a record is a plan result")
    if not record["ok"]:
        return "تثبيت: مفيش خطة — %s" % record["reason"]
    return "تثبيت: خطة على %s، تصغير %d جيجا، %d تحذير." % (
        record["target"],
        record["needed_bytes"] // 1024 ** 3,
        len(record["warnings"]),
    )
