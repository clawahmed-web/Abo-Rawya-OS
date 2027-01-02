"""The first-boot screen as data: one question at a time, in the owner's language.

`first_boot.Setup` owns the questions, the rules and what counts as answered. This
module owns only the words and the order they are shown in, so the screen and the
rules cannot drift apart: a step the setup does not have cannot be drawn, and a
step the setup has cannot be skipped by the drawing.

Two rules carried over from the module underneath, because they are what the owner
asked for: the screen never asks for a password, and it never claims the engine is
ready when it is not.
"""
import first_boot

DEFAULT_LANGUAGE = "en"

LABELS = {
    "en": {
        "title": "First start",
        "progress": "Step {} of {}",
        "next": "Next",
        "finish": "Finish",
        "back": "Back",
        "done_title": "The setup is done",
        "missing": "Still owed: {}",
        "password_note": "This screen never asks for a password and never keeps one.",
        "engine_note": "The engine cannot answer until its account keys exist.",
        "questions": {
            "language": "Which language should the system speak?",
            "region": "Which time zone is this machine in?",
            "keyboard": "Which keyboard layout do you type on?",
            "network": "How is this machine connected?",
            "account": "Set your own password in the account settings.",
            "privacy": "What may this system send about itself?",
            "engine": "Which engine should answer your questions?",
        },
        "options": {
            "language": {"ar": "العربية", "en": "English"},
            "keyboard": {"ar": "عربي", "us": "US", "uk": "UK", "de": "German", "fr": "French"},
            "network": {"wired": "Wired", "wifi": "Wi-Fi", "later": "Decide later"},
        },
        "privacy_telemetry": "Send usage numbers",
        "privacy_crashes": "Send crash reports",
        "account_done": "I set my password myself",
        "engine_local": "On this machine",
        "engine_cloud": "Cloud service",
        "summary": {
            "language": "Language",
            "region": "Time zone",
            "keyboard": "Keyboard",
            "network": "Network",
            "account_set": "Password set by you",
            "telemetry": "Usage numbers",
            "crash_reports": "Crash reports",
            "engine_choice": "Engine",
        },
        "yes": "Yes",
        "no": "No",
        "not_set": "Not set",
    },
    "ar": {
        "title": "أول تشغيل",
        "progress": "السؤال {} من {}",
        "next": "التالي",
        "finish": "خلاص",
        "back": "رجوع",
        "done_title": "الإعداد خلص",
        "missing": "لسه ناقص: {}",
        "password_note": "الشاشة دي مابتطلبش كلمة سر ومابتحفظهاش.",
        "engine_note": "المحرك مابيردش لحد ما مفاتيح حسابه تتحط.",
        "questions": {
            "language": "النظام يتكلم أنهي لغة؟",
            "region": "الجهاز ده في أنهي توقيت؟",
            "keyboard": "بتكتب على أنهي كيبورد؟",
            "network": "الجهاز متوصل إزاي؟",
            "account": "ظبّط كلمة السر بتاعتك من إعدادات الحساب.",
            "privacy": "النظام يبعت إيه عن نفسه؟",
            "engine": "مين يرد على أسئلتك؟",
        },
        "options": {
            "language": {"ar": "العربية", "en": "English"},
            "keyboard": {"ar": "عربي", "us": "US", "uk": "UK", "de": "ألماني", "fr": "فرنسي"},
            "network": {"wired": "سلك", "wifi": "واي فاي", "later": "أقرر بعدين"},
        },
        "privacy_telemetry": "يبعت أرقام الاستخدام",
        "privacy_crashes": "يبعت تقارير الأعطال",
        "account_done": "أنا ظبطت كلمة السر بنفسي",
        "engine_local": "على الجهاز ده",
        "engine_cloud": "خدمة سحابية",
        "summary": {
            "language": "اللغة",
            "region": "التوقيت",
            "keyboard": "الكيبورد",
            "network": "الشبكة",
            "account_set": "كلمة السر منك",
            "telemetry": "أرقام الاستخدام",
            "crash_reports": "تقارير الأعطال",
            "engine_choice": "المحرك",
        },
        "yes": "أيوه",
        "no": "لأ",
        "not_set": "مش متحدد",
    },
}

STEP_ORDER = ("language", "region", "keyboard", "network", "account", "privacy", "engine")


def language_of(language):
    if language not in LABELS:
        raise ValueError("a language is one of " + ", ".join(LABELS))
    return language


def words(language=DEFAULT_LANGUAGE):
    return LABELS[language_of(language)]


def options(step, language=DEFAULT_LANGUAGE):
    """The answers the screen offers for a step, as (value, label) pairs."""
    said = words(language)
    if step in ("language", "keyboard", "network"):
        return [(value, said["options"][step][value]) for value in said["options"][step]]
    if step == "engine":
        return [("local", said["engine_local"]), ("cloud", said["engine_cloud"])]
    return []


def screen(setup, language=DEFAULT_LANGUAGE):
    """The question to show now, how far the questions got, and what is still owed."""
    said = words(language)
    if not isinstance(setup, first_boot.Setup):
        raise ValueError("a first-boot screen needs the setup that owns the questions")
    state = setup.progress()
    step = state["next"]
    if not step:
        return {"title": said["done_title"], "step": "", "question": "",
                "options": [], "progress": said["progress"].format(state["answered"],
                                                                   state["total"]),
                "message": "", "finished": True,
                "rows": summary_rows(setup.summary(), language),
                "note": said["password_note"]}
    return {"title": said["title"], "step": step,
            "question": said["questions"][step],
            "options": options(step, language),
            "progress": said["progress"].format(state["answered"] + 1, state["total"]),
            "message": "", "finished": False, "rows": [],
            "note": said["engine_note"] if step == "engine" else said["password_note"]}


def summary_rows(summary, language=DEFAULT_LANGUAGE):
    """What the owner answered, as rows the page can draw."""
    said = words(language)
    if not isinstance(summary, dict):
        raise ValueError("a summary is a mapping")
    labels = said["summary"]

    def answer(key):
        value = summary.get(key)
        if value is True:
            return said["yes"]
        if value is False:
            return said["no"]
        if value in ("", None):
            return said["not_set"]
        return str(value)

    return [{"label": labels[key], "value": answer(key)} for key in
            ("language", "region", "keyboard", "network", "account_set",
             "telemetry", "crash_reports", "engine_choice")]


def refused(result, language=DEFAULT_LANGUAGE):
    """The line the screen shows when the setup refuses to finish."""
    said = words(language)
    if not isinstance(result, dict):
        raise ValueError("a finish result is a mapping")
    if result.get("finished"):
        return ""
    missing = ", ".join(result.get("missing") or [])
    return said["missing"].format(missing)
