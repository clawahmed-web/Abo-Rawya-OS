"""The health page: the same readings the island shows, plus a short history.

Every number here comes from `system_status`, which is the module the island reads
too. This page does not open a second source and does not keep a second opinion: a
CPU percentage that disagreed with the bar would be a defect, not a detail.

The history is what this page actually sampled while it was open: each sample is
taken at a real moment, kept in order, and dropped when it is old. It is not a log
of the machine's past - that is the activity log's job, and it says so.
"""
import time

import system_status

DEFAULT_LANGUAGE = "en"
HISTORY_LIMIT = 60

LABELS = {
    "en": {
        "title": "System health",
        "cpu": "CPU",
        "memory": "Memory",
        "disk": "Disk",
        "network": "Network",
        "uptime": "Uptime",
        "battery": "Battery",
        "free": "free",
        "used": "used",
        "down": "down",
        "up": "up",
        "history": "Sampled while this page was open: {} samples",
        "history_one": "One sample so far.",
        "no_history": "No samples yet.",
        "range": "low {} - high {}",
        "same_source": "The same module the bar reads, sampled every second.",
        "unknown": "Unknown",
        "measuring": "Measuring...",
        "chart_title": "CPU, sample by sample on this page",
        "chart_empty": "Not enough samples yet to draw a line.",
        "chart_last": "now {}",
        "charging": "charging",
        "not_charging": "on battery",
    },
    "ar": {
        "title": "صحة النظام",
        "cpu": "المعالج",
        "memory": "الذاكرة",
        "disk": "القرص",
        "network": "الشبكة",
        "uptime": "مدة التشغيل",
        "battery": "البطارية",
        "free": "فاضي",
        "used": "مستخدم",
        "down": "نزول",
        "up": "رفع",
        "history": "اتقريت {} قراءات والصفحة مفتوحة",
        "history_one": "اتقريت قراءة واحدة والصفحة مفتوحة",
        "no_history": "لسه مفيش قراءات.",
        "range": "أقل {} — أعلى {}",
        "same_source": "نفس الموديول اللي بيقرأ منه الشريط، وبيتقري كل ثانية.",
        "unknown": "غير معروف",
        "measuring": "بيتقيس...",
        "chart_title": "المعالج، قراءة ورا قراءة على الصفحة دي",
        "chart_empty": "لسه مفيش قراءات كفاية علشان يترسم خط.",
        "chart_last": "دلوقتي {}",
        "charging": "بيتشحن",
        "not_charging": "على البطارية",
    },
}

ORDER = ("cpu", "memory", "disk", "uptime")


def language_of(language):
    if language not in LABELS:
        raise ValueError("a language is one of " + ", ".join(LABELS))
    return language


def words(language=DEFAULT_LANGUAGE):
    return LABELS[language_of(language)]


class History:
    """The samples this page took, oldest first, never more than it needs."""

    def __init__(self, limit=HISTORY_LIMIT):
        if type(limit) is not int or limit < 1:
            raise ValueError("a history limit is a whole number above zero")
        self.limit = limit
        self.samples = []

    def add(self, sample, now=None):
        if not isinstance(sample, dict):
            raise ValueError("a sample is a mapping")
        stamped = dict(sample)
        stamped["at"] = float(now if now is not None else time.time())
        self.samples.append(stamped)
        if len(self.samples) > self.limit:
            del self.samples[:len(self.samples) - self.limit]
        return stamped

    def series(self, key):
        return [sample[key] for sample in self.samples
                if isinstance(sample.get(key), (int, float))]

    def stats(self, key):
        values = self.series(key)
        if not values:
            return None
        return {"low": min(values), "high": max(values),
                "mean": sum(values) / len(values), "last": values[-1],
                "count": len(values)}

    def __len__(self):
        return len(self.samples)


class Sampler:
    """One reading of the machine, with the CPU delta taken against the last one."""

    def __init__(self, status_reader=None, cpu_reader=None):
        self._status_reader = status_reader or system_status.read_status
        self._cpu_reader = cpu_reader or self._read_cpu_times
        self._previous = None

    @staticmethod
    def _read_cpu_times():
        try:
            with open("/proc/stat", "r", encoding="ascii") as handle:
                return system_status.cpu_times(handle.read())
        except OSError:
            return None

    def read(self):
        status = self._status_reader()
        times = self._cpu_reader()
        cpu = None
        if times is not None and self._previous is not None:
            cpu = system_status.cpu_percent(self._previous, times)
        if times is not None:
            self._previous = times
        disk_percent = None
        if status.disk_free_gb is not None and status.disk_total_gb:
            disk_percent = round(100 * (status.disk_total_gb - status.disk_free_gb)
                                 / status.disk_total_gb)
        return {
            "cpu_percent": cpu,
            "memory_percent": status.memory_percent,
            "memory_free_gb": status.memory_free_gb,
            "memory_total_gb": status.memory_total_gb,
            "disk_percent": disk_percent,
            "disk_free_gb": status.disk_free_gb,
            "disk_total_gb": status.disk_total_gb,
            "uptime_seconds": status.uptime_seconds,
            "battery_percent": status.battery_percent,
            "charging": status.charging,
        }


