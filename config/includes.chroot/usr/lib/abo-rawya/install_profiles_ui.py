"""Bilingual profile planning dialog; saves a preference, not an installation."""
import json
import sys
from pathlib import Path
from PyQt6.QtCore import Qt, QProcess
from PyQt6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,
                             QComboBox,QCheckBox,QPushButton,QPlainTextEdit)
from install_profiles import PROFILES,plan
from preferences import load,save

COPY={
    "en":("Installation modes","Choose optional modes to plan. Core security stays selected.",
          "Core system (required)","Language","%d modes selected · %d requested packages",
          "Package plan (not installed status)","Save choices","Cancel","Could not save choices",
          "External requirements (separate setup):"),
    "ar":("مودات التثبيت","اختر المودات الاختيارية للتخطيط. تبقى حماية النظام الأساسية مفعلة.",
          "النظام الأساسي (إجباري)","اللغة","المودات المختارة: %d · الحزم المطلوبة: %d",
          "خطة الحزم (ليست حالة التثبيت)","حفظ الاختيارات","إلغاء","تعذر حفظ الاختيارات",
          "متطلبات خارجية (تثبيت منفصل):"),
}
EXTERNAL_AR={
    "office":"Microsoft Office: ترخيص منفصل ونظام ويندوز ضيف.",
    "gaming":"Steam وProton: يلزم التحقق من التوفر والترخيص.",
    "android":"Waydroid: يلزم التحقق من المحرك وصورة أندرويد.",
    "windows":"Windows: وسائط تثبيت مرخصة يوفرها المستخدم.",
    "cybersecurity":"تدريب دفاعي مصرح به فقط؛ المعمل المعزول قيد التخطيط.",
}

class ProfileCheckBox(QCheckBox):
    """The entire visible profile tile is clickable, not only the indicator/text."""
    def hitButton(self, pos):
        return self.rect().contains(pos)


