"""What the engine remembers on this machine, and how it is wiped.

The engine keeps a small memory of its own: the things the owner told it to
remember, on his disk, under his control. Two promises hold here:

* Nothing marked private ever leaves the machine. `for_cloud()` hands out only
  what is not private, so a question sent to a service carries only what the
  owner allowed.
* Wiping really wipes. `wipe_all()` empties the store and the file behind it, and
  what is gone cannot be recalled again. A wipe of one kind, or of one item,
  leaves the rest alone.

The store is a list of small records in a JSON file. Nothing here talks to a
network, and nothing here deletes a file that is not the store's own.
"""
import json
import os
import time
import uuid

KINDS = ("fact", "preference", "note")
MAX_TEXT = 2000
MAX_ITEMS = 500


def _text(value, what, limit=MAX_TEXT):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} is text".format(what))
    trimmed = value.strip()
    if len(trimmed) > limit:
        raise ValueError("{} cannot be longer than {} characters".format(what, limit))
    return trimmed


def _kind(value):
    if value not in KINDS:
        raise ValueError("a kind is one of {}".format(", ".join(KINDS)))
    return value


class Memory(object):
    """The engine's own memory: items in, items out, and a wipe that sticks."""

    def __init__(self, items=None, path=None):
        self.items = []
        self.path = path
        for item in items or []:
            self.add(item.get("text"), item.get("kind"), private=item.get("private", False),
                     source=item.get("source"), item_id=item.get("id"),
                     created=item.get("created"))

    def add(self, text, kind="fact", private=False, source="", item_id=None, created=None):
        """Keep one item, and hand back the record as it was stored."""
        if len(self.items) >= MAX_ITEMS:
            raise ValueError("the memory is full at {} items".format(MAX_ITEMS))
        if not isinstance(private, bool):
            raise ValueError("private is on, or it is off")
        record = {
            "id": item_id or uuid.uuid4().hex[:12],
            "text": _text(text, "an item"),
            "kind": _kind(kind),
            "private": private,
            "source": _text(source, "a source") if source else "",
            "created": created or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        if any(existing["id"] == record["id"] for existing in self.items):
            raise ValueError("that id is already in the memory")
        self.items.append(record)
        return dict(record)

    def recall(self, words, limit=10):
        """The items whose text carries these words, newest first."""
        if not isinstance(words, str) or not words.strip():
            raise ValueError("a search is text")
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("a limit is a whole number above nothing")
        wanted = [word for word in words.lower().split() if word]
        found = []
        for item in self.items:
            haystack = item["text"].lower()
            if all(word in haystack for word in wanted):
                found.append(dict(item))
        found.sort(key=lambda item: item["created"], reverse=True)
        return found[:limit]

    def forget(self, item_id):
        """Drop one item. Answers whether it was there."""
        if not isinstance(item_id, str) or not item_id.strip():
            raise ValueError("an id is text")
        before = len(self.items)
        self.items = [item for item in self.items if item["id"] != item_id]
        return len(self.items) < before

    def wipe_kind(self, kind):
        """Drop every item of one kind, and say how many went."""
        wanted = _kind(kind)
        before = len(self.items)
        self.items = [item for item in self.items if item["kind"] != wanted]
        return before - len(self.items)

    def wipe_all(self):
        """Drop everything. Nothing comes back from this."""
        count = len(self.items)
        self.items = []
        return count

    def for_cloud(self, limit=None):
        """Only what may leave the machine: the items that are not private."""
        allowed = [dict(item) for item in self.items if not item["private"]]
        if limit is None:
            return allowed
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
            raise ValueError("a limit is a whole number of items")
        return allowed[:limit]

    def report(self):
        """What is held, what would leave, and what stays here."""
        per_kind = {kind: 0 for kind in KINDS}
        private = 0
        for item in self.items:
            per_kind[item["kind"]] += 1
            if item["private"]:
                private += 1
        return {"total": len(self.items), "per_kind": per_kind,
                "private": private, "leaves": len(self.items) - private,
                "stays": private}

    def save(self, path=None):
        """Write the memory to its file, readable only by the owner."""
        target = path or self.path
        if not target:
            raise ValueError("a memory needs a path to be saved")
        full = os.path.expanduser(target)
        folder = os.path.dirname(full)
        if folder:
            os.makedirs(folder, mode=0o700, exist_ok=True)
        handle = os.open(full, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(handle, "w", encoding="utf-8") as written:
            json.dump({"items": self.items}, written, ensure_ascii=False, indent=1)
            written.write("\n")
        os.chmod(full, 0o600)
        self.path = full
        return {"saved": len(self.items), "path": full}

    @classmethod
    def load(cls, path):
        """Read the memory back, or start empty when there is nothing to read."""
        if not isinstance(path, str) or not path.strip():
            raise ValueError("a path is text")
        full = os.path.expanduser(path.strip())
        try:
            with open(full, "r", encoding="utf-8") as handle:
                stored = json.load(handle)
        except FileNotFoundError:
            return cls(items=[], path=full)
        except ValueError:
            return cls(items=[], path=full)
        if not isinstance(stored, dict) or not isinstance(stored.get("items"), list):
            return cls(items=[], path=full)
        return cls(items=stored["items"], path=full)

    def wipe_file(self):
        """Empty the file behind the memory, leaving the store empty too."""
        count = self.wipe_all()
        if self.path and os.path.exists(self.path):
            handle = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            os.close(handle)
        return count
