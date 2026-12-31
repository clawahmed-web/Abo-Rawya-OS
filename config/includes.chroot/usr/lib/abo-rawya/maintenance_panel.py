"""The maintenance screen, as data the window can draw.

Every other module in this section answers a question: is there a fault, where,
why, what would repair it, did it work. This one puts those answers in one
screen the owner can read: a headline, a few rows, and buttons that only do what
the app can actually do — show the report, copy it, close. It never offers a
button that promises to fix something, because a screen cannot promise that.

Four rules hold:

* The screen adds no facts: every row comes from an answer that already exists,
  and a missing answer becomes "not known", not a blank.
* A row has a state, and unknown is its own state: a source that was not read is
  not shown as fine.
* Buttons are view and copy only. A label that offers to repair, restart or
  install is refused, because the screen cannot do it.
* Nothing here draws, reads or repairs: it returns the screen as data.
"""
TITLE = "الصيانة"

OK = "ok"
ATTENTION = "attention"
PROBLEM = "problem"
UNKNOWN = "unknown"
STATES = (OK, ATTENTION, PROBLEM, UNKNOWN)
STATE_LABELS = {OK: "تمام", ATTENTION: "محتاج نظرة", PROBLEM: "عطل", UNKNOWN: "مش معروف"}

SHOW_REPORT = "show_report"
COPY_REPORT = "copy_report"
CLOSE = "close"
BUTTON_LABELS = {SHOW_REPORT: "اعرض التقرير", COPY_REPORT: "انسخ التقرير", CLOSE: "اقفل"}
FORBIDDEN_WORDS = ("أصلح", "اصلح", "شغّل", "شغل", "ثبّت", "ثبت", "نزّل", "نزل", "امسح", "احذف")

BAD_INPUT = "الشاشة محتاجة نتايج الصيانة."

ROW_VERDICT = "الحكم"
ROW_FAULTS = "عدد الأعطال"
ROW_PLACES = "الأماكن المعروفة"
ROW_CAUSES = "الأسباب المعروفة"
ROW_UNKNOWN = "اللي مش معروف"
ROW_ATTEMPTS = "آخر محاولة"
ROW_STOPPED = "حالة الوقف"

NO_FAULT = "مفيش عطل ظاهر."
NO_REPORT = "مفيش تقرير جاهز."
NO_ATTEMPTS = "مفيش محاولة إصلاح."
NOT_STOPPED = "الحلقة شغالة."


def _row(label, value, state):
    return {"label": label, "value": value, "state": state, "state_label": STATE_LABELS[state]}


def _faults(detection):
    return list((detection or {}).get("faults") or [])


def build(detection=None, location=None, causes=None, report=None, attempts=None):
    """One screen, from the answers that already exist."""
    if detection is None and location is None and causes is None and report is None:
        raise ValueError(BAD_INPUT)
    detection = detection or {}
    faults = _faults(detection)
    counts = (report or {}).get("counts") or {}
    places = (location or {}).get("locations") or []
    known_places = [item for item in places if item.get("located")]
    named_causes = [item for item in (causes or {}).get("causes") or []
                    if item.get("confidence") not in (None, "", "unknown")]
    unknown_total = (len((detection or {}).get("gaps") or [])
                     + int(counts.get("unknown") or 0)
                     + len((location or {}).get("unread") or []))

    rows = [
        _row(ROW_VERDICT, (detection or {}).get("line") or NO_FAULT,
             PROBLEM if faults else (UNKNOWN if unknown_total else OK)),
        _row(ROW_FAULTS, str(len(faults)), PROBLEM if faults else OK),
        _row(ROW_PLACES, "{}/{}".format(len(known_places), len(faults)),
             OK if faults and len(known_places) == len(faults) else (ATTENTION if faults else OK)),
        _row(ROW_CAUSES, "{}/{}".format(len(named_causes), len(faults)),
             OK if faults and len(named_causes) == len(faults) else (ATTENTION if faults else OK)),
        _row(ROW_UNKNOWN, str(unknown_total), UNKNOWN if unknown_total else OK),
    ]

    if attempts is not None:
        last = (attempts.get("attempts") or [None])[-1] if isinstance(attempts, dict) else None
        if isinstance(last, dict):
            rows.append(_row(ROW_ATTEMPTS, "{} — {}".format(last.get("action", ""), last.get("verdict", "")),
                             PROBLEM if last.get("verdict") == "failed" else OK))
        else:
            rows.append(_row(ROW_ATTEMPTS, NO_ATTEMPTS, OK))
        stopped = bool(attempts.get("stopped")) if isinstance(attempts, dict) else False
        rows.append(_row(ROW_STOPPED, NOT_STOPPED if not stopped else "واقفة بعد فشلين", PROBLEM if stopped else OK))

    buttons = [
        {"id": SHOW_REPORT, "label": BUTTON_LABELS[SHOW_REPORT], "enabled": bool(report)},
        {"id": COPY_REPORT, "label": BUTTON_LABELS[COPY_REPORT], "enabled": bool(report)},
        {"id": CLOSE, "label": BUTTON_LABELS[CLOSE], "enabled": True},
    ]
    headline = (report or {}).get("headline") or (detection or {}).get("line") or NO_REPORT
    worst = PROBLEM if faults else (UNKNOWN if unknown_total else OK)
    return {
        "title": TITLE,
        "headline": headline,
        "state": worst,
        "state_label": STATE_LABELS[worst],
        "rows": rows,
        "buttons": buttons,
        "height_hint": 120 + 28 * len(rows),
        "line": "{} — {}".format(STATE_LABELS[worst], headline),
    }


def describe(panel):
    """One Arabic line for a notification."""
    if not isinstance(panel, dict) or "rows" not in panel:
        raise ValueError(BAD_INPUT)
    return panel["line"]


def check_button(button):
    """A button may show or copy or close; it may never promise a repair."""
    if not isinstance(button, dict):
        raise ValueError(BAD_INPUT)
    label = str(button.get("label") or "")
    if any(word in label for word in FORBIDDEN_WORDS):
        return {"ok": False, "reason": "الزر ب يوعد بإصلاح، والشاشة مش بتصلّح."}
    if button.get("id") not in BUTTON_LABELS:
        return {"ok": False, "reason": "الزر مش من أزرار الشاشة."}
    return {"ok": True, "reason": ""}


def is_problem(panel):
    """True only when the screen says there is a fault."""
    return isinstance(panel, dict) and panel.get("state") == PROBLEM
