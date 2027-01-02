"""The installer's first step: the language, the region, and whether the network is there.

Every other installer step in this tree answers as data and writes nothing, and this one
is no different: it reads the language list the program already ships, the regions the
machine's own zone table knows, and the interfaces the kernel lists, and it states what
the step still needs. It does not set the language, write a timezone, bring an interface
up or install anything.

Two rules the answers keep:

- an unknown is written as unknown, never as a convenient default: a machine with no
  readable zone table does not get a region invented for it, and a network that cannot
  be read is not reported as offline;
- a missing network never blocks the install. An offline install is a normal install, so
  the network is stated and the step is judged on the language and the region alone.
"""
from pathlib import Path

import localization

ZONE_TAB = Path("/usr/share/zoneinfo/zone.tab")
INTERFACES = Path("/sys/class/net")


def languages():
    """The languages this program can be read in, in the order it offers them."""
    return [{"code": code, "name": name, "rtl": localization.is_rtl(code)}
            for code, name in localization.LANGUAGES.items()]


def regions(zone_tab=None):
    """The regions the machine knows, or an empty list and the reason it is empty.

    A live image that ships no zone table is a real case: the step then says it does not
    know, and the screen can offer a field instead of a list that pretends to be whole.
    """
    path = Path(zone_tab) if zone_tab is not None else ZONE_TAB
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return {"state": "unknown", "regions": [], "reason": str(exc)}
    found = []
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 3 and parts[2] not in found:
            found.append(parts[2])
    if not found:
        return {"state": "unknown", "regions": [], "reason": "the zone table is empty"}
    return {"state": "ok", "regions": sorted(found), "reason": ""}


def network(interfaces=None):
    """Whether an interface is up, read from the kernel's own list.

    `connected` needs an interface that is not the loopback, is up and has a carrier;
    anything else is `offline`. A directory that cannot be read is `unknown` - not
    `offline`, because "I could not look" and "there is nothing there" are different
    answers and only one of them is the machine's fault.
    """
    root = Path(interfaces) if interfaces is not None else INTERFACES
    try:
        names = sorted(entry.name for entry in root.iterdir())
    except OSError as exc:
        return {"state": "unknown", "interfaces": [], "reason": str(exc)}
    seen = []
    for name in names:
        if name == "lo":
            continue
        state = _read(root / name / "operstate")
        carrier = _read(root / name / "carrier")
        seen.append({"name": name, "operstate": state, "carrier": carrier})
    connected = [one for one in seen if one["operstate"] == "up" and one["carrier"] == "1"]
    if connected:
        return {"state": "connected", "interfaces": seen, "reason": ""}
    return {"state": "offline", "interfaces": seen, "reason": ""}


def _read(path):
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def step(language, region, network_state, known_regions=None):
    """What the first step has, and what it is still waiting for.

    `done` is about the two things the owner must choose. The network is reported beside
    them and never counted as missing, because an offline install is still an install.
    """
    missing = []
    codes = [one["code"] for one in languages()]
    if language not in codes:
        missing.append("language")
    if not isinstance(region, str) or not region.strip():
        missing.append("region")
    elif known_regions and region not in known_regions:
        missing.append("region")
    if network_state not in ("connected", "offline", "unknown"):
        raise ValueError("network state is not recognised")
    return {
        "done": not missing,
        "missing": missing,
        "language": language if language in codes else "",
        "region": region if isinstance(region, str) else "",
        "network": network_state,
        "offline_install": network_state != "connected",
    }
