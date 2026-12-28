"""The models the assistant could run: their size, their licence, and whether they fit.

The owner asked for a local-first assistant whose models can be swapped, upgraded
later, and shown for what they really are. This module is the catalogue behind that:
each entry carries its parameters, its quantisation, the memory it needs, where it
comes from, and the licence it is under.

It decides nothing and downloads nothing. It refuses an entry with no licence or an
unknown one, refuses an entry whose numbers do not add up, and answers which entries
fit the memory this machine has, smallest first.
"""
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)
QUANTISATIONS = ("q2_k", "q3_k_m", "q4_k_m", "q5_k_m", "q6_k", "q8_0", "f16")
MAX_TEXT = 120
UNKNOWN_LICENCES = ("", "unknown", "n/a", "none")


def _text(value, what):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a model needs its {}".format(what))
    text = value.strip()
    if len(text) > MAX_TEXT:
        raise ValueError("the {} is too long".format(what))
    return text


def _number(value, what):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("{} is a whole number".format(what))
    if value < 0:
        raise ValueError("{} cannot be below nothing".format(what))
    return value


def entry(model_id, family, params, quant, ram_mb, vram_mb, licence, source):
    """One model as the catalogue keeps it, checked before it is added."""
    if not isinstance(quant, str) or quant not in QUANTISATIONS:
        raise ValueError("{} is not a quantisation this build knows".format(quant))
    clean = {
        "id": _text(model_id, "id"),
        "family": _text(family, "family"),
        "params": _text(params, "parameter count"),
        "quant": quant,
        "ram_mb": _number(ram_mb, "memory need"),
        "vram_mb": _number(vram_mb, "graphics memory need"),
        "licence": _text(licence, "licence"),
        "source": _text(source, "source"),
    }
    if clean["licence"].strip().lower() in UNKNOWN_LICENCES:
        raise ValueError("{} does not say its licence".format(clean["id"]))
    if clean["vram_mb"] > clean["ram_mb"]:
        raise ValueError("{} asks for more graphics memory than memory".format(clean["id"]))
    return clean


def catalogue(entries):
    """The catalogue, each model once, in the order given."""
    if not isinstance(entries, (list, tuple)):
        raise ValueError("the catalogue is a list")
    kept = []
    seen = set()
    for item in entries:
        if not isinstance(item, dict):
            raise ValueError("each model is a mapping")
        model = entry(item.get("id"), item.get("family"), item.get("params"),
                      item.get("quant"), item.get("ram_mb"), item.get("vram_mb"),
                      item.get("licence"), item.get("source"))
        if model["id"] in seen:
            continue
        seen.add(model["id"])
        kept.append(model)
    return kept


def fits(model, ram_mb, vram_mb):
    """Whether this model runs inside the memory the machine actually has."""
    if not isinstance(model, dict):
        raise ValueError("a model is a mapping")
    need_ram = _number(model.get("ram_mb"), "memory need")
    need_vram = _number(model.get("vram_mb"), "graphics memory need")
    have_ram = _number(ram_mb, "memory available")
    have_vram = _number(vram_mb, "graphics memory available")
    return need_ram <= have_ram and need_vram <= have_vram


def fitting(entries, ram_mb, vram_mb):
    """The models that fit, smallest first."""
    listed = catalogue(entries)
    kept = [model for model in listed if fits(model, ram_mb, vram_mb)]
    return sorted(kept, key=lambda model: (model["ram_mb"], model["vram_mb"], model["id"]))


def largest_fitting(entries, ram_mb, vram_mb):
    """The biggest model that fits, or nothing when none does. It is a suggestion, not a choice."""
    kept = fitting(entries, ram_mb, vram_mb)
    return kept[-1] if kept else None


def licence_of(model):
    """The licence as the panel shows it, refusing to invent one."""
    if not isinstance(model, dict):
        raise ValueError("a model is a mapping")
    name = model.get("licence")
    if not isinstance(name, str) or name.strip().lower() in UNKNOWN_LICENCES:
        return {"state": REFUSED, "licence": None,
                "reason": "this model does not say its licence"}
    return {"state": OK, "licence": name.strip(),
            "reason": "under {}".format(name.strip())}


def swap(current_id, entries, wanted_id):
    """Whether another model may be swapped in, without downloading anything."""
    listed = catalogue(entries)
    if not isinstance(current_id, str):
        raise ValueError("the running model is named by its id")
    wanted = [model for model in listed if model["id"] == wanted_id]
    if not wanted:
        return {"state": REFUSED, "model": None,
                "reason": "{} is not in the catalogue".format(wanted_id)}
    if wanted_id == current_id:
        return {"state": REFUSED, "model": wanted[0],
                "reason": "{} is already the one running".format(wanted_id)}
    return {"state": OK, "model": wanted[0],
            "reason": "{} can be swapped in once it is present".format(wanted_id)}


def describe(result):
    """One short English sentence describing a catalogue answer."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned answer")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
