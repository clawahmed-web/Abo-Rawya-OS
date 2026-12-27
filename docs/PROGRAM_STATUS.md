# Program status — four honest states

The owner's transparency rule asks for one state per program and service:
installed, available, not installed or unknown. Patch 194 adds the module that
answers it from the machine itself, and refuses to invent an answer when the
machine cannot give one.

The module is `usr/lib/abo-rawya/program_status.py`. It is read-only: no index
refresh, no download, no install, no removal, no sudo, no network.

## What it reads

- `dpkg-query -W -f='${Package}\t${db:Status-Status}\n'`, through the same
  trusted reader the package inventory already uses. A package counts as
  installed only when its status is exactly `installed`.
- `apt-cache policy <name>` for a package that is not installed, to see whether
  the local metadata carries a candidate for it. Nothing is downloaded.

## What each state means

| State | Meaning |
|---|---|
| `installed` | dpkg reports the package as fully installed. |
| `available` | Not installed, and the local package metadata carries a candidate version. |
| `not-installed` | Not installed, and the local metadata has no candidate (it reports `(none)`). |
| `unknown` | The machine could not answer: the package database or the metadata query failed, timed out, or printed something unusable. |

The reason sits beside every program, so the interface can say *why* rather than
only *what*.

## What it reports

`program_states(packages, runner=subprocess.run)` returns:

- `state`: `ok` when the package database was read, `unknown` when it was not.
- `programs`: one `{package, state, reason}` per requested name, in the order asked.
- `counts`: how many programs sit in each of the four states.
- `reason`: a plain sentence for the `unknown` case.

`describe_program_states(summary)` turns that into one short English sentence.

Only names from the project's own reviewed list are accepted
(`reviewed_packages()`: the core set plus every installation profile). An unknown
name, a duplicate or a non-list raises `ValueError` instead of being reported as
missing software.

## Limits, stated plainly

- "Available" means the local metadata carries a candidate. It is not a claim
  that the package installs cleanly, that its dependencies resolve, or that the
  download will succeed.
- When the package database cannot be read, **every** program is `unknown`. The
  module never falls back to "not installed" to look complete.
- This reports packages, not running services. Service state is a separate
  question and is not claimed here.
- No interface is wired yet: the Settings surface that shows these four states is
  a later patch, and until then this document does not claim one exists.
