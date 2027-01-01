"""One honest state per program: installed, available, not installed or unknown.

The owner's transparency rule asks for exactly these four states for every
program and service. Nothing here is guessed from a name: dpkg answers
"installed", the local APT metadata answers "available", a package the local
metadata does not carry is "not installed", and anything the machine cannot
answer is "unknown" with the reason kept beside it instead of being flattened
into "not installed".

Read-only: no refresh, no download, no install, no removal, no sudo, no network.

The same module also builds the card the programs window shows: one program, one
field per line, and a source beside every field. A field whose value nobody can
answer is written as unknown with the reason, never filled in with a guess, and a
value that arrives without a source is refused, because a value with no source is
a guess wearing a value's clothes.
"""
import subprocess

from install_profiles import CORE, PROFILES
from package_inventory import ReviewError, installed_packages

INSTALLED = "installed"
AVAILABLE = "available"
NOT_INSTALLED = "not-installed"
UNKNOWN = "unknown"
STATES = (INSTALLED, AVAILABLE, NOT_INSTALLED, UNKNOWN)

_ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
_MAX_OUTPUT = 256 * 1024
_CANDIDATE = "Candidate:"
_NONE = "(none)"


def reviewed_packages():
    """The package names this project already declares, in a stable order."""
    return tuple(sorted(CORE.union(*(profile.packages for profile in PROFILES.values()))))


def _apt_candidate(name, runner):
    """Return True when the local APT metadata carries a candidate for this name."""
    try:
        result = runner(["/usr/bin/apt-cache", "policy", name], capture_output=True,
                        text=True, timeout=15, env=dict(_ENV), check=False)
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        return None
    if len(result.stdout or "") + len(result.stderr or "") > _MAX_OUTPUT:
        return None
    if result.returncode:
        return None
    for line in (result.stdout or "").splitlines():
        text = line.strip()
        if text.startswith(_CANDIDATE):
            value = text[len(_CANDIDATE):].strip()
            if not value or value == _NONE:
                return False
            return True
    return None


def program_states(packages, runner=subprocess.run):
    """Return the four-state verdict for each requested program, never raising for the machine."""
    if not isinstance(packages, (list, tuple)):
        raise ValueError("Packages must be a list or tuple")
    allowed = set(reviewed_packages())
    names = []
    for name in packages:
        if type(name) is not str or name not in allowed:
            raise ValueError("Only reviewed program names may be reported")
        names.append(name)
    if len(set(names)) != len(names):
        raise ValueError("Duplicate program name")
    if not names:
        return {"state": "ok", "programs": [], "counts": {state: 0 for state in STATES},
                "reason": ""}
    try:
        installed = installed_packages(runner)
    except ReviewError as exc:
        programs = [{"package": name, "state": UNKNOWN,
                     "reason": "The package database could not be read: {}".format(exc)}
                    for name in names]
        return {"state": UNKNOWN, "programs": programs,
                "counts": {state: 0 for state in STATES},
                "reason": "The local package database could not be read"}
    programs = []
    for name in names:
        if name in installed:
            programs.append({"package": name, "state": INSTALLED, "reason": ""})
            continue
        candidate = _apt_candidate(name, runner)
        if candidate is True:
            programs.append({"package": name, "state": AVAILABLE,
                             "reason": "Not installed; the local package metadata offers it"})
        elif candidate is False:
            programs.append({"package": name, "state": NOT_INSTALLED,
                             "reason": "Not installed and the local metadata has no candidate"})
        else:
            programs.append({"package": name, "state": UNKNOWN,
                             "reason": "The local package metadata could not be read"})
    counts = {state: 0 for state in STATES}
    for program in programs:
        counts[program["state"]] += 1
    return {"state": "ok", "programs": programs, "counts": counts, "reason": ""}


SOURCE_DPKG = "dpkg"
SOURCE_APT = "apt metadata"

REQUIRED_FIELDS = ("package", "state", "source")
OPTIONAL_FIELDS = ("version", "signature", "dependencies")
CARD_FIELDS = REQUIRED_FIELDS + OPTIONAL_FIELDS

UNKNOWN_VALUE = "unknown"
BAD_PROGRAM = "البطاقة محتاجة نتيجة برنامج معروفة."
NO_SOURCE = "«{}» جاي بقيمة من غير مصدر، فمش هيتكتب."
NO_FIELD_SOURCE = "«{}» مكتوب من غير مصدر، ومش هيتعرض كأنه معلوم."
UNKNOWN_FIELD = "«{}» مش معروف: {}."
CARD_OK = "بطاقة «{}» كاملة: {} من {}."

_STATE_SOURCE = {INSTALLED: SOURCE_DPKG, AVAILABLE: SOURCE_APT,
                 NOT_INSTALLED: SOURCE_APT, UNKNOWN: ""}


def _known(value):
    return isinstance(value, str) and bool(value.strip())


def card(program, **fields):
    """One card for one program: a source beside every field, or unknown said plainly."""
    if not isinstance(program, dict) or program.get("state") not in STATES:
        raise ValueError(BAD_PROGRAM)
    name = program.get("package")
    if not _known(name):
        raise ValueError(BAD_PROGRAM)
    state = program["state"]
    source = _STATE_SOURCE[state]
    if not _known(source):
        raise ValueError(NO_FIELD_SOURCE.format("source"))
    lines = {"package": {"value": name.strip(), "source": SOURCE_DPKG},
             "state": {"value": state, "source": source},
             "source": {"value": source, "source": "program_status"}}
    unknown = []
    for field in OPTIONAL_FIELDS:
        value = fields.get(field)
        given_source = fields.get(field + "_source")
        if value is None:
            lines[field] = {"value": UNKNOWN_VALUE,
                            "source": UNKNOWN_FIELD.format(field, "مفيش قراءة ليه")}
            unknown.append(field)
            continue
        if not _known(given_source):
            raise ValueError(NO_SOURCE.format(field))
        lines[field] = {"value": value, "source": given_source.strip()}
    return {"package": name.strip(), "state": state, "fields": lines,
            "unknown": unknown, "complete": not unknown}


def describe_card(answer):
    """One Arabic line for the card."""
    if not isinstance(answer, dict) or "fields" not in answer:
        raise ValueError("الوصف محتاج بطاقة.")
    return CARD_OK.format(answer["package"],
                          len(answer["fields"]) - len(answer["unknown"]),
                          len(answer["fields"]))


def describe_program_states(summary):
    """Return one short English sentence describing a collected summary."""
    if not isinstance(summary, dict):
        raise ValueError("summary must be a mapping")
    programs = summary.get("programs")
    counts = summary.get("counts")
    if not isinstance(programs, list) or not isinstance(counts, dict):
        raise ValueError("summary is not a collected result")
    if summary.get("state") == UNKNOWN:
        reason = summary.get("reason") or "unknown reason"
        return "Program status is unknown: {}.".format(reason)
    if summary.get("state") != "ok":
        raise ValueError("summary state is not recognised")
    if not programs:
        return "No programs were requested."
    parts = ["{} installed".format(counts.get(INSTALLED, 0)),
             "{} available".format(counts.get(AVAILABLE, 0)),
             "{} not installed".format(counts.get(NOT_INSTALLED, 0))]
    if counts.get(UNKNOWN):
        parts.append("{} unknown".format(counts[UNKNOWN]))
    return "{} program(s): {}.".format(len(programs), ", ".join(parts))
