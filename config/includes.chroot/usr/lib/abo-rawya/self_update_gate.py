"""The cap on self-update, on its own: the owner's word, and nothing less.

`self_update_plan` builds the order. This module is the cap itself, separate so
that no other path can quietly skip it: the system never updates itself on its
own initiative, the word has to name the version, a non-stable channel has to be
named too, a downgrade is refused, and a word that was already used for that
version cannot be replayed.

Four rules hold:

* The system's own decision is never enough: no word means no update.
* The word names the version exactly, and for a beta or experimental channel it
  names the channel as well, because a test build is a different promise.
* Going backwards is refused here: a rollback is its own path, not an update.
* A word already spent on that version is refused, so one approval cannot be
  replayed into a second update.
"""
import update_manifest

STABLE = "stable"
CHANNELS = tuple(update_manifest.CHANNELS)

BAD_REQUEST = "بوابة التحديث الذاتي محتاجة طلب."
NO_WORD = "مفيش كلمة من المالك، فمفيش تحديث للنفس."
WRONG_WORD = "الكلمة «{}» مش بتسمّي النسخة «{}»."
CHANNEL_NOT_NAMED = "قناة «{}» محتاجة إن الكلمة تسمّي القناة كمان."
BAD_CHANNEL = "القناة «{}» مش معروفة."
DOWNGRADE = "النسخة «{}» مش أحدث من «{}» — الرجوع ليه مساره، مش تحديث."
REPLAYED = "الكلمة دي استُخدمت قبل كده على النسخة «{}»."
ALLOWED = "التحديث الذاتي مسموح بكلمة المالك على النسخة «{}»."


def _word_text(word):
    return word.strip() if isinstance(word, str) else ""


def gate(request):
    """May this self-update start on the owner's word, and why not."""
    if not isinstance(request, dict):
        raise ValueError(BAD_REQUEST)
    version = str(request.get("version") or "").strip()
    channel = str(request.get("channel") or STABLE).strip().lower()
    word = _word_text(request.get("owner_word"))
    if channel not in CHANNELS:
        return _refused(BAD_CHANNEL.format(channel), version, channel)
    if not word:
        return _refused(NO_WORD, version, channel)
    expected = version if channel == STABLE else "{} {}".format(version, channel)
    if word != expected:
        if version and word.startswith(version) and channel != STABLE:
            return _refused(CHANNEL_NOT_NAMED.format(channel), version, channel)
        return _refused(WRONG_WORD.format(word, version), version, channel)
    current = str(request.get("current") or "").strip()
    if current and _older(version, current):
        return _refused(DOWNGRADE.format(version, current), version, channel)
    used = [str(item).strip() for item in request.get("used_words") or []]
    if word in used:
        return _refused(REPLAYED.format(version), version, channel)
    return {
        "allowed": True,
        "version": version,
        "channel": channel,
        "word": word,
        "reasons": [],
        "needs_owner_word": True,
        "line": ALLOWED.format(version),
    }


def _numbers(text):
    parts = []
    for piece in str(text).split("."):
        try:
            parts.append(int(piece))
        except ValueError:
            return None
    return parts


def _older(target, current):
    """True when target is an older version than current."""
    left = _numbers(target)
    right = _numbers(current)
    if left is None or right is None:
        return False
    width = max(len(left), len(right))
    left += [0] * (width - len(left))
    right += [0] * (width - len(right))
    return left < right


def _refused(reason, version="", channel=STABLE):
    return {"allowed": False, "version": version, "channel": channel, "word": "",
            "reasons": [reason], "needs_owner_word": True, "line": reason}


def describe(answer):
    """One Arabic line for the panel."""
    if not isinstance(answer, dict):
        raise ValueError(BAD_REQUEST)
    return answer.get("line") or NO_WORD


def is_allowed(answer):
    """True only for a self-update the owner's word actually named."""
    return isinstance(answer, dict) and answer.get("allowed") is True


def cap_line():
    """The cap as one line, for anything that asks what the rule is."""
    return NO_WORD
