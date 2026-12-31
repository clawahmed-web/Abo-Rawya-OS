"""The fault report the owner reads and forwards, in Arabic.

`fault_detector`, `fault_locator` and `fault_cause` produce structured answers.
This module turns them into one page a person reads: what happened, where,
why, what is still unknown, and what the safe next step is. It adds no facts of
its own. Every line comes from one of those three answers or from the caller's
timestamp.

Four rules hold:

* Nothing is invented: a fault with no place says the place is unknown, and a
  fault with no cause says the cause is unknown. The report never fills those
  gaps to look complete.
* What is unknown is its own section, so it cannot be read as success.
* Anything that looks like a secret is dropped before the text is assembled,
  because this page is meant to be sent to the owner.
* No repair is proposed as done: the report says a repair needs the owner's
  word, and lists read-only steps only.
"""
import re

TITLE = "تقرير عطل — أبو راوي أو إس"
NO_FAULT = "مفيش عطل في اللقطة دي."
UNKNOWN_PLACE = "المكان مش معروف."
UNKNOWN_CAUSE = "السبب مش معروف."
NEEDS_OWNER = "أي إصلاح بيتنفّذ بعد كلمتك، مش قبلها."
NOTHING_NEEDED = "مفيش حاجة محتاجة كلمتك دلوقتي."
SCRUBBED = "[سطر فيه بيانات حساسة اتشال]"

SECRET_MARKERS = ("password", "passwd", "token", "secret", "authorization",
                  "api_key", "apikey", "private key")

BAD_DETECTION = "التقرير محتاج نتيجة من fault_detector."

SECTION_FAULT = "العطل"
SECTION_UNKNOWN = "اللي مش معروف"
SECTION_SAFE = "الخطوات الآمنة"
SECTION_OWNER = "اللي محتاج كلمتك"


def scrub(text):
    """Drop any line that looks like it carries a secret."""
    lines = []
    for line in str(text).splitlines():
        low = line.lower()
        if any(marker in low for marker in SECRET_MARKERS):
            lines.append(SCRUBBED)
        else:
            lines.append(line)
    return "\n".join(lines)


def _places_by_index(location, faults):
    locations = (location or {}).get("locations") or []
    if len(locations) == len(faults):
        return list(locations)
    known = {item.get("component"): item for item in locations if isinstance(item, dict)}
    return [known.get(item.get("component") or "", {}) for item in faults]


def _causes_by_component(causes):
    items = (causes or {}).get("causes") or []
    return {item.get("component") or "": item for item in items if isinstance(item, dict)}


def _entry(fault, place, why):
    component = fault.get("component") or ""
    where = place.get("where") or UNKNOWN_PLACE
    reason = fault.get("reason") or ""
    cause_text = why.get("cause") or UNKNOWN_CAUSE
    label = why.get("label") or ""
    step = why.get("next_step") or ""
    lines = [
        "المكوّن: {}".format(component),
        "المكان: {}".format(where),
        "السبب: {}{}".format(cause_text, " (ثقة: {})".format(label) if label else ""),
    ]
    if reason:
        lines.insert(1, "اللي ظهر: {}".format(reason))
    if step:
        lines.append("الخطوة الآمنة: {}".format(step))
    return {
        "component": component,
        "where": where,
        "reason": reason,
        "cause": cause_text,
        "confidence": why.get("confidence") or "",
        "next_step": step,
        "lines": [scrub(line) for line in lines],
    }


