"""Save and load one installer profile document, atomically and inside one root.

The only file this module touches is a profile document under the caller's chosen
root. It never installs anything, never touches a disk device, and refuses to follow
symbolic links or to write outside the root it was given.
"""
import os
import tempfile

from installer_profile_document import parse_document, to_json, validate_document

_MAX_DOCUMENT_BYTES = 64 * 1024
_DOCUMENT_NAME = "installer-profile.json"


def _absolute(path):
    if not isinstance(path, str) or not path:
        raise ValueError("path must be a non-empty string")
    if "\x00" in path:
        raise ValueError("path must not contain a null byte")
    return os.path.abspath(path)


def _inside(root, candidate):
    root = os.path.realpath(root)
    candidate = os.path.realpath(candidate)
    return candidate == root or candidate.startswith(root + os.sep)


def document_path(root):
    """Return the document path inside root, refusing a root that is a symlink."""
    root_path = _absolute(root)
    if os.path.islink(root_path):
        raise ValueError("the profile root must not be a symbolic link")
    return os.path.join(root_path, _DOCUMENT_NAME)


def save_document(root, document):
    """Write the document atomically under root and return its path.

    The bytes are written to a temporary file in the same directory and moved into
    place with os.replace, so a reader never sees a half-written document. An
    existing document is replaced only after the new one is complete.
    """
    validated = validate_document(document)
    text = to_json(validated)
    raw = text.encode("utf-8")
    if len(raw) > _MAX_DOCUMENT_BYTES:
        raise ValueError("profile document exceeds the size limit")

    root_path = _absolute(root)
    if os.path.islink(root_path):
        raise ValueError("the profile root must not be a symbolic link")
    if not os.path.isdir(root_path):
        raise ValueError("the profile root must already exist as a directory")
    target = os.path.join(root_path, _DOCUMENT_NAME)
    if not _inside(root_path, target):
        raise ValueError("the document path escapes the profile root")
    if os.path.islink(target):
        raise ValueError("the existing document is a symbolic link")

    handle = None
    temporary = None
    try:
        descriptor, temporary = tempfile.mkstemp(prefix=".installer-profile-", dir=root_path)
        handle = os.fdopen(descriptor, "wb")
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
        handle.close()
        handle = None
        os.replace(temporary, target)
        temporary = None
    finally:
        if handle is not None:
            handle.close()
        if temporary is not None and os.path.exists(temporary):
            os.unlink(temporary)
    return target


def load_document(root, max_bytes=_MAX_DOCUMENT_BYTES):
    """Read and validate the document under root.

    A missing document raises FileNotFoundError so a caller can tell "nothing saved
    yet" apart from "saved but unreadable".
    """
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")
    root_path = _absolute(root)
    if os.path.islink(root_path):
        raise ValueError("the profile root must not be a symbolic link")
    target = os.path.join(root_path, _DOCUMENT_NAME)
    if not _inside(root_path, target):
        raise ValueError("the document path escapes the profile root")
    if os.path.islink(target):
        raise ValueError("the saved document is a symbolic link")
    with open(target, "rb") as handle:
        raw = handle.read(max_bytes + 1)
    if len(raw) > max_bytes:
        raise ValueError("the saved document exceeds the byte limit")
    return parse_document(raw, max_bytes=max_bytes)
