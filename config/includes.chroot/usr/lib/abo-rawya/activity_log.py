"""The activity log page: what this machine really did, read back from the trail.

The trail belongs to `audit_log` - the append-only file where every action that
changed a file or a consent is written, each line carrying the digest of the line
before it. This page keeps no list of its own and remembers nothing about the
session: if the trail is empty, the page says the trail is empty, because an
activity log that invents entries is worse than no log at all.

It also says whether the chain still verifies. A trail that has been edited is
worth knowing about before anything else on the page is believed.
"""
import datetime

import audit_log

DEFAULT_LANGUAGE = "en"
DEFAULT_LIMIT = 100
MAX_DETAIL = 140

LABELS = {
    "en": {
        "title": "Activity log",
        "empty": "Nothing has been recorded on this machine yet.",
        "source": "Read from the append-only trail on this machine, newest first.",
        "chain_ok": "The trail verifies: {}, each linked to the one before it.",
        "chain_one": "The trail verifies: one entry.",
        "chain_broken": "The trail does not verify: {}",
        "chain_unknown": "There is no trail to check yet.",
        "count": "{} entries",
        "count_one": "One entry",
        "count_none": "No entries",
        "count_one_phrase": "One entry",
        "count_two": "Two entries",
        "count_few": "{} entries",
        "count_many": "{} entries",
        "no_detail": "-",
        "seq": "No. {}",
        "limit_note": "Showing the newest {} of {}.",
        "am": "AM", "pm": "PM",
    },
    "ar": {
        "title": "سجل النشاط",
        "empty": "لسه مفيش حاجة اتسجلت على الجهاز ده.",
        "source": "بيتقري من السجل اللي بيتراكم على الجهاز ده، الأحدث الأول.",
        "chain_ok": "السجل سليم: {}، كل واحد مربوط باللي قبله.",
        "chain_one": "السجل سليم: قيد واحد.",
        "chain_broken": "السجل مش سليم: {}",
        "chain_unknown": "لسه مفيش سجل أصلًا علشان يتفحص.",
        "count": "{} قيود",
        "count_one": "قيد واحد",
        "count_none": "مفيش قيود",
        "count_one_phrase": "قيد واحد",
        "count_two": "قيدين",
        "count_few": "{} قيود",
        "count_many": "{} قيدًا",
        "no_detail": "-",
        "seq": "رقم {}",
        "limit_note": "بيتعرض آخر {} من {}.",
        "am": "ص", "pm": "م",
    },
}

CHAIN_STATES = ("ok", "broken", "unknown")

# An action name and a detail key are words on the screen, so the Arabic page says
# them in Arabic. A name nobody wrote a word for is shown as it was recorded: a
# made-up translation would hide which action the trail actually holds.
ACTION_NAMES = {
    "file.trash": "نقل لسلة المهملات",
    "file.restore": "استرجاع ملف",
    "consent.grant": "منح إذن",
    "consent.revoke": "سحب إذن",
    "settings.change": "تغيير إعداد",
    "package.install": "تثبيت برنامج",
    "package.remove": "إزالة برنامج",
}
KEY_NAMES = {
    "path": "المسار",
    "app": "التطبيق",
    "scope": "النطاق",
    "key": "الإعداد",
    "value": "القيمة",
    "package": "البرنامج",
    "source": "المصدر",
    "note": "ملاحظة",
}

# A value recorded by the machine is Latin text: a path, a code, a package name.
# Inside an Arabic line the bidi algorithm moves its punctuation - a leading "/"
# jumps to the end and the path reads wrong. Isolation pins the value to its own
# direction so it is drawn exactly as it was stored.
ISOLATE_OPEN = "\u2066"
ISOLATE_CLOSE = "\u2069"


def isolate(text):
    """Wrap a recorded value so an Arabic line cannot reorder it."""
    return ISOLATE_OPEN + str(text) + ISOLATE_CLOSE


MONTHS_AR = ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر")
MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep",
             "Oct", "Nov", "Dec")


