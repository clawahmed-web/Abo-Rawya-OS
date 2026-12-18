"""Real dpkg and APT simulation fixture in a disposable CI runner."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       "config/includes.chroot/usr/lib/abo-rawya"))
from package_inventory import installed_packages, simulate_packages

database = Path("/var/lib/dpkg/status")
status_before = database.read_bytes()
before = installed_packages()
assert "python3-pyqt6" in before, "CI must provision the real package first"
result = simulate_packages(["python3-pyqt6"])
assert result["status"] == "simulated", result
assert installed_packages() == before, "APT simulation must not change installed package status"
assert database.read_bytes() == status_before, "dpkg status database changed"
print("PASS: real dpkg status and APT simulation; installed package set unchanged")
