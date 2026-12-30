"""What went wrong, said in a way the owner can act on.

A raw error message tells him nothing: it names a file he did not know existed and
a code nobody remembers. This module turns a report into three things — what
happened, why, and the steps that bring it back — in Arabic, for the errors that
are known. Four rules hold:

* Only the catalogue answers. A report that matches nothing gets "مش عارف السبب
  بالظبط" with the nearest likely cause and one safe next step. No invented fix,
  no guessed file name, no made-up command.
* No file is ever fetched from the internet. The module has no network code at all,
  and its advice never points at a file-download site. A missing system file comes
  back from a healthy copy on the same machine, from the program's own repair, or
  from the vendor's official package.
* A protection program that removed a file is named as such, with the place the
  file came from, so restoring it is a decision and not a guess.
* Every answer carries its steps. An answer with no way forward is not an answer.
"""
import re

UNKNOWN = "unknown"
KNOWN = ("protection_removed", "missing_dll", "permission_denied", "missing_path",
         "wrong_version")

OFFICIAL_DOMAINS = ("microsoft.com", "support.microsoft.com", "catalog.update.microsoft.com",
                    "nvidia.com", "amd.com", "intel.com", "steampowered.com",
                    "epicgames.com", "ubisoft.com", "ea.com", "battle.net")

NEVER_FROM_DOWNLOAD_SITES = "متحمّلش الملف من مواقع تحميل ملفات أو من أي لينك حد بعتهولك."

NO_IDEA = "مش عارف السبب بالظبط."
URL = re.compile(r"https?://([^/\s]+)", re.IGNORECASE)

DLL_SOURCES = {
    "vcruntime140.dll": {"package": "Microsoft Visual C++ Redistributable 2015–2022",
                         "vendor": "Microsoft"},
    "msvcp140.dll": {"package": "Microsoft Visual C++ Redistributable 2015–2022",
                     "vendor": "Microsoft"},
    "vcruntime140_1.dll": {"package": "Microsoft Visual C++ Redistributable 2015–2022",
                           "vendor": "Microsoft"},
    "d3dx9_43.dll": {"package": "DirectX End-User Runtime", "vendor": "Microsoft"},
    "xinput1_3.dll": {"package": "DirectX End-User Runtime", "vendor": "Microsoft"},
    "d3dcompiler_47.dll": {"package": "DirectX End-User Runtime", "vendor": "Microsoft"},
    "msvcp100.dll": {"package": "Microsoft Visual C++ Redistributable 2010", "vendor": "Microsoft"},
    "physx3_x64.dll": {"package": "NVIDIA PhysX System Software", "vendor": "NVIDIA"},
}


def _text(value, what):
    if not isinstance(value, str):
        raise ValueError("{} لازم يبقى نص.".format(what))
    return value


def _report(value):
    if not isinstance(value, dict):
        raise ValueError("التقرير لازم يبقى تفاصيل الخطأ.")
    text = value.get("text", "")
    _text(text, "نص الخطأ")
    path = value.get("path", "")
    _text(path, "المسار")
    code = value.get("code")
    if code is not None and (isinstance(code, bool) or not isinstance(code, (int, str))):
        raise ValueError("رقم الخطأ رقم أو نص.")
    return {"text": text, "path": path, "code": code,
            "program": _text(value.get("program", ""), "اسم البرنامج")}


def official_only(text):
    """Whether this text points only at vendor pages, never at a download site."""
    _text(text, "النص")
    for host in URL.findall(text):
        host = host.lower().lstrip("www.")
        if not any(host == domain or host.endswith("." + domain) for domain in OFFICIAL_DOMAINS):
            return False
    return True


def _haystack(report):
    return " ".join([report["text"], report["path"], str(report["code"] or ""),
                     report["program"]]).lower()


def _dll_name(report):
    found = re.findall(r"[A-Za-z0-9_.-]+\.dll", report["text"] + " " + report["path"], re.IGNORECASE)
    return found[0].lower() if found else ""


def dll_source(name):
    """Where the official package for this file comes from, or nothing."""
    _text(name, "اسم الملف")
    return dict(DLL_SOURCES.get(name.strip().lower(), {})) or None


def _protection_removed(report, hay):
    words = ("quarantine", "was removed", "has been removed", "threat", "virus",
             "defender", "اتشال", "اتعزل", "عزل", "فيروس", "حماية")
    return any(word in hay for word in words) and ("dll" in hay or "exe" in hay or "ملف" in hay)


def _missing_dll(report, hay):
    words = ("dll", "cannot find", "not found", "missing", "مش موجود", "ناقص", "مفقود")
    return ".dll" in hay or ("dll" in hay and any(word in hay for word in words))


def _permission(report, hay):
    if report["code"] in (13, "13", 5, "5", "EACCES", "EPERM"):
        return True
    words = ("permission denied", "access is denied", "denied", "صلاحية", "مصرح",
             "مسموح", "administrator", "مسؤول")
    return any(word in hay for word in words)


