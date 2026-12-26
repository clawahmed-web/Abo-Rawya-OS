"""The image has to ship bytecode for the desktop applications.

/usr/lib/abo-rawya belongs to root, so a user session cannot write a __pycache__
there. Without precompiled modules every window launch recompiles every module
it imports. The build hook must do it, and no stale .pyc may be committed
instead.
"""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "config/hooks/live"


class PrecompileTests(unittest.TestCase):
    def test_a_hook_compiles_the_application_library(self):
        hooks = list(HOOKS.glob("*.chroot"))
        self.assertTrue(hooks, "the image has no chroot hooks at all")
        text = "\n".join(path.read_text(encoding="utf-8", errors="replace") for path in hooks)
        self.assertIn("compileall", text, "nothing precompiles the desktop library")
        self.assertIn("/usr/lib/abo-rawya", text,
                      "the precompile step does not name the application library")

    def test_the_hook_runs_during_the_build(self):
        for path in HOOKS.glob("*.chroot"):
            self.assertTrue(path.stat().st_mode & 0o111,
                            f"{path.name} is not executable, so live-build skips it")

    def test_no_bytecode_is_committed(self):
        listed = subprocess.run(["git", "ls-files"], cwd=str(ROOT),
                                capture_output=True, text=True)
        if listed.returncode != 0:
            self.skipTest("not a git checkout")
        committed = [line for line in listed.stdout.splitlines()
                     if "__pycache__" in line or line.endswith(".pyc")]
        self.assertEqual(committed, [], "bytecode is committed: " + ", ".join(committed[:5]))


if __name__ == "__main__":
    unittest.main()