def _percent(value):
    return None if value is None else max(0, min(100, int(round(value))))


def rows(sample, language=DEFAULT_LANGUAGE, measuring=False):
    """The four readings as the page shows them, with the bar's own words.

    `measuring` is for the first moment after the page opens: a CPU percentage
    needs two moments to be a percentage, and "measuring" is truer than "unknown".
    """
    said = words(language)
    out = []
    for key in ORDER:
        if key == "cpu":
            value = sample.get("cpu_percent")
            blank = said["measuring"] if measuring and value is None else said["unknown"]
            out.append({"id": "cpu", "label": said["cpu"],
                        "value": blank if value is None
                        else "{}% {}".format(_percent(value), said["used"]),
                        "share": _percent(value)})
        elif key == "memory":
            free = sample.get("memory_free_gb")
            value = sample.get("memory_percent")
            out.append({"id": "memory", "label": said["memory"],
                        "value": said["unknown"] if value is None
                        else "{}% {}".format(_percent(value), said["used"]),
                        # The value already says unknown; repeating the word beside it
                # would read "Unknown Unknown" and say nothing twice.
                "detail": "" if free is None else "{} GB {}".format(round(float(free), 1), said["free"]),
                        "share": _percent(value)})
        elif key == "disk":
            free = sample.get("disk_free_gb")
            value = sample.get("disk_percent")
            out.append({"id": "disk", "label": said["disk"],
                        "value": said["unknown"] if value is None
                        else "{}% {}".format(_percent(value), said["used"]),
                        # The value already says unknown; repeating the word beside it
                # would read "Unknown Unknown" and say nothing twice.
                "detail": "" if free is None else "{} GB {}".format(round(float(free), 1), said["free"]),
                        "share": _percent(value)})
        else:
            up = sample.get("uptime_seconds")
            # Uptime, not the network: a rate needs two moments and the bar owns
            # that measurement. Two places computing it would disagree.
            out.append({"id": "uptime", "label": said["uptime"],
                        "value": _duration(up, language) if up is not None else said["unknown"],
                        "share": None})
    return out


def _duration(seconds, language=DEFAULT_LANGUAGE):
    hours = int(seconds) // 3600
    minutes = (int(seconds) % 3600) // 60
    return ("{} h {} m" if language_of(language) == "en" else "{} س {} د").format(hours, minutes)


def _history_line(history, said):
    """The count as a sentence: one sample is not "1 samples" and not "1 قراءات"."""
    count = len(history)
    if not count:
        return said["no_history"]
    if count == 1:
        return said["history_one"]
    return said["history"].format(count)


def chart(values, language=DEFAULT_LANGUAGE):
    """The CPU samples as a chart: its axis, its line, and the value it ends on.

    An axis that always ran 0 to 100 would flatten a machine idling at 1% into a
    line on the floor, which is what an empty box with a green line looks like.
    The axis is the range these samples really covered, and both ends of it are
    written down so the line can be read.
    """
    said = words(language)
    numbers = [float(value) for value in (values or [])
               if isinstance(value, (int, float)) and not isinstance(value, bool)]
    blank = {"title": said["chart_title"], "points": [], "has_line": False,
             "empty": said["chart_empty"], "low": None, "high": None, "last": None,
             "bounds_low": None, "bounds_high": None,
             "axis_low": "", "axis_high": "", "last_text": ""}
    if len(numbers) < 2:
        return blank
    low, high = min(numbers), max(numbers)
    if high - low < 1:
        # A flat line needs an axis with height, or it is drawn on the floor again.
        low, high = low - 1, high + 1
    return {"title": said["chart_title"], "points": numbers, "has_line": True,
            "empty": "", "bounds_low": low, "bounds_high": high,
            "low": _percent(low), "high": _percent(high),
            "last": _percent(numbers[-1]),
            "axis_low": "{}%".format(_percent(low)),
            "axis_high": "{}%".format(_percent(high)),
            "last_text": said["chart_last"].format("{}%".format(_percent(numbers[-1])))}


def screen(sample, history=None, language=DEFAULT_LANGUAGE, measuring=False):
    """The page as data: the readings, the history it really took, and where it came from."""
    said = words(language)
    history = history if history is not None else History()
    series = {key: history.stats(key) for key in ("cpu_percent", "memory_percent")}
    return {
        "title": said["title"],
        "rows": rows(sample, language, measuring),
        "history": series,
        "samples": len(history),
        "history_line": _history_line(history, said),
        "chart": chart(history.series("cpu_percent"), language),
        "source": said["same_source"],
        "battery": sample.get("battery_percent"),
        "charging": sample.get("charging"),
    }
