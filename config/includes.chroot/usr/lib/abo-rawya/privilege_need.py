"""Which identity an action needs, and whether the one asking may do it.

`unit_privilege_audit` reads the service units and `settings_scope` says which settings
belong to the owner or to the machine. What neither answers is the question in front of
an action: does this one belong to the system user or to the administrator, and may the
identity asking right now do it.

The rules, and they are the whole design:

* Every action on the list has one owner identity, named in the table. An action that
  is not on the list is refused rather than guessed at, because a guess here is a
  privilege decision made by accident.
* Administrator work is never done as the system user. Installing, removing, writing a
  disk, changing a machine setting, managing a service, mounting a share and installing
  a driver all need the administrator, and the refusal names that.
* The administrator may still do the owner's own work, so the split never becomes a
  reason to run the whole session as root: the table says what needs the administrator,
  not what only the administrator may touch.
* Nothing here runs anything, calls systemd or changes an identity. It answers.
"""
ADMIN = "admin"
USER = "user"
IDENTITIES = (USER, ADMIN)

NEEDS = {
    "install_package": ADMIN,
    "remove_package": ADMIN,
    "write_disk": ADMIN,
    "change_system_setting": ADMIN,
    "manage_service": ADMIN,
    "mount_share": ADMIN,
    "install_driver": ADMIN,
    "change_own_setting": USER,
    "move_own_file": USER,
    "delete_own_file": USER,
    "read_log": USER,
    "run_vm": USER,
}

BAD_ACTION = "الإجراء «{}» مش معروف، فمش هتخمّن صلاحيته."
BAD_IDENTITY = "الهوية «{}» مش معروفة."
NEEDS_ADMIN = "«{}» شغل إداري: محتاج المدير، مش مستخدم النظام."
ALLOWED = "«{}» مسموح للهوية «{}»."

ADMIN_ONLY = tuple(sorted(name for name, owner in NEEDS.items() if owner == ADMIN))


def _action(value):
    if not isinstance(value, str) or value.strip() not in NEEDS:
        raise ValueError(BAD_ACTION.format(value))
    return value.strip()


def _identity(value):
    if value not in IDENTITIES:
        raise ValueError(BAD_IDENTITY.format(value))
    return value


def need(action):
    """Which identity owns this action."""
    cleaned = _action(action)
    return {"action": cleaned, "needs": NEEDS[cleaned],
            "reason": NEEDS_ADMIN.format(cleaned) if NEEDS[cleaned] == ADMIN
                      else "«{}» شغل المالك نفسه.".format(cleaned)}


def check(action, identity):
    """Whether this identity may do this action, and why not when it may not."""
    cleaned = _action(action)
    who = _identity(identity)
    owner = NEEDS[cleaned]
    if owner == ADMIN and who != ADMIN:
        return {"action": cleaned, "identity": who, "allowed": False,
                "needs": owner, "reason": NEEDS_ADMIN.format(cleaned)}
    return {"action": cleaned, "identity": who, "allowed": True,
            "needs": owner, "reason": ALLOWED.format(cleaned, who)}


def admin_only():
    """The actions that are never done as the system user."""
    return ADMIN_ONLY


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict) or "reason" not in answer:
        raise ValueError("الوصف محتاج قرار.")
    return answer["reason"]
