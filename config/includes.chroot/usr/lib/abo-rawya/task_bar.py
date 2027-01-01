"""What the floating bar says: which pills, which numbers, which card.

The numbers belong to `system_status`, which reads this machine. This file only
decides the wording, the tone and the order, so the bar never invents a figure:
a missing reading comes out as "غير معروف" and not as a zero.
"""
from dataclasses import dataclass

OK = "ok"
WARN = "warn"
BAD = "bad"
ACCENT = "accent"
TONES = (OK, WARN, BAD, ACCENT)
UNKNOWN = "غير معروف"

# Monday first, because `datetime.weekday()` counts from Monday.
WEEKDAYS = ("الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد")


@dataclass(frozen=True)
class Pill:
    """One capsule on the bar: a short label, a value, and how full its ring is."""

    id: str
    label: str
    value: str
    tone: str = ACCENT
    share: float = 0.0
    caption: str = ""

    def __post_init__(self):
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("A pill needs an id")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("A pill needs a label")
        if not isinstance(self.value, str) or not self.value.strip():
            raise ValueError("A pill needs a value")
        if not isinstance(self.caption, str):
            raise ValueError("A caption is text")
        if self.tone not in TONES:
            raise ValueError("Unknown tone")
        if not isinstance(self.share, (int, float)) or isinstance(self.share, bool):
            raise ValueError("A share is a number")
        if not 0.0 <= float(self.share) <= 1.0:
            raise ValueError("A share is between zero and one")


def gb(value):
    """A size in GB, or the honest word for a reading that is not there."""
    if value is None:
        return UNKNOWN
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError("A size is a number")
    if value < 0:
        raise ValueError("A size is not negative")
    return (str(int(round(value))) if value >= 100 else str(round(float(value), 1))) + " GB"


def percent(value):
    """A whole percentage, with the Arabic percent sign and Latin digits."""
    if value is None:
        return UNKNOWN
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError("A percentage is a number")
    if not 0 <= value <= 100:
        raise ValueError("A percentage is between zero and a hundred")
    return str(int(round(value))) + "٪"


def tone_for(value):
    """Green-ish below 80, a warning below 92, and bad above it."""
    if value is None:
        return ACCENT
    if value >= 92:
        return BAD
    if value >= 80:
        return WARN
    return OK


def share_for(value):
    """The ring's fill: the same percentage, as a share of one."""
    if value is None:
        return 0.0
    return max(0.0, min(1.0, float(value) / 100.0))


def memory_pill(free_gb, used_percent):
    return Pill("memory", "الذاكرة", gb(free_gb), tone_for(used_percent),
                share_for(used_percent), caption="فاضي")


def cpu_pill(used_percent):
    return Pill("cpu", "المعالج", percent(used_percent), tone_for(used_percent),
                share_for(used_percent), caption="مستخدم")


def disk_pill(free_gb, used_percent):
    return Pill("disk", "القرص", gb(free_gb), tone_for(used_percent),
                share_for(used_percent), caption="فاضي")


def pills(facts):
    """The three capsules, in the order the bar shows them from the right."""
    if not isinstance(facts, dict):
        raise ValueError("The bar needs the readings")
    return (
        memory_pill(facts.get("free_ram_gb"), facts.get("memory_percent")),
        cpu_pill(facts.get("cpu_percent")),
        disk_pill(facts.get("free_disk_gb"), facts.get("disk_percent")),
    )


def clock_label(moment):
    """Weekday, day of the month, then the clock: الخميس 1 · 4:29 م."""
    for attribute in ("weekday", "day", "hour", "minute"):
        if not hasattr(moment, attribute):
            raise ValueError("A clock reads a time")
    import app_chrome
    return (WEEKDAYS[moment.weekday()] + " " + str(moment.day) + " · "
            + app_chrome.clock_text(moment, arabic=False))


def card_for(pill, facts):
    """The card that opens above a pill: a title and rows of real numbers.

    Rows whose reading is missing are left out rather than filled with a zero.
    """
    if not isinstance(pill, Pill):
        raise ValueError("A card belongs to a pill")
    if not isinstance(facts, dict):
        raise ValueError("A card needs the readings")
    if pill.id == "memory":
        title = "الذاكرة"
        rows = (("فاضية", gb(facts.get("free_ram_gb"))),
                ("مستخدمة", percent(facts.get("memory_percent"))),
                ("الإجمالي", gb(facts.get("memory_total_gb"))))
    elif pill.id == "cpu":
        title = "المعالج"
        cores = facts.get("cores")
        rows = (("الاستخدام", percent(facts.get("cpu_percent"))),
                ("الأنوية", UNKNOWN if not cores else str(int(cores))))
    elif pill.id == "disk":
        title = "القرص"
        rows = (("فاضي", gb(facts.get("free_disk_gb"))),
                ("مستخدم", percent(facts.get("disk_percent"))),
                ("الإجمالي", gb(facts.get("disk_total_gb"))))
    else:
        raise ValueError("Unknown pill")
    return title, tuple(row for row in rows if row[1] != UNKNOWN) or (("القراءة", UNKNOWN),)
