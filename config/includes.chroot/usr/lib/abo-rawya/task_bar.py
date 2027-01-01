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


def rate(bytes_per_second):
    """A speed the way a person reads it: KB/s or MB/s, never a raw byte count."""
    if bytes_per_second is None:
        return UNKNOWN
    if not isinstance(bytes_per_second, (int, float)) or isinstance(bytes_per_second, bool):
        raise ValueError("A speed is a number")
    if bytes_per_second < 0:
        raise ValueError("A speed is not negative")
    if bytes_per_second >= 1048576:
        return str(round(bytes_per_second / 1048576, 1)) + " MB/s"
    if bytes_per_second >= 1024:
        return str(round(bytes_per_second / 1024)) + " KB/s"
    return str(int(bytes_per_second)) + " B/s"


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


def network_pill(down_bps, up_bps):
    """Down and up in one capsule: the number is the download, the caption the upload."""
    caption = "رفع " + rate(up_bps) if up_bps is not None else ""
    return Pill("network", "الشبكة", rate(down_bps), ACCENT, 0.0, caption=caption)


def battery_pill(percent_left, charging=None):
    """The battery, with the tone of what is left and a caption that says charging."""
    caption = "بيتشحن" if charging else "بطارية"
    tone = tone_for(None if percent_left is None else 100 - percent_left)
    return Pill("battery", "البطارية", percent(percent_left), tone,
                share_for(percent_left), caption=caption)


def brightness_pill(percent_up):
    """How bright the screen is, when the machine reports a backlight at all."""
    return Pill("brightness", "السطوع", percent(percent_up), ACCENT,
                share_for(percent_up), caption="إضاءة")


def pills(facts):
    """The capsules the bar shows, in order. A reading that is not there is left out."""
    if not isinstance(facts, dict):
        raise ValueError("The bar needs the readings")
    shown = [
        memory_pill(facts.get("free_ram_gb"), facts.get("memory_percent")),
        cpu_pill(facts.get("cpu_percent")),
        disk_pill(facts.get("free_disk_gb"), facts.get("disk_percent")),
    ]
    if facts.get("net_down_bps") is not None or facts.get("net_up_bps") is not None:
        shown.append(network_pill(facts.get("net_down_bps"), facts.get("net_up_bps")))
    if facts.get("battery_percent") is not None:
        shown.append(battery_pill(facts.get("battery_percent"), facts.get("charging")))
    if facts.get("brightness_percent") is not None:
        shown.append(brightness_pill(facts.get("brightness_percent")))
    return tuple(shown)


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
    elif pill.id == "network":
        title = "الشبكة"
        rows = (("نزول", rate(facts.get("net_down_bps"))),
                ("رفع", rate(facts.get("net_up_bps"))),
                ("الواجهة", str(facts.get("net_interface") or UNKNOWN)))
    elif pill.id == "battery":
        title = "البطارية"
        rows = (("المتبقي", percent(facts.get("battery_percent"))),
                ("الحالة", "بيتشحن" if facts.get("charging") else "مش بيتشحن"))
    elif pill.id == "brightness":
        title = "السطوع"
        rows = (("المستوى", percent(facts.get("brightness_percent"))),)
    elif pill.id == "disk":
        title = "القرص"
        rows = (("فاضي", gb(facts.get("free_disk_gb"))),
                ("مستخدم", percent(facts.get("disk_percent"))),
                ("الإجمالي", gb(facts.get("disk_total_gb"))))
    else:
        raise ValueError("Unknown pill")
    return title, tuple(row for row in rows if row[1] != UNKNOWN) or (("القراءة", UNKNOWN),)
