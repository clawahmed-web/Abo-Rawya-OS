"""The installer's three steps in order, each answered by the module that owns it.

Before anything is written the installer asks three things: which disk, which
profile, and then it shows the review. Each of those already has an owner -
`install_storage_preflight` knows which disks exist and which of them are
protected, `installer_profile_document` knows what a usable profile is, and
`install_review` knows whether the write may happen. This module only puts them in
order: it says which step is current, what that step still needs, and whether the
flow has reached the review.

Four rules hold:

* A disk is a step only when it is one the inventory named and the inventory does
  not protect it. A path the inventory never saw is not a choice.
* A profile is a step only when its document validates. A half-written document is
  not a profile.
* The flow is finished only when the review says the write may happen; three
  answered steps are not the same thing as a permitted write.
* Nothing here writes, partitions, formats or mounts. It reports where the owner
  is, and the owner moves.
"""
import installer_profile_document
import install_review
from install_review import join_arabic

STEPS = ("disk", "profile", "review")
DEFAULT_LANGUAGE = "en"

WORDS = {
    "en": {"title": {"disk": "Choose the disk", "profile": "Choose the profile",
                     "review": "Review before writing"},
           "current": "Next: {}.",
           "finished": "The review allows the write. The write itself is the next step.",
           "needs_disk": "No disk is chosen from the disks the inventory found.",
           "needs_profile": "The profile is not usable yet: {}",
           "needs_review": "The review is not ready yet: {}",
           "step_done": "Done"},
    "ar": {"title": {"disk": "اختيار القرص", "profile": "اختيار الملف الشخصي",
                     "review": "المراجعة قبل الكتابة"},
           "current": "الخطوة الجاية: {}.",
           "finished": "المراجعة سامحة بالكتابة. الكتابة نفسها هي الخطوة اللي بعدها.",
           "needs_disk": "مفيش قرص مختار من القرص اللي الجرد لقاه.",
           "needs_profile": "الملف الشخصي لسه مش صالح: {}",
           "needs_review": "المراجعة لسه مش جاهزة: {}",
           "step_done": "خلصت"},
}


def words(language):
    return WORDS.get(language or DEFAULT_LANGUAGE, WORDS[DEFAULT_LANGUAGE])


def _disk_choice(inventory, request):
    """The disk the owner named, if the inventory found it and does not protect it."""
    if not isinstance(inventory, list):
        raise ValueError("the disk inventory is a list of disks")
    if not isinstance(request, dict):
        raise ValueError("the request is a mapping")
    chosen = request.get("chosen_device")
    if not isinstance(chosen, str) or not chosen.strip():
        return None
    chosen = chosen.strip()
    for disk in inventory:
        if not isinstance(disk, dict):
            continue
        if disk.get("path") != chosen:
            continue
        if disk.get("protected"):
            return None
        return chosen
    return None


MISSING_PROFILE = "الملف الشخصي ناقص: {}."
BAD_PROFILE = "الملف الشخصي مش مقروء كوثيقة معروفة."


def _missing_parts(document):
    """Which pieces of a profile document are not there, in the owner's words."""
    if not isinstance(document, dict):
        return None
    names = {"name": "الاسم", "language": "اللغة", "selection": "قايمة الملفات",
             "schema_version": "نسخة المستند", "created_at": "وقت الإنشاء"}
    return [words for key, words in names.items() if document.get(key) in (None, "", [])]


def _profile_answer(document):
    """The profile, or why the owner of the document would not take it.

    The reason is written here in Arabic and names what is missing. The exception the
    owner of the document raises is English and internal; putting its text on the
    screen would show the owner a sentence written for a programmer.
    """
    try:
        installer_profile_document.validate_document(document)
    except ValueError:
        missing = _missing_parts(document)
        if missing:
            return None, MISSING_PROFILE.format(join_arabic(missing))
        return None, BAD_PROFILE
    return document, ""


def build(*, inventory, request, profile_document, preflight_state,
          storage_summary, driver_summary, language=DEFAULT_LANGUAGE):
    """The three steps as data: what is done, what is current, and the line for it."""
    said = words(language)
    disk = _disk_choice(inventory, request)
    profile, why_not = _profile_answer(profile_document)
    review = None
    if disk and profile is not None:
        review = install_review.build(request=request, preflight_state=preflight_state,
                                      profile_document=profile,
                                      storage_summary=storage_summary,
                                      driver_summary=driver_summary, language=language)
    answered = {"disk": disk is not None, "profile": profile is not None,
                "review": bool(review and review.get("may_write"))}
    # A step cannot be done while a step before it is still open: the owner reading
    # the window would see the third question answered before the first one.
    done = {}
    before = True
    for step in STEPS:
        done[step] = before and answered[step]
        before = done[step]
    steps = [{"id": step, "title": said["title"][step], "done": done[step]}
             for step in STEPS]
    missing = [step for step in STEPS if not done[step]]
    current = missing[0] if missing else None
    if current == "disk":
        line = said["needs_disk"]
    elif current == "profile":
        line = said["needs_profile"].format(why_not or "—")
    elif current == "review":
        line = said["needs_review"].format(review["line"] if review else "—")
    else:
        line = said["finished"]
    # The request travels with the flow because the write needs the same words the
    # guard checks: a window that had to rebuild it could rebuild it differently.
    return {"steps": steps, "current": current, "missing": missing,
            "finished": not missing, "disk": disk, "profile": profile,
            "review": review, "line": line, "request": dict(request)}


def describe(flow):
    """One line for the screen: the step the owner is on, or that the flow is done."""
    if not isinstance(flow, dict):
        raise ValueError("the flow is a mapping")
    return flow.get("line") or ""
