"""Bilingual profile planning dialog; saves a preference, not an installation."""
import a11y
import json
import sys
from pathlib import Path
from PyQt6.QtCore import Qt, QProcess
from PyQt6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QGridLayout,QLabel,
                             QComboBox,QCheckBox,QPushButton,QPlainTextEdit)
from install_profiles import PROFILES,plan
from localization import dialog_language
from preferences import load,commit_profile_change,save
from profile_lifecycle import read_state,transition_preview,ProfileConflict,ProfileStateError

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

LIFE_COPY={
    "en": {
        "revision":"Saved profile revision: %d", "add":"Profiles to activate",
        "deactivate":"Profiles to deactivate", "new":"Newly requested packages",
        "keep":"No longer requested — kept on machine", "retained":"Still requested (including %d protected core)",
        "none":"None", "safety":"Saving changes preferences only. No installed software, shared dependencies or user files are removed.",
        "history":"View change history", "restore":"Stage previous selection", "no_history":"No saved profile changes yet.",
        "save":"Save choices only", "change":"Change", "restored":"Restore", "stage":"Previous selection staged. Save choices to commit, or Cancel to discard.",
        "conflict":"Saved profiles changed in another window. Close and reopen before saving.",
        "corrupt":"Saved profile history is invalid or unavailable. Nothing was changed.",
        "close":"Close", "draft":"Draft change summary", "full":"Full requested package list"
    },
    "ar": {
        "revision":"مراجعة الملف المحفوظة: %d", "add":"ملفات تعريف سيتم تفعيلها",
        "deactivate":"ملفات تعريف سيتم إلغاء تفعيلها", "new":"حزم مطلوبة حديثاً",
        "keep":"حزم لم تعد مطلوبة — تبقى على الجهاز", "retained":"حزم لا تزال مطلوبة (منها %d أساسية محمية)",
        "none":"لا شيء", "safety":"يحفظ الاختيارات فقط. لا تُحذف البرامج المثبتة أو الاعتماديات المشتركة أو ملفات المستخدم.",
        "history":"عرض سجل التغييرات", "restore":"اختيار التحديد السابق", "no_history":"لا توجد تغييرات محفوظة بعد.",
        "save":"حفظ الاختيارات فقط", "change":"تغيير", "restored":"استعادة", "stage":"تم تجهيز الاختيار السابق. احفظ لتأكيده أو ألغِ للتراجع.",
        "conflict":"تغيرت الملفات المحفوظة في نافذة أخرى. أغلق وأعد الفتح قبل الحفظ.",
        "corrupt":"سجل الملفات المحفوظ غير صالح أو غير متاح. لم يتغير شيء.",
        "close":"إغلاق", "draft":"ملخص التغيير المقترح", "full":"القائمة الكاملة للحزم المطلوبة"
    },
}


class ProfileCheckBox(QCheckBox):
    """The entire visible profile tile is clickable, not only the indicator/text."""
    def hitButton(self, pos):
        return self.rect().contains(pos)


