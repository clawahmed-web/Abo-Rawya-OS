import sys,subprocess,os
from pathlib import Path
from PyQt6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel,QComboBox,QListWidget,QListWidgetItem,QPushButton,QMessageBox,QFileDialog
from PyQt6.QtCore import Qt,QProcess,QSaveFile,QIODevice
from vm_readiness import inspect_host,describe
from vm_resources import recommend,validate
from vm_firmware import describe_firmware,describe_secure
from vm_tpm import probe as probe_tpm
from vm_definition import build_xml
from libvirt_network import inspect_default_network,start_default_nat
from vm_network_inspection import inspect_guest_interfaces
from vm_dhcp_leases import inspect_guest_dhcp_leases
from vm_guest_agent import inspect_guest_agent_interfaces
from vm_network_compare import compare_guest_network_reports
from vm_guest_agent_info import inspect_guest_agent_capabilities
from vm_network_diagnostic import diagnose_guest_network,serialize_network_diagnostic,redact_network_diagnostic,parse_network_diagnostic_json,compare_saved_network_diagnostics,serialize_saved_network_comparison,parse_saved_network_comparison_json,audit_network_diagnostic_privacy
from vm_create import define_new
from vm_disk import create_disk,inspect_disk
from vm_install_media import inspect_iso
from windows_vm import URIS,guests,start_guest,shutdown_guest,console_plan
from localization import bridge as _bridge, load_language as _load_language, apply_direction as _apply_direction, apply_font as _apply_font


def _t(text):
    """UI string in the language chosen at startup."""
    return _bridge(text,_load_language())
