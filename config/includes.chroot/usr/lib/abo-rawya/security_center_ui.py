"""The Security Center window: one screen that shows the report and never acts.

The window shows what `security_center.collect` found - services, antivirus rule
age, firewall state and the last successful update - and puts a reason beside
every line. It is a reader: it has no button that starts, stops or reloads a
service, changes a firewall rule, downloads signatures or installs anything. The
only control is "Check again", which re-reads the same files.

The collector is injected so the window can be tested without touching the real
machine; `default_collector` is the one the desktop entry passes in.
"""
import sys
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QFrame, QGroupBox, QHBoxLayout, QLabel,
                             QPushButton, QScrollArea, QVBoxLayout, QWidget)

import security_center

UNITS_DIR = "/etc/systemd/system"
SIGNATURE_FILES = ("daily.cvd", "main.cvd", "bytecode.cvd")
SIGNATURE_DIR = "/var/lib/clamav"
UFW_CONF = "/etc/ufw/ufw.conf"
UPDATE_LOG = "/var/log/apt/history.log"
MAX_CONF_BYTES = 16 * 1024

COPY = {
    "en": {
        "title": "Security Center",
        "intro": "Read-only summary. Nothing on this screen changes the machine.",
        "check": "Check again",
        "close": "Close",
        "services": "Services",
        "antivirus": "Antivirus rules",
        "firewall": "Firewall",
        "updates": "Last update",
        "ok": "In order",
        "attention": "Needs attention",
        "unknown": "Unknown",
        "refreshed": "Report re-read from the same files.",
        "no-reason": "No reason was recorded.",
    },
    "ar": {
        "title": "مركز الأمان",
        "intro": "ملخص للقراءة بس. مفيش حاجة في الشاشة دي بتغيّر الجهاز.",
        "check": "افحص تاني",
        "close": "اقفل",
        "services": "الخدمات",
        "antivirus": "قواعد مضاد الفيروسات",
        "firewall": "الجدار الناري",
        "updates": "آخر تحديث",
        "ok": "سليم",
        "attention": "محتاج انتباه",
        "unknown": "مش معروف",
        "refreshed": "التقرير اتقرأ تاني من نفس الملفات.",
        "no-reason": "مفيش سبب متسجل.",
    },
}

SECTION_ORDER = ("services", "antivirus", "firewall", "updates")

# ufw writes its policies as DROP and ACCEPT; the firewall reader speaks deny and allow.
POLICY_WORDS = {"drop": "deny", "deny": "deny", "reject": "reject",
                "accept": "allow", "allow": "allow"}


def ufw_conf_to_status_text(text):
    """Turn /etc/ufw/ufw.conf into the status text the firewall reader understands."""
    if not isinstance(text, str):
        raise ValueError("the ufw configuration must be text")
    if len(text.encode("utf-8")) > MAX_CONF_BYTES:
        raise ValueError("the ufw configuration exceeds the size limit")
    enabled = None
    incoming = None
    outgoing = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().upper()
        value = value.strip().strip('"').strip("'").lower()
        if key == "ENABLED":
            enabled = value
        elif key == "DEFAULT_INPUT_POLICY":
            incoming = POLICY_WORDS.get(value)
        elif key == "DEFAULT_OUTPUT_POLICY":
            outgoing = POLICY_WORDS.get(value)
    if enabled is None:
        return ""
    if enabled != "yes":
        return "Status: inactive"
    if incoming is None:
        return "Status: active"
    if outgoing is None:
        return "Status: active\nDefault: {} (incoming)".format(incoming)
    return "Status: active\nDefault: {} (incoming), {} (outgoing)".format(incoming, outgoing)


def _read_text(path):
    """Read one small text file; return an empty string when it cannot be read."""
    target = Path(path)
    try:
        if target.is_symlink() or not target.is_file():
            return ""
        data = target.read_bytes()
    except OSError:
        return ""
    if len(data) > MAX_CONF_BYTES:
        return ""
    return data.decode("utf-8", "replace")


def default_collector(now=None):
    """Read the four real sources on this machine and return the report."""
    signatures = [Path(SIGNATURE_DIR) / name for name in SIGNATURE_FILES]
    return security_center.collect(
        units_dir=UNITS_DIR,
        signature_paths=[path for path in signatures if path.is_file()],
        firewall_text=ufw_conf_to_status_text(_read_text(UFW_CONF)),
        update_marker=UPDATE_LOG if Path(UPDATE_LOG).is_file() else None,
        now=now)


class SecurityCenterDialog(QDialog):
    """The read-only window; it shows a report and can re-read it."""

    def __init__(self, collector=None, language="en", parent=None):
        super().__init__(parent)
        self.language = language if language in COPY else "en"
        self.copy = COPY[self.language]
        self.collector = collector or default_collector
        self.report = None
        self.section_labels = {}
        self.reason_labels = {}
        self.headline = None
        if self.language == "ar":
            self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self._build()
        self.refresh()

    def _build(self):
        self.setWindowTitle(self.copy["title"])
        outer = QVBoxLayout(self)
        intro = QLabel(self.copy["intro"])
        intro.setWordWrap(True)
        outer.addWidget(intro)
        self.headline = QLabel("")
        self.headline.setWordWrap(True)
        self.headline.setObjectName("security-headline")
        outer.addWidget(self.headline)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        self.body_layout = QVBoxLayout(body)
        for key in SECTION_ORDER:
            box = QGroupBox(self.copy[key])
            box_layout = QVBoxLayout(box)
            state = QLabel("")
            state.setWordWrap(True)
            state.setObjectName("security-state-{}".format(key))
            reasons = QLabel("")
            reasons.setWordWrap(True)
            reasons.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            reasons.setObjectName("security-reasons-{}".format(key))
            box_layout.addWidget(state)
            box_layout.addWidget(reasons)
            self.body_layout.addWidget(box)
            self.section_labels[key] = state
            self.reason_labels[key] = reasons
        self.body_layout.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll, 1)
        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.check_button = QPushButton(self.copy["check"])
        self.check_button.clicked.connect(self.refresh)
        self.close_button = QPushButton(self.copy["close"])
        self.close_button.clicked.connect(self.reject)
        buttons.addWidget(self.check_button)
        buttons.addWidget(self.close_button)
        outer.addLayout(buttons)

    def refresh(self):
        """Read the report again from the injected collector and redraw the window."""
        self.report = self.collector()
        headline = security_center.describe_report(self.report)
        self.headline.setText(headline)
        sections = self.report["sections"]
        for key in SECTION_ORDER:
            section = sections[key]
            state = section["state"]
            self.section_labels[key].setText(self.copy.get(state, state))
            reasons = section.get("reasons") or [self.copy["no-reason"]]
            self.reason_labels[key].setText("\n".join("• " + str(item) for item in reasons))
        return self.report

    def states(self):
        """The state of every section, in the order the window shows them."""
        return {key: self.report["sections"][key]["state"] for key in SECTION_ORDER}


def open_security_center(language="en", parent=None):
    """Build the window; the caller decides whether to show it."""
    return SecurityCenterDialog(collector=default_collector, language=language, parent=parent)


def main(argv=None):
    """Show the window on its own, for a manual check."""
    from PyQt6.QtWidgets import QApplication
    app = QApplication(argv if argv is not None else sys.argv)
    dialog = open_security_center()
    dialog.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
