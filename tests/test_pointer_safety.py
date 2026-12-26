"""The companion may look at the pointer, never take it.

The owner's requirement is explicit: playful cursor reactions must never
intercept or seize actual pointer input outside the companion's own window.
This pins that in two ways: the library never calls the calls that move or
capture the pointer, and a running companion leaves the pointer where it was.
"""
import ast
import os
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
sys.path.insert(0, str(LIB))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

FORBIDDEN = {
    "setPos",           # QCursor.setPos moves the real pointer
    "grabMouse",        # captures every pointer event
    "setOverrideCursor",  # hides the user's own cursor
    "warpMouse",
    "setMouseTracking",  # only allowed on the companion's own widget
}


def _attribute_names(path):
    """Every attribute name used in the file, with the line number."""
    tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            yield node.attr, node.lineno


class PointerSafetyTests(unittest.TestCase):
    def test_the_library_never_moves_or_captures_the_pointer(self):
        offenders = []
        for path in sorted(LIB.glob("*.py")):
            for name, line in _attribute_names(path):
                if name in FORBIDDEN - {"setMouseTracking"}:
                    offenders.append(f"{path.name}:{line} calls {name}")
        self.assertEqual(offenders, [], "pointer capture in the library:\n" + "\n".join(offenders))

    def test_mouse_tracking_is_only_used_on_our_own_widgets(self):
        offenders = []
        for path in sorted(LIB.glob("*.py")):
            for name, line in _attribute_names(path):
                if name == "setMouseTracking":
                    text = path.read_text(encoding="utf-8", errors="replace").splitlines()[line - 1]
                    if "self." not in text:
                        offenders.append(f"{path.name}:{line} {text.strip()[:60]}")
        self.assertEqual(offenders, [], "tracking on something we do not own:\n" + "\n".join(offenders))

    def test_a_running_companion_leaves_the_pointer_alone(self):
        try:
            from PyQt6.QtGui import QCursor
            from PyQt6.QtWidgets import QApplication
        except ModuleNotFoundError as exc:
            raise unittest.SkipTest("PyQt6 is not installed here") from exc
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as home:
            previous = os.environ.get("XDG_CONFIG_HOME")
            os.environ["XDG_CONFIG_HOME"] = home
            try:
                import mascot
                companion = mascot.Mascot()
                try:
                    companion.show()
                    app.processEvents()
                    before = QCursor.pos()
                    for _ in range(20):
                        companion.tick()
                        app.processEvents()
                    self.assertEqual(QCursor.pos(), before,
                                     "the companion moved the pointer")
                finally:
                    companion.close()
                    app.processEvents()
            finally:
                if previous is None:
                    os.environ.pop("XDG_CONFIG_HOME", None)
                else:
                    os.environ["XDG_CONFIG_HOME"] = previous


if __name__ == "__main__":
    unittest.main()