def language_of(language):
    if language not in LABELS:
        raise ValueError("a language is one of " + ", ".join(LABELS))
    return language


def words(language=DEFAULT_LANGUAGE):
    return LABELS[language_of(language)]


def display_time(at, language=DEFAULT_LANGUAGE):
    """The entry's time as a person reads it: local, no seconds, no Z.

    The trail records UTC because that is what an audit needs; a row on a screen
    needs the time on the clock in front of the person reading it. A value that
    cannot be read is shown as it was written rather than guessed at.
    """
    said = words(language)
    try:
        moment = datetime.datetime.strptime(str(at), "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return str(at or "")
    local = moment.replace(tzinfo=datetime.timezone.utc).astimezone()
    hour = local.hour % 12 or 12
    suffix = said["am"] if local.hour < 12 else said["pm"]
    if language == "ar":
        return "{} {} {}، {}:{:02d} {}".format(local.day, MONTHS_AR[local.month - 1],
                                               local.year, hour, local.minute, suffix)
    return "{} {}, {}, {}:{:02d} {}".format(MONTHS_EN[local.month - 1], local.day,
                                            local.year, hour, local.minute, suffix)


def action_name(action, language=DEFAULT_LANGUAGE):
    """The action in the page's language, or exactly what the trail recorded."""
    if language == "ar":
        return ACTION_NAMES.get(action, action)
    return action


def _short(value, limit=MAX_DETAIL):
    text = value if isinstance(value, str) else str(value)
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def detail_of(details, language=DEFAULT_LANGUAGE):
    """The entry's details as one readable line, or a dash when there are none.

    The keys are words on the screen, so they follow the language; the values are
    what was recorded - a path stays a path.
    """
    if not isinstance(details, dict) or not details:
        return ""
    said_language = language_of(language)
    parts = []
    for key in sorted(details):
        name = KEY_NAMES.get(key, key) if said_language == "ar" else key
        value = _short(details[key])
        if said_language == "ar":
            value = isolate(value)
        parts.append("{} {}".format(name, value))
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
        action = entry.get("action") or ""
        shown.append({
            "seq": entry.get("seq"),
            "at": display_time(entry.get("at"), language),
            "at_raw": entry.get("at") or "",
            "action": _short(action_name(action, language), 64),
            "action_raw": action,
            "detail": detail_of(entry.get("details"), language) or said["no_detail"],
        })
    return shown


def counted(count, language=DEFAULT_LANGUAGE):
    """A count as Arabic counts it: none, one, two, three to ten, then the singular.

    Arabic has a form per range, and a page that writes "11 قيود" is wrong in a way
    every reader sees. English has two forms, and zero reads better as "no".
    """
    said = words(language)
    if count == 0:
        return said["count_none"]
    if count == 1:
        return said["count_one_phrase"]
    if count == 2:
        return said["count_two"]
    if 3 <= count <= 10:
        return said["count_few"].format(count)
    return said["count_many"].format(count)


def _count_line(count, total, said, language):
    if count == total:
        return counted(count, language)
    return said["limit_note"].format(count, total)


def _chain_line(verification, said, language):
    if not isinstance(verification, dict):
        raise ValueError("a verification is a mapping")
    state = verification.get("state")
    if state not in CHAIN_STATES:
        raise ValueError("a verification state is one of " + ", ".join(CHAIN_STATES))
    if state == "ok":
        # The count is a sentence in both languages: "1 entries" and "1 قيد" are
        # both wrong, and the second one survived a fix once already.
        count = verification.get("entries", 0)
        if count == 1:
            return said["chain_one"]
        return said["chain_ok"].format(counted(count, language))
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
    chain_line = _chain_line(verification, said, language)
    return {
        "title": said["title"],
        "rows": shown,
        "total": total,
        "count_line": _count_line(len(shown), total, said, language),
        "chain_state": verification["state"],
        "chain_line": chain_line,
        "empty_line": "" if total else said["empty"],
        "source": said["source"],
    }