class InstallationModes(QDialog):
    def __init__(self,parent=None,*,reader=load,committer=commit_profile_change,review_command=None):
        super().__init__(parent)
        self.committer=committer
        self.baseline=read_state(reader())
        self.restore_pending=False
        self.review_command = review_command or (sys.executable, str(Path(__file__).with_name('package_inventory.py')))
        self.review_selection = None
        self.review_process = QProcess(self)
        self.review_process.finished.connect(self.finish_review)
        self.review_process.errorOccurred.connect(self.review_error)
        self.estimate_process = QProcess(self)
        self.estimate_process.finished.connect(self.finish_estimate)
        self.estimate_process.errorOccurred.connect(self.estimate_error)
        self.estimate_selection = None
        self.resize(760,760)
        outer=QVBoxLayout(self)
        row=QHBoxLayout();outer.addLayout(row)
        self.language_label=QLabel();row.addWidget(self.language_label)
        self.language=QComboBox();self.language.addItem("English","en");self.language.addItem("العربية","ar")
        self.language.setAccessibleName("Language / اللغة")
        row.addWidget(self.language);row.addStretch()
        self.intro=QLabel();self.intro.setWordWrap(True);outer.addWidget(self.intro)
        self.core=QCheckBox();self.core.setChecked(True);self.core.setEnabled(False);outer.addWidget(self.core)
        grid=QGridLayout();outer.addLayout(grid)
        self.choices={}
        current=self.baseline
        for i,key in enumerate(PROFILES):
            check=ProfileCheckBox();check.setChecked(key in current["installation_modes"])
            grid.addWidget(check,i//2,i%2);self.choices[key]=check
            check.toggled.connect(self.refresh)
        self.summary=QLabel();self.summary.setWordWrap(True);outer.addWidget(self.summary)
        self.preview_label=QLabel();outer.addWidget(self.preview_label)
        self.preview=QPlainTextEdit();self.preview.setReadOnly(True);outer.addWidget(self.preview,1)
        self.lifecycle_status=QLabel();self.lifecycle_status.setWordWrap(True);outer.addWidget(self.lifecycle_status)
        history_row=QHBoxLayout();outer.addLayout(history_row)
        self.history_button=QPushButton();self.history_button.clicked.connect(self.open_history);history_row.addWidget(self.history_button)
        self.restore_button=QPushButton();self.restore_button.clicked.connect(self.stage_previous);history_row.addWidget(self.restore_button)
        self.review_button=QPushButton();outer.addWidget(self.review_button)
        self.review_button.clicked.connect(self.start_review)
        self.estimate_button=QPushButton()
        self.estimate_button.clicked.connect(self.start_estimate)
        outer.addWidget(self.estimate_button)
        self.estimate_result=QPlainTextEdit();self.estimate_result.setReadOnly(True)
        self.estimate_result.setMaximumHeight(150);self.estimate_result.hide();outer.addWidget(self.estimate_result)
        self.review_result=QPlainTextEdit();self.review_result.setReadOnly(True)
        self.review_result.setMaximumHeight(160);self.review_result.hide();outer.addWidget(self.review_result)
        self.status=QLabel();self.status.setWordWrap(True);outer.addWidget(self.status)
        buttons=QHBoxLayout();outer.addLayout(buttons)
        self.save_button=QPushButton();self.cancel_button=QPushButton()
        buttons.addWidget(self.save_button);buttons.addWidget(self.cancel_button)
        self.save_button.clicked.connect(self.save_choices);self.cancel_button.clicked.connect(self.reject)
        self.language.currentIndexChanged.connect(self.refresh)
        self.language.blockSignals(True)
        self.language.setCurrentIndex(self.language.findData(dialog_language(current.get("installation_modes_language"))))
        self.language.blockSignals(False)
        self.language.currentIndexChanged.connect(self.remember_language)
        self.refresh()
        a11y.label_controls(self)

    def selected(self):
        return tuple(key for key,check in self.choices.items() if check.isChecked())

    def refresh(self,*_):
        lang=self.language.currentData()
        labels=COPY[lang]
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if lang=="ar" else Qt.LayoutDirection.LeftToRight)
        self.setWindowTitle(labels[0]);self.intro.setText(labels[1]);self.core.setText(labels[2])
        self.language_label.setText(labels[3]);self.preview_label.setText(labels[5])
        life=LIFE_COPY[lang]
        self.save_button.setText(life["save"]);self.cancel_button.setText(labels[7])
        for key,check in self.choices.items():
            profile=PROFILES[key];check.setText(profile.title_ar if lang=="ar" else profile.title)
            check.setToolTip(", ".join(profile.packages))
        result=plan(self.selected())
        self.summary.setText(labels[4]%(len(result["profiles"]),len(result["requested"])))
        delta=transition_preview(self.baseline["installation_modes"],self.selected())
        history=self.baseline["profile_history"]
        if self.restore_pending and (not history or list(self.selected())!=history[-1]["before"]):
            self.restore_pending=False
        self.lifecycle_status.setText(life["revision"]%self.baseline["profile_revision"]+" · "+life["safety"])
        self.history_button.setText(life["history"]+" (%d)"%len(history))
        self.restore_button.setText(life["restore"])
        self.restore_button.setEnabled(bool(history) and list(self.selected())!=history[-1]["before"])
        profile_title=lambda key: PROFILES[key].title_ar if lang=="ar" else PROFILES[key].title
        lines=[life["draft"],
               life["add"]+": "+(", ".join(map(profile_title,delta["added_profiles"])) or life["none"]),
               life["deactivate"]+": "+(", ".join(map(profile_title,delta["deactivated_profiles"])) or life["none"]),
               life["new"]+": "+(", ".join(delta["newly_requested"]) or life["none"]),
               life["keep"]+": "+(", ".join(delta["no_longer_requested_but_kept"]) or life["none"]),
               (life["retained"]%len(delta["protected_core"]))+": "+str(len(delta["still_requested"])),
               "",life["full"],*result["requested"]]
        if result["external_requirements"]:
            lines.extend(("",labels[9]))
            lines.extend(EXTERNAL_AR[key] for key in result["profiles"] if key in EXTERNAL_AR) if lang=="ar" else lines.extend(result["external_requirements"])
        self.preview.setPlainText("\n".join(lines))
        self.preview.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.status.clear()
        self.review_button.setText("Check installed packages / simulate APT" if lang=="en" else "فحص الحزم المثبتة / محاكاة APT")
        self.estimate_button.setText("Estimate download and disk space (offline)" if lang=="en" else "تقدير مساحة التنزيل والقرص (دون إنترنت)")
        self.estimate_result.hide()
        self.estimate_result.clear()
        self.review_result.hide()
        self.review_result.clear()


    def start_estimate(self):
        if self.estimate_process.state()!=QProcess.ProcessState.NotRunning:
            return
        self.estimate_selection=self.selected()
        self.estimate_button.setEnabled(False)
        self.estimate_result.setPlainText("Reading local APT metadata only; no download or install." if self.language.currentData()=="en" else "قراءة بيانات APT المحلية فقط؛ لن يتم تنزيل أو تثبيت شيء.")
        self.estimate_result.show()
        script=str(Path(__file__).with_name("package_estimates.py"))
        self.estimate_process.start(sys.executable,[script,*self.estimate_selection])

    def estimate_error(self,error):
        if error==QProcess.ProcessError.FailedToStart:
            self.estimate_button.setEnabled(True)
            self.estimate_result.setPlainText("Estimate unavailable; no changes made." if self.language.currentData()=="en" else "التقدير غير متاح؛ لم يتم إجراء أي تغييرات.")

    def finish_estimate(self,exit_code,exit_status):
        self.estimate_button.setEnabled(True)
        raw=bytes(self.estimate_process.readAllStandardOutput())
        self.estimate_process.readAllStandardError()
        if self.selected()!=self.estimate_selection:
            return
        ar=self.language.currentData()=="ar"
        try:
            if exit_status!=QProcess.ExitStatus.NormalExit:
                raise ValueError("estimator did not exit normally")
            data=json.loads(raw)
            labels=("حالة التقدير","حجم التنزيل","المساحة الإضافية بعد التثبيت","حزم غير معروفة") if ar else ("Estimate status","Download size","Additional installed disk space","Unknown package sizes")
            def size(value):
                value=float(value)
                units=("B","KiB","MiB","GiB")
                index=0
                while value>=1024 and index<len(units)-1:
                    value/=1024;index+=1
                return "%.1f %s"%(value,units[index])
            status={"complete":("مكتمل","Complete"),"partial":("جزئي","Partial"),"unavailable":("غير متاح","Unavailable")}.get(data["status"],("غير معروف","Unknown"))[int(not ar)]
            lines=[labels[0]+": "+status,labels[1]+": "+size(data["download_bytes"]),
                   labels[2]+": "+size(data["additional_installed_bytes"]),
                   labels[3]+": "+(", ".join(data["unknown_packages"]) or ("لا يوجد" if ar else "None"))]
            lines.extend(data["limitations"])
            self.estimate_result.setPlainText("\n".join(lines))
        except (ValueError,KeyError,TypeError):
            self.estimate_result.setPlainText("Estimate unavailable; package sizes remain unknown." if not ar else "التقدير غير متاح؛ أحجام الحزم تظل غير معروفة.")
        self.estimate_result.show()

    def stage_previous(self):
        history=self.baseline["profile_history"]
        if not history:return
        previous=history[-1]["before"]
        for key,check in self.choices.items():
            check.blockSignals(True)
            check.setChecked(key in previous)
            check.blockSignals(False)
        self.restore_pending=True
        self.refresh()
        self.status.setText(LIFE_COPY[self.language.currentData()]["stage"])

    def history_dialog(self):
        lang=self.language.currentData()
        c=LIFE_COPY[lang]
        dialog=QDialog(self);dialog.setWindowTitle(c["history"])
        dialog.setLayoutDirection(self.layoutDirection());dialog.resize(640,400)
        layout=QVBoxLayout(dialog)
        history=QPlainTextEdit();history.setReadOnly(True)
        def names(keys):
            return ", ".join(PROFILES[k].title_ar if lang=="ar" else PROFILES[k].title for k in keys) or c["none"]
        lines=[]
        for event in reversed(self.baseline["profile_history"]):
            title=c["revision"]%event["revision"]
            operation=c["restored" if event["operation"]=="restore" else "change"]
            lines.extend((title+" — "+operation,names(event["before"])+" → "+names(event["after"]),""))
        history.setPlainText("\n".join(lines) if lines else c["no_history"])
        layout.addWidget(history)
        close=QPushButton(c["close"]);close.clicked.connect(dialog.accept);layout.addWidget(close)
        return dialog

    def remember_language(self,*_):
        """An explicit pick wins over the interface language from now on."""
        prefs=load();prefs["installation_modes_language"]=self.language.currentData()
        prefs["installation_modes_language_set"]=True
        try:save(prefs)
        except OSError:return False
        return True
    def open_history(self):
        self.history_dialog().exec()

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
        if self.estimate_process.state()!=QProcess.ProcessState.NotRunning:
            self.estimate_selection=None
            self.estimate_process.kill()
            self.estimate_process.waitForFinished(1000)
        super().done(result)

    def save_choices(self):
        try:
            self.committer(self.baseline["profile_revision"],self.baseline["installation_modes"],
                           self.selected(),self.language.currentData(),restore=self.restore_pending)
        except ProfileConflict:
            self.status.setText(LIFE_COPY[self.language.currentData()]["conflict"]);return False
        except ProfileStateError:
            self.status.setText(LIFE_COPY[self.language.currentData()]["corrupt"]);return False
        except (OSError,ValueError):
            self.status.setText(COPY[self.language.currentData()][8]);return False
        prefs=load();prefs["installation_modes_language_set"]=True
        try:save(prefs)
        except OSError:pass
        self.accept();return True
