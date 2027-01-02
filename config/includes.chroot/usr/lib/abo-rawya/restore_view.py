"""The restore side of the backups page: the plan first, the consent, then the files.

Nothing here decides what a restore would do - `restore_plan` owns that, and it
refuses to run without an explicit yes. This module answers the two questions the
screen asks: what does the plan look like in the page's words, and is the button
allowed to be a button yet.

The one rule that shapes the file: no writing happens anywhere in this module. The
writer and the trash mover are handed in by the caller, so a page that forgets to
ask for consent cannot write by accident.
"""
import backup_view
import restore_plan
import snapshot_verify

DEFAULT_LANGUAGE = "en"
MAX_ROWS = 60

LABELS = {
    "en": {
        "title": "Restore from a backup",
        "none": "There is no backup to restore from yet.",
        "source": "Backup: {} — {}",
        "stash_note": "Files the backup does not know are moved to {} beside the backups.",
        "summary_write": "{} would be written",
        "summary_keep": "{} already match",
        "summary_keep_one": "{} already matches",
        "summary_stash": "{} would be moved aside",
        "files": {"one": "one file", "two": "two files", "few": "{} files",
                  "many": "{} files"},
        "nothing_to_do": "Everything already matches this backup. Nothing would be written.",
        "consent": "I have read this plan and I want the restore to run.",
        "consent_note": "Nothing is written until you say so, and nothing is ever deleted.",
        "run": "Restore",
        "blocked": "The restore needs your agreement to this plan first.",
        "done": "Restore finished: {} written, {} moved aside, nothing deleted.",
        "steps": {"write": "Write", "keep": "Keep", "stash": "Move aside"},
        "rows_note": "Showing the first {} of {}.",
    },
    "ar": {
        "title": "استرجاع من نسخة",
        "none": "لسه مفيش نسخة تترجع منها.",
        "source": "النسخة: {} — {}",
        "stash_note": "الملفات اللي مش في النسخة بتتنقل على {} جنب النسخ.",
        "summary_write": "{} هيتكتب",
        "summary_keep": "{} مطابق أصلًا",
        "summary_keep_one": "{} مطابق أصلًا",
        "summary_stash": "{} هيتنقل جانبًا",
        "files": {"one": "ملف", "two": "ملفين", "few": "{} ملفات",
                  "many": "{} ملف"},
        "nothing_to_do": "كله مطابق للنسخة دي أصلًا. مفيش حاجة هتتكتب.",
        "consent": "قريت الخطة دي وعايز الاسترجاع يمشي.",
        "consent_note": "مفيش حاجة بتتكتب غير لما تقول، ومفيش حاجة بتتحذف خالص.",
        "run": "استرجع",
        "blocked": "الاسترجاع محتاج موافقتك على الخطة دي الأول.",
        "done": "الاسترجاع خلص: {} اتكتبوا، {} اتنقلوا جانبًا، ومفيش حاجة اتحذفت.",
        "steps": {"write": "يتكتب", "keep": "يفضل", "stash": "يتنقل جانبًا"},
        "rows_note": "بيتعرض أول {} من {}.",
    },
}


def language_of(language):
    if language not in LABELS:
        raise ValueError("a language is one of " + ", ".join(LABELS))
    return language


def words(language=DEFAULT_LANGUAGE):
    return LABELS[language_of(language)]


def _created(archive):
    """The time the archive was written, as the record format wants it."""
    import os
    import time
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(os.path.getmtime(archive)))


def checkpoint(archive, name=None):
    """A checkpoint record built from what is really inside the archive."""
    archive = str(archive)
    found = backup_view.contents(archive)
    if not found:
        raise ValueError("this archive holds no files to restore")
    return snapshot_verify.record(name or archive.rsplit("/", 1)[-1], _created(archive), found)


def current(directory):
    """The files that are on the machine now, digested the same way."""
    import hashlib
    from pathlib import Path
    directory = Path(directory)
    found = {}
    if not directory.is_dir():
        return found
    for path in sorted(directory.rglob("*")):
        if path.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            found[str(path.relative_to(directory))] = {"size": path.stat().st_size,
                                                       "sha256": digest}
    return found


