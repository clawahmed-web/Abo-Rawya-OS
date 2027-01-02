"""The settings the shell really has: what each one is, and what it is now.

One owner per question again. The language comes from `language_choice`, the
themes from `themes`, the blur plan from `glass_budget`, the frame rate from
`repaint_gate`, and everything is stored by `preferences`. This module does not
keep a second copy of any of them: it reads the current values from those owners
and writes a change back through `preferences`, which validates it again.

A setting nobody can act on is not offered. Every field here is one the shell
uses when it draws itself, so saving it changes what the program does:

- language     - the words and the direction of the whole window
- theme        - the colours the window and its glass are drawn with
- glass_quality- how many frost layers the glass may use
- max_fps      - the fastest the window is allowed to redraw
- storage_dir  - where the program keeps what it writes (backups, logs)
"""
import os
from pathlib import Path

import glass_budget
import language_choice
import preferences
import repaint_gate
import themes

DEFAULT_LANGUAGE = "en"

# What each field is called, in both languages.
LABELS = {
    "en": {
        "language": "Language",
        "theme": "Theme",
        "glass_quality": "Glass quality",
        "max_fps": "Frame rate",
        "storage_dir": "Storage folder",
        "performance": "Performance - one layer",
        "balanced": "Balanced - two layers",
        "quality": "Quality - every layer",
        "save": "Save",
        "saved": "Saved: ",
        "nothing": "Nothing changed.",
        "restart": "The language applies the next time the window opens.",
        "storage_default": "Default folder",
        "fps_suffix": " fps",
        "not_a_folder": "That folder does not exist or cannot be written to.",
        "title": "Settings",
    },
    "ar": {
        "language": "اللغة",
        "theme": "المظهر",
        "glass_quality": "جودة الزجاج",
        "max_fps": "معدل الرسم",
        "storage_dir": "مكان التخزين",
        "performance": "أداء — طبقة واحدة",
        "balanced": "متوازن — طبقتين",
        "quality": "جودة — كل الطبقات",
        "save": "احفظ",
        "saved": "اتحفظ: ",
        "nothing": "مفيش حاجة اتغيرت.",
        "restart": "اللغة بتتطبق لما النافذة تفتح تاني.",
        "storage_default": "الفولدر الافتراضي",
        "fps_suffix": " إطار/ث",
        "not_a_folder": "الفولدر ده مش موجود أو مش ممكن الكتابة فيه.",
        "title": "الإعدادات",
    },
}

FIELD_ORDER = ("language", "theme", "glass_quality", "max_fps", "storage_dir")


def language_of(language):
    if language not in LABELS:
        raise ValueError("a language is one of " + ", ".join(LABELS))
    return language


def words(language=DEFAULT_LANGUAGE):
    return LABELS[language_of(language)]


def default_storage():
    """Where the program writes when the owner has not chosen a folder."""
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return str(Path(base) / "abo-rawya")


def storage_folder(value=None):
    """The folder in use: the chosen one, or the default when none was chosen."""
    if value is None:
        value = preferences.load().get("storage_dir") or ""
    return value or default_storage()


def _language_options():
    return [("en", "English"), ("ar", "العربية")]


def _theme_options():
    return [(theme.id, theme.name) for theme in themes.PRESETS.values()]


def _quality_options(language):
    said = words(language)
    return [(name, said[name]) for name in glass_budget.QUALITIES]


def options(field_id, language=DEFAULT_LANGUAGE):
    """What a field may be set to, as (value, what to call it)."""
    if field_id == "language":
        return _language_options()
    if field_id == "theme":
        return _theme_options()
    if field_id == "glass_quality":
        return _quality_options(language)
    if field_id == "max_fps":
        return (repaint_gate.MIN_FPS, repaint_gate.MAX_FPS)
    if field_id == "storage_dir":
        return ("path",)
    raise ValueError("no such setting: " + str(field_id))


def current(path=None):
    """Every setting's value as it is now, from the module that stores it."""
    stored = preferences.load(path)
    return {
        "language": stored.get("interface_language", DEFAULT_LANGUAGE),
        "theme": stored.get("theme", "aurora"),
        "glass_quality": stored.get("glass_quality", "balanced"),
        "max_fps": stored.get("max_fps", repaint_gate.DEFAULT_MAX_FPS),
        "storage_dir": storage_folder(stored.get("storage_dir") or ""),
    }


def _checked(field_id, value):
    """One value, checked by the owner of that question."""
    if field_id == "language":
        return language_choice.base(value)
    if field_id == "theme":
        if value not in themes.PRESETS:
            raise ValueError("no such theme: " + str(value))
        return value
    if field_id == "glass_quality":
        if value not in glass_budget.QUALITIES:
            raise ValueError("glass quality is one of " + ", ".join(glass_budget.QUALITIES))
        return value
    if field_id == "max_fps":
        return repaint_gate.checked_fps(value)
    if field_id == "storage_dir":
        folder = Path(str(value)).expanduser()
        if not folder.is_dir() or not os.access(str(folder), os.W_OK):
            raise ValueError("not_a_folder")
        return str(folder)
    raise ValueError("no such setting: " + str(field_id))


def save(changes, path=None):
    """Store the settings that changed, and answer what really changed.

    A value that is already stored is not written again, so "nothing changed" is
    a real answer and not a save that quietly did nothing.
    """
    if not isinstance(changes, dict):
        raise ValueError("changes come as a mapping")
    unknown = [key for key in changes if key not in FIELD_ORDER]
    if unknown:
        raise ValueError("no such setting: " + ", ".join(sorted(unknown)))
    checked = {key: _checked(key, value) for key, value in changes.items()}
    stored = preferences.load(path)
    before = current(path)
    changed = {key: value for key, value in checked.items() if before.get(key) != value}
    if not changed:
        return {}
    stored.update(changed)
    preferences.save(stored, path)
    return changed


def screen(language=DEFAULT_LANGUAGE):
    """The page as data: the fields, their values, and what saving says."""
    said = words(language)
    values = current()
    fields = []
    for field_id in FIELD_ORDER:
        field = {"id": field_id, "label": said[field_id], "value": values[field_id]}
        if field_id == "max_fps":
            field["kind"] = "number"
            field["minimum"], field["maximum"] = options(field_id)
            field["suffix"] = said["fps_suffix"]
        elif field_id == "storage_dir":
            field["kind"] = "path"
        else:
            field["kind"] = "choice"
            field["options"] = options(field_id, language)
        fields.append(field)
    return {"title": said["title"], "fields": fields, "values": values}
