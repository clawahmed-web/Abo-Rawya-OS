"""Find any screen or command by name. Search only: a dangerous entry asks first.

The palette owns one question: what the user typed, and which entry that is.
It never launches anything itself. `decide` answers "run" or "ask", and the
caller that owns the action does the work after a confirmed answer.
"""
from dataclasses import dataclass

# Diacritics and the letter forms people type instead of the written ones.
_MARKS = "\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670\u0640"
_FOLD = str.maketrans({
    "\u0623": "\u0627", "\u0625": "\u0627", "\u0622": "\u0627",
    "\u0649": "\u064a", "\u0629": "\u0647",
})
DANGEROUS_KINDS = ("delete", "disk", "vm", "install", "privilege", "money")


def normalize(text):
    """Fold a label or a query to what a person would compare by ear and eye."""
    if not isinstance(text, str):
        raise ValueError("Text only")
    out = "".join(ch for ch in text if ch not in _MARKS)
    return " ".join(out.translate(_FOLD).casefold().split())


@dataclass(frozen=True)
class Entry:
    """One thing the palette can find."""
    id: str
    label: str
    keywords: tuple = ()
    kind: str = "screen"
    dangerous: bool = False

    def __post_init__(self):
        if not isinstance(self.id, str) or not self.id.strip():
            raise ValueError("An entry needs an id")
        if not isinstance(self.label, str) or not self.label.strip():
            raise ValueError("An entry needs a label")
        if not isinstance(self.kind, str) or not self.kind.strip():
            raise ValueError("An entry needs a kind")
        for word in self.keywords:
            if not isinstance(word, str):
                raise ValueError("Keywords are text")

    def searchable(self):
        return (normalize(self.label), tuple(normalize(w) for w in self.keywords))


def build(entries):
    """Validate a list of entries: ids are unique, labels are not blank."""
    seen = set()
    for entry in entries:
        if not isinstance(entry, Entry):
            raise ValueError("Only entries are indexed")
        if entry.id in seen:
            raise ValueError("Two entries share one id: " + entry.id)
        seen.add(entry.id)
    return tuple(entries)


def from_hub_apps(apps):
    """Read the hub's own app list instead of keeping a second copy of it."""
    if not isinstance(apps, dict):
        raise ValueError("The hub hands over its mapping")
    entries = []
    for name in apps:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("The hub list holds a nameless app")
        entries.append(Entry("app:" + name.strip().lower(), name.strip(), (name.strip().lower(),), "app"))
    return build(entries)


def _score(entry, query):
    label, words = entry.searchable()
    if label == query:
        return 0
    if label.startswith(query):
        return 1
    if any(word.startswith(query) for word in label.split()):
        return 2
    if query in label:
        return 3
    if any(query in word for word in words):
        return 4
    return None


def search(entries, query, limit=8):
    """Ranked matches for what was typed; an empty query keeps the given order."""
    if type(limit) is not int or limit < 1:
        raise ValueError("A limit is a positive whole number")
    if not isinstance(query, str):
        raise ValueError("A query is text")
    folded = normalize(query)
    if not folded:
        return list(entries[:limit])
    scored = []
    for entry in entries:
        rank = _score(entry, folded)
        if rank is not None:
            scored.append((rank, len(entry.label), entry.id, entry))
    scored.sort(key=lambda row: (row[0], row[1], row[2]))
    return [row[3] for row in scored[:limit]]


def decide(entry, confirmed=False):
    """Say whether the caller may run this now. The palette runs nothing."""
    if not isinstance(entry, Entry):
        raise ValueError("Only entries are decided")
    if entry.dangerous or entry.kind in DANGEROUS_KINDS:
        return "run" if confirmed is True else "ask"
    return "run"
