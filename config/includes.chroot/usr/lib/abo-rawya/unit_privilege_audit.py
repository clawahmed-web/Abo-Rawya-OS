"""Read-only audit of the privilege a systemd service unit asks for.

The owner's rule is least privilege, with the system work separated from the
administrator's work. This module reads the project's own service units and says,
per unit, whether it runs as root, which hardening directives it actually sets,
and which of the ones this project requires are missing.

It reads unit files only: it never starts, stops, enables, disables or reloads a
service, never calls systemd, and never writes anything.
"""
import re
from pathlib import Path

MAX_UNITS = 256
MAX_BYTES = 64 * 1024
REQUIRED_HARDENING = ("NoNewPrivileges", "ProtectSystem", "ProtectHome", "PrivateTmp")
_SAFE_KEYS = frozenset({
    "Description", "ExecStart", "User", "Group", "Type", "ConditionKernelCommandLine",
    "NoNewPrivileges", "ProtectSystem", "ProtectHome", "PrivateTmp",
    "CapabilityBoundingSet", "RestrictAddressFamilies", "ReadWritePaths",
    "StandardOutput", "StandardError", "WantedBy", "After", "Before", "Restart",
})
_KEY = re.compile(r"^([A-Za-z][A-Za-z0-9]*)=(.*)$")
_STRICT_SYSTEM = frozenset({"strict", "full"})
_HOME_VALUES = frozenset({"yes", "tmpfs", "read-only"})


def parse_unit(text):
    """Parse one unit file into sections and the keys this audit understands."""
    if not isinstance(text, str):
        raise ValueError("a unit must be read as text")
    if not text.strip():
        raise ValueError("the unit file is empty")
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise ValueError("the unit file exceeds the size limit")
    sections = {}
    current = None
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", ";")):
            continue
        if stripped.startswith("[") and stripped.endswith("]"):
            current = stripped[1:-1]
            if not current or len(current) > 32:
                raise ValueError("the unit has an invalid section name")
            sections.setdefault(current, {})
            continue
        if current is None:
            raise ValueError("the unit has content before its first section")
        match = _KEY.match(stripped)
        if not match:
            raise ValueError("the unit has a line this audit cannot read")
        key, value = match.group(1), match.group(2).strip()
        if key in _SAFE_KEYS:
            sections[current].setdefault(key, value)
    if "Service" not in sections:
        raise ValueError("the unit has no [Service] section")
    return sections


def audit_unit(name, text):
    """Return the privilege facts for one unit."""
    if not isinstance(name, str) or not name or len(name) > 128:
        raise ValueError("a unit name must be short text")
    sections = parse_unit(text)
    service = sections["Service"]
    exec_start = service.get("ExecStart", "")
    if not exec_start:
        return {"unit": name, "user": "root", "state": "invalid",
                "missing_hardening": list(REQUIRED_HARDENING),
                "reasons": ["the unit has no ExecStart"], "hardening": {}}
    user = service.get("User") or "root"
    hardening = {key: service.get(key, "") for key in REQUIRED_HARDENING}
    missing = []
    if hardening["NoNewPrivileges"] != "yes":
        missing.append("NoNewPrivileges")
    if hardening["ProtectSystem"] not in _STRICT_SYSTEM:
        missing.append("ProtectSystem")
    if hardening["ProtectHome"] not in _HOME_VALUES:
        missing.append("ProtectHome")
    if hardening["PrivateTmp"] != "yes":
        missing.append("PrivateTmp")
    notes = []
    if hardening["ProtectHome"] == "read-only":
        notes.append("ProtectHome=read-only still exposes the home directory read-only")
    reasons = []
    if user == "root" and missing:
        state = "root-unhardened"
        reasons.append("runs as root without {}".format(", ".join(missing)))
    elif user == "root":
        state = "root-hardened"
        reasons.append("runs as root with every required hardening directive")
    else:
        state = "dedicated-user"
        reasons.append("runs as {}".format(user))
        if missing:
            reasons.append("missing {}".format(", ".join(missing)))
    unit_section = sections.get("Unit", {})
    return {"unit": name, "user": user, "state": state, "missing_hardening": missing,
            "reasons": reasons, "notes": notes, "hardening": hardening,
            "opt_in": bool(unit_section.get("ConditionKernelCommandLine")
                           or service.get("ConditionKernelCommandLine"))}


def audit_directory(root):
    """Audit every .service file directly inside one directory; never follows links."""
    directory = Path(root)
    if not directory.is_dir() or directory.is_symlink():
        raise ValueError("the unit directory must be a plain directory")
    try:
        paths = sorted(path for path in directory.glob("*.service") if path.is_file())
    except OSError as exc:
        raise ValueError("the unit directory cannot be read") from exc
    if len(paths) > MAX_UNITS:
        raise ValueError("the unit directory exceeds the unit limit")
    units = []
    for path in paths:
        if path.is_symlink():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            units.append({"unit": path.name, "user": "root", "state": "unreadable",
                          "missing_hardening": list(REQUIRED_HARDENING),
                          "reasons": ["the unit file cannot be read"], "hardening": {}})
            continue
        try:
            units.append(audit_unit(path.name, text))
        except ValueError as exc:
            units.append({"unit": path.name, "user": "root", "state": "invalid",
                          "missing_hardening": list(REQUIRED_HARDENING),
                          "reasons": [str(exc)], "hardening": {}})
    counts = {}
    for unit in units:
        counts[unit["state"]] = counts.get(unit["state"], 0) + 1
    return {"units": units, "counts": counts,
            "state": "attention" if counts.get("root-unhardened") or counts.get("invalid") else "ok"}


def describe_unit_audit(result):
    """Return one short English sentence describing a directory audit."""
    if not isinstance(result, dict) or "units" not in result:
        raise ValueError("result must be a directory audit")
    units = result["units"]
    if not units:
        return "No service units were found in this directory."
    counts = result.get("counts") or {}
    hardened = counts.get("root-hardened", 0)
    dedicated = counts.get("dedicated-user", 0)
    bad = counts.get("root-unhardened", 0) + counts.get("invalid", 0) + counts.get("unreadable", 0)
    text = "{} service unit(s): {} hardened root, {} dedicated user".format(
        len(units), hardened, dedicated)
    if bad:
        text += ", {} need attention".format(bad)
    return text + "."
