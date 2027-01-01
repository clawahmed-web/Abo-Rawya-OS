"""What the hardware panel says about each device's driver.

The owner's question is one question: does this device have a driver working, and
if not, what does the machine itself say about it. ``driver_inventory`` owns the
reading (``lspci -nnk``), so this module reads its records and decides nothing
about the device that the record does not already say.

Three answers only, and none of them installs anything:

- ``covered`` — the kernel says a driver is in use for this device.
- ``kernel_module`` — no driver is bound, but the kernel lists a module for the
  device, so the driver is in the kernel and it is not bound right now. That is
  a question for the owner, never an automatic load.
- ``no_driver`` — nothing bound and no module listed. The machine has not said
  why, so the panel says it does not know rather than claiming a package is
  missing: a driver built into the kernel would still show as in use.
"""
VERDICTS = ("covered", "kernel_module", "no_driver")

_REASONS = {
    "covered": "الدرايفر شغال",
    "kernel_module": "الدرايفر في الكيرنل بس مش مربوط",
    "no_driver": "مفيش درايفر مربوط والكيرنل مبيقولش ليه",
}


def _device(record):
    if not isinstance(record, dict):
        raise ValueError("device must be a record")
    slot = record.get("slot")
    if not isinstance(slot, str) or not slot.strip():
        raise ValueError("device has no slot")
    driver = record.get("driver") or ""
    modules = record.get("modules") or []
    if not isinstance(driver, str):
        raise ValueError("driver must be text")
    if not isinstance(modules, list) or any(not isinstance(item, str) for item in modules):
        raise ValueError("modules must be a list of names")
    return slot.strip().lower(), driver.strip(), [item.strip() for item in modules if item.strip()]


def verdict_for(record):
    """Answer for one device, using only what the kernel reported."""
    _slot, driver, modules = _device(record)
    if driver:
        return "covered"
    if modules:
        return "kernel_module"
    return "no_driver"


def reason_for(verdict):
    """The Arabic reason that belongs to a verdict."""
    if verdict not in _REASONS:
        raise ValueError("unknown verdict")
    return _REASONS[verdict]


def row(record):
    """One panel row: the slot, the class, the verdict and its reason."""
    slot, _driver, _modules = _device(record)
    verdict = verdict_for(record)
    class_name = record.get("class_name") or ""
    if not isinstance(class_name, str):
        raise ValueError("class_name must be text")
    return {
        "slot": slot,
        "class_name": class_name.strip(),
        "verdict": verdict,
        "reason": reason_for(verdict),
        "line": "{} — {}".format(class_name.strip() or slot, reason_for(verdict)),
    }


def rows(records):
    """The panel rows for every device, in slot order."""
    if not isinstance(records, list) or not records:
        raise ValueError("no devices to show")
    return sorted((row(record) for record in records), key=lambda item: item["slot"])


def counts(records):
    """How many devices fell into each verdict."""
    tally = {verdict: 0 for verdict in VERDICTS}
    for record in records or []:
        tally[verdict_for(record)] += 1
    return tally


def summary_line(records):
    """One Arabic line over the whole machine, with the numbers it is based on."""
    if not isinstance(records, list) or not records:
        raise ValueError("no devices to summarise")
    tally = counts(records)
    total = sum(tally.values())
    covered = tally["covered"]
    line = "{} من {} جهاز ليهم درايفر شغال".format(covered, total)
    if tally["kernel_module"]:
        if tally["kernel_module"] == 1:
            line += "، وواحد درايفره في الكيرنل بس مش مربوط"
        else:
            line += "، و{} ليهم درايفر في الكيرنل بس مش مربوط".format(tally["kernel_module"])
    if tally["no_driver"]:
        if tally["no_driver"] == 1:
            line += "، وواحد الكيرنل مبيقولش عنه حاجة"
        else:
            line += "، و{} الكيرنل مبيقولش عنهم حاجة".format(tally["no_driver"])
    return line + "."


def kernel_note():
    """The line the panel shows once, so nobody reads a missing driver as a broken system."""
    return "معظم تعريفات لينكس جوه الكيرنل نفسه؛ اللي مكتوب «مش مربوط» درايفره موجود ومحتاج قرار، واللي مكتوب «مبيقولش» معناها إن السؤال لسه مفتوح — مش إن الجهاز بايظ."
