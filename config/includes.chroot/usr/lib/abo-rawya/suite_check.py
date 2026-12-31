"""The applications the system promises, against the ones the build declares.

The work map promises a working set of applications: office documents, PDFs,
media, archives, a password manager, backups, and the developer tools. This
module holds that promise as data and checks it against the package list the
build actually declares.

Four rules hold:

* The promise is written down per category, with what is required and what is
  optional, so "we promised it" is a list and not a memory.
* A missing package means it is not in the declared list. It does not mean it is
  not installed, and the answer says so — the two are different facts.
* Nothing is added, removed or installed here. It reads two lists and answers.
* A declared list that is not a list of names is refused, not guessed at.
"""
OFFICE = "office"
PDF = "pdf"
MEDIA = "media"
ARCHIVE = "archive"
PASSWORDS = "passwords"
BACKUP = "backup"
DEVELOPER = "developer"

BAD_LIST = "قائمة الحزم لازم تكون أسماء."

SUITE = {
    OFFICE: {"label": "مكتب", "required": ["libreoffice-writer", "libreoffice-calc"],
             "optional": ["libreoffice-impress"]},
    PDF: {"label": "PDF", "required": ["okular"], "optional": ["poppler-utils"]},
    MEDIA: {"label": "وسائط", "required": ["vlc"], "optional": ["playerctl"]},
    ARCHIVE: {"label": "ضغط", "required": ["ark"], "optional": ["zip", "unzip"]},
    PASSWORDS: {"label": "كلمات سر", "required": ["keepassxc"], "optional": []},
    BACKUP: {"label": "نسخ احتياطي", "required": ["deja-dup"], "optional": ["rsync"]},
    DEVELOPER: {"label": "أدوات مطوّر", "required": ["git", "python3-dev", "gcc"],
                "optional": ["make", "gdb"]},
}

CATEGORIES = tuple(SUITE)


def _declared(values):
    if not isinstance(values, (list, tuple)):
        raise ValueError(BAD_LIST)
    clean = []
    for item in values:
        if not isinstance(item, str) or not item.strip():
            raise ValueError(BAD_LIST)
        name = item.strip()
        if name not in clean:
            clean.append(name)
    return clean


def check(declared):
    """What each category has and what it is missing, in a fixed order."""
    present = set(_declared(declared))
    rows = []
    for category in CATEGORIES:
        wanted = SUITE[category]
        missing_required = [name for name in wanted["required"] if name not in present]
        missing_optional = [name for name in wanted["optional"] if name not in present]
        rows.append({
            "category": category,
            "label": wanted["label"],
            "present": [name for name in wanted["required"] + wanted["optional"]
                        if name in present],
            "missing_required": missing_required,
            "missing_optional": missing_optional,
            "ok": not missing_required,
        })
    return {"categories": rows, "gaps": [row["category"] for row in rows if not row["ok"]],
            "complete": all(row["ok"] for row in rows),
            "basis": "قائمة الحزم المعلنة في البناء، مش المثبت على جهاز.",
            "line": describe(rows)}


def gaps(declared):
    """The required packages that are not declared, category by category."""
    answer = check(declared)
    return [{"category": row["category"], "packages": list(row["missing_required"])}
            for row in answer["categories"] if row["missing_required"]]


def describe(rows):
    """One Arabic line for the panel."""
    missing = sum(len(row["missing_required"]) for row in rows)
    if not missing:
        return "كل الفئات الموعودة موجودة في قائمة البناء."
    return "{} حزمة مطلوبة مش في قائمة البناء، في {} فئة.".format(
        missing, len([row for row in rows if row["missing_required"]]))
