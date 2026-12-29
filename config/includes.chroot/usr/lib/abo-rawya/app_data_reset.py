"""What an app stored, what would go, and the owner's yes before any of it moves.

An app can keep files of its own, hold permissions, and be uninstalled later. This
module answers three questions and nothing else: what is under the app's own folder,
which permissions it was given, and what a reset would move. It plans; it never
deletes.

Four rules, and they are the whole design:

* Only the app's own folder. A path that is absolute, steps up with ``..``, or
  points outside the root is refused, not repaired.
* No hard delete. Every removal is handed to the caller's trash mover, so the files
  can be brought back, and the report says ``deletes: 0`` by construction.
* Nothing moves without an explicit yes. ``run`` refuses without it.
* A reset writes one line for the local run log, so the owner can see what happened
  and when.
"""
NO_CONSENT = "إعادة ضبط بيانات التطبيق محتاجة موافقتك الأول، ومفيش ملف بيتنقل من غيرها."


def _safe_path(value, root):
    """A path inside ``root``, or a refusal."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a path is text")
    path = value.strip().replace("\\", "/")
    if path.startswith("/") or (len(path) > 1 and path[1] == ":"):
        raise ValueError("a path is relative to the app folder")
    parts = [part for part in path.split("/") if part not in ("", ".")]
    if any(part == ".." for part in parts):
        raise ValueError("a path stays inside the app folder")
    if not parts:
        raise ValueError("a path names a file")
    joined = "/".join(parts)
    if root and joined == root.strip("/"):
        raise ValueError("a path names a file, not the folder itself")
    return joined


def inventory(app_root, files):
    """Everything the app kept, with sizes, in a stable order."""
    if not isinstance(files, dict):
        raise ValueError("the app's files are a mapping of paths")
    rows = []
    for path, size in files.items():
        safe = _safe_path(path, app_root)
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ValueError("a size is a whole number")
        rows.append({"path": safe, "size": size})
    rows.sort(key=lambda row: row["path"])
    return rows


def permissions_of(grants, app_id):
    """The permissions an app holds, as a sorted list of names."""
    if not isinstance(grants, dict):
        raise ValueError("grants are a mapping of app ids")
    held = grants.get(app_id, [])
    if not isinstance(held, (list, tuple)):
        raise ValueError("an app's permissions are a list")
    return sorted({str(item).strip() for item in held if str(item).strip()})


def revoke(grants, app_id):
    """Take every permission away from one app, leaving the others alone."""
    if not isinstance(grants, dict):
        raise ValueError("grants are a mapping of app ids")
    remaining = {}
    for key, value in grants.items():
        if key == app_id:
            continue
        remaining[key] = list(value) if isinstance(value, (list, tuple)) else value
    return remaining


def plan(app_id, app_root, files, grants=None):
    """What a reset would do, without doing any of it."""
    if not isinstance(app_id, str) or not app_id.strip():
        raise ValueError("an app id is text")
    rows = inventory(app_root, files)
    return {
        "app": app_id.strip(),
        "root": (app_root or "").strip("/"),
        "files": rows,
        "total_bytes": sum(row["size"] for row in rows),
        "actions": [{"action": "trash", "path": row["path"]} for row in rows],
        "permissions": permissions_of(grants or {}, app_id.strip()),
        "deletes": 0,
    }


def run(planned, consent, trash):
    """Move the planned files to the caller's trash, after an explicit yes."""
    if consent is not True:
        raise PermissionError(NO_CONSENT)
    if not isinstance(planned, dict) or "actions" not in planned:
        raise ValueError("run takes a plan")
    if not callable(trash):
        raise ValueError("a trash mover is needed")
    moved = []
    for action in planned["actions"]:
        if action.get("action") != "trash":
            raise ValueError("this plan only moves files to the trash")
        trash(action["path"])
        moved.append(action["path"])
    return {
        "app": planned.get("app"),
        "trashed": len(moved),
        "paths": moved,
        "deletes": 0,
        "log": "{}: {} file(s) moved to the trash, {} byte(s), nothing deleted".format(
            planned.get("app"), len(moved), planned.get("total_bytes", 0)
        ),
    }
