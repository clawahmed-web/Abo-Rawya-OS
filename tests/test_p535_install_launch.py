"""p535: the installer has one door, it opens the window, and it writes nothing.

The window, the guard and the write already have their own tests. What is tested
here is the thing that was missing and that a person will actually start: the
launcher. Three questions, and each of them is a way the installer could be wrong:

* Does it open the window at all, on the disk question, with nothing chosen?
* Does opening it run anything? A recorder is handed in as the runner and it must
  stay empty unless the owner confirms a write inside the window.
* Can the window get a runner it was not given? It cannot: `install_launch` builds
  no runner and imports no subprocess, and the script that starts it execs python
  on the module and does nothing else.
"""
import ast
import os
import pathlib
import sys
import unittest

HAVE_QT = True
try:
    import PyQt6.QtWidgets  # noqa: F401
except Exception:  # pragma: no cover - the no-Qt runner
    HAVE_QT = False

HERE = pathlib.Path(__file__).resolve().parent
LIB = HERE.parent / "config" / "includes.chroot" / "usr" / "lib" / "abo-rawya"
sys.path.insert(0, str(LIB))

import install_launch  # noqa: E402
ENTRY = (HERE.parent / "config" / "includes.chroot" / "usr" / "share" / "applications"
         / "abo-rawya-installer.desktop")

DISKS = [
    {"name": "/dev/nvme0n1", "size": 512110190592, "model": "Samsung SSD 980", "tran": "nvme"},
    {"name": "/dev/sda", "size": 16003246400, "model": "USB DISK 3.0", "tran": "usb"},
]


class Recorder:
    """Stands in for the runner: it remembers every command it was asked to run."""

    def __init__(self):
        self.commands = []

    def __call__(self, command):
        self.commands.append(command)
        return {"returncode": 0, "stdout": "", "stderr": ""}


@unittest.skipUnless(HAVE_QT, "PyQt6 is not installed here")
class TheLauncherOpensTheWindow(unittest.TestCase):
    def setUp(self):
        from PyQt6.QtWidgets import QApplication

        self.app = QApplication.instance() or QApplication([])

    def open(self, **kwargs):
        seen = {}

        def show(window):
            seen["window"] = window

        install_launch.main(inventory=DISKS, show=show, **kwargs)
        return seen["window"]

    def test_it_opens_the_window_on_the_disk_question(self):
        window = self.open()
        self.assertIsNotNone(window)
        self.assertEqual(window.flow["current"], "disk")
        self.assertEqual(window.flow["steps"][0]["id"], "disk")

    def test_no_disk_is_chosen_for_the_owner(self):
        window = self.open()
        self.assertFalse(window.flow["request"].get("device"),
                         "the launcher must not pick a disk")
        self.assertEqual(window.flow["missing"], ["disk", "profile", "review"])

    def test_opening_the_installer_runs_no_command(self):
        recorder = Recorder()
        self.open(runner=recorder)
        self.assertEqual(recorder.commands, [],
                         "opening the window must not run a single command")

    def test_the_runner_is_not_reached_without_a_confirmation(self):
        recorder = Recorder()
        window = self.open(runner=recorder)
        window.write()          # choose the disk in the window
        self.assertEqual(recorder.commands, [],
                         "reaching the review screen must not write")

    def test_the_english_window_opens_too(self):
        window = self.open(language="en")
        self.assertEqual(window.flow["current"], "disk")
        self.assertEqual(window.flow.get("language", "en"), "en")


class TheLauncherCannotWriteByItself(unittest.TestCase):
    def test_the_module_imports_no_subprocess(self):
        source = (LIB / "install_launch.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertNotIn("subprocess", imported,
                         "install_launch must not be able to run a command itself")
        self.assertNotIn("os", imported)
        self.assertNotIn("shutil", imported)

    def test_the_module_builds_no_runner(self):
        source = (LIB / "install_launch.py").read_text(encoding="utf-8")
        self.assertNotIn("subprocess.run", source)
        self.assertNotIn("subprocess.Popen", source)
        self.assertNotIn("os.system", source)
        self.assertNotIn("shutil.disk_usage", source)

    def test_the_desktop_entry_only_starts_the_launcher(self):
        self.assertTrue(ENTRY.exists(), "the installer needs a way to be started")
        text = ENTRY.read_text(encoding="utf-8")
        self.assertIn("Exec=/usr/bin/python3 /usr/lib/abo-rawya/install_launch.py", text)
        # One exec line, and it is the launcher: no disk command can hide here.
        execs = [line for line in text.splitlines() if line.startswith("Exec=")]
        self.assertEqual(execs, ["Exec=/usr/bin/python3 /usr/lib/abo-rawya/install_launch.py"])
        for word in ("sgdisk", "mkfs", "dd ", "sh -c", "bash -c"):
            self.assertNotIn(word, text)
        # It is started by a person, not at login.
        self.assertIn("NoDisplay=false", text)
        self.assertNotIn("X-GNOME-Autostart", text)

    def test_the_script_is_not_started_at_login(self):
        for path in (HERE.parent / "config" / "includes.chroot").rglob("*autostart*"):
            if path.is_file():
                text = path.read_text(encoding="utf-8", errors="replace")
                self.assertNotIn("install_launch", text,
                                 "the installer must not start at login: %s" % path)
        for hook in (HERE.parent / "config" / "hooks").rglob("*"):
            if hook.is_file():
                text = hook.read_text(encoding="utf-8", errors="replace")
                self.assertNotIn("install_launch", text,
                                 "no hook may start the installer: %s" % hook)


class TheLauncherIsPartOfThePayload(unittest.TestCase):
    def test_verify_live_payload_knows_the_launcher(self):
        verifier = (HERE.parent / "scripts" / "verify_live_payload.py").read_text(encoding="utf-8")
        self.assertIn("usr/lib/abo-rawya/install_launch.py", verifier)
        self.assertIn("usr/share/applications/abo-rawya-installer.desktop", verifier)


if __name__ == "__main__":
    unittest.main()
