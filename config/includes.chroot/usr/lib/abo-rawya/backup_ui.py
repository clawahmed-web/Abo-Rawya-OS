"""The backups page drawn: where the file is, how big it is, and whether it still holds.

The words, the numbers and the verdict belong to `backup_view`; this file paints
them and gives the page the one button that writes a backup. The button says what
it did afterwards, including when it failed - a page that stays quiet after a
failed write would be the worst kind of confident.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton,
                             QScrollArea, QVBoxLayout, QWidget)

import backup_view
import restore_view


class Row(QWidget):
    """One line of the backup's description: a name on the leading edge, its value after."""

    def __init__(self, row, parent=None):
        super().__init__(parent)
        self.setObjectName("SettingsRow")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        box = QHBoxLayout(self)
        box.setContentsMargins(12, 8, 12, 8)
        box.setSpacing(10)
        self.label = QLabel(row.get("label") or "")
        self.label.setObjectName("Value")
        box.addWidget(self.label, 0)
        box.addStretch(1)
        self.value = QLabel(row.get("value") or "")
        self.value.setObjectName("H2")
        box.addWidget(self.value, 0)


class BackupPage(QWidget):
    """The page: title, the last backup, its verdict, and the button that makes one."""

    def __init__(self, screen, on_backup=None, language=None, parent=None):
        super().__init__(parent)
        self.setObjectName("BackupPage")
        if language is None:
            try:
                import localization
                language = localization.load_language()
            except Exception:
                language = backup_view.DEFAULT_LANGUAGE
        self.language = backup_view.language_of(language)
        self.said = backup_view.words(self.language)
        self.on_backup = on_backup
        box = QVBoxLayout(self)
        box.setContentsMargins(22, 18, 22, 22)
        box.setSpacing(10)
        self.title = QLabel(screen["title"])
        self.title.setObjectName("H1")
        box.addWidget(self.title)
        self.where = QLabel(screen["where"])
        self.where.setObjectName("Muted")
        self.where.setWordWrap(True)
        box.addWidget(self.where)
        self.empty = QLabel(screen["empty"])
        self.empty.setObjectName("Muted")
        self.empty.setWordWrap(True)
        box.addWidget(self.empty)
        self.rows = []
        self.rows_box = QVBoxLayout()
        self.rows_box.setSpacing(4)
        box.addLayout(self.rows_box)
        self.verdict = QLabel(screen.get("verdict", ""))
        self.verdict.setObjectName("Value")
        self.verdict.setWordWrap(True)
        box.addWidget(self.verdict)
        self.status = QLabel("")
        self.status.setObjectName("Muted")
        self.status.setWordWrap(True)
        box.addWidget(self.status)
        self.button = QPushButton(self.said["make"])
        self.button.setObjectName("Primary")
        self.button.setMaximumWidth(240)
        self.button.clicked.connect(self.make_backup)
        # A full-width button looks like a banner; it sits on the leading side.
        box.addWidget(self.button, 0, Qt.AlignmentFlag.AlignRight if self.language == "ar"
                      else Qt.AlignmentFlag.AlignLeft)
        self.source = QLabel(screen["source"])
        self.source.setObjectName("Muted")
        box.addWidget(self.source)
        # The restore section lives on the same page: a backup nobody can go back
        # to is half a feature.
        # A line between the two blocks: the backup above and the way back below are
        # two answers, and the page must not read as one heading and a stray list.
        self.restore_rule = QFrame(self)
        self.restore_rule.setObjectName("Rule")
        self.restore_rule.setFixedHeight(1)
        self.restore_rule.setStyleSheet("background: rgba(255,255,255,26);")
        box.addSpacing(10)
        box.addWidget(self.restore_rule)
        box.addSpacing(10)
        self.restore_title = QLabel("")
        # Smaller than the page's own title: a section heading that matches it makes
        # the reader think the page started again.
        self.restore_title.setStyleSheet(
            "color: rgba(255,255,255,226); font-size: 14px; font-weight: 600;")
        box.addWidget(self.restore_title)
        self.restore_source = QLabel("")
        self.restore_source.setObjectName("Muted")
        box.addWidget(self.restore_source)
        self.restore_summary = QLabel("")
        self.restore_summary.setObjectName("Muted")
        self.restore_summary.setWordWrap(True)
        box.addWidget(self.restore_summary)
        self.restore_scroll = QScrollArea(self)
        self.restore_scroll.setWidgetResizable(True)
        self.restore_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.restore_scroll.setMaximumHeight(150)
        self.restore_scroll.setStyleSheet("background: transparent;")
        self.restore_list = QWidget()
        self.restore_list.setStyleSheet("background: transparent;")
        self.restore_box = QVBoxLayout(self.restore_list)
        self.restore_box.setContentsMargins(0, 0, 0, 0)
        self.restore_box.setSpacing(2)
        self.restore_scroll.setWidget(self.restore_list)
        box.addWidget(self.restore_scroll)
        self.restore_rows = []
        # The box and its sentence are two widgets on purpose: a QCheckBox keeps its
        # indicator on the far side of the words it carries, which in Arabic leaves
        # a lone square at the edge of the page. The box goes first so it lands on
        # the side the language starts from (right in Arabic), and the sentence keeps
        # to one line: a consent cut in half is a consent nobody reads.
        self.restore_button = QPushButton("")
        self.restore_button.setObjectName("Ghost")
        self.restore_button.setMaximumWidth(200)
        self.consent = QCheckBox("")
        # The default indicator is a speck at the edge of a wide panel, which reads
        # as a bullet rather than something to tick.
        self.consent.setStyleSheet(
            "QCheckBox::indicator{width:18px;height:18px;border-radius:5px;"
            "border:1px solid rgba(255,255,255,96);background:rgba(255,255,255,18);}"
            "QCheckBox::indicator:checked{background:#5147ab;border-color:#5147ab;}")
        self.consent_text = QLabel("")
        self.consent_text.setObjectName("Value")
        self.consent_text.setWordWrap(False)
        consent_row = QHBoxLayout()
        consent_row.setSpacing(10)
        consent_row.setContentsMargins(4, 4, 4, 4)
        consent_row.addWidget(self.consent, 0)
        consent_row.addWidget(self.consent_text, 0)
        # The button that the box unlocks sits right after it, on the same line: in
        # Arabic the reader goes right to left, and a button at the far other corner
        # is a button they never connect to the box.
        consent_row.addWidget(self.restore_button, 0)
        consent_row.addStretch(1)
        box.addLayout(consent_row)
        self.consent_note = QLabel("")
        self.consent_note.setObjectName("Muted")
        self.consent_note.setWordWrap(True)
        box.addWidget(self.consent_note)
        self.restore_button.setEnabled(False)
        self.restore_button.clicked.connect(self.run_restore)
        self.restore_note = QLabel("")
        self.restore_note.setObjectName("Muted")
        self.restore_note.setWordWrap(True)
        box.addWidget(self.restore_note)
        self.restore_line = QLabel("")
        self.restore_line.setObjectName("Muted")
        self.restore_line.setWordWrap(True)
        box.addWidget(self.restore_line)
        box.addStretch(1)
        self.restore = None
        self.on_restore = None
        self.consent.stateChanged.connect(
            lambda: self.restore_button.setEnabled(bool(self.consent.isChecked())
                                                   and bool(self.restore and self.restore["can_run"])))
        self.update_screen(screen)

    def _clear(self):
        for widget in self.rows:
            widget.setParent(None)
            widget.deleteLater()
        self.rows = []

    def update_screen(self, screen):
        """Draw a newer state: the rows are rebuilt, the words that do not change stay."""
        self._clear()
        for row in screen["rows"]:
            widget = Row(row, self)
            self.rows_box.addWidget(widget)
            self.rows.append(widget)
        self.empty.setText(screen["empty"])
        self.empty.setVisible(bool(screen["empty"]))
        verdict = screen.get("verdict", "")
        self.verdict.setText(verdict)
        self.verdict.setVisible(bool(verdict))
        # A backup that no longer matches its record is not a quiet note.
        self.verdict.setObjectName("Value" if screen["state"] == "ok" else "Error")
        self.where.setText(screen["where"])
        self.screen = screen
        return screen

    def update_restore(self, restore):
        """Draw the restore plan: what it would do, and the box that unlocks it."""
        self.restore = restore
        for widget in self.restore_rows:
            widget.setParent(None)
            widget.deleteLater()
        self.restore_rows = []
        if restore is None:
            return
        self.restore_title.setText(restore["title"])
        self.restore_source.setText(restore.get("source", ""))
        self.restore_note.setText(restore.get("stash_note", ""))
        self.restore_summary.setText(restore["empty"] or restore["summary"])
        self.consent_text.setText(restore["consent"])
        self.consent_note.setText(restore["consent_note"])
        self.restore_button.setText(restore["run"])
        for row in restore["rows"]:
            label = QLabel("{}  {}".format(row["action"], row["path"]))
            label.setObjectName("Muted")
            self.restore_box.addWidget(label)
            self.restore_rows.append(label)
        self.consent.setChecked(False)
        self.restore_button.setEnabled(False)
        return restore

    def run_restore(self):
        """Ask the owner of the writing to run it, and only with the box ticked."""
        if self.on_restore is None or self.restore is None:
            return None
        if not self.consent.isChecked():
            self.restore_line.setText(restore_view.words(self.language)["blocked"])
            return None
        try:
            result = self.on_restore(self.restore["plan"], True)
        except PermissionError as refused:
            self.restore_line.setText(str(refused))
            return None
        except Exception as error:  # a restore that fails must not take the page with it
            self.restore_line.setText(str(error))
            return None
        self.restore_line.setText(result.get("line", ""))
        return result

    def make_backup(self):
        """Ask the owner of the writing to make one, then say what really happened."""
        if self.on_backup is None:
            return None
        try:
            made = self.on_backup()
        except Exception as error:  # the page must not die on a full disk
            self.status.setText(self.said["failed"].format(error))
            return None
        if made is None:
            self.status.setText(self.said["failed"].format(""))
            return None
        shown = backup_view._value(made["path"], self.language)
        self.status.setText("{} · {} · {} {}".format(
            shown, self.said["size_value"].format(made["bytes"]),
            self.said["digest"],
            backup_view._value(made["sha256"][:32] + "…", self.language)))
        return made


def build(screen, on_backup=None, theme=None, language=None):
    if not isinstance(screen, dict) or "rows" not in screen:
        raise ValueError("a backup screen is needed")
    page = BackupPage(screen, on_backup=on_backup, language=language)
    if theme is not None:
        import app_chrome
        page.setStyleSheet(app_chrome.glass_qss(theme))
    return page
