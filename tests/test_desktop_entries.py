"""Menu entries and the autostart entry have to point at things that exist.

A broken Exec line shows up as a menu item that does nothing, which is exactly
the kind of thing the user finds first. These checks read the packaged
.desktop files and resolve what they launch inside the chroot.
"""
import configparser
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHROOT = ROOT / "config/includes.chroot"
APPLICATIONS = CHROOT / "usr/share/applications"
AUTOSTART = CHROOT / "etc/xdg/autostart"


def _entries():
    for path in sorted(APPLICATIONS.glob("*.desktop")):
        yield path
    for path in sorted(AUTOSTART.glob("*.desktop")):
        yield path


def _parse(path):
    parser = configparser.ConfigParser(interpolation=None)
    parser.optionxform = str
    parser.read(path, encoding="utf-8")
    return parser


def _program(exec_line):
    """The executable a desktop Exec line runs, without field codes."""
    words = [w for w in exec_line.split() if not w.startswith("%")]
    return words[0] if words else ""


def _shipped_paths(exec_line):
    """Absolute arguments that live in this project's own directory tree."""
    words = [w for w in exec_line.split() if not w.startswith("%")]
    return [w for w in words[1:] if w.startswith("/usr/lib/abo-rawya/")]


class DesktopEntryTests(unittest.TestCase):
    def test_every_entry_launches_a_file_inside_the_image(self):
        for path in _entries():
            with self.subTest(entry=path.name):
                entry = _parse(path)
                self.assertIn("Desktop Entry", entry, f"{path.name} has no Desktop Entry group")
                group = entry["Desktop Entry"]
                exec_line = group.get("Exec", "").strip()
                self.assertTrue(exec_line, f"{path.name} has no Exec line")
                program = _program(exec_line)
                self.assertTrue(program, f"{path.name} Exec has no program")
                if program.startswith("/"):
                    # /usr/bin/python3 comes from the Debian packages, not from
                    # this tree; only the scripts this project ships are checked.
                    self.assertNotIn("/abo-rawya/", program,
                                     f"{path.name} runs a project file as the program: {program}")
                else:
                    self.assertNotIn("/", program,
                                     f"{path.name} runs a relative path: {program}")
                shipped = _shipped_paths(exec_line)
                for argument in shipped:
                    target = CHROOT / argument.lstrip("/")
                    self.assertTrue(target.is_file(),
                                    f"{path.name} launches missing {argument}")

    def test_every_entry_is_labelled_in_both_languages(self):
        for path in _entries():
            if path.parent == AUTOSTART:
                continue
            with self.subTest(entry=path.name):
                group = _parse(path)["Desktop Entry"]
                self.assertTrue(group.get("Name", "").strip(), f"{path.name} has no Name")
                self.assertTrue(group.get("Name[ar]", "").strip(),
                                f"{path.name} has no Arabic Name")
                self.assertTrue(group.get("Comment", "").strip() or group.get("Comment[ar]"),
                                f"{path.name} has no Comment")
                self.assertTrue(group.get("Icon", "").strip(), f"{path.name} has no Icon")
                self.assertIn(group.get("Type"), ("Application",), f"{path.name} is not an Application")

    def test_the_session_starts_the_island_with_the_mascot(self):
        """The user's decision: the mascot opens as soon as the machine starts.

        The island is the mascot's home, so it ships inside that process. A
        second autostart entry for bubble.py would put a second island on top
        of the first one.
        """
        lines = []
        for path in AUTOSTART.glob("*.desktop"):
            exec_line = _parse(path)["Desktop Entry"].get("Exec", "")
            lines.append(exec_line)
        joined = " ".join(lines)
        self.assertIn("mascot", joined, "nothing starts the mascot at login")
        self.assertNotIn("bubble.py", joined,
                         "the island must not start as a second process over the mascot")
        companion = (CHROOT / "usr/lib/abo-rawya/mascot.py").read_text(encoding="utf-8")
        self.assertIn("from bubble import Island", companion)


if __name__ == "__main__":
    unittest.main()
