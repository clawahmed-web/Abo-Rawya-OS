"""No window on this desktop names itself after the file that opened it.

The desktop opens its windows from scripts run as
`python3 /usr/lib/abo-rawya/<file>.py`. A window that never sets a title takes
Qt's default, and the owner reads `first_boot_launch.py` in the title bar of his
own operating system - which is what the first published boot screenshot showed.

The audit walks the launchers the image actually ships (`autostart` entries and
menu entries), so a launcher added later is covered without anyone remembering
this test, and it reads the source rather than a list kept by hand.
"""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHIPPED = ROOT / "config/includes.chroot"
LIB = SHIPPED / "usr/lib/abo-rawya"
AUTOSTART = SHIPPED / "etc/xdg/autostart"
APPLICATIONS = SHIPPED / "usr/share/applications"

sys.path.insert(0, str(LIB))
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import window_title  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
    HAVE_QT = True
except ModuleNotFoundError:
    HAVE_QT = False

# Windows the desktop opens from code rather than from a launcher file. The
# installer is opened by the setup flow, the update window by the login start.
OPENED_BY_CODE = ("install_window", "update_decision_window", "first_boot_window")

TITLE_CALLS = ("setWindowTitle(", "window_title.apply(")
# A title call only counts in a module that actually builds a window. Otherwise a
# shared helper that titles whatever widget it is handed (the interface translator
# does exactly that) would answer for every window that merely imports it.
BUILD_CALL = re.compile(r"([A-Za-z_]\w*)\.build\(")
WINDOW_CLASS = re.compile(r"class\s+\w+\s*\(([^)]*)\b(QMainWindow|QDialog|QWidget|QWizard)\b")
WINDOW_CONSTRUCTION = ("QWidget()", "QMainWindow(", "QDialog(", "QWizard(")
NOT_A_WINDOW = ("window_title", "localization")


def builds_a_window(text):
    """Whether this source builds a window at all, as a class or as an object."""
    return bool(WINDOW_CLASS.search(text)) or any(call in text for call in WINDOW_CONSTRUCTION)


def titles_its_own_window(module, library=None):
    """Whether this module builds a window and gives it a title."""
    library = LIB if library is None else library
    path = library / (module + ".py")
    if module in NOT_A_WINDOW or not path.exists():
        return False
    text = path.read_text(encoding="utf-8", errors="replace")
    return builds_a_window(text) and any(call in text for call in TITLE_CALLS)


def shown_by(module, library=None):
    """The window modules a launcher shows, read from the `build(` calls it makes."""
    library = LIB if library is None else library
    path = library / (module + ".py")
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8", errors="replace")
    shown = []
    for name in sorted(set(BUILD_CALL.findall(text))):
        other = library / (name + ".py")
        if not other.exists():
            continue
        # Only a window can answer for a window. A launcher also builds flows and
        # states with the same verb - the installer builds its flow, then its
        # window - and counting a flow as an untitled window fails a launcher that
        # titles the one window it opens.
        if builds_a_window(other.read_text(encoding="utf-8", errors="replace")):
            shown.append(name)
    return shown


def launcher_problem(module, library=None):
    """Why this launcher would show a file name, or None when it names its window.

    A launcher passes when it titles its own window, or when every window it hands
    the screen to is titled. An unrelated window module that happens to sit in the
    same import graph does not answer for it - that is how the first version of this
    audit passed a launcher whose window had no title at all.
    """
    library = LIB if library is None else library
    if titles_its_own_window(module, library):
        return None
    shown = shown_by(module, library)
    untitled = [name for name in shown if not titles_its_own_window(name, library)]
    if shown and not untitled:
        return None
    return "no titled window: %s" % (", ".join(untitled) if untitled else "none shown")


def launched_modules(folder=None):
    """`module name -> the launcher file that starts it`, for python window launchers."""
    folder = AUTOSTART if folder is None else folder
    found = {}
    for entry in sorted(folder.glob("*.desktop")):
        for line in entry.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.startswith("Exec="):
                continue
            for part in line.split():
                if part.endswith(".py") and "/usr/lib/abo-rawya/" in part:
                    found[Path(part).stem] = entry.name
    return found


def untitled_launchers(folders, library):
    """The launchers that would show a file name. Empty means the image is clean."""
    broken = {}
    for folder in folders:
        for module, entry in launched_modules(folder).items():
            if not (library / (module + ".py")).exists():
                continue
            problem = launcher_problem(module, library)
            if problem:
                broken[module] = entry
    return broken


