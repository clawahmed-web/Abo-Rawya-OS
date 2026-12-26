import a11y
import sys
import navlog
import window_keys
from localization import localize
from dataclasses import replace
from PyQt6.QtWidgets import QLabel
from PyQt6.QtWidgets import QWidget,QScrollArea,QFrame,QVBoxLayout,QFormLayout,QLineEdit,QComboBox,QSpinBox,QCheckBox,QPushButton,QLabel,QApplication,QColorDialog,QHBoxLayout
from PyQt6.QtGui import QColor
from themes import AURORA,Theme,LAYOUTS,DOCKS
from theme_store import install_theme
from localization import bridge as _bridge,load_language as _load_language,apply_direction as _apply_direction,apply_font as _apply_font


def _t(text):
    return _bridge(text,_load_language())
class ThemeEditor(QWidget):
    def __init__(self,base=AURORA,installer=install_theme):
        super().__init__();self.base=base;self.installer=installer;self.resize(520,600);self.setWindowTitle(_t("Rawya — Theme Editor"))
        dialog_layout=QVBoxLayout(self)
        # The form scrolls: on a 600px-tall panel the fields still reach the
        # user instead of the window growing past the screen.
        self.scroll=QScrollArea();self.scroll.setWidgetResizable(True);self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        body=QWidget();layout=QVBoxLayout(body);layout.setContentsMargins(0,0,0,0)
        self.scroll.setWidget(body);dialog_layout.addWidget(self.scroll,1)
        form=QFormLayout();layout.addLayout(form)
        self.fields={};self.swatches={}
        for key in ("id","name","background","surface","accent","text","hover"):
            w=QLineEdit(str(getattr(base,key)));self.fields[key]=w
            if key in ("id","name"):form.addRow(_t(key),w)
            else:
                row=QHBoxLayout()
                swatch=QLabel();swatch.setObjectName("colorSwatch");swatch.setFixedSize(22,22);swatch.setStyleSheet(self.swatch_style(getattr(base,key)))
                self.swatches[key]=swatch;row.addWidget(swatch);row.addWidget(w)
                pick=QPushButton(_t("Pick"));pick.clicked.connect(lambda _=False,k=key:self.pick_color(k));row.addWidget(pick);form.addRow(_t(key),row)
                w.textChanged.connect(lambda text,k=key:self.refresh_swatch(k,text))
            w.textChanged.connect(self.preview)
        self.fields["id"].setText("my-theme")
        self.layout_choice=QComboBox();self.layout_choice.addItems(LAYOUTS);self.layout_choice.setCurrentText(base.layout);form.addRow(_t("Layout"),self.layout_choice)
        self.dock=QComboBox();self.dock.addItems(DOCKS);self.dock.setCurrentText(base.dock);form.addRow(_t("Dock preference"),self.dock)
        self.radius=QSpinBox();self.radius.setRange(0,30);self.radius.setValue(base.radius);form.addRow(_t("Radius"),self.radius)
        self.motion=QCheckBox();self.motion.setChecked(base.motion);form.addRow(_t("Motion preference"),self.motion)
        self.example=QPushButton(_t("Preview application tile"));layout.addWidget(self.example)
        self.status=QLabel();self.status.setWordWrap(True);layout.addWidget(self.status)
        self.save_button=QPushButton(_t("Save new theme"));dialog_layout.addWidget(self.save_button);self.save_button.clicked.connect(self.save_theme)
        for w in self.fields.values():w.textChanged.disconnect(self.preview);w.textChanged.connect(self.preview)
        self.layout_choice.currentIndexChanged.connect(self.preview);self.dock.currentIndexChanged.connect(self.preview);self.radius.valueChanged.connect(self.preview);self.motion.toggled.connect(self.preview)
        self.preview()
        _apply_font(self,_load_language());_apply_direction(self,_load_language())
        a11y.label_controls(self)

    def pick_color(self,key):
        if key not in ('background','surface','accent','text','hover'):return False
        color=QColorDialog.getColor(QColor(self.fields[key].text()),self)
        if not color.isValid():return False
        self.fields[key].setText(color.name());return True
    def current(self):
        return Theme(**{k:w.text() for k,w in self.fields.items()},layout=self.layout_choice.currentText(),dock=self.dock.currentText(),radius=self.radius.value(),motion=self.motion.isChecked())
    def preview(self,*_):
        if not hasattr(self,"save_button"):return
        try:t=self.current()
        except ValueError as e:self.status.setText(str(e));self.save_button.setEnabled(False);return
        self.setStyleSheet(t.stylesheet());self.repaint_swatches();self.save_button.setEnabled(True);self.status.setText(_t("Valid theme"))
    def save_theme(self):
        try:self.installer(self.current());self.status.setText(_t("Saved. Reopen Workspace to select."));return True
        except (OSError,ValueError) as e:self.status.setText(str(e));return False
    @staticmethod
    def swatch_style(color):
        return ("QLabel#colorSwatch{background:"+str(color)+";border:1px solid #8f9bd6;border-radius:4px;}")

    def repaint_swatches(self):
        for key,swatch in self.swatches.items():
            swatch.setStyleSheet(self.swatch_style(self.fields[key].text()))

    def refresh_swatch(self,key,text):
        swatch=self.swatches.get(key)
        if swatch is not None:
            swatch.setStyleSheet(self.swatch_style(text))


def main():
    app=QApplication(sys.argv);w=ThemeEditor();window_keys.install(w,save=w.save_theme);localize(w);w.show();navlog.since_start("theme_editor");return app.exec()
if __name__=="__main__":sys.exit(main())
