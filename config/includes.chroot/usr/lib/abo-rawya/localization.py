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
    "bubble_less": {"en": "Less", "ar": "تصغير"},
    "bubble_close": {"en": "×", "ar": "×"},
    "bubble_close_hint": {"en": "Close top bubble", "ar": "إغلاق الفقاعة العلوية"},
    "workspace": {"en": "Workspace", "ar": "مساحة العمل"},
    "mascot_studio": {"en": "Mascot Studio", "ar": "استوديو الشخصية"},
    "runtime": {"en": "Runtime", "ar": "التشغيل"},
    "design": {"en": "Design", "ar": "التصميم"},
    "files": {"en": "Files", "ar": "الملفات"},
    "opacity": {"en": "Opacity", "ar": "الشفافية"},
    "feed_snack": {"en": "Feed snack", "ar": "لقمة"},
    "refill_bowl": {"en": "Refill bowl", "ar": "املأ الطبق"},
    "fullness": {"en": "Fullness %p%", "ar": "الشبع %p%"},
    "task_done": {"en": "Done: ", "ar": "خلص: "},
    "task_failed": {"en": "Failed: ", "ar": "فشل: "},
    "drop_hint": {"en": "Drop a file or a link here", "ar": "اسحب ملف أو لينك هنا"},
    "island_subtitle": {"en": "Abo Rawya OS · live session", "ar": "أبو راوية أو إس · جلسة مباشرة"},
    "mascot": {"en": "Mascot", "ar": "الشخصية"},
    "language": {"en": "Language", "ar": "اللغة"},
    "language_name": {"en": "English", "ar": "عربي"},
    "stat_cpu": {"en": "CPU", "ar": "المعالج"},
    "stat_ram": {"en": "RAM", "ar": "الذاكرة"},
    "stat_disk": {"en": "Disk", "ar": "القرص"},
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
    "fm_title": {"en": "Choose your file manager", "ar": "اختار مدير الملفات"},
    "fm_intro": {"en": "Choose your default folder app. Both can remain installed. KDE Plasma stays your desktop.", "ar": "اختار البرنامج اللي بيفتح الفولدرات افتراضيًا. الاتنين ينفع يفضلوا مثبَّتين، وسطح المكتب KDE بيفضل زي ما هو."},
    "fm_dolphin": {"en": "Dolphin — KDE integration, split view", "ar": "دولفين — تكامل مع كيدي وتقسيم النافذة"},
    "fm_nemo": {"en": "Nemo — traditional file browsing, tabs", "ar": "نيمو — تصفّح تقليدي بتبويبات"},
    "fm_not_installed": {"en": " (not installed)", "ar": " (مش مثبَّت)"},
    "fm_use": {"en": "Use selected manager", "ar": "استخدم المدير المختار"},
    "fm_later": {"en": "Decide later", "ar": "أقرر بعدين"},
    "fm_keep": {"en": "Keep current settings and don't ask again", "ar": "خلّي الإعدادات الحالية وما تسألنيش تاني"},
    "fm_choose_installed": {"en": "Choose an installed manager", "ar": "اختار مدير مثبَّت"},
    "status_ram": {"en": "RAM {value}%", "ar": "الذاكرة {value}٪"},
    "status_ram_unknown": {"en": "RAM unavailable", "ar": "الذاكرة غير متاحة"},
    "status_up": {"en": "Up {hours}h {minutes}m", "ar": "التشغيل {hours}س {minutes}د"},
    "status_up_unknown": {"en": "Uptime unavailable", "ar": "مدة التشغيل غير متاحة"},
    "status_battery": {"en": "Battery {value}%", "ar": "البطارية {value}٪"},
    "status_charging": {"en": " charging", "ar": " بتتشحن"},
    "hub_import": {"en": "Import theme JSON", "ar": "استيراد ثيم JSON"},
    "hub_export": {"en": "Export current theme", "ar": "تصدير الثيم الحالي"},
    "hub_edit_dock": {"en": "Edit dock favorites", "ar": "تعديل المفضلة في الشريط"},
    "hub_favorites_title": {"en": "Choose up to six favorites", "ar": "اختار لحد ستة مفضلين"},
    "hub_ready": {"en": "Ready", "ar": "جاهز"},
    "hub_matching": {"en": "{count} matching apps", "ar": "{count} برنامج مطابق"},
    "files_unavailable": {"en": "Selected file manager unavailable", "ar": "مدير الملفات المختار غير متاح"},
    "app_name": {"en": "Abo Rawya OS", "ar": "أبو راوي أو إس"},
    "window_first_start": {"en": "First start", "ar": "البداية الأولى"},
    "window_install": {"en": "Install", "ar": "التثبيت"},
    "window_update": {"en": "Update", "ar": "التحديث"},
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


