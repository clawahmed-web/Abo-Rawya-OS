"""What the download panel shows, and which buttons it offers.

`download_flow` records where a download stands. This module turns that record into
one panel: a title, a state line, a size line, and the buttons the owner may press
right now. The rules, and they are the whole design:

* The open button appears only for a record that is allowed to open. A record
  waiting for a scan, waiting for the owner, or refused has no open button at all.
* The default button is the safe one. While the owner is being asked, the default is
  to refuse; the file opens only when he presses open himself.
* Every state has a label in Arabic, so the panel never shows a state name the owner
  cannot read.
* Nothing here opens, scans, downloads or decides anything. It lays out the panel.
"""
import download_flow as flow

OPEN = "open"
REFUSE = "refuse"
SCAN = "scan"
WAIT = "wait"
DISMISS = "dismiss"

OPEN_LABEL = "افتحه"
REFUSE_LABEL = "شيله"
SCAN_LABEL = "افحصه"
WAIT_LABEL = "استنى"
DISMISS_LABEL = "خلاص"

STATE_LABEL = {
    flow.PENDING: "لسه مابدأش",
    flow.WAITING_SCAN: "مستني الفحص",
    flow.WAITING_OWNER: "مستني قرارك",
    flow.ALLOWED: "مسموح",
    flow.REFUSED: "مرفوض",
}

BAD_RECORD = "اللوحة محتاجة سجل تحميل."
UNKNOWN_STATE = "الحالة «{}» مش معروفة للوحة."
UNKNOWN_SIZE = "الحجم مش معروف."

_UNITS = ((1024 ** 3, "جيجا"), (1024 ** 2, "ميجا"), (1024, "كيلو"))


def _button(action, label, default=False):
    return {"action": action, "label": label, "default": default}


def _state(record):
    if not isinstance(record, dict) or "state" not in record:
        raise ValueError(BAD_RECORD)
    state = record["state"]
    if state not in STATE_LABEL:
        raise ValueError(UNKNOWN_STATE.format(state))
    return state


def size_line(size):
    """The size in words, or a plain line when it is not known."""
    if size is None:
        return UNKNOWN_SIZE
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError(UNKNOWN_SIZE)
    for limit, name in _UNITS:
        if size >= limit:
            value = size / limit
            text = "{:.1f}".format(value).rstrip("0").rstrip(".")
            return "{} {}".format(text, name)
    return "{} بايت".format(size)


def state_label(record):
    """The Arabic line for where the download stands."""
    return STATE_LABEL[_state(record)]


def buttons(record):
    """The buttons the owner may press now, in order, with the safe one default."""
    state = _state(record)
    if state == flow.ALLOWED:
        return [_button(OPEN, OPEN_LABEL, True), _button(REFUSE, REFUSE_LABEL)]
    if state == flow.WAITING_OWNER:
        return [_button(OPEN, OPEN_LABEL), _button(REFUSE, REFUSE_LABEL, True)]
    if state == flow.WAITING_SCAN:
        return [_button(SCAN, SCAN_LABEL, True)]
    if state == flow.REFUSED:
        return [_button(DISMISS, DISMISS_LABEL, True)]
    return [_button(WAIT, WAIT_LABEL, True)]


def has_open(record):
    """True only when the panel offers the open button."""
    return any(button["action"] == OPEN for button in buttons(record))


def default_action(record):
    """The action the panel's default button carries."""
    for button in buttons(record):
        if button["default"]:
            return button["action"]
    raise ValueError(BAD_RECORD)


def view(record):
    """The whole panel for one download."""
    state = _state(record)
    name = record.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValueError(BAD_RECORD)
    return {
        "title": "«{}»".format(name.strip()),
        "state": state,
        "state_label": STATE_LABEL[state],
        "size": size_line(record.get("size")),
        "reason": flow.describe(record),
        "buttons": buttons(record),
        "has_open": has_open(record),
    }
