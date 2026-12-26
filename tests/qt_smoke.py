import os,sys,tempfile,unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QMessageBox
from pathlib import Path
os.environ["QT_QPA_PLATFORM"]="offscreen"
scratch=tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"]=scratch.name
os.environ["XDG_DATA_HOME"]=scratch.name
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"config/includes.chroot/usr/lib/abo-rawya"))
from PyQt6.QtWidgets import QApplication
from hub import Hub, APPS
from theme_editor import ThemeEditor
from developer_studio import DeveloperStudio
from behavior_studio import BehaviorStudio
from PyQt6.QtCore import Qt,QPoint,QRect
from PyQt6.QtTest import QTest
from bubble import Bubble
from mascot import Mascot
from mascot_catalog import selections,MascotSelection,SPECIES
from mascot_studio import MascotStudio
from mascot_home import MascotHome
from preferences import load,save
from playground import Playground
from reader_window import ReaderWindow
from trash_window import TrashWindow
from settings import Settings
from runtime_window import RuntimeWindow
app=QApplication([])
class QtSmoke(unittest.TestCase):

    def test_storage_preflight_capacity_threshold_is_advisory_and_recalculates(self):
        from storage_preflight_ui import StoragePreflightDialog
        from PyQt6.QtWidgets import QTableWidget
        from install_storage_preflight import parse_lsblk_inventory
        import json
        fixture={"blockdevices":[
            {"path":"/dev/test0","type":"disk","size":60000000000,"model":"Fixture","tran":"usb","rm":True,"ro":False,"mountpoints":[],"children":[]},
            {"path":"/dev/test1","type":"disk","size":100000000000,"model":"Protected","tran":"sata","rm":False,"ro":False,"mountpoints":["/"],"children":[]}
        ]}
        disks=parse_lsblk_inventory(json.dumps(fixture))
        w=StoragePreflightDialog(reader=lambda:disks)
        try:
            w.show();app.processEvents()
            self.assertEqual(w.table.columnCount(),6)
            self.assertIn("meets threshold",w.table.item(0,5).text())
            self.assertIn("protected",w.table.item(1,5).text().lower())
            w.required_gib.setValue(60)
            app.processEvents()
            self.assertIn("Below raw-capacity",w.table.item(0,5).text())
            self.assertIn("Raw capacity only",w.status.text())
            self.assertEqual(w.table.editTriggers(),QTableWidget.EditTrigger.NoEditTriggers)
            self.assertEqual(w.table.selectionMode(),QTableWidget.SelectionMode.SingleSelection)
            self.assertEqual(w.table.selectionBehavior(),QTableWidget.SelectionBehavior.SelectRows)
            self.assertIn("No installation target is selected",w.candidate_preview.text())
            w.table.setCurrentCell(0,0)
            app.processEvents()
            self.assertIn("PREVIEW ONLY",w.candidate_preview.text())
            self.assertIn("/dev/test0",w.candidate_preview.text())
            self.assertIn("not saved",w.candidate_preview.text())
            self.assertFalse(hasattr(w,"selected_install_target"))
            w.refresh()
            app.processEvents()
            self.assertIn("No installation target is selected",w.candidate_preview.text())
            self.assertFalse(hasattr(w,"selected_install_target"))
        finally:w.close()

    def test_widgets_construct_and_paint(self):
        for kind in (Hub,Bubble,Mascot,Playground,ReaderWindow,TrashWindow,Settings,RuntimeWindow,MascotStudio):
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
    def test_mascot_real_file_feedback_and_reversible_trash(self):
        with tempfile.TemporaryDirectory(dir=scratch.name) as directory:
            path=Path(directory)/"sample.txt";path.write_text("hello Abshdy")
            m=Mascot();m.state.paused=True
            try:
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.No):
                    self.assertFalse(m.perform_file_action("trash",str(path)))
                    self.assertTrue(path.exists())
                    self.assertEqual(m.state.mood,"happy")
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
                    self.assertTrue(m.perform_file_action("read",str(path)))
                    self.assertEqual(m.state.mood,"reading")
                    self.assertEqual(m.child_windows[-1].text.toPlainText(),"hello Abshdy")
                    self.assertTrue(m.perform_file_action("trash",str(path)))
                    self.assertEqual(m.state.mood,"eating")
                    self.assertFalse(path.exists())
                    window=m.child_windows[-1]
                    token=next(token for token,original in window.trash.entries() if original==str(path))
                    window.trash.restore(token)
                    self.assertEqual(path.read_text(),"hello Abshdy")
                self.assertTrue(m.state.paused)
                self.assertFalse(m.grab().isNull())
                m.cursor_reactions=False;m.feedback_until=1.0;m.tick()
                self.assertEqual(m.state.mood,"happy")
            finally:
                for window in list(m.child_windows):window.close()
                m.close();app.processEvents()
    def test_all_catalog_appearances_render_distinctly(self):
        from PyQt6.QtGui import QImage
        m=Mascot();m.timer.stop();m.setFixedSize(150,150);m.show()
        try:
            renders=set()
            for choice in (MascotSelection(s,"normal") for s in SPECIES):
                m.selection=choice;m.update();app.processEvents()
                image=m.grab().toImage().convertToFormat(QImage.Format.Format_ARGB32)
                self.assertFalse(image.isNull())
                bits=image.bits();bits.setsize(image.sizeInBytes())
                renders.add(bytes(bits))
            self.assertEqual(len(renders),len(SPECIES))
        finally:m.close()
    def test_mascot_studio_selection_preview_and_persistence(self):
        before=load()
        studio=MascotStudio();studio.show();app.processEvents()
        try:
            for choice in selections():
                studio.species.setCurrentIndex(studio.species.findData(choice.species))
                studio.form.setCurrentIndex(studio.form.findData(choice.form))
                self.assertEqual(studio.selected(),choice)
                self.assertEqual(studio.preview.selection,choice)
                self.assertFalse(studio.preview.grab().isNull())
            last=MascotSelection("white_cat","coding")
            studio.species.setCurrentIndex(studio.species.findData(last.species))
            studio.form.setCurrentIndex(studio.form.findData(last.form))
            QTest.mouseClick(studio.apply_button,Qt.MouseButton.LeftButton)
            self.assertEqual(load()["mascot_species"],last.species)
            self.assertEqual(load()["mascot_form"],last.form)
            m=Mascot();m.timer.stop()
            self.assertEqual(m.selection,last);m.close()
            studio.form.setCurrentIndex(studio.form.findData("gaming"))
            studio.revert()
            self.assertEqual(studio.selected(),last)
            self.assertEqual(load()["mascot_form"],last.form)
        finally:studio.close();save(before)
    def test_home_recall_collapse_and_persist_width(self):
        before=load()
        m=Mascot();m.timer.stop();m.show()
        try:
            island=m.open_home();app.processEvents()
            self.assertIs(m.home,island)
            self.assertTrue(island.isVisible())
            self.assertEqual(island.shape,"expanded")
            self.assertTrue(island.pinned)
            self.assertTrue(m.state.paused)
            self.assertTrue(island.home_controls.isVisible())
            self.assertFalse(island.grab().isNull())
            h=m.open_standalone_home();app.processEvents()
            self.assertTrue(h.recall_button.isEnabled())
            self.assertTrue(h.room.isVisible())
            QTest.mouseClick(h.fold_button,Qt.MouseButton.LeftButton)
            self.assertTrue(h.collapsed);self.assertFalse(h.room.isVisible())
            QTest.mouseClick(h.recall_button,Qt.MouseButton.LeftButton)
            self.assertFalse(h.collapsed);self.assertTrue(h.room.isVisible())
            h.width_choice.setCurrentIndex(h.width_choice.findData(60))
            self.assertEqual(load()["home_width"],60)
            h.close();island.close();self.assertIsNone(m.home)
        finally:m.close();save(before);app.processEvents()
    def test_cursor_reaction_does_not_move_pointer_or_override_file_action(self):
        from PyQt6.QtGui import QCursor
        m=Mascot();m.timer.stop();m.show();app.processEvents()
        try:
            m.cursor_reactions=True;m.state.reduced_motion=False
            center=m.mapToGlobal(m.rect().center())
            before=QCursor.pos();normal=m.grab().toImage()
            self.assertTrue(m.observe_cursor(center+QPoint(10,0)))
            self.assertEqual(m.state.mood,"surprised")
            self.assertNotEqual(normal,m.grab().toImage())
            self.assertEqual(QCursor.pos(),before)
            self.assertFalse(m.observe_cursor(center+QPoint(1000,1000)))
            self.assertEqual(m.state.mood,"happy")
            m.show_feedback("reading","Test")
            self.assertFalse(m.observe_cursor(center))
            self.assertEqual(m.state.mood,"reading")
            m.feedback_until=0;m.state.set_mood("happy");m.state.reduced_motion=True
            self.assertFalse(m.observe_cursor(center))
            self.assertEqual(m.state.mood,"happy")
        finally:m.close()
    def test_cursor_play_motion_and_pause(self):
        from PyQt6.QtGui import QCursor
        m=Mascot();m.timer.stop();m.show();app.processEvents()
        try:
            m.state.x=200;m.state.y=200;m.move(200,200)
            m.state.paused=False;m.state.reduced_motion=False;m.cursor_reactions=True
            g=QRect(0,0,800,600);before=QCursor.pos()
            pos=m.mapToGlobal(m.rect().center())+QPoint(20,0)
            mode=m.advance_play(g,pos,.1)
            self.assertEqual(mode,"flee");self.assertLess(m.state.x,200)
            self.assertEqual(QCursor.pos(),before)
            m.state.paused=True;m.advance_play(g,pos,.1)
            self.assertEqual(m.play.mode,"idle")
            m.state.paused=False;m.play.mode="grab";m.update()
            self.assertFalse(m.grab().isNull())
            m.show_feedback("reading","File")
            self.assertEqual(m.play.mode,"idle")
        finally:m.close()
    def test_virtual_food_basket_and_busy_guard(self):
        m=Mascot();m.timer.stop();m.show()
        try:
            m.open_home();h=m.home;app.processEvents()
            self.assertEqual(m.nutrition.basket,4)
            QTest.mouseClick(h.feed_button,Qt.MouseButton.LeftButton)
            self.assertEqual(m.state.mood,"eating")
            self.assertEqual(m.nutrition.basket,3)
            self.assertEqual(h.hunger.value(),round(m.nutrition.fullness))
            self.assertFalse(h.feed_button.isEnabled())
            self.assertFalse(m.feed_virtual())
            QTest.mouseClick(h.refill_button,Qt.MouseButton.LeftButton)
            self.assertEqual(m.nutrition.basket,4)
            m.feedback_until=0;m.state.set_mood("happy");h.refresh_home()
            self.assertTrue(h.feed_button.isEnabled())
            self.assertFalse(h.grab().isNull())
        finally:m.close()
    def test_feeding_choreography_render(self):
        import time
        from PyQt6.QtGui import QImage
        m=Mascot();m.timer.stop();m.show();m.state.reduced_motion=False
        try:
            self.assertTrue(m.feed_virtual())
            frames=set()
            for t in (.1,.9,1.6,2.3,3.4):
                m.feedback_start=time.monotonic()-t;m.update();app.processEvents()
                img=m.grab().toImage().convertToFormat(QImage.Format.Format_ARGB32)
                bits=img.bits();bits.setsize(img.sizeInBytes());frames.add(bytes(bits))
            self.assertEqual(len(frames),5)
            self.assertEqual(m.nutrition.basket,3)
        finally:m.close()
    def test_rest_sleep_wake_preserves_user_pause(self):
        m=Mascot();m.timer.stop();m.show();app.processEvents()
        try:
            m.state.paused=True;m.rest.threshold=.1
            self.assertTrue(m.update_rest(QPoint(0,0),.1))
            self.assertEqual(m.state.mood,"sleeping")
            before=m.grab().toImage()
            self.assertFalse(m.update_rest(QPoint(10,10),.05))
            self.assertEqual(m.state.mood,"happy")
            self.assertTrue(m.state.paused)
            self.assertNotEqual(before,m.grab().toImage())
            self.assertTrue(m.toggle_sleep())
            self.assertTrue(m.rest.sleeping)
            self.assertTrue(m.feed_virtual())
            self.assertFalse(m.rest.sleeping)
            self.assertEqual(m.state.mood,"eating")
        finally:m.close()
    def test_restore_button_animates_only_after_success(self):
        with tempfile.TemporaryDirectory(dir=scratch.name) as d:
            path=Path(d)/"restore-me.txt";path.write_text("restore")
            m=Mascot();m.timer.stop()
            try:
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
                    self.assertTrue(m.perform_file_action("trash",str(path)))
                w=m.child_windows[-1]
                self.assertFalse(w.restore())
                self.assertEqual(m.state.mood,"eating")
                for i in range(w.items.count()):
                    if w.items.item(i).text()==str(path):w.items.setCurrentRow(i);break
                self.assertTrue(w.restore())
                self.assertEqual(path.read_text(),"restore")
                self.assertEqual(m.state.mood,"restoring")
                self.assertFalse(m.grab().isNull())
            finally:
                for w in list(m.child_windows):w.close()
                m.close()
    def test_developer_studio_launch_and_missing(self):
        calls=[]
        w=DeveloperStudio(finder=lambda n:"/bin/"+n if n=="kate" else None,launcher=lambda e,a:(calls.append((e,a)) or True,1))
        try:
            self.assertFalse(w.open_selected())
            w.table.selectRow(0);self.assertFalse(w.open_selected())
            w.table.selectRow(1);self.assertTrue(w.open_selected())
            self.assertEqual(calls,[("/bin/kate",[])])
        finally:w.close()
    def test_behavior_studio_applies_to_new_mascot(self):
        before=load();w=BehaviorStudio()
        try:
            w.delay.setValue(30);w.mode.setCurrentText("chase");w.animation.setChecked(False)
            QTest.mouseClick(w.apply_button,Qt.MouseButton.LeftButton)
            m=Mascot();m.timer.stop()
            self.assertEqual(m.rest.threshold,30);self.assertEqual(m.behavior.play_mode,"chase")
            self.assertFalse(m.behavior.idle_animation);m.close()
        finally:w.close();save(before)
    def test_theme_switch_changes_actual_layout(self):
        before=load();w=Hub()
        try:
            for name,cols in (("paper",1),("arcade",4),("aurora",3)):
                w.theme_choice.setCurrentIndex(w.theme_choice.findData(name))
                self.assertEqual(w.theme.id,name)
                self.assertEqual(load()["theme"],name)
                for i,b in enumerate(w.buttons.values()):
                    pos=w.grid.getItemPosition(w.grid.indexOf(b))
                    self.assertEqual(pos[:2],(i//cols,i%cols))
                self.assertIn(w.theme.accent,w.styleSheet())
        finally:w.close();save(before)
    def test_custom_theme_import_and_reload(self):
        from dataclasses import replace
        from themes import AURORA
        from theme_store import write_theme
        before=load();w=Hub()
        try:
            t=replace(AURORA,id="fixture-theme",name="Fixture",accent="#123456")
            p=Path(scratch.name)/"fixture.json";write_theme(p,t)
            self.assertEqual(w.import_theme(p),t)
            self.assertIn("#123456",w.styleSheet())
            other=Hub()
            try:self.assertEqual(other.theme,t)
            finally:other.close()
            write_theme(p,AURORA)
            with self.assertRaises(ValueError):w.import_theme(p)
            self.assertEqual(w.theme,t)
        finally:w.close();save(before)
    def test_theme_undo_restores_layout_and_preferences(self):
        before=load();save(dict(before,theme="aurora"));w=Hub()
        try:
            self.assertFalse(w.undo_theme())
            w.theme_choice.setCurrentIndex(w.theme_choice.findData("paper"))
            self.assertTrue(w.undo_button.isEnabled())
            QTest.mouseClick(w.undo_button,Qt.MouseButton.LeftButton)
            self.assertEqual(w.theme.id,"aurora");self.assertEqual(load()["theme"],"aurora")
            self.assertFalse(w.undo_button.isEnabled())
            self.assertEqual(w.grid.getItemPosition(w.grid.indexOf(list(w.buttons.values())[1]))[:2],(0,1))
        finally:w.close();save(before)
    def test_theme_editor_validates_and_saves(self):
        saved=[];w=ThemeEditor(installer=saved.append)
        try:
            w.fields["accent"].setText("invalid")
            self.assertFalse(w.save_button.isEnabled())
            self.assertFalse(w.save_theme());self.assertFalse(saved)
            w.fields["accent"].setText("#123456")
            w.radius.setValue(7)
            self.assertTrue(w.save_theme())
            self.assertEqual(saved[0].accent,"#123456")
            self.assertEqual(saved[0].radius,7)
            self.assertIn("#123456",w.styleSheet())
        finally:w.close()
    def test_file_manager_choice_routes_live_across_surfaces(self):
        before=load();calls=[]
        launcher=lambda e,a:(calls.append((e,a)) or True,1)
        w=Hub(launcher=launcher);b=Bubble(launcher=launcher);m=Mascot()
        try:
            m.timer.stop()
            for name,args in (("nemo",["--no-desktop"]),("dolphin",[])):
                save(dict(before,file_manager=name))
                calls.clear()
                w.buttons["Files"].click()
                w.dock_buttons["Files"].click()
                b.shortcut_buttons["Files"].click()
                self.assertTrue(m.open_files(launcher=launcher))
                self.assertEqual(calls,[(name,args)]*4)
            self.assertFalse(m.open_files(launcher=lambda e,a:(False,0)))
            self.assertIn("unavailable",m.toolTip())
        finally:w.close();b.close();m.close();save(before)
    def test_workspace_dock_positions_and_launch(self):
        before=load();calls=[];w=Hub(launcher=lambda e,a:(calls.append((e,a)) or True,1))
        try:
            for name,layout in (("paper",w.dock_left),("arcade",w.dock_right),("aurora",w.dock_bottom)):
                w.theme_choice.setCurrentIndex(w.theme_choice.findData(name))
                self.assertEqual(layout.count(),3)
                self.assertGreaterEqual(layout.indexOf(w.dock_buttons["Files"]),0)
                QTest.mouseClick(w.dock_buttons["Files"],Qt.MouseButton.LeftButton)
            self.assertEqual(calls,[("dolphin",[])]*3)
        finally:w.close();save(before)
    def test_workspace_filter(self):
        w=Hub();w.show();app.processEvents()
        try:
            w.search.setText("  developer ")
            self.assertFalse(w.buttons["Developer Studio"].isHidden())
            self.assertTrue(w.buttons["Files"].isHidden())
            self.assertEqual(w.status.text(),"1 matching apps")
            w.search.setText("not an application")
            self.assertTrue(all(b.isHidden() for b in w.buttons.values()))
            w.search.clear()
            self.assertTrue(all(not b.isHidden() for b in w.buttons.values()))
        finally:w.close()
    def test_custom_dock_favorites(self):
        before=load();save(dict(before,favorites=["Developer Studio","Files","missing"]))
        try:
            w=Hub();self.assertEqual(list(w.dock_buttons),["Developer Studio","Files"]);w.close()
        finally:save(before)
    def test_favorites_apply_replaces_buttons(self):
        before=load();w=Hub()
        try:
            w.set_favorites(["Developer Studio","Files"])
            self.assertEqual(list(w.dock_buttons),["Developer Studio","Files"])
            self.assertEqual(load()["favorites"],["Developer Studio","Files"])
            w.set_favorites([]);self.assertFalse(w.dock_buttons)
        finally:w.close();save(before)
    def test_workspace_long_layout_can_scroll(self):
        before=load();w=Hub()
        try:
            w.theme_choice.setCurrentIndex(w.theme_choice.findData("paper"))
            w.resize(640,400);w.show();app.processEvents()
            self.assertIs(w.scroll.widget(),w.app_surface)
            self.assertGreater(w.scroll.verticalScrollBar().maximum(),0)
            w.scroll.verticalScrollBar().setValue(w.scroll.verticalScrollBar().maximum())
            self.assertGreater(w.scroll.verticalScrollBar().value(),0)
        finally:w.close();save(before)
    def test_theme_color_picker_accept_and_cancel(self):
        from PyQt6.QtGui import QColor
        from theme_editor import QColorDialog
        w=ThemeEditor()
        try:
            with patch.object(QColorDialog,"getColor",return_value=QColor("#abcdef")):
                self.assertTrue(w.pick_color("accent"))
            self.assertEqual(w.current().accent,"#abcdef")
            with patch.object(QColorDialog,"getColor",return_value=QColor()):
                self.assertFalse(w.pick_color("accent"))
            self.assertEqual(w.current().accent,"#abcdef")
            self.assertFalse(w.pick_color("id"))
        finally:w.close()
    def test_bubble_theme_palette_and_fallback(self):
        before=load()
        try:
            save(dict(before,theme="paper"));w=Bubble()
            # The island paints its own glass, so the palette shows up in the
            # text and button colours rather than in a background rule.
            self.assertEqual(w.active_theme.id,"paper")
            self.assertIn(w.active_theme.text,w.body.styleSheet())
            self.assertIn(w.active_theme.accent,w.body.styleSheet())
            self.assertEqual(w.apply_theme().id,"paper")
            save(dict(before,theme="missing"));self.assertEqual(w.apply_theme().id,"aurora")
            self.assertEqual(w.active_theme.id,"aurora");w.close()
        finally:save(before)
    def test_bubble_expand_and_launch(self):
        calls=[];w=Bubble(launcher=lambda e,a:(calls.append((e,a)) or True,1))
        try:
            w.show();app.processEvents();self.assertTrue(w.shortcuts.isHidden())
            QTest.mouseClick(w.expand,Qt.MouseButton.LeftButton)
            self.assertFalse(w.shortcuts.isHidden())
            QTest.mouseClick(w.shortcut_buttons["Mascot"],Qt.MouseButton.LeftButton)
            self.assertTrue(calls[0][1][0].endswith("mascot_studio.py"))
            self.assertFalse(w.open_component("unknown.py"));self.assertEqual(len(calls),1)
            QTest.mouseClick(w.expand,Qt.MouseButton.LeftButton)
            self.assertTrue(w.shortcuts.isHidden())
        finally:w.close()
    def test_bubble_follows_external_theme_change(self):
        before=load();save(dict(before,theme="aurora"));w=Bubble()
        try:
            save(dict(before,theme="arcade"));w.tick()
            self.assertEqual(w.active_theme.id,"arcade")
            self.assertIn("#6142a0",w.body.styleSheet())
            with patch.object(w.body,"setStyleSheet") as changed:
                w.tick();changed.assert_not_called()
        finally:w.close();save(before)
    def test_bubble_status_expands_and_refreshes(self):
        from system_status import Status
        values=[Status(20,60),Status(75,3661)]
        w=Bubble(status_provider=lambda:values[0])
        try:
            w.show();self.assertFalse(w.stat_cells["ram"].isVisible())
            w.toggle_shortcuts();self.assertEqual(w.stat_cells["ram"].value.text(),"20%")
            values.pop(0);w.tick()
            self.assertEqual(w.stat_cells["ram"].value.text(),"75%")
            self.assertEqual(w.stat_cells["disk"].value.text()[-1],"%" if w.stat_cells["disk"].value.text()!="—" else "—")
            w.toggle_shortcuts();self.assertFalse(w.stat_cells["ram"].isVisible())
        finally:w.close()
    def test_bubble_opacity_persistence(self):
        before=load();w=Bubble()
        try:
            self.assertEqual(w.opacity.minimum(),35)
            w.opacity.setValue(75)
            self.assertEqual(load()["bubble_opacity"],75)
            other=Bubble()
            try:self.assertEqual(other.opacity.value(),75)
            finally:other.close()
        finally:w.close();save(before)
    def test_exe_launch_uses_reviewed_private_copy(self):
        from test_pe_inspect import fixture
        from PyQt6.QtCore import QProcess
        from exe_stage import stage_exe
        w=RuntimeWindow()
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"sample.exe";original=fixture();p.write_bytes(original)
                def replace_after_staging(path,identity):
                    stage,target=stage_exe(path,identity)
                    p.write_bytes(b"replacement")
                    return stage,target
                with patch("runtime_window.shutil.which",side_effect=lambda name: "/usr/bin/"+name if name=="wine" else None):
                    w.show_report(str(p));w.exe_trust.setChecked(True)
                    self.assertTrue(w.run_button.isEnabled())
                    with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes),patch("runtime_window.stage_exe",side_effect=replace_after_staging),patch("runtime_window.require_scan",return_value="Fixture verdict") as scan,patch.object(QProcess,"start") as start:
                        w.launch()
                        start.assert_called_once()
                    self.assertEqual(w.process.program(),"wine")
                    target=Path(w.process.arguments()[0])
                    self.assertNotEqual(target,p)
                    self.assertEqual(target.read_bytes(),original)
                    scan.assert_called_once_with(target,w.exe_identity.sha256)
                    self.assertEqual(p.read_bytes(),b"replacement")
                    w.cleanup_exe_stage()
                    self.assertFalse(target.exists())
        finally:w.cleanup_exe_stage();w.close()
    def test_exe_scan_blocks_launch_and_cleans_stage(self):
        from test_pe_inspect import fixture
        from PyQt6.QtCore import QProcess
        w=RuntimeWindow()
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"sample.exe";p.write_bytes(fixture())
                targets=[]
                def blocked(path,digest):
                    targets.append(path)
                    raise ValueError("Scanner blocked fixture")
                with patch("runtime_window.shutil.which",side_effect=lambda name: "/usr/bin/"+name if name=="wine" else None):
                    w.show_report(str(p));w.exe_trust.setChecked(True)
                    self.assertTrue(w.run_button.isEnabled())
                    with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes),patch.object(QMessageBox,"warning") as warn,patch("runtime_window.require_scan",side_effect=blocked),patch.object(QProcess,"start") as start:
                        w.launch()
                        start.assert_not_called()
                        warn.assert_called_once()
                    self.assertEqual(len(targets),1)
                    self.assertFalse(targets[0].exists())
                    self.assertIsNone(w.exe_stage)
                    self.assertIsNone(w.process)
        finally:w.cleanup_exe_stage();w.close()
    def test_exe_identity_rechecked_after_consent(self):
        from test_pe_inspect import fixture
        w=RuntimeWindow()
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"sample.exe";p.write_bytes(fixture())
                with patch("runtime_window.shutil.which",side_effect=lambda name: "/usr/bin/"+name if name=="wine" else None):
                    w.show_report(str(p));w.exe_trust.setChecked(True)
                    self.assertTrue(w.run_button.isEnabled())
                    self.assertIn("SHA256:",w.details.toPlainText())
                    def change_during_confirmation(*args):
                        p.write_bytes(fixture()+b"changed")
                        return QMessageBox.StandardButton.Yes
                    with patch.object(QMessageBox,"question",side_effect=change_during_confirmation),patch.object(QMessageBox,"warning") as warn:
                        w.launch()
                        warn.assert_called_once()
                    self.assertIsNone(w.process)
                    self.assertFalse(w.run_button.isEnabled())
                    self.assertIsNone(w.exe_identity)
                    w.show_report(str(p))
                    self.assertFalse(w.exe_trust.isChecked())
        finally:w.close()
    def test_exe_vm_transfer_requires_explicit_consent(self):
        from test_pe_inspect import fixture
        from PyQt6.QtWidgets import QFileDialog
        w=RuntimeWindow()
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"sample.exe";p.write_bytes(fixture())
                dest=Path(d)/"transfer.iso"
                with patch("runtime_window.shutil.which",side_effect=lambda name: "/usr/bin/"+name if name in ("virsh","wine","xorriso") else None):
                    w.show_report(str(p))
                    self.assertTrue(w.vm_media_button.isEnabled())
                    self.assertFalse(w.run_button.isEnabled())
                    with patch.object(QFileDialog,"getSaveFileName",return_value=(str(dest),"ISO")),patch("runtime_window.export_media",return_value=dest) as export:
                        with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.No):
                            self.assertFalse(w.prepare_vm_media())
                        export.assert_not_called()
                        with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
                            self.assertTrue(w.prepare_vm_media())
                        export.assert_called_once_with(str(p),w.exe_identity,str(dest))
                    self.assertIsNone(w.process)
                    w.exe_trust.setChecked(True)
                    self.assertFalse(w.vm_media_button.isEnabled())
        finally:w.close()
    def test_proton_game_launch_requires_trust_engine_and_scan(self):
        from test_pe_inspect import fixture
        from PyQt6.QtWidgets import QFileDialog
        from PyQt6.QtCore import QProcess
        w=RuntimeWindow()
        try:
            with tempfile.TemporaryDirectory(dir=scratch.name) as d:
                root=Path(d);game=root/"game.exe";game.write_bytes(fixture())
                proton=root/"Proton";proton.mkdir()
                (proton/"toolmanifest.vdf").write_text("fixture")
                for tool in (proton/"proton",root/"umu-run"):
                    tool.write_text("#!/bin/sh\nexit 0\n");tool.chmod(0o700)
                launcher=str(root/"umu-run")
                def finder(name):
                    return launcher if name in ("umu-run",launcher) else ("/usr/bin/virsh" if name=="virsh" else None)
                with patch("runtime_window.shutil.which",side_effect=finder):
                    w.show_report(str(game));w.exe_game.setChecked(True)
                    self.assertFalse(w.proton_button.isEnabled())
                    self.assertFalse(w.run_button.isEnabled())
                    w.exe_trust.setChecked(True)
                    self.assertTrue(w.proton_button.isEnabled())
                    self.assertFalse(w.run_button.isEnabled())
                    with patch.object(QFileDialog,"getExistingDirectory",return_value=str(proton)):
                        self.assertTrue(w.choose_proton())
                    self.assertTrue(w.run_button.isEnabled())
                    with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.No),patch("runtime_window.require_scan") as scan:
                        w.launch();scan.assert_not_called()
                    self.assertIsNone(w.process)
                    with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes),patch("runtime_window.require_scan",return_value="Fixture verdict") as scan,patch.object(QProcess,"start") as start:
                        w.launch();start.assert_called_once()
                    self.assertEqual(w.process.program(),launcher)
                    target=Path(w.process.arguments()[0])
                    self.assertNotEqual(target,game)
                    self.assertEqual(target.read_bytes(),game.read_bytes())
                    scan.assert_called_once_with(target,w.exe_identity.sha256)
                    self.assertEqual(w.process.processEnvironment().value("PROTONPATH"),str(proton))
                    self.assertEqual(w.process.processEnvironment().value("PROTONFIXES_DISABLE"),"1")
                    w.cleanup_exe_stage()
                    w.show_report(str(game))
                    self.assertIsNone(w.proton_dir)
                    self.assertFalse(w.run_button.isEnabled())
        finally:w.cleanup_exe_stage();w.close()
    def test_file_manager_previews_do_not_change_default(self):
        from file_manager_setup import FileManagerSetup
        before=load();calls=[]
        w=FileManagerSetup(checker=lambda name:True,
            apply_default=lambda name:self.fail("Preview must not change default"),
            launcher=lambda program,args:(calls.append((program,args)) or True,1))
        try:
            w.show();app.processEvents()
            for name,args in (("dolphin",[str(Path.home())]),("nemo",["--no-desktop",str(Path.home())])):
                preview=w.previews[name]
                self.assertFalse(preview.grab().isNull())
                self.assertTrue(preview.open_preview())
                self.assertEqual(calls[-1],(name,args))
            self.assertEqual(load(),before)
            self.assertNotEqual(w.previews["dolphin"].grab().toImage(),w.previews["nemo"].grab().toImage())
        finally:w.close()
        w=FileManagerSetup(checker=lambda name:False,launcher=lambda *args:self.fail("Unavailable preview launched"))
        try:self.assertFalse(w.previews["nemo"].open_preview())
        finally:w.close()
    def test_first_workspace_file_manager_setup(self):
        from file_manager_setup import FileManagerSetup
        from PyQt6.QtWidgets import QDialog
        before=load();calls=[]
        try:
            save(dict(before,file_manager_setup_done=False))
            w=FileManagerSetup(checker=lambda name:True,apply_default=lambda name:calls.append(name))
            try:
                w.reject()
                self.assertFalse(load()["file_manager_setup_done"])
                self.assertEqual(calls,[])
                w.choices["nemo"].setChecked(True)
                self.assertTrue(w.apply())
                self.assertEqual(calls,["nemo"])
                self.assertEqual(load()["file_manager"],"nemo")
                self.assertTrue(load()["file_manager_setup_done"])
                self.assertEqual(w.result(),QDialog.DialogCode.Accepted)
            finally:w.close()
            save(dict(before,file_manager_setup_done=False))
            def fail(name):raise ValueError("association failed")
            w=FileManagerSetup(checker=lambda name:name=="dolphin",apply_default=fail)
            try:
                self.assertFalse(w.choices["nemo"].isEnabled())
                w.choices["dolphin"].setChecked(True)
                self.assertFalse(w.apply())
                self.assertFalse(load()["file_manager_setup_done"])
                self.assertIn("association failed",w.status.text())
                self.assertTrue(w.keep())
                self.assertTrue(load()["file_manager_setup_done"])
                self.assertEqual(load()["file_manager"],before["file_manager"])
            finally:w.close()
        finally:save(before)
    def test_default_file_manager_settings_confirmation(self):
        before=load();w=Settings()
        try:
            w.file_manager.setCurrentIndex(w.file_manager.findData("nemo"))
            with patch("settings.available",return_value=True),patch("settings.set_default",return_value="nemo") as apply:
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.No):
                    self.assertFalse(w.apply_file_manager())
                apply.assert_not_called()
                self.assertEqual(load()["file_manager"],before["file_manager"])
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
                    self.assertTrue(w.apply_file_manager())
                apply.assert_called_once_with("nemo")
                self.assertEqual(load()["file_manager"],"nemo")
            w2=Settings()
            try:self.assertEqual(w2.file_manager.currentData(),"nemo")
            finally:w2.close()
        finally:w.close();save(before)
    def test_file_manager_entry_only_reviews_exe(self):
        from test_pe_inspect import fixture
        from review_entry import review_argument
        from PyQt6.QtCore import QProcess
        w=RuntimeWindow()
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"sample ; name.exe";p.write_bytes(fixture())
                with patch("runtime_window.shutil.which",side_effect=lambda name: "/usr/bin/"+name if name in ("virsh","wine") else None),patch.object(QProcess,"start") as start:
                    w.show_report(review_argument(["--review-exe",str(p)]))
                    self.assertEqual(w.selected,str(p))
                    self.assertFalse(w.exe_trust.isChecked())
                    self.assertFalse(w.run_button.isEnabled())
                    self.assertIn("SHA256:",w.details.toPlainText())
                    self.assertIsNone(w.process)
                    start.assert_not_called()
        finally:w.close()
    def test_exe_routing_ui_trust_and_consent(self):
        from test_pe_inspect import fixture
        w=RuntimeWindow()
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"sample.exe";p.write_bytes(fixture())
                with patch("runtime_window.shutil.which",side_effect=lambda name: "/usr/bin/"+name if name in ("wine","virsh","steam") else None):
                    w.show_report(str(p))
                    self.assertFalse(w.run_button.isEnabled())
                    self.assertIn("windows-vm-review",w.details.toPlainText())
                    with patch.object(QMessageBox,"warning"):
                        w.launch()
                    self.assertIsNone(w.process)
                    w.exe_trust.setChecked(True)
                    self.assertTrue(w.run_button.isEnabled())
                    self.assertIn("wine-review",w.details.toPlainText())
                    with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.No):
                        w.launch()
                    self.assertIsNone(w.process)
                    w.exe_game.setChecked(True)
                    self.assertFalse(w.run_button.isEnabled())
                    self.assertIn("proton-review",w.details.toPlainText())
                    w.show_report(str(p))
                    self.assertFalse(w.exe_trust.isChecked())
                    self.assertFalse(w.exe_game.isChecked())
                    self.assertFalse(w.run_button.isEnabled())
                    w.exe_trust.setChecked(True)
                    p.write_bytes(b"MZ")
                    with patch.object(QMessageBox,"warning"):
                        w.launch()
                    self.assertIsNone(w.process)
        finally:w.close()
    def test_runtime_readiness_rejects_invalid_and_missing(self):
        import zipfile
        w=RuntimeWindow()
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"sample.jar"
                p.write_text("invalid")
                w.show_report(str(p));self.assertFalse(w.run_button.isEnabled())
                with zipfile.ZipFile(p,"w") as z:z.writestr("META-INF/MANIFEST.MF","Manifest-Version: 1.0")
                with patch("runtime_window.shutil.which",return_value=None):
                    w.show_report(str(p));self.assertFalse(w.run_button.isEnabled())
                with patch("runtime_window.shutil.which",return_value="/usr/bin/java"):
                    w.show_report(str(p));self.assertTrue(w.run_button.isEnabled())
                self.assertIsNone(w.process)
        finally:w.close()
    def test_runtime_stop_real_child(self):
        from PyQt6.QtCore import QProcess
        w=RuntimeWindow()
        try:
            self.assertFalse(w.stop())
            p=QProcess(w);w.process=p
            p.stateChanged.connect(w.process_state_changed)
            p.finished.connect(w.process_finished)
            p.start(sys.executable,["-c","import time;time.sleep(30)"])
            self.assertTrue(p.waitForStarted(5000))
            self.assertTrue(w.stop_button.isEnabled())
            self.assertTrue(w.stop())
            self.assertTrue(p.waitForFinished(5000))
            self.assertFalse(w.stop_button.isEnabled())
            self.assertIn("Process exited",w.details.toPlainText())
        finally:
            if w.process and w.process.state()!=QProcess.ProcessState.NotRunning:w.process.kill();w.process.waitForFinished(5000)
            w.close()
    def test_runtime_console_captures_real_stdout_and_stderr(self):
        from PyQt6.QtCore import QProcess
        w=RuntimeWindow()
        try:
            p=QProcess(w);w.process=p
            p.readyReadStandardOutput.connect(w.read_output)
            p.readyReadStandardError.connect(w.read_output)
            p.finished.connect(w.process_finished)
            p.start(sys.executable,["-c","import sys;print('FIXTURE_OUT');print('FIXTURE_ERR',file=sys.stderr)"])
            self.assertTrue(p.waitForFinished(5000))
            content=w.details.toPlainText()
            self.assertIn("stdout: FIXTURE_OUT",content)
            self.assertIn("stderr: FIXTURE_ERR",content)
            self.assertIn("Process exited: 0",content)
        finally:w.close()
    def test_apk_install_requires_explicit_confirmation(self):
        import zipfile
        from android_session import AndroidSession
        w=RuntimeWindow()
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"fixture.apk"
                with zipfile.ZipFile(p,"w") as z:z.writestr("AndroidManifest.xml",b"fixture")
                with patch("runtime_window.android_status",return_value=AndroidSession(True,True,"running")):
                    w.show_report(str(p));self.assertTrue(w.apk_button.isEnabled())
                with patch("runtime_window.install_plan",return_value=("/usr/bin/waydroid",("app","install",str(p)))),patch("runtime_window.verify_signature",return_value=__import__("apk_signature").Signature("verified","test fixture only")),patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.No):
                    self.assertFalse(w.install_apk());self.assertIsNone(w.process)
                with patch("runtime_window.android_status",return_value=AndroidSession(False,False,"missing")):
                    w.show_report(str(p));self.assertFalse(w.apk_button.isEnabled())
        finally:w.close()
    def test_android_manager_refresh_and_launch(self):
        from android_manager import AndroidManager
        from android_session import AndroidApp
        calls=[]
        w=AndroidManager(provider=lambda:[AndroidApp("Calendar","org.example.calendar")],planner=lambda package:("waydroid",("app","launch",package)),launcher=lambda e,a:(calls.append((e,a)) or True,1))
        try:
            self.assertFalse(w.launch());self.assertTrue(w.refresh())
            w.apps.setCurrentRow(0);self.assertTrue(w.launch())
            self.assertEqual(calls,[("waydroid",["app","launch","org.example.calendar"])])
        finally:w.close()
    def test_xapk_export_ui(self):
        from io import BytesIO
        import zipfile
        from PyQt6.QtWidgets import QFileDialog
        from android_session import AndroidSession
        w=RuntimeWindow()
        try:
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"test.xapk";out=Path(d)/"export.apk"
                payload=BytesIO()
                with zipfile.ZipFile(payload,"w") as z:z.writestr("AndroidManifest.xml",b"fixture")
                with zipfile.ZipFile(p,"w") as z:z.writestr("base.apk",payload.getvalue())
                with patch("runtime_window.android_status",return_value=AndroidSession(False,False,"missing")):
                    w.show_report(str(p));self.assertTrue(w.export_apk_button.isEnabled())
                    with patch.object(QFileDialog,"getSaveFileName",return_value=("", "")):
                        self.assertFalse(w.export_apk());self.assertFalse(out.exists())
                    with patch.object(QFileDialog,"getSaveFileName",return_value=(str(out),"")):
                        self.assertTrue(w.export_apk())
                    self.assertEqual(out.read_bytes(),payload.getvalue())
                    self.assertIn("no installation performed",w.details.toPlainText())
                    self.assertIsNone(w.process)
        finally:w.close()
    def test_android_session_controls(self):
        from android_manager import AndroidManager
        calls=[]
        w=AndroidManager(session_planner=lambda a:("waydroid",("session",a)),launcher=lambda e,a:(calls.append((e,a)) or True,1))
        try:
            self.assertTrue(w.session_action("start"))
            with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.No):
                self.assertFalse(w.session_action("stop"))
            with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):
                self.assertTrue(w.session_action("stop"))
            self.assertEqual(calls,[("waydroid",["session","start"]),("waydroid",["session","stop"])])
        finally:w.close()
    def test_windows_bridge_explicit_selection_and_consent(self):
        from windows_bridge import WindowsBridge
        from windows_vm import Guest
        key="12345678-1234-1234-1234-123456789abc";calls=[]
        w=WindowsBridge(provider=lambda uri:[Guest(key,"Test VM","shut off")],starter=lambda uri,k:calls.append((uri,k)))
        try:
            self.assertFalse(w.action("start"));self.assertTrue(w.refresh())
            w.items.setCurrentRow(0)
            with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.No):self.assertFalse(w.action("start"))
            self.assertFalse(calls)
            with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):self.assertTrue(w.action("start"))
            self.assertEqual(calls,[("qemu:///session",key)])
            w.connection.setCurrentIndex(1);self.assertEqual(w.items.count(),0)
        finally:w.close()
    def test_windows_bridge_console_launch(self):
        from windows_bridge import WindowsBridge
        from windows_vm import Guest
        key="12345678-1234-1234-1234-123456789abc";calls=[]
        w=WindowsBridge(provider=lambda _: [Guest(key,"Guest","running")],viewer=lambda uri,k:("virt-viewer",("--connect",uri,k)),launcher=lambda p,a:(calls.append((p,a)) or True,1))
        try:
            self.assertFalse(w.open_console());self.assertTrue(w.refresh())
            w.items.setCurrentRow(0);self.assertTrue(w.open_console())
            self.assertEqual(calls,[("virt-viewer",["--connect","qemu:///session",key])])
            w.connection.setCurrentIndex(1);self.assertFalse(w.open_console())
        finally:w.close()
    def test_windows_bridge_readiness_panel(self):
        from windows_bridge import WindowsBridge
        from vm_readiness import Readiness
        w=WindowsBridge(readiness=lambda:Readiness((("virsh",True),),True,False,16384,100))
        try:
            w.check_host()
            self.assertIn("KVM: not accessible",w.host_status.text())
            self.assertIn("16384 MiB",w.host_status.text())
        finally:w.close()
    def test_species_signature_motion_respects_pause_and_feedback(self):
        from signature_motion import PROFILES
        w=Mascot()
        try:
            w.timer.stop();w.state.paused=True
            self.assertFalse(w.start_signature())
            w.state.paused=False;w.state.reduced_motion=True
            self.assertFalse(w.start_signature())
            w.state.reduced_motion=False
            self.assertTrue(w.start_signature())
            self.assertIsNotNone(w.signature_start)
            self.assertIn(w.selection.species,PROFILES)
            w.show_feedback("reading","test")
            self.assertIsNone(w.signature_start);self.assertFalse(w.start_signature())
        finally:w.close()
    def test_signature_preview_changes_with_species(self):
        from mascot_studio import MascotStudio
        from signature_motion import PROFILES
        w=MascotStudio()
        try:
            with patch("mascot_studio.load",return_value={"reduced_motion":False}):
                self.assertTrue(w.preview.start_motion())
                self.assertTrue(w.preview.timer.isActive())
                w.species.setCurrentIndex((w.species.currentIndex()+1)%w.species.count())
                self.assertFalse(w.preview.timer.isActive())
                self.assertIn(PROFILES[w.selected().species].name,w.description.text())
            with patch("mascot_studio.load",return_value={"reduced_motion":True}):
                self.assertFalse(w.preview.start_motion())
        finally:w.close()
    def test_companion_private_and_gaming_block_motion(self):
        from companion_events import Activity
        w=Mascot()
        try:
            w.timer.stop()
            self.assertTrue(w.start_signature())
            self.assertEqual(w.set_activity(Activity(private=True,music=True)).mode,"incognito")
            self.assertIsNone(w.signature_start);self.assertFalse(w.start_signature())
            self.assertEqual(w.set_activity(Activity(gaming=True)).mode,"gaming")
            self.assertFalse(w.start_signature())
            w.set_activity(Activity())
            self.assertTrue(w.start_signature())
        finally:w.close()
    def test_activity_freeze_does_not_move_or_react_to_cursor(self):
        from companion_events import Activity
        from PyQt6.QtCore import QRect,QPoint
        w=Mascot()
        try:
            w.timer.stop()
            for activity in (Activity(private=True),Activity(gaming=True),Activity(paused=True),Activity(reduced_motion=True)):
                w.set_activity(activity);w.state.set_mood("surprised")
                before=(w.state.x,w.state.y)
                w.advance_play(QRect(0,0,800,600),QPoint(20,20),.05)
                self.assertEqual(before,(w.state.x,w.state.y))
                self.assertFalse(w.proximity.near)
                self.assertEqual(w.state.mood,"happy")
                self.assertFalse(w.observe_cursor(w.mapToGlobal(w.rect().center())))
            w.set_activity(Activity());self.assertTrue(w.start_signature())
            w.toggle_sleep();self.assertIsNone(w.signature_start)
        finally:w.close()
    def test_manual_private_mode_changes_actual_render(self):
        w=Mascot()
        try:
            w.timer.stop();w.state.reduced_motion=True;w.show();app.processEvents()
            before=w.grab().toImage()
            self.assertEqual(w.select_activity("private").mode,"incognito")
            app.processEvents();after=w.grab().toImage()
            self.assertNotEqual(before,after)
            self.assertEqual(w.select_activity("normal").mode,"normal")
            app.processEvents();self.assertEqual(before,w.grab().toImage())
            with self.assertRaises(ValueError):w.select_activity("invalid")
        finally:w.close()
    def test_music_mode_render_and_stationary_media(self):
        from PyQt6.QtCore import QRect,QPoint
        import time
        w=Mascot()
        try:
            w.timer.stop();w.show();w.state.reduced_motion=False
            w.select_activity("music")
            w.activity_started=time.monotonic()-.2
            a=w.grab().toImage()
            w.activity_started=time.monotonic()-1
            b=w.grab().toImage()
            self.assertNotEqual(a,b)
            before=(w.state.x,w.state.y)
            w.advance_play(QRect(0,0,800,600),QPoint(20,20),.05)
            self.assertEqual(before,(w.state.x,w.state.y))
            w.select_activity("video")
            w.advance_play(QRect(0,0,800,600),QPoint(20,20),.05)
            self.assertEqual(before,(w.state.x,w.state.y))
        finally:w.close()
    def test_opt_in_media_poll_and_manual_override(self):
        w=Mascot()
        try:
            w.timer.stop()
            with patch("mascot.shutil.which",return_value=None):
                self.assertFalse(w.auto_media);w.toggle_auto_media(True)
                self.assertTrue(w.media_timer.isActive())
                w.select_activity("private")
                self.assertFalse(w.auto_media);self.assertFalse(w.media_timer.isActive())
            self.assertEqual(w.current_reaction().mode,"incognito")
        finally:w.close()
    def test_media_real_subprocess_status_and_disable(self):
        from PyQt6.QtCore import QProcess
        w=Mascot()
        try:
            w.timer.stop()
            with tempfile.TemporaryDirectory() as d:
                tool=Path(d)/"playerctl"
                tool.write_text("#!/bin/sh\n[ \"$1\" = --all-players ] && [ \"$2\" = status ] || exit 1\nprintf 'Playing\\n'\n")
                tool.chmod(0o700)
                with patch("mascot.shutil.which",return_value=str(tool)):
                    w.toggle_auto_media(True)
                    if w.media_process.state()!=QProcess.ProcessState.NotRunning:
                        self.assertTrue(w.media_process.waitForFinished(3000))
                    app.processEvents()
                    self.assertEqual(w.current_reaction().mode,"music")
                    w.toggle_auto_media(False)
                    self.assertEqual(w.current_reaction().mode,"normal")
                    self.assertFalse(w.media_timer.isActive())
                with patch("mascot.shutil.which",return_value=None):
                    w.toggle_auto_media(True)
                    self.assertEqual(w.current_reaction().mode,"normal")
                    w.select_activity("private")
                    self.assertFalse(w.auto_media)
                    self.assertEqual(w.current_reaction().mode,"incognito")
        finally:w.close()
    def test_media_awake_and_manual_sleep_priority(self):
        from companion_events import Activity
        w=Mascot()
        try:
            w.timer.stop();w.rest.threshold=.1
            w.select_activity("music")
            for _ in range(5):self.assertFalse(w.update_rest(QPoint(0,0),.1))
            self.assertTrue(w.toggle_sleep())
            self.assertTrue(w.update_rest(QPoint(0,0),.1))
            self.assertTrue(w.toggle_sleep())
            w.set_activity(Activity(paused=True,reduced_motion=True))
            w.apply_media_playing(True)
            self.assertTrue(w.activity.paused);self.assertTrue(w.activity.reduced_motion)
            self.assertFalse(w.current_reaction().animated)
        finally:w.close()
    def test_reference_import_real_png_and_no_overwrite(self):
        from mascot_references import import_reference,reference_path
        from PyQt6.QtGui import QImage,QColor
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/"sheet.png";store=root/"refs"
            image=QImage(60,40,QImage.Format.Format_ARGB32);image.fill(QColor("#415879"))
            self.assertTrue(image.save(str(source)))
            selection=MascotSelection("wolf","normal")
            target=import_reference(selection,source,store)
            self.assertEqual(target,reference_path(selection,store))
            self.assertEqual(QImage(str(target)),image)
            with self.assertRaises(FileExistsError):import_reference(selection,source,store)
            source.write_bytes(b"invalid")
            with self.assertRaises(ValueError):import_reference(MascotSelection("wolf","gaming"),source,store)
            self.assertFalse(reference_path(MascotSelection("wolf","gaming"),store).exists())
    def test_mascot_studio_reference_import_preview(self):
        from PyQt6.QtGui import QImage,QColor
        from PyQt6.QtWidgets import QFileDialog
        from mascot_references import reference_path
        w=MascotStudio()
        try:
            with tempfile.TemporaryDirectory() as d:
                source=Path(d)/"reference.png"
                image=QImage(80,40,QImage.Format.Format_RGB32);image.fill(QColor("red"));self.assertTrue(image.save(str(source)))
                w.species.setCurrentIndex(w.species.findData("turtle"))
                w.form.setCurrentIndex(w.form.findData("coding"))
                target=reference_path(w.selected())
                if target.exists():target.unlink()
                with patch.object(QFileDialog,"getOpenFileName",return_value=(str(source),"PNG")):
                    self.assertTrue(w.choose_reference())
                    self.assertTrue(target.exists())
                    self.assertFalse(w.reference_preview.pixmap().isNull())
                    with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.No):self.assertFalse(w.choose_reference())
                w.form.setCurrentIndex(w.form.findData("normal"))
                self.assertIn("No reference",w.reference_status.text())
                target.unlink()
        finally:w.close()
    def test_jpeg_reference_and_explicit_replacement(self):
        from mascot_references import import_reference
        from PyQt6.QtGui import QImage,QColor
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);source=root/"sheet.jpg";store=root/"refs"
            image=QImage(80,40,QImage.Format.Format_RGB32);image.fill(QColor("red"))
            self.assertTrue(image.save(str(source),"JPEG"))
            selection=MascotSelection("wolf","normal")
            target=import_reference(selection,source,store);before=target.read_bytes()
            image.fill(QColor("blue"));self.assertTrue(image.save(str(source),"JPEG"))
            with self.assertRaises(FileExistsError):import_reference(selection,source,store)
            self.assertEqual(target.read_bytes(),before)
            self.assertEqual(import_reference(selection,source,store,replace=True),target)
            self.assertNotEqual(target.read_bytes(),before)
            self.assertEqual(QImage(str(target)).size(),image.size())
            source.write_bytes(b"invalid");before=target.read_bytes()
            with self.assertRaises(ValueError):import_reference(selection,source,store,replace=True)
            self.assertEqual(target.read_bytes(),before)
    def test_vm_resource_estimate_ui(self):
        from windows_bridge import WindowsBridge
        from vm_readiness import Readiness
        from vm_resources import Plan
        w=WindowsBridge(readiness=lambda:Readiness((),True,True,16384,100),cpu_count=lambda:8)
        try:
            self.assertEqual(w.estimate_resources(),Plan(8192,4,68))
            self.assertIn("8192 MiB RAM / 4 vCPUs / 68 GiB",w.plan_status.text())
            w.readiness=lambda:Readiness((),True,True,4096,100)
            self.assertIsNone(w.estimate_resources())
            self.assertIn("Insufficient",w.plan_status.text())
        finally:w.close()
    def test_windows_bridge_disk_creation_consent(self):
        from windows_bridge import WindowsBridge
        from vm_readiness import Readiness
        from PyQt6.QtWidgets import QFileDialog
        calls=[]
        w=WindowsBridge(cpu_count=lambda:8,disk_creator=lambda p,s:(calls.append((p,s)) or p))
        try:
            with patch.object(QFileDialog,"getSaveFileName",return_value=("/tmp/new.qcow2","")),patch("windows_bridge.inspect_host",return_value=Readiness((),True,True,16384,100)):
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.No):self.assertFalse(w.create_virtual_disk())
                self.assertFalse(calls)
                with patch.object(QMessageBox,"question",return_value=QMessageBox.StandardButton.Yes):self.assertTrue(w.create_virtual_disk())
                self.assertEqual(calls,[("/tmp/new.qcow2",68)])
        finally:w.close()
    def test_installer_iso_review_ui(self):
        from windows_bridge import WindowsBridge
        from PyQt6.QtWidgets import QFileDialog
        w=WindowsBridge()
        try:
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/"test.iso"
                data=bytearray(20*2048);offset=16*2048
                data[offset:offset+7]=b"\x01CD001\x01"
                data[offset+40:offset+72]=b"FIXTURE".ljust(32,b" ")
                path.write_bytes(data)
                with patch.object(QFileDialog,"getOpenFileName",return_value=(str(path),"")):
                    self.assertTrue(w.choose_install_media())
                    self.assertIn("FIXTURE",w.media_status.text())
                    self.assertEqual(w.install_media.path,path)
                    path.write_bytes(b"bad")
                    self.assertFalse(w.choose_install_media())
                    self.assertIsNone(w.install_media)
        finally:w.close()
    def test_guest_disk_review_ui_clears_invalid_selection(self):
        from windows_bridge import WindowsBridge
        from vm_disk import DiskInfo
        from PyQt6.QtWidgets import QFileDialog
        w=WindowsBridge()
        try:
            with patch.object(QFileDialog,"getOpenFileName",return_value=("/tmp/fixture.qcow2","")):
                with patch("windows_bridge.inspect_disk",return_value=DiskInfo(Path("/tmp/fixture.qcow2"),64)):
                    self.assertTrue(w.choose_guest_disk())
                    self.assertIn("64 GiB",w.disk_status.text())
                with patch("windows_bridge.inspect_disk",side_effect=ValueError("invalid image")):
                    self.assertFalse(w.choose_guest_disk())
                    self.assertIsNone(w.guest_disk)
                    self.assertIn("invalid image",w.disk_status.text())
        finally:w.close()
    def test_installation_modes_bilingual_selection_and_persistence(self):
        from install_profiles_ui import InstallationModes
        from install_profiles import CORE,PROFILES
        from PyQt6.QtWidgets import QDialog
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"prefs.json"
            reader=lambda:load(path)
            from preferences import commit_profile_change
            committer=lambda *args,**kwargs:commit_profile_change(*args,path=path,**kwargs)
            w=InstallationModes(reader=reader,committer=committer)
            try:
                w.show();app.processEvents()
                self.assertEqual(set(w.choices),set(PROFILES))
                self.assertTrue(w.core.isChecked())
                self.assertFalse(w.core.isEnabled())
                self.assertEqual(w.selected(),())
                self.assertIn("clamav",w.preview.toPlainText())
                for key in ("gaming","office","cybersecurity"):
                    QTest.mouseClick(w.choices[key],Qt.MouseButton.LeftButton)
                self.assertEqual(set(w.selected()),{"gaming","office","cybersecurity"})
                self.assertIn("libreoffice",w.preview.toPlainText())
                self.assertIn("3 modes selected",w.summary.text())
                w.language.setCurrentIndex(w.language.findData("ar"))
                app.processEvents()
                self.assertEqual(w.layoutDirection(),Qt.LayoutDirection.RightToLeft)
                self.assertEqual(w.choices["office"].text(),PROFILES["office"].title_ar)
                QTest.mouseClick(w.choices["creative"],Qt.MouseButton.LeftButton)
                self.assertTrue(w.choices["creative"].isChecked())
                QTest.mouseClick(w.choices["creative"],Qt.MouseButton.LeftButton)
                self.assertFalse(w.choices["creative"].isChecked())
                self.assertFalse(w.grab().isNull())
                QTest.mouseClick(w.save_button,Qt.MouseButton.LeftButton)
                self.assertEqual(w.result(),QDialog.DialogCode.Accepted)
                self.assertEqual(set(reader()["installation_modes"]),{"gaming","office","cybersecurity"})
                self.assertEqual(reader()["installation_modes_language"],"ar")
            finally:w.close()
            reopened=InstallationModes(reader=reader,committer=committer)
            try:
                self.assertEqual(reopened.language.currentData(),"ar")
                self.assertEqual(set(reopened.selected()),{"gaming","office","cybersecurity"})
                reopened.choices["gaming"].setChecked(False)
                reopened.reject()
                self.assertIn("gaming",reader()["installation_modes"])
            finally:reopened.close()
    def test_installation_modes_save_failure(self):
        from install_profiles_ui import InstallationModes
        from preferences import DEFAULTS
        def fail(*args,**kwargs):
            raise OSError("fixture")
        w=InstallationModes(reader=lambda:dict(DEFAULTS),committer=fail)
        try:
            w.choices["creative"].setChecked(True)
            self.assertFalse(w.save_choices())
            self.assertIn("Could not save",w.status.text())
        finally:w.close()
    def test_installation_modes_async_package_review(self):
        from install_profiles_ui import InstallationModes
        from preferences import DEFAULTS
        from PyQt6.QtCore import QProcess
        import json
        import time
        report={"profiles":["office"],"already_installed":["clamav"],
                "missing":["libreoffice"],"simulation":{"status":"simulated",
                "changes":["Inst libreoffice (fixture)"],"detail":""}}
        code="import time;time.sleep(0.15);print("+repr(json.dumps(report))+")"
        w=InstallationModes(reader=lambda:dict(DEFAULTS),
                            review_command=(sys.executable,"-c",code))
        def wait_for_review():
            deadline=time.monotonic()+5
            while w.review_process.state()!=QProcess.ProcessState.NotRunning and time.monotonic()<deadline:
                QTest.qWait(25)
            self.assertEqual(w.review_process.state(),QProcess.ProcessState.NotRunning)
            app.processEvents()
        try:
            w.show();app.processEvents()
            w.choices["office"].setChecked(True)
            QTest.mouseClick(w.review_button,Qt.MouseButton.LeftButton)
            self.assertFalse(w.review_button.isEnabled())
            wait_for_review()
            self.assertIn("Actually installed: clamav",w.review_result.toPlainText())
            self.assertIn("Not fully installed: libreoffice",w.review_result.toPlainText())
            self.assertIn("nothing installed",w.review_result.toPlainText())
            QTest.mouseClick(w.review_button,Qt.MouseButton.LeftButton)
            w.choices["gaming"].setChecked(True)
            wait_for_review()
            self.assertTrue(w.review_result.isHidden())
            self.assertEqual(w.review_result.toPlainText(),"")
        finally:w.close()

    def test_installation_modes_failed_package_review_unknown(self):
        from install_profiles_ui import InstallationModes
        from preferences import DEFAULTS
        from PyQt6.QtCore import QProcess
        w=InstallationModes(reader=lambda:dict(DEFAULTS),
                            review_command=(sys.executable,"-c","raise SystemExit(1)"))
        try:
            w.show();app.processEvents()
            QTest.mouseClick(w.review_button,Qt.MouseButton.LeftButton)
            for _ in range(200):
                if w.review_process.state()==QProcess.ProcessState.NotRunning:break
                QTest.qWait(25)
            app.processEvents()
            self.assertTrue(w.review_button.isEnabled())
            self.assertIn("installed status unknown",w.review_result.toPlainText())
        finally:w.close()

    def test_storage_preflight_settings_entry(self):
        from PyQt6.QtWidgets import QPushButton
        w=Settings()
        try:
            button=next(b for b in w.findChildren(QPushButton)
                        if b.text()=="Storage preflight — read-only")
            with patch("settings.StoragePreflightDialog") as dialog:
                QTest.mouseClick(button,Qt.MouseButton.LeftButton)
                dialog.assert_called_once_with(w)
                dialog.return_value.exec.assert_called_once()
        finally:w.close()

    def test_defensive_lab_settings_entry(self):
        w=Settings()
        try:
            w.show();app.processEvents()
            with patch("settings.DefensiveLab") as dialog:
                QTest.mouseClick(w.lab_button,Qt.MouseButton.LeftButton)
                dialog.assert_called_once_with(w)
                dialog.return_value.exec.assert_called_once()
        finally:w.close()

    def test_defensive_lab_real_inventory_integrity_and_rtl(self):
        from defense_lab_ui import DefensiveLab
        from defense_lab import LAB_PACKAGES
        from preferences import DEFAULTS
        from PyQt6.QtWidgets import QFileDialog
        import hashlib
        import time
        w=DefensiveLab(reader=lambda:dict(DEFAULTS,installation_modes=["cybersecurity"]))
        def wait():
            deadline=time.monotonic()+25
            while w.pending is not None and time.monotonic()<deadline:
                QTest.qWait(25)
            self.assertIsNone(w.pending)
            app.processEvents()
        try:
            w.show();app.processEvents()
            self.assertIn("requested",w.profile.text())
            self.assertEqual(set(w.inventory.values()),{"unknown"})
            self.assertEqual(w.table.rowCount(),len(LAB_PACKAGES))
            self.assertFalse(w.check_button.isEnabled())
            QTest.mouseClick(w.inventory_button,Qt.MouseButton.LeftButton)
            wait()
            from defense_lab import tool_inventory
            self.assertNotIn("unknown",w.inventory.values())
            self.assertEqual(w.inventory,tool_inventory())
            with tempfile.TemporaryDirectory() as directory:
                path=Path(directory)/"sample.txt"
                path.write_bytes(b"defensive lab fixture")
                expected=hashlib.sha256(path.read_bytes()).hexdigest()
                with patch.object(QFileDialog,"getOpenFileName",return_value=(str(path),"")):
                    QTest.mouseClick(w.choose_button,Qt.MouseButton.LeftButton)
                self.assertEqual(w.path,str(path))
                self.assertFalse(w.check_button.isEnabled())
                QTest.mouseClick(w.consent,Qt.MouseButton.LeftButton,pos=QPoint(7,w.consent.height()//2))
                self.assertTrue(w.check_button.isEnabled())
                w.expected.setText("bad")
                QTest.mouseClick(w.check_button,Qt.MouseButton.LeftButton)
                self.assertIn("64 hexadecimal",w.result_label.text())
                self.assertIsNone(w.pending)
                w.expected.setText(expected)
                QTest.mouseClick(w.check_button,Qt.MouseButton.LeftButton)
                wait()
                self.assertEqual(w.digest.text(),expected)
                self.assertIn("Matches",w.result_label.text())
                w.expected.setText("0"*64)
                self.assertEqual(w.digest.text(),"")
                QTest.mouseClick(w.check_button,Qt.MouseButton.LeftButton)
                wait()
                self.assertIn("Does not match",w.result_label.text())
                self.assertEqual(path.read_bytes(),b"defensive lab fixture")
                w.language.setCurrentIndex(w.language.findData("ar"))
                app.processEvents()
                self.assertEqual(w.layoutDirection(),Qt.LayoutDirection.RightToLeft)
                self.assertIn("مش مطابق",w.result_label.text())
                self.assertFalse(w.grab().isNull())
                with patch.object(QFileDialog,"getOpenFileName",return_value=(str(path),"")):
                    QTest.mouseClick(w.choose_button,Qt.MouseButton.LeftButton)
                self.assertFalse(w.consent.isChecked())
                self.assertFalse(w.check_button.isEnabled())
                self.assertEqual(w.digest.text(),"")
        finally:w.close()

    def test_profile_lifecycle_draft_history_restore_and_stale_window(self):
        from install_profiles_ui import InstallationModes
        from preferences import commit_profile_change
        from PyQt6.QtWidgets import QPlainTextEdit
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"prefs.json"
            reader=lambda:load(path)
            commit=lambda *args,**kwargs:commit_profile_change(*args,path=path,**kwargs)
            commit(0,[],["office","cybersecurity"],"en")
            first=InstallationModes(reader=reader,committer=commit)
            stale=InstallationModes(reader=reader,committer=commit)
            try:
                first.show();app.processEvents()
                QTest.mouseClick(first.choices["office"],Qt.MouseButton.LeftButton)
                QTest.mouseClick(first.choices["cybersecurity"],Qt.MouseButton.LeftButton)
                QTest.mouseClick(first.choices["gaming"],Qt.MouseButton.LeftButton)
                self.assertEqual(first.selected(),("gaming",))
                preview=first.preview.toPlainText()
                self.assertIn("No longer requested — kept on machine",preview)
                self.assertIn("libreoffice",preview)
                self.assertIn("clamav",preview)
                self.assertEqual(reader()["profile_revision"],1)
                self.assertTrue(first.core.isChecked())
                QTest.mouseClick(first.save_button,Qt.MouseButton.LeftButton)
                self.assertEqual(reader()["installation_modes"],["gaming"])
                self.assertEqual(reader()["profile_revision"],2)
                stale.choices["creative"].setChecked(True)
                self.assertFalse(stale.save_choices())
                self.assertIn("another window",stale.status.text())
                self.assertEqual(reader()["installation_modes"],["gaming"])
            finally:first.close();stale.close()
            restored=InstallationModes(reader=reader,committer=commit)
            try:
                restored.show();app.processEvents()
                dialog=restored.history_dialog()
                try:
                    history=dialog.findChild(QPlainTextEdit).toPlainText()
                    self.assertIn("Saved profile revision: 2",history)
                    self.assertIn("Office",history)
                    self.assertIn("Gaming",history)
                finally:dialog.close()
                QTest.mouseClick(restored.restore_button,Qt.MouseButton.LeftButton)
                self.assertEqual(set(restored.selected()),{"office","cybersecurity"})
                self.assertTrue(restored.restore_pending)
                self.assertEqual(reader()["installation_modes"],["gaming"])
                restored.language.setCurrentIndex(restored.language.findData("ar"))
                self.assertEqual(restored.layoutDirection(),Qt.LayoutDirection.RightToLeft)
                QTest.mouseClick(restored.cancel_button,Qt.MouseButton.LeftButton)
                self.assertEqual(reader()["profile_revision"],2)
            finally:restored.close()
            restored=InstallationModes(reader=reader,committer=commit)
            try:
                restored.show();app.processEvents()
                QTest.mouseClick(restored.restore_button,Qt.MouseButton.LeftButton)
                QTest.mouseClick(restored.save_button,Qt.MouseButton.LeftButton)
                self.assertEqual(set(reader()["installation_modes"]),{"office","cybersecurity"})
                self.assertEqual(reader()["profile_revision"],3)
                self.assertEqual(reader()["profile_history"][-1]["operation"],"restore")
            finally:restored.close()


    def test_windows_bridge_offline_comparison_export_is_atomic_and_identifier_free(self):
        import json
        from PyQt6.QtWidgets import QFileDialog, QPushButton
        from windows_bridge import WindowsBridge
        uuid="12345678-1234-1234-1234-123456789abc"
        with tempfile.TemporaryDirectory() as directory:
            earlier=Path(directory)/"earlier.json"
            later=Path(directory)/"later.json"
            output=Path(directory)/"comparison.json"
            earlier.write_text(json.dumps({
                "uuid":uuid,"state":"partial","reports":{"libvirt_nics":{}},
                "errors":{"guest_agent":"offline"},"evidence_boundary":"offline"
            }),encoding="utf-8")
            later.write_text(json.dumps({
                "uuid":uuid,"state":"snapshots-collected",
                "reports":{"libvirt_nics":{},"dhcp_leases":{}},
                "errors":{},"evidence_boundary":"offline"
            }),encoding="utf-8")
            w=WindowsBridge(provider=lambda _uri:[])
            try:
                w.show();app.processEvents()
                export_button=next(b for b in w.findChildren(QPushButton)
                                   if b.text()=="Export last offline comparison (metadata only)")
                self.assertFalse(w.export_saved_network_comparison())
                self.assertIn("before exporting",w.status.text())
                with patch.object(QFileDialog,"getOpenFileName",side_effect=[(str(earlier),""),(str(later),"")]):
                    self.assertTrue(w.compare_saved_network_reports())
                self.assertEqual(w.last_saved_network_comparison["identity"],"same-guest")
                with patch.object(QFileDialog,"getSaveFileName",return_value=(str(output),"")):
                    QTest.mouseClick(export_button,Qt.MouseButton.LeftButton)
                self.assertTrue(output.is_file())
                saved=json.loads(output.read_text(encoding="utf-8"))
                self.assertEqual(saved["schema"],"abo-rawya.network-comparison.v1")
                self.assertNotIn(uuid,output.read_text(encoding="utf-8"))
                self.assertIn("guest_agent",saved["error_categories_removed"])
                with patch.object(QFileDialog,"getOpenFileName",return_value=("", "")):
                    self.assertFalse(w.compare_saved_network_reports())
                self.assertIsNone(w.last_saved_network_comparison)
                self.assertFalse(w.export_saved_network_comparison())
            finally:
                w.close()


    def test_windows_bridge_reviews_exported_offline_comparison_summary(self):
        import json
        from PyQt6.QtWidgets import QFileDialog, QPushButton
        from windows_bridge import WindowsBridge
        with tempfile.TemporaryDirectory() as directory:
            summary=Path(directory)/"comparison.json"
            summary.write_text(json.dumps({
                "schema":"abo-rawya.network-comparison.v1","identity":"unknown-or-redacted",
                "before_state":"partial","after_state":"snapshots-collected",
                "sources_added":["dhcp_leases"],"sources_removed":[],
                "error_categories_added":[],"error_categories_removed":["guest_agent"],
                "correlation_counts_before":{"matched":0},"correlation_counts_after":{"matched":1},
                "comparison_boundary":"Offline metadata comparison only."
            }),encoding="utf-8")
            w=WindowsBridge(provider=lambda _uri:[])
            try:
                w.show();app.processEvents()
                button=next(b for b in w.findChildren(QPushButton)
                            if b.text()=="Review saved comparison summary (offline)")
                with patch.object(QFileDialog,"getOpenFileName",return_value=(str(summary),"")):
                    QTest.mouseClick(button,Qt.MouseButton.LeftButton)
                self.assertIn("unknown-or-redacted",w.status.text())
                self.assertIn("dhcp_leases",w.status.text())
                self.assertIn("no source report",w.status.text())
                self.assertEqual(w.status.textFormat(),Qt.TextFormat.PlainText)
                summary.write_text('{"schema":"wrong"}',encoding="utf-8")
                with patch.object(QFileDialog,"getOpenFileName",return_value=(str(summary),"")):
                    self.assertFalse(w.review_saved_network_comparison())
                self.assertIn("rejected",w.status.text())
            finally:
                w.close()



    def test_windows_bridge_local_privacy_audit_hides_values_and_handles_missing_report(self):
        from PyQt6.QtWidgets import QPushButton
        from windows_bridge import WindowsBridge
        uuid="12345678-1234-1234-1234-123456789abc"
        mac="52:54:00:12:34:56"
        ipv4="192.168.122.10"
        ipv6="2001:db8::1"
        w=WindowsBridge(provider=lambda _uri:[])
        try:
            w.show();app.processEvents()
            button=next(b for b in w.findChildren(QPushButton)
                        if b.text()=="Audit last network report for identifiers (local)")
            self.assertFalse(w.audit_last_network_diagnostic())
            self.assertIn("before auditing",w.status.text())
            w.last_network_diagnostic={
                "uuid":uuid,
                "errors":{"guest_agent":"failed for "+mac+" at "+ipv4+"; peer "+ipv6},
                "state":"partial",
            }
            QTest.mouseClick(button,Qt.MouseButton.LeftButton)
            result=w.last_network_privacy_audit
            self.assertEqual(result["finding_count"],4)
            self.assertEqual({item["type"] for item in result["findings"]},
                             {"uuid","mac","ipv4","ipv6"})
            self.assertIn("Matched values are hidden",w.status.text())
            self.assertIn("review the actual export manually",w.status.text())
            self.assertEqual(w.status.textFormat(),Qt.TextFormat.PlainText)
            for secret in (uuid,mac,ipv4,ipv6):
                self.assertNotIn(secret,w.status.text())
            w.items.addItem("selection reset fixture")
            w.items.setCurrentRow(0)
            self.assertIsNone(w.last_network_privacy_audit)
        finally:
            w.close()


if __name__=="__main__":unittest.main()
