"""The radios: wi-fi, mobile data, and whether they are really off.

Two answers are read here: `rfkill`, which says whether a radio is blocked in
software or in hardware, and `nmcli radio`, which says whether NetworkManager
has it enabled. Blocked in hardware is off whatever the software wants, so a
radio is reported off only when the machine says it is blocked, and a radio the
machine does not mention is unknown rather than off.
"""
BLOCKED = ("yes", "true", "1", "blocked")
OPEN = ("no", "false", "0", "unblocked")
UNKNOWN = "unknown"


def _yes_no(word):
    text = (word or "").strip().lower()
    if text in BLOCKED:
        return True
    if text in OPEN:
        return False
    return None


def parse_rfkill(text):
    """Every radio rfkill lists, with its software and hardware block."""
    if not isinstance(text, str):
        raise ValueError("An answer is text")
    radios = []
    current = None
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if ":" in stripped and not stripped.lower().startswith(("soft blocked", "hard blocked")):
            head = stripped.split(":")
            if len(head) >= 3 and head[0].strip().isdigit():
                current = {"index": int(head[0].strip()), "name": head[2].strip(),
                           "soft": None, "hard": None}
                radios.append(current)
                continue
        lowered = stripped.lower()
        if current is None:
            continue
        if lowered.startswith("soft blocked"):
            current["soft"] = _yes_no(stripped.split(":", 1)[1])
        elif lowered.startswith("hard blocked"):
            current["hard"] = _yes_no(stripped.split(":", 1)[1])
    return radios


def radio_off(radio):
    """A radio is off only when the machine says it is blocked somewhere."""
    if not isinstance(radio, dict):
        raise ValueError("A radio is a mapping")
    if radio.get("hard") is True or radio.get("soft") is True:
        return True
    if radio.get("hard") is False and radio.get("soft") is False:
        return False
    return None


def all_off(radios):
    """True only when every radio is off; one unknown makes the answer unknown."""
    if not isinstance(radios, list):
        raise ValueError("Radios are a list")
    if not radios:
        return None
    states = [radio_off(radio) for radio in radios]
    if all(state is True for state in states):
        return True
    if any(state is False for state in states):
        return False
    return None


def parse_nmcli_radio(text):
    """NetworkManager's own answer: enabled, disabled or unknown per radio."""
    if not isinstance(text, str):
        raise ValueError("An answer is text")
    lines = [line.split() for line in text.splitlines() if line.strip()]
    if len(lines) < 2:
        return {}
    names = [name.strip().lower() for name in lines[0]]
    values = lines[1]
    answer = {}
    for name, value in zip(names, values):
        word = value.strip().lower()
        if word == "enabled":
            answer[name] = True
        elif word == "disabled":
            answer[name] = False
        else:
            answer[name] = None
    return answer


def describe(radios, language=None):
    """One Arabic line per radio: its name and whether it is off."""
    from localization import translate
    words = {True: "مقفول", False: "شغّال", None: "مش معروف"}
    lines = []
    for radio in radios:
        if not isinstance(radio, dict) or "name" not in radio:
            raise ValueError("A radio has a name")
        lines.append(radio["name"] + ": " + words[radio_off(radio)])
    return lines