def plan_for(archive, directory):
    """The plan for restoring one archive over one directory."""
    return restore_plan.plan(checkpoint(archive), current(directory))


def counted_file(count, language=DEFAULT_LANGUAGE):
    """A number of files said the way the language says it: one, two, few, many."""
    said = words(language)["files"]
    if count == 1:
        return said["one"]
    if count == 2:
        return said["two"]
    if 3 <= count <= 10:
        return said["few"].format(count)
    return said["many"].format(count)


# The plan is carried out in one order and read in another: the summary counts the
# writes first, so the list under it must start with them or the two disagree.
READING_ORDER = {"write": 0, "keep": 1, "stash": 2}


def rows(planned, language=DEFAULT_LANGUAGE, limit=MAX_ROWS):
    """The plan as the page shows it: one line per path and what would happen to it."""
    if not isinstance(planned, dict) or "steps" not in planned:
        raise ValueError("a plan is needed")
    said = words(language)
    shown = []
    ordered = sorted(planned["steps"], key=lambda step: READING_ORDER.get(step.get("step"), 9))
    for step in ordered[:limit]:
        shown.append({"action": said["steps"].get(step["step"], step["step"]),
                      "path": step["path"], "why": step["why"]})
    return shown


def summary_line(planned, language=DEFAULT_LANGUAGE):
    said = words(language)
    if not isinstance(planned, dict) or "steps" not in planned:
        raise ValueError("a plan is needed")
    if planned["writes"] == 0 and planned["stashes"] == 0:
        return said["nothing_to_do"]
    parts = []
    for key, word in (("writes", "summary_write"), ("keeps", "summary_keep"),
                      ("stashes", "summary_stash")):
        count = planned[key]
        if count:
            # English bends the verb for one; Arabic does not, so the Arabic side
            # simply has no one-form and the lookup falls back to the same word.
            if key == "keeps" and count == 1 and "summary_keep_one" in said:
                word = "summary_keep_one"
            parts.append(said[word].format(counted_file(count, language)))
    if language == "ar":
        return "، ".join(parts) + "."
    # English starts a sentence with a capital; Arabic has no such mark to add.
    joined = ", ".join(parts)
    return joined[:1].upper() + joined[1:] + "."


def screen(archive, directory, language=DEFAULT_LANGUAGE, limit=MAX_ROWS):
    """The restore section as data: the plan, the words, and whether it may run."""
    said = words(language)
    if archive is None:
        return {"title": said["title"], "empty": said["none"], "rows": [], "source": "",
                "stash_note": "",
                "summary": "", "consent": said["consent"],
                "consent_note": said["consent_note"], "run": said["run"],
                "can_run": False, "steps": 0}
    planned = plan_for(archive, directory)
    shown = rows(planned, language, limit)
    import activity_log
    source = said["source"].format(
        activity_log.isolate(str(archive).rsplit("/", 1)[-1]),
        activity_log.display_time(_created(archive), language))
    return {"title": said["title"], "empty": "", "rows": shown, "source": source,
            "stash_note": said["stash_note"].format(activity_log.isolate("restore-stash/"))
            if planned["stashes"] else "",
            "summary": summary_line(planned, language),
            "rows_note": said["rows_note"].format(len(shown), len(planned["steps"]))
            if len(planned["steps"]) > len(shown) else "",
            "consent": said["consent"], "consent_note": said["consent_note"],
            "run": said["run"], "can_run": True, "steps": len(planned["steps"]),
            "plan": planned}


def run(planned, consent, write, stash, language=DEFAULT_LANGUAGE):
    """Carry out a plan, and say so in the page's words. Refuses without a yes."""
    said = words(language)
    result = restore_plan.run(planned, consent, write, stash)
    result["line"] = said["done"].format(len(result["written"]), len(result["stashed"]))
    return result
