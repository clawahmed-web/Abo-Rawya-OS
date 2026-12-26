import sys,shutil
import navlog
from PyQt6.QtCore import QProcess,QProcessEnvironment
from launch_plan import plan
from review_entry import review_argument
from exe_route import recommend
from exe_identity import identify,require_same
from exe_stage import stage_exe
from exe_scan import require_scan
from exe_vm_media import export_media
from proton_engine import proton_plan,proton_environment,review_proton
from wine_prefix import prefix_for
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QPushButton,QFileDialog,QPlainTextEdit,QMessageBox,QCheckBox
from runtime_probe import inspect
from deb_inspect import inspect_deb
from apk_signature import verify as verify_signature
from android_session import probe as android_status,install_plan,desktop_plan
from android_review import review_apk,describe_apk,review_xapk,describe_xapk,export_single_apk
from pathlib import Path
from subprocess import TimeoutExpired
from localization import bridge as _bridge,load_language as _load_language,apply_direction as _apply_direction,apply_font as _apply_font


def _t(text):
    return _bridge(text,_load_language())
class RuntimeWindow(QWidget):
    def __init__(self):
        super().__init__();self.setWindowTitle(_t("Rawya Universal Runtime"));self.resize(550,350);self.setAcceptDrops(True)
        layout=QVBoxLayout(self);layout.addWidget(QLabel(_t("Inspect a package before running it. No file is executed automatically.")))
        choose=QPushButton(_t("Choose application"));choose.clicked.connect(self.choose);layout.addWidget(choose)
        self.details=QPlainTextEdit();self.details.setReadOnly(True);self.details.setPlaceholderText(_t("No application selected yet. Press “Choose application” to inspect a file."));self.details.document().setMaximumBlockCount(300);layout.addWidget(self.details)
        self.selected=None;self.process=None;self.exe_identity=None;self.exe_stage=None;self.proton_dir=None
        self.exe_trust=QCheckBox(_t('I trust this EXE source (not a malware scan)'));self.exe_trust.setEnabled(False);layout.addWidget(self.exe_trust)
        self.exe_game=QCheckBox(_t('This EXE is a game'));self.exe_game.setEnabled(False);layout.addWidget(self.exe_game)
        self.exe_trust.toggled.connect(self.refresh_exe_review);self.exe_game.toggled.connect(self.refresh_exe_review)
        self.proton_button=QPushButton(_t('Choose trusted installed Proton'));self.proton_button.setEnabled(False);self.proton_button.clicked.connect(self.choose_proton);layout.addWidget(self.proton_button)
        self.stop_button=QPushButton(_t('Stop running application'));self.stop_button.setEnabled(False);self.stop_button.clicked.connect(self.stop);layout.addWidget(self.stop_button)
        self.apk_button=QPushButton(_t("Install APK in Waydroid"));self.apk_button.setEnabled(False);self.apk_button.clicked.connect(self.install_apk);layout.addWidget(self.apk_button)
        self.android_desktop=QPushButton(_t("Open Android desktop"));self.android_desktop.clicked.connect(self.open_android_desktop);layout.addWidget(self.android_desktop)
        self.export_apk_button=QPushButton(_t("Export standalone APK"));self.export_apk_button.setEnabled(False);self.export_apk_button.clicked.connect(self.export_apk);layout.addWidget(self.export_apk_button)
        self.vm_media_button=QPushButton(_t('Prepare Windows VM transfer ISO'));self.vm_media_button.setEnabled(False);self.vm_media_button.clicked.connect(self.prepare_vm_media);layout.addWidget(self.vm_media_button)
        self.run_button=QPushButton(_t('Run selected file'));self.run_button.setEnabled(False);self.run_button.clicked.connect(self.launch);layout.addWidget(self.run_button)
        _apply_font(self,_load_language());_apply_direction(self,_load_language())
    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,_t("Choose application"))
        if path:self.show_report(path)
    def show_report(self,path,reset_review=True):
        self.selected=path
        if reset_review:
            self.exe_identity=None;self.proton_dir=None
            for control in (self.exe_trust,self.exe_game):
                control.blockSignals(True);control.setChecked(False);control.blockSignals(False)
        for control in (self.exe_trust,self.exe_game):control.setEnabled(Path(path).suffix.lower()=='.exe')
        self.apk_button.setEnabled(False)
        self.export_apk_button.setEnabled(False)
        self.vm_media_button.setEnabled(False)
        self.proton_button.setEnabled(False)
        report=inspect(path); lines=[report["kind"],report["note"],""]
        lines.extend(item["id"]+": "+(_t("tool detected") if item["available"] else _t("not available")) for item in report["candidates"])
        try:
            if Path(path).suffix.lower()=='.exe':
                if reset_review:
                    self.exe_identity=identify(path)
                require_same(path,self.exe_identity)
                lines.append('SHA256: '+self.exe_identity.sha256)
                route=self.exe_recommendation(path)
                lines.extend([_t('EXE recommendation: ')+route.engine,route.reason])
                self.proton_button.setEnabled(route.engine=='proton-review' and bool(shutil.which('umu-run')) and (self.process is None or self.process.state()==QProcess.ProcessState.NotRunning))
                if self.proton_dir:lines.append(_t('Selected Proton: ')+str(self.proton_dir))
                self.vm_media_button.setEnabled(route.engine=='windows-vm-review' and bool(shutil.which('xorriso')) and (self.process is None or self.process.state()==QProcess.ProcessState.NotRunning))
            p=self.reviewed_plan(path)
            available=bool(shutil.which(p.executable))
            lines.append(_t("Ready for confirmation") if available else _t("Runtime missing: ")+p.executable)
        except (OSError,ValueError) as exc:
            available=False;lines.append(_t("Not runnable: ")+str(exc))
        self.run_button.setEnabled(available and (self.process is None or self.process.state()==QProcess.ProcessState.NotRunning))
        if Path(path).suffix.lower()==".deb":
            try:lines.extend(["",_t("Package metadata (review only)"),inspect_deb(path)])
            except (OSError,ValueError,TimeoutExpired) as exc:lines.append(_t("Metadata unavailable: ")+str(exc))
        if Path(path).suffix.lower()==".apk":
            try:
                lines.append(describe_apk(review_apk(path)))
                lines.append(verify_signature(path).detail)
            except (OSError,ValueError) as exc:lines.append(_t("APK review failed: ")+str(exc))
        if Path(path).suffix.lower()==".xapk":
            try:
                bundle=review_xapk(path);lines.append(describe_xapk(bundle))
                self.export_apk_button.setEnabled(len(bundle.apks)==1 and not bundle.obbs and (self.process is None or self.process.state()==QProcess.ProcessState.NotRunning))
            except (OSError,ValueError) as exc:lines.append(_t("XAPK review failed: ")+str(exc))
        if Path(path).suffix.lower() in (".apk",".xapk"):
            session=android_status();lines.append(session.detail)
            if Path(path).suffix.lower()==".apk" and session.running:
                try:review_apk(path);self.apk_button.setEnabled(self.process is None or self.process.state()==QProcess.ProcessState.NotRunning)
                except (OSError,ValueError):pass
        self.details.setPlainText("\n".join(lines))
    def refresh_exe_review(self):
        if self.selected and Path(self.selected).suffix.lower()=='.exe':self.show_report(self.selected,reset_review=False)
    def exe_recommendation(self,path):
        return recommend(path,trusted=self.exe_trust.isChecked(),game=self.exe_game.isChecked(),which=shutil.which)
    def choose_proton(self):
        if not self.proton_button.isEnabled() or not self.selected:return False
        target=QFileDialog.getExistingDirectory(self,_t("Select a trusted installed Proton directory"))
        if not target:return False
        try:
            _,root=review_proton(target,finder=shutil.which)
            self.proton_dir=root
            self.refresh_exe_review()
            return True
        except (OSError,ValueError) as exc:
            self.proton_dir=None;self.refresh_exe_review()
            QMessageBox.warning(self,_t("Proton not available"),str(exc));return False
    def reviewed_plan(self,path):
        if Path(path).suffix.lower()=='.exe':
            require_same(path,self.exe_identity)
            route=self.exe_recommendation(path)
            if route.engine=='proton-review':return proton_plan(path,self.proton_dir,finder=shutil.which)
            if route.engine!='wine-review':raise ValueError(route.reason+' Use the VM transfer route where available.')
        return plan(path)
    def prepare_vm_media(self):
        if not self.selected or not self.vm_media_button.isEnabled() or (self.process is not None and self.process.state()!=QProcess.ProcessState.NotRunning):return False
        selected=self.selected;approved=self.exe_identity
        try:
            require_same(selected,approved)
            if self.exe_recommendation(selected).engine!='windows-vm-review':raise ValueError(_t("VM review route required"))
            target,_=QFileDialog.getSaveFileName(self,"Save NEW Windows VM transfer ISO","","ISO (*.iso)")
            if not target:return False
            if QMessageBox.question(self,_t("Confirm VM transfer"),"Scan this EXE and create read-only transfer media? Use a licensed disposable Windows guest with networking, host shares and clipboard disabled. Attach ISO read-only manually; no automatic guest launch.")!=QMessageBox.StandardButton.Yes:return False
            if self.selected!=selected or self.exe_identity!=approved or self.exe_recommendation(selected).engine!='windows-vm-review':raise ValueError(_t("Selection or route changed; review again"))
            result=export_media(selected,approved,target)
            self.details.appendPlainText(_t("Verified VM transfer ISO: ")+str(result)+_t("\nAttach read-only in Windows Bridge/VM manager and run APP.EXE manually in the isolated guest. Guest isolation is not verified by this export."))
            return True
        except (OSError,ValueError,TimeoutExpired) as exc:
            QMessageBox.warning(self,_t("VM transfer not created"),str(exc));return False
    def export_apk(self):
        if not self.selected or not self.export_apk_button.isEnabled():return False
        target,_=QFileDialog.getSaveFileName(self,_t("Export standalone APK"),str(Path(self.selected).with_suffix(".apk")),"Android APK (*.apk)")
        if not target:return False
        try:
            path=export_single_apk(self.selected,target)
            self.show_report(str(path))
            self.details.appendPlainText(_t("Exported only; no installation performed"))
            return True
        except (OSError,ValueError) as exc:QMessageBox.warning(self,_t("Export failed"),str(exc));return False
    def open_android_desktop(self):
        try:
            executable,args=desktop_plan()
            ok,_=QProcess.startDetached(executable,list(args))
            if not ok:raise ValueError(_t("Could not open Android desktop"))
            self.details.appendPlainText(_t("Android desktop launch requested"))
            return True
        except (ValueError,OSError) as exc:QMessageBox.warning(self,_t("Android unavailable"),str(exc));return False
    def install_apk(self):
        if not self.selected or (self.process is not None and self.process.state()!=QProcess.ProcessState.NotRunning):return False
        try:
            executable,args=install_plan(self.selected)
            signature=verify_signature(self.selected)
            if signature.state=="failed":raise ValueError(signature.detail)
            if QMessageBox.question(self,_t("Confirm APK installation"),_t("Install this trusted APK into the configured Android session? ")+signature.detail)!=QMessageBox.StandardButton.Yes:return False
            if self.process is not None:self.process.deleteLater()
            self.process=QProcess(self)
            self.process.setProgram(executable);self.process.setArguments(list(args))
            self.process.errorOccurred.connect(self.process_error)
            self.process.finished.connect(self.process_finished)
            self.process.stateChanged.connect(self.process_state_changed)
            self.process.readyReadStandardOutput.connect(self.read_output)
            self.process.readyReadStandardError.connect(self.read_output)
            self.process.start()
            return True
        except (ValueError,OSError) as exc:QMessageBox.warning(self,_t("Not installed"),str(exc));return False
    def launch(self):
        if not self.selected or (self.process is not None and self.process.state()!=QProcess.ProcessState.NotRunning):return
        try:
            selected=self.selected
            approved_identity=self.exe_identity;approved_proton=self.proton_dir
            p=self.reviewed_plan(selected)
            is_proton=p.kind.startswith('Proton game: ')
            if not shutil.which(p.executable):raise ValueError(_t("Runtime is not installed: ")+p.executable)
            prompt=_t("Run this trusted file with ")+p.executable+_t("? Programs can access your user files. This is not a security sandbox.")
            if is_proton:prompt+=_t("\nUse the selected trusted Proton installation. UMU may need to download an initial runtime. No anti-cheat bypass. Only a single EXE is staged; adjacent files are not included.")
            if QMessageBox.question(self,_t("Confirm application execution"),prompt)!=QMessageBox.StandardButton.Yes:return
            if self.selected!=selected or self.exe_identity!=approved_identity or self.proton_dir!=approved_proton or self.reviewed_plan(selected)!=p:raise ValueError(_t('Selection or runtime changed; review again.'))
            args=list(p.args)
            self.cleanup_exe_stage()
            if Path(selected).suffix.lower()=='.exe':
                self.exe_stage,staged=stage_exe(selected,approved_identity)
                self.details.appendPlainText(_t("Rawya Security Center: scanning approved EXE with ClamAV."))
                self.details.appendPlainText(require_scan(staged,approved_identity.sha256))
                args=[str(staged)]
                self.details.appendPlainText(_t("Launching verified private EXE copy; not a security sandbox."))
            if self.process is not None:self.process.deleteLater()
            self.process=QProcess(self)
            env=QProcessEnvironment.systemEnvironment()
            if p.executable=="wine":env.insert("WINEPREFIX",str(prefix_for(self.selected)))
            if is_proton:
                values=proton_environment(selected,approved_proton,{k:env.value(k) for k in env.keys()},finder=shutil.which)
                env=QProcessEnvironment()
                for key,value in values.items():env.insert(key,value)
                if proton_plan(selected,approved_proton,finder=shutil.which)!=p:raise ValueError(_t("Proton engine changed; review again"))
            self.process.setProcessEnvironment(env)
            self.process.setProgram(p.executable);self.process.setArguments(args)
            self.process.errorOccurred.connect(self.process_error)
            self.process.finished.connect(self.process_finished)
            self.process.stateChanged.connect(self.process_state_changed)
            self.process.readyReadStandardOutput.connect(self.read_output)
            self.process.readyReadStandardError.connect(self.read_output)
            self.process.start()
        except (ValueError,OSError) as exc:
            self.cleanup_exe_stage()
            if self.selected and Path(self.selected).suffix.lower()=='.exe':
                self.run_button.setEnabled(False)
                try:
                    require_same(self.selected,self.exe_identity)
                except (ValueError,OSError):
                    self.exe_identity=None
                    self.exe_trust.blockSignals(True);self.exe_trust.setChecked(False);self.exe_trust.blockSignals(False)
            QMessageBox.warning(self,_t("Not launched"),str(exc))
    def process_state_changed(self,state):
        active=state!=QProcess.ProcessState.NotRunning
        self.stop_button.setEnabled(active)
        self.proton_button.setEnabled(False)
        self.vm_media_button.setEnabled(False)
        if not active and self.selected and Path(self.selected).suffix.lower()=='.exe':
            try:
                require_same(self.selected,self.exe_identity)
                route=self.exe_recommendation(self.selected)
                self.vm_media_button.setEnabled(route.engine=='windows-vm-review' and bool(shutil.which('xorriso')))
                self.proton_button.setEnabled(route.engine=='proton-review' and bool(shutil.which('umu-run')))
            except (OSError,ValueError):pass
        self.export_apk_button.setEnabled(False)
        self.apk_button.setEnabled(False)
        if not active and self.selected and Path(self.selected).suffix.lower()=='.apk':
            try:review_apk(self.selected);self.apk_button.setEnabled(android_status().running)
            except (OSError,ValueError):pass
        self.run_button.setEnabled(False)
        if not active and self.selected:
            try:self.run_button.setEnabled(bool(shutil.which(self.reviewed_plan(self.selected).executable)))
            except (OSError,ValueError):pass
    def read_output(self):
        if self.process is None:return
        for prefix,data in (("stdout",self.process.readAllStandardOutput()),("stderr",self.process.readAllStandardError())):
            if data:
                text=bytes(data).decode("utf-8",errors="replace")
                self.details.appendPlainText(prefix+": "+text[-16384:])
        if len(self.details.toPlainText())>131072:
            self.details.setPlainText(self.details.toPlainText()[-131072:])
    def cleanup_exe_stage(self):
        if self.exe_stage is not None:
            directory=self.exe_stage;self.exe_stage=None
            directory.cleanup()
    def process_error(self,error):
        self.details.appendPlainText("Launch error: "+self.process.errorString())
        if error==QProcess.ProcessError.FailedToStart:self.cleanup_exe_stage()
    def process_finished(self,code,_):
        self.read_output()
        self.details.appendPlainText("Process exited: "+str(code))
        self.cleanup_exe_stage()
    def stop(self):
        if self.process is None or self.process.state()==QProcess.ProcessState.NotRunning:return False
        self.process.terminate();self.details.appendPlainText("Stop requested for launched process");return True
    def dragEnterEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile():event.acceptProposedAction()
    def dropEvent(self,event):
        urls=event.mimeData().urls()
        if len(urls)==1 and urls[0].isLocalFile():self.show_report(urls[0].toLocalFile());event.acceptProposedAction()
def main():
    app=QApplication([sys.argv[0]])
    try:
        selected=review_argument(sys.argv[1:])
    except (ValueError,OSError) as exc:
        QMessageBox.warning(None,_t('Rawya EXE review'),str(exc));return 2
    window=RuntimeWindow()
    if selected:window.show_report(selected)
    window.show();navlog.since_start("runtime_window");return app.exec()
if __name__=="__main__":sys.exit(main())
