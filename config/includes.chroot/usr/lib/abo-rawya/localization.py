"""Arabic and English words for the Rawya desktop shell.

This module selects and stores interface words for the project's own windows.
It does not translate third-party applications, and selecting Arabic here is not
a claim that every desktop flow is fully localized.
"""
from preferences import load, save

LANGUAGES = {"en": "English", "ar": "العربية"}
RTL_LANGUAGES = frozenset({"ar"})
DEFAULT_LANGUAGE = "en"

STRINGS = {
    "bubble_more": {"en": "More", "ar": "المزيد"},
    "bubble_less": {"en": "Less", "ar": "أقل"},
    "bubble_close": {"en": "×", "ar": "×"},
    "bubble_close_hint": {"en": "Close top bubble", "ar": "إغلاق الفقاعة العلوية"},
    "workspace": {"en": "Workspace", "ar": "مساحة العمل"},
    "mascot_studio": {"en": "Mascot Studio", "ar": "استوديو الشخصية"},
    "runtime": {"en": "Runtime", "ar": "التشغيل"},
    "design": {"en": "Design", "ar": "التصميم"},
    "files": {"en": "Files", "ar": "الملفات"},
    "opacity": {"en": "Opacity", "ar": "الشفافية"},
    "language": {"en": "Language", "ar": "اللغة"},
    "settings_title": {"en": "Rawya Design Studio — Controls", "ar": "استوديو التصميم — الإعدادات"},
    "settings_intro": {"en": "Personalize your interactive workspace", "ar": "خصّص مساحة عملك"},
    "mascot_enabled": {"en": "Mascot enabled", "ar": "تشغيل الشخصية"},
    "bubble_enabled": {"en": "Top bubble enabled", "ar": "تشغيل الفقاعة العلوية"},
    "reduced_motion": {"en": "Reduced motion", "ar": "تقليل الحركة"},
    "mascot_size": {"en": "Mascot size", "ar": "حجم الشخصية"},
    "mascot_speed": {"en": "Movement speed", "ar": "سرعة الحركة"},
    "default_file_manager": {"en": "Default file manager", "ar": "مدير الملفات الافتراضي"},
    "save_settings": {"en": "Save settings", "ar": "حفظ الإعدادات"},
    "reset_controls": {"en": "Reset controls", "ar": "إرجاع الإعدادات"},
    "saved_restart": {"en": "Saved. Restart components to apply.", "ar": "اتحفظ. أعد تشغيل المكوّنات للتطبيق."},
    "files_opened": {"en": "File manager opened", "ar": "اتفتح مدير الملفات"},
    "hub_window": {"en": "Abo Rawya — Workspace", "ar": "أبو راوي — مساحة العمل"},
    "hub_subtitle": {"en": "Your personal workspace", "ar": "مساحة عملك الشخصية"},
    "hub_search": {"en": "Find an app…", "ar": "دوّر على برنامج…"},
    "hub_undo": {"en": "Undo theme change", "ar": "تراجع عن تغيير الثيم"},
    "hub_dock": {"en": "Dock", "ar": "الشريط"},
    "hub_import": {"en": "Import theme JSON", "ar": "استيراد ثيم JSON"},
    "hub_export": {"en": "Export current theme", "ar": "تصدير الثيم الحالي"},
    "hub_edit_dock": {"en": "Edit dock favorites", "ar": "تعديل المفضلة في الشريط"},
    "hub_favorites_title": {"en": "Choose up to six favorites", "ar": "اختار لحد ستة مفضلين"},
    "hub_ready": {"en": "Ready", "ar": "جاهز"},
    "hub_matching": {"en": "{count} matching apps", "ar": "{count} برنامج مطابق"},
    "files_unavailable": {"en": "Selected file manager unavailable", "ar": "مدير الملفات المختار غير متاح"},
}

