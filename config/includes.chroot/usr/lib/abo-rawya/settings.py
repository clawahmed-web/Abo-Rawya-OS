import sys
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QFormLayout,QCheckBox,QSpinBox,QDoubleSpinBox,QPushButton,QLabel
from preferences import load,save,DEFAULTS
class Settings(QWidget):
    def __init__(self):
        super().__init__();self.setWindowTitle("Rawya Design Studio — Controls");self.resize(440,340)
        outer=QVBoxLayout(self);outer.addWidget(QLabel("Personalize your interactive workspace"))
        form=QFormLayout();outer.addLayout(form)
        self.mascot=QCheckBox();self.bubble=QCheckBox();self.motion=QCheckBox()
        self.size=QSpinBox();self.size.setRange(48,180);self.size.setSuffix(" px")
        self.speed=QDoubleSpinBox();self.speed.setRange(.2,2);self.speed.setSingleStep(.1)
        for label,widget in (("Mascot enabled",self.mascot),("Top bubble enabled",self.bubble),("Reduced motion",self.motion),("Mascot size",self.size),("Movement speed",self.speed)):form.addRow(label,widget)
        apply=QPushButton("Save settings");apply.clicked.connect(self.apply);outer.addWidget(apply)
        reset=QPushButton("Reset controls");reset.clicked.connect(lambda:self.fill(DEFAULTS));outer.addWidget(reset)
        self.status=QLabel("Restart the mascot and bubble to apply changes.");outer.addWidget(self.status)
        self.fill(load())
    def fill(self,p):
        self.mascot.setChecked(p["mascot_enabled"]);self.bubble.setChecked(p["bubble_enabled"]);self.motion.setChecked(p["reduced_motion"])
        self.size.setValue(p["mascot_size"]);self.speed.setValue(p["mascot_speed"])
    def apply(self):
        p=load();p.update(mascot_enabled=self.mascot.isChecked(),bubble_enabled=self.bubble.isChecked(),reduced_motion=self.motion.isChecked(),mascot_size=self.size.value(),mascot_speed=self.speed.value())
        try:save(p);self.status.setText("Saved. Restart components to apply.")
        except OSError as error:self.status.setText(str(error))
def main():
    app=QApplication(sys.argv);window=Settings();window.show();return app.exec()
if __name__=="__main__":sys.exit(main())
