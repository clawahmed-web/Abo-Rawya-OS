import sys,shutil
from PyQt6.QtCore import QProcess,QProcessEnvironment
from launch_plan import plan
from wine_prefix import prefix_for
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QPlainTextEdit,QMessageBox
from runtime_probe import inspect
class RuntimeWindow(QWidget):
    def __init__(self):
        super().__init__();self.setWindowTitle("Rawya Universal Runtime");self.resize(550,350);self.setAcceptDrops(True)
        layout=QVBoxLayout(self);layout.addWidget(QLabel("Inspect a package before running it. No file is executed automatically."))
        choose=QPushButton("Choose application");choose.clicked.connect(self.choose);layout.addWidget(choose)
        self.details=QPlainTextEdit();self.details.setReadOnly(True);layout.addWidget(self.details)
        self.selected=None;self.process=None
        self.run_button=QPushButton('Run selected file');self.run_button.setEnabled(False);self.run_button.clicked.connect(self.launch);layout.addWidget(self.run_button)
    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose application")
        if path:self.show_report(path)
    def show_report(self,path):
        self.selected=path
        report=inspect(path); lines=[report["kind"],report["note"],""]
        lines.extend(item["id"]+": "+("tool detected" if item["available"] else "not available") for item in report["candidates"])
        try:
            p=plan(path)
            available=bool(shutil.which(p.executable))
            lines.append("Ready for confirmation" if available else "Runtime missing: "+p.executable)
        except (OSError,ValueError) as exc:
            available=False;lines.append("Not runnable: "+str(exc))
        self.run_button.setEnabled(available and (self.process is None or self.process.state()==QProcess.ProcessState.NotRunning))
        self.details.setPlainText("\n".join(lines))
    def launch(self):
        if not self.selected or (self.process is not None and self.process.state()!=QProcess.ProcessState.NotRunning):return
        try:
            p=plan(self.selected)
            if not shutil.which(p.executable):raise ValueError("Runtime is not installed: "+p.executable)
            if QMessageBox.question(self,"Confirm application execution","Run this trusted file with "+p.executable+"? Programs can access your user files. This is not a security sandbox.")!=QMessageBox.StandardButton.Yes:return
            self.process=QProcess(self)
            env=QProcessEnvironment.systemEnvironment()
            if p.executable=="wine":env.insert("WINEPREFIX",str(prefix_for(self.selected)))
            self.process.setProcessEnvironment(env)
            self.process.setProgram(p.executable);self.process.setArguments(list(p.args))
            self.process.errorOccurred.connect(lambda _:self.details.appendPlainText("Launch error: "+self.process.errorString()))
            self.process.finished.connect(lambda code,_:self.details.appendPlainText("Process exited: "+str(code)))
            self.process.start()
        except (ValueError,OSError) as exc:QMessageBox.warning(self,"Not launched",str(exc))
    def dragEnterEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile():event.acceptProposedAction()
    def dropEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile():self.show_report(urls[0].toLocalFile());event.acceptProposedAction()
def main():
    app=QApplication(sys.argv);window=RuntimeWindow();window.show();return app.exec()
if __name__=="__main__":sys.exit(main())
