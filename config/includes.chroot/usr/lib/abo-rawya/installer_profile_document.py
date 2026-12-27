"""A saved, versioned installer profile document; never installs anything.

A profile document is what the installer will read one day: a name, the chosen
optional profiles and the interface language. This module only builds, validates
and resolves such a document against the declarative catalog in
``install_profiles``. It writes no file, runs no package command and makes no
network call.
"""
import json

import install_profiles

SCHEMA_VERSION = 1
_MAX_DOCUMENT_BYTES = 64 * 1024
_MAX_NAME = 60
_LANGUAGES = ("en", "ar")
_NAME_FORBIDDEN = set("\x00\n\r\t")


def _reject_control_characters(name):
    for character in name:
        if character in _NAME_FORBIDDEN or ord(character) < 32 or ord(character) == 127:
            raise ValueError("profile name must not contain control characters")


def _clean_name(name):
    if not isinstance(name, str):
        raise ValueError("profile name must be text")
    trimmed = name.strip()
    if not trimmed:
        raise ValueError("profile name must not be empty")
    if len(trimmed) > _MAX_NAME:
        raise ValueError("profile name is longer than the limit")
    _reject_control_characters(trimmed)
    return trimmed


def _whole_number(value, label):
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError("{} must be a non-negative integer".format(label))
    return value


def build_document(name, selection, *, language="en", created_at=0):
    """Build a validated profile document from a selection of profile keys."""
    if language not in _LANGUAGES:
        raise ValueError("language must be one of {}".format(", ".join(_LANGUAGES)))
    chosen = install_profiles.validate_selection(selection)
    return {
        "schema_version": SCHEMA_VERSION,
        "name": _clean_name(name),
        "language": language,
        "selection": list(chosen),
        "created_at": _whole_number(created_at, "created_at"),
    }


def validate_document(document):
    """Validate a parsed document and return a normalised copy."""
    if not isinstance(document, dict):
        raise ValueError("profile document must be an object")
    version = document.get("schema_version")
    if version != SCHEMA_VERSION:
        raise ValueError("profile document schema version is not supported")
    name = _clean_name(document.get("name"))
    language = document.get("language")
    if language not in _LANGUAGES:
        raise ValueError("language must be one of {}".format(", ".join(_LANGUAGES)))
    created_at = _whole_number(document.get("created_at"), "created_at")
    selection = document.get("selection")
    if not isinstance(selection, list):
        raise ValueError("selection must be a list of profile keys")
    chosen = install_profiles.validate_selection(selection)
    return {
        "schema_version": SCHEMA_VERSION,
        "name": name,
        "language": language,
        "selection": list(chosen),
        "created_at": created_at,
    }


def to_json(document, *, indent=2):
    """Return the document as bounded UTF-8 JSON text."""
    validated = validate_document(document)
    text = json.dumps(validated, ensure_ascii=False, indent=indent, sort_keys=True)
    if len(text.encode("utf-8")) > _MAX_DOCUMENT_BYTES:
        raise ValueError("profile document exceeds the size limit")
    return text


def parse_document(payload, max_bytes=_MAX_DOCUMENT_BYTES):
    """Parse bounded UTF-8 JSON into a validated profile document."""
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")
    if not isinstance(payload, (str, bytes)):
        raise ValueError("profile document must be UTF-8 JSON text")
    try:
        raw = payload if isinstance(payload, bytes) else payload.encode("utf-8")
        if not raw or len(raw) > max_bytes:
            raise ValueError("profile document is empty or exceeds the byte limit")
        decoded = raw.decode("utf-8")

        def unique_object(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("duplicate JSON object key")
                result[key] = value
            return result

        document = json.loads(decoded, object_pairs_hook=unique_object)
    except (UnicodeEncodeError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("profile document is not valid bounded UTF-8 JSON") from exc
    return validate_document(document)


def resolve(document, installed=()):
    """Resolve a document into the exact package plan the installer would read."""
    validated = validate_document(document)
    planned = install_profiles.plan(validated["selection"], installed)
    result = dict(planned)
    result["name"] = validated["name"]
    result["language"] = validated["language"]
    result["schema_version"] = validated["schema_version"]
    return result


def describe(document):
    """Return one short English sentence describing the document's selection."""
    validated = validate_document(document)
    selection = validated["selection"]
    if not selection:
        return "{}: core only, no optional profiles.".format(validated["name"])
    titles = [install_profiles.PROFILES[key].title for key in selection]
    return "{}: {} optional profile(s) — {}.".format(
        validated["name"], len(selection), ", ".join(titles)
    )
