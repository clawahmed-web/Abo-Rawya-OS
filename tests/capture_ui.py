"""Capture real Qt widget renders using the current application code."""
import os,sys,tempfile
from pathlib import Path
from unittest.mock import patch
os.environ["QT_QPA_PLATFORM"]="offscreen"
scratch=tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"]=scratch.name
os.environ["XDG_DATA_HOME"]=scratch.name
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from PyQt6.QtWidgets import QApplication,QMessageBox
from PyQt6.QtGui import QImage,QPainter,QColor,QFont
from PyQt6.QtCore import Qt,QRect
from hub import Hub
from bubble import Bubble
from mascot import Mascot
from playground import Playground
from reader_window import ReaderWindow
from trash_window import TrashWindow
from settings import Settings
from runtime_window import RuntimeWindow

app=QApplication([])
out=Path("ui-evidence");out.mkdir(exist_ok=True)
def capture(widget,name):
    widget.show();app.processEvents()
    image=widget.grab()
    assert not image.isNull(),name
    assert image.save(str(out/(name+".png"))),name
    return image
windows=[]
for cls,name in [(Hub,"workspace"),(Bubble,"top-bubble"),(Playground,"collision-playground"),(Settings,"design-controls"),(RuntimeWindow,"runtime-inspector")]:
    w=cls();windows.append(w);capture(w,name)
m=Mascot();windows.append(m);m.timer.stop();m.state.paused=True
m.setFixedSize(180,180)
idle=capture(m,"mascot-idle")
fixture=Path(scratch.name)/"sample.txt"
fixture.write_text("Abo Rawya OS\nLocal document fixture\nAbshdy reads this only with permission.",encoding="utf-8")
with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
    assert m.perform_file_action("read",str(fixture))
    reading=capture(m,"mascot-reading")
    capture(m.child_windows[-1],"reader-real-file")
    assert m.perform_file_action("trash",str(fixture))
    assert not fixture.exists()
    eating=capture(m,"mascot-eating")
    w=m.child_windows[-1];capture(w,"trash-real-file")
    token=next(token for token,path in w.trash.entries() if path==str(fixture))
    w.trash.restore(token)
    assert fixture.exists()
assert idle.toImage()!=reading.toImage()
assert reading.toImage()!=eating.toImage()
sheet=QImage(780,300,QImage.Format.Format_ARGB32);sheet.fill(QColor("#18213b"))
p=QPainter(sheet);p.setRenderHint(QPainter.RenderHint.Antialiasing)
p.setPen(QColor("#eff4ff"));p.setFont(QFont("Sans Serif",16))
for i,(label,pix) in enumerate([("Idle",idle),("Reading",reading),("Eating / reversible trash",eating)]):
    x=i*260
    p.drawPixmap(QRect(x+40,35,180,180),pix)
    p.drawText(QRect(x,220,260,60),Qt.AlignmentFlag.AlignCenter,label)
p.end()
assert sheet.save(str(out/"mascot-states.png"))
for w in list(m.child_windows):w.close()
for w in windows:w.close()
app.processEvents()
print("PASS: actual Qt screenshots, distinct states, real document read and reversible trash fixture")
