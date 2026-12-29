"""The first time the system starts: a short line of questions, and no password.

The owner sits in front of a new machine. Setup asks the few things the system
cannot guess, in a fixed order, and refuses to finish while a required one is
still unanswered.

What it never does: it never asks for a password and never stores one. The account
step records only that the owner set a password himself, in the place that owns
it; a password offered to this module is refused rather than quietly kept.

What it also does not do: it downloads nothing and chooses no model. The engine
step records the choice the owner already made and says plainly that the engine
cannot answer until its keys exist.
"""
LANGUAGES = ("ar", "en")
KEYBOARDS = ("ar", "us", "uk", "de", "fr")
NETWORK = ("wired", "wifi", "later")
STEPS = (
    {"id": "language", "required": True},
    {"id": "region", "required": True},
    {"id": "keyboard", "required": True},
    {"id": "network", "required": True},
    {"id": "account", "required": True},
    {"id": "privacy", "required": True},
    {"id": "engine", "required": False},
)
STEP_IDS = tuple(step["id"] for step in STEPS)
SECRET_KEYS = ("password", "passphrase", "pin", "secret", "token")
DEFAULT_PRIVACY = {"telemetry": False, "crash_reports": False}
PASSWORD_REFUSAL = "الإعداد مابيسألش عن كلمة سر ومابيحفظهاش؛ كلمة السر بتتكتب في مكانها هي."


def _timezone(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a region is text")
    trimmed = value.strip()
    if "/" not in trimmed or len(trimmed) > 60:
        raise ValueError("a region is a name like Africa/Cairo")
    area, city = trimmed.split("/", 1)
    if not area.replace("_", "").isalpha() or not city.replace("_", "").isalpha():
        raise ValueError("a region is a name like Africa/Cairo")
    return trimmed


def _no_secrets(value):
    if isinstance(value, dict):
        for key in value:
            if str(key).lower() in SECRET_KEYS:
                raise ValueError(PASSWORD_REFUSAL)
    return value


def validate(step, value):
    """Check one answer, and hand back the cleaned value."""
    if step not in STEP_IDS:
        raise ValueError("{} is not a step of the setup".format(step))
    _no_secrets(value)
    if step == "language":
        if value not in LANGUAGES:
            raise ValueError("a language is one of {}".format(", ".join(LANGUAGES)))
        return value
    if step == "region":
        return _timezone(value)
    if step == "keyboard":
        if value not in KEYBOARDS:
            raise ValueError("a keyboard is one of {}".format(", ".join(KEYBOARDS)))
        return value
    if step == "network":
        if value not in NETWORK:
            raise ValueError("a network answer is one of {}".format(", ".join(NETWORK)))
        return value
    if step == "account":
        if not isinstance(value, dict) or value.get("set") is not True:
            raise ValueError("the account step records that the owner set a password")
        return {"set": True}
    if step == "privacy":
        if not isinstance(value, dict):
            raise ValueError("privacy answers are a mapping")
        cleaned = dict(DEFAULT_PRIVACY)
        for key in ("telemetry", "crash_reports"):
            if key in value:
                if not isinstance(value[key], bool):
                    raise ValueError("{} is on, or it is off".format(key))
                cleaned[key] = value[key]
        return cleaned
    if step == "engine":
        if not isinstance(value, dict):
            raise ValueError("the engine answer is a mapping")
        choice = value.get("choice")
        if not isinstance(choice, str) or not choice.strip():
            raise ValueError("the engine choice is text")
        return {"choice": choice.strip(), "ready": False,
                "note": "المحرك مابيردش لحد ما مفاتيح حسابه تتحط."}
    raise ValueError("{} is not a step of the setup".format(step))


class Setup(object):
    """The questions of a first start, answered in order, and never finished early."""

    def __init__(self, answers=None):
        self.answers = {}
        for step, value in (answers or {}).items():
            self.answer(step, value)

    def answer(self, step, value):
        """Record one answer, and hand back what was kept."""
        kept = validate(step, value)
        self.answers[step] = kept
        return kept

    def answered(self, step):
        return step in self.answers

    def missing(self):
        """The required steps nobody has answered yet."""
        return [step["id"] for step in STEPS
                if step["required"] and step["id"] not in self.answers]

    def next_step(self):
        """The next step to ask, required ones first, then the optional one."""
        for step in STEPS:
            if step["id"] not in self.answers:
                return step["id"]
        return ""

    def progress(self):
        """How far the questions got."""
        total = len(STEPS)
        done = len([step for step in STEP_IDS if step in self.answers])
        return {"answered": done, "total": total, "missing": self.missing(),
                "next": self.next_step(), "complete": not self.missing()}

    def finish(self):
        """Finish the setup, or say exactly which answers are still owed."""
        owed = self.missing()
        if owed:
            return {"finished": False, "reason": "missing_answers", "missing": owed,
                    "message": "الإعداد لسه ناقص: {}".format(", ".join(owed))}
        return {"finished": True, "reason": "finished", "missing": [],
                "summary": self.summary(), "message": ""}

    def summary(self):
        """What the panel shows once the questions are done."""
        privacy = self.answers.get("privacy", dict(DEFAULT_PRIVACY))
        engine = self.answers.get("engine", {})
        return {"language": self.answers.get("language", ""),
                "region": self.answers.get("region", ""),
                "keyboard": self.answers.get("keyboard", ""),
                "network": self.answers.get("network", ""),
                "account_set": bool(self.answers.get("account", {}).get("set")),
                "telemetry": bool(privacy.get("telemetry", False)),
                "crash_reports": bool(privacy.get("crash_reports", False)),
                "engine_choice": engine.get("choice", ""),
                "engine_ready": False,
                "password_kept": False}


def steps():
    """The questions in order, so the screen can draw them before anything is asked."""
    return [dict(step) for step in STEPS]
