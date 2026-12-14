"""Native desktop hub; KDE remains the session compositor."""
import sys
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QGridLayout, QLabel, QPushButton
from PyQt6.QtCore import QProcess
from PyQt6.QtGui import QIcon

ROOT = Path(__file__).resolve().parent
APPS = {
    "Files": ("dolphin", ()),
    "Browser": ("firefox-esr", ()),
    "System Settings": ("systemsettings", ()),
    "Top Bubble": (sys.executable, (str(ROOT / "bubble.py"),)),
    "Abshdy Mascot": (sys.executable, (str(ROOT / "mascot.py"),)),
    "Mascot Studio": (sys.executable, (str(ROOT / "mascot_studio.py"),)),
    "Mascot Playground": (sys.executable, (str(ROOT / "playground.py"),)),
    "Document Reader": (sys.executable, (str(ROOT / "reader_window.py"),)),
    "Reversible Trash": (sys.executable, (str(ROOT / "trash_window.py"),)),
    "Developer Studio": (sys.executable, (str(ROOT / "developer_studio.py"),)),
    "Behavior Studio": (sys.executable, (str(ROOT / "behavior_studio.py"),)),
    "Design Studio": (sys.executable, (str(ROOT / "settings.py"),)),
    "Universal Runtime": (sys.executable, (str(ROOT / "runtime_window.py"),)),
}

class Hub(QWidget):
    def __init__(self, launcher=None):
        super().__init__()
        self.launcher = launcher or QProcess.startDetached
        self.setWindowTitle("Abo Rawya — Workspace")
        self.resize(760, 510)
        self.setStyleSheet("QWidget {background:#19233f;color:#eff4ff;font-size:15px;} QPushButton {background:#5147ab;border-radius:14px;padding:18px;} QPushButton:hover {background:#6976d7;}")
        layout = QVBoxLayout(self)
        title = QLabel("Abo Rawya OS")
        title.setStyleSheet("font-size:32px;font-weight:bold;")
        layout.addWidget(title)
        layout.addWidget(QLabel("Your personal workspace"))
        grid = QGridLayout()
        self.buttons = {}
        for index, (label, (program, arguments)) in enumerate(APPS.items()):
            button = QPushButton(label)
            button.setAccessibleName(label)
            button.clicked.connect(lambda _checked=False, name=label, exe=program, args=arguments: self.launch(name, exe, args))
            self.buttons[label] = button
            grid.addWidget(button, index // 3, index % 3)
        layout.addLayout(grid)
        self.status = QLabel("Ready")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        layout.addStretch()

    def launch(self, label, program, arguments=()):
        try:
            ok, _pid = self.launcher(program, list(arguments))
        except (OSError, RuntimeError) as error:
            self.status.setText(f"Could not open {label}: {error}")
            return False
        self.status.setText("Opened " + label if ok else "Application unavailable: " + label)
        return bool(ok)

def main():
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon("/usr/share/pixmaps/abo-rawya.svg"))
    hub = Hub()
    hub.show()
    return app.exec()

if __name__ == "__main__":
    sys.exit(main())
