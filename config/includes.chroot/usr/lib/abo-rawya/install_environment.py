"""Pre-install environment facts: power source and firmware mode, read-only.

The owner's installer rule asks for the power, space, backup and UEFI checks to
happen *before* anything is installed. This module supplies the power and
firmware halves from the kernel's own files, and turns them into one verdict the
interface can show:

- `blocked` only when the facts show a real hazard: installing while running on a
  battery below 40%.
- `attention` when the owner should look before starting: on battery at all, a
  machine that reports no power information, an enabled Secure Boot, or a
  firmware mode that could not be read.
- `ready` otherwise.

It reads `/sys` only. It never installs, mounts, writes, or changes firmware.
"""
from pathlib import Path

LOW_BATTERY_PERCENT = 40
_MAINS = frozenset({"Mains", "USB", "USB_C"})


def read_power(power_root=Path("/sys/class/power_supply")):
    """Return the power source, the battery percentage when known, and a reason."""
    root = Path(power_root)
    try:
        entries = sorted(root.glob("*"))
    except OSError:
        return {"state": "unreported", "battery_percent": None,
                "reason": "the power supply directory cannot be read"}
    if not entries:
        return {"state": "unreported", "battery_percent": None,
                "reason": "this machine exposes no power supply information"}
    online_mains = False
    batteries = []
    for path in entries:
        try:
            kind = (path / "type").read_text().strip()
        except (OSError, UnicodeError):
            continue
        if kind in _MAINS:
            try:
                if (path / "online").read_text().strip() == "1":
                    online_mains = True
            except (OSError, UnicodeError):
                continue
        elif kind == "Battery":
            try:
                if (path / "present").exists() and (path / "present").read_text().strip() != "1":
                    continue
                value = int((path / "capacity").read_text().strip())
            except (OSError, UnicodeError, ValueError):
                continue
            if 0 <= value <= 100:
                batteries.append(value)
    if online_mains:
        return {"state": "ac", "battery_percent": batteries[0] if batteries else None,
                "reason": ""}
    if batteries:
        return {"state": "battery", "battery_percent": round(sum(batteries) / len(batteries)),
                "reason": ""}
    return {"state": "unreported", "battery_percent": None,
            "reason": "no mains supply is online and no battery reports a charge"}


def read_firmware(sys_root=Path("/sys")):
    """Return the boot mode and, when readable, the Secure Boot state."""
    root = Path(sys_root)
    efi = root / "firmware" / "efi"
    try:
        mode = "uefi" if efi.is_dir() else "bios"
    except OSError:
        return {"mode": "unknown", "secure_boot": None,
                "reason": "the firmware directory cannot be read"}
    secure_boot = None
    reason = ""
    if mode == "uefi":
        try:
            variables = sorted((efi / "efivars").glob("SecureBoot-*"))
        except OSError:
            variables = []
        for variable in variables:
            try:
                raw = variable.read_bytes()
            except OSError:
                continue
            if len(raw) >= 5:
                secure_boot = raw[-1] == 1
                break
        if secure_boot is None:
            reason = "Secure Boot state is not readable on this machine"
    return {"mode": mode, "secure_boot": secure_boot, "reason": reason}


def assess_install_environment(power, firmware):
    """Turn the two facts into one verdict with plain reasons."""
    if not isinstance(power, dict) or not isinstance(firmware, dict):
        raise ValueError("power and firmware facts are required")
    state = power.get("state")
    if state not in ("ac", "battery", "unreported"):
        raise ValueError("power state is not recognised")
    mode = firmware.get("mode")
    if mode not in ("uefi", "bios", "unknown"):
        raise ValueError("firmware mode is not recognised")
    reasons = []
    blocked = False
    percent = power.get("battery_percent")
    if state == "battery":
        if isinstance(percent, int) and percent < LOW_BATTERY_PERCENT:
            blocked = True
            reasons.append("running on battery at {}%, below the {}% install floor".format(
                percent, LOW_BATTERY_PERCENT))
        elif isinstance(percent, int):
            reasons.append("running on battery at {}%; connect mains before installing".format(percent))
        else:
            reasons.append("running on battery; the charge could not be read")
    elif state == "unreported":
        reasons.append(power.get("reason") or "the power source could not be read")
    if mode == "unknown":
        reasons.append(firmware.get("reason") or "the firmware mode could not be read")
    if firmware.get("secure_boot") is True:
        reasons.append("Secure Boot is enabled; unsigned drivers will not load")
    elif mode == "uefi" and firmware.get("secure_boot") is None:
        reasons.append(firmware.get("reason") or "the Secure Boot state could not be read")
    if blocked:
        verdict = "blocked"
    elif reasons:
        verdict = "attention"
    else:
        verdict = "ready"
    return {"state": verdict, "reasons": reasons, "power": power, "firmware": firmware}


def describe_install_environment(verdict):
    """Return one short English sentence describing the verdict."""
    if not isinstance(verdict, dict) or "state" not in verdict:
        raise ValueError("verdict must be an assessment result")
    state = verdict.get("state")
    reasons = verdict.get("reasons") or []
    if state == "ready":
        return "Pre-install environment check passed: mains power and a readable firmware mode."
    if state == "blocked":
        return "Do not start the install: {}.".format("; ".join(reasons))
    if state == "attention":
        return "Check before installing: {}.".format("; ".join(reasons))
    raise ValueError("verdict state is not recognised")
