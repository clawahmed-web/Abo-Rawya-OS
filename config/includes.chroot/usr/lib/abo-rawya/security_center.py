"""One read-only security report: services, antivirus rules, firewall, last update.

The owner asked for one screen that says, in plain words and with a reason on
every line, whether the machine's security is in order. This module gathers the
four facts that screen needs and never acts on any of them: it reads the
project's service units through unit_privilege_audit, reads the age of the
antivirus rule files, reads a firewall rule set handed to it as text, and reads
the timestamp of the last successful update.

It never starts, stops or reloads a service, never loads or flushes a firewall
rule, never downloads signatures, never installs anything and never writes to
the disk.
"""
import re
import time
from pathlib import Path

import unit_privilege_audit

MAX_BYTES = 128 * 1024
MAX_RULE_LINES = 2000
MAX_SIGNATURE_FILES = 16
SIGNATURE_MAX_AGE_HOURS = 48
UPDATE_MAX_AGE_HOURS = 7 * 24
SECTION_STATES = ("ok", "attention", "unknown")
_FIREWALL_RULE = re.compile(r"^\[\s*\d+\]")


def _section(state, reasons, **extra):
    """Build one section of the report; every section carries its own reasons."""
    if state not in SECTION_STATES:
        raise ValueError("unknown section state")
    section = {"state": state, "reasons": list(reasons)}
    section.update(extra)
    return section


def file_age_hours(path, now=None):
    """Return how old a file is, in hours, without following a symbolic link."""
    if not isinstance(path, (str, Path)):
        raise ValueError("a path must be text")
    target = Path(path)
    if target.is_symlink():
        raise ValueError("the file must not be a symbolic link")
    if not target.is_file():
        raise ValueError("the file does not exist")
    stamp = target.stat().st_mtime
    moment = time.time() if now is None else float(now)
    return max(0.0, (moment - stamp) / 3600.0)


def signature_state(paths, now=None, max_age_hours=SIGNATURE_MAX_AGE_HOURS):
    """Say whether the antivirus rule files are present and how old the newest one is."""
    if not isinstance(paths, (list, tuple)) or not paths:
        return _section("unknown", ["no antivirus rule file is configured"], files=[])
    if len(paths) > MAX_SIGNATURE_FILES:
        raise ValueError("too many antivirus rule files")
    files = []
    ages = []
    for path in paths:
        try:
            age = file_age_hours(path, now)
        except ValueError as exc:
            files.append({"path": str(path), "state": "missing", "reason": str(exc)})
            continue
        files.append({"path": str(path), "state": "present", "age_hours": round(age, 1)})
        ages.append(age)
    if not ages:
        return _section("attention", ["no antivirus rule file could be read"], files=files)
    newest = min(ages)
    if newest > max_age_hours:
        return _section("attention",
                        ["the newest antivirus rule file is {} hours old".format(round(newest))],
                        files=files, newest_age_hours=round(newest, 1))
    return _section("ok", ["antivirus rules are {} hours old".format(round(newest))],
                    files=files, newest_age_hours=round(newest, 1))


def parse_firewall(text):
    """Read a firewall rule set given as text; say whether it is on and how strict it is."""
    if not isinstance(text, str):
        raise ValueError("the firewall rule set must be text")
    if not text.strip():
        return _section("unknown", ["no firewall rule set was provided"], enabled=None)
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise ValueError("the firewall rule set exceeds the size limit")
    status = None
    incoming = None
    outgoing = None
    rules = 0
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        lowered = line.lower()
        if lowered.startswith("status:"):
            status = lowered.split(":", 1)[1].strip()
        elif lowered.startswith("default:"):
            body = line.split(":", 1)[1]
            for part in body.split(","):
                piece = part.strip().lower()
                if "incoming" in piece:
                    incoming = piece.split()[0] if piece.split() else None
                elif "outgoing" in piece:
                    outgoing = piece.split()[0] if piece.split() else None
        elif _FIREWALL_RULE.match(line):
            rules += 1
            if rules > MAX_RULE_LINES:
                raise ValueError("the firewall rule set has too many rules")
    if status is None:
        return _section("unknown", ["the firewall rule set has no status line"], enabled=None)
    enabled = status.startswith("active")
    if not enabled:
        return _section("attention", ["the firewall is not active"], enabled=False,
                        rule_count=rules)
    reasons = ["the firewall is active with {} rule(s)".format(rules)]
    state = "ok"
    if incoming not in ("deny", "reject"):
        state = "attention"
        reasons.append("incoming traffic is not denied by default")
    if outgoing not in ("allow", "deny", "reject"):
        state = "attention"
        reasons.append("the outgoing default could not be read")
    return _section(state, reasons, enabled=True, rule_count=rules,
                    default_incoming=incoming, default_outgoing=outgoing)


