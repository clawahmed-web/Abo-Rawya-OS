"""The repairs the system is allowed to name, and what each one costs.

A repair is only offered here by name, with the exact parameters it needs, the
risk it carries, whether it can be undone, and whether it needs the owner's own
word for that action. Nothing in this module runs a repair, and nothing outside
this catalogue can be asked for: an unknown action is refused, not improvised.

Four rules hold:

* A repair is a named entry, never a free-text command. An id that is not in
  the catalogue is refused.
* Every entry says what it touches, what it needs, and what could go wrong.
* The two that can lose work or change settings need the owner's word for that
  exact action; the rest still wait for his approval before anything runs.
* A target outside what the entry allows is refused, so the catalogue cannot be
  stretched into a repair nobody named.
"""
LOW = "low"
MEDIUM = "medium"
HIGH = "high"
RISKS = (LOW, MEDIUM, HIGH)

LOW_AR = "منخفض"
MEDIUM_AR = "متوسط"
HIGH_AR = "عالي"
RISK_LABELS = {LOW: LOW_AR, MEDIUM: MEDIUM_AR, HIGH: HIGH_AR}

BAD_ACTION = "الفعل «{}» مش في كتالوج الإصلاح."
BAD_PARAMS = "الفعل «{}» محتاج معامل: {}."
BAD_TARGET = "الفعل «{}» مش مسموح على «{}»."
FORBIDDEN_TARGET = "المسار «{}» مش من ضمن اللي الفعل ده يلمسه."
NEEDS_OWNER = "الفعل «{}» محتاج كلمة المالك على الفعل نفسه قبل التنفيذ."

RESTART_SERVICE = "restart_service"
REPAIR_PACKAGE = "repair_package"
CLEAR_CACHE = "clear_cache"
FIX_SETTING = "fix_setting"
RESTORE_SNAPSHOT = "restore_snapshot"

_CATALOG = {
    RESTART_SERVICE: {
        "name": "إعادة خدمة",
        "params": ("unit",),
        "risk": LOW,
        "reversible": True,
        "needs_owner_word": False,
        "needs_snapshot": False,
        "touches": ("systemd",),
        "why": "بتوقف الوحدة وتشغّلها تاني؛ أي شغل جوه الخدمة بيتقطع لحظة.",
        "target_rule": "unit",
    },
    REPAIR_PACKAGE: {
        "name": "إصلاح حزمة",
        "params": ("package",),
        "risk": MEDIUM,
        "reversible": True,
        "needs_owner_word": False,
        "needs_snapshot": True,
        "touches": ("dpkg", "packages"),
        "why": "بتكمّل تثبيت ناقص أو تصلّح اعتمادية مكسورة؛ ممكن تنزّل حزم من الشبكة.",
        "target_rule": "package",
    },
    CLEAR_CACHE: {
        "name": "تفريغ كاش",
        "params": ("path",),
        "risk": MEDIUM,
        "reversible": False,
        "needs_owner_word": True,
        "needs_snapshot": False,
        "touches": ("cache",),
        "why": "بتحذف ملفات كاش؛ مش بيانات مستخدم، بس مش بترجع.",
        "target_rule": "cache_path",
    },
    FIX_SETTING: {
        "name": "تصحيح إعداد",
        "params": ("path", "key"),
        "risk": HIGH,
        "reversible": True,
        "needs_owner_word": True,
        "needs_snapshot": True,
        "touches": ("etc",),
        "why": "بتغيّر ملف إعداد؛ لازم نسخة قبله ولو غلط الخدمة ممكن ماتقومش.",
        "target_rule": "etc_path",
    },
    RESTORE_SNAPSHOT: {
        "name": "استرجاع لقطة",
        "params": ("snapshot_id",),
        "risk": HIGH,
        "reversible": False,
        "needs_owner_word": True,
        "needs_snapshot": False,
        "touches": ("system", "files"),
        "why": "بترجّع النظام لحالة قديمة؛ أي شغل بعد اللقطة يضيع.",
        "target_rule": "snapshot",
    },
}

