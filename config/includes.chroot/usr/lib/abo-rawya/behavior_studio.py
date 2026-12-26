import a11y
import sys
import navlog
import window_keys
from localization import localize
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QFormLayout,QSpinBox,QComboBox,QCheckBox,QPushButton,QLabel
from behavior_rules import Behavior
from preferences import load,save
class BehaviorStudio(QWidget):
    def __init__(self):
        super().__init__();self.setWindowTitle("Rawya — Behavior Studio");self.resize(480,260)
        layout=QVBoxLayout(self);layout.addWidget(QLabel("Program bounded companion behavior"))
        form=QFormLayout();layout.addLayout(form)
        self.delay=QSpinBox();self.delay.setRange(15,1800);self.delay.setSuffix(" s")
        self.mode=QComboBox();self.mode.addItems(["alternate","flee","chase","off"])
        self.animation=QCheckBox()
        form.addRow("Sleep delay",self.delay);form.addRow("Cursor game",self.mode);form.addRow("Idle animation",self.animation)
        self.apply_button=QPushButton("Save rules");self.apply_button.clicked.connect(self.apply);layout.addWidget(self.apply_button)
        self.status=QLabel("Restart the mascot to apply.");layout.addWidget(self.status)
        b=Behavior.from_dict(load()["behavior"])
        self.delay.setValue(b.idle_seconds);self.mode.setCurrentText(b.play_mode);self.animation.setChecked(b.idle_animation)
        a11y.label_controls(self)
    def apply(self):
        b=Behavior(self.delay.value(),self.mode.currentText(),self.animation.isChecked());p=load();p["behavior"]=b.as_dict()
        try:save(p);self.status.setText("Saved. Restart the mascot.")
        except OSError as e:self.status.setText(str(e))
def main():
    app=QApplication(sys.argv);w=BehaviorStudio();window_keys.install(w);localize(w);w.show();navlog.since_start("behavior_studio");return app.exec()
if __name__=="__main__":sys.exit(main())