class InstallationModes(QDialog):
    def __init__(self,parent=None,*,reader=load,writer=save,review_command=None):
        super().__init__(parent)
        self.reader=reader;self.writer=writer
        self.review_command = review_command or (sys.executable, str(Path(__file__).with_name('package_inventory.py')))
        self.review_selection = None
        self.review_process = QProcess(self)
        self.review_process.finished.connect(self.finish_review)
        self.review_process.errorOccurred.connect(self.review_error)
        self.resize(700,580)
        outer=QVBoxLayout(self)
        row=QHBoxLayout();outer.addLayout(row)
        self.language_label=QLabel();row.addWidget(self.language_label)
        self.language=QComboBox();self.language.addItem("English","en");self.language.addItem("العربية","ar")
        row.addWidget(self.language);row.addStretch()
        self.intro=QLabel();self.intro.setWordWrap(True);outer.addWidget(self.intro)
        self.core=QCheckBox();self.core.setChecked(True);self.core.setEnabled(False);outer.addWidget(self.core)
        grid=QGridLayout();outer.addLayout(grid)
        self.choices={}
        current=reader()
        for i,key in enumerate(PROFILES):
            check=ProfileCheckBox();check.setChecked(key in current["installation_modes"])
            grid.addWidget(check,i//2,i%2);self.choices[key]=check
            check.toggled.connect(self.refresh)
        self.summary=QLabel();self.summary.setWordWrap(True);outer.addWidget(self.summary)
        self.preview_label=QLabel();outer.addWidget(self.preview_label)
        self.preview=QPlainTextEdit();self.preview.setReadOnly(True);outer.addWidget(self.preview,1)
        self.review_button=QPushButton();outer.addWidget(self.review_button)
        self.review_button.clicked.connect(self.start_review)
        self.review_result=QPlainTextEdit();self.review_result.setReadOnly(True)
        self.review_result.setMaximumHeight(160);self.review_result.hide();outer.addWidget(self.review_result)
        self.status=QLabel();self.status.setWordWrap(True);outer.addWidget(self.status)
        buttons=QHBoxLayout();outer.addLayout(buttons)
        self.save_button=QPushButton();self.cancel_button=QPushButton()
        buttons.addWidget(self.save_button);buttons.addWidget(self.cancel_button)
        self.save_button.clicked.connect(self.save_choices);self.cancel_button.clicked.connect(self.reject)
        self.language.currentIndexChanged.connect(self.refresh)
        self.language.setCurrentIndex(self.language.findData(current["installation_modes_language"]))
        self.refresh()

    def selected(self):
        return tuple(key for key,check in self.choices.items() if check.isChecked())

    def refresh(self,*_):
        lang=self.language.currentData()
        labels=COPY[lang]
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if lang=="ar" else Qt.LayoutDirection.LeftToRight)
        self.setWindowTitle(labels[0]);self.intro.setText(labels[1]);self.core.setText(labels[2])
        self.language_label.setText(labels[3]);self.preview_label.setText(labels[5])
        self.save_button.setText(labels[6]);self.cancel_button.setText(labels[7])
        for key,check in self.choices.items():
            profile=PROFILES[key];check.setText(profile.title_ar if lang=="ar" else profile.title)
            check.setToolTip(", ".join(profile.packages))
        result=plan(self.selected())
        self.summary.setText(labels[4]%(len(result["profiles"]),len(result["requested"])))
        lines=list(result["requested"])
        if result["external_requirements"]:
            lines.extend(("",labels[9]))
            lines.extend(EXTERNAL_AR[key] for key in result["profiles"] if key in EXTERNAL_AR) if lang=="ar" else lines.extend(result["external_requirements"])
        self.preview.setPlainText("\n".join(lines))
        self.preview.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.status.clear()
        self.review_button.setText("Check installed packages / simulate APT" if lang=="en" else "فحص الحزم المثبتة / محاكاة APT")
        self.review_result.hide()
        self.review_result.clear()

    def start_review(self):
        if self.review_process.state()!=QProcess.ProcessState.NotRunning:
            return
        self.review_selection=self.selected()
        self.review_button.setEnabled(False)
        self.review_result.setPlainText("Reading local status; no software will be installed." if self.language.currentData()=="en" else "جارٍ قراءة الحالة المحلية؛ لن يتم تثبيت برامج.")
        self.review_result.show()
        program,*args=self.review_command
        self.review_process.start(program,[*args,*self.review_selection])

    def review_error(self,error):
        if error==QProcess.ProcessError.FailedToStart:
            self.review_button.setEnabled(True)
            if self.selected()==self.review_selection:
                self.review_result.setPlainText("Package review unavailable." if self.language.currentData()=="en" else "فحص الحزم غير متاح.")
                self.review_result.show()

    def finish_review(self,exit_code,exit_status):
        self.review_button.setEnabled(True)
        raw=bytes(self.review_process.readAllStandardOutput())
        self.review_process.readAllStandardError()
        if self.selected()!=self.review_selection:
            return
        ar=self.language.currentData()=="ar"
        try:
            if exit_code!=0 or exit_status!=QProcess.ExitStatus.NormalExit:
                raise ValueError("Local status not available")
            data=json.loads(raw)
            if tuple(data["profiles"])!=self.review_selection:
                raise ValueError("Selection changed")
            simulation=data["simulation"]
            headings=("مثبتة فعليًا","غير مثبتة بالكامل","نتيجة المحاكاة") if ar else ("Actually installed","Not fully installed","Simulation outcome")
            outcomes={"no-missing":("No missing packages","لا توجد حزم مفقودة"),
                      "simulated":("Simulation completed; nothing installed","اكتملت المحاكاة؛ لم يتم تثبيت شيء"),
                      "blocked":("Blocked; nothing installed","تم الإيقاف؛ لم يتم تثبيت شيء")}
            outcome=outcomes[simulation["status"]][int(ar)]
            lines=[headings[0]+": "+", ".join(data["already_installed"]),
                   headings[1]+": "+", ".join(data["missing"]),
                   headings[2]+": "+outcome]
            lines.extend(simulation["changes"])
            if simulation["detail"]:
                lines.append(simulation["detail"])
            self.review_result.setPlainText("\n".join(lines))
        except (ValueError, KeyError, TypeError):
            self.review_result.setPlainText("Package review unavailable; installed status unknown." if not ar else "فحص الحزم غير متاح؛ حالة التثبيت غير معروفة.")
        self.review_result.show()

    def done(self,result):
        if self.review_process.state()!=QProcess.ProcessState.NotRunning:
            self.review_selection=None
            self.review_process.kill()
            self.review_process.waitForFinished(1000)
        super().done(result)

    def save_choices(self):
        try:
            prefs=self.reader()
            prefs.update(installation_modes=list(self.selected()),installation_modes_language=self.language.currentData())
            self.writer(prefs)
        except (OSError,ValueError):
            self.status.setText(COPY[self.language.currentData()][8]);return False
        self.accept();return True
