import sys
import navlog
import window_keys
from localization import localize,bridge as _bridge,load_language
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QPushButton,QTableWidget,QTableWidgetItem,QHeaderView
from PyQt6.QtCore import QProcess,Qt
import activity_log
from developer_tools import TOOLS,availability,launch_plan


def _t(text):
    """The interface language's word for this text, or the text itself."""
    return _bridge(text, load_language())
class DeveloperStudio(QWidget):
    def __init__(self,finder=None,launcher=None):
        super().__init__();self.resize(760,500);self.setWindowTitle("Rawya Developer Studio")
        from shutil import which
        self.finder=finder or which;self.launcher=launcher or QProcess.startDetached
        layout=QVBoxLayout(self);layout.addWidget(QLabel("Local development tools — installed state"))
        self.table=QTableWidget(0,4)
        # The headers are not widgets, so `localize()` never reaches them: they are
        # translated here, and the columns are sized so a word is never cut.
        self.table.setHorizontalHeaderLabels([_t("Tool"),_t("Purpose"),_t("Status"),_t("Package")])
        header=self.table.horizontalHeader()
        header.setSectionResizeMode(0,QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(2,QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3,QHeaderView.ResizeMode.ResizeToContents)
        self.table.setWordWrap(False)
        layout.addWidget(self.table);self.open_button=QPushButton("Launch selected");layout.addWidget(self.open_button)
        self.open_button.clicked.connect(self.open_selected)
        refresh=QPushButton("Refresh availability");refresh.clicked.connect(self.refresh);layout.addWidget(refresh)
        self.status=QLabel("Optional IDEs are not installed automatically.");layout.addWidget(self.status);self.refresh()
    def refresh(self):
        self.table.setRowCount(0)
        for name,installed in availability(self.finder).items():
            row=self.table.rowCount();self.table.insertRow(row);tool=TOOLS[name]
            status=_t("Installed") if installed else _t("Not found")
            for col,value in enumerate((name,_t(tool.purpose),status,_t(tool.package))):
                # A Latin value inside an Arabic row is isolated, or "C++" is drawn
                # "++C" and "g++" "+g": the row reads right to left and the value does not.
                shown=activity_log.isolate(value) if col in (0,1,3) else value
                item=QTableWidgetItem(shown)
                # A package name and a command are Latin inside an Arabic table: they
                # keep their own side, and the whole text is in the tooltip so a long
                # one is readable even when the column is narrow.
                if col in (0,3):
                    item.setTextAlignment(int(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter))
                item.setToolTip(value)
                if col == 0:
                    # The shown text is isolated for the row's direction; the name the
                    # code launches is the raw one, kept where no bidi mark can reach it.
                    item.setData(Qt.ItemDataRole.UserRole, value)
                self.table.setItem(row,col,item)
        self._fit_rows()

    def _fit_rows(self):
        """The table is as tall as its rows, so the last one is not half hidden.

        Past twelve rows the table stops growing and scrolls instead: a window taller
        than the screen would put its own buttons out of reach.
        """
        rows=min(self.table.rowCount(),12)
        header=self.table.horizontalHeader().height()
        each=self.table.verticalHeader().defaultSectionSize()
        self.table.setMinimumHeight(header+rows*each+2*self.table.frameWidth())
    def open_selected(self):
        row=self.table.currentRow()
        if row<0:return False
        try:
            item=self.table.item(row,0)
            name=item.data(Qt.ItemDataRole.UserRole) or item.text()
            exe,args=launch_plan(name,self.finder)
            ok,_=self.launcher(exe,args)
            self.status.setText("Opened" if ok else "Launch failed")
            return bool(ok)
        except (ValueError,OSError,RuntimeError) as e:self.status.setText(str(e));return False
def main():
    app=QApplication(sys.argv);w=DeveloperStudio();window_keys.install(w);localize(w);w.show();navlog.since_start("developer_studio");return app.exec()
if __name__=="__main__":sys.exit(main())
