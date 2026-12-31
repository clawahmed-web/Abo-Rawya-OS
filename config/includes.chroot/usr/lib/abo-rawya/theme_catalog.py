"""A hundred templates that are actually usable, and honest about what they are.

The owner's rule asks for a hundred functional templates that can be customised.
A hundred hand-drawn themes would be a hundred files nobody maintains; what this
module does instead is build a catalogue that is deterministic: ten families, ten
palettes each, and every entry carries the same settings a theme needs — colours,
corner radius, motion and density.

Four rules hold:

* Every entry is valid by construction, and the catalogue says the same thing
  every time it is built. Same families, same palettes, same ids.
* Contrast is checked, not assumed. A pair whose text on background is under the
  readable ratio is flagged in the entry rather than shipped quietly.
* A customisation is checked key by key: an unknown key or a colour that is not
  a hex colour is refused, not stored.
* These are settings, not artwork. The catalogue says so in its own line.
"""
MAX_TEMPLATES = 100
MIN_CONTRAST = 4.5

FAMILIES = (
    ("calm", "هادي"),
    ("focus", "تركيز"),
    ("warm", "دافي"),
    ("cool", "بارد"),
    ("night", "ليلي"),
    ("paper", "ورقي"),
    ("glass", "زجاجي"),
    ("bold", "جريء"),
    ("mint", "نعناعي"),
    ("sand", "رملي"),
)

PALETTES = (
    ("#101418", "#f5f7fa", "#3b82f6"),
    ("#f7f8fa", "#101418", "#2563eb"),
    ("#1b1b1f", "#f2efe9", "#f97316"),
    ("#0f172a", "#e2e8f0", "#22d3ee"),
    ("#111827", "#f9fafb", "#8b5cf6"),
    ("#fdf6e3", "#2d2a24", "#b45309"),
    ("#0b0f14", "#dbe7ef", "#38bdf8"),
    ("#000000", "#ffffff", "#ef4444"),
    ("#0f1f1a", "#e7f5ee", "#10b981"),
    ("#f4ede4", "#2f2a24", "#a16207"),
)

SETTINGS = ("radius", "motion", "density")
RADII = ("sharp", "soft", "round")
MOTIONS = ("off", "subtle", "full")
DENSITIES = ("compact", "normal", "roomy")

BAD_KEY = "الإعداد ده مش من إعدادات القالب."
BAD_COLOUR = "اللون لازم يكون hex من ٦ خانات."
BAD_RADIUS = "الاستدارة sharp أو soft أو round."
BAD_MOTION = "الحركة off أو subtle أو full."
BAD_DENSITY = "الكثافة compact أو normal أو roomy."


def _channel(value):
    value = value / 255.0
    return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4


def luminance(colour):
    """Relative luminance of a hex colour, the way contrast is measured."""
    if not isinstance(colour, str) or len(colour) != 7 or not colour.startswith("#"):
        raise ValueError(BAD_COLOUR)
    try:
        red = int(colour[1:3], 16)
        green = int(colour[3:5], 16)
        blue = int(colour[5:7], 16)
    except ValueError:
        raise ValueError(BAD_COLOUR)
    return 0.2126 * _channel(red) + 0.7152 * _channel(green) + 0.0722 * _channel(blue)


def contrast(first, second):
    """The contrast ratio between two colours."""
    one = luminance(first)
    two = luminance(second)
    high, low = max(one, two), min(one, two)
    return round((high + 0.05) / (low + 0.05), 2)


def _entry(family, name, palette, index):
    background, text, accent = palette
    return {
        "id": "{}-{:02d}".format(family, index + 1),
        "name": "{} {}".format(name, index + 1),
        "family": family,
        "colors": {"background": background, "text": text, "accent": accent},
        "radius": RADII[index % len(RADII)],
        "motion": MOTIONS[index % len(MOTIONS)],
        "density": DENSITIES[index % len(DENSITIES)],
        "contrast": contrast(text, background),
    }


def catalogue():
    """The hundred templates, in a fixed order, the same every time."""
    entries = []
    for family, name in FAMILIES:
        for index, palette in enumerate(PALETTES):
            entries.append(_entry(family, name, palette, index))
    return entries[:MAX_TEMPLATES]


def low_contrast(entries=None):
    """The entries whose text would be hard to read on its own background."""
    chosen = catalogue() if entries is None else list(entries)
    return [entry["id"] for entry in chosen if entry["contrast"] < MIN_CONTRAST]


def by_family(family):
    """The templates of one family, or a refusal for a family that is not there."""
    names = [key for key, _ in FAMILIES]
    if family not in names:
        raise ValueError("العيلة دي مش موجودة: {}".format(family))
    return [entry for entry in catalogue() if entry["family"] == family]


def customise(entry, changes):
    """A copy of the entry with the changes applied, or a refusal."""
    if not isinstance(entry, dict) or "colors" not in entry:
        raise ValueError("القالب محتاج ألوانه.")
    if not isinstance(changes, dict):
        raise ValueError("التخصيص لازم يكون خريطة.")
    updated = {"id": entry.get("id"), "name": entry.get("name"),
               "family": entry.get("family"),
               "colors": dict(entry["colors"]),
               "radius": entry.get("radius"), "motion": entry.get("motion"),
               "density": entry.get("density")}
    for key, value in changes.items():
        if key in ("background", "text", "accent"):
            luminance(value)
            updated["colors"][key] = value
        elif key == "radius":
            if value not in RADII:
                raise ValueError(BAD_RADIUS)
            updated["radius"] = value
        elif key == "motion":
            if value not in MOTIONS:
                raise ValueError(BAD_MOTION)
            updated["motion"] = value
        elif key == "density":
            if value not in DENSITIES:
                raise ValueError(BAD_DENSITY)
            updated["density"] = value
        else:
            raise ValueError(BAD_KEY)
    updated["contrast"] = contrast(updated["colors"]["text"], updated["colors"]["background"])
    return updated


def describe(count, flagged):
    """One Arabic line for the panel."""
    line = "{} قالب جاهز للتخصيص.".format(count)
    if flagged:
        line += " و{} قالب التباين فيه ضعيف.".format(len(flagged))
    line += " دي إعدادات مش رسومات."
    return line