def dialog_language(stored=None):
    """Language a dialog should open in: the user's own pick, else the interface.

    The stored default is English, so an English value alone cannot tell an
    explicit choice from "never chosen"; the saved flag does. A stored Arabic
    value is always the user's own pick.
    """
    prefs = load()
    if stored == "ar":
        return "ar"
    if prefs.get("installation_modes_language_set"):
        return prefs.get("installation_modes_language") or load_language()
    return load_language()


def localize(widget, language=None):
    """Translate the labels a window already built, and turn it the way it reads.

    Translating the words without setting the direction leaves an Arabic window laid
    out left to right: the text is right and the shape is wrong. The two answers belong
    together, so this asks `apply_direction` as well - one owner for the direction, one
    place that remembers to ask it. Unknown text is left alone.
    """
    language = language or load_language()
    apply_direction(widget, language)
    if normalize(language) != "ar":
        return widget
    from PyQt6.QtWidgets import QLabel, QPushButton, QCheckBox, QLineEdit, QComboBox
    for cls in (QLabel, QPushButton, QCheckBox):
        for child in widget.findChildren(cls):
            text = child.text()
            if text:
                translated = bridge(text, language)
                if translated != text:
                    child.setText(translated)
    for child in widget.findChildren(QLineEdit):
        text = child.placeholderText()
        if text:
            child.setPlaceholderText(bridge(text, language))
    for child in widget.findChildren(QComboBox):
        for index in range(child.count()):
            text = child.itemText(index)
            translated = bridge(text, language)
            if translated != text:
                child.setItemText(index, translated)
    title = widget.windowTitle()
    if title:
        widget.setWindowTitle(bridge(title, language))
    return widget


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

