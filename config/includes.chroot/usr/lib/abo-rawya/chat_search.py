"""Finding an old line in the conversation, on this machine.

The history of the chat lives on the owner's disk. When he asks what was said
about something, the answer comes from that store and nowhere else — the
question and the history do not leave the machine to be searched.

Four rules hold:

* Arabic is read the way people type it. The diacritics, the tatweel, the
  different shapes of alef, the ى that is typed for ي and the ة that is typed
  for ه do not decide whether a line matches.
* A line matches only when every word of the query is in it. One word in and
  one word missing is not a hit.
* The best line comes first: more of the query, then more hits inside the
  line, then the newer line.
* The answer carries the line around the match, not the whole history, and
  says where the search ran.

Nothing here opens a socket, reads a file or searches the web.
"""
import re

DEFAULT_LIMIT = 20
MAX_LIMIT = 50
MAX_WORDS = 24
WINDOW = 6

EMPTY_QUERY = "اكتب كلمة تدور عليها."
BAD_QUERY = "البحث محتاج كلمة نص."
BAD_LINE = "السطر في المحادثة محتاج نص."
BAD_LIMIT = "عدد النتايج لازم يكون رقم بين ١ و٥٠."

_TASHKEEL = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]")
_SPACE = re.compile(r"\s+")

_LETTERS = {
    "\u0623": "\u0627", "\u0625": "\u0627", "\u0622": "\u0627", "\u0671": "\u0627",
    "\u0649": "\u064a", "\u0629": "\u0647", "\u0624": "\u0648", "\u0626": "\u064a",
}


def _clean(value, what):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(what)
    return value.strip()


def normalize(text):
    """The same word typed in different ways comes out the same."""
    if not isinstance(text, str):
        raise ValueError(BAD_QUERY)
    lowered = text.lower()
    bare = _TASHKEEL.sub("", lowered).replace("\u0640", "")
    swapped = "".join(_LETTERS.get(ch, ch) for ch in bare)
    return _SPACE.sub(" ", swapped).strip()


def words(text):
    """The words of a text, normalized, with the empties dropped."""
    return [word for word in normalize(text).split(" ") if word]


def _line(message, position):
    if not isinstance(message, dict):
        raise ValueError(BAD_LINE)
    text = _clean(message.get("text"), BAD_LINE)
    return {
        "id": message.get("id") or position,
        "role": message.get("role") or "",
        "text": text,
        "ts": message.get("ts") or "",
    }


def _limit(value):
    if value is None:
        return DEFAULT_LIMIT
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(BAD_LIMIT)
    if value < 1 or value > MAX_LIMIT:
        raise ValueError(BAD_LIMIT)
    return value


def _window(text, wanted):
    """The words around the first match, with the cut marked."""
    parts = text.split()
    start = 0
    for index, part in enumerate(parts):
        if any(word in normalize(part) for word in wanted):
            start = index
            break
    first = max(0, start - WINDOW)
    last = min(len(parts), start + WINDOW + 1)
    kept = " ".join(parts[first:last])
    if first > 0:
        kept = "… " + kept
    if last < len(parts):
        kept = kept + " …"
    return kept


def _hits(text, wanted):
    normalized = normalize(text)
    return sum(normalized.count(word) for word in wanted)


def find(messages, query, limit=None):
    """The lines that carry every word of the query, best first."""
    asked = words(_clean(query, EMPTY_QUERY)) if query else []
    if not asked:
        raise ValueError(EMPTY_QUERY)
    if len(asked) > MAX_WORDS:
        raise ValueError(BAD_QUERY)
    if not isinstance(messages, (list, tuple)):
        raise ValueError(BAD_LINE)
    wanted = []
    for word in asked:
        if word not in wanted:
            wanted.append(word)

    found = []
    for position, message in enumerate(messages):
        line = _line(message, position)
        normalized = normalize(line["text"])
        if not all(word in normalized for word in wanted):
            continue
        found.append({
            "id": line["id"],
            "role": line["role"],
            "ts": line["ts"],
            "score": [len(wanted), _hits(line["text"], wanted)],
            "snippet": _window(line["text"], wanted),
        })

    found.sort(key=lambda hit: (hit["score"][0], hit["score"][1], hit["ts"]), reverse=True)
    capped = _limit(limit)
    kept = found[:capped]
    return {
        "query": " ".join(asked),
        "words": wanted,
        "hits": kept,
        "count": len(found),
        "shown": len(kept),
        "cut": len(found) > len(kept),
        "local": True,
        "line": describe(len(found), kept),
    }


def describe(count, hits):
    """One Arabic line for the panel."""
    if not count:
        return "مفيش رسالة على الجهاز فيها الكلام ده كله."
    if count == 1:
        return "لقيت رسالة واحدة."
    if count > len(hits):
        return "لقيت {} رسالة، بأول {} منهم.".format(count, len(hits))
    return "لقيت {} رسالة.".format(count)
