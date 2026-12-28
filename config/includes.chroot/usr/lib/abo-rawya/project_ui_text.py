"""The words of the project screen, in Arabic and in English.

The owner asked that the project interface speak his language. This module holds
the words the project screen shows, each one in both languages, and answers the
one for the language he chose. A word that has no translation in that language
falls back to the other one instead of showing an empty label, and a word nobody
wrote is refused rather than shown as a key.

It draws nothing. The screen asks for a word and puts it where it belongs.
"""
LANGUAGES = ("ar", "en")
STRINGS = {
    "projects.title": ("المشاريع", "Projects"),
    "projects.new": ("مشروع جديد", "New project"),
    "projects.open": ("افتح", "Open"),
    "projects.rename": ("غيّر الاسم", "Rename"),
    "projects.delete": ("احذف", "Delete"),
    "projects.search": ("ابحث في المشاريع", "Search projects"),
    "projects.empty": ("مافيش مشاريع لسه", "No projects yet"),
    "projects.count": ("{count} مشروع", "{count} projects"),
    "editor.title": ("المحرر", "Editor"),
    "editor.save": ("احفظ", "Save"),
    "editor.preview": ("معاينة", "Preview"),
    "editor.export": ("صدّر", "Export"),
    "editor.undo": ("رجّع", "Undo"),
    "template.pick": ("اختار قالب", "Choose a template"),
    "template.search": ("ابحث في القوالب", "Search templates"),
    "theme.export": ("صدّر الثيم", "Export theme"),
    "theme.import": ("استورد ثيم", "Import theme"),
    "theme.rollback": ("رجّع الثيم القديم", "Back to the earlier theme"),
    "widgets.add": ("ضيف ودجة", "Add a widget"),
    "widgets.remove": ("شيل الودجة", "Remove the widget"),
    "settings.language": ("اللغة", "Language"),
    "settings.scale": ("حجم الشاشة", "Screen size"),
    "common.yes": ("أيوه", "Yes"),
    "common.no": ("لأ", "No"),
    "common.cancel": ("إلغاء", "Cancel"),
    "common.close": ("اقفل", "Close"),
}
KEYS = tuple(STRINGS)


def _language(value):
    if not isinstance(value, str) or value.strip().lower() not in LANGUAGES:
        raise ValueError("{} is not one of the languages".format(value))
    return value.strip().lower()


def _key(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("a label needs a key")
    return value.strip()


def _entry(key, catalogue):
    if not isinstance(catalogue, dict):
        raise ValueError("the catalogue must be a mapping")
    if key not in catalogue:
        raise ValueError("no label is written for {}".format(key))
    pair = catalogue[key]
    if not isinstance(pair, (list, tuple)) or len(pair) != 2:
        raise ValueError("{} needs a word in both languages".format(key))
    return pair


def word(key, language, catalogue=None):
    """The word for this key as it is written, before any value is filled in."""
    catalogue = STRINGS if catalogue is None else catalogue
    wanted = _key(key)
    pair = _entry(wanted, catalogue)
    language = _language(language)
    chosen = pair[0] if language == "ar" else pair[1]
    if not isinstance(chosen, str) or not chosen.strip():
        chosen = pair[1] if language == "ar" else pair[0]
    if not isinstance(chosen, str):
        raise ValueError("{} has no word at all".format(wanted))
    return chosen


def text(key, language, catalogue=None, **values):
    """The word for this key in this language, with any placeholders filled."""
    written = word(key, language, catalogue)
    try:
        return written.format(**values)
    except (KeyError, IndexError):
        raise ValueError("{} asks for a value that was not given".format(_key(key)))


def missing(catalogue=None):
    """The keys that have no word in one of the two languages."""
    catalogue = STRINGS if catalogue is None else catalogue
    if not isinstance(catalogue, dict):
        raise ValueError("the catalogue must be a mapping")
    absent = []
    for key in catalogue:
        pair = catalogue[key]
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            absent.append(key)
            continue
        if not isinstance(pair[0], str) or not pair[0].strip():
            absent.append(key)
        elif not isinstance(pair[1], str) or not pair[1].strip():
            absent.append(key)
    return absent


def catalogue(language):
    """Every word in one language, as written, ready to be handed to the screen."""
    language = _language(language)
    return {key: word(key, language) for key in STRINGS}


def count():
    """How many words the project screen has."""
    return len(STRINGS)
