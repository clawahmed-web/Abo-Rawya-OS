"""Capture real Qt widget renders using the current application code."""
import os,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
os.environ["QT_QPA_PLATFORM"]="offscreen"
scratch=tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"]=scratch.name
os.environ["XDG_DATA_HOME"]=scratch.name
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from PyQt6.QtWidgets import QApplication,QMessageBox
from PyQt6.QtGui import QImage,QPainter,QColor,QFont
from PyQt6.QtCore import Qt,QRect,QPoint,QProcess
from PyQt6.QtTest import QTest
from hub import Hub
from windows_bridge import WindowsBridge
from android_manager import AndroidManager
from theme_editor import ThemeEditor
from developer_studio import DeveloperStudio
from behavior_studio import BehaviorStudio
from bubble import Bubble
from mascot import Mascot
from mascot_studio import MascotStudio
from mascot_catalog import selections,SPECIES,FORMS,MascotSelection
from playground import Playground
from reader_window import ReaderWindow
from trash_window import TrashWindow
from settings import Settings
from file_manager_setup import FileManagerSetup
from install_profiles_ui import InstallationModes
from preferences import load,commit_profile_change
from defense_lab_ui import DefensiveLab
from PyQt6.QtWidgets import QFileDialog
import hashlib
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
for cls,name in [(Hub,"workspace"),(WindowsBridge,"windows-bridge"),(AndroidManager,"android-manager"),(ThemeEditor,"theme-editor"),(DeveloperStudio,"developer-studio"),(BehaviorStudio,"behavior-studio"),(Bubble,"top-bubble"),(Playground,"collision-playground"),(Settings,"design-controls"),(RuntimeWindow,"runtime-inspector"),(MascotStudio,"mascot-studio")]:
    w=cls();windows.append(w);capture(w,name)
chooser=FileManagerSetup(checker=lambda name:True);windows.append(chooser)
capture(chooser,"file-manager-comparison-illustrative")
chooser.choices["nemo"].setChecked(True)
capture(chooser,"file-manager-comparison-nemo-selected")
modes=InstallationModes();windows.append(modes)
core_only=capture(modes,"installation-modes-en-core")
for key in ("office","gaming","cybersecurity"):
    modes.choices[key].setChecked(True)
mixed=capture(modes,"installation-modes-en-mixed")
modes.language.setCurrentIndex(modes.language.findData("ar"))
arabic=capture(modes,"installation-modes-ar-mixed")
assert core_only.toImage()!=mixed.toImage()
assert mixed.toImage()!=arabic.toImage()
# Actual local package review, not mocked; a blocked dependency simulation is
# an honest valid result on the Ubuntu runner, not Debian availability evidence.
modes.language.setCurrentIndex(modes.language.findData("en"))
modes.review_button.click()
deadline=time.monotonic()+55
while modes.review_process.state()!=QProcess.ProcessState.NotRunning and time.monotonic()<deadline:
    QTest.qWait(50)
assert modes.review_process.state()==QProcess.ProcessState.NotRunning
app.processEvents()
assert "Actually installed:" in modes.review_result.toPlainText()
assert "python3-pyqt6" in modes.review_result.toPlainText()
assert "Simulation outcome:" in modes.review_result.toPlainText()
capture(modes,"installation-modes-package-review")
lifecycle_path=Path(scratch.name)/"profile-lifecycle.json"
lifecycle_reader=lambda:load(lifecycle_path)
lifecycle_commit=lambda *args,**kwargs:commit_profile_change(*args,path=lifecycle_path,**kwargs)
lifecycle_commit(0,[],["office","cybersecurity"],"en")
lifecycle=InstallationModes(reader=lifecycle_reader,committer=lifecycle_commit);windows.append(lifecycle)
for key,choice in lifecycle.choices.items():
    choice.setChecked(key=="gaming")
assert "No longer requested — kept on machine" in lifecycle.preview.toPlainText()
capture(lifecycle,"profile-lifecycle-en-transition")
assert lifecycle.save_choices()
assert lifecycle_reader()["profile_revision"]==2
restore=InstallationModes(reader=lifecycle_reader,committer=lifecycle_commit);windows.append(restore)
history=restore.history_dialog();windows.append(history)
capture(history,"profile-lifecycle-en-history")
history.close()
restore.language.setCurrentIndex(restore.language.findData("ar"))
restore.stage_previous()
assert restore.restore_pending
capture(restore,"profile-lifecycle-ar-restore")
assert restore.save_choices()
assert lifecycle_reader()["profile_history"][-1]["operation"]=="restore"
lab=DefensiveLab();windows.append(lab)
lab.show();app.processEvents()
def wait_lab():
    deadline=time.monotonic()+25
    while lab.pending is not None and time.monotonic()<deadline:
        QTest.qWait(25)
    assert lab.pending is None
    app.processEvents()
