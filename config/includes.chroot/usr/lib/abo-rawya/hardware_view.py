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
import usb_sysfs

# The page's own words in both languages: the window says which one it is in.
WORDS = {
    "en": {"title": "Hardware and drivers",
           "no_devices": "No devices read from {} or {}",
           "attention": "Needs a look",
           "clear": "Nothing needs a look"},
    "ar": {"title": "العتاد والتعريفات",
           "no_devices": "مفيش أجهزة مقروءة من {} أو {}",
           "attention": "محتاج نظرة",
           "clear": "مفيش حاجة محتاجة نظرة"},
}
DEFAULT_LANGUAGE = hardware_panel.DEFAULT_LANGUAGE
TITLE = WORDS["ar"]["title"]


def language_of(language):
    if language not in WORDS:
        raise ValueError("a language is one of " + ", ".join(WORDS))
    return language


def words(language=DEFAULT_LANGUAGE):
    return WORDS[language_of(language)]
PCI_ROOT = "/sys/bus/pci/devices"
USB_ROOT = "/sys/bus/usb/devices"


def _slot_of(item):
    """The slot as the kernel writes it, lower case and without the 0x."""
    if not isinstance(item, dict):
        raise ValueError("a device must be a record")
    slot = item.get("slot")
    if not isinstance(slot, str) or not slot.strip():
        raise ValueError("a device needs a slot")
    text = slot.strip().lower()
    return text[2:] if text.startswith("0x") else text


def _bus_of(item):
    """Which bus a device came in on: PCI first, then USB, so the page has an order."""
    bus = item.get("bus") if isinstance(item, dict) else None
    return 1 if bus == "usb" else 0


def name_of(device):
    """What the device is called: each bus names its own devices, in its own way.

    A USB device can report its own product string, and `usb_sysfs.label` uses it;
    a PCI device has no such string, so `pci_sysfs.label` names it from the tables.
    """
    if not isinstance(device, dict):
        raise ValueError("a device must be a record")
    if device.get("bus") == "usb":
        return usb_sysfs.label(device)
    return pci_sysfs.label(device)


def line(device, language=DEFAULT_LANGUAGE):
    """One panel line: what the device is, then what the kernel says about its driver."""
    name = name_of(device)
    verdict = hardware_panel.verdict_for(device)
    return "{} · {}".format(name, hardware_panel.reason_for(verdict, language))


def rows(devices, language=DEFAULT_LANGUAGE):
    """Every device as a row, in slot order, with its name and its verdict."""
    if not isinstance(devices, list) or not devices:
        raise ValueError("no devices to show")
    out = []
    for device in sorted(devices, key=lambda item: (_bus_of(item), _slot_of(item))):
        verdict = hardware_panel.verdict_for(device)
        out.append({
            "slot": _slot_of(device),
            "bus": "usb" if device.get("bus") == "usb" else "pci",
            "name": name_of(device),
            "verdict": verdict,
            "reason": hardware_panel.reason_for(verdict, language),
            "line": line(device, language),
        })
    return out


def attention(devices, language=DEFAULT_LANGUAGE):
    """The devices that are not covered, because those are the ones worth a look."""
    return [item for item in rows(devices, language) if item["verdict"] != "covered"]


def panel(devices, language=DEFAULT_LANGUAGE):
    """The whole panel as data: title, one summary line, the note, the rows and the open ones."""
    said = words(language)
    all_rows = rows(devices, language)
    return {
        "title": said["title"],
        "summary": hardware_panel.summary_line(devices, language),
        "note": hardware_panel.kernel_note(language),
        "rows": all_rows,
        "attention": [item for item in all_rows if item["verdict"] != "covered"],
        "counts": hardware_panel.counts(devices),
    }


def devices(pci_root=PCI_ROOT, usb_root=USB_ROOT):
    """Every device the kernel reports, PCI and USB, each tagged with its bus."""
    found = []
    for item in pci_sysfs.read_devices(pci_root):
        found.append(dict(item, bus="pci"))
    for item in usb_sysfs.read_devices(usb_root):
        found.append(dict(item, bus="usb"))
    return found


def screen(pci_root=PCI_ROOT, usb_root=USB_ROOT, language=DEFAULT_LANGUAGE):
    """Read the machine and answer with the panel, or with the reason there is none."""
    said = words(language)
    found = devices(pci_root, usb_root)
    if not found:
        return {
            "title": said["title"],
            "summary": said["no_devices"].format(pci_root, usb_root),
            "note": hardware_panel.kernel_note(language),
            "rows": [],
            "attention": [],
            "counts": {},
        }
    return panel(found, language)