class EveryLauncherNamesItsWindow(unittest.TestCase):
    def test_the_launchers_the_image_ships_all_set_a_title(self):
        self.assertEqual(untitled_launchers([AUTOSTART, APPLICATIONS], LIB), {})

    def test_the_windows_opened_by_code_set_a_title(self):
        self.assertEqual([name for name in OPENED_BY_CODE
                          if not titles_its_own_window(name)], [])

    def test_no_launcher_entry_is_named_after_a_file(self):
        for folder in (AUTOSTART, APPLICATIONS):
            for entry in sorted(folder.glob("*.desktop")):
                for line in entry.read_text(encoding="utf-8", errors="replace").splitlines():
                    if line.startswith(("Name=", "Name[ar]=")):
                        self.assertNotIn(".py", line, entry.name)
                        self.assertNotIn("_", line, entry.name)

    def test_the_audit_finds_a_launcher_that_names_itself_after_a_file(self):
        # The check has to be able to fail, or it proves nothing: a small tree with
        # one launcher whose window never sets a title must come back reported.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            library = root / "lib"
            library.mkdir()
            (library / "quiet_window.py").write_text(
                "from PyQt6.QtWidgets import QWidget\n"
                "def build():\n    return QWidget()\n", encoding="utf-8")
            launchers = root / "autostart"
            launchers.mkdir()
            (launchers / "quiet.desktop").write_text(
                "[Desktop Entry]\nType=Application\nName=Quiet\n"
                "Exec=/usr/bin/python3 /usr/lib/abo-rawya/quiet_window.py\n",
                encoding="utf-8")
            self.assertEqual(untitled_launchers([launchers], library),
                             {"quiet_window": "quiet.desktop"})


    def test_a_builder_that_is_not_a_window_does_not_answer_for_one(self):
        # The same audit has to keep its bite: a launcher that builds a flow and an
        # untitled window is still reported, and one that builds a flow and a titled
        # window is not.
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            library = root / "lib"
            library.mkdir()
            (library / "a_flow.py").write_text(
                "def build():\n    return {'steps': []}\n", encoding="utf-8")
            (library / "quiet_window.py").write_text(
                "from PyQt6.QtWidgets import QWidget\n"
                "import a_flow\n"
                "def build():\n    a_flow.build()\n    return QWidget()\n",
                encoding="utf-8")
            (library / "loud_window.py").write_text(
                "from PyQt6.QtWidgets import QWidget\n"
                "import a_flow\n"
                "def build():\n    a_flow.build()\n"
                "    w = QWidget()\n    w.setWindowTitle('Abo Rawya OS')\n    return w\n",
                encoding="utf-8")
            launchers = root / "autostart"
            launchers.mkdir()
            for module in ("quiet_window", "loud_window"):
                (launchers / (module + ".desktop")).write_text(
                    "[Desktop Entry]\nType=Application\nName=Thing\n"
                    "Exec=/usr/bin/python3 /usr/lib/abo-rawya/%s.py\n" % module,
                    encoding="utf-8")
            self.assertEqual(untitled_launchers([launchers], library),
                             {"quiet_window": "quiet_window.desktop"})

class TheTitleSaysWhatTheWindowIs(unittest.TestCase):
    def test_the_product_name_is_the_one_the_image_registers(self):
        release = (SHIPPED / "usr/share/abo-rawya/os-release").read_text(encoding="utf-8")
        registered = re.search(r'^NAME="([^"]+)"', release, re.M).group(1)
        self.assertEqual(window_title.name("en"), registered)

    def test_a_page_is_named_after_itself(self):
        self.assertEqual(window_title.title(window_title.FIRST_START, "en"),
                         "Abo Rawya OS — First start")
        self.assertEqual(window_title.title(window_title.FIRST_START, "ar"),
                         "أبو راوي أو إس — البداية الأولى")
        self.assertEqual(window_title.title(None, "en"), "Abo Rawya OS")

    def test_no_title_carries_a_file_name(self):
        for language in ("en", "ar"):
            for page in (None, window_title.FIRST_START, window_title.INSTALL,
                         window_title.UPDATE):
                title = window_title.title(page, language)
                self.assertNotIn(".py", title)
                self.assertNotIn("python", title.lower())


@unittest.skipUnless(HAVE_QT, "PyQt6 is not installed here")
class TheWindowsShowTheTitle(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])

    def test_the_first_start_window_names_itself_in_the_chosen_language(self):
        import first_boot
        import first_boot_window
        for language, expected in (("ar", "أبو راوي أو إس — البداية الأولى"),
                                   ("en", "Abo Rawya OS — First start")):
            window = first_boot_window.build(first_boot.Setup({}), language=language)
            try:
                self.assertEqual(window.windowTitle(), expected)
            finally:
                window.close()

    def test_the_installer_window_names_itself(self):
        import install_flow
        import install_window
        flow = install_flow.build(
            inventory=[{"path": "/dev/nvme0n1", "size_bytes": 500_000_000_000,
                        "protected": False}],
            request={"action": "partition", "device": "/dev/nvme0n1",
                     "chosen_device": "/dev/nvme0n1", "system_disk": False,
                     "other_system": False, "words": "I understand"},
            profile_document={"schema_version": 1, "name": "Ahmed", "language": "en",
                              "selection": ["everyday"], "created_at": 1767225600},
            preflight_state={"power": {"source": "ac", "battery_percent": 100},
                             "storage": {"free_bytes": 900_000_000_000,
                                         "required_bytes": 32_000_000_000},
                             "backup": {"verified": True, "age_days": 1},
                             "firmware": {"mode": "uefi", "secure_boot": False}},
            storage_summary={"state": "ok", "reason": "", "snapshots": [{"id": "s1"}]},
            driver_summary={"device_count": 4, "unbound_count": 0, "unbound": []},
            language="en")
        for language, expected in ((None, "Abo Rawya OS — Install"),
                                   ("ar", "أبو راوي أو إس — التثبيت")):
            window = install_window.build(flow, language=language)
            try:
                self.assertEqual(window.windowTitle(), expected)
            finally:
                window.close()

    def test_the_application_names_itself(self):
        # The display name is deliberately not set: Qt on X11 appends it to every
        # window title, which doubled the product name. p530 holds that line.
        window_title.identify(self.app, "en")
        self.assertEqual(self.app.applicationName(), "abo-rawya")


if __name__ == "__main__":
    unittest.main()
