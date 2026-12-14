"""Native desktop hub; KDE remains the session compositor."""
import sys
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import QProcess
from PyQt6.QtGui import QIcon

APPS = {"Files": "dolphin", "Browser": "firefox-esr", "Settings": "systemsettings"}

class Hub(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Abo Rawya — Workspace")
        self.resize(640, 320)
        self.setStyleSheet("QWidget {background:#19233f;color:#eff4ff;font-size:15px;} QPushButton {background:#5147ab;border-radius:14px;padding:18px;} QPushButton:hover {background:#6976d7;}")
        layout = QVBoxLayout(self)
        title = QLabel("Abo Rawya OS")
        title.setStyleSheet("font-size:32px;font-weight:bold;")
        layout.addWidget(title)
        layout.addWidget(QLabel("Your personal workspace"))
        row = QHBoxLayout()
        for label, executable in APPS.items():
            button = QPushButton(label)
            button.clicked.connect(lambda _checked=False, program=executable: self.launch(program))
            row.addWidget(button)
        layout.addLayout(row)
        self.status = QLabel("Ready")
        layout.addWidget(self.status)
        layout.addStretch()
    def launch(self, program):
        ok, _pid = QProcess.startDetached(program, [])
        self.status.setText("Opened " + program if ok else "Application unavailable: " + program)

def main():
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon("/usr/share/pixmaps/abo-rawya.svg"))
    hub = Hub()
    hub.show()
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())
