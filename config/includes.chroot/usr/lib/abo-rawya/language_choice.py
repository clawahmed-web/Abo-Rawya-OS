"""The interface language: every language Windows carries, English by default.

The owner's rule, in his own words: the interface opens in English, he switches it
to Arabic or any other language himself, and the list is every language Windows
carries rather than a short pair. So this module owns three answers and nothing
else:

* **Which languages exist.** The table below is Microsoft's own list of display
  languages for Windows, tag and English name, read from
  `learn.microsoft.com/windows-hardware/manufacture/desktop/available-language-packs-for-windows`.
  A language that is not in that list is refused rather than half-supported.
* **Which way the interface runs.** Direction follows the chosen language, not a
  fixed setting: Arabic, Persian, Hebrew, Urdu, Uyghur and Dari run right to left,
  everything else left to right.
* **Which language is in use.** The saved choice wins; anything unusable in the
  settings falls back to English instead of failing to start.

Not this module's business: **numbers**. The owner likes Arabic-Indic digits in
the counters, and that is number formatting, not the language of the interface;
the two are kept apart on purpose so switching to English cannot silently change
how a count is written.

The strings themselves are not here either. Until the text catalogue lands, a
language change moves the direction and the stored choice, and the interface's own
words still come from where they come from today: `set_language` says so in its
answer (`text_follows`) instead of letting a caller believe every screen already
speaks the new language.
"""
DEFAULT = "en-US"
SETTING = "language"
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)
RTL = "rtl"
LTR = "ltr"

# Microsoft's display languages for Windows, tag and English name, in name order.
WINDOWS = (
    ("af-ZA", "Afrikaans (South Africa)"),
    ("sq-AL", "Albanian (Albania)"),
    ("am-ET", "Amharic (Ethiopia)"),
    ("ar-SA", "Arabic (Saudi Arabia)"),
    ("hy-AM", "Armenian (Armenia)"),
    ("as-IN", "Assamese (India)"),
    ("az-Latn-AZ", "Azerbaijan"),
    ("bn-BD", "Bangla (Bangladesh)"),
    ("bn-IN", "Bangla (India)"),
    ("eu-ES", "Basque (Basque)"),
    ("be-BY", "Belarusian"),
    ("bs-Latn-BA", "Bosnian (Latin)"),
    ("bg-BG", "Bulgarian (Bulgaria)"),
    ("ca-ES", "Catalan"),
    ("ku-ARAB-IQ", "Central Kurdish"),
    ("chr-CHER-US", "Cherokee"),
    ("zh-CN", "Chinese (Simplified, China)"),
    ("zh-TW", "Chinese (Traditional, Taiwan)"),
    ("hr-HR", "Croatian (Croatia)"),
    ("cs-CZ", "Czech (Czech Republic)"),
    ("da-DK", "Danish (Denmark)"),
    ("prs-AF", "Dari"),
    ("nl-NL", "Dutch (Netherlands)"),
    ("en-GB", "English (United Kingdom)"),
    ("en-US", "English (United States)"),
    ("et-EE", "Estonian (Estonia)"),
    ("fil-PH", "Filipino"),
    ("fi-FI", "Finnish (Finland)"),
    ("fr-CA", "French (Canada)"),
    ("fr-FR", "French (France)"),
    ("gl-ES", "Galician"),
    ("ka-GE", "Georgian (Georgia)"),
    ("de-DE", "German (Germany)"),
    ("el-GR", "Greek (Greece)"),
    ("gu-IN", "Gujarati (India)"),
    ("ha-Latn-NG", "Hausa (Latin, Nigeria)"),
    ("he-IL", "Hebrew (Israel)"),
    ("hi-IN", "Hindi (India)"),
    ("hu-HU", "Hungarian (Hungary)"),
    ("is-IS", "Icelandic (Iceland)"),
    ("ig-NG", "Igbo (Nigeria)"),
    ("id-ID", "Indonesian (Indonesia)"),
    ("ga-IE", "Irish (Ireland)"),
    ("it-IT", "Italian (Italy)"),
    ("ja-JP", "Japanese (Japan)"),
    ("quc-Latn-GT", "K'iche' (Guatemala)"),
    ("kn-IN", "Kannada (India)"),
    ("kk-KZ", "Kazakh (Kazakhstan)"),
    ("km-KH", "Khmer (Cambodia)"),
    ("rw-RW", "Kinyarwanda"),
    ("sw-KE", "Kiswahili (Kenya)"),
    ("kok-IN", "Konkani (India)"),
    ("ko-KR", "Korean (Korea)"),
    ("ky-KG", "Kyrgyz (Kyrgyzstan)"),
    ("lo-LA", "Lao (Laos)"),
    ("lv-LV", "Latvian (Latvia)"),
    ("lt-LT", "Lithuanian (Lithuania)"),
    ("lb-LU", "Luxembourgish (Luxembourg)"),
    ("mk-MK", "Macedonian (North Macedonia)"),
    ("ms-MY", "Malay (Malaysia, Brunei, and Singapore)"),
    ("ml-IN", "Malayalam (India)"),
    ("mt-MT", "Maltese (Malta)"),
    ("mi-NZ", "Maori (New Zealand)"),
    ("mr-IN", "Marathi (India)"),
    ("mn-MN", "Mongolian (Cyrillic)"),
    ("ne-NP", "Nepali (Federal Democratic Republic of Nepal)"),
    ("nb-NO", "Norwegian, Bokmål (Norway)"),
    ("nn-NO", "Norwegian, Nynorsk (Norway)"),
    ("or-IN", "Odia (India)"),
    ("fa-IR", "Persian"),
    ("pl-PL", "Polish (Poland)"),
    ("pt-BR", "Portuguese (Brazil)"),
    ("pt-PT", "Portuguese (Portugal)"),
    ("pa-Arab-PK", "Punjabi (Arabic)"),
    ("pa-IN", "Punjabi (India)"),
    ("quz-PE", "Quechua (Peru)"),
    ("ro-RO", "Romanian (Romania)"),
    ("ru-RU", "Russian (Russia)"),
    ("gd-GB", "Scottish Gaelic"),
    ("sr-Cyrl-BA", "Serbian (Cyrillic, Bosnia and Herzegovina)"),
    ("sr-Cyrl-RS", "Serbian (Cyrillic, Serbia)"),
    ("sr-Latn-RS", "Serbian (Latin, Serbia)"),
    ("nso-ZA", "Sesotho sa Leboa (South Africa)"),
    ("tn-ZA", "Setswana (South Africa)"),
    ("sd-Arab-PK", "Sindhi (Arabic)"),
    ("si-LK", "Sinhala (Sri Lanka)"),
    ("sk-SK", "Slovak (Slovakia)"),
    ("sl-SI", "Slovenian (Slovenia)"),
    ("es-MX", "Spanish (Mexico)"),
    ("es-ES", "Spanish (Spain)"),
    ("sv-SE", "Swedish (Sweden)"),
    ("tg-Cyrl-TJ", "Tajik (Cyrillic)"),
    ("ta-IN", "Tamil (India)"),
    ("tt-RU", "Tatar (Russia)"),
    ("te-IN", "Telugu (India)"),
    ("th-TH", "Thai (Thailand)"),
    ("ti-ET", "Tigrinya"),
    ("tr-TR", "Turkish (Türkiye)"),
    ("tk-TM", "Turkmen"),
    ("uk-UA", "Ukrainian (Ukraine)"),
    ("ur-PK", "Urdu"),
    ("ug-CN", "Uyghur"),
    ("uz-Latn-UZ", "Uzbek (Latin)"),
    ("vi-VN", "Vietnamese"),
    ("cy-GB", "Welsh (Great Britain)"),
    ("wo-SN", "Wolof"),
    ("yo-NG", "Yoruba (Nigeria)"),
    ("xh-ZA", "isiXhosa (South Africa)"),
    ("zu-ZA", "isiZulu (South Africa)"),
)

