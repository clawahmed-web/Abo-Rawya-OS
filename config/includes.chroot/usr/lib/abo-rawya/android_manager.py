import sys,subprocess
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QListWidget,QListWidgetItem,QPushButton
from PyQt6.QtCore import Qt,QProcess
from android_session import list_apps,app_launch_plan
class AndroidManager(QWidget):
    def __init__(self,provider=list_apps,planner=app_launch_plan,launcher=None):
        super().__init__();self.provider=provider;self.planner=planner;self.launcher=launcher or QProcess.startDetached
        self.setWindowTitle("Rawya — Android applications");self.resize(480,420)
        layout=QVBoxLayout(self)
        refresh=QPushButton("Refresh installed apps");refresh.clicked.connect(self.refresh);layout.addWidget(refresh)
        self.apps=QListWidget();layout.addWidget(self.apps)
        self.open_button=QPushButton("Launch selected");self.open_button.clicked.connect(self.launch);layout.addWidget(self.open_button)
        self.status=QLabel("Select Refresh to query the configured session.");self.status.setWordWrap(True);layout.addWidget(self.status)
    def refresh(self):
        self.apps.clear()
        try:
            for app in self.provider():
                item=QListWidgetItem(app.name+" — "+app.package);item.setData(Qt.ItemDataRole.UserRole,app.package);self.apps.addItem(item)
            self.status.setText(f"{self.apps.count()} applications");return True
        except (OSError,ValueError,subprocess.TimeoutExpired) as exc:self.status.setText(str(exc));return False
    def launch(self):
        item=self.apps.currentItem()
        if item is None:return False
        try:
            executable,args=self.planner(item.data(Qt.ItemDataRole.UserRole))
            ok,_=self.launcher(executable,list(args));self.status.setText("Launch requested" if ok else "Launch failed");return bool(ok)
        except (OSError,ValueError,subprocess.TimeoutExpired) as exc:self.status.setText(str(exc));return False
def main():
    app=QApplication(sys.argv);w=AndroidManager();w.show();return app.exec()
if __name__=="__main__":sys.exit(main())
