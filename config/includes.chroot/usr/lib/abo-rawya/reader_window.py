import os
import stat
import sys
import time
import navlog
import window_keys
import drop_consent
import preview_confirm
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QMessageBox,QPlainTextEdit
from reader import read_document
from localization import bridge as _bridge,load_language as _load_language,apply_direction as _apply_direction,apply_font as _apply_font


def _t(text):
    return _bridge(text,_load_language())

def file_facts(path):
    """What the reader knows about a file before it opens it."""
    try: info=os.lstat(path)
    except OSError: return {"path":str(path),"kind":"missing"}
    if stat.S_ISREG(info.st_mode): kind="file"
    elif stat.S_ISLNK(info.st_mode): kind="symlink"
    elif stat.S_ISDIR(info.st_mode): kind="directory"
    elif stat.S_ISCHR(info.st_mode) or stat.S_ISBLK(info.st_mode): kind="device"
    else: kind="other"
    return {"path":str(path),"kind":kind,"size":info.st_size,
            "changed":time.strftime("%Y-%m-%d",time.localtime(info.st_mtime)),"device":info.st_dev}

def preview_line(facts):
    """The metadata line the owner sees before any contents are read."""
    if not facts.get("size") and facts.get("size")!=0: return ""
    name=facts["path"].rsplit("/",1)[-1]
    return "{} — {} bytes, changed {}. Showing this never reads the contents.".format(name,facts["size"],facts.get("changed") or "?")

class ReaderWindow(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle(_t("Abshdy document reader")); self.resize(560,430); self.setAcceptDrops(True)
        layout=QVBoxLayout(self); layout.addWidget(QLabel(_t("Drop a local text document, or choose a file.")))
        button=QPushButton(_t("Choose document")); button.clicked.connect(self.choose); layout.addWidget(button)
        self.text=QPlainTextEdit(); self.text.setReadOnly(True); self.text.setPlaceholderText(_t("No document open yet. Drop a file or press “Choose document”.")); layout.addWidget(self.text)
        _apply_font(self,_load_language());_apply_direction(self,_load_language())

    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose local document","","Text documents (*.txt *.md *.csv *.log *.json)")
        if path: self.open_path(path)
    def open_path(self,path):
        facts=file_facts(path)
        question="Allow Abshdy to read this document locally?"
        line=preview_line(facts)
        if line: question=question+"\n\n"+line
        if QMessageBox.question(self,"Read local document",question)!=QMessageBox.StandardButton.Yes: return False
        try:
            now=int(time.time())
            grant=drop_consent.answer("read",str(path),True,now)
            verdict=preview_confirm.read(facts,grant,now)
        except ValueError as exc:
            QMessageBox.warning(self,"Cannot read",str(exc)); return False
        if not verdict["allowed"]:
            QMessageBox.warning(self,"Cannot read",verdict["reason"]); return False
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
    app=QApplication(sys.argv); window=ReaderWindow(); window_keys.install(window); window.show(); navlog.since_start("reader_window"); return app.exec()
if __name__=="__main__": sys.exit(main())
