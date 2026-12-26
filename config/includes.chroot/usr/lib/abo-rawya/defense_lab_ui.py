"""Bilingual defensive education and file integrity dialog, without attack automation."""
import a11y
import json
import sys
from pathlib import Path
from PyQt6.QtCore import Qt, QProcess, QTimer
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                            QComboBox, QTableWidget, QTableWidgetItem, QHeaderView,
                            QAbstractItemView, QGroupBox, QLineEdit, QCheckBox, QFileDialog,
                            QScrollArea, QFrame, QWidget)
from defense_lab import LAB_PACKAGES, validate_expected, LabError
from preferences import load,save
from localization import dialog_language

TOOLS = {
    "aide": ("File-integrity monitoring", "مراقبة سلامة الملفات"),
    "clamav": ("Malware scanning", "فحص البرمجيات الضارة"),
    "clamav-freshclam": ("Malware definition updates", "تحديث تعريفات البرمجيات الضارة"),
    "gnupg": ("Signature verification and encryption", "التحقق من التوقيع والتشفير"),
    "lynis": ("Local system security audit", "تدقيق أمان النظام المحلي"),
    "openssl": ("Cryptography and certificate inspection", "التشفير وفحص الشهادات"),
}
COPY = {
    "en": {
        "title":"Cybersecurity Lab — Defensive tools", "language":"Language",
        "intro":"Authorized defensive practice only. Tools are not launched or installed here. No isolated VM has been created.",
        "selected":"Cybersecurity profile requested in saved choices (not proof of installation).",
        "unselected":"Cybersecurity profile not requested in saved choices.",
        "inventory":"Read-only tool inventory", "package":"Package", "purpose":"Purpose", "status":"Installed status",
        "unknown":"Unknown", "installed":"Installed", "not-installed":"Not fully installed",
        "refresh":"Check installed tools", "integrity":"Local file integrity · SHA-256",
        "hint":"Choose an authorized regular file (up to 64 MiB). Compare against a trusted digest when available. A match does not prove a file is safe.",
        "choose":"Choose file…", "none":"No file selected", "expected":"Expected SHA-256 (optional)",
        "consent":"I own this file or have permission to inspect it.", "check":"Check file integrity", "actual":"Calculated SHA-256",
        "computed":"Digest computed; no expected value supplied.", "match":"Matches the supplied digest.",
        "mismatch":"Does not match the supplied digest.", "busy":"Checking…", "close":"Close",
        "unavailable":"Review unavailable; no result confirmed.", "invalid-digest":"Enter exactly 64 hexadecimal characters or leave blank.",
        "not-regular":"Select a regular file, not a symbolic link or special file.",
        "too-large":"File exceeds the 64 MiB limit.", "changed":"File changed during the read; result rejected.",
        "unreadable":"Cannot read the selected file.", "invalid-path":"Select an absolute local file path.",
        "invalid-operation":"Unsupported operation.", "bytes":"Bytes read",
        "planned":"Network analysis and isolated practice environments are planned separately; no network scans, packet capture or web tests run here."
    },
    "ar": {
        "title":"معمل الأمن السيبراني — أدوات دفاعية", "language":"اللغة",
        "intro":"للتدريب الدفاعي المصرّح بيه بس. الأدوات مش بتتشغّل ولا بتتثبّت هنا، ومفيش آلة افتراضية معزولة اتعملت.",
        "selected":"ملف الأمن السيبراني مختار في الإعدادات (ده مش دليل إنه متثبّت).",
        "unselected":"مفيش ملف مختار تعريف الأمن السيبراني في الإعدادات.",
        "inventory":"حالة الأدوات (قراءة بس)", "package":"الحزمة", "purpose":"الغرض", "status":"متثبّت ولا لأ",
        "unknown":"مش معروف", "installed":"متثبّتة", "not-installed":"مش متثبّتة بالكامل",
        "refresh":"فحص الأدوات المتثبّتة", "integrity":"سلامة الملف المحلي · SHA-256",
        "hint":"اختار ملف عادي مسموح بيه (لحد ٦٤ ميبيبايت). قارن ببصمة موثوقة لو موجودة. التطابق مش دليل إن الملف آمن.",
        "choose":"اختيار ملف…", "none":"مفيش ملف مختار", "expected":"بصمة SHA-256 المتوقعة (اختياري)",
        "consent":"الملف بتاعي أو معايا إذن أفحصه.", "check":"افحص سلامة الملف", "actual":"بصمة SHA-256 المحسوبة",
        "computed":"البصمة اتحسبت، ومفيش قيمة متوقعة اتكتبت.", "match":"مطابق للبصمة اللي كتبتها.",
        "mismatch":"مش مطابق للبصمة اللي كتبتها.", "busy":"بيفحص…", "close":"اقفل",
        "unavailable":"الفحص مش متاح، ومفيش نتيجة مؤكدة.", "invalid-digest":"اكتب ٦٤ رمز سداسي عشري أو سيب الخانة فاضية.",
        "not-regular":"اختار ملف عادي مش رابط رمزي ولا ملف خاص.",
        "too-large":"الملف أكبر من حد ٦٤ ميبيبايت.", "changed":"الملف اتغيّر أثناء القراءة، فالنتيجة اترفضت.",
        "unreadable":"مش قادر أقرأ الملف المختار.", "invalid-path":"اختار مسار ملف محلي كامل.",
        "invalid-operation":"عملية مش مدعومة.", "bytes":"البايتات المقروءة",
        "planned":"تحليل الشبكات وبيئات التدريب المعزولة مخطط لوحده؛ مفيش هنا فحص شبكات ولا التقاط حزم ولا اختبارات ويب."
    },
}


