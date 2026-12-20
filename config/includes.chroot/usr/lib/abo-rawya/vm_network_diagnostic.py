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
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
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