CACHE_ROOTS = ("/var/cache/", "/var/tmp/", "/tmp/")
USER_ROOTS = ("/home/", "/root/", "/media/", "/mnt/")
ETC_ROOT = "/etc/"


def catalog():
    """Every allowed repair, as data, in a stable order."""
    return [dict(_CATALOG[key], id=key) for key in _CATALOG]


def get(action_id):
    """One entry, or a refusal."""
    if action_id not in _CATALOG:
        raise ValueError(BAD_ACTION.format(action_id))
    return dict(_CATALOG[action_id], id=action_id)


def is_allowed(action_id):
    """True only for an id the catalogue names."""
    return action_id in _CATALOG


def risk_of(action_id):
    """The risk label of a named repair."""
    return get(action_id)["risk"]


def needs_owner_word(action_id):
    """True when the owner must name this action himself."""
    return bool(get(action_id)["needs_owner_word"])


def needs_snapshot(action_id):
    """True when a verified snapshot must exist first."""
    return bool(get(action_id)["needs_snapshot"])


def _target_problem(action_id, params):
    rule = _CATALOG[action_id]["target_rule"]
    target = params.get("path") or params.get("unit") or params.get("package") or params.get("snapshot_id") or ""
    if not target:
        return None
    if rule == "cache_path":
        if str(target).startswith(USER_ROOTS) or not str(target).startswith(CACHE_ROOTS):
            return FORBIDDEN_TARGET.format(target)
        return None
    if rule == "etc_path":
        if not str(target).startswith(ETC_ROOT):
            return FORBIDDEN_TARGET.format(target)
        return None
    if rule == "unit":
        if "/" in str(target):
            return FORBIDDEN_TARGET.format(target)
        return None
    if rule == "package":
        if " " in str(target) or "/" in str(target):
            return FORBIDDEN_TARGET.format(target)
        return None
    return None


def validate(action_id, params=None):
    """What is missing or refused before a repair could even be planned."""
    entry = get(action_id)
    given = dict(params or {})
    problems = []
    for name in entry["params"]:
        if not given.get(name):
            problems.append(BAD_PARAMS.format(action_id, name))
    target = _target_problem(action_id, given)
    if target:
        problems.append(target)
    return {
        "action": action_id,
        "ok": not problems,
        "problems": problems,
        "risk": entry["risk"],
        "needs_owner_word": entry["needs_owner_word"],
        "needs_snapshot": entry["needs_snapshot"],
        "reversible": entry["reversible"],
    }


def describe(action_id):
    """One Arabic line: what it is, how risky, and what could go wrong."""
    entry = get(action_id)
    parts = [
        "{} ({}) — خطورته {}.".format(entry["name"], action_id, RISK_LABELS[entry["risk"]]),
        entry["why"],
    ]
    if entry["needs_snapshot"]:
        parts.append("لازم لقطة متحققة قبله.")
    if entry["needs_owner_word"]:
        parts.append("محتاج كلمة المالك على الفعل نفسه.")
    if not entry["reversible"]:
        parts.append("مش بيرجع.")
    return " ".join(parts)


def summary():
    """One Arabic line for the panel: how many repairs, and how many need him."""
    entries = catalog()
    owner = [entry for entry in entries if entry["needs_owner_word"]]
    return "{} فعل إصلاح مسموح بالاسم، منهم {} محتاجين كلمتك على الفعل نفسه.".format(
        len(entries), len(owner))


def for_component(kind):
    """The repairs that make sense for a located kind, and nothing else."""
    wanted = {
        "service": (RESTART_SERVICE,),
        "package": (REPAIR_PACKAGE,),
        "mount": (CLEAR_CACHE,),
        "boot": (RESTORE_SNAPSHOT,),
    }.get(kind, ())
    return [get(action_id) for action_id in wanted]
