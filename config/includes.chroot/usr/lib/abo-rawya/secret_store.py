"""The keys the assistant's services need, kept where only the owner can read them.

A service the owner connects needs a key: a token for a model, a key for a
service he uses. This module keeps those keys in one file only he can read, and
lets the rest of the program ask for one by name without the name ever carrying
the value.

Two limits are stated here rather than hidden:

* The file is protected by its permissions (0600, one owner). That is not
  encryption: anyone who can read that file as the owner can read the keys. A
  real keyring comes later, and until then this is the honest state of it.
* A value is handed out only through `get()`, which is for the code that has to
  send it. Everything the panel shows comes from `names()` or `report()`, which
  carry the name, the service, the dates and a masked tail, never the value.
"""
import json
import os
import time

MAX_NAME = 60
MAX_VALUE = 4000
MAX_SECRETS = 100
MASK_TAIL = 4
STORED_LIMIT_NOTE = "protected by file permissions, not encrypted"


def _text(value, what, limit):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} is text".format(what))
    trimmed = value.strip()
    if len(trimmed) > limit:
        raise ValueError("{} is too long".format(what))
    return trimmed


def _name(value):
    cleaned = _text(value, "a name", MAX_NAME)
    if any(character.isspace() for character in cleaned):
        raise ValueError("a name carries no spaces")
    return cleaned


def mask(value):
    """The last few characters only, for showing that a key is there."""
    if not isinstance(value, str):
        raise ValueError("a value is text")
    if len(value) <= MASK_TAIL:
        return "*" * len(value)
    return "*" * (len(value) - MASK_TAIL) + value[-MASK_TAIL:]


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class SecretStore(object):
    """Named keys for the services the owner connects, on his own disk."""

    def __init__(self, path, secrets=None):
        if not isinstance(path, str) or not path.strip():
            raise ValueError("a store needs a path")
        self.path = os.path.expanduser(path.strip())
        self.secrets = {}
        for name, record in (secrets or {}).items():
            self.secrets[name] = dict(record)

    def add(self, name, value, service):
        """Keep one key, and hand back the record the panel may see."""
        key = _name(name)
        if key in self.secrets:
            raise ValueError("a key called {} is already kept".format(key))
        if len(self.secrets) >= MAX_SECRETS:
            raise ValueError("the store is full at {} keys".format(MAX_SECRETS))
        record = {"value": _text(value, "a key", MAX_VALUE),
                  "service": _text(service, "a service", 60),
                  "created": _now(), "rotated": ""}
        self.secrets[key] = record
        return self._public(key)

    def get(self, name):
        """The value itself, for the code that has to send it."""
        key = _name(name)
        if key not in self.secrets:
            raise KeyError(key)
        return self.secrets[key]["value"]

    def has(self, name):
        """Whether a key with this name is kept."""
        return _name(name) in self.secrets

    def rotate(self, name, value):
        """Replace a key's value, and say when it was rotated."""
        key = _name(name)
        if key not in self.secrets:
            raise KeyError(key)
        self.secrets[key]["value"] = _text(value, "a key", MAX_VALUE)
        self.secrets[key]["rotated"] = _now()
        return self._public(key)

    def remove(self, name):
        """Drop one key. Answers whether it was there."""
        key = _name(name)
        if key in self.secrets:
            del self.secrets[key]
            return True
        return False

    def _public(self, name):
        record = self.secrets[name]
        return {"name": name, "service": record["service"],
                "tail": mask(record["value"]), "created": record["created"],
                "rotated": record["rotated"]}

    def names(self):
        """What is kept, without any value: name, service, dates and a masked tail."""
        return [self._public(name) for name in sorted(self.secrets)]

    def for_service(self, service):
        """The names kept for one service."""
        wanted = _text(service, "a service", 60)
        return [self._public(name) for name in sorted(self.secrets)
                if self.secrets[name]["service"] == wanted]

    def report(self):
        """What the panel shows: how many keys, for which services, and the limit."""
        services = {}
        rotated = 0
        for record in self.secrets.values():
            services[record["service"]] = services.get(record["service"], 0) + 1
            if record["rotated"]:
                rotated += 1
        return {"total": len(self.secrets), "services": services,
                "rotated": rotated, "limit": MAX_SECRETS,
                "protection": STORED_LIMIT_NOTE}

    def save(self):
        """Write the store, readable only by its owner."""
        folder = os.path.dirname(self.path)
        if folder:
            os.makedirs(folder, mode=0o700, exist_ok=True)
        handle = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(handle, "w", encoding="utf-8") as written:
            json.dump({"secrets": self.secrets}, written, ensure_ascii=False, indent=1)
            written.write("\n")
        os.chmod(self.path, 0o600)
        return {"saved": len(self.secrets), "path": self.path}

    @classmethod
    def load(cls, path):
        """Read a store back, or start empty when there is nothing to read."""
        if not isinstance(path, str) or not path.strip():
            raise ValueError("a store needs a path")
        full = os.path.expanduser(path.strip())
        try:
            with open(full, "r", encoding="utf-8") as handle:
                stored = json.load(handle)
        except FileNotFoundError:
            return cls(full)
        except ValueError:
            return cls(full)
        if not isinstance(stored, dict) or not isinstance(stored.get("secrets"), dict):
            return cls(full)
        return cls(full, stored["secrets"])