lab.inventory_button.click();wait_lab()
assert lab.inventory["clamav"]=="installed"
lab_fixture=Path(scratch.name)/"integrity-fixture.txt"
lab_fixture.write_bytes(b"Rawya defensive integrity exercise")
with patch.object(QFileDialog,"getOpenFileName",return_value=(str(lab_fixture),"")):
    lab.choose_button.click()
lab.consent.setChecked(True)
lab.expected.setText(hashlib.sha256(lab_fixture.read_bytes()).hexdigest())
lab.check_button.click();wait_lab()
assert lab.result["outcome"]=="match"
en_lab=capture(lab,"defensive-lab-en-match")
lab.language.setCurrentIndex(lab.language.findData("ar"))
ar_lab=capture(lab,"defensive-lab-ar-match")
assert en_lab.toImage()!=ar_lab.toImage()
lab.expected.setText("0"*64)
lab.check_button.click();wait_lab()
assert lab.result["outcome"]=="mismatch"
capture(lab,"defensive-lab-ar-mismatch")
for theme in ("paper","arcade","aurora"):
    hub=windows[0];hub.theme_choice.setCurrentIndex(hub.theme_choice.findData(theme));capture(hub,"workspace-"+theme)
m=Mascot();windows.append(m);m.timer.stop();m.state.paused=False
m.setFixedSize(180,180)
idle=capture(m,"mascot-idle")
assert m.toggle_sleep();capture(m,"mascot-sleeping");assert m.toggle_sleep()
m.cursor_reactions=True;m.state.reduced_motion=False
assert m.observe_cursor(m.mapToGlobal(m.rect().center())+QPoint(20,0))
capture(m,"mascot-cursor-reaction")
m.proximity.reset();m.state.set_mood("happy")
for mode in ("flee","hidden","grab"):
    m.play.mode=mode;capture(m,"mascot-play-"+mode)
m.play.reset()
m.open_home();capture(m.home,"island-expanded")
home=m.open_standalone_home();capture(home,"mascot-home")
assert m.feed_virtual();m.home.refresh_home();capture(m.home,"island-food-basket")
for phase,t in (("reach",.1),("open",.9),("swallow",1.6),("chew",2.3),("settle",3.4)):
    m.feedback_start=time.monotonic()-t;capture(m,"feeding-"+phase)
m.feedback_until=0;m.state.set_mood("happy");m.home.close();home.close()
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
    for i in range(w.items.count()):
        if w.items.item(i).data(Qt.ItemDataRole.UserRole)==token:w.items.setCurrentRow(i);break
    assert w.restore()
    assert fixture.exists()
    assert m.state.mood=="restoring"
    capture(m,"mascot-restore")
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
SHEET_FORMS=[f for f in FORMS][:6]
COLS=len(SHEET_FORMS);ROWS=len(SPECIES)
catalog=QImage(160+COLS*200,60+ROWS*170,QImage.Format.Format_ARGB32);catalog.fill(QColor("#18213b"))
p=QPainter(catalog);p.setPen(QColor("#eff4ff"));p.setFont(QFont("Sans Serif",12))
for col,form in enumerate(SHEET_FORMS):
    p.drawText(QRect(160+col*200,0,200,40),Qt.AlignmentFlag.AlignCenter,FORMS[form].name)
for row,species in enumerate(SPECIES):
    p.drawText(QRect(0,60+row*170,160,170),Qt.AlignmentFlag.AlignCenter,SPECIES[species].name)
m.state.set_mood("happy");m.feedback_until=0;m.setFixedSize(150,150)
fingerprints=set()
for row,species in enumerate(SPECIES):
    for col,form in enumerate(SHEET_FORMS):
        m.selection=MascotSelection(species,form);m.update();app.processEvents()
        pix=m.grab();assert not pix.isNull()
        img=pix.toImage().convertToFormat(QImage.Format.Format_ARGB32)
        bits=img.bits();bits.setsize(img.sizeInBytes());fingerprints.add(bytes(bits))
        p.drawPixmap(QRect(170+col*200,68+row*170,150,150),pix)
p.end()
assert len(fingerprints)>=ROWS,"Every animal must render differently"
assert catalog.save(str(out/"mascot-catalog.png"))
for w in list(m.child_windows):w.close()
for w in windows:w.close()
app.processEvents()
print("PASS: actual Qt screenshots, distinct states, real document read and reversible trash fixture")
