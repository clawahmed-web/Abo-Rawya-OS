"""The last screen before a disk is written: the review, drawn as it was answered.

The verdict is not made here. `install_review` asks the three owners and hands the
answer over; this file draws that answer and holds one rule of its own: the write
button is a button only when the review says the write may happen. Nothing on this
screen computes a second opinion, and nothing here writes anything.
"""
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget)

import activity_log
import install_review

DEFAULT_LANGUAGE = "en"
ACTIONS = {"partition": {"ar": "تقسيم", "en": "partition"},
           "format": {"ar": "تهيئة", "en": "format"},
           "wipe": {"ar": "مسح", "en": "wipe"},
           "resize": {"ar": "تغيير حجم", "en": "resize"},
           "mount_rw": {"ar": "تحميل للكتابة", "en": "mount read-write"}}

WORDS = {
    "ar": {
        "title": "المراجعة قبل الكتابة",
        "disk": "القرص: {} — العملية: {}",
        "profile": "الملف الشخصي: {} — {} حزمة",
        "preflight": "التجهيز",
        "readiness": "الملف الشخصي والحقائق",
        "guard": "حارس القرص",
        "refused": "مفيش كتابة: {} قالوا لأ.",
        "ready": "التلاتة قالوا آه. الكتابة لسه محتاجة كلمتك.",
        "note": "الشاشة دي مابتكتبش حاجة. الكتابة خطوة بعد كده، ومحتاجة كل الأطراف تقول آه.",
        "write": "اكتب",
        "cancel": "إلغاء",
        "details": "تفاصيل",
        "hide_details": "إخفاء التفاصيل",
    },
    "en": {
        "title": "Review before writing",
        "disk": "Disk: {} — action: {}",
        "profile": "Profile: {} — {} package(s)",
        "preflight": "Preflight",
        "readiness": "Profile and facts",
        "guard": "Disk guard",
        "refused": "No write: {} said no.",
        "ready": "All three agreed. The write still needs your word.",
        "note": "This screen writes nothing. The write is the step after it, and it needs every owner to agree.",
        "write": "Write",
        "cancel": "Cancel",
        "details": "Details",
        "hide_details": "Hide the details",
    },
}


def words(language):
    return WORDS.get(language or DEFAULT_LANGUAGE, WORDS[DEFAULT_LANGUAGE])


def action_name(action, language="en"):
    """The action in the owner's words, and the raw name when it is not known."""
    named = ACTIONS.get(action)
    if named is None:
        return str(action)
    return named.get(language or DEFAULT_LANGUAGE, named[DEFAULT_LANGUAGE])


