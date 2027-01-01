"""What a notification looks like on the bar, and when it may interrupt.

The desktop already has a notification service; this file does not claim it. It
answers the smaller question the bar needs: which notifications are worth
showing, how they read in one line, and whether one of them may interrupt what
the owner is doing. Interrupting is the expensive part, so it is allowed only
for a critical notification, and never while the owner asked for quiet.
"""
from dataclasses import dataclass, field

URGENCIES = ("low", "normal", "critical")
TONES = {"low": "ok", "normal": "accent", "critical": "bad"}
MAX_LINE = 70


@dataclass(frozen=True)
class Notification:
    app: str
    summary: str
    body: str = ""
    urgency: str = "normal"
    replaces_id: int = 0
    actions: tuple = field(default_factory=tuple)

    def __post_init__(self):
        for name in ("app", "summary", "body"):
            if not isinstance(getattr(self, name), str):
                raise ValueError("A notification's text is text")
        if not self.app.strip() or not self.summary.strip():
            raise ValueError("A notification needs an app and a summary")
        if self.urgency not in URGENCIES:
            raise ValueError("Unknown urgency")
        if type(self.replaces_id) is not int or self.replaces_id < 0:
            raise ValueError("A replaces id is a whole number")
        for action in self.actions:
            if not isinstance(action, str):
                raise ValueError("Actions are text")


def line(notification, most=MAX_LINE):
    """One line for the bar: the app, then the summary, cut only when it must be."""
    if not isinstance(notification, Notification):
        raise ValueError("A line belongs to a notification")
    if type(most) is not int or most <= 0:
        raise ValueError("A length is a positive whole number")
    text = notification.app.strip() + ": " + notification.summary.strip()
    if len(text) <= most:
        return text
    return text[:max(1, most - 1)].rstrip() + "…"


def tone(notification):
    """How loud the bar draws it."""
    if not isinstance(notification, Notification):
        raise ValueError("A tone belongs to a notification")
    return TONES[notification.urgency]


def keep(notifications, limit=5):
    """The newest few, one per app and summary, newest first."""
    if not isinstance(notifications, (list, tuple)):
        raise ValueError("Notifications are a list")
    if type(limit) is not int or limit <= 0:
        raise ValueError("A limit is a positive whole number")
    seen = set()
    kept = []
    for notification in notifications:
        if not isinstance(notification, Notification):
            raise ValueError("Only notifications are kept")
        key = (notification.app.strip().lower(), notification.summary.strip().lower())
        if key in seen:
            continue
        seen.add(key)
        kept.append(notification)
    return tuple(kept[-limit:][::-1])


def may_interrupt(notification, quiet=False):
    """Only a critical notification may interrupt, and never during quiet."""
    if not isinstance(notification, Notification):
        raise ValueError("A notification decides this")
    if type(quiet) is not bool:
        raise ValueError("Quiet is yes or no")
    if quiet:
        return False
    return notification.urgency == "critical"


def replaces(notification, open_ids):
    """Whether this notification replaces one that is already on the bar."""
    if not isinstance(notification, Notification):
        raise ValueError("A notification decides this")
    if not isinstance(open_ids, (list, tuple, set)):
        raise ValueError("Open ids are a collection")
    return notification.replaces_id in open_ids
