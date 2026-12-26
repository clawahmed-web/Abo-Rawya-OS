import sys
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, QDateTime, QProcess, QSize
from PyQt6.QtGui import QIcon
from preferences import load,save
from file_manager import launch_plan as file_manager_plan
from theme_store import all_themes
from themes import AURORA
from system_status import read_status,label
from bubble_layout import bubble_width, bubble_position
from localization import apply_font,translate,is_rtl,clock_text,load_language,save_language,apply_direction
from PyQt6.QtWidgets import QApplication, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,QSlider

SHORTCUT_ICONS = Path(__file__).resolve().parents[2] / "share/icons/hicolor/scalable/apps"


def _brand_shortcut(button, name):
    icon = QIcon(str(SHORTCUT_ICONS / f"abo-rawya-{name}.svg"))
    if not icon.isNull():
        button.setIcon(icon)
        button.setIconSize(QSize(16, 16))


class Bubble(QWidget):
    def __init__(self,launcher=None,status_provider=read_status):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("Rawya Top Bubble")
        self.launcher=launcher or QProcess.startDetached
        self.language=load_language()
        self.status_provider=status_provider
        body=self.body=QWidget(self)
        body.setObjectName("body")
        self.apply_theme()
        outer=QHBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.addWidget(body)
        panel=QVBoxLayout(body);panel.setContentsMargins(12,5,12,5)
        row=QHBoxLayout();panel.addLayout(row)
        brand=QLabel("RAWYA")
        brand.setObjectName("brand")
        row.addWidget(brand)
        self.clock=QLabel()
        row.addWidget(self.clock)
        self.expand=QPushButton("More");self.expand.clicked.connect(self.toggle_shortcuts);row.addWidget(self.expand)
        hide=self.close_button=QPushButton("×"); hide.setObjectName("bubbleClose"); hide.setAccessibleName("Close top bubble"); hide.clicked.connect(self.close); row.addWidget(hide)
        self.shortcuts=QWidget();self.shortcuts.setObjectName("bubbleShortcuts");extra=QHBoxLayout(self.shortcuts);panel.addWidget(self.shortcuts)
        self.shortcut_buttons={}
        for title,module,icon in (("Workspace","hub.py","workspace"),("Mascot Studio","mascot_studio.py","mascot-studio"),("Runtime","runtime_window.py","runtime"),("Design","settings.py","design")):
            b=QPushButton(title);b.clicked.connect(lambda _=False,m=module:self.open_component(m));extra.addWidget(b);self.shortcut_buttons[title]=b
            _brand_shortcut(b, icon)
        files=QPushButton('Files');files.clicked.connect(self.open_files);extra.addWidget(files);self.shortcut_buttons['Files']=files
        _brand_shortcut(files, "files")
        self.language_button=QPushButton();self.language_button.setAccessibleName("Switch interface language");self.language_button.clicked.connect(self.toggle_language);extra.addWidget(self.language_button)
        self.system_label=QLabel();panel.addWidget(self.system_label);self.system_label.hide()
        self.opacity_controls=QWidget();controls=QHBoxLayout(self.opacity_controls);panel.addWidget(self.opacity_controls)
        self.opacity_label=QLabel('Opacity');controls.addWidget(self.opacity_label);self.opacity=QSlider(Qt.Orientation.Horizontal);self.opacity.setRange(35,100);self.opacity.setValue(load()['bubble_opacity']);controls.addWidget(self.opacity)
        self.setWindowOpacity(self.opacity.value()/100);self.opacity.valueChanged.connect(self.set_opacity);self.opacity_controls.hide()
        self.shortcuts.hide()
        self.setFixedWidth(bubble_width(False))
        self.retranslate()
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(1000); self.tick()
        self.adjustSize()
    def open_files(self):
        try:
            program,args=file_manager_plan(load()['file_manager'])
            ok,_=self.launcher(program,list(args))
            self.shortcut_buttons['Files'].setToolTip(translate("files_opened" if ok else "files_unavailable",self.language))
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
        show=self.shortcuts.isHidden();self.shortcuts.setVisible(show);self.system_label.setVisible(show);self.opacity_controls.setVisible(show);self.refresh_status();self.expand.setText(translate("bubble_less" if show else "bubble_more",self.language));self.setFixedWidth(bubble_width(show,self.screen_width()));self.adjustSize();self.place()
    def retranslate(self):
        t=lambda key:translate(key,self.language)
        self.expand.setText(t("bubble_less") if not self.shortcuts.isHidden() else t("bubble_more"))
        self.close_button.setText(t("bubble_close"));self.close_button.setAccessibleName(t("bubble_close_hint"))
        self.opacity_label.setText(t("opacity"))
        for key,string_key in (("Workspace","workspace"),("Mascot Studio","mascot_studio"),("Runtime","runtime"),("Design","design"),("Files","files")):
            if key in self.shortcut_buttons:self.shortcut_buttons[key].setText(t(string_key))
        self.language_button.setText("English" if is_rtl(self.language) else "العربية")
        self.language_button.setToolTip(t("language"))
        apply_font(self,self.language)
        apply_direction(self,self.language)
        self.tick()
    def toggle_language(self):
        try:save_language("en" if is_rtl(self.language) else "ar")
        except (OSError,ValueError):return False
        self.language=load_language();self.retranslate();self.adjustSize();self.place();return True
    def apply_theme(self):
        theme=all_themes().get(load()["theme"],AURORA)
        if getattr(self,'active_theme',None)==theme:return theme
        self.active_theme=theme
        self.body.setStyleSheet(f"#body{{background:{theme.surface};border:1px solid {theme.accent};border-radius:26px;}} QLabel{{color:{theme.text};padding:4px;}} QLabel#brand{{font-weight:800;letter-spacing:1px;}} QPushButton{{background:{theme.accent};color:{theme.text};border:0;border-radius:{theme.radius}px;padding:6px 10px;}} QPushButton:hover{{background:{theme.hover};}} QWidget#bubbleShortcuts QPushButton{{padding:5px 4px;}} QPushButton#bubbleClose{{background:transparent;padding:2px 8px;}} QPushButton#bubbleClose:hover{{background:{theme.hover};}}")
        return theme
    def refresh_status(self):
        if not self.system_label.isHidden():self.system_label.setText(label(self.status_provider(),self.language))
    def tick(self):
        self.clock.setText(clock_text(QDateTime.currentDateTime(),self.language))
        self.refresh_status()
        old=self.active_theme
        if self.apply_theme()!=old:self.adjustSize();self.place()
    def screen_width(self):
        screen=QApplication.primaryScreen()
        return screen.availableGeometry().width() if screen else None

    def place(self):
        screen=QApplication.primaryScreen()
        if screen:
            g=screen.availableGeometry()
            x,y=bubble_position(g.x(),g.y(),g.width(),self.width(),self.height(),8)
            self.move(x,y)

def main():
    app=QApplication(sys.argv)
    if not load()['bubble_enabled']:return 0
    bubble=Bubble(); bubble.show(); bubble.place()
    return app.exec()
if __name__=="__main__":
    sys.exit(main())
