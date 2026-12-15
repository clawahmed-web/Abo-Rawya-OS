"""Optional first-workspace file-manager choice. No automatic association changes."""
from PyQt6.QtWidgets import QDialog,QVBoxLayout,QLabel,QPushButton,QRadioButton,QButtonGroup,QHBoxLayout
from subprocess import TimeoutExpired
from file_manager import available,set_default
from preferences import load,save
from file_manager_preview import ManagerPreview


class FileManagerSetup(QDialog):
    def __init__(self,parent=None,*,checker=available,apply_default=set_default,reader=load,writer=save,launcher=None):
        super().__init__(parent)
        self.checker=checker;self.apply_default=apply_default
        self.reader=reader;self.writer=writer
        self.setWindowTitle("Choose your file manager | اختر مدير الملفات")
        self.resize(760,460)
        layout=QVBoxLayout(self)
        intro=QLabel("Choose your default folder app. Both can remain installed. KDE Plasma stays your desktop.")
        intro.setWordWrap(True);layout.addWidget(intro)
        self.group=QButtonGroup(self);self.choices={};self.previews={}
        cards=QHBoxLayout();layout.addLayout(cards)
        for key,label in (("dolphin","Dolphin — KDE integration, split view"),("nemo","Nemo — traditional file browsing, tabs")):
            button=QRadioButton(label)
            installed=checker(key)
            button.setEnabled(installed)
            if not installed:button.setText(label+" (not installed)")
            column=QVBoxLayout();cards.addLayout(column,1)
            self.group.addButton(button);column.addWidget(button);self.choices[key]=button
            preview=ManagerPreview(key,installed,launcher=launcher);self.previews[key]=preview;column.addWidget(preview,1)
        current=reader()["file_manager"]
        if self.choices[current].isEnabled():self.choices[current].setChecked(True)
        self.apply_button=QPushButton("Use selected manager");self.apply_button.clicked.connect(self.apply);layout.addWidget(self.apply_button)
        self.apply_button.setEnabled(self.group.checkedButton() is not None)
        self.group.buttonToggled.connect(lambda *_:self.apply_button.setEnabled(self.group.checkedButton() is not None))
        later=QPushButton("Decide later");later.clicked.connect(self.reject);layout.addWidget(later)
        keep=QPushButton("Keep current settings and don't ask again");keep.clicked.connect(self.keep);layout.addWidget(keep)
        self.status=QLabel("");self.status.setWordWrap(True);layout.addWidget(self.status)
    def apply(self):
        key=next((name for name,button in self.choices.items() if button.isChecked()),None)
        try:
            if key is None or not self.checker(key):raise ValueError("Choose an installed manager")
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
