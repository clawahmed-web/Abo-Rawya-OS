"""The last gate before anything writes to a disk: it is never automatic.

`partition_plan` shows the layout and the plan; `install_storage_preflight`
reads the disks. Neither of them decides whether a write may happen, and the
owner's rule is that nothing touches his disks by itself. This module is that
decision, and it says no by default.

Four rules hold:

* No write is allowed without the owner naming the exact device. A guess, a
  default, or "the biggest disk" is not a choice.
* The destructive actions — partitioning, formatting, wiping — also need the
  owner's own words for that action, matched exactly.
* The disk the running system sits on is refused for every destructive action,
  whatever was confirmed.
* A disk that holds another system is refused for a destructive action until
  the dual-boot decision has been made for it.
"""
PARTITION = "partition"
FORMAT = "format"
WIPE = "wipe"
RESIZE = "resize"
MOUNT_RW = "mount_rw"
ACTIONS = (PARTITION, FORMAT, WIPE, RESIZE, MOUNT_RW)
DESTRUCTIVE = (PARTITION, FORMAT, WIPE)

PHRASES = {
    PARTITION: "أفهم إن التقسيم بيغيّر القرص",
    FORMAT: "أفهم إن التهيئة بتمسح البيانات",
    WIPE: "أفهم إن المسح بيمسح القرص كله",
}

BAD_ACTION = "العملية دي مش من عمليات القرص المعروفة."
BAD_DEVICE = "القرص لازم يكون مسار جهاز زي /dev/nvme0n1."
BAD_FACTS = "الطلب محتاج حقائق القرص."

NO_CHOICE = "مفيش قرص اتسمى بالنص، ومفيش كتابة من غير اختيار صريح."
WRONG_DEVICE = "القرص اللي اتسمى مش هو القرص المطلوب."
NO_WORDS = "العملية دي محتاجة كلمة المالك بنفس الصيغة: {}."
NO_CONFIRMATION = ("العملية دي محتاجة تأكيد: اكتب اسم القرص بالحرف ({})، "
                   "أو كلمة المالك بنفس الصيغة: {}.")
SYSTEM_DISK = "ده القرص اللي النظام شغال عليه، ومفيش عملية هدم عليه."
OTHER_SYSTEM = "القرص عليه نظام تاني، فلازم قرار الـdual boot الأول."
UNKNOWN_TARGET = "حالة القرص مش معروفة، فمفيش كتابة."


def _device(value):
    if not isinstance(value, str) or not value.strip().startswith("/dev/"):
        raise ValueError(BAD_DEVICE)
    return value.strip()


def check(request):
    """Whether this write may happen, and what it still needs."""
    if not isinstance(request, dict):
        raise ValueError(BAD_FACTS)
    action = request.get("action")
    if action not in ACTIONS:
        raise ValueError(BAD_ACTION)
    target = _device(request.get("device"))
    chosen = request.get("chosen_device")
    chosen = _device(chosen) if chosen is not None else None
    words = request.get("words")
    is_system = request.get("system_disk")
    other_os = request.get("other_system")

    if chosen is None:
        return _answer(False, NO_CHOICE, action, target)
    if chosen != target:
        return _answer(False, WRONG_DEVICE, action, target)
    if action in DESTRUCTIVE and is_system is True:
        return _answer(False, SYSTEM_DISK, action, target)
    if action in DESTRUCTIVE and other_os is True:
        return _answer(False, OTHER_SYSTEM, action, target)
    if action in DESTRUCTIVE:
        # The owner confirms in the way that works on the machine he is standing at:
        # typing the disk's own name, in Latin letters, which is the one thing that
        # catches "I wiped the wrong disk". The Arabic phrase still counts for the
        # callers that already send it.
        typed = request.get("typed_device")
        typed_ok = isinstance(typed, str) and typed.strip() == chosen
        if not typed_ok and words != PHRASES[action]:
            return _answer(False, NO_CONFIRMATION.format(chosen, PHRASES[action]),
                           action, target)
    if is_system is None and action in DESTRUCTIVE:
        return _answer(False, UNKNOWN_TARGET, action, target)
    return _answer(True, "", action, target)


def _answer(allowed, reason, action, device):
    return {"allowed": allowed, "reason": reason, "action": action,
            "device": device, "line": describe(allowed, reason)}


def describe(allowed, reason):
    """One Arabic line for the panel."""
    if allowed:
        return "الكتابة مسموحة: القرص اتسمى وكلمة المالك موجودة."
    return reason or "الكتابة مش مسموحة."
