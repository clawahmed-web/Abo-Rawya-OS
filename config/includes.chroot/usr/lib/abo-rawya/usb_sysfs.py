"""The USB devices from the kernel's own files, named only where they can be named.

``/sys/bus/usb/devices`` holds one directory per device (``1-1``, ``2-3.4``) and one
per interface (``1-1:1.0``). Each device directory carries ``idVendor``,
``idProduct``, ``bDeviceClass``, ``busnum``, ``devnum`` and often its own
``product`` and ``manufacturer`` strings; an interface carries the ``driver`` link.

This is the same information ``lsusb`` prints, without adding ``usbutils`` to the
ISO. Two rules, the same as the PCI side: the device's own product string is
evidence and may be shown, and anything the tables do not know is written as
unknown rather than guessed at.
"""
import os

MAX_DEVICES = 512

VENDORS = {
    "8086": "Intel",
    "8087": "Intel",
    "0bda": "Realtek",
    "046d": "Logitech",
    "045e": "Microsoft",
    "04f2": "Chicony",
    "04ca": "Lite-On",
    "0b05": "ASUSTeK",
    "0cf3": "Qualcomm Atheros",
    "13d3": "IMC Networks",
    "05ac": "Apple",
    "054c": "Sony",
    "04e8": "Samsung",
    "18d1": "Google",
    "2717": "Xiaomi",
    "12d1": "Huawei",
    "0fce": "Sony Ericsson",
    "1d6b": "Linux Foundation",
    "0781": "SanDisk",
    "090c": "Silicon Motion",
    "0951": "Kingston",
    "1050": "Yubico",
    "413c": "Dell",
    "03f0": "HP",
    "17ef": "Lenovo",
    "1a2c": "China Resource Semico",
    "5986": "Bison Electronics",
    "1bcf": "Sunplus",
    "04d9": "Holtek",
    "258a": "SINO WEALTH",
    "0c45": "Sonix",
    "0e8d": "MediaTek",
    "148f": "Ralink",
    "0a12": "Cambridge Silicon Radio",
    "0b0e": "GN Audio",
    "1395": "Sennheiser",
    "0461": "Primax",
    "1b1c": "Corsair",
    "1532": "Razer",
    "1038": "SteelSeries",
    "0955": "NVIDIA",
    "043e": "LG",
    "1b3b": "Toshiba",
}

# The base class the device reports, one byte.
CLASSES = {
    "00": "جهاز غير مصنّف",
    "01": "صوت",
    "02": "اتصال",
    "03": "لوحة مفاتيح أو ماوس",
    "05": "فيزيائي",
    "06": "كاميرا",
    "07": "طابعة",
    "08": "تخزين",
    "09": "موزّع USB",
    "0a": "بيانات اتصال",
    "0b": "بطاقة ذكية",
    "0d": "بصمة",
    "0e": "فيديو",
    "dc": "تشخيص",
    "e0": "لاسلكي",
    "ef": "متفرقات",
    "fe": "خاص بالتطبيقات",
    "ff": "خاص بالمصنّع",
}


def _text(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode("utf-8", "replace")
    if not isinstance(value, str):
        raise ValueError("a sysfs value must be text")
    return value.strip()


def _hex(value):
    text = _text(value).lower()
    return text[2:] if text.startswith("0x") else text


def vendor_name(vendor_id):
    """The vendor's name, or an empty string when the table does not know it."""
    return VENDORS.get(_hex(vendor_id), "")


def class_name(class_code):
    """What kind of USB device this is, by the base class the device reports."""
    return CLASSES.get(_hex(class_code)[:2], "")


def is_device_dir(name):
    """A device directory is ``1-1`` or ``2-3.4``; an interface is ``1-1:1.0``."""
    if not isinstance(name, str) or not name or ":" in name:
        return False
    bus, _, rest = name.partition("-")
    return bus.isdigit() and bool(rest) and all(part.isdigit() for part in rest.split("."))


def record(slot, vendor_id, device_id, class_code, driver="", product="", manufacturer=""):
    """One device in the same shape the PCI reader produces."""
    slot = _text(slot)
    if not slot:
        raise ValueError("a device needs a slot")
    vendor = _hex(vendor_id)
    device = _hex(device_id)
    if len(vendor) != 4 or len(device) != 4:
        raise ValueError("vendor and device ids are four hex digits")
    return {
        "slot": slot,
        "class_name": class_name(class_code),
        "vendor_id": vendor,
        "device_id": device,
        "driver": _text(driver),
        "modules": [],
        "vendor_name": vendor_name(vendor),
        "class_code": _hex(class_code),
        "product": _text(product),
        "manufacturer": _text(manufacturer),
    }


def label(item):
    """How the panel names a USB device without inventing anything.

    The device's own product string is the strongest evidence available, so it is
    used first; without one the vendor and the class are used, and whichever half
    is missing is said to be missing.
    """
    if not isinstance(item, dict):
        raise ValueError("a device must be a record")
    slot = _text(item.get("slot"))
    if not slot:
        raise ValueError("a device needs a slot")
    ids = "{}:{}".format(_hex(item.get("vendor_id")), _hex(item.get("device_id")))
    vendor = _text(item.get("vendor_name") or "")
    kind = _text(item.get("class_name") or "")
    product = _text(item.get("product") or "")
    if product:
        return "{} — {}".format(vendor, product) if vendor else product
    if vendor and kind:
        return "{} — {}".format(vendor, kind)
    if vendor:
        return "جهاز {} — الشركة معروفة، الفئة مش معروفة".format(ids)
    if kind:
        return "جهاز {} — {}، الشركة مش معروفة".format(ids, kind)
    return "جهاز {} — الشركة والفئة مش معروفين".format(ids)


def read_devices(root="/sys/bus/usb/devices", reader=None, limit=MAX_DEVICES):
    """Read every USB device directory under ``root`` into records.

    An interface directory is skipped, because it is a part of a device and not a
    device. The driver is taken from the device's first interface, since that is
    where the kernel binds a USB driver.
    """
    if reader is None:
        def reader(path):
            with open(path, "r", encoding="utf-8", errors="replace") as handle:
                return handle.read()

    def read_field(base, field):
        try:
            return reader(os.path.join(base, field))
        except OSError:
            return ""

    try:
        names = sorted(os.listdir(root))
    except OSError:
        return []
    devices = []
    for name in names:
        if len(devices) >= limit:
            break
        if not is_device_dir(name):
            continue
        base = os.path.join(root, name)
        vendor = read_field(base, "idVendor")
        device = read_field(base, "idProduct")
        if not vendor or not device:
            continue
        driver = ""
        for candidate in sorted(names):
            if candidate.startswith(name + ":"):
                link = os.path.join(root, candidate, "driver")
                if os.path.islink(link):
                    driver = os.path.basename(os.path.realpath(link))
                    break
        try:
            devices.append(record(
                name, vendor, device, read_field(base, "bDeviceClass"), driver,
                read_field(base, "product"), read_field(base, "manufacturer")))
        except ValueError:
            continue
    return devices
