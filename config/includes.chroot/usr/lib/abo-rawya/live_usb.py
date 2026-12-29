"""A live stick that keeps what you changed, and never the wrong disk.

The plan is written down before anything is written to a device: which device,
how big the two areas are, what label the persistent one carries, and the exact
commands in order. A device that is not removable, is mounted, or cannot hold
the image and a usable persistent area is refused rather than prepared.
"""
import posixpath
import re

NO_ISO = "مسار الـISO ناقص."
BAD_ISO = "مسار الـISO لازم يكون ملف .iso مطلق."
NO_DEVICE = "مسارة الفلاشة ناقص."
BAD_DEVICE = "الجهاز لازم يكون مسار جهاز بلوك، مثال /dev/sdb."
NOT_REMOVABLE = "الجهاز مش قابل للفك — مش هيكتب على قرص داخلي."
MOUNTED = "الجهاز متوصّل بمكان تاني — يتفك الأول."
NO_SIZE = "حجم الفلاشة مطلوب."
BAD_SIZE = "حجم الفلاشة لازم يبقى رقم موجب."
TOO_SMALL = "الفلاشة أصغر من الـISO + مساحة مستمرة صالحة."
NO_ISO_SIZE = "حجم الـISO مطلوب."
BAD_PERSIST = "حجم المساحة المستمرة لازم يبقى ١ جيجا على الأقل."
BAD_LABEL = "اسم المساحة المستمرة بحروف وأرقام وشرطات بس، ١٦ حرف كحد أقصى."
BAD_FS = "نظام الملفات لازم ext4 أو ext3."
READY = "خطة الفلاشة جاهزة."
MIN_PERSIST_MIB = 1024
RESERVED_MIB = 8
LABEL = re.compile(r"^[A-Za-z0-9-]{1,16}$")
FILESYSTEMS = ("ext4", "ext3")
MIB = 1024 * 1024


def _iso(value):
    if not isinstance(value, str) or not value.strip():
        return None, NO_ISO
    path = value.strip()
    if not path.startswith("/") or ".." in path.split("/") or not path.lower().endswith(".iso"):
        return None, BAD_ISO
    return posixpath.normpath(path), None


def _device(value):
    if not isinstance(value, str) or not value.strip():
        return None, NO_DEVICE
    path = value.strip()
    if not re.match(r"^/dev/[A-Za-z0-9]+$", path) or path in ("/dev/null", "/dev/zero"):
        return None, BAD_DEVICE
    return path, None


def _mib(value, problem):
    if value is None:
        return None, problem
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        return None, problem
    return int(value), None


def plan(request):
    """The stick, or the reason it will not be written."""
    if not isinstance(request, dict):
        raise ValueError("a plan is a mapping")
    iso, problem = _iso(request.get("iso"))
    if problem:
        return {"ok": False, "reason": problem}
    device, problem = _device(request.get("device"))
    if problem:
        return {"ok": False, "reason": problem}
    if request.get("removable") is not True:
        return {"ok": False, "reason": NOT_REMOVABLE}
    if request.get("mounted"):
        return {"ok": False, "reason": MOUNTED}

    size, problem = _mib(request.get("size_mib"), NO_SIZE)
    if problem:
        return {"ok": False, "reason": problem}
    iso_size, problem = _mib(request.get("iso_mib"), NO_ISO_SIZE)
    if problem:
        return {"ok": False, "reason": problem}

    filesystem = (request.get("filesystem") or "ext4").strip().lower()
    if filesystem not in FILESYSTEMS:
        return {"ok": False, "reason": BAD_FS}
    label = (request.get("label") or "persistence").strip()
    if not LABEL.match(label):
        return {"ok": False, "reason": BAD_LABEL}

    free = size - iso_size - RESERVED_MIB
    if free < MIN_PERSIST_MIB:
        return {"ok": False, "reason": TOO_SMALL}
    wanted = request.get("persist_mib")
    persist = free if wanted is None else wanted
    if isinstance(persist, bool) or not isinstance(persist, (int, float)) or persist < MIN_PERSIST_MIB:
        return {"ok": False, "reason": BAD_PERSIST}
    if persist > free:
        return {"ok": False, "reason": TOO_SMALL}

    return {
        "ok": True,
        "reason": READY,
        "iso": iso,
        "device": device,
        "iso_mib": iso_size,
        "size_mib": size,
        "persist_mib": int(persist),
        "filesystem": filesystem,
        "label": label,
    }


def steps(result):
    """The commands in order, as data. Nothing runs here."""
    if not isinstance(result, dict) or "ok" not in result:
        raise ValueError("a plan has an outcome")
    if not result["ok"]:
        return []
    device = result["device"]
    start = result["iso_mib"] + RESERVED_MIB
    end = start + result["persist_mib"]
    return [
        ["dd", "if=" + result["iso"], "of=" + device, "bs=4M", "status=progress", "conv=fsync"],
        ["sync"],
        ["parted", "-s", device, "mkpart", "primary", "%dMiB" % start, "%dMiB" % end],
        ["mkfs." + result["filesystem"], "-L", result["label"], device + "3"],
        ["tune2fs", "-L", result["label"], device + "3"],
        ["mount", device + "3", "/mnt"],
        ["sh", "-c", "printf '/ union\\n' > /mnt/persistence.conf"],
        ["umount", "/mnt"],
    ]


def line(result):
    """One line for the log."""
    if not isinstance(result, dict) or "ok" not in result:
        raise ValueError("a plan has an outcome")
    if not result["ok"]:
        return "فلاشة مباشرة: مرفوضة — %s" % result["reason"]
    return "فلاشة مباشرة: %s، %d ميجا ISO، %d ميجا مستمرة، %s." % (
        result["device"], result["iso_mib"], result["persist_mib"], result["filesystem"])
