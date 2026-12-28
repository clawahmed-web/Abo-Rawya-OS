"""The hundred templates: what each one is, which group it belongs to, and finding it.

The owner asked for a hundred ready templates to start from instead of a blank page.
This module is the catalogue: twenty in each of five groups, each with a name in
Arabic and in English, the blocks it starts with, and how many pages it runs. It
answers a search and a lookup, and it checks a template before anything is opened
from it. It stores nothing and draws nothing.
"""
GROUPS = ("business", "personal", "study", "event", "media")
GROUP_NAMES = {
    "business": ("أعمال", "Business"),
    "personal": ("شخصي", "Personal"),
    "study": ("دراسة", "Study"),
    "event": ("مناسبات", "Events"),
    "media": ("ميديا", "Media"),
}
BLOCKS = ("title", "text", "list", "image", "chart", "table")
PER_GROUP = 20
_NAMES = {
    "business": (
        ("عرض تقديمي", "Presentation"), ("خطة عمل", "Business plan"),
        ("تقرير ربع سنوي", "Quarterly report"), ("ملف شركة", "Company profile"),
        ("عرض مبيعات", "Sales deck"), ("خطة تسويق", "Marketing plan"),
        ("ميزانية", "Budget"), ("عرض مستثمرين", "Investor deck"),
        ("دليل موظف", "Employee handbook"), ("سياسة داخلية", "Internal policy"),
        ("محضر اجتماع", "Meeting minutes"), ("عرض منتج", "Product deck"),
        ("تحليل منافسين", "Competitor review"), ("خطة تشغيل", "Operations plan"),
        ("ملف مشروع", "Project brief"), ("عرض عميل", "Client proposal"),
        ("تقرير أداء", "Performance report"), ("خطة توظيف", "Hiring plan"),
        ("نماذج وعقود", "Forms and contracts"), ("عرض تدريب", "Training deck"),
    ),
    "personal": (
        ("سيرة ذاتية", "Resume"), ("مفكرة يومية", "Daily planner"),
        ("خطة أسبوع", "Weekly plan"), ("ميزانية شخصية", "Personal budget"),
        ("قائمة مهام", "Task list"), ("دفتر أفكار", "Idea book"),
        ("خطة سفر", "Travel plan"), ("وصفات", "Recipes"),
        ("تتبع عادات", "Habit tracker"), ("خطة لياقة", "Fitness plan"),
        ("مذكرات", "Journal"), ("خطة مذاكرة", "Study plan"),
        ("ملف طبي", "Medical record"), ("جهات اتصال", "Contacts"),
        ("معرض صور", "Photo album"), ("خطة ادخار", "Savings plan"),
        ("مفكرة قراءة", "Reading log"), ("تخطيط شهر", "Monthly planner"),
        ("قائمة مشتريات", "Shopping list"), ("مشروع شخصي", "Personal project"),
    ),
    "study": (
        ("بحث", "Research paper"), ("ملخص محاضرة", "Lecture summary"),
        ("خطة درس", "Lesson plan"), ("اختبار قصير", "Short quiz"),
        ("عرض صف", "Class presentation"), ("مشروع تخرج", "Graduation project"),
        ("جدول مذاكرة", "Study timetable"), ("ملاحظات قراءة", "Reading notes"),
        ("تقرير مخبر", "Lab report"), ("بطاقات مراجعة", "Flash cards"),
        ("خطة ترم", "Term plan"), ("سيرة بحثية", "Academic CV"),
        ("عرض مؤتمر", "Conference talk"), ("ورقة عمل", "Worksheet"),
        ("مرجع سريع", "Quick reference"), ("مصفوفة مقارنة", "Comparison matrix"),
        ("خريطة مفاهيم", "Concept map"), ("تقييم أداء", "Assessment"),
        ("خطة بحث", "Research plan"), ("ملخص كتاب", "Book summary"),
    ),
    "event": (
        ("دعوة زفاف", "Wedding invitation"), ("بطاقة عيد ميلاد", "Birthday card"),
        ("دعوة عشاء", "Dinner invitation"), ("برنامج حفل", "Ceremony programme"),
        ("قائمة ضيوف", "Guest list"), ("بطاقة شكر", "Thank you card"),
        ("إعلان فعالية", "Event notice"), ("ملصق", "Poster"),
        ("شهادة", "Certificate"), ("لافتة", "Banner"),
        ("دعوة تخرج", "Graduation invitation"), ("بطاقة تهنئة", "Congratulation card"),
        ("جدول فعالية", "Event schedule"), ("خطة تنظيم", "Event plan"),
        ("قائمة تجهيزات", "Checklist"), ("بطاقة ترحيب", "Welcome card"),
        ("تقرير فعالية", "Event report"), ("دعوة عمل", "Business invitation"),
        ("شعار فعالية", "Event logo sheet"), ("ألبوم ذكرى", "Memory album"),
    ),
    "media": (
        ("منشور إنستغرام", "Instagram post"), ("ستوري", "Story"),
        ("غلاف فيسبوك", "Facebook cover"), ("بانر يوتيوب", "YouTube banner"),
        ("شاشة انترو", "Intro screen"), ("عرض شرائح صور", "Slideshow"),
        ("ملصق إعلاني", "Ad poster"), ("غلاف بودكاست", "Podcast cover"),
        ("صورة ملف شخصي", "Profile picture"), ("قالب قصير", "Short video frame"),
        ("قصة قصيرة", "Short story card"), ("إعلان مربع", "Square ad"),
        ("غلاف مقال", "Article cover"), ("إنفوجرافيك", "Infographic"),
        ("منشور نصي", "Text post"), ("صفحة كتاب", "Book page"),
        ("بروشور", "Brochure"), ("غلاف مجلة", "Magazine cover"),
        ("لافتة موقع", "Site banner"), ("بطاقة زيارة", "Business card"),
    ),
}
_GROUP_BLOCKS = {
    "business": ("title", "text", "chart"),
    "personal": ("title", "list"),
    "study": ("title", "text", "table"),
    "event": ("title", "image", "text"),
    "media": ("image", "text"),
}
MAX_NAME = 80
PAGES = (1, 2, 4)


