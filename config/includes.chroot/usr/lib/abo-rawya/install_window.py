"""The installer window: the three steps, drawn, with the owner's answers going out.

`install_flow` decides which step is open and why; `install_review_ui` draws the last
step. This module is the window around them. It answers nothing itself: a disk is a
button the caller is told about, a profile is a button the caller is told about, and
the write is a callback the caller owns. Rebuild the flow after every answer and hand
it back in - the window follows the flow, never the other way round.

Two rules hold:

* A disk the inventory protects is shown and is not a button: the owner sees why it
  cannot be used instead of finding it missing.
* The write button exists only when the flow is finished, which already means the
  review allowed it. Nothing here writes, partitions, formats or mounts.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout,
                             QWidget)

import disk_write_guard
import install_profiles
import install_review_ui
import install_write
import window_title

DEFAULT_LANGUAGE = "en"
WORDS = {
    "en": {"title": "Install", "done": "done", "open": "now", "later": "next",
           "protected": "protected - the system or a mounted disk",
           "choose": "Choose", "chosen": "Chosen", "profiles": "Profiles",
           "no_disks": "The inventory found no disks.",
           "write": "Write", "cancel": "Cancel",
           "warning": "Everything on this disk will be erased. There is no undo.",
           "warning_disk": "The disk you chose: {}",
           "commands": "These are the exact commands:",
           "confirm": "I understand - erase and write",
           "type_disk": "Type the disk name to confirm: {}",
           "type_here": "Type it here",
           "back": "Back",
           "running": "Writing…",
           "finished_ok": "Done. {} steps ran.",
           "stopped": "Stopped at step {}: {}",
           "refused": "The write was refused: {}",
           "guard_stopped": "The disk guard is stopping this: the write is not allowed.",
           "reason": "Why: {}{}",
           "details": "Details",
           "hide_details": "Hide the details",
           "needs_words": "the owner's confirmation is missing",
           "needs_choice": "no disk was named",
           "wrong_device": "the named disk is not the chosen one",
           "system_disk": "this is the disk the system runs on",
           "other_system": "another system is on this disk",
           "unknown_target": "the disk state is unknown",
           "bad_request": "the request is incomplete",
           "preflight": "Preflight",
           "readiness": "Profile and facts",
           "guard": "Disk guard"},
    "ar": {"title": "التثبيت", "done": "خلصت", "open": "دلوقتي", "later": "بعدها",
           "protected": "محمي — عليه النظام أو قرص مركّب",
           "choose": "اختار", "chosen": "مختار", "profiles": "الملفات الشخصية",
           "no_disks": "الجرد مالقاش أقراص.", "write": "اكتب", "cancel": "إلغاء",
           "warning": "كل حاجة على القرص ده هتتشال. مفيش رجوع.",
           "warning_disk": "القرص اللي اخترته: {}",
           "commands": "دي الأوامر بالظبط:",
           "confirm": "أنا فاهم — امسح واكتب",
           "type_disk": "اكتب اسم القرص عشان تأكّد: {}",
           "type_here": "اكتب الاسم هنا",
           "back": "رجوع",
           "running": "بيكتب…",
           "finished_ok": "خلصت. {} خطوة اتنفذت.",
           "stopped": "وقفت عند الخطوة {}: {}",
           "refused": "الكتابة اترفضت: {}",
           "guard_stopped": "حارس القرص واقف في وش الكتابة دي: الكتابة مش مسموحة.",
           "reason": "السبب: {}{}",
           "details": "تفاصيل",
           "hide_details": "إخفاء التفاصيل",
           "needs_words": "ناقص تأكيد الكتابة",
           "needs_choice": "مفيش قرص متسمّى",
           "wrong_device": "القرص المتسمّى مش هو المختار",
           "system_disk": "ده القرص اللي النظام شغال عليه",
           "other_system": "على القرص ده نظام تاني",
           "unknown_target": "حالة القرص مش معروفة",
           "bad_request": "الطلب ناقص",
           "preflight": "التجهيز",
           "readiness": "الملف الشخصي والحقائق",
           "guard": "حارس القرص"},
}


def words(language):
    return WORDS.get(language or DEFAULT_LANGUAGE, WORDS[DEFAULT_LANGUAGE])


class InstallWindow(QWidget):
    """The installer's window: the steps, the open one, and the way on."""

    def __init__(self, flow, inventory=None, language=DEFAULT_LANGUAGE,
                 on_choose_disk=None, on_choose_profile=None, on_write=None,
                 on_cancel=None, parent=None):
        super().__init__(parent)
        if not isinstance(flow, dict):
            raise ValueError("the window needs the flow the data module built")
        self.setObjectName("InstallWindow")
        self.flow = flow
        self.inventory = inventory or []
        self.language = language if language in WORDS else DEFAULT_LANGUAGE
        # The title bar names the window. Left alone, Qt names it after the script
        # that opened it, so the installer would announce a file name.
        window_title.apply(self, window_title.INSTALL, self.language)
        self.said = words(self.language)
        self.on_choose_disk = on_choose_disk
        self.on_choose_profile = on_choose_profile
        self.on_write = on_write
        self.on_cancel = on_cancel
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(22, 18, 22, 22)
        self.box.setSpacing(8)
        self.title = QLabel(self.said["title"])
        self.title.setObjectName("H1")
        self.box.addWidget(self.title)
        self.steps = {}
        for step in flow["steps"]:
            row = QLabel("")
            row.setObjectName("Value")
            self.box.addWidget(row)
            self.steps[step["id"]] = row
        self.body = QWidget()
        self.body.setStyleSheet("background: transparent;")
        self.body_box = QVBoxLayout(self.body)
        self.body_box.setContentsMargins(0, 8, 0, 0)
        self.body_box.setSpacing(6)
        self.box.addWidget(self.body)
        self.line = QLabel("")
        self.line.setObjectName("Muted")
        self.line.setWordWrap(True)
        self.box.addWidget(self.line)
        bottom = QHBoxLayout()
        bottom.addStretch(1)
        self.cancel_button = QPushButton(self.said["cancel"])
        self.cancel_button.setObjectName("Ghost")
        self.cancel_button.clicked.connect(self.cancel)
        bottom.addWidget(self.cancel_button)
        self.write_button = QPushButton(self.said["write"])
        self.write_button.setObjectName("Primary")
        self.write_button.clicked.connect(self.write)
        bottom.addWidget(self.write_button)
        self.box.addLayout(bottom)
        self.review_screen = None
        # The plan the owner confirmed, and the result of running it. Both start
        # empty: nothing is written because a window opened.
        self.planned = None
        self.result = None
        self.refusal = ""
        self.refresh()

    # --- drawing ----------------------------------------------------------
    def _clear_body(self):
        while self.body_box.count():
            item = self.body_box.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

    def _mark(self, step):
        if step["done"]:
            return self.said["done"]
        return self.said["open"] if self.flow["current"] == step["id"] else self.said["later"]

    def refresh(self):
        for step in self.flow["steps"]:
            self.steps[step["id"]].setText("{} — {}".format(step["title"], self._mark(step)))
        self._clear_body()
        self.review_screen = None
        current = self.flow["current"]
        if current == "disk":
            self._draw_disks()
        elif current == "profile":
            self._draw_profiles()
        elif current == "review" or self.flow.get("finished"):
            # The review is the last screen whether it allowed the write or not: a
            # finished flow still shows what it agreed to.
            self._draw_review()
        self.line.setText(self.flow.get("line") or "")
        # The write is a button only when the flow reached the review and the review
        # allowed it; the flow's `finished` already carries both.
        self.write_button.setEnabled(bool(self.flow.get("finished")))
        return self.flow

    def _draw_disks(self):
        if not self.inventory:
            empty = QLabel(self.said["no_disks"])
            empty.setObjectName("Muted")
            self.body_box.addWidget(empty)
            return
        for disk in self.inventory:
            if not isinstance(disk, dict):
                continue
            path = disk.get("path") or "?"
            row = QHBoxLayout()
            label = QLabel(path)
            label.setObjectName("Value")
            row.addWidget(label)
            if disk.get("protected"):
                note = QLabel(self.said["protected"])
                note.setObjectName("Muted")
                row.addWidget(note)
            else:
                button = QPushButton(self.said["choose"])
                button.setObjectName("Ghost")
                button.clicked.connect(lambda _=False, p=path: self.choose_disk(p))
                row.addWidget(button)
            row.addStretch(1)
            holder = QWidget()
            holder.setStyleSheet("background: transparent;")
            holder.setLayout(row)
            self.body_box.addWidget(holder)

    def _draw_profiles(self):
        heading = QLabel(self.said["profiles"])
        heading.setObjectName("H2")
        self.body_box.addWidget(heading)
        for key in install_profiles.PROFILES:
            profile = install_profiles.PROFILES[key]
            title = profile.title_ar if self.language == "ar" else profile.title
            button = QPushButton("{} — {}".format(title, key))
            button.setObjectName("Ghost")
            button.clicked.connect(lambda _=False, k=key: self.choose_profile(k))
            self.body_box.addWidget(button)

    def _draw_review(self):
        review = self.flow.get("review")
        if not review:
            return
        self.review_screen = install_review_ui.build(review, language=self.language,
                                                    on_write=self.write)
        # The window owns the two buttons at the bottom; the screen inside would draw
        # a second pair, and two "Write" buttons on the write screen is one too many.
        self.review_screen.write_button.hide()
        self.review_screen.cancel_button.hide()
        self.body_box.addWidget(self.review_screen)

    # --- the owner's answers ---------------------------------------------
    def choose_disk(self, path):
        return self.on_choose_disk(path) if self.on_choose_disk else None

    def choose_profile(self, key):
        return self.on_choose_profile(key) if self.on_choose_profile else None

    def write(self):
        """The owner pressed Write: ask the guard, then ask him to confirm the disk.

        The guard answers here, not in the caller. A flow that finished still says
        nothing about this exact device, and a window that ran the write on
        `finished` alone would be trusting the wrong question.
        """
        if not self.flow.get("finished"):
            return None
        planned = install_write.plan(self.flow.get("request") or {})
        if not planned["allowed"]:
            self.refusal = self.said["refused"].format(planned["reason"])
            # The review underneath said "the write is allowed" about the request it
            # was built with. Leaving it there while the guard says no puts
            # "allowed" and "refused" on one screen, which is how a person decides
            # the wrong thing. The refusal replaces the screen instead.
            self._draw_refusal(planned["reason"])
            # A refused write has no way on from this window: not the confirmation
            # screen, not the write button, nothing to press twice.
            self.planned = None
            self.write_button.setEnabled(False)
            return {"ok": False, "refused": True, "reason": planned["reason"]}
        self.planned = planned
        self._draw_confirm(planned)
        return {"ok": False, "awaiting_confirmation": True, "device": planned["device"]}

    def _confirmation_changed(self, text):
        """The button opens only when the typed name is the chosen disk's name."""
        wanted = (self.planned or {}).get("device") or ""
        matches = bool(wanted) and text.strip() == wanted
        if hasattr(self, "confirm_button"):
            self.confirm_button.setEnabled(matches)
        return matches

    def confirm_write(self):
        """The owner's own confirmation on this screen: run the plan, report where it stopped."""
        if self.planned is None:
            return None
        typed = self.confirm_field.text().strip() if hasattr(self, "confirm_field") else ""
        if typed != self.planned["device"]:
            return {"ok": False, "refused": True, "reason": "the typed disk is not the chosen one"}
        # The typed name goes to the guard as the confirmation, so the same answer
        # the owner gave is the one the guard checks.
        request = dict(self.flow.get("request") or {})
        request["typed_device"] = typed
        replanned = install_write.plan(request)
        if not replanned["allowed"]:
            self._draw_refusal(replanned["reason"])
            return {"ok": False, "refused": True, "reason": replanned["reason"]}
        self.planned = replanned
        self.line.setText(self.said["running"])
        result = self.on_write(self.planned) if self.on_write else None
        self.result = result
        self._draw_result(result)
        return result

    def _toggle_refusal_details(self):
        """Show or hide what the owners checked, on the refusal screen."""
        showing = not self.refusal_details_shown
        self.refusal_details_shown = showing
        self.refusal_details.setVisible(showing)
        self.details_button.setText(self.said["hide_details"] if showing
                                    else self.said["details"])
        self.adjustSize()
        return showing

    def go_back(self):
        """Back to the review, with nothing written and no plan kept."""
        self.planned = None
        self.refresh()
        return {"ok": False, "back": True}

    def _short_reason(self, reason):
        """The reason in the owner's terms: what is missing, before the guard's wording."""
        for prefix, key in ((disk_write_guard.NO_WORDS.split("{}")[0], "needs_words"),
                            (disk_write_guard.NO_CHOICE, "needs_choice"),
                            (disk_write_guard.WRONG_DEVICE, "wrong_device"),
                            (disk_write_guard.SYSTEM_DISK, "system_disk"),
                            (disk_write_guard.OTHER_SYSTEM, "other_system"),
                            (disk_write_guard.UNKNOWN_TARGET, "unknown_target"),
                            (disk_write_guard.BAD_ACTION, "bad_request"),
                            (disk_write_guard.BAD_DEVICE, "bad_request"),
                            (disk_write_guard.BAD_FACTS, "bad_request")):
            if isinstance(reason, str) and reason.startswith(prefix):
                return self.said[key]
        return ""

    def _draw_refusal(self, reason):
        """One sentence and its reason: this write is not happening."""
        self._clear_body()
        stopped = QLabel(self.said["guard_stopped"])
        stopped.setObjectName("H2")
        stopped.setWordWrap(True)
        self.body_box.addWidget(stopped)
        short = self._short_reason(reason)
        why = QLabel(self.said["reason"].format(short + " — " if short else "", reason))
        why.setObjectName("Value")
        why.setWordWrap(True)
        self.body_box.addWidget(why)
        # The owners' sentences stay reachable here too: a refused write is exactly
        # when someone wants to know what was checked.
        self.details_button = QPushButton(self.said["details"])
        self.details_button.setObjectName("Ghost")
        self.details_button.clicked.connect(self._toggle_refusal_details)
        self.body_box.addWidget(self.details_button)
        self.refusal_details = QWidget()
        self.refusal_details.setStyleSheet("background: transparent;")
        details = QVBoxLayout(self.refusal_details)
        details.setContentsMargins(0, 0, 0, 0)
        details.setSpacing(6)
        review = self.flow.get("review") or {}
        for key, caption in (("preflight", self.said.get("preflight")),
                             ("readiness", self.said.get("readiness")),
                             ("guard", self.said.get("guard"))):
            # The guard's line comes from this window's own answer, not from the
            # review: the review was built for the request it saw, and repeating
            # "the write is allowed" here would undo the whole point of the screen.
            said = reason if key == "guard" else (review.get(key) or {}).get("line")
            line = QLabel("{}: {}".format(caption, said or "—"))
            line.setObjectName("Muted")
            line.setWordWrap(True)
            details.addWidget(line)
        self.refusal_details_shown = False
        self.refusal_details.setVisible(False)
        self.body_box.addWidget(self.refusal_details)
        self.body_box.addStretch(1)
        # Two lines do not need a 760-pixel window: the screen shrinks to what it says.
        self.adjustSize()
        # The screen says it once. The status line below it said the same sentence
        # again, which reads as two different refusals.
        self.line.setText("")
        return stopped

    def _draw_confirm(self, planned):
        """The warning between the review and the disk, with the commands on it."""
        self._clear_body()
        warning = QLabel(self.said["warning"])
        warning.setObjectName("H2")
        warning.setWordWrap(True)
        self.body_box.addWidget(warning)
        disk = QLabel(self.said["warning_disk"].format(planned["device"]))
        disk.setObjectName("Value")
        self.body_box.addWidget(disk)
        caption = QLabel(self.said["commands"])
        caption.setObjectName("Muted")
        self.body_box.addWidget(caption)
        for line in install_write.describe(planned, self.language):
            command = QLabel(line)
            command.setObjectName("Muted")
            command.setWordWrap(True)
            self.body_box.addWidget(command)
        # The confirmation is the disk's own name, typed in Latin letters: it works
        # on any keyboard, and it makes the owner read the disk he picked before it
        # is erased. The Arabic phrase would stop a person whose keyboard is not set
        # up, and a button alone would be a check that always says yes.
        typed = QLabel(self.said["type_disk"].format(planned["device"]))
        typed.setObjectName("Muted")
        self.body_box.addWidget(typed)
        self.confirm_field = QLineEdit()
        self.confirm_field.setObjectName("ConfirmDisk")
        # A neutral hint, never the disk's name: a greyed-out name reads as
        # already typed, and then a closed button looks like a broken one.
        self.confirm_field.setPlaceholderText(self.said.get("type_here", ""))
        self.confirm_field.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.confirm_field.textChanged.connect(self._confirmation_changed)
        self.body_box.addWidget(self.confirm_field)
        row = QHBoxLayout()
        row.addStretch(1)
        self.back_button = QPushButton(self.said["back"])
        self.back_button.setObjectName("Ghost")
        self.back_button.clicked.connect(self.go_back)
        row.addWidget(self.back_button)
        self.confirm_button = QPushButton(self.said["confirm"])
        # The most dangerous button in the program is not allowed to look like the
        # safe one next to it, and the safe one is what the keyboard lands on.
        self.confirm_button.setObjectName("Danger")
        self.confirm_button.setStyleSheet(
            "QPushButton#Danger{background:#b3261e;color:#ffffff;border:1px solid #d4564c;"
            "border-radius:8px;padding:8px 16px;font-weight:600;}"
            "QPushButton#Danger:hover{background:#c9342b;}"
            "QPushButton#Danger:focus{border:2px solid #ffb4ab;}"
            # Closed until the disk name is typed, and it has to look closed: a
            # bright red button that does nothing reads as a broken screen.
            "QPushButton#Danger:disabled{background:#4a2320;color:rgba(255,255,255,95);"
            "border:1px solid #6b3a37;}")
        self.confirm_button.clicked.connect(self.confirm_write)
        # Closed until the typed name is the disk's name, letter for letter.
        self.confirm_button.setEnabled(False)
        row.addWidget(self.confirm_button)
        self.back_button.setDefault(True)
        self.back_button.setFocus()
        holder = QWidget()
        holder.setStyleSheet("background: transparent;")
        holder.setLayout(row)
        self.body_box.addWidget(holder)
        # Everything the owner has to read stays at the top: a screen with a hole
        # in the middle reads as one that failed to load.
        self.body_box.addStretch(1)
        # The bottom Write button has done its job; a second one next to the
        # confirmation would be two ways to say the same dangerous thing.
        self.write_button.setEnabled(False)
        return planned

    def _draw_result(self, result):
        """What happened, and where it stopped if it did."""
        self._clear_body()
        if not isinstance(result, dict):
            self.line.setText("")
            return
        if result.get("ok"):
            line = self.said["finished_ok"].format(len(result.get("ran") or []))
        else:
            failed = result.get("failed") or {}
            argv = " ".join(failed.get("argv") or []) or "?"
            line = self.said["stopped"].format(argv, failed.get("output") or failed.get("returncode"))
        shown = QLabel(line)
        shown.setObjectName("H2")
        shown.setWordWrap(True)
        self.body_box.addWidget(shown)
        for step in result.get("ran") or []:
            row = QLabel("{}  →  {}".format(" ".join(step.get("argv") or []),
                                            step.get("returncode")))
            row.setObjectName("Muted")
            row.setWordWrap(True)
            self.body_box.addWidget(row)
        # The screen says it once, in the body: a second copy on the status line
        # reads as two different failures.
        self.body_box.addStretch(1)
        self.line.setText("")
        self.write_button.setEnabled(False)
        return result

    def cancel(self):
        return self.on_cancel() if self.on_cancel else None


def build(flow, inventory=None, theme=None, language=None, on_choose_disk=None,
          on_choose_profile=None, on_write=None, on_cancel=None):
    """The installer window, on the program's own glass when a theme is given."""
    window = InstallWindow(flow, inventory=inventory, language=language or DEFAULT_LANGUAGE,
                           on_choose_disk=on_choose_disk,
                           on_choose_profile=on_choose_profile,
                           on_write=on_write, on_cancel=on_cancel)
    if theme is not None:
        import app_chrome
        window.setStyleSheet(theme.stylesheet() + app_chrome.glass_qss(theme) +
                             "#Primary:disabled{background:rgba(255,255,255,22);"
                             "color:rgba(216,226,244,110);}")
    return window
