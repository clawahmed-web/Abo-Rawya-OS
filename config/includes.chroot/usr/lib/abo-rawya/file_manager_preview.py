"""Illustrative comparison cards and explicit live file-manager preview."""
from pathlib import Path
from PyQt6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QFrame,QGridLayout
from PyQt6.QtCore import Qt,QProcess
from file_manager import launch_plan
from localization import bridge as _bridge, load_language as _load_language, apply_font as _apply_font


def _t(text):
    return _bridge(text,_load_language())


class ManagerPreview(QWidget):
    def __init__(self,manager,installed,*,launcher=None):
        super().__init__()
        if manager not in ("dolphin","nemo"):raise ValueError("Unknown file manager")
        self.manager=manager;self.launcher=launcher or QProcess.startDetached
        self.setAccessibleName(manager+" illustrative preview")
        self.language=_load_language()
        layout=QVBoxLayout(self)
        title=QLabel(_t("Dolphin — KDE") if manager=="dolphin" else _t("Nemo — traditional browsing"))
        title.setStyleSheet("font-weight:bold;font-size:15px");layout.addWidget(title)
        frame=QFrame();frame.setStyleSheet("QFrame{background:#243248;border:1px solid #64748b;border-radius:5px;} QLabel{color:#eef2ff;border:0;padding:3px;}");layout.addWidget(frame)
        body=QVBoxLayout(frame)
        toolbar=QLabel(_t("‹   ›   ↑   Home / Documents"))
        body.addWidget(toolbar)
        columns=QHBoxLayout();body.addLayout(columns)
        side=QLabel("\n".join(_t(part) for part in ("PLACES","","Home","Documents","Downloads","Trash")))
        side.setAlignment(Qt.AlignmentFlag.AlignTop);columns.addWidget(side)
        panel=QWidget();grid=QGridLayout(panel)
        if manager=="dolphin":
            for i,name in enumerate((_t("▰  Work"),_t("▰  Photos"),_t("▰  Music"),_t("▰  Projects"))):
                grid.addWidget(QLabel(name),i//2,i%2)
            panel.setToolTip("Illustration of icon view and places panel")
        else:
            for i,name in enumerate((_t("▰  Work"),_t("▰  Photos"),_t("▰  Music"),_t("▰  Projects"))):
                grid.addWidget(QLabel(name),i,0);grid.addWidget(QLabel("Folder"),i,1)
            panel.setToolTip("Illustration of detailed list view")
        columns.addWidget(panel,1)
        caption=QLabel(_t("Illustrative layout only — not a screenshot. Both apps support multiple views."))
        caption.setWordWrap(True);layout.addWidget(caption)
        self.preview_button=QPushButton(_t("Open actual Dolphin (Home)") if manager=="dolphin" else _t("Open actual Nemo (Home)"))
        self.preview_button.setEnabled(installed)
        self.preview_button.clicked.connect(self.open_preview);layout.addWidget(self.preview_button)
        self.status=QLabel("" if installed else _t("Not installed"));self.status.setWordWrap(True);layout.addWidget(self.status)
        _apply_font(self,self.language)

    def open_preview(self):
        if not self.preview_button.isEnabled():return False
        try:
            program,args=launch_plan(self.manager,Path.home())
            ok,_=self.launcher(program,list(args))
            self.status.setText("Preview requested; default unchanged." if ok else "Unable to open preview.")
            return bool(ok)
        except (OSError,RuntimeError,ValueError) as exc:
            self.status.setText(str(exc));return False
