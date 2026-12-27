# Installer profile document

Patch 188 gives the chosen installation profiles a saved, versioned shape, so the
installer can read one document instead of ad-hoc selections. It builds, validates and
resolves that document. It writes no file, runs no package command and makes no network
call.

## The document

```json
{
  "schema_version": 1,
  "name": "Ahmed laptop",
  "language": "en",
  "selection": ["office", "development"],
  "created_at": 1765000000
}
```

- `schema_version` must be exactly `1`. Anything else is rejected rather than migrated
  silently.
- `name` is trimmed, must not be empty, is capped at 60 characters and may not contain
  control characters.
- `language` is `en` or `ar`.
- `selection` is a list of profile keys from the catalog in `install_profiles`; the
  canonical catalog order is applied and duplicates are rejected.
- `created_at` is a non-negative whole number of seconds.

An empty selection is valid and means core only.

## What resolution returns

`resolve(document, installed=())` returns the same plan `install_profiles.plan` produces
(requested packages, core, already installed, missing, external requirements) plus the
document's name, language and schema version. The core package set is always included,
and external or separately licensed requirements stay visible as text, never as an
assumed install.

## Safety limits

- Documents are capped at 64 KB and parsed with duplicate-key rejection.
- Unknown schema versions, unknown profile keys, wrong types, negative timestamps and
  oversized names are rejected instead of guessed at.
- Names are trimmed, never truncated: a caller who passes a 61-character name gets an
  error, not a silently shortened profile.

## Limits of this patch

- It does not install anything and is not wired into the live ISO build.
- Package names are still proposed Debian candidates; availability is not verified here.
- Nothing persists the document yet; saving it to disk and reading it back at install
  time is later work, with the user's explicit confirmation.