_WINDOWS_BRIDGE_AR = {
    # The file-manager preview draws another program's window, but the words in it are
    # read by the owner, so they follow the interface language like everything else.
    "‹   ›   ↑   Home / Documents": "‹   ›   ↑   الرئيسية / المستندات",
    "PLACES": "الأماكن",
    "Tool": "الأداة",
    "Purpose": "الغرض",
    "Status": "الحالة",
    "Package": "الحزمة",
    "Installed": "مثبّتة",
    "Not found": "مش موجودة",
    # A tool's purpose is a description, so it follows the interface language. The
    # tool's own name and the language it is for (C, C++, Java, SQL) are names and stay.
    "Shell": "صدفة أوامر",
    "Source editing": "تحرير الكود",
    "Interpreter": "مفسّر",
    "Version control": "تحكم بالإصدارات",
    "IDE": "بيئة تطوير متكاملة",
    "Android IDE": "بيئة تطوير أندرويد",
    "Qt IDE": "بيئة تطوير Qt",
    "Python IDE": "بيئة تطوير بايثون",
    "JVM IDE": "بيئة تطوير JVM",
    "External optional": "خارجي — اختياري",
    "▰  Work": "▰  العمل",
    "▰  Photos": "▰  الصور",
    "▰  Music": "▰  الموسيقى",
    "▰  Projects": "▰  المشاريع",
    "\nAttach read-only in Windows Bridge/VM manager and run APP.EXE manually in the isolated guest. Guest isolation is not verified by this export.":
        "\nعلّقه للقراءة فقط من مدير Windows Bridge/الجهاز الوهمي وشغّل APP.EXE بإيدك جوه الضيف المعزول. التصدير ده مابيثبتش إن العزل شغال.",
    "\nUse the selected trusted Proton installation. UMU may need to download an initial runtime. No anti-cheat bypass. Only a single EXE is staged; adjacent files are not included.":
        "\nاستخدم تثبيت Proton الموثوق المختار. UMU ممكن يحتاج ينزّل runtime أول مرة. مفيش تجاوز لأي anti-cheat. ملف EXE واحد بس بيتحضّر؛ الملفات اللي جنبه مش داخلة.",
    "Home": "الرئيسية",
    "Documents": "المستندات",
    "Downloads": "التنزيلات",
    "Trash": "السلة",
    "Choose your companion — {count} appearances": "اختار رفيقك — {count} شكل",
    " · {distinct} different drawings": " · منهم {distinct} رسمة مختلفة",
    'grid': 'شبكة',
    'list': 'قائمة',
    'compact': 'مضغوط',
    'bottom': 'تحت',
    'left': 'شمال',
    'right': 'يمين',
    'Cursor game': 'لعبة المؤشر',
    'Idle animation': 'حركة وقت السكون',
    'Program bounded companion behavior': 'برمجة سلوك محدود للرفيق',
    'Rawya — Behavior Studio': 'روّية — استوديو السلوك',
    'Restart the mascot to apply.': 'شغّل الشخصية من جديد عشان يتطبق.',
    'Save rules': 'احفظ القواعد',
    'Sleep delay': 'مدة قبل النوم',
    'alternate': 'بالتبادل',
    'chase': 'مطاردة',
    'flee': 'هروب',
    'off': 'مقفول',
    'Launch selected': 'شغّل المحدد',
    'Local development tools — installed state': 'أدوات التطوير المحلية — حالة التثبيت',
    'Optional IDEs are not installed automatically.': 'بيئات التطوير الاختيارية مش بتتثبت لوحدها.',
    'Rawya Developer Studio': 'روّية — استوديو المطور',
    'Refresh availability': 'حدّث التوفر',
    'Rawya Mascot Playground': 'روّية — ملعب الشخصية',
    'Cancel': 'إلغاء',
    'Confirm default file manager': 'تأكيد مدير الملفات الافتراضي',
    'Set {} as your default folder application? This does not replace the Plasma desktop.': 'أخلّي {} هو برنامج الفولدرات الافتراضي؟ ده مش بيغيّر سطح مكتب Plasma.',
    'Default file manager confirmed and saved.': 'مدير الملفات الافتراضي اتأكد واتحفظ.',
    'Selected file manager is not installed': 'مدير الملفات اللي اخترته مش متثبّت',
    'Check installed packages / simulate APT': 'افحص الحزم المثبتة / جرّب APT',
    'Choose optional modes to plan. Core security stays selected.': 'اختار المودات الاختيارية للتخطيط. أمان النظام الأساسي بيفضل مختار.',
    'Core system (required)': 'النظام الأساسي (مطلوب)',
    'Creative / Media': 'إبداع / وسائط',
    'Cybersecurity Lab': 'معمل الأمن السيبراني',
    'Development': 'تطوير',
    'Estimate download and disk space (offline)': 'قدّر التنزيل والمساحة (بدون إنترنت)',
    'Everyday': 'الاستخدام اليومي',
    'Gaming': 'ألعاب',
    'Installation modes': 'مودات التثبيت',
    'Language': 'اللغة',
    'Office': 'مكتب',
    'Package plan (not installed status)': 'خطة الحزم (مش حالة تثبيت)',
    'Save choices only': 'احفظ الاختيارات بس',
    'Stage previous selection': 'جهّز الاختيار السابق',
    'Windows compatibility': 'توافق ويندوز',
    'Authorized defensive practice only. Tools are not launched or installed here. No isolated VM has been created.': 'تمرين دفاعي بإذن بس. الأدوات مش بتتفتح ولا بتتثبت من هنا. مفيش جهاز معزول اتعمل.',
    'Calculated SHA-256': 'SHA-256 المحسوب',
    'Check file integrity': 'افحص سلامة الملف',
    'Check installed tools': 'افحص الأدوات المثبتة',
    'Choose an authorized regular file (up to 64 MiB). Compare against a trusted digest when available. A match does not prove a file is safe.': 'اختار ملف عادي بإذن (لحد ٦٤ ميجا). قارنه ببصمة موثوقة لو موجودة. التطابق مش دليل إن الملف آمن.',
    'Choose file…': 'اختار ملف…',
    'Close': 'اقفل',
    'Cybersecurity Lab — Defensive tools': 'معمل الأمن السيبراني — أدوات دفاعية',
    'Cybersecurity profile not requested in saved choices.': 'بروفايل الأمن السيبراني مش مطلوب في الاختيارات المحفوظة.',
    'Expected SHA-256 (optional)': 'SHA-256 المتوقع (اختياري)',
    'I own this file or have permission to inspect it.': 'الملف ده بتاعي أو معايا إذن أفحصه.',
    'Network analysis and isolated practice environments are planned separately; no network scans, packet capture or web tests run here.': 'تحليل الشبكة وبيئات التمرين المعزولة مخططين لوحدهم؛ مفيش فحص شبكة ولا التقاط حزم ولا اختبارات ويب بتشتغل هنا.',
    'No file selected': 'مفيش ملف مختار',
    'English': 'الإنجليزية',

    'Rawya — Windows Bridge': 'روّية — جسر ويندوز',
    'Review VM configuration': 'مراجعة إعدادات الجهاز',
    'Check host readiness': 'افحص جاهزية الجهاز',
    'Estimate Windows guest resources': 'قدّر موارد الجهاز لويندوز',
    'Create new virtual disk': 'اعمل قرص افتراضي جديد',
    'Review existing virtual disk': 'راجع قرص افتراضي موجود',
    'Review installer ISO': 'راجع ملف تثبيت ISO',
    'Review and create Windows VM': 'راجع واعمل جهاز ويندوز',
    'Check default NAT network': 'افحص شبكة NAT الافتراضية',
    'Start default NAT network': 'شغّل شبكة NAT الافتراضية',
    'Inspect selected guest NICs': 'افحص كروت الشبكة للجهاز المختار',
    'Inspect selected guest DHCP leases': 'افحص عناوين DHCP للجهاز المختار',
    'Inspect guest-reported network interfaces': 'افحص الشبكة اللي الجهاز نفسه بتبلّغ عنها',
    'Compare guest addresses with DHCP leases': 'قارن عناوين الجهاز بعناوين DHCP',
    'Check QEMU guest-agent health and capabilities': 'افحص حالة وكيل QEMU وإمكانياته',
    'Audit last network report for identifiers (local)': 'راجع تقرير الشبكة الأخير على المعرفات (محلي)',
    'Diagnose selected guest network (read-only)': 'شخّص شبكة الجهاز المختار (قراءة فقط)',
    'Export last network report (includes guest IP/MAC details)': 'صدّر تقرير الشبكة الأخير (فيه IP وMAC الجهاز)',
    'Export privacy-redacted network report': 'صدّر تقرير شبكة من غير بيانات حساسة',
    'Review saved network report (offline)': 'راجع تقرير شبكة محفوظ (بدون إنترنت)',
    'Compare two saved network reports (offline)': 'قارن تقريرين محفوظين (بدون إنترنت)',
    'Export last offline comparison (metadata only)': 'صدّر آخر مقارنة (بيانات وصفية بس)',
    'Review saved comparison summary (offline)': 'راجع ملخص المقارنة المحفوظ (بدون إنترنت)',
    'Select an existing, licensed Windows VM. Rawya does not install or bundle Windows. Other guests may appear; verify your selection.': 'اختار جهاز ويندوز موجود وعندها ترخيص. روّية مش بتسطّب ويندوز ولا بتحطّه معاها. ممكن تظهر أجهزة تانية، فتأكد من اختيارك.',
    'Host readiness has not been checked.': 'جاهزية الجهاز لسه ما اتفحصتش.',
    'Guest resource estimate not calculated.': 'تقدير موارد الجهاز لسه ما اتحسبش.',
    'No virtual disk selected.': 'مفيش قرص افتراضي مختار.',
    'No installer ISO selected.': 'مفيش ملف تثبيت مختار (ISO).',
    'Default NAT network has not been checked.': 'شبكة NAT الافتراضية لسه ما اتفحصتش.',
    'No guest queried. Windows must already be configured.': 'ما اتسألش أي جهاز. ويندوز لازم يكون متظبّط قبل كده.',
    'Review a virtual disk and licensed installer ISO first.': 'راجع قرص افتراضي وملف تثبيت ISO مرخّص الأول.',
    'Review configuration. Creating the guest may allow later writes to the selected disk.': 'راجع الإعدادات. إنشاء الجهاز ممكن يسمح بكتابة على القرص المختار بعدين.',
    'Select a guest first.': 'اختار VM الأول.',
    'Selected guest has no network interfaces in its current libvirt XML.': 'الجهاز المختار ملهاش كروت شبكة في إعداد libvirt الحالي.',
    'No DHCP lease is currently reported for the selected guest. This does not rule out a static guest address.': 'مفيش عنوان DHCP متسجّل حاليًا للجهاز المختار، وده مش معناه إنه مفيش عنوان ثابت.',
    'The guest agent reported no network interfaces.': 'وكيل الجهاز ما بلّغش عن أي كروت شبكة.',
    'Compare two saved network reports before exporting a comparison.': 'قارن تقريرين محفوظين قبل ما تصدّر مقارنة.',
    'Run a guest network diagnosis before auditing its privacy.': 'شغّل تشخيص شبكة الجهاز قبل ما تراجع الخصوصية.',
    'Run a guest network diagnosis before exporting.': 'شغّل تشخيص شبكة الجهاز قبل التصدير.',
    'active': 'شغّالة',
    'inactive': 'واقفة',
    'started.': 'اتشغّلت.',
    'already active.': 'شغّالة بالفعل.',
    'Guest display requested': 'اتطلب عرض شاشة الجهاز',
    'Guest display launch failed': 'فتح شاشة الجهاز فشل',
    'Request submitted. Refresh to verify guest state.': 'الطلب اتبعت. اعمل تحديث عشان تتأكد من حالة الجهاز.',
    'Refresh local guests': 'حدّث قائمة الأجهزة',
    'Start selected guest': 'شغّل الجهاز المختار',
    'Request graceful shutdown': 'اطلب إغلاق آمن للجهاز',
    'Open guest display': 'افتح شاشة الجهاز',
    'Local virtual machines': 'الأجهزة الافتراضية الموجودة',
    'Language': 'اللغة',
    'Mascot enabled': 'فعّل الشخصية',
    'Top bubble enabled': 'فعّل الفقاعة العلوية',
    'Reduced motion': 'حركة أقل',
    'Mascot size': 'حجم الشخصية',
    'Movement speed': 'سرعة الحركة',
    'Default file manager': 'مدير الملفات الافتراضي',
    'Apply file manager default': 'طبّق مدير الملفات الافتراضي',
    'Compare file managers': 'قارن مديري الملفات',
    'Installation modes | مودات التثبيت': 'مودات التثبيت',
    'Storage preflight — read-only': 'فحص التخزين قبل التثبيت — قراءة فقط',
    'Cybersecurity Lab | معمل الأمن السيبراني': 'معمل الأمن السيبراني',
    'Save settings': 'احفظ الإعدادات',
    'Reset controls': 'رجّع الإعدادات الافتراضية',
    'Restart the mascot and bubble to apply changes.': 'أعد تشغيل الشخصية والفقاعة عشان التغييرات تتطبق.',
    'Rawya Design Studio — Controls': 'روّية ديزاين ستوديو — التحكم',
    'Personalize your interactive workspace': 'ظبّط مساحة شغلك التفاعلية',
    'Storage preflight — read-only': 'فحص التخزين — قراءة فقط',
    'Required capacity (GiB):': 'السعة المطلوبة (GiB):',
    'Safety reserve (GiB):': 'هامش الأمان (GiB):',
    'Inventory has not been read yet.': 'لسه ما اتقرأش جرد الأجهزة.',
    'Rescan devices': 'افحص الأجهزة التانية',
    'Look in:': 'المكان:',
    'Directories:': 'المجلدات:',
    'Directories': 'المجلدات',
    'Folder': 'مجلد',
    'File': 'ملف',
    'Drive': 'قرص',
    'Files of type:': 'نوع الملف:',
    'File name:': 'اسم الملف:',
    'Close': 'اقفل',
    'contains mounted filesystem': 'فيه نظام ملفات متركّب',
    'device is read-only': 'الجهاز للقراءة بس',
    'removable or external': 'قابل للفصل أو خارجي',
    'system or boot device': 'جهاز النظام أو الإقلاع',
    'Rawya Universal Runtime': 'روّية — مشغّل التطبيقات',
    'Inspect a package before running it. No file is executed automatically.': 'افحص الحزمة قبل ما تشغّلها. مفيش ملف بيتنفّذ لوحده.',
    'Choose application': 'اختار تطبيق',
    'Install APK in Waydroid': 'Waydroid — تثبيت APK',
    'Open Android desktop': 'افتح سطح مكتب أندرويد',
    'Export standalone APK': 'APK — صدّر نسخة مستقلة',
    'Abshdy — Reversible Trash': 'أبشدي — سلة قابلة للرجوع',
    'Drop a file here to feed Abshdy. You can restore it later.': 'اسحب ملف هنا عشان تطعم أبشدي. تقدر ترجّعه بعدين.',
    'Choose a file to trash': 'اختار ملف تحطه في السلة',
    'Restore selected file': 'رجّع الملف المختار',
    'Abshdy — Home': 'أبشدي — البيت',
    'Abshdy Home': 'بيت أبشدي',
    'Come home': 'تعالى البيت',
    'Collapse': 'صغّر',
    'Feed snack': 'اطعمه سناك',
    'Refill bowl': 'املا الطبق',
    'Abshdy — Mascot Studio': 'أبشدي — استوديو الشخصية',
    'Choose your companion — 25 appearances': 'اختار رفيقك — ٢٥ شكل',
    'Animal': 'النوع',
    'Appearance': 'الشكل',
    'Preview signature motion': 'شوف الحركة المميزة',
    'Import reference sheet': 'هات صورة مرجعية',
    'Save companion': 'احفظ الشخصية',
    'Revert unsaved selection': 'رجّع الاختيار غير المحفوظ',
    'Restart the mascot to apply the saved appearance.': 'أعد تشغيل الشخصية عشان الشكل المحفوظ يتطبق.',
    'Rawya — Theme Editor': 'روّية — محرّر الثيم',
    'Pick': 'اختار',
    'Layout': 'التخطيط',
    'Dock preference': 'تفضيل الشريط',
    'Radius': 'الاستدارة',
    'Motion preference': 'تفضيل الحركة',
    'Preview application tile': 'شوف شكل أيقونة التطبيق',
    'Save new theme': 'احفظ ثيم جديد',
    'Rawya — Android applications': 'روّية — تطبيقات أندرويد',
    'Refresh installed apps': 'حدّث التطبيقات المثبَّتة',
    'Launch selected': 'شغّل المختار',
    'Select Refresh to query the configured session.': 'دوس «حدّث» عشان تسأل الجلسة الشغالة.',
    'Stop Android': 'تأكيد إيقاف أندرويد',
    'Stop the Android session? Running Android applications will close.': 'أوقّف جلسة أندرويد؟ التطبيقات الشغالة هتقفل.',
    'Session request submitted; refresh to check': 'الطلب اتبعت، اعمل تحديث عشان تتأكد',
    'Session request failed': 'الطلب فشل',
    'No Android applications listed yet. Press “Refresh installed apps”.': 'لسه مفيش تطبيقات ظاهرة — دوس «حدّث التطبيقات المثبّتة».',
    ' applications': ' تطبيق',
    'Abshdy document reader': 'قارئ مستندات أبشدي',
    'Drop a local text document, or choose a file.': 'اسحب مستند نصي من جهازك، أو اختار ملف.',
    'Choose document': 'اختار مستند',
    'id': 'المعرّف',
    'name': 'الاسم',
    'background': 'الخلفية',
    'surface': 'السطح',
    'accent': 'اللون المميز',
    'text': 'النص',
    'hover': 'لون التمرير',
    'Valid theme': 'الثيم صالح',
    'Saved. Reopen Workspace to select.': 'اتحفظ. افتح مساحة العمل تاني عشان تختاره.',
    'Start Android session': 'شغّل جلسة أندرويد',
    'Stop Android session': 'وقّف جلسة أندرويد',
    'Restart Android session': 'أعد تشغيل جلسة أندرويد',
    'No document open yet. Drop a file or press “Choose document”.': 'لسه مفيش مستند مفتوح. اسحب ملف أو دوس «اختار مستند».',
    'No reference sheet saved': 'مفيش صورة مرجعية محفوظة',
    'Reference stored — not a rendered model': 'المرجع متخزّن — مش موديل متعمول رندر',
    'Rawya Universal Runtime': 'روّية — مشغّل التطبيقات',
    'Inspect a package before running it. No file is executed automatically.': 'افحص الحزمة قبل ما تشغّلها. مفيش ملف بيتنفّذ لوحده.',
    'Choose application': 'اختار تطبيق',
    'I trust this EXE source (not a malware scan)': 'أثق في مصدر الملف التنفيذي، وده مش فحص فيروسات',
    'This EXE is a game': 'الملف التنفيذي ده لعبة',
    'Choose trusted installed Proton': 'Proton — اختار نسخة مثبَّتة وموثوقة',
    'Stop running application': 'وقّف التطبيق الشغّال',
    'Install APK in Waydroid': 'Waydroid — تثبيت APK',
    'Open Android desktop': 'افتح سطح مكتب أندرويد',
    'Export standalone APK': 'APK — صدّر نسخة مستقلة',
    'Prepare Windows VM transfer ISO': 'حضّر ملف ISO لنقل التطبيق إلى جهاز ويندوز',
    'Run selected file': 'شغّل الملف المختار',
    'No application selected yet. Press “Choose application” to inspect a file.': 'لسه مفيش تطبيق مختار. دوس «اختار تطبيق» عشان تفحص ملف.',
    'Select a trusted installed Proton directory': 'Proton — اختار مجلد مثبَّت وموثوق',
    'Proton not available': 'Proton مش متاح',
    'Ready for confirmation': 'جاهز للتأكيد',
    'Runtime missing: ': 'المشغّل مش موجود: ',
    'Not runnable: ': 'مش قابل للتشغيل: ',
    'Runtime is not installed: ': 'المشغّل مش مثبَّت: ',
    'Package metadata (review only)': 'بيانات الحزمة (للمراجعة بس)',
    'Metadata unavailable: ': 'البيانات الوصفية مش متاحة: ',
    'APK review failed: ': 'مراجعة حزمة APK فشلت: ',
    'XAPK review failed: ': 'مراجعة حزمة XAPK فشلت: ',
    'Exported only; no installation performed': 'اتصدّر بس، مفيش تثبيت اتعمل',
    'Android desktop launch requested': 'اتطلب فتح سطح مكتب أندرويد',
    'Could not open Android desktop': 'مش قادر أفتح سطح مكتب أندرويد',
    'Android unavailable': 'أندرويد مش متاح',
    'Not installed': 'مش مثبَّت',
    'Not launched': 'ما اتشغّلش',
    'Export failed': 'التصدير فشل',
    'Confirm APK installation': 'تأكيد تثبيت حزمة APK',
    'Install this trusted APK into the configured Android session? ': 'ثبّت حزمة APK الموثوقة دي في جلسة أندرويد المتظبّطة؟ ',
    'Confirm VM transfer': 'تأكيد نقل الملف على VM',
    'Scan this EXE and create read-only transfer media? Use a licensed disposable Windows guest with networking, host shares and clipboard disabled. Attach ISO read-only manually; no automatic guest launch': 'أفحص الملف التنفيذي ده وأعمل وسيط نقل للقراءة فقط؟ استخدم جهاز ويندوز مرخّص ومؤقت والشبكة والمشاركة والحافظة مقفولة. اربط الـISO للقراءة فقط بإيدك، ومفيش تشغيل تلقائي للجهاز',
    'VM transfer not created': 'نقل الملف على VM ما اتعملش',
    'VM review route required': 'لازم مسار مراجعة جهاز VM',
    'Selection or route changed; review again': 'الاختيار أو المسار اتغيّر، راجع تاني',
    'Selection or runtime changed; review again.': 'الاختيار أو المشغّل اتغيّر، راجع تاني.',
    'Proton engine changed; review again': 'محرّك Proton اتغيّر، راجع تاني',
    'Confirm application execution': 'تأكيد تشغيل التطبيق',
    'Run this trusted file with ': 'أشغّل الملف الموثوق ده بـ',
    '? Programs can access your user files. This is not a security sandbox.': '؟ البرامج تقدر توصل لملفاتك. ده مش عزل أمني.',
    '\\nUse the selected trusted Proton installation. UMU may need to download an initial runtime. No anti-cheat bypass. Only a single EXE is staged; adjacent files are not included.': '\\nاستخدم تسطيب Proton الموثوق المختار. UMU ممكن يحتاج ينزّل مشغّل أول مرة. مفيش تجاوز لأنتي-شيت. بيتجهّز ملف EXE واحد بس، والملفات اللي جنبه مش داخلة.',
    '\\nAttach read-only in Windows Bridge/VM manager and run APP.EXE manually in the isolated guest. Guest isolation is not verified by this export.': '\\nاربطه للقراءة فقط من جسر ويندوز/مدير الـVM وشغّل APP.EXE بإيدك جوه الجهاز المعزول. العزل مش متأكد منه من التصدير ده.',
    'Verified VM transfer ISO: ': 'ISO نقل متحقّق منه: ',
    'EXE recommendation: ': 'توصية التشغيل: ',
    'Selected Proton: ': 'Proton المختار: ',
    'Rawya EXE review': 'مراجعة الملف التنفيذي — روّية',
    'Rawya Security Center: scanning approved EXE with ClamAV.': 'مركز أمان روّية: بيفحص الملف التنفيذي الموافق عليه بـClamAV.',
    'tool detected': 'الأداة موجودة',
    'not available': 'مش متاحة',
    'Launching verified private EXE copy; not a security sandbox.': 'بشغّل نسخة خاصة متحقّق منها من الملف التنفيذي؛ ده مش عزل أمني.',
    'Read-only inventory. Estimates use raw device capacity only, not free space. No disk is selected, mounted, partitioned, formatted, or modified.': 'جرد للقراءة فقط. التقديرات على سعة القرص الخام بس، مش المساحة الفاضية. مفيش قرص بيتختار ولا بيتركّب ولا بيتقسّم ولا بيتفرمت ولا بيتغيّر.',
    'Device': 'الجهاز',
    'Raw capacity (bytes)': 'السعة الخام بالبايت',
    'Model / transport': 'الموديل / النوع',
    'Mountpoints': 'نقاط التركيب',
    'Protection': 'الحماية',
    'Capacity estimate': 'تقدير السعة',
    'Candidate preview only. No installation target is selected or saved.': 'معاينة للمرشّح بس. مفيش هدف تثبيت مختار ولا محفوظ.',
    'None': 'مفيش',
    'PROTECTED — ': 'محمي — ',
    'manual review required': 'محتاج مراجعة يدوية',
    'Unprotected snapshot — review required': 'لقطة غير محمية — محتاجة مراجعة',
    'Not eligible for consideration': 'مش مؤهل للاختيار',
    'Not assessed — protected / ineligible': 'مش متقدّرة — محمي أو مش مسموح اختياره',
    'Below raw-capacity threshold': 'أقل من حد السعة الخام',
    'Raw capacity meets threshold only': 'السعة الخام عدّت الحد بس — مش دليل إن فيها مساحة',
    'Raw capacity': 'السعة الخام',
    'bytes': 'بايت',
    'No disk was read.': 'مفيش أقراص اتقرأت.',
    'One disk was read.': 'اتقرأ قرص واحد.',
    'Two disks were read.': 'اتقرأ قرصين.',
    '{} disks were read.': 'اتقرأ {} أقراص.',
    '{} disk(s) read.': 'اتقرأ {} قرص.',
    'Threshold: {} GiB + {} GiB reserve. Raw capacity only — not free space or target approval.': 'الحد: {} GiB + {} GiB هامش. السعة الخام بس — مش المساحة الفاضية ولا موافقة على هدف التثبيت.',
    ' No previous successful snapshot to compare.': ' مفيش لقطة ناجحة قبل كده نقارن بيها.',
    ' Since previous scan: {} added, {} removed, {} identity-field changes, {} safety-state changes. Available attributes only; a matching snapshot is NOT stable hardware identity.': ' من آخر فحص: {} اتضاف، {} اتشال، {} تغيير في بيانات الهوية، {} تغيير في حالة الأمان. دي الخصائص المتاحة بس؛ تطابق اللقطة مش دليل ثابت على هوية العتاد.',
    'Storage inventory unavailable: {}': 'جرد التخزين مش متاح: {}',
    'Inventory reader returned an invalid result': 'قارئ الجرد رجّع نتيجة غير صالحة',
    'Inventory contains an invalid device record': 'الجرد فيه سجل جهاز غير صالح',
    'PREVIEW ONLY — not an installation target and not saved. Device: {} | Raw capacity: {} bytes | Model/transport: {} | Mountpoints: {} | Protection: {} | Capacity: {}. A fresh scan and a separate future confirmation would still be required.': 'معاينة بس — مش هدف تثبيت ومش محفوظ. الجهاز: {} | السعة الخام: {} بايت | الموديل/النوع: {} | نقاط التركيب: {} | الحماية: {} | السعة: {}. لسه مطلوب فحص جديد وتأكيد منفصل بعدين.',
    'Dolphin — KDE': 'دولفين — كيدي',
    'Nemo — traditional browsing': 'نيمو — تصفّح تقليدي',
    'Illustrative layout only — not a screenshot. Both apps support multiple views.': 'دي صورة توضيحية للشكل بس، مش سكرين شوت. الاتنين بيدعموا طرق عرض متعددة.',
    'Not installed': 'مش مثبَّت',
    'Open actual Dolphin (Home)': 'افتح دولفين الحقيقي (المجلد الرئيسي)',
    'Open actual Nemo (Home)': 'افتح نيمو الحقيقي (المجلد الرئيسي)',
}


def bridge(text, language="en"):
    """Translate a Windows Bridge UI string; unknown strings pass through."""
    return _WINDOWS_BRIDGE_AR.get(text, text) if language == "ar" else text


_ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def digits(text, language="en"):
    """Show numbers in Arabic-Indic digits when the UI is Arabic."""
    return str(text).translate(_ARABIC_DIGITS) if language == "ar" else str(text)