class InstallReviewScreen(QWidget):
    """The review as a screen: the disk, the three owners, and the way on."""

    def __init__(self, review, language=DEFAULT_LANGUAGE, on_write=None,
                 on_cancel=None, parent=None):
        super().__init__(parent)
        if not isinstance(review, dict):
            raise ValueError("the screen needs the review the data module built")
        self.setObjectName("InstallReview")
        self.review = review
        self.language = language if language in WORDS else DEFAULT_LANGUAGE
        self.said = words(self.language)
        self.on_write = on_write
        self.on_cancel = on_cancel
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(22, 18, 22, 22)
        self.box.setSpacing(8)
        self.title = QLabel(self.said["title"])
        self.title.setObjectName("H1")
        self.box.addWidget(self.title)
        self.disk = QLabel("")
        self.disk.setObjectName("Value")
        self.box.addWidget(self.disk)
        self.profile = QLabel("")
        self.profile.setObjectName("Muted")
        self.box.addWidget(self.profile)
        # Each owner keeps its own sentence: the screen never rewords an answer it
        # did not give, so what the owner said is what the owner sees. They sit
        # behind one button, because what the owners checked is a working detail
        # and the owner standing here needs the verdict, not the audit trail.
        self.details_button = QPushButton(self.said["details"])
        self.details_button.setObjectName("Ghost")
        self.details_button.clicked.connect(self.toggle_details)
        self.box.addWidget(self.details_button)
        self.details = QWidget()
        self.details.setStyleSheet("background: transparent;")
        details_box = QVBoxLayout(self.details)
        details_box.setContentsMargins(0, 0, 0, 0)
        details_box.setSpacing(6)
        self.owners = {}
        for key in ("preflight", "readiness", "guard"):
            heading = QLabel(self.said[key])
            heading.setObjectName("H2")
            details_box.addWidget(heading)
            line = QLabel("")
            line.setObjectName("Value")
            line.setWordWrap(True)
            details_box.addWidget(line)
            self.owners[key] = line
        self.details_shown = False
        self.details.setVisible(False)
        self.box.addWidget(self.details)
        self.verdict = QLabel("")
        self.verdict.setObjectName("Value")
        self.verdict.setWordWrap(True)
        self.box.addWidget(self.verdict)
        self.note = QLabel(self.said["note"])
        self.note.setObjectName("Muted")
        self.note.setWordWrap(True)
        self.box.addWidget(self.note)
        row = QHBoxLayout()
        row.addStretch(1)
        self.cancel_button = QPushButton(self.said["cancel"])
        self.cancel_button.setObjectName("Ghost")
        self.cancel_button.clicked.connect(self.cancel)
        row.addWidget(self.cancel_button)
        self.write_button = QPushButton(self.said["write"])
        self.write_button.setObjectName("Primary")
        self.write_button.clicked.connect(self.write)
        row.addWidget(self.write_button)
        self.box.addLayout(row)
        self.refresh()

    def toggle_details(self):
        """Show or hide what the owners checked. Nothing on this screen depends on it."""
        # Its own flag, not isVisible(): a screen that has not been shown yet
        # reports every child as invisible, which made the button one-way.
        showing = not self.details_shown
        self.details_shown = showing
        self.details.setVisible(showing)
        self.details_button.setText(self.said["hide_details"] if showing
                                    else self.said["details"])
        return showing

    def refresh(self):
        review = self.review
        # A device path is Latin inside an Arabic line: isolated, or the line
        # reorders it and the owner reads a path that is not the one on the disk.
        self.disk.setText(self.said["disk"].format(
            activity_log.isolate(review.get("device") or "?"),
            action_name(review.get("action"), self.language)))
        self.profile.setText(self.said["profile"].format(
            activity_log.isolate(review.get("profile_name") or "?"),
            activity_log.isolate(review.get("package_count", 0))))
        for key, label in self.owners.items():
            label.setText((review.get(key) or {}).get("line") or "")
        refused = review.get("refused_by") or []
        if review.get("may_write"):
            self.verdict.setText(review.get("line") or self.said["ready"])
        else:
            names = {"preflight": self.said["preflight"],
                     "readiness": self.said["readiness"],
                     "guard": self.said["guard"]}
            who = install_review.join_arabic(
                [names.get(name, name) for name in refused]) or "—"
            self.verdict.setText(review.get("line") or self.said["refused"].format(who))
        # The button follows the review, not the other way round.
        self.write_button.setEnabled(bool(review.get("may_write")))
        return review

    def write(self):
        if not self.review.get("may_write"):
            return None
        return self.on_write() if self.on_write else None

    def cancel(self):
        return self.on_cancel() if self.on_cancel else None


def build(review, theme=None, language=None, on_write=None, on_cancel=None):
    """The review screen, on the program's own glass when a theme is given."""
    screen = InstallReviewScreen(review, language=language or DEFAULT_LANGUAGE,
                                 on_write=on_write, on_cancel=on_cancel)
    if theme is not None:
        import app_chrome
        # A write button that is off has to look off: the theme's primary button keeps
        # its fill when disabled, and a bright button that does nothing invites a click
        # on the one screen where a click would be a disk write.
        screen.setStyleSheet(theme.stylesheet() + app_chrome.glass_qss(theme) +
                             "#Primary:disabled{background:rgba(255,255,255,22);"
                             "color:rgba(216,226,244,110);}")
    return screen
