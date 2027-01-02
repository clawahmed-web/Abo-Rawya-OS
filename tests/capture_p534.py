"""Render the installer's three write screens with the current code.

The write is the dangerous path: the review, the warning that names the disk and
prints the commands, and the result that says where it stopped. These are rendered
from the real window, not drawn by hand, so what is on the picture is what the
owner will see.
"""
import os
import sys
import tempfile
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
scratch = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = scratch.name
os.environ["XDG_DATA_HOME"] = scratch.name
sys.path.insert(0, str(Path(__file__).resolve().parents[1]
                       / "config/includes.chroot/usr/lib/abo-rawya"))

from PyQt6.QtWidgets import QApplication  # noqa: E402

import disk_write_guard  # noqa: E402
import install_flow  # noqa: E402
import install_write  # noqa: E402
import install_window  # noqa: E402
import themes  # noqa: E402

APP = QApplication([])
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "ui-evidence/p534")
OUT.mkdir(parents=True, exist_ok=True)

INVENTORY = [{"path": "/dev/nvme0n1", "size_bytes": 500_000_000_000, "protected": False},
             {"path": "/dev/sda", "size_bytes": 250_000_000_000, "protected": True}]
PROFILE = {"schema_version": 1, "name": "أحمد", "language": "ar",
           "selection": ["everyday"], "created_at": 1767225600}
STORAGE = {"state": "ok", "reason": "", "snapshots": [{"id": "s1"}]}
DRIVERS = {"device_count": 4, "unbound_count": 0, "unbound": []}
PREFLIGHT = {"power": {"source": "ac", "battery_percent": 100},
             "storage": {"free_bytes": 900_000_000_000, "required_bytes": 32_000_000_000},
             "backup": {"verified": True, "age_days": 1},
             "firmware": {"mode": "uefi", "secure_boot": False}}
REQUEST = {"action": disk_write_guard.PARTITION, "device": "/dev/nvme0n1",
           "chosen_device": "/dev/nvme0n1", "system_disk": False, "other_system": False,
           "words": disk_write_guard.PHRASES[disk_write_guard.PARTITION]}


class Answer:
    def __init__(self, returncode=0, stderr=""):
        self.returncode = returncode
        self.stderr = stderr
        self.stdout = ""


def capture(widget, name, size=(1100, 760)):
    if size is None:
        widget.adjustSize()
    else:
        widget.resize(*size)
    widget.show()
    APP.processEvents()
    image = widget.grab()
    assert not image.isNull(), name
    assert image.save(str(OUT / (name + ".png"))), name
    print("saved", OUT / (name + ".png"))


def window(language, on_write):
    made = install_flow.build(inventory=list(INVENTORY), request=dict(REQUEST),
                              profile_document=dict(PROFILE), preflight_state=dict(PREFLIGHT),
                              storage_summary=dict(STORAGE), driver_summary=dict(DRIVERS),
                              language=language)
    return install_window.build(made, inventory=INVENTORY, theme=themes.AURORA,
                                language=language, on_write=on_write)


def failure(plan):
    results = [Answer(0), Answer(0), Answer(0), Answer(1, stderr="partprobe: no such device")]
    return install_write.execute(plan, lambda argv: results.pop(0))


for language in ("ar", "en"):
    made = window(language, on_write=lambda plan: install_write.execute(plan, lambda argv: Answer(0)))
    capture(made, "review-" + language)
    made.write()
    APP.processEvents()
    capture(made, "confirm-" + language)
    made.confirm_field.setText("/dev/nvme0n1")
    APP.processEvents()
    capture(made, "confirm-typed-" + language)
    made.confirm_write()
    APP.processEvents()
    capture(made, "done-" + language)
    made.close()

    stopped = window(language, on_write=failure)
    stopped.write()
    stopped.confirm_field.setText("/dev/nvme0n1")
    stopped.confirm_write()
    APP.processEvents()
    capture(stopped, "stopped-" + language)
    stopped.close()

for language in ("ar", "en"):
    refused = window(language, on_write=lambda plan: None)
    refused.flow["request"] = dict(REQUEST, words="yes")
    refused.write()
    APP.processEvents()
    capture(refused, "refused-" + language, size=None)
    refused._toggle_refusal_details()
    APP.processEvents()
    capture(refused, "refused-details-" + language, size=None)
    refused.close()
