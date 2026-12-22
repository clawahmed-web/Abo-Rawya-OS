# Exporting Windows guest network evidence

Patch 170 adds an explicit JSON export for the most recent successful or partial guest-network diagnosis in Windows Bridge.

1. Select the intended local guest.
2. Run **Diagnose selected guest network (read-only)**.
3. Choose **Export last network report** for complete evidence, or **Export privacy-redacted network report** for a safer shareable copy; then select a destination.

The report is written as UTF-8 JSON using an atomic save operation. A failed or incomplete write is not reported as successful. The cached report is invalidated when the selected guest or libvirt connection changes, so the export action cannot silently save a previous guest's report after changing selection.

**Privacy:** the report can contain the guest UUID, MAC addresses, private IP addresses, interface details, guest-agent version/capabilities, and error text. The full export retains UUID, MAC and IP values. The redacted export masks UUIDs and MACs, converts IPv4 values to their containing /24 network and IPv6 values to their containing /64 network, and masks unparseable address fields. It preserves the original in-memory report and other diagnostic context. Review either file before sharing; export happens only after the user chooses a destination, with no network upload or automatic sharing.

The export is an evidence snapshot, not a connectivity test. It does not establish DNS, gateway reachability, TLS validity or internet access. Tests cover strict JSON encoding, UTF-8 content, stable formatting, newline termination, and rejection of non-JSON/non-finite values. UI file-dialog behavior and actual Windows VM runtime remain subject to manual validation.

Patch 171 adds the explicit privacy-redacted export action. Automated tests verify nested IPv4/IPv6/UUID/MAC redaction, malformed address masking, preservation of non-sensitive context, and that the source report is not mutated. Redaction is a convenience, not a guarantee that free-text error messages or other fields contain no identifying data; inspect before sharing.


## Reviewing an exported report offline

Patch 172 adds **Review saved network report (offline)** to Windows Bridge. The action reads a user-selected JSON file locally, enforces a 2 MiB limit and strict UTF-8, rejects duplicate object keys and non-finite JSON numbers, and validates the diagnostic report's top-level shape. It displays only the report state, available source names, error count and evidence boundary. It does not attach the imported report to a selected VM, execute commands, contact libvirt, or make network requests.

Treat imported JSON as untrusted data. The viewer does not execute embedded content, but report text can still contain sensitive information. The importer is deliberately read-only and rejects malformed or oversized files.


## Comparing two saved reports offline

Patch 173 adds **Compare two saved network reports (offline)**. Choose an earlier and a later JSON report. Both files pass the same bounded parser before comparison. The summary compares report state, source categories, error categories and available DHCP/guest-agent correlation counts; it does not compare or print raw IP/MAC values.

The comparison labels identity as same guest only when both files contain matching valid guest UUIDs. Different valid UUIDs are explicitly flagged; redacted or missing UUIDs remain **unknown-or-redacted** and are never assumed to identify the same guest. This is a metadata comparison between saved snapshots, not a live connectivity or VM health test. Imported text is shown as plain text. Tests cover matching, different and redacted identities, source/error changes, correlation-count summaries and invalid report envelopes.


## Patch 174 — offline comparison export

After comparing two previously saved reports, Windows Bridge can explicitly export
the comparison summary as UTF-8 JSON. The versioned object contains only identity
confidence, before/after states, source and error-category changes, correlation
counts, and the offline evidence boundary. It excludes guest UUIDs, MAC addresses,
IP addresses, source report payloads, and free-text source errors. The file is
written atomically through QSaveFile.

The comparison is metadata-only and offline. It does not contact libvirt, a VM,
the guest agent, or any network endpoint. Export is available only after a
successful comparison. Treat the exported file as a summary, not as a replacement
for the original evidence reports.


## Patch 175 — review an exported comparison summary

Windows Bridge can now reopen a Patch 174 comparison-summary JSON file using
**Review saved comparison summary (offline)**. The importer accepts only the
versioned `abo-rawya.network-comparison.v1` envelope and its explicit allowlist
of summary fields. It is bounded to 2 MiB, requires UTF-8, rejects duplicate keys,
non-finite numbers, unsupported schema versions, unknown fields, malformed
category lists and invalid correlation counts. The display is plain text.

