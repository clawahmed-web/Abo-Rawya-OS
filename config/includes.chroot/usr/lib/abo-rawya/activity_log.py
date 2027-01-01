"""The activity log page: what this machine really did, read back from the trail.

The trail belongs to `audit_log` - the append-only file where every action that
changed a file or a consent is written, each line carrying the digest of the line
before it. This page keeps no list of its own and remembers nothing about the
session: if the trail is empty, the page says the trail is empty, because an
activity log that invents entries is worse than no log at all.

It also says whether the chain still verifies. A trail that has been edited is
worth knowing about before anything else on the page is believed.
"""
import audit_log

DEFAULT_LANGUAGE = "en"
DEFAULT_LIMIT = 100
MAX_DETAIL = 140

LABELS = {
    "en": {
        "title": "Activity log",
        "empty": "Nothing has been recorded on this machine yet.",
        "source": "Read from the append-only trail on this machine, newest first.",
        "chain_ok": "The trail verifies: {} entries, each linked to the one before it.",
        "chain_broken": "The trail does not verify: {}",
        "chain_unknown": "There is no trail to check yet.",
        "count": "{} entries",
        "count_one": "One entry",
        "no_detail": "-",
        "seq": "No. {}",
        "limit_note": "Showing the newest {} of {}.",
    },
    "ar": {
        "title": "سجل النشاط",
        "empty": "لسه مفيش حاجة اتسجلت على الجهاز ده.",
        "source": "بيتقري من السجل اللي بيتراكم على الجهاز ده، الأحدث الأول.",
        "chain_ok": "السجل سليم: {} قيد، كل واحد مربوط باللي قبله.",
        "chain_broken": "السجل مش سليم: {}",
        "chain_unknown": "لسه مفيش سجل أصلًا علشان يتفحص.",
        "count": "{} قيود",
        "count_one": "قيد واحد",
        "no_detail": "-",
        "seq": "رقم {}",
        "limit_note": "بيتعرض آخر {} من {}.",
    },
}

CHAIN_STATES = ("ok", "broken", "unknown")


def language_of(language):
    if language not in LABELS:
        raise ValueError("a language is one of " + ", ".join(LABELS))
    return language


def words(language=DEFAULT_LANGUAGE):
    return LABELS[language_of(language)]


def _short(value, limit=MAX_DETAIL):
    text = value if isinstance(value, str) else str(value)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def detail_of(details):
    """The entry's details as one readable line, or a dash when there are none."""
    if not isinstance(details, dict) or not details:
        return ""
    parts = []
    for key in sorted(details):
        parts.append("{} {}".format(key, _short(details[key])))
    return _short(" · ".join(parts))


def rows(entries, language=DEFAULT_LANGUAGE, limit=DEFAULT_LIMIT):
    """The entries as the page shows them: newest first, at most `limit` of them.

    The trail is written oldest first, so the newest entries are at the end. A
    limit on the read would return the oldest ones, which is the opposite of what
    a log the user opens wants to see.
    """
    if not isinstance(entries, (list, tuple)):
        raise ValueError("entries are a list")
    if type(limit) is not int or limit < 1:
        raise ValueError("a limit is a whole number above zero")
    said = words(language)
    shown = []
    for entry in list(entries)[-limit:][::-1]:
        if not isinstance(entry, dict):
            continue
        shown.append({
            "seq": entry.get("seq"),
            "at": entry.get("at") or "",
            "action": _short(entry.get("action") or "", 64),
            "detail": detail_of(entry.get("details")) or said["no_detail"],
        })
    return shown


def _count_line(count, total, said):
    if count == total:
        return said["count_one"] if count == 1 else said["count"].format(count)
    return said["limit_note"].format(count, total)


def _chain_line(verification, said):
    if not isinstance(verification, dict):
        raise ValueError("a verification is a mapping")
    state = verification.get("state")
    if state not in CHAIN_STATES:
        raise ValueError("a verification state is one of " + ", ".join(CHAIN_STATES))
    if state == "ok":
        return said["chain_ok"].format(verification.get("entries", 0))
    if state == "broken":
        return said["chain_broken"].format(
            verification.get("reason") or said["chain_broken"].format(""))
    return said["chain_unknown"]


def screen(entries=None, verification=None, language=DEFAULT_LANGUAGE, limit=DEFAULT_LIMIT):
    """The page as data: the entries, how many there are, and whether the trail holds."""
    said = words(language)
    if entries is None:
        entries = audit_log.read_entries()
    if verification is None:
        verification = audit_log.verify()
    shown = rows(entries, language, limit)
    total = len(entries)
    # The chain is checked before the page is built: a verification the page
    # cannot read is a programming mistake, and it must not reach the screen.
    chain_line = _chain_line(verification, said)
    return {
        "title": said["title"],
        "rows": shown,
        "total": total,
        "count_line": _count_line(len(shown), total, said),
        "chain_state": verification["state"],
        "chain_line": chain_line,
        "empty_line": "" if total else said["empty"],
        "source": said["source"],
    }
