"""A suite that does not read the machine it runs on.

`preferences.config_path()` follows `XDG_CONFIG_HOME`, so a preference saved by
an earlier run (or by a render on the same box) used to change what the tests
saw: the interface language flipped and a handful of language tests failed for
no reason in the code. The suite now owns an empty config directory, so a test
that wants a language sets it itself.
"""
import os
import sys
import tempfile
from pathlib import Path

# The library is not installed: every test imports it from the tree, alone or
# together, so the path is set once here instead of in each module.
_LIB = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/abo-rawya"
if str(_LIB) not in sys.path:
    sys.path.insert(0, str(_LIB))

_config_home = tempfile.mkdtemp(prefix="abo-rawya-tests-")
os.environ["XDG_CONFIG_HOME"] = _config_home
