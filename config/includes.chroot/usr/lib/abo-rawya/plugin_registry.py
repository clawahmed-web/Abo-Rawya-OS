"""Plugins as declarations, not as code that runs.

A plugin is described here by what it is and what it wants to touch: files,
network, clipboard, camera, microphone, notifications. The registry decides
whether it may be switched on, and it switches nothing on by itself.

Three rules, and they are the whole point:

* A plugin that asks for a permission nobody named is refused outright. There is
  no "unknown permission, allow it anyway".
* Switching on needs every permission the plugin asks for to be granted by the
  owner. One missing permission means it stays off, and the registry says which.
* Taking a permission back switches off every plugin that needed it. Nothing is
  left on with a permission it no longer has.

Nothing here executes a plugin, loads its code, or reaches a network.
"""
PERMISSIONS = ("files.read", "files.write", "network", "clipboard",
               "camera", "microphone", "notifications")
STATES = ("available", "installed")
MAX_PLUGINS = 200


def _text(value, what, limit=120):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} is text".format(what))
    trimmed = value.strip()
    if len(trimmed) > limit:
        raise ValueError("{} is too long".format(what))
    return trimmed


def _permissions(values):
    if not isinstance(values, (list, tuple)):
        raise ValueError("permissions are a list")
    cleaned = []
    for value in values:
        if value not in PERMISSIONS:
            raise ValueError("{} is not a permission this system knows".format(value))
        if value not in cleaned:
            cleaned.append(value)
    return cleaned


class Registry(object):
    """What is installed, what it may touch, and what stays switched off."""

    def __init__(self, plugins=None, granted=None):
        self.plugins = {}
        self.granted = set()
        for permission in granted or []:
            if permission not in PERMISSIONS:
                raise ValueError("{} is not a permission this system knows".format(permission))
            self.granted.add(permission)
        for plugin in plugins or []:
            self.add(plugin)

    def add(self, plugin):
        """Declare a plugin, and hand back what the panel may show."""
        if not isinstance(plugin, dict):
            raise ValueError("a plugin is a mapping")
        if len(self.plugins) >= MAX_PLUGINS:
            raise ValueError("the registry is full at {} plugins".format(MAX_PLUGINS))
        plugin_id = _text(plugin.get("id"), "an id", 60)
        if plugin_id in self.plugins:
            raise ValueError("a plugin called {} is already declared".format(plugin_id))
        state = plugin.get("state", "available")
        if state not in STATES:
            raise ValueError("a plugin is {} or {}".format(*STATES))
        record = {"id": plugin_id,
                  "name": _text(plugin.get("name"), "a name", 80),
                  "version": _text(plugin.get("version"), "a version", 30),
                  "source": _text(plugin.get("source"), "a source", 200),
                  "permissions": _permissions(plugin.get("permissions") or []),
                  "state": state,
                  "enabled": False}
        self.plugins[plugin_id] = record
        return self._public(plugin_id)

    def _public(self, plugin_id):
        record = self.plugins[plugin_id]
        missing = [permission for permission in record["permissions"]
                   if permission not in self.granted]
        return {"id": plugin_id, "name": record["name"], "version": record["version"],
                "permissions": list(record["permissions"]), "state": record["state"],
                "enabled": record["enabled"], "missing": missing}

    def install(self, plugin_id):
        """Mark a plugin as installed. Installing still switches nothing on."""
        record = self.plugins[_text(plugin_id, "an id", 60)]
        record["state"] = "installed"
        return self._public(record["id"])

    def enable(self, plugin_id):
        """Switch a plugin on, or say exactly what stops it."""
        key = _text(plugin_id, "an id", 60)
        if key not in self.plugins:
            raise KeyError(key)
        record = self.plugins[key]
        if record["state"] != "installed":
            return {"enabled": False, "reason": "not_installed", "missing": [],
                    "message": "البلجن مش متثبت، فمش هيتشغّل."}
        missing = [permission for permission in record["permissions"]
                   if permission not in self.granted]
        if missing:
            return {"enabled": False, "reason": "permission_not_granted",
                    "missing": missing,
                    "message": "البلجن ده محتاج صلاحيات مش مسموح بيها: {}".format(", ".join(missing))}
        record["enabled"] = True
        return {"enabled": True, "reason": "enabled", "missing": [], "message": ""}

    def disable(self, plugin_id):
        """Switch a plugin off. Answers whether it was on."""
        key = _text(plugin_id, "an id", 60)
        if key not in self.plugins:
            raise KeyError(key)
        was_on = self.plugins[key]["enabled"]
        self.plugins[key]["enabled"] = False
        return was_on

    def grant(self, permission):
        """Allow one permission. Nothing switches on by itself."""
        if permission not in PERMISSIONS:
            raise ValueError("{} is not a permission this system knows".format(permission))
        self.granted.add(permission)
        return sorted(self.granted)

    def revoke(self, permission):
        """Take a permission back, and switch off every plugin that needed it."""
        if permission not in PERMISSIONS:
            raise ValueError("{} is not a permission this system knows".format(permission))
        self.granted.discard(permission)
        switched_off = []
        for plugin_id, record in self.plugins.items():
            if record["enabled"] and permission in record["permissions"]:
                record["enabled"] = False
                switched_off.append(plugin_id)
        return {"granted": sorted(self.granted), "switched_off": sorted(switched_off)}

    def installed(self):
        """The plugins that are on this machine, switched on or not."""
        return [self._public(plugin_id) for plugin_id in sorted(self.plugins)
                if self.plugins[plugin_id]["state"] == "installed"]

    def available(self):
        """The plugins that are only on the list."""
        return [self._public(plugin_id) for plugin_id in sorted(self.plugins)
                if self.plugins[plugin_id]["state"] == "available"]

    def running(self):
        """The plugins that are actually switched on."""
        return [self._public(plugin_id) for plugin_id in sorted(self.plugins)
                if self.plugins[plugin_id]["enabled"]]

    def report(self):
        """What the panel shows: how many, how many are on, and what is granted."""
        on = [plugin_id for plugin_id, record in self.plugins.items() if record["enabled"]]
        blocked = [plugin_id for plugin_id, record in self.plugins.items()
                   if not record["enabled"] and any(
                       permission not in self.granted for permission in record["permissions"])]
        return {"total": len(self.plugins), "installed": len(self.installed()),
                "running": len(on), "blocked": len(blocked),
                "granted": sorted(self.granted), "permissions": list(PERMISSIONS)}
