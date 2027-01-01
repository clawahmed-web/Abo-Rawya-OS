"""What the package source says about one program, read from `apt-cache policy`.

`package_states` owns the five answers. It needs facts to answer with, and one of
them cannot be guessed: whether a candidate exists, and which repository it comes
from. This module reads the text `apt-cache policy` prints and hands those facts
over, so "متاح" means a candidate really was offered and "مش موجود" means the
source was actually asked.

Rules:

* Nothing here runs a package tool and nothing here touches the network. The
  caller runs `policy_command(name)` and passes the text to `parse`.
* A package the source never mentioned is *unknown*, not missing: the output
  carries no evidence either way, and pretending otherwise is the guess this
  module exists to avoid.
* A version that is only in the local dpkg status (`/var/lib/dpkg/status`) is not
  a source candidate: it is the package that is already on the machine.
"""
DPKG_STATUS_MARKER = "/var/lib/dpkg/status"


def policy_command(name):
    """The command that answers the question, as an argument list."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("a package has a name")
    return ["apt-cache", "policy", name.strip()]


def _field(line):
    """`  Installed: 5.2` -> ("installed", "5.2"); anything else -> (None, None)."""
    if ":" not in line:
        return (None, None)
    key, _, value = line.partition(":")
    key = key.strip().lower()
    if key not in ("installed", "candidate"):
        return (None, None)
    value = value.strip()
    return (key, value)


def _is_none(value):
    return value in ("(none)", "", None)


def _source_lines(lines):
    """Every repository line in the version table, in the order the source printed."""
    found = []
    for line in lines:
        text = line.strip()
        if not text or not text[0].isdigit():
            continue
        parts = text.split(None, 1)
        if len(parts) != 2:
            continue
        rest = parts[1].strip()
        if not rest.startswith(("http://", "https://", "file:", "cdrom:", "/")):
            continue
        found.append(rest)
    return found


def parse(name, text):
    """Facts for `package_states.classify`, from the text of `apt-cache policy`."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("a package has a name")
    if not isinstance(text, str):
        raise ValueError("the policy output is text")
    name = name.strip()
    lines = text.splitlines()

    start = None
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped == name + ":" or stripped == name:
            start = index + 1
            break
    if start is None:
        # The source was asked and never mentioned the name.
        return {"installed": False, "asked": False}

    installed = None
    candidate = None
    for line in lines[start:]:
        key, value = _field(line)
        if key == "installed":
            installed = value
        elif key == "candidate":
            candidate = value
        elif line.strip() and not line.startswith((" ", "\t")):
            break

    facts = {"installed": not _is_none(installed), "asked": True}
    if facts["installed"] and not _is_none(installed):
        facts["version"] = installed

    sources = _source_lines(lines[start:])
    real_sources = [line for line in sources if DPKG_STATUS_MARKER not in line]
    if _is_none(candidate):
        facts["source"] = real_sources[0] if real_sources else "المصدر اتعرف على الاسم، ومفيش مرشّح."
        return facts

    facts["candidate"] = candidate
    if real_sources:
        facts["source"] = real_sources[0]
    return facts


def facts_for_states(name, text):
    """The mapping `package_states.classify` accepts, with nothing extra."""
    facts = parse(name, text)
    clean = {"installed": facts["installed"]}
    for key in ("version", "candidate", "source"):
        if key in facts:
            clean[key] = facts[key]
    return clean