def _missing_path(report, hay):
    if report["code"] in (2, "2", "ENOENT"):
        return True
    words = ("no such file", "cannot find the path", "path not found", "المسار مش موجود",
             "مسار غلط", "مش لاقي المسار")
    return any(word in hay for word in words)


def _wrong_version(report, hay):
    words = ("version", "requires", "older", "newer", "0xc000007b", "bad image",
             "نسخة", "إصدار", "معمارية", "32", "64")
    return any(word in hay for word in words) and ("version" in hay or "نسخة" in hay
                                                   or "إصدار" in hay or "0xc000007b" in hay)


MATCHERS = (("protection_removed", _protection_removed), ("missing_dll", _missing_dll),
            ("permission_denied", _permission), ("missing_path", _missing_path),
            ("wrong_version", _wrong_version))


def _protection_answer(report):
    where = report["path"] or "مكان الملف اللي في الرسالة"
    return {
        "id": "protection_removed",
        "title": "برنامج حماية شال ملف",
        "what": "برنامج الحماية (Defender أو غيره) شال الملف {}.".format(where),
        "cause": "الملف اتشال لأنه اتشك فيه: ملف لعبة بيعدّل الذاكرة، أو ملف نظام اتغيّر، "
                 "أو الملف جاي من مصدر مش معروف.",
        "steps": [
            "افتح سجل الحماية عندك وشوف قسم الحجر (Quarantine) — الملف اللي اتشال بيبقى مذكور باسمه.",
            "لو الملف بتاع اللعبة أو البرنامج نفسه: استخدم خيار «التحقق من الملفات» في اللعبة "
            "أو شغّل الـinstaller الرسمي تاني، وهو بيرجّع الملف لمكانه الأصلي {}.".format(where),
            "لو الملف من ملفات النظام: شغّل موجه الأوامر كمسؤول واكتب sfc /scannow، وبعده "
            "DISM /Online /Cleanup-Image /RestoreHealth، ودول بيرجّعوا نسخة سليمة من الجهاز نفسه.",
            "لو أنت واثق إن الملف بتاع البرنامج وسليم: ارجّعه من الحجر واستثني مجلده من الفحص.",
            NEVER_FROM_DOWNLOAD_SITES,
        ],
        "source": "نسخة سليمة من نفس الجهاز أو الـinstaller الرسمي بتاع البرنامج",
    }


def _dll_answer(report):
    name = _dll_name(report) or "الملف اللي في الرسالة"
    source = dll_source(name)
    steps = [
        "اقرا اسم الملف والمسار الكامل من الرسالة — نفس الاسم بيفرق: 32 غير 64.",
        "اعرف البرنامج اللي بيطلبه: الرسالة بتقول اسم البرنامج اللي مش لاقي الملف.",
    ]
    if source:
        steps.append("نزّل {} من {} — دي الحزمة الرسمية اللي فيها {}.".format(
            source["package"], source["vendor"], name))
    else:
        steps.append("لو الملف مش في الكتالوج: شوف البرنامج نفسه — أغلب الألعاب بتحتاج حزمة "
                     "Visual C++ Redistributable أو DirectX من الشركة المصنّعة، ونزّلها من موقعها الرسمي.")
    steps.append("لو الملف بتاع لعبة على Steam أو Epic: استخدم «التحقق من الملفات» وهي بتنزّل الناقص.")
    steps.append(NEVER_FROM_DOWNLOAD_SITES)
    return {
        "id": "missing_dll",
        "title": "ملف DLL ناقص",
        "what": "البرنامج محتاج {} ومش لاقيه في المسار اللي بيدوّر فيه.".format(name),
        "cause": "الحزمة اللي فيها الملف مش متثبتة، أو الملف اتشال، أو البرنامج 32-بت والملف 64-بت.",
        "steps": steps,
        "source": ("{} من {}".format(source["package"], source["vendor"]) if source
                   else "موقع الشركة المصنّعة للبرنامج"),
    }


def _permission_answer(report):
    return {
        "id": "permission_denied",
        "title": "صلاحية مرفوضة",
        "what": "البرنامج حاول يقرا أو يكتب في {} والنظام رفض.".format(
            report["path"] or "مكان محمي"),
        "cause": "المكان محتاج صلاحية مسؤول، أو الملف مقفول باسم مستخدم تاني، أو التعديل على "
                 "مجلد النظام من غير رفع الصلاحية.",
        "steps": [
            "لو المكان جوه مجلد النظام: شغّل البرنامج بـ«تشغيل كمسؤول».",
            "اتأكد إن الملف مش مفتوح في برنامج تاني، ولو مفتوح اقفله وجرّب تاني.",
            "لو الملف جاي من جهاز تاني أو من فلاشة: خد نسخة منه على مجلدك انت وشغّله من هناك.",
            "لو الرسالة بتتكرر مع كل برنامج: راجع صلاحيات المستخدم على المجلد، مش على البرنامج.",
        ],
        "source": None,
    }