def update_state(marker_path, now=None, max_age_hours=UPDATE_MAX_AGE_HOURS):
    """Say when the machine last completed a successful update."""
    try:
        age = file_age_hours(marker_path, now)
    except ValueError as exc:
        return _section("unknown", ["the last update time could not be read: {}".format(exc)])
    if age > max_age_hours:
        return _section("attention",
                        ["the last successful update was {} hours ago".format(round(age))],
                        age_hours=round(age, 1))
    return _section("ok", ["the last successful update was {} hours ago".format(round(age))],
                    age_hours=round(age, 1))


def service_state(units_dir):
    """Audit the service units in one directory without touching systemd."""
    try:
        audit = unit_privilege_audit.audit_directory(units_dir)
    except ValueError as exc:
        return _section("unknown", ["the service units could not be read: {}".format(exc)])
    counts = audit.get("counts") or {}
    units = audit.get("units") or []
    reasons = [unit_privilege_audit.describe_unit_audit(audit)]
    for unit in units:
        if unit.get("state") in ("root-unhardened", "invalid", "unreadable"):
            reasons.append("{}: {}".format(unit.get("unit"), "; ".join(unit.get("reasons") or [])))
    state = "attention" if audit.get("state") == "attention" else "ok"
    return _section(state, reasons, counts=counts, unit_count=len(units))


def collect(units_dir=None, signature_paths=(), firewall_text="", update_marker=None, now=None):
    """Build the whole report: four sections, each with its own reasons."""
    sections = {}
    if units_dir is None:
        sections["services"] = _section("unknown", ["no service unit directory was provided"])
    else:
        sections["services"] = service_state(units_dir)
    sections["antivirus"] = signature_state(list(signature_paths or ()), now)
    sections["firewall"] = parse_firewall(firewall_text)
    if update_marker is None:
        sections["updates"] = _section("unknown", ["no update marker was provided"])
    else:
        sections["updates"] = update_state(update_marker, now)
    states = [section["state"] for section in sections.values()]
    if "attention" in states:
        overall = "attention"
    elif "unknown" in states:
        overall = "unknown"
    else:
        overall = "ok"
    attention = [name for name, section in sections.items() if section["state"] == "attention"]
    return {"state": overall, "sections": sections, "attention": attention,
            "checked_at": round(float(time.time() if now is None else now), 0)}


def describe_report(report):
    """Return one short English sentence describing a collected report."""
    if not isinstance(report, dict) or "sections" not in report:
        raise ValueError("report must be a collected report")
    sections = report["sections"]
    if not isinstance(sections, dict) or set(sections) != {
            "services", "antivirus", "firewall", "updates"}:
        raise ValueError("report is missing a section")
    state = report.get("state")
    if state == "ok":
        return "Security is in order: services, antivirus rules, firewall and updates all check out."
    if state == "attention":
        names = report.get("attention") or []
        return "Security needs attention: {}.".format(", ".join(names))
    if state == "unknown":
        unknown = [name for name, section in sections.items() if section["state"] == "unknown"]
        return "Security state is partly unknown: {}.".format(", ".join(unknown))
    raise ValueError("report state is not recognised")
