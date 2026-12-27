# Saving the installer profile

Patch 191 persists one profile document (patch 188) so the installer can read the
user's choice later. It writes exactly one file, `installer-profile.json`, inside a root
the caller names, and it never touches a disk device or installs anything.

## How it writes

The bytes go to a temporary file in the same directory, are flushed and fsynced, and
are then moved into place with `os.replace`. A reader therefore never sees a
half-written document, and an existing document is replaced only once the new one is
complete. Temporary files are removed on failure.

## What it refuses

- A root that does not exist as a directory, or that is a symbolic link.
- A document path that would escape the root, or an existing document that is a
  symbolic link.
- A document that fails its own validation, before anything is written.
- Paths containing a null byte, empty paths, and documents over 64 KB.

## Reading

`load_document` raises `FileNotFoundError` when nothing has been saved, so a caller can
tell "not chosen yet" apart from "saved but unreadable". Unreadable, oversized, broken
or wrong-schema documents raise `ValueError`.

## Limits of this patch

- One document per root, with a fixed name; multiple saved profiles are later work.
- No file locking: two writers racing on the same root end with one complete document,
  not with a merge.
- The saved document is a preference, not proof of anything installed.
