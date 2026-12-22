"""Read-only consolidated network evidence for one selected local VM."""
import re
import subprocess

_UUID = re.compile(r"^[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
from vm_network_inspection import inspect_guest_interfaces
from vm_dhcp_leases import inspect_guest_dhcp_leases
from vm_guest_agent import inspect_guest_agent_interfaces
from vm_guest_agent_info import inspect_guest_agent_capabilities
from vm_network_compare import compare_guest_network_reports


def diagnose_guest_network(
    uuid,
    uri="qemu:///system",
    nic_inspector=inspect_guest_interfaces,
    lease_inspector=inspect_guest_dhcp_leases,
    agent_inspector=inspect_guest_agent_interfaces,
    capability_inspector=inspect_guest_agent_capabilities,
):
    """Collect independent read-only snapshots; partial results survive unavailable sources."""
    if uri not in ("qemu:///system", "qemu:///session"):
        raise ValueError("Only local libvirt connections are allowed")
    if not isinstance(uuid, str) or not _UUID.fullmatch(uuid):
        raise ValueError("A valid guest UUID is required")
    reports = {}
    errors = {}
    for key, inspector in (
        ("libvirt_nics", nic_inspector),
        ("dhcp_leases", lease_inspector),
        ("guest_agent", agent_inspector),
        ("guest_agent_capabilities", capability_inspector),
    ):
        try:
            reports[key] = inspector(uuid, uri)
        except (ValueError, OSError, RuntimeError, TimeoutError, subprocess.SubprocessError) as exc:
            errors[key] = str(exc)[:300]

    comparison = None
    if "dhcp_leases" in reports and "guest_agent" in reports:
        try:
            comparison = compare_guest_network_reports(
                reports["dhcp_leases"], reports["guest_agent"]
            )
        except ValueError as exc:
            errors["correlation"] = str(exc)[:300]

    if errors:
        state = "partial"
    elif comparison is not None:
        state = "snapshots-collected"
    else:
        state = "observations-collected"

    return {
        "uuid": uuid.lower(),
        "state": state,
        "reports": reports,
        "errors": errors,
        "correlation": comparison,
        "evidence_boundary": (
            "Read-only snapshots only. No DNS lookup, gateway probe, TLS request, "
            "internet test, guest mutation, or host network change was performed."
        ),
    }


def serialize_network_diagnostic(report):
    """Serialize a diagnostic snapshot as stable, strict JSON for explicit export."""
    import json
    if not isinstance(report, dict):
        raise ValueError("A diagnostic report object is required")
    try:
        return json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n"
    except (TypeError, ValueError) as exc:
        raise ValueError("Diagnostic report contains values that cannot be exported as JSON") from exc



def parse_network_diagnostic_json(payload, max_bytes=2 * 1024 * 1024):
    """Parse a bounded offline report without executing or contacting a guest."""
    import json

    if not isinstance(payload, (bytes, str)):
        raise ValueError("A UTF-8 JSON payload is required")
    try:
        raw = payload if isinstance(payload, bytes) else payload.encode("utf-8")
        if not raw or len(raw) > max_bytes:
            raise ValueError("Report is empty or exceeds the 2 MiB import limit")
        decoded = raw.decode("utf-8")

        def unique_object(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("Duplicate JSON object key: {}".format(key))
                result[key] = value
            return result

        def reject_constant(value):
            raise ValueError("Non-finite JSON number is not allowed: {}".format(value))

        report = json.loads(
            decoded,
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
    except (UnicodeEncodeError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Report is not valid bounded UTF-8 JSON") from exc

    if not isinstance(report, dict):
        raise ValueError("Diagnostic report root must be an object")
    if not isinstance(report.get("state"), str):
        raise ValueError("Diagnostic report state must be a string")
    if not isinstance(report.get("reports"), dict):
        raise ValueError("Diagnostic report reports field must be an object")
    if not isinstance(report.get("errors"), dict):
        raise ValueError("Diagnostic report errors field must be an object")
    if not isinstance(report.get("evidence_boundary"), str):
        raise ValueError("Diagnostic report evidence boundary must be a string")
    if "uuid" in report and not isinstance(report["uuid"], str):
        raise ValueError("Diagnostic report UUID field must be a string")
    if report.get("correlation") is not None and not isinstance(report["correlation"], dict):
        raise ValueError("Diagnostic report correlation must be an object or null")
    return report


def compare_saved_network_diagnostics(before, after):
    """Compare two offline reports using bounded, validated metadata only."""
    def valid_label(value):
        if not isinstance(value, str) or not value or len(value) > 128:
            return False
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            return False
        return True

    def validate_report(label, report):
        if not isinstance(report, dict):
            raise ValueError("{} diagnostic report must be an object".format(label))
        if not isinstance(report.get("reports"), dict) or not isinstance(report.get("errors"), dict):
            raise ValueError("{} diagnostic report has an invalid envelope".format(label))
        state = report.get("state")
        if not isinstance(state, str) or len(state) > 512:
            raise ValueError("{} diagnostic report state must be a bounded UTF-8 string".format(label))
        try:
            state.encode("utf-8")
        except UnicodeEncodeError as exc:
            raise ValueError("{} diagnostic report state must be a bounded UTF-8 string".format(label)) from exc
        for field in ("reports", "errors"):
            keys = report[field]
            if len(keys) > 256 or any(not valid_label(key) for key in keys):
                raise ValueError("{} diagnostic report {} keys are invalid or unbounded".format(label, field))
        correlation = report.get("correlation")
        values = correlation.get("counts") if isinstance(correlation, dict) else None
        if values is not None:
            if not isinstance(values, dict) or len(values) > 128:
                raise ValueError("{} diagnostic report correlation counts are invalid".format(label))
            if any(not valid_label(key) or not isinstance(value, int)
                   or isinstance(value, bool) or value < 0 for key, value in values.items()):
                raise ValueError("{} diagnostic report correlation counts are invalid".format(label))

    validate_report("before", before)
    validate_report("after", after)
    before_uuid = before.get("uuid")
    after_uuid = after.get("uuid")
    if (isinstance(before_uuid, str) and _UUID.fullmatch(before_uuid)
            and isinstance(after_uuid, str) and _UUID.fullmatch(after_uuid)):
        identity = "same-guest" if before_uuid.lower() == after_uuid.lower() else "different-guests"
    else:
        identity = "unknown-or-redacted"

    before_sources = set(before["reports"])
    after_sources = set(after["reports"])
    before_errors = set(before["errors"])
    after_errors = set(after["errors"])

    def counts(report):
        correlation = report.get("correlation")
        values = correlation.get("counts") if isinstance(correlation, dict) else None
        return dict(values) if isinstance(values, dict) else {}

    return {
        "identity": identity,
        "before_state": before["state"],
        "after_state": after["state"],
        "sources_added": sorted(after_sources - before_sources),
        "sources_removed": sorted(before_sources - after_sources),
        "error_categories_added": sorted(after_errors - before_errors),
        "error_categories_removed": sorted(before_errors - after_errors),
        "correlation_counts_before": counts(before),
        "correlation_counts_after": counts(after),
        "comparison_boundary": "Offline metadata comparison only; no live VM, guest command, or network state was queried.",
    }

def redact_network_diagnostic(report):
    """Return a copy with guest UUID, MAC and IP address values masked for sharing."""
    import copy
    import ipaddress

    if not isinstance(report, dict):
        raise ValueError("A diagnostic report object is required")
    result = copy.deepcopy(report)

    def masked_ip(value):
        try:
            interface = ipaddress.ip_interface(value)
        except (ValueError, TypeError):
            try:
                address = ipaddress.ip_address(value)
            except (ValueError, TypeError):
                return "[REDACTED]"
            prefix = 24 if address.version == 4 else 64
            interface = ipaddress.ip_interface("{}/{}".format(address, prefix))
        prefix = 24 if interface.version == 4 else 64
        network = ipaddress.ip_network("{}/{}".format(interface.ip, prefix), strict=False)
        return "{}/{}".format(network.network_address, prefix)

    def walk(value, key=""):
        normalized = key.lower().replace("-", "_")
        if isinstance(value, dict):
            return {name: walk(item, name) for name, item in value.items()}
        if isinstance(value, list):
            return [walk(item, key) for item in value]
        if not isinstance(value, str):
            return value
        if normalized in ("uuid", "guest_uuid", "domain_uuid"):
            return "[REDACTED UUID]"
        if normalized in ("mac", "mac_address", "hwaddr"):
            return "[REDACTED MAC]"
        if normalized in ("ip", "ip_address", "ipv4", "ipv6", "address"):
            return masked_ip(value)
        return value

    return walk(result)



def audit_network_diagnostic_privacy(report, max_nodes=10000, max_depth=32):
    """Find likely UUID, MAC and IP values without returning the values themselves."""
    import ipaddress

    if not isinstance(report, (dict, list)):
        raise ValueError("A diagnostic report object or list is required")
    if (not isinstance(max_nodes, int) or isinstance(max_nodes, bool) or max_nodes <= 0
            or not isinstance(max_depth, int) or isinstance(max_depth, bool) or max_depth <= 0):
        raise ValueError("Audit traversal limits must be positive integers")

    patterns = (
        ("uuid", re.compile(r"(?i)(?<![0-9a-f])[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}(?![0-9a-f])")),
        ("mac", re.compile(r"(?i)(?<![0-9a-f])(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}(?![0-9a-f])")),
        ("ipv4", re.compile(r"(?<![0-9.])(?:[0-9]{1,3}\\.){3}[0-9]{1,3}(?![0-9.])")),
        ("ipv6", re.compile(r"(?i)(?<![0-9a-f:])(?:[0-9a-f]{1,4}:){2,7}[0-9a-f]{0,4}(?![0-9a-f:])|(?<![0-9a-f:])(?:[0-9a-f]{1,4}:){1,7}:(?![0-9a-f:])")),
    )
    findings = []
    seen = set()
    visited = 0
    truncated = False

    def inspect_text(value, path):
        nonlocal truncated
        for kind, pattern in patterns:
            for match in pattern.finditer(value):
                token = match.group(0)
                valid = True
                if kind == "ipv4":
                    try:
                        ipaddress.IPv4Address(token)
                    except ValueError:
                        valid = False
                elif kind == "ipv6":
                    try:
                        ipaddress.IPv6Address(token)
                    except ValueError:
                        valid = False
                if not valid:
                    continue
                item = (path, kind)
                if item in seen:
                    continue
                seen.add(item)
                if len(findings) < 256:
                    findings.append({"path": path, "type": kind})
                else:
                    truncated = True

    def walk(value, path, depth):
        nonlocal visited, truncated
        if visited >= max_nodes:
            truncated = True
            return
        visited += 1
        if depth > max_depth:
            truncated = True
            return
        if isinstance(value, dict):
            for index, (key, item) in enumerate(value.items()):
                if visited >= max_nodes:
                    truncated = True
                    break
                key_path = "{}[key:{}]".format(path, index)
                if isinstance(key, str):
                    inspect_text(key, key_path)
                walk(item, "{}[{}]".format(path, index), depth + 1)
        elif isinstance(value, list):
            for index, item in enumerate(value):
                if visited >= max_nodes:
                    truncated = True
                    break
                walk(item, "{}[{}]".format(path, index), depth + 1)
        elif isinstance(value, str):
            inspect_text(value, path)

    walk(report, "$", 0)
    return {
        "findings": findings,
        "finding_count": len(seen),
        "visited_nodes": visited,
        "truncated": truncated,
        "boundary": "Local text scan only; no values are returned and no network or VM is contacted.",
    }


def serialize_saved_network_comparison(result):
    """Serialize a bounded allowlisted offline comparison summary."""
    import json
    if not isinstance(result, dict):
        raise ValueError("A comparison result object is required")
    if result.get("identity") not in ("same-guest", "different-guests", "unknown-or-redacted"):
        raise ValueError("Comparison identity is invalid")

    def valid_text(value, maximum, allow_empty=False):
        if not isinstance(value, str) or len(value) > maximum or (not allow_empty and not value):
            return False
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            return False
        return True

    normalized = {"schema": "abo-rawya.network-comparison.v1", "identity": result["identity"]}
    for field in ("before_state", "after_state", "comparison_boundary"):
        value = result.get(field)
        if not valid_text(value, 512, allow_empty=(field == "comparison_boundary")):
            raise ValueError("Comparison {} must be a bounded UTF-8 string".format(field))
        normalized[field] = value

    for field in ("sources_added", "sources_removed", "error_categories_added", "error_categories_removed"):
        values = result.get(field)
        if not isinstance(values, list) or len(values) > 256:
            raise ValueError("Comparison {} must be a bounded list".format(field))
        if any(not valid_text(item, 128) for item in values):
            raise ValueError("Comparison {} contains an invalid category".format(field))
        if len(values) != len(set(values)):
            raise ValueError("Comparison {} contains duplicate categories".format(field))
        normalized[field] = sorted(values)

    for field in ("correlation_counts_before", "correlation_counts_after"):
        values = result.get(field)
        if not isinstance(values, dict) or len(values) > 128:
            raise ValueError("Comparison {} must be a bounded object".format(field))
        if any(not valid_text(key, 128) or not isinstance(value, int)
               or isinstance(value, bool) or value < 0 for key, value in values.items()):
            raise ValueError("Comparison {} contains invalid counts: keys must be bounded UTF-8 and values non-negative integers".format(field))
        normalized[field] = dict(sorted(values.items()))
    return json.dumps(normalized, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + chr(10)


def parse_saved_network_comparison_json(payload, max_bytes=2 * 1024 * 1024):
    """Parse a bounded, versioned offline comparison summary; never execute input."""
    import json

    if not isinstance(payload, (bytes, str)):
        raise ValueError("A UTF-8 comparison payload is required")
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes <= 0:
        raise ValueError("Comparison byte limit must be a positive integer")
    try:
        raw = payload if isinstance(payload, bytes) else payload.encode("utf-8")
        if not raw or len(raw) > max_bytes:
            raise ValueError("Comparison is empty or exceeds the 2 MiB import limit")
        decoded = raw.decode("utf-8")

        def unique_object(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("Duplicate JSON object key: {}".format(key))
                result[key] = value
            return result

        def reject_constant(value):
            raise ValueError("Non-finite JSON number is not allowed: {}".format(value))

        report = json.loads(decoded, object_pairs_hook=unique_object, parse_constant=reject_constant)
    except (UnicodeEncodeError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("Comparison is not valid bounded UTF-8 JSON") from exc

    if not isinstance(report, dict):
        raise ValueError("Comparison root must be an object")
    required = {
        "schema", "identity", "before_state", "after_state",
        "sources_added", "sources_removed", "error_categories_added",
        "error_categories_removed", "correlation_counts_before",
        "correlation_counts_after", "comparison_boundary",
    }
    if set(report) != required:
        raise ValueError("Comparison fields do not match the versioned schema")
    if report["schema"] != "abo-rawya.network-comparison.v1":
        raise ValueError("Unsupported comparison schema")
    if report["identity"] not in ("same-guest", "different-guests", "unknown-or-redacted"):
        raise ValueError("Comparison identity is invalid")

    def valid_text(value):
        if not isinstance(value, str):
            return False
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            return False
        return True

    for field in ("before_state", "after_state", "comparison_boundary"):
        value = report[field]
        if not valid_text(value) or len(value) > 512:
            raise ValueError("Comparison {} must be a bounded UTF-8 string".format(field))
    for field in ("sources_added", "sources_removed", "error_categories_added", "error_categories_removed"):
        values = report[field]
        if not isinstance(values, list) or len(values) > 256:
            raise ValueError("Comparison {} must be a bounded list".format(field))
        if any(not valid_text(item) or not item or len(item) > 128 for item in values):
            raise ValueError("Comparison {} contains an invalid category".format(field))
        if len(values) != len(set(values)):
            raise ValueError("Comparison {} contains duplicate categories".format(field))
    for field in ("correlation_counts_before", "correlation_counts_after"):
        values = report[field]
        if not isinstance(values, dict) or len(values) > 128:
            raise ValueError("Comparison {} must be a bounded object".format(field))
        if any(not valid_text(key) or not key or len(key) > 128
               or not isinstance(value, int) or isinstance(value, bool) or value < 0
               for key, value in values.items()):
            raise ValueError("Comparison {} contains invalid counts".format(field))
    return report
