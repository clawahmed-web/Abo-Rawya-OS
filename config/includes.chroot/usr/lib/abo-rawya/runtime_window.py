import sys
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QPlainTextEdit
from runtime_probe import inspect
class RuntimeWindow(QWidget):
    def __init__(self):
        super().__init__();self.setWindowTitle("Rawya Universal Runtime");self.resize(550,350);self.setAcceptDrops(True)
        layout=QVBoxLayout(self);layout.addWidget(QLabel("Inspect a package before running it. No file is executed automatically."))
        choose=QPushButton("Choose application");choose.clicked.connect(self.choose);layout.addWidget(choose)
        self.details=QPlainTextEdit();self.details.setReadOnly(True);layout.addWidget(self.details)
    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose application")
        if path:self.show_report(path)
    def show_report(self,path):
        report=inspect(path); lines=[report["kind"],report["note"],""]
        lines.extend(item["id"]+": "+("tool detected" if item["available"] else "not available") for item in report["candidates"])
        self.details.setPlainText("\n".join(lines))
    def dragEnterEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile():event.acceptProposedAction()
    def dropEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile():self.show_report(urls[0].toLocalFile());event.acceptProposedAction()
def main():
    app=QApplication(sys.argv);window=RuntimeWindow();window.show();return app.exec()
if __name__=="__main__":sys.exit(main())
