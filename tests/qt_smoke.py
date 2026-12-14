import os,sys,tempfile,unittest
from pathlib import Path
os.environ["QT_QPA_PLATFORM"]="offscreen"
scratch=tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"]=scratch.name
os.environ["XDG_DATA_HOME"]=scratch.name
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from PyQt6.QtWidgets import QApplication
from hub import Hub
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
if __name__=="__main__":unittest.main()
