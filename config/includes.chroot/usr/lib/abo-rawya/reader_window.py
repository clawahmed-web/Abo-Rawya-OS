import sys
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QMessageBox,QPlainTextEdit
from reader import read_document
class ReaderWindow(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle("Abshdy document reader"); self.resize(560,430); self.setAcceptDrops(True)
        layout=QVBoxLayout(self); layout.addWidget(QLabel("Drop a local text document, or choose a file."))
        button=QPushButton("Choose document"); button.clicked.connect(self.choose); layout.addWidget(button)
        self.text=QPlainTextEdit(); self.text.setReadOnly(True); layout.addWidget(self.text)
    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose local document","","Text documents (*.txt *.md *.csv *.log *.json)")
        if path: self.open_path(path)
    def open_path(self,path):
        if QMessageBox.question(self,"Read local document","Allow Abshdy to read this document locally?")!=QMessageBox.StandardButton.Yes: return False
        try:
            self.text.setPlainText(read_document(path))
            return True
        except (ValueError,OSError) as exc:
            QMessageBox.warning(self,"Cannot read",str(exc))
            return False
    def dragEnterEvent(self,event):
        if event.mimeData().hasUrls() and len(event.mimeData().urls())==1 and event.mimeData().urls()[0].isLocalFile(): event.acceptProposedAction()
    def dropEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile(): self.open_path(urls[0].toLocalFile()); event.acceptProposedAction()
def main():
    app=QApplication(sys.argv); window=ReaderWindow(); window.show(); return app.exec()
if __name__=="__main__": sys.exit(main())
