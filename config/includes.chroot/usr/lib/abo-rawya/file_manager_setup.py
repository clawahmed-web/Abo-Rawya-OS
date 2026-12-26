"""Optional first-workspace file-manager choice. No automatic association changes."""
from PyQt6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QRadioButton,QButtonGroup,QHBoxLayout
from subprocess import TimeoutExpired
from file_manager import available,set_default
from preferences import load,save
from file_manager_preview import ManagerPreview
from localization import translate,load_language,apply_direction,apply_font


class FileManagerSetup(QDialog):
    def __init__(self,parent=None,*,checker=available,apply_default=set_default,reader=load,writer=save,launcher=None):
        super().__init__(parent)
        self.checker=checker;self.apply_default=apply_default
        self.reader=reader;self.writer=writer
        self.language=load_language()
        t=lambda key:translate(key,self.language)
        self.setWindowTitle(t("fm_title"))
        self.resize(760,460)
        layout=QVBoxLayout(self)
        intro=QLabel(t("fm_intro"))
        intro.setWordWrap(True);layout.addWidget(intro)
        self.group=QButtonGroup(self);self.choices={};self.previews={}
        cards=QHBoxLayout();layout.addLayout(cards)
        for key,label in (("dolphin",t("fm_dolphin")),("nemo",t("fm_nemo"))):
            button=QRadioButton(label)
            installed=checker(key)
            button.setEnabled(installed)
            if not installed:button.setText(label+t("fm_not_installed"))
            column=QVBoxLayout();cards.addLayout(column,1)
            self.group.addButton(button);column.addWidget(button);self.choices[key]=button
            preview=ManagerPreview(key,installed,launcher=launcher);self.previews[key]=preview;column.addWidget(preview,1)
        current=reader()["file_manager"]
        if self.choices[current].isEnabled():self.choices[current].setChecked(True)
        self.apply_button=QPushButton(t("fm_use"));self.apply_button.clicked.connect(self.apply);layout.addWidget(self.apply_button)
        self.apply_button.setEnabled(self.group.checkedButton() is not None)
        self.group.buttonToggled.connect(lambda *_:self.apply_button.setEnabled(self.group.checkedButton() is not None))
        later=QPushButton(t("fm_later"));later.clicked.connect(self.reject);layout.addWidget(later)
        keep=QPushButton(t("fm_keep"));keep.clicked.connect(self.keep);layout.addWidget(keep)
        self.status=QLabel("");self.status.setWordWrap(True);layout.addWidget(self.status)
        apply_font(self,self.language);apply_direction(self,self.language)
    def apply(self):
        key=next((name for name,button in self.choices.items() if button.isChecked()),None)
        try:
            if key is None or not self.checker(key):raise ValueError(translate("fm_choose_installed",self.language))
            self.apply_default(key)
            prefs=self.reader();prefs.update(file_manager=key,file_manager_setup_done=True)
            self.writer(prefs)
        except (OSError,ValueError,TimeoutExpired) as exc:
            self.status.setText(str(exc));return False
        self.accept();return True
    def keep(self):
        try:
            prefs=self.reader();prefs["file_manager_setup_done"]=True;self.writer(prefs)
        except (OSError,ValueError) as exc:
            self.status.setText(str(exc));return False
        self.accept();return True