APP_NAMES = {
    "Files": {"en": "Files", "ar": "الملفات"},
    "Browser": {"en": "Browser", "ar": "المتصفح"},
    "System Settings": {"en": "System Settings", "ar": "إعدادات النظام"},
    "Top Bubble": {"en": "Top Bubble", "ar": "الفقاعة العلوية"},
    "Abshdy Mascot": {"en": "Abshdy Mascot", "ar": "الشخصية أبشدي"},
    "Mascot Studio": {"en": "Mascot Studio", "ar": "استوديو الشخصية"},
    "Mascot Playground": {"en": "Mascot Playground", "ar": "ملعب الشخصية"},
    "Document Reader": {"en": "Document Reader", "ar": "قارئ المستندات"},
    "Reversible Trash": {"en": "Reversible Trash", "ar": "سلة قابلة للرجوع"},
    "Developer Studio": {"en": "Developer Studio", "ar": "استوديو المطوّر"},
    "Behavior Studio": {"en": "Behavior Studio", "ar": "استوديو السلوك"},
    "Theme Editor": {"en": "Theme Editor", "ar": "محرر الثيمات"},
    "Design Studio": {"en": "Design Studio", "ar": "استوديو التصميم"},
    "Windows Bridge": {"en": "Windows Bridge", "ar": "جسر ويندوز"},
    "Android Manager": {"en": "Android Manager", "ar": "مدير أندرويد"},
    "Universal Runtime": {"en": "Universal Runtime", "ar": "مشغّل التطبيقات"},
}

# Arabic weekday names, indexed by Qt's dayOfWeek (1 = Monday).
ARABIC_WEEKDAYS = {1: "الاتنين", 2: "التلات", 3: "الأربع", 4: "الخميس", 5: "الجمعة", 6: "السبت", 7: "الأحد"}


def normalize(language):
    """Return a supported language code, or English for anything else."""
    return language if isinstance(language, str) and language in LANGUAGES else DEFAULT_LANGUAGE


def is_rtl(language):
    return normalize(language) in RTL_LANGUAGES


def translate(key, language=None):
    """Return the word for key. Unknown keys come back unchanged so nothing disappears."""
    entry = STRINGS.get(key)
    if not isinstance(entry, dict):
        return key
    language = normalize(language)
    return entry.get(language) or entry.get(DEFAULT_LANGUAGE) or key


def label(text, language=None):
    """Translate a known English interface word, else keep the text as given."""
    for key, entry in STRINGS.items():
        if entry.get(DEFAULT_LANGUAGE) == text:
            return translate(key, language)
    return text


def app_name(name, language=None):
    """Display name for a hub application. Unknown names are shown as they are."""
    entry = APP_NAMES.get(name)
    if not isinstance(entry, dict):
        return name
    language = normalize(language)
    return entry.get(language) or entry.get(DEFAULT_LANGUAGE) or name


def clock_text(datetime, language=None):
    if not is_rtl(language):
        return datetime.toString("ddd  HH:mm:ss")
    weekday = ARABIC_WEEKDAYS.get(datetime.date().dayOfWeek(), "")
    return f"{weekday}  {datetime.toString('HH:mm:ss')}"


def load_language():
    return normalize(load().get("interface_language"))


def save_language(language):
    """Persist the chosen language. An unsupported value is rejected, not silently stored."""
    if not isinstance(language, str) or language not in LANGUAGES:
        raise ValueError("Unsupported interface language")
    prefs = load()
    prefs["interface_language"] = language
    save(prefs)
    return language


# Families shipped with the image that can actually draw Arabic glyphs.
ARABIC_FONT_FAMILIES = ("Noto Sans Arabic", "Noto Naskh Arabic", "Noto Sans", "DejaVu Sans")


def interface_font(language=None):
    """Return a font that can draw Arabic, or None when the default font is fine.

    Qt does not fall back to another family for Arabic on its own; without this the
    interface shows empty boxes even though the words are correct.
    """
    if not is_rtl(language):
        return None
    from PyQt6.QtGui import QFont, QFontDatabase

    families = set(QFontDatabase.families())
    for family in ARABIC_FONT_FAMILIES:
        if family in families:
            return QFont(family)
    return None


def apply_font(widget, language=None):
    font = interface_font(language)
    if font is not None:
        widget.setFont(font)
    return font


def apply_direction(widget, language=None):
    """Flip a widget's layout direction for right-to-left languages."""
    from PyQt6.QtCore import Qt

    direction = Qt.LayoutDirection.RightToLeft if is_rtl(language) else Qt.LayoutDirection.LeftToRight
    widget.setLayoutDirection(direction)
    return direction
