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

DEFAULT_LANGUAGE = "en"

# The panel's words in both languages. English is the default, like the rest of
# the interface; the window says which one it is in and the panel follows it.
WORDS = {
    "en": {
        "covered": "Driver in use",
        "kernel_module": "The driver is in the kernel but not bound",
        "no_driver": "No driver bound, and the kernel does not say why",
        "summary": "{} of {} devices have a working driver",
        "kernel_one": ", and one has a driver in the kernel that is not bound",
        "kernel_many": ", and {} have a driver in the kernel that is not bound",
        "none_one": ", and the kernel says nothing about one",
        "none_many": ", and the kernel says nothing about {}",
        "note": ("Most Linux drivers are inside the kernel itself. \"Not bound\" means the "
                 "driver is there and needs a decision, and \"the kernel does not say\" means "
                 "the question is still open - not that the device is broken."),
    },
    "ar": {
        "covered": "الدرايفر شغال",
        "kernel_module": "الدرايفر في الكيرنل بس مش مربوط",
        "no_driver": "مفيش درايفر مربوط والكيرنل مبيقولش ليه",
        "summary": "{} من {} جهاز ليهم درايفر شغال",
        "kernel_one": "، وواحد درايفره في الكيرنل بس مش مربوط",
        "kernel_many": "، و{} ليهم درايفر في الكيرنل بس مش مربوط",
        "none_one": "، وواحد الكيرنل مبيقولش عنه حاجة",
        "none_many": "، و{} الكيرنل مبيقولش عنهم حاجة",
        "note": ("معظم تعريفات لينكس جوه الكيرنل نفسه؛ اللي مكتوب «مش مربوط» درايفره موجود "
                 "ومحتاج قرار، واللي مكتوب «مبيقولش» معناها إن السؤال لسه مفتوح — مش إن الجهاز بايظ."),
    },
}


def language_of(language):
    if language not in WORDS:
        raise ValueError("a language is one of " + ", ".join(WORDS))
    return language


def words(language=DEFAULT_LANGUAGE):
    return WORDS[language_of(language)]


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


def reason_for(verdict, language=DEFAULT_LANGUAGE):
    """The reason that belongs to a verdict, in the language asked for."""
    if verdict not in VERDICTS:
        raise ValueError("unknown verdict")
    return words(language)[verdict]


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


def summary_line(records, language=DEFAULT_LANGUAGE):
    """One line over the whole machine, with the numbers it is based on."""
    if not isinstance(records, list) or not records:
        raise ValueError("no devices to summarise")
    said = words(language)
    tally = counts(records)
    total = sum(tally.values())
    covered = tally["covered"]
    line = said["summary"].format(covered, total)
    if tally["kernel_module"]:
        line += (said["kernel_one"] if tally["kernel_module"] == 1
                 else said["kernel_many"].format(tally["kernel_module"]))
    if tally["no_driver"]:
        line += (said["none_one"] if tally["no_driver"] == 1
                 else said["none_many"].format(tally["no_driver"]))
    return line + "."


def kernel_note(language=DEFAULT_LANGUAGE):
    """The line the panel shows once, so nobody reads a missing driver as a broken system."""
    return words(language)["note"]
