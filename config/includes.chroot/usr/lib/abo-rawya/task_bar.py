"""What the floating bar says: which pills, which numbers, which card.

The ring and the tone answer the same question — how close is this reading to a
problem — so they can never disagree. For memory, the processor and the disk
that pressure is the share used; for the battery it is the share gone. The
number written on the capsule is the number a person asked for (free space, or
charge left), which is why the capsule also carries its own name.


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
# The word for a reading the machine did not give. It is a word like any other, so
# it follows the interface language instead of always coming out Arabic.
UNKNOWN = "غير معروف"


def unknown(language=None):
    return labels(language)["unknown"]

# Monday first, because `datetime.weekday()` counts from Monday.
WEEKDAYS = ("الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد")
WEEKDAYS_EN = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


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
        return unknown()
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError("A size is a number")
    if value < 0:
        raise ValueError("A size is not negative")
    return (str(int(round(value))) if value >= 100 else str(round(float(value), 1))) + " GB"


def rate(bytes_per_second):
    """A speed the way a person reads it: KB/s or MB/s, never a raw byte count."""
    if bytes_per_second is None:
        return unknown()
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
    """A whole percentage, with the sign the language writes it with."""
    if value is None:
        return unknown()
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError("A percentage is a number")
    if not 0 <= value <= 100:
        raise ValueError("A percentage is between zero and a hundred")
    return str(int(round(value))) + labels()["percent"]


# A disk fills up faster than memory and has less room to recover, so its limits
# are not the memory limits: the same 85% is comfortable for memory and late for
# a disk that is nearly full.
LIMITS = {"memory": (70, 85), "cpu": (70, 85), "disk": (80, 90),
          "battery": (70, 90), "brightness": (0, 101), "network": (0, 101)}


def tone_for(value, warn=70, bad=85):
    """The tone of a used-percentage: ok below warn, a warning below bad, then bad.

    The number the tone is made from is always the share *used*, never the share
    free, so a healthy machine can never be drawn as a broken one.
    """
    if value is None:
        return ACCENT
    if type(warn) is not int or type(bad) is not int or not 0 <= warn < bad:
        raise ValueError("Limits are two whole numbers, warn below bad")
    if value >= bad:
        return BAD
    if value >= warn:
        return WARN
    return OK


def tone_of(kind, used_percent):
    """The tone for one kind of reading, with that kind's own limits."""
    if kind not in LIMITS:
        raise ValueError("Unknown kind")
    warn, bad = LIMITS[kind]
    return tone_for(used_percent, warn, bad)


def share_for(value):
    """The ring's fill: the same percentage, as a share of one."""
    if value is None:
        return 0.0
    return max(0.0, min(1.0, float(value) / 100.0))


# The bar's own words, in both languages. The interface opens in English and
# Arabic is a choice, so every word here comes from one table picked by language.
LABELS = {
    # The caption describes the thing it sits next to, so it agrees with it: the
    # memory is feminine (فاضية) and the disk is masculine (فاضي). One word for
    # both would be wrong on one of them.
    "en": {"memory": "Memory", "cpu": "CPU", "disk": "Disk", "network": "Network",
           "free": "free", "memory_free": "free", "disk_free": "free",
           "used": "used", "clock": "Clock", "unknown": "Unknown", "percent": "%",
           "not_read": "not read"},
    "ar": {"memory": "الذاكرة", "cpu": "المعالج", "disk": "القرص", "network": "الشبكة",
           "free": "فاضي", "memory_free": "فاضية", "disk_free": "فاضي",
           "used": "مستخدم", "clock": "الساعة", "unknown": "غير معروف", "percent": "٪",
           "not_read": "مش مقروء"},
}


def labels(language=None):
    """The bar's words for the language in use."""
    if language is None:
        try:
            import localization
            language = localization.load_language()
        except Exception:
            language = "en"
    return LABELS.get(language, LABELS["en"])


def memory_pill(free_gb, used_percent):
    words = labels()
    return Pill("memory", words["memory"], gb(free_gb), tone_of("memory", used_percent),
                share_for(used_percent), caption=words["memory_free"])


def cpu_pill(used_percent):
    """The processor, always with a reading: a number, or the reason there is none."""
    words = labels()
    value = percent(used_percent) if used_percent is not None else words["not_read"]
    return Pill("cpu", words["cpu"], value, tone_of("cpu", used_percent),
                share_for(used_percent), caption=words["used"])


def disk_pill(free_gb, used_percent):
    words = labels()
    return Pill("disk", words["disk"], gb(free_gb), tone_of("disk", used_percent),
                share_for(used_percent), caption=words["disk_free"])


def network_pill(down_bps, up_bps):
    """Down and up in one capsule, each with an arrow so nobody has to guess."""
    down = "↓ " + rate(down_bps) if down_bps is not None else ""
    up = "↑ " + rate(up_bps) if up_bps is not None else ""
    return Pill("network", labels()["network"], down, ACCENT, 0.0, caption=up)


def battery_pill(percent_left, charging=None):
    """The battery, with the tone of what is left and a caption that says charging."""
    caption = "بيتشحن" if charging else "بطارية"
    pressure = None if percent_left is None else 100 - percent_left
    return Pill("battery", "البطارية", percent(percent_left), tone_of("battery", pressure),
                share_for(pressure), caption=caption)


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
    """Weekday, day of the month, then the clock, in the language in use."""
    for attribute in ("weekday", "day", "hour", "minute"):
        if not hasattr(moment, attribute):
            raise ValueError("A clock reads a time")
    import app_chrome
    english = labels() is LABELS["en"]
    days = WEEKDAYS_EN if english else WEEKDAYS
    return (days[moment.weekday()] + " " + str(moment.day) + " · "
            + app_chrome.clock_text(moment))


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
        title = labels()["network"]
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
    missing = unknown()
    return title, tuple(row for row in rows if row[1] != missing) or (("القراءة", missing),)


CORE = ("memory", "cpu", "disk")


def fit(pills, room, widths, gap=9):
    """Which capsules fit: the core three stay, the rest go from the end.

    A capsule is never squeezed — a half-cut number is worse than a capsule that
    is not there. The caller shows how many were left out.
    """
    if not isinstance(pills, (list, tuple)) or not isinstance(widths, (list, tuple)):
        raise ValueError("Capsules and their widths are lists")
    if len(pills) != len(widths):
        raise ValueError("Every capsule needs its width")
    if type(room) is not int or room <= 0:
        raise ValueError("Room is a positive whole number")
    if type(gap) is not int or gap < 0:
        raise ValueError("A gap is a whole number of pixels")
    if not all(isinstance(width, int) and width > 0 for width in widths):
        raise ValueError("A width is a positive whole number")
    kept = [pill.id for pill in pills]
    hidden = 0
    total = sum(widths) + gap * max(0, len(widths) - 1)
    while total > room and len(kept) > len(CORE):
        index = len(kept) - 1
        total -= widths[index] + gap
        kept.pop()
        hidden += 1
    return tuple(kept), hidden
