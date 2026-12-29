"""What a plugin is allowed to touch, decided before it touches anything.

A plugin asks: read this file, write that one, open a connection to this host, read
the clipboard. Every request is answered here, and the answer is yes only when all
of these hold:

* the plugin is switched on;
* it declared the permission the request needs;
* for a file, the path really sits inside a root the owner allowed — checked on
  the resolved path, so `..` and a symlink that points outside are both refused.

This module decides and records. It never opens a file, a socket or the clipboard;
the caller does the work only after an `allowed` answer.
"""
import os

ACTION_PERMISSION = {"read": "files.read", "write": "files.write",
                     "network": "network", "clipboard": "clipboard"}
REASONS = {
    "allowed": "",
    "not_enabled": "الإضافة مش شغالة، فمفيش صلاحية تعمل حاجة.",
    "no_permission": "الإضافة ماطلبتش الصلاحية دي، فمش هتاخدها دلوقتي.",
    "outside_root": "المسار ده برّه الأماكن المسموح بيها.",
    "bad_path": "المسار مش مسار ملف عادي.",
    "bad_host": "الوجهة دي مش اسم host سليم.",
    "unknown_action": "الطلب ده مش من أنواع الطلبات المعروفة.",
}


def _real(path):
    if not isinstance(path, str) or not path.strip():
        raise ValueError("a path is text")
    return os.path.realpath(os.path.expanduser(path.strip()))


def _inside(child, parent):
    if child == parent:
        return True
    return child.startswith(parent.rstrip(os.sep) + os.sep)


class Sandbox(object):
    """The roots the owner allowed, and the answers to what a plugin asks."""

    def __init__(self, roots):
        if not isinstance(roots, (list, tuple)) or not roots:
            raise ValueError("a sandbox needs at least one root")
        self.roots = []
        for root in roots:
            resolved = _real(root)
            if not resolved:
                raise ValueError("a root is a path")
            self.roots.append(resolved)
        self.log = []

    def _record(self, plugin_id, action, allowed, reason, detail=""):
        entry = {"plugin": plugin_id, "action": action, "allowed": allowed,
                 "reason": reason, "detail": detail}
        self.log.append(entry)
        return {"allowed": allowed, "reason": reason,
                "message": REASONS.get(reason, ""), "detail": detail}

    def _gate(self, plugin, action):
        """The two answers that come before any path is looked at."""
        if action not in ACTION_PERMISSION:
            return "unknown_action"
        if not isinstance(plugin, dict):
            raise ValueError("a plugin is a mapping")
        if plugin.get("enabled") is not True:
            return "not_enabled"
        declared = plugin.get("permissions") or []
        if ACTION_PERMISSION[action] not in declared:
            return "no_permission"
        return ""

    def check(self, plugin, action, path="", host=""):
        """Whether this plugin may do this, and why not when it may not."""
        plugin_id = plugin.get("id", "") if isinstance(plugin, dict) else ""
        blocked = self._gate(plugin, action)
        if blocked:
            return self._record(plugin_id, action, False, blocked)
        if action in ("read", "write"):
            if not isinstance(path, str) or not path.strip():
                return self._record(plugin_id, action, False, "bad_path")
            resolved = _real(path)
            if not any(_inside(resolved, root) for root in self.roots):
                return self._record(plugin_id, action, False, "outside_root", resolved)
            return self._record(plugin_id, action, True, "allowed", resolved)
        if action == "network":
            if not isinstance(host, str) or not host.strip():
                return self._record(plugin_id, action, False, "bad_host")
            cleaned = host.strip().lower()
            if any(bad in cleaned for bad in ("/", " ", ":", "@")) or "." not in cleaned:
                return self._record(plugin_id, action, False, "bad_host", cleaned)
            return self._record(plugin_id, action, True, "allowed", cleaned)
        return self._record(plugin_id, action, True, "allowed")

    def report(self):
        """What the panel shows: how many asks, how many were refused, and why."""
        refused = [entry for entry in self.log if not entry["allowed"]]
        reasons = {}
        for entry in refused:
            reasons[entry["reason"]] = reasons.get(entry["reason"], 0) + 1
        return {"asks": len(self.log), "allowed": len(self.log) - len(refused),
                "refused": len(refused), "reasons": reasons,
                "roots": list(self.roots)}
