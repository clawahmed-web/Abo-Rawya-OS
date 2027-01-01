"""The home page as cards: what is known, what is not, and who says so.

A card never computes a number. It names the owner that answers it, and if that
owner is missing or fails, the card says unknown with the reason instead of
showing a made-up value. Same rule as `program_status.card()`.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Card:
    """One home card: a question, the owner that answers it, and what it opens."""
    id: str
    title: str
    source: str
    action: str = ""
    dangerous: bool = False
    order: int = 0
    trouble: object = None

    def __post_init__(self):
        for name, value in (("id", self.id), ("title", self.title), ("source", self.source)):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("A card needs a " + name)
        if not isinstance(self.action, str):
            raise ValueError("A card action is text")
        if self.trouble is not None and not callable(self.trouble):
            raise ValueError("Trouble is a check, not a value")


@dataclass(frozen=True)
class CardState:
    id: str
    title: str
    source: str
    action: str
    dangerous: bool
    known: bool
    value: object = None
    reason: str = ""
    attention: bool = False


def columns_for(width, minimum=220, gap=12):
    """How many cards fit in one row, so no card is squeezed or cut off."""
    for value, name in ((width, "width"), (minimum, "minimum"), (gap, "gap")):
        if type(value) is not int or value < 0:
            raise ValueError("A " + name + " is a whole number")
    if minimum <= 0:
        raise ValueError("A minimum card width is positive")
    if width < minimum:
        return 1
    return max(1, (width + gap) // (minimum + gap))


def _unknown(card, reason):
    return CardState(card.id, card.title, card.source, card.action, card.dangerous,
                     False, None, reason, True)


def build(cards, readers):
    """Read every card from its owner. Missing or failing owners stay unknown."""
    if not isinstance(readers, dict):
        raise ValueError("Readers come as a mapping of source to callable")
    states = []
    for card in cards:
        if not isinstance(card, Card):
            raise ValueError("Only cards are read")
        reader = readers.get(card.source)
        if reader is None:
            states.append(_unknown(card, "مفيش مصدر لسه: " + card.source))
            continue
        if not callable(reader):
            raise ValueError("A reader is a callable: " + card.source)
        try:
            value = reader()
        except Exception as exc:  # the owner failed; the card says so
            states.append(_unknown(card, "المصدر " + card.source + " رجع خطأ: " + str(exc)))
            continue
        if value is None:
            states.append(_unknown(card, "المصدر " + card.source + " مرجّعش قيمة"))
            continue
        attention = bool(card.trouble(value)) if callable(card.trouble) else False
        states.append(CardState(card.id, card.title, card.source, card.action,
                                card.dangerous, True, value, "", attention))
    return tuple(sorted(states, key=lambda s: (next(c.order for c in cards if c.id == s.id), s.id)))


def attention(states):
    """What needs a look: the unknowns and the cards whose check said so."""
    return tuple(s for s in states if s.attention)


def describe(state):
    """One Arabic line per card, honest about what is missing."""
    if not state.known:
        return state.title + ": غير معروف — " + state.reason
    return state.title + ": " + str(state.value)
