"""Illustrative comparison cards and explicit live file-manager preview."""
from pathlib import Path
from PyQt6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QFrame,QGridLayout
from PyQt6.QtCore import Qt,QProcess
from file_manager import launch_plan


class ManagerPreview(QWidget):
    def __init__(self,manager,installed,*,launcher=None):
        super().__init__()
        if manager not in ("dolphin","nemo"):raise ValueError("Unknown file manager")
        self.manager=manager;self.launcher=launcher or QProcess.startDetached
        self.setAccessibleName(manager+" illustrative preview")
        layout=QVBoxLayout(self)
        title=QLabel("Dolphin — KDE" if manager=="dolphin" else "Nemo — traditional browsing")
        title.setStyleSheet("font-weight:bold;font-size:15px");layout.addWidget(title)
        frame=QFrame();frame.setStyleSheet("QFrame{background:#243248;border:1px solid #64748b;border-radius:5px;} QLabel{color:#eef2ff;border:0;padding:3px;}");layout.addWidget(frame)
        body=QVBoxLayout(frame)
        toolbar=QLabel("‹   ›   ↑   Home / Documents")
        body.addWidget(toolbar)
        columns=QHBoxLayout();body.addLayout(columns)
        side=QLabel("PLACES\n\nHome\nDocuments\nDownloads\nTrash")
        side.setAlignment(Qt.AlignmentFlag.AlignTop);columns.addWidget(side)
        panel=QWidget();grid=QGridLayout(panel)
        if manager=="dolphin":
            for i,name in enumerate(("▰  Work","▰  Photos","▰  Music","▰  Projects")):
                grid.addWidget(QLabel(name),i//2,i%2)
            panel.setToolTip("Illustration of icon view and places panel")
        else:
            for i,name in enumerate(("▰  Work","▰  Photos","▰  Music","▰  Projects")):
                grid.addWidget(QLabel(name),i,0);grid.addWidget(QLabel("Folder"),i,1)
            panel.setToolTip("Illustration of detailed list view")
        columns.addWidget(panel,1)
        caption=QLabel("Illustrative layout only — not a screenshot. Both apps support multiple views.")
        caption.setWordWrap(True);layout.addWidget(caption)
        self.preview_button=QPushButton("Open actual "+manager.title()+" (Home)")
        self.preview_button.setEnabled(installed)
        self.preview_button.clicked.connect(self.open_preview);layout.addWidget(self.preview_button)
        self.status=QLabel("" if installed else "Not installed");self.status.setWordWrap(True);layout.addWidget(self.status)

    def open_preview(self):
        if not self.preview_button.isEnabled():return False
        try:
            program,args=launch_plan(self.manager,Path.home())
            ok,_=self.launcher(program,list(args))
            self.status.setText("Preview requested; default unchanged." if ok else "Unable to open preview.")
            return bool(ok)
        except (OSError,RuntimeError,ValueError) as exc:
            self.status.setText(str(exc));return False
