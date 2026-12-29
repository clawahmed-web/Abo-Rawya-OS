"""The conversation the owner has with the engine.

A conversation is the turns so far plus the rule that keeps it small enough to
send. Every model has a context window and every call costs tokens, so this
module trims from the oldest end, never from the newest question, and keeps the
system line where it was.

It sends nothing itself: `ask()` is handed the engine call, exactly as
`engine_client.ask` is, so the conversation can be tested with a stub and the
real path stays in one place. When the engine stops, the owner's question stays
in the conversation and no answer is invented for it.
"""
ROLES = ("user", "assistant")
MAX_CHARS = 6000
MAX_TURNS = 40


def _text(value, what, limit=4000):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("{} is text".format(what))
    trimmed = value.strip()
    if len(trimmed) > limit:
        raise ValueError("{} is too long".format(what))
    return trimmed


class Conversation(object):
    """Turns in order, trimmed to what may be sent, and nothing invented."""

    def __init__(self, system=None, max_chars=MAX_CHARS, max_turns=MAX_TURNS):
        if isinstance(max_chars, bool) or not isinstance(max_chars, int) or max_chars < 200:
            raise ValueError("a character limit is a whole number of at least 200")
        if isinstance(max_turns, bool) or not isinstance(max_turns, int) or max_turns < 1:
            raise ValueError("a turn limit is a whole number above nothing")
        self.system = _text(system, "the system line") if system else ""
        self.max_chars = max_chars
        self.max_turns = max_turns
        self.turns = []

    def add(self, role, text):
        """Keep one turn, and hand it back."""
        if role not in ROLES:
            raise ValueError("a turn is from {} or from {}".format(*ROLES))
        turn = {"role": role, "content": _text(text, "a turn")}
        self.turns.append(turn)
        return dict(turn)

    def clear(self):
        """Forget the conversation, and say how many turns went."""
        count = len(self.turns)
        self.turns = []
        return count

    def last_question(self):
        for turn in reversed(self.turns):
            if turn["role"] == "user":
                return turn["content"]
        return ""

    def _too_big(self, turns):
        total = sum(len(turn["content"]) for turn in turns)
        return len(turns) > self.max_turns or total > self.max_chars

    def messages(self):
        """What may be sent: the system line, then the newest turns that fit."""
        kept = list(self.turns)
        while kept and self._too_big(kept):
            # Drop the oldest turn, but never the newest question.
            if len(kept) == 1:
                break
            kept = kept[1:]
        sent = []
        if self.system:
            sent.append({"role": "system", "content": self.system})
        sent.extend(dict(turn) for turn in kept)
        return sent

    def ask(self, question, engine_ask, **kwargs):
        """Ask the engine one question, keeping what was said and what came back.

        `engine_ask` is called as `engine_ask(messages, **kwargs)` and answers a
        mapping with `ok` and either `text` or a `reason`.
        """
        if not callable(engine_ask):
            raise ValueError("the engine call is a function")
        asked = self.add("user", question)
        answer = engine_ask(self.messages(), **kwargs)
        if not isinstance(answer, dict):
            raise ValueError("the engine call answers with a mapping")
        if not answer.get("ok"):
            return {"ok": False, "reason": str(answer.get("reason") or "engine_stopped"),
                    "text": "", "question": asked["content"],
                    "message": str(answer.get("message") or ""), "spent": 0}
        kept = self.add("assistant", answer.get("text") or "")
        return {"ok": True, "reason": "answered", "text": kept["content"],
                "question": asked["content"], "message": "",
                "spent": answer.get("spent") or 0}

    def history(self, limit=None):
        """The turns for the panel, oldest first."""
        if limit is None:
            return [dict(turn) for turn in self.turns]
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
            raise ValueError("a limit is a whole number of turns")
        return [dict(turn) for turn in self.turns[-limit:]] if limit else []

    def report(self):
        """What the conversation holds, and what a send would carry."""
        sending = self.messages()
        return {"turns": len(self.turns), "sending": len(sending),
                "characters": sum(len(turn["content"]) for turn in sending),
                "limit": self.max_chars, "has_system": bool(self.system)}