This is a summary viewer only. It does not load the original reports, associate
the summary with a live guest, invoke libvirt, execute guest commands or perform
network requests. Keep the original evidence reports separately if they are
needed for later analysis.


## Patch 176 — strict Unicode and byte-limit validation

The offline comparison-summary parser now converts unencodable Python strings
into a controlled validation error, rejects lone surrogate code points in
state, boundary, category and count-key strings, and requires its configurable
byte limit to be a positive integer (booleans and fractional values are not
accepted). This prevents malformed Unicode from reaching the plain-text Qt
viewer and avoids ambiguous or invalid parser-limit settings. Regression tests
cover raw surrogate input, JSON-escaped surrogate values and invalid limits.

The parser remains offline and read-only; this change does not contact libvirt,
a guest, or a network endpoint.

Windows Bridge can now reopen a Patch 174 comparison-summary JSON file using
**Review saved comparison summary (offline)**. The importer accepts only the
versioned `abo-rawya.network-comparison.v1` envelope and its explicit allowlist
of summary fields. It is bounded to 2 MiB, requires UTF-8, rejects duplicate keys,
non-finite numbers, unsupported schema versions, unknown fields, malformed
category lists and invalid correlation counts. The display is plain text.

This is a summary viewer only. It does not load the original reports, associate
the summary with a live guest, invoke libvirt, execute guest commands or perform
network requests. Keep the original evidence reports separately if they are
needed for later analysis.


## Offline comparison input validation

The saved-report comparison validates metadata before computing set differences or sorting keys. Source/error labels must be non-empty bounded UTF-8 strings, report state is capped at 512 characters, source/error maps are capped at 256 entries, and correlation counts are capped at 128 non-negative integer entries. Invalid types, mixed key types, lone Unicode surrogates, negative counts and boolean counts are rejected with a controlled validation error. The comparison remains offline and does not load source payloads or contact a VM.


## Patch 178 — serializer/parser contract alignment

The offline comparison-summary exporter now applies the same bounds as its strict
importer before writing JSON: UTF-8-valid bounded states and category labels,
maximum 256 entries per category list, maximum 128 correlation counters, and
non-negative integer counts excluding booleans. Duplicate category labels and
lone Unicode surrogates are rejected instead of emitting a file that the
strict viewer cannot reopen. Regression tests cover the boundaries and verify
that serialized output is accepted by the strict parser.


## Patch 179 — local privacy audit before sharing

The redacted-export helper cannot guarantee that arbitrary free-text errors or
unexpected nested fields contain no identifiers. Patch 179 adds an explicit
local audit helper for a diagnostic report before sharing. It scans string
values and object keys for UUID, MAC, IPv4 and IPv6 patterns, reports only the
field location and identifier type (never the matched value), and bounds the
walk by caller-supplied positive node/depth limits. Findings are capped at 256;
truncation is disclosed so an incomplete scan is not mistaken for a clean one.

This is a heuristic review aid, not a proof of privacy: unusual encodings,
obfuscated values and identifiers outside the supported patterns may be missed.
It performs no file write, network request, libvirt call or VM action. Review the
actual export manually even when the audit reports no findings.


## Patch 180 — Windows Bridge privacy-audit action

Windows Bridge now exposes **Audit last network report for identifiers (local)**
after a successful read-only guest-network diagnosis. The action runs the Patch
179 bounded scanner against the in-memory report and displays only the count and
types of potential identifier locations; matched values are never copied into
the status label. It explicitly warns that this heuristic can miss unusual or
encoded values and that the actual export still requires manual review. The
result is cleared when the selected guest or connection changes. The action
performs no file write, libvirt operation, guest command or network request.

Qt smoke coverage verifies the visible action, missing-report behavior, UUID/MAC/
IPv4/IPv6 detection, no-value disclosure in the UI, and reset behavior. This is
an audit aid, not a privacy guarantee or automatic export blocker.
