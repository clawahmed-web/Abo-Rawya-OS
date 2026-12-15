import sys
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QDateTime, QProcess
from preferences import load,save
from file_manager import launch_plan as file_manager_plan
from theme_store import all_themes
from themes import AURORA
from system_status import read_status,label
from PyQt6.QtWidgets import QApplication, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,QSlider

class Bubble(QWidget):
    def __init__(self,launcher=None,status_provider=read_status):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("Rawya Top Bubble")
        self.launcher=launcher or QProcess.startDetached
        self.status_provider=status_provider
        body=self.body=QWidget(self)
        body.setObjectName("body")
        self.apply_theme()
        outer=QHBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.addWidget(body)
        panel=QVBoxLayout(body);panel.setContentsMargins(12,5,12,5)
        row=QHBoxLayout();panel.addLayout(row)
        row.addWidget(QLabel("Abo Rawya"))
        self.clock=QLabel()
        row.addWidget(self.clock)
        open_hub=QPushButton("Workspace")
        open_hub.clicked.connect(lambda:self.open_component("hub.py"))
        row.addWidget(open_hub)
        self.expand=QPushButton("More");self.expand.clicked.connect(self.toggle_shortcuts);row.addWidget(self.expand)
        hide=QPushButton("×"); hide.setAccessibleName("Close top bubble"); hide.clicked.connect(self.close); row.addWidget(hide)
        self.shortcuts=QWidget();extra=QHBoxLayout(self.shortcuts);panel.addWidget(self.shortcuts)
        self.shortcut_buttons={}
        for title,module in (("Mascot Studio","mascot_studio.py"),("Runtime","runtime_window.py"),("Design","settings.py")):
            b=QPushButton(title);b.clicked.connect(lambda _=False,m=module:self.open_component(m));extra.addWidget(b);self.shortcut_buttons[title]=b
        files=QPushButton('Files');files.clicked.connect(self.open_files);extra.addWidget(files);self.shortcut_buttons['Files']=files
        self.system_label=QLabel();panel.addWidget(self.system_label);self.system_label.hide()
        self.opacity_controls=QWidget();controls=QHBoxLayout(self.opacity_controls);panel.addWidget(self.opacity_controls)
        controls.addWidget(QLabel('Opacity'));self.opacity=QSlider(Qt.Orientation.Horizontal);self.opacity.setRange(35,100);self.opacity.setValue(load()['bubble_opacity']);controls.addWidget(self.opacity)
        self.setWindowOpacity(self.opacity.value()/100);self.opacity.valueChanged.connect(self.set_opacity);self.opacity_controls.hide()
        self.shortcuts.hide()
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(1000); self.tick()
        self.adjustSize()
    def open_files(self):
        try:
            program,args=file_manager_plan(load()['file_manager'])
            ok,_=self.launcher(program,list(args))
            self.shortcut_buttons['Files'].setToolTip("File manager opened" if ok else "Selected file manager unavailable")
            return bool(ok)
        except (OSError,RuntimeError,ValueError) as exc:
            self.shortcut_buttons['Files'].setToolTip(str(exc));return False
    def open_component(self,module):
        if module not in ("hub.py","mascot_studio.py","runtime_window.py","settings.py"):return False
        try:ok,_=self.launcher("/usr/bin/python3",[str(Path(__file__).with_name(module))]);return bool(ok)
        except (OSError,RuntimeError):return False
    def set_opacity(self,value):
        self.setWindowOpacity(value/100);p=load();p['bubble_opacity']=value;save(p)
    def toggle_shortcuts(self):
        show=self.shortcuts.isHidden();self.shortcuts.setVisible(show);self.system_label.setVisible(show);self.opacity_controls.setVisible(show);self.refresh_status();self.expand.setText("Less" if show else "More");self.adjustSize();self.place()
    def apply_theme(self):
        theme=all_themes().get(load()["theme"],AURORA)
        if getattr(self,'active_theme',None)==theme:return theme
        self.active_theme=theme
        self.body.setStyleSheet(f"#body{{background:{theme.surface};border:1px solid {theme.accent};border-radius:25px;}} QLabel{{color:{theme.text};padding:5px;}} QPushButton{{background:{theme.accent};color:{theme.text};border:0;border-radius:{theme.radius}px;padding:8px 15px;}} QPushButton:hover{{background:{theme.hover};}}")
        return theme
    def refresh_status(self):
        if not self.system_label.isHidden():self.system_label.setText(label(self.status_provider()))
    def tick(self):
        self.clock.setText(QDateTime.currentDateTime().toString("ddd  HH:mm:ss"))
        self.refresh_status()
        old=self.active_theme
        if self.apply_theme()!=old:self.adjustSize();self.place()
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
