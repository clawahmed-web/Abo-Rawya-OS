import tempfile
import unittest
from pathlib import Path
from live_desktop_capture import screenshot_report


class DesktopCaptureTests(unittest.TestCase):
    def test_valid_raster_and_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"screen.ppm"
            pixels=bytes(range(48))*((640*480*3)//48)
            path.write_bytes(b"P6\n640 480\n255\n"+pixels)
            report=screenshot_report(path)
            self.assertEqual((report["width"],report["height"]),(640,480))
            self.assertEqual(len(report["sha256"]),64)
            for invalid in (b"P6\n640 480\n255\n"+bytes(640*480*3),
                            b"P6\n640 480\n255\n"+bytes(48)+pixels[:48]+bytes(640*480*3-96),
                            b"P6\n640 480\n255\n"+pixels[:-1],
                            b"P6\n320 240\n255\n"+bytes(320*240*3)):
                path.write_bytes(invalid)
                with self.assertRaises(ValueError):screenshot_report(path)
