"""Choose a real rendered companion and persist its identity."""
import sys
from PyQt6.QtCore import Qt,QRectF
from PyQt6.QtGui import QPainter,QColor,QPen
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QComboBox,QLabel,QPushButton
from mascot_catalog import SPECIES,FORMS,MascotSelection
from mascot_art import draw_body
from preferences import load,save

class Preview(QWidget):
    def __init__(self,selection):
        super().__init__();self.selection=selection;self.setMinimumSize(200,210)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(),QColor("#19233f"))
        scale=min(self.width(),self.height())/105
        p.translate((self.width()-96*scale)/2,(self.height()-96*scale)/2);p.scale(scale,scale)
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
        self.apply_button=QPushButton("Save companion");self.apply_button.clicked.connect(self.apply);controls.addWidget(self.apply_button)
        reset=QPushButton("Revert unsaved selection");reset.clicked.connect(self.revert);controls.addWidget(reset)
        self.status=QLabel("Restart the mascot to apply the saved appearance.");self.status.setWordWrap(True);outer.addWidget(self.status)
        self.species.currentIndexChanged.connect(self.refresh);self.form.currentIndexChanged.connect(self.refresh)
        self.revert()
    def selected(self):
        return MascotSelection(self.species.currentData(),self.form.currentData())
    def refresh(self,*_):
        choice=self.selected();self.preview.selection=choice;self.preview.update()
        self.description.setText(choice.character.name+" — "+choice.appearance.name+"\n"+choice.appearance.purpose)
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
