"""The maintenance report the owner reads and forwards.

`fault_report` writes the page for one fault. This one writes the page for the
whole maintenance state: what the machine looks like, what faults exist, what
repairs were attempted, where the self-update stands, and what needs the owner's
word. It adds no facts of its own — every line comes from an answer that already
exists, and a missing answer is written as missing.

Four rules hold:

* A section that has no answer says so; it is never dropped to look clean.
* What is unknown gets its own line, so it cannot be read as success.
* Secret-looking lines are dropped before the page is assembled, because this
  page is meant to be sent.
* Nothing claims a repair happened unless the ledger says so, and the owner's
  word is named as the thing every repair waits for.
"""
import fault_report

TITLE = "تقرير الصيانة — أبو راوي أو إس"
NO_FAULT = "مفيش عطل ظاهر."
NO_REPAIRS = "مفيش محاولة إصلاح مسجّلة."
NO_UPDATE = "مفيش تحديث ذاتي مطلوب."
NOTHING_UNKNOWN = "مفيش فجوة معروفة."
OWNER_LINE = "أي إصلاح أو تحديث للنفس بيتنفّذ بكلمتك، مش بقرار النظام."
NOTHING_FOR_OWNER = "مفيش حاجة محتاجة كلمتك دلوقتي."

SECTION_STATE = "حالة الجهاز"
SECTION_FAULTS = "الأعطال"
SECTION_REPAIRS = "الإصلاحات"
SECTION_UPDATE = "التحديث الذاتي"
SECTION_UNKNOWN = "اللي مش معروف"
SECTION_OWNER = "اللي محتاج كلمتك"

BAD_INPUT = "التقرير محتاج نتيجة كاشف على الأقل."


def _fault_lines(faults, places, cause_map):
    lines = []
    for fault in faults:
        component = fault.get("component") or ""
        place = places.get(component) or {}
        why = cause_map.get(component) or {}
        parts = ["{}: {}".format(component, fault.get("reason") or "")]
        parts.append("المكان: {}".format(place.get("where") or "مش معروف"))
        parts.append("السبب: {}".format(why.get("cause") or "مش معروف"))
        if why.get("label"):
            parts.append("الثقة: {}".format(why["label"]))
        lines.append(fault_report.scrub(" — ".join(parts)))
    return lines


def _repair_lines(ledger, attempts):
    lines = []
    if isinstance(ledger, dict):
        count = len(ledger.get("entries") or [])
        if count:
            lines.append("عدد المحاولات المسجّلة: {}".format(count))
            last = (ledger.get("entries") or [])[-1] or {}
            lines.append("آخر سطر: {} — {}".format(last.get("action", ""), last.get("verdict", "")))
        else:
            lines.append(NO_REPAIRS)
    else:
        lines.append(NO_REPAIRS)
    if isinstance(attempts, dict) and attempts.get("stopped"):
        lines.append("الحلقة واقفة بعد فشلين على «{}».".format(attempts.get("stopped_on") or "فعل"))
    return [fault_report.scrub(line) for line in lines]


def _update_lines(update):
    if not isinstance(update, dict):
        return [NO_UPDATE]
    line = update.get("line") or ""
    return [fault_report.scrub(line)] if line else [NO_UPDATE]


def build(detection=None, location=None, causes=None, ledger=None, attempts=None, update=None, when=""):
    """One page for the whole maintenance state."""
    if not isinstance(detection, dict):
        raise ValueError(BAD_INPUT)
    faults = list(detection.get("faults") or [])
    places = {item.get("component"): item for item in (location or {}).get("locations") or []
              if isinstance(item, dict)}
    cause_map = {item.get("component"): item for item in (causes or {}).get("causes") or []
                 if isinstance(item, dict)}
    gaps = list(detection.get("gaps") or []) + list((location or {}).get("unread") or [])
    unknown = [fault_report.scrub("مصدر مش مقروء: {}".format(gap)) for gap in gaps]
    unknown += [fault_report.scrub("مكان مش معروف: {}".format(item.get("component")))
                for item in (location or {}).get("unplaced") or [] if item.get("component")]
    unknown += [fault_report.scrub("سبب مش معروف: {}".format(item.get("component")))
                for item in (causes or {}).get("unnamed") or [] if item.get("component")]

    sections = [
        {"heading": SECTION_STATE, "lines": [detection.get("line") or NO_FAULT]},
        {"heading": SECTION_FAULTS, "lines": _fault_lines(faults, places, cause_map) or [NO_FAULT]},
        {"heading": SECTION_REPAIRS, "lines": _repair_lines(ledger, attempts)},
        {"heading": SECTION_UPDATE, "lines": _update_lines(update)},
        {"heading": SECTION_UNKNOWN, "lines": unknown or [NOTHING_UNKNOWN]},
    ]
    needs_owner = bool(faults) or bool(unknown) or isinstance(update, dict)
    sections.append({"heading": SECTION_OWNER,
                     "lines": [OWNER_LINE if needs_owner else NOTHING_FOR_OWNER]})
    report = {
        "title": TITLE,
        "when": when,
        "headline": NO_FAULT if not faults else "فيه {} عطل، و{} حاجة مش معروفة.".format(len(faults), len(unknown)),
        "sections": sections,
        "needs_owner": needs_owner,
        "counts": {"faults": len(faults), "unknown": len(unknown),
                   "repairs": len(((ledger or {}).get("entries") or []) if isinstance(ledger, dict) else [])},
    }
    report["text"] = render(report)
    report["markdown"] = to_markdown(report)
    report["forward_line"] = forward_line(report)
    return report


def render(report):
    """The plain Arabic page, ready to read or send."""
    lines = [report["title"]]
    if report.get("when"):
        lines.append("الوقت: {}".format(report["when"]))
    lines.append("")
    lines.append(report["headline"])
    for section in report["sections"]:
        lines.append("")
        lines.append("{}:".format(section["heading"]))
        lines.extend("- " + line for line in section["lines"])
    return "\n".join(lines)


def to_markdown(report):
    """The same page with markdown headings, for a File."""
    lines = ["# {}".format(report["title"])]
    if report.get("when"):
        lines.append("**الوقت:** {}".format(report["when"]))
    lines.append("")
    lines.append(report["headline"])
    for section in report["sections"]:
        lines.append("")
        lines.append("## {}".format(section["heading"]))
        lines.extend("* " + line for line in section["lines"])
    return "\n".join(lines)


def forward_line(report):
    """One line for a chat message."""
    counts = report["counts"]
    if not counts["faults"]:
        if counts["unknown"]:
            return "مفيش عطل ظاهر، و{} حاجة مش معروفة.".format(counts["unknown"])
        return "مفيش عطل ظاهر، ومفيش حاجة مش معروفة."
    return "{} عطل، {} حاجة مش معروفة، و{} محاولة إصلاح مسجّلة.".format(
        counts["faults"], counts["unknown"], counts["repairs"])


def describe(report):
    """One Arabic line for the panel."""
    if not isinstance(report, dict) or "sections" not in report:
        raise ValueError(BAD_INPUT)
    return report["headline"]


def is_clean(report):
    """True when the page carries no secret-looking line."""
    if not isinstance(report, dict):
        return False
    text = str(report.get("text", "")).lower()
    return not any(marker in text for marker in fault_report.SECRET_MARKERS)