def _path_answer(report):
    return {
        "id": "missing_path",
        "title": "مسار مش موجود",
        "what": "البرنامج بيدوّر على {} ومش موجود.".format(report["path"] or "مسار في الرسالة"),
        "cause": "المسار اتغيّر أو المجلد اتشال، أو الهارد أو الفلاشة مش موصولة، أو حرف القرص اتغيّر.",
        "steps": [
            "افتح المسار بنفسك من المستكشف وشوفه موجود ولا لأ.",
            "لو على فلاشة أو هارد خارجي: وصّله وشوف الحرف — ممكن يكون اتغيّر من D لـE.",
            "لو المجلد نفسه مش موجود: ده مش خطأ صلاحيات — البرنامج محتاج يتثبت تاني أو ملفاته تتحقق.",
            "لو المسار فيه حروف عربية أو مسافة في الآخر: غيّره لمجلد إنجليزي وجرّب.",
        ],
        "source": None,
    }


def _version_answer(report):
    return {
        "id": "wrong_version",
        "title": "نسخة غلط",
        "what": "البرنامج أو الملف اللي في الرسالة نسخته مش النسخة اللي محتاجة الباقي.",
        "cause": "32-بت مع 64-بت، أو نسخة أقدم من المطلوب، أو تعريف كارت شاشة قديم، "
                 "أو ملف من نسخة تانية من نفس البرنامج.",
        "steps": [
            "شوف البرنامج 32-بت ولا 64-بت، ونزّل الحزمة اللي بنفس المعمارية.",
            "لو الرسالة 0xc000007b: دي أشهر علامة على خلط 32 و64 — راجع الحزم اللي ثبّتها.",
            "حدّث تعريف كارت الشاشة من موقع الشركة المصنّعة للكارت.",
            "لو البرنامج اتحدّث قريب: ارجع للنسخة اللي قبله من نفس البرنامج، مش من موقع تحميل.",
        ],
        "source": None,
    }


ANSWERS = {
    "protection_removed": _protection_answer,
    "missing_dll": _dll_answer,
    "permission_denied": _permission_answer,
    "missing_path": _path_answer,
    "wrong_version": _version_answer,
}


def _nearest(report, hay):
    if ".dll" in hay:
        return "أقرب احتمال: ملف DLL مطلوب مش موجود أو اتشال، والرسالة مش فيها اسمه بشكل واضح."
    if report["path"]:
        return "أقرب احتمال: مشكلة في المسار اللي في الرسالة، لكن مش واضح هل الملف مش موجود ولا ممنوع."
    if report["code"] is not None:
        return "رقم الخطأ ده مش في الكتالوج، فمش هخمّن سببه."
    return "مفيش تفاصيل كفاية في الرسالة عشان أقول سبب."


def _unknown(report, hay):
    return {
        "id": UNKNOWN,
        "title": "خطأ مش في الكتالوج",
        "what": NO_IDEA,
        "cause": _nearest(report, hay),
        "steps": [
            "خد صورة من الرسالة كاملة: النص ورقم الخطأ والمسار، وابعتلي إياها.",
            "قوللي حصل إمتى: بعد تثبيت، بعد تحديث، أو من غير ما تلمس حاجة.",
            NEVER_FROM_DOWNLOAD_SITES,
            "متشغّلش أداة إصلاح مجهولة على الجهاز قبل ما نعرف السبب.",
        ],
        "source": None,
    }


def explain(report):
    """What happened, why, and the steps back — or an honest 'I do not know'."""
    clean = _report(report)
    hay = _haystack(clean)
    for name, matches in MATCHERS:
        if matches(clean, hay):
            answer = ANSWERS[name](clean)
            break
    else:
        answer = _unknown(clean, hay)
    answer["known"] = answer["id"] != UNKNOWN
    for line in answer["steps"] + ([answer["source"]] if answer["source"] else []):
        if not official_only(line):
            raise ValueError("الإجابة فيها لينك مش من مصدر رسمي.")
    if not answer["steps"]:
        raise ValueError("الإجابة من غير خطوات مش إجابة.")
    answer["text"] = describe(answer)
    return answer


def describe(answer):
    """One Arabic paragraph a person can read out loud."""
    if not isinstance(answer, dict) or answer.get("id") not in KNOWN + (UNKNOWN,):
        raise ValueError("الإجابة مش معروفة.")
    lines = ["اللي حصل: {}".format(answer.get("what", ""))]
    lines.append("السبب: {}".format(answer.get("cause", "")))
    steps = answer.get("steps") or []
    if steps:
        numbered = " ".join("{}) {}".format(number + 1, step)
                           for number, step in enumerate(steps))
        lines.append("الحل: {}".format(numbered))
    if answer.get("source"):
        lines.append("المصدر الرسمي: {}".format(answer["source"]))
    if answer.get("id") == UNKNOWN:
        lines.insert(0, NO_IDEA)
    return "\n".join(lines)


def catalogue():
    """The known errors, as a list the panel can show."""
    return [{"id": name, "title": ANSWERS[name](_report({}))["title"]} for name in KNOWN]
