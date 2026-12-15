"""Choose a real rendered companion and persist its identity."""
import sys,time
from PyQt6.QtCore import Qt,QRectF,QTimer
from PyQt6.QtGui import QPainter,QColor,QPen,QPixmap
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QComboBox,QLabel,QPushButton,QFileDialog,QMessageBox
from mascot_catalog import SPECIES,FORMS,MascotSelection
from mascot_art import draw_body
from preferences import load,save
from signature_motion import PROFILES,sample
from mascot_references import reference_path,import_reference

class Preview(QWidget):
    def __init__(self,selection):
        super().__init__();self.selection=selection;self.setMinimumSize(200,210);self.started=None;self.timer=QTimer(self);self.timer.setInterval(40);self.timer.timeout.connect(self.advance)
    def start_motion(self):
        if load()['reduced_motion']:return False
        self.started=time.monotonic();self.timer.start();self.update();return True
    def stop_motion(self):
        self.started=None;self.timer.stop();self.update()
    def advance(self):
        if self.started is None or load()['reduced_motion'] or time.monotonic()-self.started>=PROFILES[self.selection.species].duration:self.stop_motion()
        else:self.update()
    def hideEvent(self,event):
        self.stop_motion();super().hideEvent(event)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(),QColor("#19233f"))
        scale=min(self.width(),self.height())/105
        p.translate((self.width()-96*scale)/2,(self.height()-96*scale)/2);p.scale(scale,scale)
        if self.started is not None:
            pose=sample(self.selection.species,time.monotonic()-self.started,load()['reduced_motion']);p.translate(48,78-pose.lift);p.rotate(pose.angle);p.scale(pose.scale_x,pose.scale_y);p.translate(-48,-78)
        mouth=draw_body(p,self.selection);p.setPen(QPen(QColor(mouth),2))
        p.drawArc(QRectF(39,47,18,12),180*16,180*16)
        p.end()

class MascotStudio(QWidget):
    def __init__(self):
        super().__init__();self.setWindowTitle("Abshdy — Mascot Studio");self.resize(680,430)
        self.setStyleSheet("QWidget{background:#19233f;color:#eff4ff;font-size:15px;} QComboBox,QPushButton{background:#5147ab;border:1px solid #7b83de;border-radius:10px;padding:10px;} QPushButton:hover{background:#6976d7;}")
        prefs=load();self.initial=MascotSelection(prefs["mascot_species"],prefs["mascot_form"])
        outer=QVBoxLayout(self);outer.addWidget(QLabel("Choose your companion — 25 appearances"))
        row=QHBoxLayout();outer.addLayout(row)
        self.preview=Preview(self.initial);row.addWidget(self.preview,1)
        controls=QVBoxLayout();row.addLayout(controls,1)
        form=QFormLayout();controls.addLayout(form)
        self.species=QComboBox();self.form=QComboBox()
        for entry in SPECIES.values():self.species.addItem(entry.name+" / "+entry.arabic,entry.id)
        for entry in FORMS.values():self.form.addItem(entry.name+" / "+entry.arabic,entry.id)
        form.addRow("Animal",self.species);form.addRow("Appearance",self.form)
        self.description=QLabel();self.description.setWordWrap(True);controls.addWidget(self.description)
        self.motion_button=QPushButton('Preview signature motion');self.motion_button.clicked.connect(self.preview.start_motion);controls.addWidget(self.motion_button)
        self.reference_status=QLabel();self.reference_status.setWordWrap(True);controls.addWidget(self.reference_status)
        self.reference_preview=QLabel();self.reference_preview.setAlignment(Qt.AlignmentFlag.AlignCenter);self.reference_preview.setFixedHeight(100);controls.addWidget(self.reference_preview)
        ref_button=QPushButton('Import reference sheet');ref_button.clicked.connect(self.choose_reference);controls.addWidget(ref_button)
        self.apply_button=QPushButton("Save companion");self.apply_button.clicked.connect(self.apply);controls.addWidget(self.apply_button)
        reset=QPushButton("Revert unsaved selection");reset.clicked.connect(self.revert);controls.addWidget(reset)
        self.status=QLabel("Restart the mascot to apply the saved appearance.");self.status.setWordWrap(True);outer.addWidget(self.status)
        self.species.currentIndexChanged.connect(self.refresh);self.form.currentIndexChanged.connect(self.refresh)
        self.revert()
    def selected(self):
        return MascotSelection(self.species.currentData(),self.form.currentData())
    def refresh(self,*_):
        choice=self.selected();self.preview.stop_motion();self.preview.selection=choice;self.preview.update()
        self.description.setText(choice.character.name+" — "+choice.appearance.name+"\n"+choice.appearance.purpose+"\nSignature: "+PROFILES[choice.species].name)
        self.refresh_reference()
    def refresh_reference(self):
        path=reference_path(self.selected())
        pix=QPixmap(str(path)) if path.is_file() else QPixmap()
        self.reference_preview.clear()
        if pix.isNull():
            self.reference_status.setText("No reference sheet saved")
        else:
            self.reference_preview.setPixmap(pix.scaled(240,100,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
            self.reference_status.setText("Reference stored — not a rendered model")
    def choose_reference(self):
        path,_=QFileDialog.getOpenFileName(self,"Select a reference sheet","","Images (*.png *.jpg *.jpeg)")
        if not path:return False
        target=reference_path(self.selected())
        replace=False
        if target.exists() or target.is_symlink():
            if QMessageBox.question(self,'Replace reference?','Replace the reference for the selected mascot and appearance?')!=QMessageBox.StandardButton.Yes:return False
            replace=True
        try:import_reference(self.selected(),path,replace=replace)
        except (ValueError,OSError) as e:self.status.setText(str(e));return False
        self.refresh_reference();self.status.setText("Reference imported; no model conversion performed");return True
    def revert(self):
        self.species.setCurrentIndex(self.species.findData(self.initial.species))
        self.form.setCurrentIndex(self.form.findData(self.initial.form));self.refresh()
    def apply(self):
        choice=self.selected();prefs=load();prefs.update(mascot_species=choice.species,mascot_form=choice.form)
        try:save(prefs)
        except OSError as error:self.status.setText(str(error));return
        self.initial=choice
        self.status.setText("Saved. Restart the mascot to see the new appearance.")

def main():
    app=QApplication(sys.argv);studio=MascotStudio();studio.show();return app.exec()
if __name__=="__main__":sys.exit(main())
