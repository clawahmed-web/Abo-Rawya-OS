import a11y
import sys
import navlog
from PyQt6.QtCore import QLocale,Qt
from PyQt6.QtWidgets import QApplication,QWidget,QScrollArea,QFrame,QVBoxLayout,QFormLayout,QCheckBox,QSpinBox,QDoubleSpinBox,QPushButton,QLabel,QComboBox,QMessageBox
from preferences import load,save,DEFAULTS
import settings_scope
from file_manager import set_default,available
from file_manager_setup import FileManagerSetup
from install_profiles_ui import InstallationModes
from defense_lab_ui import DefensiveLab
from storage_preflight_ui import StoragePreflightDialog
from localization import apply_font,LANGUAGES,translate,label,load_language,apply_direction,is_rtl,bridge as _bridge,localize
import language_choice
import localization
from subprocess import TimeoutExpired
def _t(text):
    return _bridge(text,load_language())


class Settings(QWidget):
    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Escape:
            self.close();return
        super().keyPressEvent(event)

    def __init__(self):
        super().__init__();self.language=load_language();self.setWindowTitle(_t("Rawya Design Studio — Controls"));self.resize(440,380)
        dialog_layout=QVBoxLayout(self)
        # The controls scroll so the window still fits a small screen, in Arabic
        # too, where every label is longer than its English counterpart.
        self.scroll=QScrollArea();self.scroll.setWidgetResizable(True);self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        body=QWidget();outer=QVBoxLayout(body);outer.setContentsMargins(0,0,0,0)
        self.scroll.setWidget(body);dialog_layout.addWidget(self.scroll,1)
        self.intro=QLabel(_t("Personalize your interactive workspace"));outer.addWidget(self.intro)
        form=QFormLayout();self.form=form;outer.addLayout(form)
        self.mascot=QCheckBox();self.bubble=QCheckBox();self.motion=QCheckBox()
        self.size=QSpinBox();self.size.setRange(48,180);self.size.setSuffix(" px")
        self.speed=QDoubleSpinBox();self.speed.setRange(.2,2);self.speed.setSingleStep(.1)
        self.language_choice=QComboBox()
        # The menu lists every display language Windows carries, from the module
        # that owns the list, not from this window's own short table. The stored
        # value is the language, so ar-SA and ar-EG are one choice, not two.
        for offer in language_choice.offers():self.language_choice.addItem(offer["name"],offer["code"])
        form.addRow(_t("Language"),self.language_choice)
        for text,widget in (("Mascot enabled",self.mascot),("Top bubble enabled",self.bubble),("Reduced motion",self.motion),("Mascot size",self.size),("Movement speed",self.speed)):form.addRow(_t(text),widget)
        self.file_manager=QComboBox()
        for name,key in (("Dolphin","dolphin"),("Nemo","nemo")):self.file_manager.addItem(name,key)
        form.addRow(_t("Default file manager"),self.file_manager)
        change=QPushButton(_t("Apply file manager default"));change.clicked.connect(self.apply_file_manager);outer.addWidget(change)
        compare=QPushButton(_t("Compare file managers"));compare.clicked.connect(self.compare_file_managers);outer.addWidget(compare)
        modes=QPushButton(_t("Installation modes | مودات التثبيت"));modes.clicked.connect(self.open_installation_modes);outer.addWidget(modes)
        storage=QPushButton(_t("Storage preflight — read-only"));storage.clicked.connect(self.open_storage_preflight);outer.addWidget(storage)
        self.lab_button=QPushButton(_t("Cybersecurity Lab | معمل الأمن السيبراني"));self.lab_button.clicked.connect(self.open_defensive_lab);outer.addWidget(self.lab_button)
        apply=QPushButton(_t("Save settings"));apply.setAccessibleName(_t("Save settings"));apply.clicked.connect(self.apply);dialog_layout.addWidget(apply)
        from PyQt6.QtGui import QKeySequence,QShortcut
        save_shortcut=QShortcut(QKeySequence.StandardKey.Save,self);save_shortcut.activated.connect(self.apply)
        reset=QPushButton(_t("Reset controls"));reset.clicked.connect(lambda:self.fill(DEFAULTS));outer.addWidget(reset)
        self.status=QLabel(_t("Restart the mascot and bubble to apply changes."));self.status_default=self.status.text();outer.addWidget(self.status)
        self.language_choice.currentIndexChanged.connect(self.apply_language_direction)
        self.fill(load())
        self.retranslate()
        a11y.label_controls(self)
    def apply_language_direction(self,*_args):
        code=self.language_choice.currentData()
        apply_font(self,code)
        apply_direction(self,code)
        import qt_texts
        qt_texts.install(QApplication.instance(),localization.normalize(language_choice.base(code)))
        return code
    def retranslate(self):
        # The menu carries every display language; the catalogue speaks the two it
        # carries, so the tag is reduced to its language before any word is asked for.
        code=localization.normalize(language_choice.base(self.language_choice.currentData() or self.language))
        self.setWindowTitle(translate("settings_title",code))
        self.intro.setText(translate("settings_intro",code))
        for text,widget in (("Mascot enabled",self.mascot),("Top bubble enabled",self.bubble),("Reduced motion",self.motion),("Mascot size",self.size),("Movement speed",self.speed)):
            widget.setToolTip(translate({"Mascot enabled":"mascot_enabled","Top bubble enabled":"bubble_enabled","Reduced motion":"reduced_motion","Mascot size":"mascot_size","Movement speed":"mascot_speed"}[text],code))
        self.status.setText(translate("saved_restart",code) if self.status.text()!=self.status_default else self.status.text())
        qlocale=QLocale(QLocale.Language.Arabic,QLocale.Country.Egypt) if code=="ar" else QLocale()
        for spin in (self.size,self.speed):spin.setLocale(qlocale)
        self.size.setSuffix(" بكسل" if code=="ar" else " px")
        apply_font(self,code)
        apply_direction(self,code)
    def fill(self,p):
        if "interface_language" in p:self.language_choice.setCurrentIndex(max(0,self.language_choice.findData(p["interface_language"])))
        self.mascot.setChecked(p["mascot_enabled"]);self.bubble.setChecked(p["bubble_enabled"]);self.motion.setChecked(p["reduced_motion"])
        self.size.setValue(p["mascot_size"]);self.speed.setValue(p["mascot_speed"])
        self.file_manager.setCurrentIndex(self.file_manager.findData(p["file_manager"]))
    def open_installation_modes(self):
        localize(InstallationModes(self),self.language).exec()
    def open_defensive_lab(self):
        localize(DefensiveLab(self),self.language).exec()
    def open_storage_preflight(self):
        localize(StoragePreflightDialog(self),self.language).exec()
    def compare_file_managers(self):
        localize(FileManagerSetup(self),self.language).exec()
        self.file_manager.setCurrentIndex(self.file_manager.findData(load()['file_manager']))
    def apply_file_manager(self):
        manager=self.file_manager.currentData()
        try:
            if not available(manager):raise ValueError(_bridge("Selected file manager is not installed",self.language))
            question=_bridge("Set {} as your default folder application? This does not replace the Plasma desktop.",self.language).format(self.file_manager.currentText())
            # The question is the program's own words; the Yes/No buttons are Qt's and
            # follow the translator installed at start (see qt_texts).
            if QMessageBox.question(self,_bridge("Confirm default file manager",self.language),question)!=QMessageBox.StandardButton.Yes:return False
            set_default(manager)
            p=load();p["file_manager"]=manager;p["file_manager_setup_done"]=True;save(p)
            self.status.setText(_bridge("Default file manager confirmed and saved.",self.language));return True
        except (OSError,ValueError,TimeoutExpired) as error:
            self.status.setText(str(error));return False
    def apply(self):
        changes={"mascot_enabled":self.mascot.isChecked(),"bubble_enabled":self.bubble.isChecked(),
                 "reduced_motion":self.motion.isChecked(),"mascot_size":self.size.value(),
                 "mascot_speed":self.speed.value(),"interface_language":self.language_choice.currentData()}
        try:divided=settings_scope.split(changes)
        except ValueError as error:self.status.setText(str(error));return False
        p=load();p.update(divided["save"])
        try:save(p);self.language=load_language();self.retranslate()
        except OSError as error:self.status.setText(str(error));return False
        if divided["hand_over"]:
            names=", ".join(row["key"] for row in divided["hand_over"])
            self.status.setText(translate("saved_restart",self.language)+" ("+names+": "+settings_scope.NEEDS_OWNER.format(names)+")")
        else:self.status.setText(translate("saved_restart",self.language))
        return True
def main():
    app=QApplication(sys.argv);window=Settings();window.show();navlog.since_start("settings");return app.exec()
if __name__=="__main__":sys.exit(main())
