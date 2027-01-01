"""Which settings belong to the owner, which belong to the machine, which to a VM.

The settings window writes everything into the owner's own preferences today. That is
right for the mascot's size and wrong for the language of the whole system: one is a
taste, the other changes what every account sees. This module names the difference as
data, so the window can ask before it writes instead of treating every switch the same.

Three scopes:

* `user` — the owner's own taste, stored in his preferences, changed by him alone.
* `system` — belongs to the machine, needs the owner's word and an administrator, and
  is never written by the settings window on its own.
* `vm` — belongs to an optional virtual machine profile, not to this machine at all.

Every key the preferences know has a scope here, and a key that is not known is
refused rather than guessed at.
"""
import preferences

USER = "user"
SYSTEM = "system"
VM = "vm"
SCOPES = (USER, SYSTEM, VM)

# The mascot, the bubble and the home screen are the owner's taste.
_USER_KEYS = {
    "mascot_enabled", "mascot_species", "mascot_form", "mascot_size", "mascot_speed",
    "auto_sleep", "reduced_motion", "cursor_reactions", "bubble_enabled",
    "bubble_opacity", "home_width", "theme", "behavior", "favorites",
    "interface_language",
    # How this window draws itself and where this user keeps what he writes: the
    # owner's own taste, not the machine's.
    "glass_quality", "max_fps", "storage_dir",
}
# The default file manager and the install modes change the machine, not a taste.
_SYSTEM_KEYS = {
    "file_manager", "file_manager_setup_done",
    "installation_modes", "installation_modes_language", "installation_modes_language_set",
}
# The profile history is what the machine's setup produced, kept for the VM profiles.
_VM_KEYS = {"profile_history", "profile_revision"}

SCOPE_OF = {}
for _key in _USER_KEYS:
    SCOPE_OF[_key] = USER
for _key in _SYSTEM_KEYS:
    SCOPE_OF[_key] = SYSTEM
for _key in _VM_KEYS:
    SCOPE_OF[_key] = VM

BAD_KEY = "الإعداد «{}» مش معروف."
NEEDS_OWNER = "«{}» إعداد نظام: بيتغيّر بكلمتك وبصلاحية إدارية، وشاشة الإعدادات مابتحفظهوش لوحدها."
IS_USER = "«{}» إعدادك إنت، وبيتحفظ في تفضيلاتك."
IS_VM = "«{}» إعداد ملف جهاز افتراضي، مش إعداد الجهاز ده."
WHERE = {USER: "تفضيلات المالك", SYSTEM: "إعدادات النظام", VM: "ملف الجهاز الافتراضي"}


def _key(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(BAD_KEY.format(value))
    key = value.strip()
    if key not in SCOPE_OF:
        raise ValueError(BAD_KEY.format(key))
    return key


def scope_of(key):
    """Which of the three this key belongs to."""
    return SCOPE_OF[_key(key)]


def where(key):
    """Where the value actually lives, for the panel to show."""
    return WHERE[scope_of(key)]


def may_write(key, as_owner=True):
    """Whether the settings window may write this key by itself."""
    chosen = scope_of(key)
    if chosen == USER:
        return {"key": _key(key), "scope": chosen, "may_write": True, "reason": IS_USER.format(_key(key))}
    if chosen == VM:
        return {"key": _key(key), "scope": chosen, "may_write": False, "reason": IS_VM.format(_key(key))}
    return {"key": _key(key), "scope": chosen, "may_write": False, "reason": NEEDS_OWNER.format(_key(key))}


def refusals(keys):
    """The keys this window would have to hand to the owner instead of writing."""
    if not isinstance(keys, (list, tuple, set)):
        raise ValueError("الطلب محتاج قايمة إعدادات.")
    out = []
    for key in keys:
        answer = may_write(key)
        if not answer["may_write"]:
            out.append({"key": answer["key"], "scope": answer["scope"], "reason": answer["reason"]})
    return out


def audit(known=None):
    """Every known key with its scope, and any key left without one."""
    keys = sorted(known if known is not None else preferences.DEFAULTS)
    rows = []
    missing = []
    for key in keys:
        if key in SCOPE_OF:
            rows.append({"key": key, "scope": SCOPE_OF[key], "where": WHERE[SCOPE_OF[key]]})
        else:
            missing.append(key)
    return {"rows": rows, "missing": missing, "complete": not missing}


def split(changes):
    """Divide a batch of changes into what the window may save and what it must hand over."""
    if not isinstance(changes, dict):
        raise ValueError("التغييرات محتاجة قايمة إعدادات وقيم.")
    save_these, hand_over = {}, []
    for key, value in changes.items():
        answer = may_write(key)
        if answer["may_write"]:
            save_these[answer["key"]] = value
        else:
            hand_over.append({"key": answer["key"], "scope": answer["scope"],
                              "value": value, "reason": answer["reason"]})
    return {"save": save_these, "hand_over": hand_over}


def describe(result):
    """One Arabic line for the panel."""
    if not isinstance(result, dict) or "reason" not in result:
        raise ValueError("الوصف محتاج إجابة إعداد.")
    return result["reason"]
