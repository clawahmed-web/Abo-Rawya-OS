"""What the guest may see of the host, decided before the machine starts.

A share is a hole in the wall between two systems, so every hole gets a name, a
mount point and a direction. Read-only unless the owner says otherwise, and never
the whole home directory.
"""
import posixpath
import re

BAD_PATH = "المسار لازم يبقى مطلق."
TRAVERSAL = "المسار فيه «..» — مفيش خروج من الجذر."
TOO_BROAD = "مشاركة الجذر أو مجلد المستخدم كله مرفوضة."
PROTECTED_WRITE = "الكتابة على مجلد نظام مرفوضة."
NO_TAG = "المشاركة محتاجة اسم."
BAD_TAG = "الاسم بحروف وأرقام وشرطات بس."
DUPLICATE = "نفس الاسم مستخدم في مشاركة تانية."
NO_MOUNT = "نقطة التركيب لازم تبقى مطلقة."
NOT_A_LIST = "المشاركات لازم تبقى قائمة."
CLIPBOARD_DIRECTION = "اتجاه الحافظة لازم يبقى both أو to-guest أو from-guest."
READY = "المشاركة جاهزة."

PROTECTED = ("/", "/home", "/root", "/etc", "/usr", "/boot", "/var", "/bin", "/sbin", "/lib")
DIRECTIONS = ("both", "to-guest", "from-guest")


def _clean_path(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(BAD_PATH)
    path = value.strip()
    if not path.startswith("/"):
        return None, BAD_PATH
    if ".." in path.split("/"):
        return None, TRAVERSAL
    normal = posixpath.normpath(path)
    if normal in PROTECTED:
        return None, TOO_BROAD
    return normal, None


def _clean_tag(value):
    if not isinstance(value, str) or not value.strip():
        return None, NO_TAG
    tag = re.sub(r"[^A-Za-z0-9-]+", "-", value.strip()).strip("-").lower()
    if not tag:
        return None, BAD_TAG
    return tag[:32], None


def share(request):
    """One share, or the reason it is refused."""
    if not isinstance(request, dict):
        raise ValueError("a share is a mapping")
    kind = (request.get("kind") or "folder").strip().lower()
    if kind == "clipboard":
        direction = (request.get("direction") or "both").strip().lower()
        if direction not in DIRECTIONS:
            return {"ok": False, "reason": CLIPBOARD_DIRECTION}
        return {"ok": True, "reason": READY, "kind": "clipboard", "direction": direction}

    path, problem = _clean_path(request.get("path"))
    if problem:
        return {"ok": False, "reason": problem}
    wanted = request.get("tag")
    wanted = wanted.strip() if isinstance(wanted, str) else ""
    tag, problem = _clean_tag(wanted or posixpath.basename(path))
    if problem:
        return {"ok": False, "reason": problem}
    allow_write = bool(request.get("allow_write"))
    if allow_write and path in PROTECTED:
        return {"ok": False, "reason": PROTECTED_WRITE}
    mount = request.get("mount") or ("/mnt/" + tag)
    if not isinstance(mount, str) or not mount.startswith("/"):
        return {"ok": False, "reason": NO_MOUNT}
    return {
        "ok": True,
        "reason": READY,
        "kind": "folder",
        "tag": tag,
        "path": path,
        "mount": posixpath.normpath(mount),
        "read_only": not allow_write,
    }


def plan(requests):
    """Every share, with duplicates refused rather than silently merged."""
    if not isinstance(requests, list):
        return {"ok": False, "reason": NOT_A_LIST, "shares": []}
    shares = []
    tags = {}
    for request in requests:
        result = share(request)
        if not result["ok"]:
            return {"ok": False, "reason": result["reason"], "shares": []}
        if result["kind"] == "clipboard":
            shares.append(result)
            continue
        if result["tag"] in tags:
            return {"ok": False, "reason": DUPLICATE, "shares": []}
        tags[result["tag"]] = result["path"]
        shares.append(result)
    return {"ok": True, "reason": READY, "shares": shares}


def arguments(result):
    """The QEMU arguments this plan needs, in a stable order."""
    if not isinstance(result, dict) or "shares" not in result:
        raise ValueError("a plan has shares")
    if not result.get("ok"):
        return []
    args = []
    for item in result["shares"]:
        if item["kind"] != "folder":
            continue
        spec = "local,path=%s,mount_tag=%s" % (item["path"], item["tag"])
        if item["read_only"]:
            spec += ",readonly=on"
        args.append("-virtfs")
        args.append(spec)
    return args


def line(result):
    """One line for the log."""
    if not isinstance(result, dict) or "shares" not in result or "ok" not in result:
        raise ValueError("a plan has shares")
    if not result["ok"]:
        return "مشاركة: مرفوضة — %s" % result["reason"]
    folders = [item for item in result["shares"] if item["kind"] == "folder"]
    writable = [item for item in folders if not item["read_only"]]
    return "مشاركة: %d مجلد (%d كتابة)، %d حافظة." % (
        len(folders), len(writable),
        len([item for item in result["shares"] if item["kind"] == "clipboard"]),
    )