class DefensiveLab(QDialog):
    def __init__(self, parent=None, *, reader=load):
        super().__init__(parent)
        self.resize(760, 700)
        prefs = reader()
        self.profile_requested = "cybersecurity" in prefs["installation_modes"]
        self.inventory = dict.fromkeys(LAB_PACKAGES, "unknown")
        self.path = None
        self.pending = None
        self.result = None
        self.error = None
        self.inventory_error = False
        self.process = QProcess(self)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.timed_out)

        dialog_layout = QVBoxLayout(self)
        outer = dialog_layout
        lang_row = QHBoxLayout()
        self.language_label = QLabel()
        self.language = QComboBox()
        self.language.addItem("English", "en")
        self.language.addItem("العربية", "ar")
        lang_row.addWidget(self.language_label)
        lang_row.addWidget(self.language)
        lang_row.addStretch()
        outer.addLayout(lang_row)
        # Everything below the language row scrolls, so the dialog still fits a
        # small screen instead of forcing a height the display does not have.
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        self.scroll.setWidget(body)
        dialog_layout.addWidget(self.scroll, 1)
        outer = body_layout
        self.intro = self.wrapped()
        self.profile = self.wrapped()
        outer.addWidget(self.intro)
        outer.addWidget(self.profile)

        self.inventory_group = QGroupBox()
        inventory_layout = QVBoxLayout(self.inventory_group)
        self.table = QTableWidget(len(LAB_PACKAGES), 3)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.setMinimumHeight(205)
        inventory_layout.addWidget(self.table)
        self.inventory_button = QPushButton()
        self.inventory_button.clicked.connect(self.check_inventory)
        inventory_layout.addWidget(self.inventory_button)
        self.inventory_status = self.wrapped()
        inventory_layout.addWidget(self.inventory_status)
        outer.addWidget(self.inventory_group)

        self.file_group = QGroupBox()
        file_layout = QVBoxLayout(self.file_group)
        self.hint = self.wrapped()
        file_layout.addWidget(self.hint)
        file_row = QHBoxLayout()
        self.choose_button = QPushButton()
        self.choose_button.clicked.connect(self.choose_file)
        self.path_field = QLineEdit()
        self.path_field.setReadOnly(True)
        self.path_field.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        file_row.addWidget(self.choose_button)
        file_row.addWidget(self.path_field, 1)
        file_layout.addLayout(file_row)
        self.expected_label = QLabel()
        self.expected = QLineEdit()
        self.expected.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.expected.textChanged.connect(self.clear_result)
        file_layout.addWidget(self.expected_label)
        file_layout.addWidget(self.expected)
        self.consent = QCheckBox()
        self.consent.toggled.connect(self.render)
        file_layout.addWidget(self.consent)
        self.check_button = QPushButton()
        self.check_button.clicked.connect(self.check_file)
        file_layout.addWidget(self.check_button)
        self.digest = QLineEdit()
        self.digest.setReadOnly(True)
        self.digest.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        file_layout.addWidget(self.digest)
        self.result_label = self.wrapped()
        file_layout.addWidget(self.result_label)
        outer.addWidget(self.file_group)
        self.planned = self.wrapped()
        outer.addWidget(self.planned)
        self.close_button = QPushButton()
        self.close_button.clicked.connect(self.reject)
        dialog_layout.addWidget(self.close_button)
        self.language.currentIndexChanged.connect(self.render)
        self.language.blockSignals(True)
        self.language.setCurrentIndex(self.language.findData(dialog_language(prefs.get("installation_modes_language"))))
        self.language.blockSignals(False)
        self.language.currentIndexChanged.connect(self.remember_language)
        self.render()
        a11y.label_controls(self)

    @staticmethod
    def wrapped():
        label = QLabel()
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.PlainText)
        return label

    def render(self, *_):
        ar = self.language.currentData() == "ar"
        c = COPY["ar" if ar else "en"]
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if ar else Qt.LayoutDirection.LeftToRight)
        self.setWindowTitle(c["title"])
        self.language_label.setText(c["language"])
        self.language.setAccessibleName(c["language"])
        self.intro.setText(c["intro"])
        self.profile.setText(c["selected" if self.profile_requested else "unselected"])
        self.inventory_group.setTitle(c["inventory"])
        self.table.setHorizontalHeaderLabels([c["package"], c["purpose"], c["status"]])
        for row, name in enumerate(LAB_PACKAGES):
            for col, value in enumerate((name, TOOLS[name][int(ar)], c[self.inventory[name]])):
                self.table.setItem(row, col, QTableWidgetItem(value))
        self.inventory_button.setText(c["refresh"])
        self.inventory_status.setText(c["busy"] if self.pending == "inventory" else (c["unavailable"] if self.inventory_error else ""))
        self.file_group.setTitle(c["integrity"])
        self.hint.setText(c["hint"])
        self.choose_button.setText(c["choose"])
        self.path_field.setPlaceholderText(c["none"])
        self.path_field.setAccessibleName(c["choose"])
        self.expected_label.setText(c["expected"])
        self.expected.setAccessibleName(c["expected"])
        self.consent.setText(c["consent"])
        self.check_button.setText(c["check"])
        self.digest.setPlaceholderText(c["actual"])
        self.digest.setAccessibleName(c["actual"])
        self.digest.setText(self.result["digest"] if self.result else "")
        if self.pending == "integrity":
            status = c["busy"]
        elif self.error:
            status = c.get(self.error, c["unavailable"])
        elif self.result:
            status = c[self.result["outcome"]] + " " + c["bytes"] + ": " + str(self.result["bytes"])
        else:
            status = ""
        self.result_label.setText(status)
        self.planned.setText(c["planned"])
        self.close_button.setText(c["close"])
        busy = self.pending is not None or self.process.state() != QProcess.ProcessState.NotRunning
        self.inventory_button.setEnabled(not busy)
        self.choose_button.setEnabled(not busy)
        self.expected.setEnabled(not busy)
        self.consent.setEnabled(not busy)
        self.check_button.setEnabled(not busy and self.path is not None and self.consent.isChecked())

    def clear_result(self, *_):
        self.result = None
        self.error = None
        self.render()

    def choose_file(self):
        c = COPY[self.language.currentData()]
        path, _ = QFileDialog.getOpenFileName(self, c["choose"])
        if path:
            self.path = path
            self.path_field.setText(path)
            self.consent.setChecked(False)
            self.clear_result()

    def remember_language(self,*_):
        """An explicit pick wins over the interface language from now on."""
        prefs=load();prefs["installation_modes_language"]=self.language.currentData()
        prefs["installation_modes_language_set"]=True
        try:save(prefs)
        except OSError:return False
        return True
    def check_inventory(self):
        if self.pending is not None or self.process.state() != QProcess.ProcessState.NotRunning:
            return
        self.inventory = dict.fromkeys(LAB_PACKAGES, "unknown")
        self.inventory_error = False
        self.start("inventory", [])

    def check_file(self):
        if self.pending is not None or self.process.state() != QProcess.ProcessState.NotRunning or not self.path or not self.consent.isChecked():
            return
        self.result = None
        self.error = None
        try:
            expected = validate_expected(self.expected.text())
        except LabError as exc:
            self.error = str(exc)
            self.render()
            return
        self.start("integrity", [self.path, expected])

    def start(self, kind, args):
        self.pending = kind
        self.render()
        self.timer.start(20000)
        self.process.start(sys.executable, [str(Path(__file__).with_name("defense_lab.py")), kind, *args])

    def fail(self, error):
        kind = self.pending
        self.pending = None
        self.timer.stop()
        if kind == "inventory":
            self.inventory = dict.fromkeys(LAB_PACKAGES, "unknown")
            self.inventory_error = True
        elif kind == "integrity":
            self.result = None
            self.error = error
        self.render()

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.fail("unavailable")

    def timed_out(self):
        self.fail("unavailable")
        self.process.kill()

    def finished(self, code, status):
        raw = bytes(self.process.readAllStandardOutput())
        self.process.readAllStandardError()
        if self.pending is None:
            self.render()
            return
        kind = self.pending
        self.timer.stop()
        try:
            data = json.loads(raw)
            if code != 0 or status != QProcess.ExitStatus.NormalExit:
                self.fail(data.get("error", "unavailable"))
                return
            if kind == "inventory":
                inventory = data["inventory"]
                if set(inventory) != set(LAB_PACKAGES) or any(v not in ("unknown", "installed", "not-installed") for v in inventory.values()):
                    raise ValueError("invalid inventory")
                self.inventory = inventory
                self.inventory_error = all(v == "unknown" for v in inventory.values())
            else:
                if not validate_expected(data["digest"]) or data["outcome"] not in ("computed", "match", "mismatch") or type(data["bytes"]) is not int or data["bytes"] < 0:
                    raise ValueError("invalid integrity result")
                self.result = data
                self.error = None
        except (ValueError, KeyError, TypeError, AttributeError):
            self.fail("unavailable")
            return
        self.pending = None
        self.render()

    def done(self, code):
        self.pending = None
        self.timer.stop()
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()
            self.process.waitForFinished(1000)
        super().done(code)