def build(detection, location=None, causes=None, when=""):
    """One report, from the three answers that already exist."""
    if not isinstance(detection, dict):
        raise ValueError(BAD_DETECTION)
    faults = detection.get("faults") or []
    places = _places_by_index(location, faults)
    cause_map = _causes_by_component(causes)
    entries = [_entry(fault, places[index] if index < len(places) else {},
                      cause_map.get(fault.get("component") or "", {}))
               for index, fault in enumerate(faults)]
    gaps = list(detection.get("gaps") or []) + list((location or {}).get("unread") or [])
    unplaced = [item for item in (location or {}).get("unplaced") or [] if item.get("component")]
    unnamed = [item for item in (causes or {}).get("unnamed") or [] if item.get("component")]
    unknown = [scrub("مصدر مش مقروء: {}".format(gap)) for gap in gaps]
    unknown += [scrub("مكان مش معروف: {}".format(item["component"])) for item in unplaced]
    unknown += [scrub("سبب مش معروف: {}".format(item["component"])) for item in unnamed]
    steps = []
    for entry in entries:
        if entry["next_step"] and entry["next_step"] not in steps:
            steps.append(entry["next_step"])
    headline = NO_FAULT if not entries else "فيه {} عطل، {} منهم مكانهم معروف.".format(
        len(entries), sum(1 for entry in entries if entry["where"] != UNKNOWN_PLACE))
    report = {
        "title": TITLE,
        "when": when,
        "headline": headline,
        "entries": entries,
        "unknown": unknown,
        "steps": steps,
        "needs_owner": bool(entries),
        "counts": {
            "faults": len(entries),
            "placed": sum(1 for entry in entries if entry["where"] != UNKNOWN_PLACE),
            "caused": sum(1 for entry in entries if entry["cause"] != UNKNOWN_CAUSE),
            "unknown": len(unknown),
        },
    }
    report["text"] = render(report)
    report["forward_line"] = forward_line(report)
    return report


def render(report):
    """The plain Arabic page, ready to read or send."""
    lines = [report["title"]]
    if report.get("when"):
        lines.append("الوقت: {}".format(report["when"]))
    lines.append("")
    lines.append(report["headline"])
    for index, entry in enumerate(report["entries"], start=1):
        lines.append("")
        lines.append("{}) {}".format(index, entry["component"]))
        lines.extend("   " + line for line in entry["lines"])
    lines.append("")
    lines.append("{}:".format(SECTION_UNKNOWN))
    if report["unknown"]:
        lines.extend("- " + item for item in report["unknown"])
    else:
        lines.append("- مفيش فجوة معروفة.")
    lines.append("")
    lines.append("{}:".format(SECTION_SAFE))
    if report["steps"]:
        lines.extend("- " + step for step in report["steps"])
    else:
        lines.append("- مفيش خطوة مطلوبة.")
    lines.append("")
    lines.append("{}:".format(SECTION_OWNER))
    lines.append("- " + (NEEDS_OWNER if report["needs_owner"] else NOTHING_NEEDED))
    return "\n".join(lines)


def forward_line(report):
    """One line for a chat message."""
    counts = report["counts"]
    if not counts["faults"]:
        if counts["unknown"]:
            return "مفيش عطل ظاهر، بس فيه {} حاجة مش معروفة.".format(counts["unknown"])
        return "مفيش عطل ظاهر في آخر فحص."
    return "فيه {} عطل، {} مكانهم معروف، {} سببهم معروف، و{} حاجة مش معروفة.".format(
        counts["faults"], counts["placed"], counts["caused"], counts["unknown"])


def to_markdown(report):
    """The same report with markdown headings, for a File."""
    lines = ["# {}".format(report["title"])]
    if report.get("when"):
        lines.append("**الوقت:** {}".format(report["when"]))
    lines.append("")
    lines.append(report["headline"])
    for index, entry in enumerate(report["entries"], start=1):
        lines.append("")
        lines.append("## {}) {}".format(index, entry["component"]))
        lines.extend("* " + line.strip() for line in entry["lines"])
    lines.append("")
    lines.append("## {}".format(SECTION_UNKNOWN))
    lines.extend("* " + item for item in (report["unknown"] or ["مفيش فجوة معروفة."]))
    lines.append("")
    lines.append("## {}".format(SECTION_SAFE))
    lines.extend("* " + step for step in (report["steps"] or ["مفيش خطوة مطلوبة."]))
    lines.append("")
    lines.append("## {}".format(SECTION_OWNER))
    lines.append("* " + (NEEDS_OWNER if report["needs_owner"] else NOTHING_NEEDED))
    return "\n".join(lines)


def is_clean(report):
    """True when the text carries no secret-looking line."""
    if not isinstance(report, dict):
        return False
    return not re.search(r"|".join(re.escape(marker) for marker in SECRET_MARKERS),
                         str(report.get("text", "")).lower())
