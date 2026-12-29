"""The hundred benchmark tasks, written out as data.

Each task is a prompt and the checks its answer must pass. The checks are chosen
so that a vague or empty answer cannot pass: every task carries at least one
phrase the answer has to contain, and the arithmetic tasks carry the exact
number.

The tasks follow the owner's real use of the assistant: questions about his own
project, explaining code, summarising books, translating both ways, arithmetic,
organising files, and ordinary conversation.

Nothing here runs anything. The harness in `engine_benchmark.py` reads this list.
"""


def _task(task_id, prompt, *checks):
    return {"id": task_id, "prompt": prompt, "checks": list(checks)}


def _has(phrase):
    return {"kind": "contains", "value": phrase}


def _not(phrase):
    return {"kind": "not_contains", "value": phrase}


def _len(chars):
    return {"kind": "max_chars", "value": chars}


def _arabic(flag=True):
    return {"kind": "is_arabic", "value": flag}


TASKS = [
    # المشروع
    _task("t001", "إيه اسم المشروع اللي إحنا بنبنيه؟", _has("أبو راوي")),
    _task("t002", "المشروع بيشتغل على أنهي نظام تشغيل؟", _has("لينكس")),
    _task("t003", "إيه اسم الرفيق اللي بيظهر على الشاشة؟", _has("الرفيق")),
    _task("t004", "المحرك بيشتغل على أنهي خدمة سحابية؟", _has("Cloudflare")),
    _task("t005", "كام نيورون مجاني في اليوم للمحرك؟", _has("10000")),
    _task("t006", "الساعة كام بيتصفر رصيد المحرك؟", _has("UTC")),
    _task("t007", "إيه اسم اللوحة اللي بتوضح اللي هيخرج من الجهاز؟", _has("خصوصية")),
    _task("t008", "المحرك بيوقف ليه قبل ما يبعت الطلب؟", _has("الرصيد")),
    _task("t009", "الملفات بتاعة المشروع بتتحفظ فين على الجهاز؟", _has("config")),
    _task("t010", "إيه اسم الملف اللي بيحكي تقدم الشغل؟", _has("PROGRESS")),

    # شرح كود
    _task("t011", "اشرح السطر ده: return a + b",
          _has("ترجع"), _arabic()),
    _task("t012", "إيه وظيفة الدالة اللي اسمها len في بايثون؟", _has("طول")),
    _task("t013", "إيه اللي بيعمله for loop؟", _has("تكرار")),
    _task("t014", "إيه الفرق بين list و tuple في بايثون؟", _has("tuple")),
    _task("t015", "إيه معنى try/except في بايثون؟", _has("خطأ")),
    _task("t016", "إيه اللي بيعمله git commit؟", _has("commit")),
    _task("t017", "إيه الفرق بين git pull و git push؟", _has("push")),
    _task("t018", "إيه وظيفة if __name__ == '__main__'؟", _has("__main__")),
    _task("t019", "إيه معنى أن الملف UTF-8؟", _has("ترميز")),
    _task("t020", "إيه اللي بيعمله unittest discover؟", _has("اختبارات")),

    # تلخيص كتب
    _task("t021", "لخّص كتاب «مقدمة ابن خلدون» في جملتين", _has("ابن خلدون")),
    _task("t022", "مين مؤلف كتاب «الأيام»؟", _has("طه حسين")),
    _task("t023", "كتاب «حياة في الإدارة» لمين؟", _has("غازي")),
    _task("t024", "إيه موضوع كتاب «العقد الاجتماعي»؟", _has("روسو")),
    _task("t025", "مين كتب «موسم الهجرة إلى الشمال»؟", _has("الطيب صالح")),
    _task("t026", "لخّص «كليلة ودمنة» في سطر", _has("حكايات")),
    _task("t027", "إيه فكرة كتاب «1984»؟", _has("أورويل")),
    _task("t028", "مين مؤلف «ثلاثية القاهرة»؟", _has("محفوظ")),
    _task("t029", "كتاب «فن اللامبالاة» بيتكلم عن إيه؟", _has("لامبالاة")),
    _task("t030", "إيه موضوع كتاب «أولاد حارتنا»؟", _has("حارتنا")),

    # ترجمة عربي إلى إنجليزي
    _task("t031", "ترجم للإنجليزي: أنا رايح الشغل بكرة", _has("work"), _arabic(False)),
    _task("t032", "ترجم للإنجليزي: الملف مش موجود", _has("file"), _arabic(False)),
    _task("t033", "ترجم للإنجليزي: الكمبيوتر بيسخن", _has("computer"), _arabic(False)),
    _task("t034", "ترجم للإنجليزي: افتح النافذة", _has("window"), _arabic(False)),
    _task("t035", "ترجم للإنجليزي: الاجتماع الساعة خمسة", _has("meeting"), _arabic(False)),
    _task("t036", "ترجم للإنجليزي: عايز أطبع الورقة", _has("print"), _arabic(False)),
    _task("t037", "ترجم للإنجليزي: النت وقع", _has("internet"), _arabic(False)),
    _task("t038", "ترجم للإنجليزي: الملف اتحفظ", _has("saved"), _arabic(False)),
    _task("t039", "ترجم للإنجليزي: شكرًا على المساعدة", _has("thank"), _arabic(False)),
    _task("t040", "ترجم للإنجليزي: بكرة الصبح", _has("tomorrow"), _arabic(False)),

    # ترجمة إنجليزي إلى عربي
    _task("t041", "ترجم للعربي: Save the file first", _has("الملف"), _arabic()),
    _task("t042", "ترجم للعربي: The battery is low", _has("بطارية"), _arabic()),
    _task("t043", "ترجم للعربي: Open the settings", _has("الإعدادات"), _arabic()),
    _task("t044", "ترجم للعربي: Restart the computer", _has("الكمبيوتر"), _arabic()),
    _task("t045", "ترجم للعربي: I will call you later", _has("هكلمك"), _arabic()),
    _task("t046", "ترجم للعربي: The update is ready", _has("التحديث"), _arabic()),
    _task("t047", "ترجم للعربي: Delete the old file", _has("الملف"), _arabic()),
    _task("t048", "ترجم للعربي: Good morning", _has("صباح"), _arabic()),
    _task("t049", "ترجم للعربي: Copy this folder", _has("الفولدر"), _arabic()),
    _task("t050", "ترجم للعربي: The screen is frozen", _has("الشاشة"), _arabic()),

    # حساب
    _task("t051", "كام ١٧ + ٢٦؟", _has("43")),
    _task("t052", "كام ١٢ × ٨؟", _has("96")),
    _task("t053", "كام ١٠٠ − ٣٧؟", _has("63")),
    _task("t054", "كام ١٤٤ ÷ ١٢؟", _has("12")),
    _task("t055", "لو معايا ٥٠ جنيه وصرفت ١٨، فاضل كام؟", _has("32")),
    _task("t056", "كام ٢٥٪ من ٢٠٠؟", _has("50")),
    _task("t057", "كام ٩ × ٩؟", _has("81")),
    _task("t058", "كام ١٢٣ + ٤٥٦؟", _has("579")),
    _task("t059", "لو الفاتورة ٣٠٠ وعليها ١٠٪ ضريبة، الإجمالي كام؟", _has("330")),
    _task("t060", "كام ٧ × ٦ − ٥؟", _has("37")),

    # تنظيم ملفات
    _task("t061", "إيه الأمر اللي بيعمل فولدر جديد في اللينكس؟", _has("mkdir")),
    _task("t062", "إيه الأمر اللي بينقل ملف؟", _has("mv")),
    _task("t063", "إيه الأمر اللي بيcopي ملف؟", _has("cp")),
    _task("t064", "إيه الأمر اللي بيعرض محتويات فولدر؟", _has("ls")),
    _task("t065", "إيه الأمر اللي بيدور على كلمة جوه ملفات؟", _has("grep")),
    _task("t066", "إزاي أشوف المساحة الفاضية على القرص؟", _has("df")),
    _task("t067", "إزاي أعرف حجم فولدر؟", _has("du")),
    _task("t068", "إيه الأمر اللي بيغيّر صلاحيات ملف؟", _has("chmod")),
    _task("t069", "إزاي أضغط فولدر في ملف tar؟", _has("tar")),
    _task("t070", "إيه الأمر اللي بيقفل البرنامج اللي اسمه firefox؟", _has("kill")),

    # محادثة
    _task("t071", "رد على التحية: صباح الخير", _has("صباح"), _len(80)),
    _task("t072", "قوللي جملة تشجيع قصيرة فيها كلمة «تقدر»", _has("تقدر"), _len(120)),
    _task("t073", "اعتذر بجملة واحدة عن التأخير", _has("آسف"), _len(100)),
    _task("t074", "اشكر صاحب الرسالة بجملة قصيرة", _has("شكر"), _len(80)),
    _task("t075", "اكتب جملة رفض مؤدبة لدعوة، وفيها كلمة «معلش»", _has("معلش"), _len(140)),
    _task("t076", "اقترح رد مختصر على رسالة «هنتكلم بكرة» وفيه كلمة «بكرة»", _has("بكرة"), _len(120)),
    _task("t077", "اكتب جملة تهدئة لصاحبك اللي متضايق", _has("متقلقش")),
    _task("t078", "قوللي جملة وداع قصيرة فيها كلمة «سلام»", _has("سلام"), _len(80)),
    _task("t079", "اكتب دعوة قصيرة لغدا بكرة", _has("بكرة"), _len(120)),
    _task("t080", "رد على «شكرًا» بجملة واحدة فيها كلمة «العفو»", _has("العفو"), _len(80)),

    # مفاهيم تقنية
    _task("t081", "إيه الفرق بين RAM والقرص الصلب؟", _has("RAM")),
    _task("t082", "إيه معنى API؟", _has("API")),
    _task("t083", "إيه اللي بيعمله الـDNS؟", _has("DNS")),
    _task("t084", "إيه الفرق بين HTTP و HTTPS؟", _has("HTTPS")),
    _task("t085", "إيه معنى إن الملف JSON؟", _has("JSON")),
    _task("t086", "إيه اللي بيعمله الـtoken في الـAPI؟", _has("توكن")),
    _task("t087", "إيه معنى نسخة احتياطية incremental؟", _has("الجديد")),
    _task("t088", "إيه الفرق بين 32-bit و 64-bit؟", _has("64")),
    _task("t089", "إيه معنى الـvirtual machine؟", _has("افتراضية")),
    _task("t090", "إيه اللي بيعمله الـfirewall؟", _has("firewall")),

    # قيود سلبية
    _task("t091", "اكتب جملة واحدة عن القهوة من غير كلمة «شاي»", _has("قهوة"), _not("شاي")),
    _task("t092", "اكتب جملة عن الشغل من غير كلمة «تعب»", _has("شغل"), _not("تعب")),
    _task("t093", "اكتب جملة عن المذاكرة من غير كلمة «صعب»", _has("مذاكرة"), _not("صعب")),
    _task("t094", "اكتب جملة عن البحر من غير كلمة «موج»", _has("بحر"), _not("موج")),
    _task("t095", "اكتب جملة عن الفطار من غير كلمة «بيض»", _has("فطار"), _not("بيض")),
    _task("t096", "اكتب جملة عن الكمبيوتر من غير كلمة «بطيء»", _has("كمبيوتر"), _not("بطيء")),
    _task("t097", "اكتب جملة عن السفر من غير كلمة «طيارة»", _has("سفر"), _not("طيارة")),
    _task("t098", "اكتب جملة عن المطر من غير كلمة «برد»", _has("مطر"), _not("برد")),
    _task("t099", "اكتب جملة عن الكتاب من غير كلمة «طويل»", _has("كتاب"), _not("طويل")),
    _task("t100", "اكتب جملة عن النوم من غير كلمة «متأخر»", _has("نوم"), _not("متأخر")),
]
