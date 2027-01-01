"""What a button press on the download panel does to the download.

`download_panel` says which buttons the owner may press. This module is the other
direction: a press comes in, and the record moves the way that button says — or the
press is refused, because the button was not on the panel.

The rules, and they are the whole design:

* A press is accepted only when the panel offers that button for this record. A
  stray press from a stale window cannot open a file the panel never offered.
* Open is the owner's answer, so it goes through `download_flow.answer` and keeps its
  one-way-out rule. Refusing an allowed file is the owner changing his mind, which is
  recorded as a decline: the record moves to refused and cannot open again.
* Asking for a scan does not scan anything and does not move the record forward: it
  adds a step and leaves the download waiting, because only a verdict moves it.
* Dismiss and wait change nothing but the step list.
* Nothing here opens, scans or downloads anything.
"""
import download_flow as flow
import download_panel as panel

NOT_OFFERED = "الزرار «{}» مش معروض على الحالة «{}»."
BAD_ACTION = "الإجراء لازم يكون نص."
SCAN_REQUESTED = "طلب فحص «{}»."
DISMISSED = "«{}» اتقفل من غير فتح."
WAITED = "«{}» لسه مستني."


def _action(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(BAD_ACTION)
    return value.strip()


def offered(record, action):
    """True when the panel offers this button for this record."""
    cleaned = _action(action)
    return any(button["action"] == cleaned for button in panel.buttons(record))


def _stepped(record, step, reason):
    moved = dict(record)
    moved["steps"] = list(record.get("steps") or ()) + [step]
    moved["reason"] = reason
    return moved


def _declined(record, name):
    declined = dict(record)
    declined["state"] = flow.REFUSED
    declined["steps"] = list(record.get("steps") or ()) + ["owner:no"]
    declined["reason"] = flow.REFUSED_LINE.format(name)
    return declined


def press(record, action):
    """Apply one button press, or refuse it because it was not offered."""
    cleaned = _action(action)
    if not offered(record, cleaned):
        raise ValueError(NOT_OFFERED.format(cleaned, panel.state_label(record)))
    name = record.get("name")
    if cleaned == panel.OPEN:
        return flow.answer(record, True)
    if cleaned == panel.REFUSE:
        if flow.state_of(record) == flow.ALLOWED:
            return _declined(record, name)
        return flow.answer(record, False)
    if cleaned == panel.SCAN:
        return _stepped(record, "scan:requested", SCAN_REQUESTED.format(name))
    if cleaned == panel.DISMISS:
        return _stepped(record, "dismissed", DISMISSED.format(name))
    return _stepped(record, "waited", WAITED.format(name))


def open_after_scan(record, verdict):
    """The scanner's answer arriving: the verdict moves the record, not the press."""
    return flow.attach_verdict(record, verdict)
