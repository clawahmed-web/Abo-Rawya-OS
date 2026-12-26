import sys
import navlog
import window_keys
from localization import localize
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QPushButton,QTableWidget,QTableWidgetItem
from PyQt6.QtCore import QProcess
from developer_tools import TOOLS,availability,launch_plan
class DeveloperStudio(QWidget):
    def __init__(self,finder=None,launcher=None):
        super().__init__();self.resize(760,500);self.setWindowTitle("Rawya Developer Studio")
        from shutil import which
        self.finder=finder or which;self.launcher=launcher or QProcess.startDetached
        layout=QVBoxLayout(self);layout.addWidget(QLabel("Local development tools — installed state"))
        self.table=QTableWidget(0,4);self.table.setHorizontalHeaderLabels(["Tool","Purpose","Status","Package"])
        layout.addWidget(self.table);self.open_button=QPushButton("Launch selected");layout.addWidget(self.open_button)
        self.open_button.clicked.connect(self.open_selected)
        refresh=QPushButton("Refresh availability");refresh.clicked.connect(self.refresh);layout.addWidget(refresh)
        self.status=QLabel("Optional IDEs are not installed automatically.");layout.addWidget(self.status);self.refresh()
    def refresh(self):
        self.table.setRowCount(0)
        for name,installed in availability(self.finder).items():
            row=self.table.rowCount();self.table.insertRow(row);tool=TOOLS[name]
            for col,value in enumerate((name,tool.purpose,"Installed" if installed else "Not found",tool.package)):
                self.table.setItem(row,col,QTableWidgetItem(value))
        self.table.resizeColumnsToContents()
    def open_selected(self):
        row=self.table.currentRow()
        if row<0:return False
        try:
            exe,args=launch_plan(self.table.item(row,0).text(),self.finder)
            ok,_=self.launcher(exe,args)
            self.status.setText("Opened" if ok else "Launch failed")
            return bool(ok)
        except (ValueError,OSError,RuntimeError) as e:self.status.setText(str(e));return False
def main():
    app=QApplication(sys.argv);w=DeveloperStudio();window_keys.install(w);localize(w);w.show();navlog.since_start("developer_studio");return app.exec()
if __name__=="__main__":sys.exit(main())