class WindowsBridge(QWidget):
    def __init__(self,provider=guests,starter=start_guest,stopper=shutdown_guest,viewer=console_plan,launcher=None,readiness=inspect_host,cpu_count=os.cpu_count,disk_creator=create_disk):
        super().__init__();self.provider=provider;self.starter=starter;self.stopper=stopper;self.viewer=viewer;self.readiness=readiness;self.cpu_count=cpu_count;self.disk_creator=disk_creator;self.launcher=launcher or QProcess.startDetached
        self.language=_load_language()
        self.setWindowTitle(_t("Rawya — Windows Bridge"));self.resize(570,430)
        layout=QVBoxLayout(self)
        notice=QLabel(_t("Select an existing, licensed Windows VM. Rawya does not install or bundle Windows. Other guests may appear; verify your selection."));notice.setWordWrap(True);layout.addWidget(notice)
        self.host_status=QLabel(_t('Host readiness has not been checked.'));self.host_status.setWordWrap(True);layout.addWidget(self.host_status)
        check=QPushButton(_t('Check host readiness'));check.clicked.connect(self.check_host);layout.addWidget(check)
        self.plan_status=QLabel(_t("Guest resource estimate not calculated."));self.plan_status.setWordWrap(True);layout.addWidget(self.plan_status)
        plan_button=QPushButton(_t("Estimate Windows guest resources"));plan_button.clicked.connect(self.estimate_resources);layout.addWidget(plan_button)
        disk_button=QPushButton(_t('Create new virtual disk'));disk_button.clicked.connect(self.create_virtual_disk);layout.addWidget(disk_button)
        self.guest_disk=None
        self.disk_status=QLabel(_t('No virtual disk selected.'));self.disk_status.setWordWrap(True);self.disk_status.setTextFormat(Qt.TextFormat.PlainText);layout.addWidget(self.disk_status)
        review_disk=QPushButton(_t('Review existing virtual disk'));review_disk.clicked.connect(self.choose_guest_disk);layout.addWidget(review_disk)
        self.install_media=None
        self.media_status=QLabel(_t('No installer ISO selected.'));self.media_status.setWordWrap(True);self.media_status.setTextFormat(Qt.TextFormat.PlainText);layout.addWidget(self.media_status)
        media_button=QPushButton(_t('Review installer ISO'));media_button.clicked.connect(self.choose_install_media);layout.addWidget(media_button)
        preview=QPushButton(_t('Review and create Windows VM'));preview.clicked.connect(self.preview_definition);layout.addWidget(preview)
        self.connection=QComboBox();self.connection.addItems(URIS);layout.addWidget(self.connection)
        self.network_status=QLabel(_t("Default NAT network has not been checked."));self.network_status.setWordWrap(True);layout.addWidget(self.network_status)
        network_check=QPushButton(_t("Check default NAT network"));network_check.clicked.connect(self.check_default_network);layout.addWidget(network_check)
        network_start=QPushButton(_t("Start default NAT network"));network_start.clicked.connect(self.start_default_network);layout.addWidget(network_start)
        guest_nics=QPushButton(_t("Inspect selected guest NICs"));guest_nics.clicked.connect(self.inspect_selected_guest_nics);layout.addWidget(guest_nics)
        guest_leases=QPushButton(_t("Inspect selected guest DHCP leases"));guest_leases.clicked.connect(self.inspect_selected_guest_leases);layout.addWidget(guest_leases)
        guest_agent=QPushButton(_t("Inspect guest-reported network interfaces"));guest_agent.clicked.connect(self.inspect_selected_guest_agent);layout.addWidget(guest_agent)
        compare_network=QPushButton(_t("Compare guest addresses with DHCP leases"));compare_network.clicked.connect(self.compare_selected_guest_network);layout.addWidget(compare_network)
        agent_info=QPushButton(_t("Check QEMU guest-agent health and capabilities"));agent_info.clicked.connect(self.inspect_selected_guest_agent_info);layout.addWidget(agent_info)
        self.last_network_diagnostic=None
        self.last_network_privacy_audit=None
        privacy_audit=QPushButton(_t("Audit last network report for identifiers (local)"))
        privacy_audit.clicked.connect(self.audit_last_network_diagnostic);layout.addWidget(privacy_audit)
        network_diagnosis=QPushButton(_t("Diagnose selected guest network (read-only)"));network_diagnosis.clicked.connect(self.diagnose_selected_guest_network);layout.addWidget(network_diagnosis)
        export_diagnostic=QPushButton(_t("Export last network report (includes guest IP/MAC details)"));export_diagnostic.clicked.connect(self.export_network_diagnostic);layout.addWidget(export_diagnostic)
        export_redacted=QPushButton(_t("Export privacy-redacted network report"));export_redacted.clicked.connect(lambda: self.export_network_diagnostic(redact=True));layout.addWidget(export_redacted)
        import_diagnostic=QPushButton(_t("Review saved network report (offline)"));import_diagnostic.clicked.connect(self.import_network_diagnostic);layout.addWidget(import_diagnostic)
        compare_saved=QPushButton(_t("Compare two saved network reports (offline)"));compare_saved.clicked.connect(self.compare_saved_network_reports);layout.addWidget(compare_saved)
        self.last_saved_network_comparison=None
        export_comparison=QPushButton(_t("Export last offline comparison (metadata only)"));export_comparison.clicked.connect(self.export_saved_network_comparison);layout.addWidget(export_comparison)
        review_comparison=QPushButton(_t("Review saved comparison summary (offline)"));review_comparison.clicked.connect(self.review_saved_network_comparison);layout.addWidget(review_comparison)
        self.items_label=QLabel(_t("Local virtual machines"));layout.addWidget(self.items_label)
        self.items=QListWidget();layout.addWidget(self.items)
        self.connection.currentIndexChanged.connect(lambda _: (self.items.clear(), setattr(self,"last_network_diagnostic",None), setattr(self,"last_network_privacy_audit",None)))
        self.items.currentItemChanged.connect(lambda *_: (setattr(self,"last_network_diagnostic",None), setattr(self,"last_network_privacy_audit",None)))
        for label,callback in ((_t("Refresh local guests"),self.refresh),(_t("Start selected guest"),lambda:self.action("start")),(_t("Request graceful shutdown"),lambda:self.action("stop")),(_t("Open guest display"),self.open_console)):
            button=QPushButton(label);button.clicked.connect(callback);layout.addWidget(button)
        self.status=QLabel(_t("No guest queried. Windows must already be configured."));self.status.setWordWrap(True);layout.addWidget(self.status)
        _apply_font(self,self.language);_apply_direction(self,self.language)
    def check_host(self):
        self.host_status.setText(describe(self.readiness())+'\\n'+describe_firmware()+'\\n'+probe_tpm()[1]+'\\n'+describe_secure())
    def estimate_resources(self):
        try:
            info=self.readiness();cpu=self.cpu_count()
            plan=validate(recommend(info.ram_mib,cpu,info.free_gib),info.ram_mib,cpu,info.free_gib)
            self.plan_status.setText(f"Suggested: {plan.ram_mib} MiB RAM / {plan.vcpus} vCPUs / {plan.disk_gib} GiB disk. Estimate only; no allocation.")
            return plan
        except (ValueError,OSError) as e:
            self.plan_status.setText(str(e));return None
    def create_virtual_disk(self):
        target,_=QFileDialog.getSaveFileName(self,"Choose a NEW virtual disk","","QCOW2 (*.qcow2)")
        if not target:return False
        try:
            info=inspect_host(storage=Path(target).absolute().parent);cpu=self.cpu_count()
            plan=validate(recommend(info.ram_mib,cpu,info.free_gib),info.ram_mib,cpu,info.free_gib)
            if QMessageBox.question(self,"Create virtual disk?",f"Create a new {plan.disk_gib} GiB sparse virtual disk at {target}? No Windows installation or physical disk changes.")!=QMessageBox.StandardButton.Yes:return False
            path=self.disk_creator(target,plan.disk_gib)
            self.status.setText("New empty virtual disk created: "+str(path));return True
        except (ValueError,OSError,subprocess.SubprocessError) as e:self.status.setText(str(e));return False
    def choose_guest_disk(self):
        path,_picked=QFileDialog.getOpenFileName(self,"Review a standalone virtual disk","","QCOW2 (*.qcow2)")
        if not path:return False
        self.guest_disk=None
        try:
            disk=inspect_disk(path);self.guest_disk=disk
            self.disk_status.setText(f"{disk.path.name} — {disk.size_gib} GiB. Existing contents and use not checked.")
            return True
        except (ValueError,OSError,subprocess.SubprocessError) as e:self.disk_status.setText(str(e));return False
    def choose_install_media(self):
        path,_picked=QFileDialog.getOpenFileName(self,"Select a licensed installer image","","ISO (*.iso)")
        if not path:return False
        self.install_media=None
        try:
            media=inspect_iso(path)
            self.install_media=media
            self.media_status.setText(f"{media.path.name} — {media.volume_id} — {media.size_bytes/1024**3:.2f} GiB. Structure only; authenticity and bootability unverified.")
            return True
        except (ValueError,OSError) as e:self.media_status.setText(str(e));return False
    def preview_definition(self):
        if self.guest_disk is None or self.install_media is None:
            self.status.setText(_t("Review a virtual disk and licensed installer ISO first."));return False
        try:
            plan=self.estimate_resources()
            if plan is None:return False
            if self.guest_disk.size_gib<64:raise ValueError("Guest disk must be at least 64 GiB")
            if not probe_tpm()[0]:raise ValueError("TPM 2.0 capability not available")
            disk=inspect_disk(self.guest_disk.path)
            media=inspect_iso(self.install_media.path)
            xml=build_xml("Rawya-Windows",plan,disk.path,media.path)
            dialog=QMessageBox(self);dialog.setWindowTitle(_t("Review VM configuration"))
            dialog.setText(_t("Review configuration. Creating the guest may allow later writes to the selected disk."));dialog.setDetailedText(xml)
            dialog.setStandardButtons(QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.Cancel)
            dialog.setDefaultButton(QMessageBox.StandardButton.Cancel)
            if dialog.exec()!=QMessageBox.StandardButton.Yes:return False
            key=define_new(self.connection.currentText(),xml)
            self.status.setText('Guest defined, not started: '+key)
            return True
        except (ValueError,OSError,subprocess.SubprocessError) as e:self.status.setText(str(e));return False
    def check_default_network(self):
        try:
            state=inspect_default_network(self.connection.currentText())
            dhcp = ", ".join("{}–{}".format(item["start"], item["end"]) for item in state["dhcp_ranges"]) or "not declared"
            dns = ", ".join(state["dns_forwarders"]) or "not declared"
            self.network_status.setText("Default libvirt NAT: "+(_t("active") if state["active"] else _t("inactive"))+"; bridge "+state["bridge"]+"; DHCP "+dhcp+"; DNS forwarders "+dns+". Configuration only; packet flow not tested.")
            return state
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
            self.network_status.setText("NAT check failed: "+str(e));return None
    def start_default_network(self):
        state=self.check_default_network()
        if state is None:return False
        if state["active"]:
            self.network_status.setText("Default NAT network is already active; no change made.");return True
        answer=QMessageBox.question(self,"Start isolated NAT network?","Start libvirt's predefined default NAT network for local virtual machines? This does not create a host bridge or expose the physical LAN.")
        if answer!=QMessageBox.StandardButton.Yes:return False
        try:
            result=start_default_nat(self.connection.currentText())
            self.network_status.setText("Default NAT network "+(_t("started.") if result=="started" else _t("already active."))+" Guest DHCP/DNS/internet still require separate validation.")
            return True
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
            self.network_status.setText("NAT start failed: "+str(e));return False
    def inspect_selected_guest_nics(self):
        item=self.items.currentItem()
        if item is None:
            self.status.setText(_t("Select a guest first."))
            return None
        try:
            report=inspect_guest_interfaces(item.data(Qt.ItemDataRole.UserRole),self.connection.currentText())
            if not report["interfaces"]:
                self.status.setText(_t("Selected guest has no network interfaces in its current libvirt XML."))
                return report
            lines=[]
            for index,nic in enumerate(report["interfaces"],1):
                source=", ".join("{}={}".format(k,v) for k,v in nic["source"].items()) or "source unspecified"
                lines.append("NIC {}: {} / {} / MAC {} / link {} / {}".format(index,nic["type"],nic["model"],nic["mac"] or "not declared",nic["link_state"],source))
            self.status.setText("\\n".join(lines)+"\\nRead-only XML inspection; DHCP lease, DNS and internet are not tested.")
            return report
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
            self.status.setText("Guest NIC inspection failed: "+str(e))
            return None
    def inspect_selected_guest_leases(self):
        item=self.items.currentItem()
        if item is None:
            self.status.setText(_t("Select a guest first."))
            return None
        try:
            report=inspect_guest_dhcp_leases(item.data(Qt.ItemDataRole.UserRole),self.connection.currentText())
            if not report["leases"]:
                self.status.setText(_t("No DHCP lease is currently reported for the selected guest. This does not rule out a static guest address."))
                return report
            lines=["{} — {} — {} — {}".format(lease["interface"],lease["mac"],lease["protocol"],lease["address"]) for lease in report["leases"]]
            self.status.setText("\\n".join(lines)+"\\nRead-only libvirt DHCP lease table; DNS resolution and internet access are not tested.")
            return report
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
            self.status.setText("Guest DHCP lease inspection failed: "+str(e))
            return None
    def inspect_selected_guest_agent(self):
        item=self.items.currentItem()
        if item is None:
            self.status.setText(_t("Select a guest first."))
            return None
        try:
            report=inspect_guest_agent_interfaces(item.data(Qt.ItemDataRole.UserRole),self.connection.currentText())
            if not report["interfaces"]:
                self.status.setText(_t("The guest agent reported no network interfaces."))
                return report
            lines=[]
            for nic in report["interfaces"]:
                addresses=", ".join("{} /{}".format(address["ip"],address["prefix"]) for address in nic["addresses"]) or "no addresses reported"
                lines.append("{} — {} — {}".format(nic["name"],nic["mac"] or "MAC not reported",addresses))
            self.status.setText("\\n".join(lines)+"\\nRead-only QEMU guest-agent report. Guest-agent presence and addresses do not prove DNS resolution or internet access.")
            return report
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
            self.status.setText("Guest-agent inspection failed: "+str(e))
            return None
    def compare_selected_guest_network(self):
        item=self.items.currentItem()
        if item is None:
            self.status.setText(_t("Select a guest first."))
            return None
        uuid=item.data(Qt.ItemDataRole.UserRole)
        uri=self.connection.currentText()
        try:
            leases=inspect_guest_dhcp_leases(uuid,uri)
            guest=inspect_guest_agent_interfaces(uuid,uri)
            report=compare_guest_network_reports(leases,guest)
            lines=[]
            for row in report["comparisons"]:
                lines.append("{} — {} — {}".format(row["interface"],row["status"],row["mac"] or "MAC unavailable"))
            lines.append("Unmatched DHCP lease MACs: "+(", ".join(report["unmatched_lease_macs"]) or "none"))
            lines.append("Correlation only: this does not test DNS, gateway reachability or internet access.")
            self.status.setText("\n".join(lines))
            return report
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
            self.status.setText("Guest/DHCP comparison failed: "+str(e))
            return None
    def inspect_selected_guest_agent_info(self):
        item=self.items.currentItem()
        if item is None:
            self.status.setText(_t("Select a guest first."))
            return None
        try:
            report=inspect_guest_agent_capabilities(item.data(Qt.ItemDataRole.UserRole),self.connection.currentText())
            network="available" if report["network_interfaces_supported"] else "not advertised/enabled"
            self.status.setText("QEMU guest agent responded. Version: {}. Supported commands: {}. Network interface query: {}. Read-only capability report; no guest changes.".format(report["version"] or "not reported",report["command_count"],network))
            return report
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
            self.status.setText("Guest-agent health check failed: "+str(e))
            return None
    def diagnose_selected_guest_network(self):
        item=self.items.currentItem()
        if item is None:
            self.status.setText(_t("Select a guest first."))
            return None
        try:
            report=diagnose_guest_network(item.data(Qt.ItemDataRole.UserRole),self.connection.currentText())
            self.last_network_diagnostic=report
            lines=["Network evidence: "+report["state"]]
            for key,source in report["reports"].items():
                if key=="libvirt_nics":
                    lines.append("Libvirt NIC definitions: "+str(source.get("interface_count",len(source.get("interfaces",[])))))
                elif key=="dhcp_leases":
                    lines.append("DHCP leases: "+str(source.get("lease_count",len(source.get("leases",[])))))
                elif key=="guest_agent":
                    lines.append("Guest-agent interfaces: "+str(source.get("interface_count",len(source.get("interfaces",[])))))
                elif key=="guest_agent_capabilities":
                    lines.append("Guest agent: "+str(source.get("version") or "version not reported")+"; network query "+("available" if source.get("network_interfaces_supported") else "not advertised/enabled"))
            if report["correlation"] is not None:
                counts=report["correlation"]["counts"]
                lines.append("DHCP correlation: "+", ".join("{}={}".format(k,v) for k,v in counts.items()))
            for key,error in report["errors"].items():
                lines.append("Unavailable — {}: {}".format(key,error))
            lines.append(report["evidence_boundary"])
            self.status.setText("\\n".join(lines))
            return report
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
            self.status.setText("Guest network diagnosis failed: "+str(e))
            return None
    def compare_saved_network_reports(self):
        self.last_saved_network_comparison=None
        before_path,_picked=QFileDialog.getOpenFileName(self,"Choose earlier network report","","JSON report (*.json)")
        if not before_path:
            return False
        after_path,_picked=QFileDialog.getOpenFileName(self,"Choose later network report","","JSON report (*.json)")
        if not after_path:
            return False
        try:
            before=parse_network_diagnostic_json(Path(before_path).read_bytes())
            after=parse_network_diagnostic_json(Path(after_path).read_bytes())
            result=compare_saved_network_diagnostics(before,after)
            self.last_saved_network_comparison=result
            lines=[
                "Offline report comparison — identity: {}".format(result["identity"]),
                "State: {} -> {}".format(result["before_state"],result["after_state"]),
                "Sources added: {}".format(", ".join(result["sources_added"]) or "none"),
                "Sources removed: {}".format(", ".join(result["sources_removed"]) or "none"),
                "Error categories added: {}".format(", ".join(result["error_categories_added"]) or "none"),
                "Error categories removed: {}".format(", ".join(result["error_categories_removed"]) or "none"),
                "Correlation counts (earlier): {}".format(result["correlation_counts_before"] or "unavailable"),
                "Correlation counts (later): {}".format(result["correlation_counts_after"] or "unavailable"),
                result["comparison_boundary"],
            ]
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setText("\\n".join(lines))
            return result
        except (OSError,ValueError) as e:
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setText("Offline report comparison rejected: "+str(e))
            return False
    def export_saved_network_comparison(self):
        result=self.last_saved_network_comparison
        if result is None:
            self.status.setText(_t("Compare two saved network reports before exporting a comparison."))
            return False
        target,_=QFileDialog.getSaveFileName(self,"Export offline comparison summary","","JSON report (*.json)")
        if not target:
            return False
        if not target.lower().endswith(".json"):
            target += ".json"
        try:
            payload=serialize_saved_network_comparison(result).encode("utf-8")
            output=QSaveFile(target)
            if not output.open(QIODevice.OpenModeFlag.WriteOnly):
                self.status.setText("Unable to open comparison destination: "+output.errorString())
                return False
            written=output.write(payload)
            if written != len(payload):
                output.cancelWriting()
                self.status.setText("Unable to write the complete comparison: "+output.errorString())
                return False
            if not output.commit():
                self.status.setText("Unable to finalize comparison: "+output.errorString())
                return False
            self.status.setText("Offline metadata comparison exported to "+target+". No guest identifiers or raw addresses are included.")
            return True
        except (ValueError,OSError,RuntimeError) as e:
            self.status.setText("Comparison export failed: "+str(e))
            return False
    def review_saved_network_comparison(self):
        path,_picked=QFileDialog.getOpenFileName(self,_t("Review saved comparison summary (offline)"),"","JSON report (*.json)")
        if not path:
            return False
        try:
            report=parse_saved_network_comparison_json(Path(path).read_bytes())
            lines=[
                "Offline comparison summary — identity: {}".format(report["identity"]),
                "State: {} -> {}".format(report["before_state"],report["after_state"]),
                "Sources added: {}".format(", ".join(report["sources_added"]) or "none"),
                "Sources removed: {}".format(", ".join(report["sources_removed"]) or "none"),
                "Error categories added: {}".format(", ".join(report["error_categories_added"]) or "none"),
                "Error categories removed: {}".format(", ".join(report["error_categories_removed"]) or "none"),
                "Correlation counts (earlier): {}".format(report["correlation_counts_before"] or "unavailable"),
                "Correlation counts (later): {}".format(report["correlation_counts_after"] or "unavailable"),
                report["comparison_boundary"],
                "Imported summary only; no source report, guest command, libvirt call or network request was used.",
            ]
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setText("\\n".join(lines))
            return report
        except (OSError,ValueError) as e:
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setText("Offline comparison summary rejected: "+str(e))
            return False
    def import_network_diagnostic(self):
        path,_picked=QFileDialog.getOpenFileName(self,_t("Review saved network report (offline)"),"","JSON report (*.json)")
        if not path:
            return False
        try:
            report=parse_network_diagnostic_json(Path(path).read_bytes())
            sources=", ".join(sorted(report["reports"])) or "none"
            errors=len(report["errors"])
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setText(
                "Offline report reviewed — state: {}; sources: {}; recorded errors: {}. "
                "Untrusted file only; no guest command or network request was run.\n{}".format(
                    report["state"],sources,errors,report["evidence_boundary"])
            )
            return report
        except (OSError,ValueError) as e:
            self.status.setText("Offline report rejected: "+str(e))
            return False
    def audit_last_network_diagnostic(self):
        report=self.last_network_diagnostic
        if report is None:
            self.last_network_privacy_audit=None
            self.status.setText(_t("Run a guest network diagnosis before auditing its privacy."))
            return False
        try:
            result=audit_network_diagnostic_privacy(report)
            self.last_network_privacy_audit=result
            kinds=", ".join(sorted({item["type"] for item in result["findings"]})) or "none detected"
            completeness="Scan incomplete; inspect the report manually." if result["truncated"] else "Traversal limits were not reached."
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setText(
                "Local privacy audit: {} potential identifier locations; types: {}. "
                "Matched values are hidden. {} This heuristic can miss unusual or encoded identifiers; "
                "review the actual export manually before sharing.".format(
                    result["finding_count"],kinds,completeness)
            )
            return result
        except (TypeError,ValueError) as e:
            self.last_network_privacy_audit=None
            self.status.setText("Local privacy audit could not inspect this report: "+str(e))
            return False

    def export_network_diagnostic(self,redact=False):
        report=self.last_network_diagnostic
        if report is None:
            self.status.setText(_t("Run a guest network diagnosis before exporting."))
            return False
        target,_=QFileDialog.getSaveFileName(self,"Export guest network evidence","","JSON report (*.json)")
        if not target:
            return False
        if not target.lower().endswith(".json"):
            target += ".json"
        try:
            export_report=redact_network_diagnostic(report) if redact else report
            payload=serialize_network_diagnostic(export_report).encode("utf-8")
            output=QSaveFile(target)
            if not output.open(QIODevice.OpenModeFlag.WriteOnly):
                self.status.setText("Unable to open report destination: "+output.errorString())
                return False
            written=output.write(payload)
            if written != len(payload):
                output.cancelWriting()
                self.status.setText("Unable to write the complete diagnostic report: "+output.errorString())
                return False
            if not output.commit():
                self.status.setText("Unable to finalize diagnostic report: "+output.errorString())
                return False
            label="Privacy-redacted" if redact else "Full"
            self.status.setText(label+" network evidence exported to "+target+". Review the file before sharing.")
            return True
        except (ValueError,OSError,RuntimeError) as e:
            self.status.setText("Diagnostic report export failed: "+str(e))
            return False
    def refresh(self):
        self.items.clear()
        try:
            for guest in self.provider(self.connection.currentText()):
                item=QListWidgetItem(guest.name+" — "+guest.state);item.setData(Qt.ItemDataRole.UserRole,guest.uuid);self.items.addItem(item)
            self.status.setText(f"{self.items.count()} local guests; verify the Windows guest before starting");return True
        except (ValueError,OSError,subprocess.TimeoutExpired) as e:self.status.setText(str(e));return False
    def open_console(self):
        item=self.items.currentItem()
        if item is None:return False
        try:
            program,args=self.viewer(self.connection.currentText(),item.data(Qt.ItemDataRole.UserRole))
            ok,_=self.launcher(program,list(args))
            self.status.setText(_t("Guest display requested") if ok else _t("Guest display launch failed"))
            return bool(ok)
        except (ValueError,OSError,RuntimeError,subprocess.TimeoutExpired) as e:
            self.status.setText(str(e));return False
    def action(self,action):
        if action not in ("start","stop"):return False
        item=self.items.currentItem()
        if item is None:return False
        uri=self.connection.currentText();key=item.data(Qt.ItemDataRole.UserRole)
        if QMessageBox.question(self,"Confirm VM request",("Start" if action=="start" else "Request graceful shutdown of")+" this guest? "+item.text())!=QMessageBox.StandardButton.Yes:return False
        try:
            (self.starter if action=="start" else self.stopper)(uri,key)
            self.status.setText(_t("Request submitted. Refresh to verify guest state."));return True
        except (ValueError,OSError,subprocess.TimeoutExpired) as e:self.status.setText(str(e));return False
def main():
    app=QApplication(sys.argv);w=WindowsBridge();w.show();return app.exec()
if __name__=="__main__":sys.exit(main())
