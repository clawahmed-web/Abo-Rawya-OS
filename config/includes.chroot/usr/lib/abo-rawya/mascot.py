import sys
from PyQt6.QtCore import Qt, QTimer, QRectF
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QWidget, QMenu
from mascot_state import MascotState

class Mascot(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("Abshdy Mascot")
        self.setFixedSize(96,96)
        self.state=MascotState()
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(50)
        self.setToolTip("Abshdy — right-click for controls")
    def tick(self):
        screen=QApplication.primaryScreen()
        if not screen: return
        g=screen.availableGeometry()
        x,y=self.state.step(.05,g.width(),g.height(),self.width())
        self.move(g.x()+round(x),g.y()+round(y)); self.update()
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor("#8c78ed"))
        p.drawEllipse(QRectF(9,11,78,75))
        p.setBrush(QColor("#f0f4ff")); p.drawRoundedRect(QRectF(15,19,66,60),21,21)
        p.setBrush(QColor("#202748")); p.drawRoundedRect(QRectF(23,28,50,38),14,14)
        p.setBrush(QColor("#78eeec"))
        for x in (35,56): p.drawEllipse(QRectF(x,39,8,9))
        p.setPen(QPen(QColor("#78eeec"),3))
        p.drawArc(QRectF(39,47,18,12),180*16,180*16)
        p.end()
    def contextMenuEvent(self,event):
        menu=QMenu(self)
        pause=menu.addAction("Resume movement" if self.state.paused else "Pause movement")
        reduced=menu.addAction("Reduced motion"); reduced.setCheckable(True); reduced.setChecked(self.state.reduced_motion)
        close=menu.addAction("Hide mascot")
        selected=menu.exec(event.globalPos())
        if selected==pause: self.state.paused=not self.state.paused
        elif selected==reduced: self.state.reduced_motion=reduced.isChecked()
        elif selected==close: self.close()
def main():
    app=QApplication(sys.argv); mascot=Mascot(); mascot.show(); return app.exec()
if __name__=="__main__":
    sys.exit(main())
