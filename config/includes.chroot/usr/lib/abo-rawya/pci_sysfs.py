"""Reading the PCI devices from the kernel's own files, and naming what can be named.

``/sys/bus/pci/devices`` holds one directory per device with the vendor id, the
device id, the class code and (when a driver is bound) a ``driver`` link. That is
the same information ``lspci -nnk`` prints, without adding a package to the ISO.

Two things this module will not do: invent a name for an id it does not know, and
pretend an unknown device is a known one. A vendor id in the table but a class it
does not know is written as "the vendor is known, the class is not"; an id that is
in neither table says both are unknown. "I do not know" is an answer.
"""
import os

MAX_DEVICES = 512

# Vendor ids worth naming: the ones that show up on a laptop or a desktop board.
VENDORS = {
    "8086": "Intel",
    "10de": "NVIDIA",
    "1002": "AMD/ATI",
    "1022": "AMD",
    "10ec": "Realtek",
    "14e4": "Broadcom",
    "168c": "Qualcomm Atheros",
    "17cb": "Qualcomm",
    "14c3": "MediaTek",
    "1106": "VIA",
    "102b": "Matrox",
    "5333": "S3 Graphics",
    "1a03": "ASPEED",
    "1b21": "ASMedia",
    "1b73": "Fresco Logic",
    "1b6f": "Etron",
    "197b": "JMicron",
    "11ab": "Marvell",
    "15b3": "Mellanox",
    "1425": "Chelsio",
    "1924": "Solarflare",
    "144d": "Samsung",
    "1c5c": "SK hynix",
    "1344": "Micron",
    "2646": "Kingston",
    "15b7": "Western Digital",
    "1b96": "SanDisk",
    "14a4": "Lite-On",
    "1179": "Toshiba",
    "103c": "HP",
    "17aa": "Lenovo",
    "1028": "Dell",
    "1043": "ASUSTeK",
    "1462": "MSI",
    "1849": "ASRock",
    "1458": "Gigabyte",
    "0b95": "ASIX",
    "0bda": "Realtek",
    "0e8d": "MediaTek",
    "1d6b": "Linux Foundation",
    "1af4": "Red Hat (virtio)",
    "80ee": "VirtualBox",
    "15ad": "VMware",
}

# The first byte of the class code decides what kind of device it is; the second
# narrows it when the difference matters to a person looking at the panel.
CLASSES = {
    "00": "جهاز غير مصنّف",
    "01": "تخزين",
    "0106": "قرص SATA",
    "0107": "قرص SAS",
    "0108": "قرص NVMe",
    "02": "شبكة",
    "0200": "شبكة سلكية",
    "0280": "شبكة لاسلكية",
    "03": "عرض",
    "0300": "كرت شاشة",
    "0302": "كرت شاشة ثلاثي الأبعاد",
    "0380": "عرض آخر",
    "04": "وسائط",
    "0401": "فيديو",
    "0403": "صوت",
    "05": "ذاكرة",
    "06": "جسر",
    "0600": "جسر المعالج",
    "0601": "جسر ISA",
    "0604": "جسر PCIe",
    "07": "ناقل تسلسلي",
    "0703": "منفذ USB",
    "08": "ملحقات النظام",
    "0c": "ناقل تسلسلي",
    "0c03": "متحكم USB",
    "0c00": "FireWire",
    "0d": "لاسلكي",
    "0d11": "بلوتوث",
    "11": "معالجة إشارة",
    "12": "معالج مساعد",
}


def _clean(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode("utf-8", "replace")
    if not isinstance(value, str):
        raise ValueError("a sysfs value must be text")
    return value.strip().lower()


def _hex(value):
    """A sysfs id without its 0x and in lower case."""
    text = _clean(value)
    return text[2:] if text.startswith("0x") else text


def vendor_name(vendor_id):
    """The vendor's name, or an empty string when the table does not know it."""
    return VENDORS.get(_hex(vendor_id), "")


def class_name(class_code):
    """What kind of device this is, by the most specific class the table knows."""
    code = _hex(class_code)
    if not code:
        return ""
    for width in (len(code), 4, 2):
        key = code[:width]
        if key in CLASSES:
            return CLASSES[key]
    return ""


def record(slot, vendor_id, device_id, class_code, driver=""):
    """One device in the same shape ``driver_inventory`` produces."""
    slot = _clean(slot)
    if not slot:
        raise ValueError("a device needs a slot")
    vendor = _hex(vendor_id)
    device = _hex(device_id)
    if not vendor or not device:
        raise ValueError("a device needs its vendor and device ids")
    if len(vendor) != 4 or len(device) != 4:
        raise ValueError("vendor and device ids are four hex digits")
    return {
        "slot": slot,
        "class_name": class_name(class_code),
        "vendor_id": vendor,
        "device_id": device,
        "driver": _clean(driver),
        "modules": [],
        "vendor_name": vendor_name(vendor),
        "class_code": _hex(class_code),
    }


def label(item):
    """How the panel names a device without inventing anything.

    A known vendor and a known class read as a name; one of them known still
    tells the owner which half is missing; neither known says so plainly.
    """
    if not isinstance(item, dict):
        raise ValueError("a device must be a record")
    slot = _clean(item.get("slot"))
    if not slot:
        raise ValueError("a device needs a slot")
    vendor = item.get("vendor_name") or ""
    kind = item.get("class_name") or ""
    ids = "{}:{}".format(_hex(item.get("vendor_id")), _hex(item.get("device_id")))
    if vendor and kind:
        return "{} — {}".format(vendor, kind)
    if vendor:
        return "جهاز {} — الشركة معروفة، الفئة مش معروفة".format(ids)
    if kind:
        return "جهاز {} — {}، الشركة مش معروفة".format(ids, kind)
    return "جهاز {} — الشركة والفئة مش معروفين".format(ids)


def read_devices(root="/sys/bus/pci/devices", reader=None, limit=MAX_DEVICES):
    """Read every device directory under ``root`` into records.

    ``reader(path)`` returns the text of one file; the default reads it from the
    filesystem. A directory that cannot be read is skipped, never guessed at, and
    a device whose ids are unreadable is skipped rather than shown half-named.
    """
    if reader is None:
        def reader(path):
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                return handle.read()
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return []
    devices = []
    for name in names:
        if len(devices) >= limit:
            break
        base = os.path.join(root, name)
        try:
            vendor = reader(os.path.join(base, "vendor"))
            device = reader(os.path.join(base, "device"))
            class_code = reader(os.path.join(base, "class"))
        except OSError:
            continue
        driver = ""
        link = os.path.join(base, "driver")
        try:
            if os.path.islink(link):
                driver = os.path.basename(os.path.realpath(link))
        except OSError:
            driver = ""
        try:
            devices.append(record(name, vendor, device, class_code, driver))
        except ValueError:
            continue
    return devices