# Languages written right to left, by base language.
RTL_LANGUAGES = ("ar", "fa", "he", "prs", "ug", "ur")

_NAMES = dict(WINDOWS)
_TAGS = {tag.lower(): tag for tag, _ in WINDOWS}
_BASE = {}
for _tag, _ in WINDOWS:
    _BASE.setdefault(_tag.split("-")[0].lower(), _tag)
# The two languages this project ships text for resolve to the tag the owner's
# own machine uses, not to whichever region sorts first in the table.
PRIMARY = {"en": "en-US", "ar": "ar-SA"}


def base(code):
    """The language behind a tag: ar-EG and ar-SA are both Arabic."""
    return normalize(code).split("-")[0].lower()


def normalize(value):
    """The canonical tag behind a language, or a refusal.

    Accepts a full tag in any case with an underscore, or a bare language, which
    resolves to the primary tag from the table (ar -> ar-SA, en -> en-US).
    """
    if not isinstance(value, str):
        raise ValueError("a language is written as text")
    text = value.strip().replace("_", "-")
    if not text:
        raise ValueError("a language cannot be empty")
    lowered = text.lower()
    if lowered in _TAGS:
        return _TAGS[lowered]
    if lowered in _BASE:
        return PRIMARY.get(lowered, _BASE[lowered])
    # A region Windows carries as a locale but not as a display language (ar-EG,
    # en-AU) is still that language: it resolves to the primary tag for it.
    head = lowered.split("-")[0]
    if head in _BASE:
        return PRIMARY.get(head, _BASE[head])
    raise ValueError("{} is not a display language Windows carries".format(text))


def clean(settings):
    """The saved language, or English when nothing usable was saved."""
    if not isinstance(settings, dict):
        raise ValueError("the settings must be a mapping")
    try:
        return normalize(settings.get(SETTING))
    except ValueError:
        return DEFAULT


def direction(code):
    """Which way the interface runs for a language."""
    return RTL if base(code) in RTL_LANGUAGES else LTR


def name(code):
    """The language's name in English, as the menu shows it."""
    return _NAMES[normalize(code)]


def is_rtl(code):
    """True when the language is written right to left."""
    return direction(code) == RTL


def set_language(settings, code):
    """Change the language, or say that it is already the one in use."""
    current = clean(settings)
    wanted = normalize(code)
    if wanted == current:
        return {"state": REFUSED, "language": current, "previous": current,
                "direction": direction(current), "restart": False,
                "text_follows": False,
                "reason": "already in {}".format(_NAMES[current])}
    return {"state": OK, "language": wanted, "previous": current,
            "direction": direction(wanted), "restart": False,
            "text_follows": False,
            "reason": "{} instead of {}".format(_NAMES[wanted], _NAMES[current])}


def remember(settings, code):
    """The settings with this language kept in them, ready to be saved by the caller."""
    if not isinstance(settings, dict):
        raise ValueError("the settings must be a mapping")
    kept = dict(settings)
    kept[SETTING] = normalize(code)
    return kept


def offers():
    """Every display language Windows carries, with its name, direction and default."""
    return [{"code": tag, "name": label, "direction": direction(tag),
             "default": tag == DEFAULT}
            for tag, label in WINDOWS]


def describe(result):
    """One short sentence describing a language change."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned change")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}".format(result["reason"])