def _build():
    made = []
    for group in GROUPS:
        for index, (name_ar, name_en) in enumerate(_NAMES[group], start=1):
            blocks = list(_GROUP_BLOCKS[group])
            if index % 3 == 0:
                blocks.append("chart")
            if index % 4 == 0 and "image" not in blocks:
                blocks.append("image")
            made.append({
                "id": "{}-{:02d}".format(group, index),
                "group": group,
                "name_ar": name_ar,
                "name_en": name_en,
                "blocks": tuple(blocks),
                "pages": PAGES[index % len(PAGES)],
            })
    return tuple(made)


TEMPLATES = _build()


def _template(value):
    if not isinstance(value, dict):
        raise ValueError("a template is a mapping")
    identifier = value.get("id")
    if not isinstance(identifier, str) or not identifier.strip():
        raise ValueError("a template needs an id")
    group = value.get("group")
    if group not in GROUPS:
        raise ValueError("{} is not one of the five groups".format(group))
    name_ar = value.get("name_ar")
    name_en = value.get("name_en")
    for name in (name_ar, name_en):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("a template needs a name in both languages")
        if len(name.strip()) > MAX_NAME:
            raise ValueError("a template name is too long")
    blocks = value.get("blocks")
    if not isinstance(blocks, (list, tuple)) or not blocks:
        raise ValueError("a template needs its blocks")
    for block in blocks:
        if block not in BLOCKS:
            raise ValueError("{} is not a block a template can start with".format(block))
    pages = value.get("pages", 1)
    if isinstance(pages, bool) or not isinstance(pages, int) or pages < 1:
        raise ValueError("a template has at least one page")
    return {"id": identifier.strip(), "group": group, "name_ar": name_ar.strip(),
            "name_en": name_en.strip(), "blocks": tuple(blocks), "pages": pages}


def templates():
    """All hundred templates, checked."""
    return tuple(_template(item) for item in TEMPLATES)


def count():
    """How many templates the catalogue holds."""
    return len(TEMPLATES)


def groups():
    """The five groups, with their Arabic and English names."""
    return [{"group": group, "name_ar": GROUP_NAMES[group][0], "name_en": GROUP_NAMES[group][1],
             "count": len(by_group(group))} for group in GROUPS]


def by_group(group):
    """The templates in one group, in catalogue order."""
    if group not in GROUPS:
        raise ValueError("{} is not one of the five groups".format(group))
    return [item for item in templates() if item["group"] == group]


def get(identifier):
    """One template by its id, or nothing when the catalogue has no such id."""
    if not isinstance(identifier, str) or not identifier.strip():
        raise ValueError("a template id is text")
    wanted = identifier.strip()
    for item in templates():
        if item["id"] == wanted:
            return item
    return None


def search(text):
    """The templates whose Arabic or English name holds this text."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("a search needs some text")
    needle = text.strip().lower()
    found = []
    for item in templates():
        if needle in item["name_ar"].lower() or needle in item["name_en"].lower():
            found.append(item)
    return found
