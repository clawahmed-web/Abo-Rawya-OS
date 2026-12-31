import sys
import time
import navlog
import drop_consent
import preview_confirm
from reader_window import file_facts
from PyQt6.QtCore import Qt,pyqtSignal
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QMessageBox,QListWidget,QListWidgetItem
from trash import MascotTrash
from localization import bridge as _bridge,load_language as _load_language,apply_direction as _apply_direction,apply_font as _apply_font


def _t(text):
    return _bridge(text,_load_language())
class TrashWindow(QWidget):
    def keyPressEvent(self,event):
        if event.key()==Qt.Key.Key_Escape:
            self.close();return
        super().keyPressEvent(event)

    restored=pyqtSignal(str)
    def __init__(self):
        super().__init__(); self.setWindowTitle(_t("Abshdy — Reversible Trash")); self.resize(540,370); self.setAcceptDrops(True)
        self.trash=MascotTrash()
        layout=QVBoxLayout(self); self.message=QLabel(_t("Drop a file here to feed Abshdy. You can restore it later.")); layout.addWidget(self.message)
        self.items=QListWidget(); layout.addWidget(self.items)
        choose=QPushButton(_t("Choose a file to trash")); choose.clicked.connect(self.choose); layout.addWidget(choose)
        restore=QPushButton(_t("Restore selected file")); restore.clicked.connect(self.restore); layout.addWidget(restore)
        self.reload()
        _apply_font(self,_load_language());_apply_direction(self,_load_language())

    def reload(self):
        self.items.clear()
        for token,path in self.trash.entries():
            item=QListWidgetItem(path); item.setData(Qt.ItemDataRole.UserRole,token); self.items.addItem(item)
    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose file")
        if path:self.feed(path)
    def feed(self,path):
        facts=file_facts(path)
        ask=preview_confirm.request_delete(facts)
        question="Move this file to Abshdy's reversible trash?\n{}\n\n{}".format(path,ask["reason"])
        if QMessageBox.question(self,"Move to reversible trash",question)!=QMessageBox.StandardButton.Yes:return False
        try:
            now=int(time.time())
            grant=drop_consent.answer("delete",str(path),True,now)
            verdict=preview_confirm.confirm_delete(facts,grant,now)
        except ValueError as exc:
            self.message.setText(str(exc));return False
        if not verdict["deleted"]:
            self.message.setText(verdict["reason"]);return False
        try:
            self.trash.move(path); self.message.setText("Nom nom! File safely stored. Restore it below."); self.reload()
            return True
        except (OSError,ValueError) as exc:
            QMessageBox.warning(self,"Not moved",str(exc))
            return False
    def restore(self):
        item=self.items.currentItem()
        if not item:return False
        try:
            path=self.trash.restore(item.data(Qt.ItemDataRole.UserRole)); self.message.setText(f"Restored: {path.name}"); self.reload();self.restored.emit(str(path));return True
        except (OSError,ValueError) as exc: QMessageBox.warning(self,"Not restored",str(exc));return False
    def dragEnterEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile():event.acceptProposedAction()
    def dropEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile():self.feed(urls[0].toLocalFile());event.acceptProposedAction()
def main():
    app=QApplication(sys.argv); window=TrashWindow(); window.show();navlog.since_start("trash_window");return app.exec()
if __name__=="__main__":sys.exit(main())
