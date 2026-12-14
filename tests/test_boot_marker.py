import subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class BootMarkerTests(unittest.TestCase):
    def ready(self,mode,content):
        with tempfile.TemporaryDirectory() as d:
            log=Path(d)/"serial.log";log.write_bytes(content)
            result=subprocess.run(["bash","-c",'set -o pipefail; source "$1"; rawya_boot_ready "$2" "$3"',"test",str(ROOT/"tests/lib/boot-marker.sh"),mode,str(log)])
            return result.returncode==0
    def test_real_branded_serial_banner(self):
        self.assertTrue(self.ready("userspace","Abo Rawya OS — Development build debian ttyS0\r\n\r\ndebian login: ".encode()))
    def test_upstream_and_colored_target(self):
        self.assertTrue(self.ready("userspace",b"Debian GNU/Linux 13 debian ttyS0\r\n"))
        self.assertTrue(self.ready("userspace",b"[ OK ] Reached target \x1b[0;1;39mgraphical.target\x1b[0m - Graphical Interface.\r\n"))
    def test_failure_is_not_success(self):
        for line in (b"Starting graphical.target",b"Kernel panic - not syncing",b"Abo Rawya OS loading",b"Failed to reach target graphical.target",b"RAWYA_GUI_TIMEOUT"):
            self.assertFalse(self.ready("userspace",line))
            self.assertFalse(self.ready("desktop",line))
    def test_desktop_gate_independent(self):
        self.assertFalse(self.ready("desktop",b"Abo Rawya OS debian ttyS0\r\n"))
        self.assertTrue(self.ready("desktop",b"RAWYA_GUI_READY session=2 type=wayland\n"))
        self.assertFalse(self.ready("desktop",b"RAWYA_GUI_READY session=2 type=tty\n"))
