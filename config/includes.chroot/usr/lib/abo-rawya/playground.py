import sys
import navlog
import window_keys
from localization import localize
from PyQt6.QtCore import Qt,QTimer,QRectF
from PyQt6.QtGui import QPainter,QColor
from PyQt6.QtWidgets import QApplication,QWidget
from mascot_state import MascotState
from preferences import load
from collision import Icon,CollisionTracker

class Playground(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle("Rawya Mascot Playground"); self.resize(660,400)
        self.state=MascotState(x=20,y=80,vx=155,vy=95)
        self.icons=[Icon("Files",180,150),Icon("Photos",350,200),Icon("Games",480,110)]
        self.tracker=CollisionTracker(); self.flash={}
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick)
        if not load()['reduced_motion']: self.timer.start(40)
    def tick(self):
        if load()['reduced_motion']:
            # Reduced motion is honoured live: the scene freezes where it is.
            self.timer.stop(); self.update(); return
        self.state.step(.04,self.width(),self.height(),48)
        for k in list(self.flash): self.flash[k]=max(0,self.flash[k]-1)
        for k in self.tracker.update(self.state.x,self.state.y,48,self.icons): self.flash[k]=18
        self.update()
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(),QColor("#192746"))
        p.setPen(QColor("#eaf0ff")); p.drawText(16,24,"Mascot collisions — visual only; no files are moved")
        for icon in self.icons:
            p.save(); p.translate(icon.x+32,icon.y+32)
            p.rotate(25*self.flash.get(icon.name,0)/18)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#c6a0ff" if self.flash.get(icon.name) else "#ffcf69"))
            p.drawRoundedRect(QRectF(-29,-26,58,48),9,9)
            p.setPen(QColor("#fff")); p.drawText(QRectF(-35,24,70,20),Qt.AlignmentFlag.AlignCenter,icon.name)
            p.restore()
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#78e5e6")); p.drawEllipse(QRectF(self.state.x,self.state.y,48,48))
        p.setBrush(QColor("#293053"))
        for dx in (13,29): p.drawEllipse(QRectF(self.state.x+dx,self.state.y+15,6,8))
        p.end()
def main():
    app=QApplication(sys.argv); window=Playground(); window_keys.install(window); localize(window);window.show(); navlog.since_start("playground"); return app.exec()
if __name__=="__main__": sys.exit(main())
