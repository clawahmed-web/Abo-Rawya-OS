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
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget)

import install_profiles
import install_review_ui
import window_title

DEFAULT_LANGUAGE = "en"
WORDS = {
    "en": {"title": "Install", "done": "done", "open": "now", "later": "next",
           "protected": "protected - the system or a mounted disk",
           "choose": "Choose", "chosen": "Chosen", "profiles": "Profiles",
           "no_disks": "The inventory found no disks.",
           "write": "Write", "cancel": "Cancel"},
    "ar": {"title": "التثبيت", "done": "خلصت", "open": "دلوقتي", "later": "بعدها",
           "protected": "محمي — عليه النظام أو قرص مركّب",
           "choose": "اختار", "chosen": "مختار", "profiles": "الملفات الشخصية",
           "no_disks": "الجرد مالقاش أقراص.", "write": "اكتب", "cancel": "إلغاء"},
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
        if not self.flow.get("finished"):
            return None
        return self.on_write() if self.on_write else None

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
