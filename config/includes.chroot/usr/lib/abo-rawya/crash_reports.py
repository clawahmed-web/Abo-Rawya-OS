"""Crash reports that stay on the machine until the owner says otherwise.

A program crashes. The useful facts are what crashed, which version, the message
and a short stack. The dangerous facts are the ones that slip into those strings:
the owner's home path, his user name, and anything that looks like a key.

So a report is redacted before it is written, not before it is sent: the file on
the disk already carries no home path and no token. Sharing to any service is off
by default and needs a yes for that exact report; nothing here reaches a network.
"""
import json
import os
import re
import time
import uuid

LIMIT = 50
MAX_MESSAGE = 2000
MAX_STACK = 8000
STACK_LINES = 20
REMOVED = "[محذوف]"
SHARING_OFF = "المشاركة مقفولة، ومفيش حاجة بتتبعت من غير موافقتك على التقرير ده."
TOKEN_HINTS = ("token", "password", "secret", "api_key", "apikey", "authorization")

# A long run of characters with no spaces is treated as a possible key.
LONG_RUN = re.compile(r"[A-Za-z0-9_\-\.]{24,}")
BEARER = re.compile(r"(?i)\b(bearer|basic)\s+[A-Za-z0-9_\-\.=]+")
KEY_VALUE = re.compile(r"(?i)\b(token|password|secret|api[_-]?key)\s*[=:]\s*\S+")
HOME_PATH = re.compile(r"(/home/[^/\s:]+|/root|/Users/[^/\s:]+)")


def _text(value, what, limit):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("{} is text".format(what))
    trimmed = value.strip()
    if len(trimmed) > limit:
        raise ValueError("{} is too long".format(what))
    return trimmed


def redact(text, home=""):
    """Take the home path, the user name and anything key-like out of a string."""
    if not isinstance(text, str):
        raise ValueError("a report line is text")
    removed = 0
    cleaned = text
    if home:
        if not isinstance(home, str):
            raise ValueError("a home path is text")
        stripped = home.rstrip("/")
        if stripped and stripped in cleaned:
            removed += cleaned.count(stripped)
            cleaned = cleaned.replace(stripped, "~")
    found_home = HOME_PATH.findall(cleaned)
    if found_home:
        removed += len(found_home)
        cleaned = HOME_PATH.sub("~", cleaned)
    for pattern in (BEARER, KEY_VALUE):
        hits = pattern.findall(cleaned)
        if hits:
            removed += len(hits)
            cleaned = pattern.sub(REMOVED, cleaned)
    runs = [run for run in LONG_RUN.findall(cleaned)]
    if runs:
        removed += len(runs)
        cleaned = LONG_RUN.sub(REMOVED, cleaned)
    return cleaned, removed


def stack_lines(stack):
    """The first lines of a stack, because the rest is noise."""
    if not isinstance(stack, str):
        raise ValueError("a stack is text")
    lines = [line for line in stack.splitlines() if line.strip()]
    return lines[:STACK_LINES]


def record(app, version, message, stack="", home="", when=None):
    """One redacted crash record, ready to be written."""
    if not isinstance(app, str) or not app.strip():
        raise ValueError("an app is text")
    if not isinstance(version, str) or not version.strip():
        raise ValueError("a version is text")
    body, body_removed = redact(_text(message, "a message", MAX_MESSAGE), home)
    kept_lines = stack_lines(_text(stack, "a stack", MAX_STACK))
    redacted_lines = []
    stack_removed = 0
    for line in kept_lines:
        cleaned, count = redact(line, home)
        redacted_lines.append(cleaned)
        stack_removed += count
    return {"id": uuid.uuid4().hex[:12],
            "app": app.strip(),
            "version": version.strip(),
            "message": body,
            "stack": redacted_lines,
            "removed": body_removed + stack_removed,
            "when": when or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "shared": False}


class Store(object):
    """The reports kept on this machine, and the rules around sending one."""

    def __init__(self, path, reports=None, limit=LIMIT):
        if not isinstance(path, str) or not path.strip():
            raise ValueError("a store needs a path")
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("a limit is a whole number above nothing")
        self.path = os.path.expanduser(path.strip())
        self.limit = limit
        self.reports = list(reports or [])

    def add(self, report):
        """Keep one report, dropping the oldest when the store is full."""
        if not isinstance(report, dict):
            raise ValueError("a report is a mapping")
        for field in ("id", "app", "version", "message", "stack", "removed", "when"):
            if field not in report:
                raise ValueError("a report carries {}".format(field))
        self.reports.append(dict(report))
        dropped = 0
        while len(self.reports) > self.limit:
            self.reports.pop(0)
            dropped += 1
        return {"kept": len(self.reports), "dropped": dropped}

    def ids(self):
        return [report["id"] for report in self.reports]

    def get(self, report_id):
        for report in self.reports:
            if report["id"] == report_id:
                return dict(report)
        raise KeyError(report_id)

    def remove(self, report_id):
        before = len(self.reports)
        self.reports = [report for report in self.reports if report["id"] != report_id]
        return len(self.reports) < before

    def clear(self):
        count = len(self.reports)
        self.reports = []
        return count

    def share(self, report_id, consent=False):
        """What would be sent, and only after a yes for this exact report."""
        if not isinstance(consent, bool):
            raise ValueError("consent is on, or it is off")
        report = self.get(report_id)
        if not consent:
            return {"ok": False, "reason": "no_consent", "message": SHARING_OFF,
                    "text": ""}
        text = "{} {} — {}\n{}".format(report["app"], report["version"],
                                       report["when"], report["message"])
        if report["stack"]:
            text += "\n" + "\n".join(report["stack"])
        for kept in self.reports:
            if kept["id"] == report_id:
                kept["shared"] = True
        return {"ok": True, "reason": "shared", "message": "", "text": text,
                "removed": report["removed"]}

    def report(self):
        """What the panel shows: how many reports, how much was taken out, sharing."""
        removed = sum(report.get("removed") or 0 for report in self.reports)
        shared = len([report for report in self.reports if report.get("shared")])
        return {"kept": len(self.reports), "limit": self.limit, "removed": removed,
                "shared": shared, "sharing": "off", "path": self.path}

    def save(self):
        """Write the reports, readable only by their owner."""
        folder = os.path.dirname(self.path)
        if folder:
            os.makedirs(folder, mode=0o700, exist_ok=True)
        handle = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(handle, "w", encoding="utf-8") as written:
            json.dump({"reports": self.reports}, written, ensure_ascii=False, indent=1)
            written.write("\n")
        os.chmod(self.path, 0o600)
        return {"saved": len(self.reports), "path": self.path}

    @classmethod
    def load(cls, path, limit=LIMIT):
        """Read the reports back, or start empty when there is nothing to read."""
        if not isinstance(path, str) or not path.strip():
            raise ValueError("a store needs a path")
        full = os.path.expanduser(path.strip())
        try:
            with open(full, "r", encoding="utf-8") as handle:
                stored = json.load(handle)
        except FileNotFoundError:
            return cls(full, limit=limit)
        except ValueError:
            return cls(full, limit=limit)
        if not isinstance(stored, dict) or not isinstance(stored.get("reports"), list):
            return cls(full, limit=limit)
        return cls(full, stored["reports"], limit=limit)
