"""The shelf of add-ons on this machine: what is there, and what installing costs.

The registry says what a plugin may touch. The runner says what it needs before
it starts. What was missing is the shelf between them: the list of add-ons the
owner has, the search across it, and the answer to "what happens if I install
this one" — answered before anything is installed.

Four rules hold:

* Every entry on the shelf is checked against the contract first. One bad entry
  does not poison the shelf: it is refused by name and the rest stay usable.
* A search for a permission nobody named is refused, not answered with an empty
  list. "Nothing found" and "that is not a permission" are different answers.
* Installing is a decision, not an action: the answer says whether it may be
  installed and, when it may not, which permission is missing.
* Nothing here downloads, opens a network or installs anything. The shelf is
  what the owner's disk already declares.
"""
import plugin_runner

MAX_ENTRIES = 200

BAD_SHELF = "الرف محتاج قائمة إضافات."
BAD_QUERY = "البحث محتاج كلمة نص."
BAD_ID = "الإضافة محتاجة معرّف."
NOT_FOUND = "مفيش إضافة بالمعرّف ده على الرف."
NEEDS_PERMISSION = "التثبيت محتاج صلاحية ناقصة: {}."
READY = "الإضافة ممكن تتثبت."
INSTALLED = "الإضافة متثبتة بالفعل."


def _entries(value):
    if not isinstance(value, (list, tuple)):
        raise ValueError(BAD_SHELF)
    if len(value) > MAX_ENTRIES:
        raise ValueError("الرف أكبر من الحد.")
    return list(value)


def shelf(entries):
    """The usable entries, and the ones the contract refuses, named."""
    kept = []
    refused = []
    seen = set()
    for entry in _entries(entries):
        try:
            clean = plugin_runner.validate(entry)
        except ValueError as problem:
            refused.append({"id": (entry or {}).get("id") if isinstance(entry, dict) else "",
                            "reason": str(problem)})
            continue
        if clean["id"] in seen:
            refused.append({"id": clean["id"], "reason": "المعرّف ده متكرر على الرف."})
            continue
        seen.add(clean["id"])
        kept.append(clean)
    return {"entries": kept, "refused": refused,
            "line": describe_shelf(len(kept), len(refused))}


def search(items, query=None, permission=None):
    """The entries that match, sorted by name, with what was filtered out."""
    if not isinstance(items, dict) or "entries" not in items:
        raise ValueError(BAD_SHELF)
    entries = list(items["entries"])
    if permission is not None:
        if permission not in plugin_runner.PERMISSIONS:
            raise ValueError("الصلاحية دي مش من القائمة الثابتة: {}".format(permission))
        entries = [entry for entry in entries if permission in entry["permissions"]]
    if query is not None:
        if not isinstance(query, str):
            raise ValueError(BAD_QUERY)
        asked = query.strip().lower()
        if asked:
            entries = [entry for entry in entries
                       if asked in entry["name"].lower() or asked in entry["id"]]
    entries.sort(key=lambda entry: (entry["name"], entry["id"]))
    return {"entries": entries, "count": len(entries),
            "line": describe_search(len(entries), query, permission)}


def install(items, plugin_id, granted=()):
    """Whether this add-on may be installed, and what it needs first."""
    if not isinstance(plugin_id, str) or not plugin_id.strip():
        raise ValueError(BAD_ID)
    wanted = plugin_id.strip()
    if not isinstance(items, dict) or "entries" not in items:
        raise ValueError(BAD_SHELF)
    found = [entry for entry in items["entries"] if entry["id"] == wanted]
    if not found:
        return {"ok": False, "id": wanted, "reason": NOT_FOUND, "missing": []}
    entry = found[0]
    if entry["state"] == "installed":
        return {"ok": False, "id": wanted, "reason": INSTALLED, "missing": []}
    allowed = [name for name in granted if name in plugin_runner.PERMISSIONS]
    missing = [name for name in entry["permissions"] if name not in allowed]
    if missing:
        return {"ok": False, "id": wanted, "missing": missing,
                "reason": NEEDS_PERMISSION.format("، ".join(missing))}
    return {"ok": True, "id": wanted, "missing": [], "reason": READY,
            "permissions": list(entry["permissions"])}


def describe_shelf(kept, refused):
    """One Arabic line for the panel."""
    if not kept and not refused:
        return "الرف فاضي."
    line = "الرف فيه {} إضافة.".format(kept)
    if refused:
        line += " و{} مرفوضة.".format(refused)
    return line


def describe_search(count, query, permission):
    """One Arabic line for the panel."""
    if not count:
        return "مفيش إضافة مطابقة."
    line = "فيه {} إضافة مطابقة.".format(count)
    if permission:
        line += " بتصلاحية {}.".format(permission)
    return line
