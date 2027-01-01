"""The hardware panel: what the owner sees about his devices and their drivers.

Three questions, three owners, and this module owns none of them:

- what a device is called — ``pci_sysfs.label``
- whether a driver is working — ``hardware_panel.verdict_for``
- why not, in words — ``hardware_panel.reason_for``

This module only arranges those answers into the lines a panel shows, and keeps
the devices that need a look apart from the ones that are fine. It installs
nothing, loads nothing and writes nothing.
"""
import hardware_panel
import pci_sysfs

TITLE = "العتاد والتعريفات"


def line(device):
    """One panel line: what the device is, then what the kernel says about its driver."""
    name = pci_sysfs.label(device)
    verdict = hardware_panel.verdict_for(device)
    return "{} · {}".format(name, hardware_panel.reason_for(verdict))


def rows(devices):
    """Every device as a row, in slot order, with its name and its verdict."""
    if not isinstance(devices, list) or not devices:
        raise ValueError("no devices to show")
    out = []
    for device in sorted(devices, key=lambda item: pci_sysfs._hex(item.get("slot"))):
        verdict = hardware_panel.verdict_for(device)
        out.append({
            "slot": pci_sysfs._hex(device.get("slot")),
            "name": pci_sysfs.label(device),
            "verdict": verdict,
            "reason": hardware_panel.reason_for(verdict),
            "line": line(device),
        })
    return out


def attention(devices):
    """The devices that are not covered, because those are the ones worth a look."""
    return [item for item in rows(devices) if item["verdict"] != "covered"]


def panel(devices):
    """The whole panel as data: title, one summary line, the note, the rows and the open ones."""
    all_rows = rows(devices)
    return {
        "title": TITLE,
        "summary": hardware_panel.summary_line(devices),
        "note": hardware_panel.kernel_note(),
        "rows": all_rows,
        "attention": [item for item in all_rows if item["verdict"] != "covered"],
        "counts": hardware_panel.counts(devices),
    }


def screen(root="/sys/bus/pci/devices"):
    """Read the machine and answer with the panel, or with the reason there is none."""
    devices = pci_sysfs.read_devices(root)
    if not devices:
        return {
            "title": TITLE,
            "summary": "مفيش أجهزة مقروءة من {}".format(root),
            "note": hardware_panel.kernel_note(),
            "rows": [],
            "attention": [],
            "counts": {},
        }
    return panel(devices)
