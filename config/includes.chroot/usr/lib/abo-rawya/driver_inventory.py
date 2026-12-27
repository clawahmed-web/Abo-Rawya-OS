"""Read-only inventory of PCI devices and the kernel driver bound to each.

This module parses the output of ``lspci -nnk`` and never loads, unloads,
installs or removes a driver. It exists so a later patch can tell the user which
devices have a driver and which do not, with the evidence in hand.
"""
import re

_MAX_INPUT_BYTES = 512 * 1024
_MAX_DEVICES = 512

_SLOT = re.compile(r"^(?P<slot>[0-9a-fA-F]{2,4}:[0-9a-fA-F]{2}(?:\.[0-7])?)\s+(?P<rest>.+)$")
_IDS = re.compile(r"\[([0-9a-fA-F]{4}):([0-9a-fA-F]{4})\]$")
_CLASS = re.compile(r"^(?P<name>.+?)\s+\[([0-9a-fA-F]{4})\]$")
_DRIVER = re.compile(r"^\s+Kernel driver in use:\s*(?P<driver>\S.*)$")
_MODULE = re.compile(r"^\s+Kernel modules:\s*(?P<modules>.+)$")


def parse_lspci_devices(payload, max_bytes=_MAX_INPUT_BYTES):
    """Parse bounded ``lspci -nnk`` text into device records.

    Each record carries the slot, the human class name, the vendor and device
    ids when present, the bound driver and any alternative modules. Anything
    that does not fit the expected shape is skipped rather than guessed at.
    """
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")
    if not isinstance(payload, (str, bytes)):
        raise ValueError("lspci output must be text")
    raw = payload if isinstance(payload, bytes) else payload.encode("utf-8")
    if not raw:
        raise ValueError("lspci output is empty")
    if len(raw) > max_bytes:
        raise ValueError("lspci output exceeds the byte limit")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("lspci output is not valid UTF-8") from exc

    devices = []
    current = None
    for line in text.splitlines():
        if not line.strip():
            continue
        match = _SLOT.match(line)
        if match and not line.startswith((" ", "\t")):
            if current is not None:
                devices.append(current)
                if len(devices) > _MAX_DEVICES:
                    raise ValueError("lspci output lists more devices than the limit")
            rest = match.group("rest")
            vendor_id = device_id = ""
            ids = _IDS.search(rest)
            if ids:
                vendor_id, device_id = ids.group(1).lower(), ids.group(2).lower()
                rest = rest[: ids.start()]
            class_name = rest.strip()
            class_match = _CLASS.match(class_name)
            if class_match:
                class_name = class_match.group("name").strip()
            current = {
                "slot": match.group("slot").lower(),
                "class_name": class_name,
                "vendor_id": vendor_id,
                "device_id": device_id,
                "driver": "",
                "modules": [],
            }
            continue
        if current is None:
            continue
        driver = _DRIVER.match(line)
        if driver:
            current["driver"] = driver.group("driver").strip()
            continue
        modules = _MODULE.match(line)
        if modules:
            current["modules"] = [item.strip() for item in modules.group("modules").split(",") if item.strip()]
    if current is not None:
        devices.append(current)
        if len(devices) > _MAX_DEVICES:
            raise ValueError("lspci output lists more devices than the limit")
    return devices


def summarise_devices(devices):
    """Summarise parsed devices by class and list those with no bound driver."""
    if not isinstance(devices, list):
        raise ValueError("devices must be a list")
    by_class = {}
    unbound = []
    for device in devices:
        if not isinstance(device, dict) or "slot" not in device:
            raise ValueError("each device must be a parsed record")
        class_name = device.get("class_name") or "Unknown device"
        by_class[class_name] = by_class.get(class_name, 0) + 1
        if not device.get("driver"):
            unbound.append(
                {
                    "slot": device.get("slot", ""),
                    "class_name": class_name,
                    "vendor_id": device.get("vendor_id", ""),
                    "device_id": device.get("device_id", ""),
                    "modules": list(device.get("modules") or []),
                }
            )
    return {
        "device_count": len(devices),
        "by_class": dict(sorted(by_class.items())),
        "unbound": sorted(unbound, key=lambda item: item["slot"]),
        "unbound_count": len(unbound),
    }


def describe(summary):
    """Return one short English sentence describing a device summary."""
    if not isinstance(summary, dict):
        raise ValueError("summary must be a mapping")
    count = summary.get("device_count")
    unbound = summary.get("unbound_count")
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise ValueError("summary device_count is not a count")
    if not isinstance(unbound, int) or isinstance(unbound, bool) or unbound < 0:
        raise ValueError("summary unbound_count is not a count")
    if count == 0:
        return "No PCI devices were reported."
    if unbound == 0:
        return "{} PCI device(s) reported; every one has a kernel driver bound.".format(count)
    return "{} PCI device(s) reported; {} have no kernel driver bound.".format(count, unbound)
