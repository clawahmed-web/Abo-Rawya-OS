import os,sys,tempfile,unittest
from pathlib import Path
os.environ["QT_QPA_PLATFORM"]="offscreen"
scratch=tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"]=scratch.name
os.environ["XDG_DATA_HOME"]=scratch.name
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from PyQt6.QtWidgets import QApplication
from hub import Hub, APPS
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from bubble import Bubble
from mascot import Mascot
from playground import Playground
from reader_window import ReaderWindow
from trash_window import TrashWindow
from settings import Settings
from runtime_window import RuntimeWindow
app=QApplication([])
class QtSmoke(unittest.TestCase):
    def test_widgets_construct_and_paint(self):
        for kind in (Hub,Bubble,Mascot,Playground,ReaderWindow,TrashWindow,Settings,RuntimeWindow):
            with self.subTest(widget=kind.__name__):
                w=kind();w.show();app.processEvents()
                pix=w.grab()
                self.assertFalse(pix.isNull())
                w.close();w.deleteLater();app.processEvents()
    def test_hub_all_buttons_route_correctly(self):
        calls=[]
        def launcher(program,arguments):
            calls.append((program,arguments))
            return True,123
        w=Hub(launcher=launcher);w.show();app.processEvents()
        try:
            self.assertEqual(set(w.buttons),set(APPS))
            for label,(program,args) in APPS.items():
                QTest.mouseClick(w.buttons[label],Qt.MouseButton.LeftButton)
                self.assertEqual(calls[-1],(program,list(args)))
                self.assertEqual(w.status.text(),"Opened "+label)
            self.assertEqual(len(calls),len(APPS))
        finally:
            w.close()
    def test_hub_reports_launch_failure(self):
        w=Hub(launcher=lambda program,args:(False,0))
        try:
            self.assertFalse(w.launch("Unavailable","missing-command"))
            self.assertIn("Application unavailable",w.status.text())
        finally:
            w.close()
    def test_hub_launches_real_detached_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            marker=Path(directory)/"launch-ok.txt"
            w=Hub()
            try:
                self.assertTrue(w.launch("Fixture",sys.executable,("-c","import pathlib,sys; pathlib.Path(sys.argv[1]).write_text('RAWYA_OK')",str(marker))))
                for _ in range(100):
                    if marker.exists() and marker.read_text()=="RAWYA_OK":break
                    QTest.qWait(50)
                self.assertTrue(marker.is_file())
                self.assertEqual(marker.read_text(),"RAWYA_OK")
            finally:
                w.close()
if __name__=="__main__":unittest.main()
