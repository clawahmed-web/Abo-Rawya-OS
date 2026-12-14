import sys
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QDateTime, QProcess
from preferences import load
from theme_store import all_themes
from themes import AURORA
from PyQt6.QtWidgets import QApplication, QWidget, QHBoxLayout, QLabel, QPushButton

class Bubble(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("Rawya Top Bubble")
        body=self.body=QWidget(self)
        body.setObjectName("body")
        self.apply_theme()
        outer=QHBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.addWidget(body)
        row=QHBoxLayout(body); row.setContentsMargins(12,5,12,5)
        row.addWidget(QLabel("Abo Rawya"))
        self.clock=QLabel()
        row.addWidget(self.clock)
        open_hub=QPushButton("Workspace")
        open_hub.clicked.connect(lambda: QProcess.startDetached("/usr/bin/python3",[str(Path(__file__).with_name("hub.py"))]))
        row.addWidget(open_hub)
        hide=QPushButton("×"); hide.setAccessibleName("Close top bubble"); hide.clicked.connect(self.close); row.addWidget(hide)
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(1000); self.tick()
        self.adjustSize()
    def apply_theme(self):
        theme=all_themes().get(load()["theme"],AURORA)
        self.body.setStyleSheet(f"#body{{background:{theme.surface};border:1px solid {theme.accent};border-radius:25px;}} QLabel{{color:{theme.text};padding:5px;}} QPushButton{{background:{theme.accent};color:{theme.text};border:0;border-radius:{theme.radius}px;padding:8px 15px;}} QPushButton:hover{{background:{theme.hover};}}")
        return theme
    def tick(self):
        self.clock.setText(QDateTime.currentDateTime().toString("ddd  HH:mm:ss"))
    def place(self):
        screen=QApplication.primaryScreen()
        if screen:
            g=screen.availableGeometry()
            self.move(g.x()+(g.width()-self.width())//2,g.y()+8)

def main():
    app=QApplication(sys.argv)
    if not load()['bubble_enabled']:return 0
    bubble=Bubble(); bubble.show(); bubble.place()
    return app.exec()
if __name__=="__main__":
    sys.exit(main())
