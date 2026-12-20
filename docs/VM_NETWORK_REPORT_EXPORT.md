# Exporting Windows guest network evidence

Patch 170 adds an explicit JSON export for the most recent successful or partial guest-network diagnosis in Windows Bridge.

1. Select the intended local guest.
2. Run **Diagnose selected guest network (read-only)**.
3. Choose **Export last network report** and select a destination.

The report is written as UTF-8 JSON using an atomic save operation. A failed or incomplete write is not reported as successful. The cached report is invalidated when the selected guest or libvirt connection changes, so the export action cannot silently save a previous guest's report after changing selection.

**Privacy:** the report can contain the guest UUID, MAC addresses, private IP addresses, interface details, guest-agent version/capabilities, and error text. Review the file and remove sensitive network information before sharing it. Export happens only after the user chooses a destination; no network upload or automatic sharing occurs.

The export is an evidence snapshot, not a connectivity test. It does not establish DNS, gateway reachability, TLS validity or internet access. Tests cover strict JSON encoding, UTF-8 content, stable formatting, newline termination, and rejection of non-JSON/non-finite values. UI file-dialog behavior and actual Windows VM runtime remain subject to manual validation.
