import sys,subprocess
import navlog
import window_keys
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QListWidget,QListWidgetItem,QPushButton,QMessageBox
from PyQt6.QtCore import Qt,QProcess
from android_session import list_apps,app_launch_plan,session_plan
from localization import bridge as _bridge,load_language as _load_language,apply_direction as _apply_direction,apply_font as _apply_font


def _t(text):
    return _bridge(text,_load_language())
class AndroidManager(QWidget):
    def __init__(self,provider=list_apps,planner=app_launch_plan,launcher=None,session_planner=session_plan):
        super().__init__();self.provider=provider;self.planner=planner;self.session_planner=session_planner;self.launcher=launcher or QProcess.startDetached
        self.setWindowTitle(_t("Rawya — Android applications"));self.resize(480,420)
        layout=QVBoxLayout(self)
        refresh=QPushButton(_t("Refresh installed apps"));refresh.clicked.connect(self.refresh);layout.addWidget(refresh)
        for action in ("start","stop"):
            button=QPushButton(_t({"start":"Start Android session","stop":"Stop Android session","restart":"Restart Android session"}.get(action,action)) );button.clicked.connect(lambda checked=False,a=action:self.session_action(a));layout.addWidget(button)
        self.apps=QListWidget();layout.addWidget(self.apps)
        self.empty_hint=QLabel(_t("No Android applications listed yet. Press “Refresh installed apps”."));self.empty_hint.setWordWrap(True);layout.addWidget(self.empty_hint)
        self.open_button=QPushButton(_t("Launch selected"));self.open_button.clicked.connect(self.launch);layout.addWidget(self.open_button)
        self.status=QLabel(_t("Select Refresh to query the configured session."));self.status.setWordWrap(True);layout.addWidget(self.status)
        _apply_font(self,_load_language());_apply_direction(self,_load_language())

    def session_action(self,action):
        try:
            executable,args=self.session_planner(action)
            if action=="stop" and QMessageBox.question(self,"Stop Android","Stop the Android session? Running Android applications will close.")!=QMessageBox.StandardButton.Yes:return False
            ok,_=self.launcher(executable,list(args))
            self.status.setText("Session request submitted; refresh to check" if ok else "Session request failed")
            return bool(ok)
        except (OSError,ValueError,subprocess.TimeoutExpired) as exc:self.status.setText(str(exc));return False
    def refresh(self):
        self.apps.clear()
        try:
            for app in self.provider():
                item=QListWidgetItem(app.name+" — "+app.package);item.setData(Qt.ItemDataRole.UserRole,app.package);self.apps.addItem(item)
            self.status.setText(_t(" applications").join(["",str(self.apps.count())]) if False else f"{self.apps.count()}"+_t(" applications"));self.empty_hint.setVisible(self.apps.count()==0);return True
        except (OSError,ValueError,subprocess.TimeoutExpired) as exc:self.status.setText(str(exc));return False
    def launch(self):
        item=self.apps.currentItem()
        if item is None:return False
        try:
            executable,args=self.planner(item.data(Qt.ItemDataRole.UserRole))
            ok,_=self.launcher(executable,list(args));self.status.setText("Launch requested" if ok else "Launch failed");return bool(ok)
        except (OSError,ValueError,subprocess.TimeoutExpired) as exc:self.status.setText(str(exc));return False
def main():
    app=QApplication(sys.argv);w=AndroidManager();window_keys.install(w);w.show();navlog.since_start("android_manager");return app.exec()
if __name__=="__main__":sys.exit(main())
