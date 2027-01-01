"""Ask the machine about a list of programs, one answer each.

`package_source` knows how to read the text `apt-cache policy` prints, and
`package_states` owns the five answers. This module is the small join between
them: it builds the command, hands it to a runner the caller supplies, and turns
the output into one row per package.

Rules:

* The runner is passed in, never imported. A test can answer with whatever text
  it wants, and nothing here decides that a package tool exists.
* A command that failed, printed nothing, or was never run gives *unknown*: the
  machine did not answer, so there is nothing honest to say beyond that.
* Names are trimmed and de-duplicated, and the rows come back in the order they
  were asked for, so the caller's list and the answer line up.
"""
import package_source
import package_states

FAILED = "الأمر ما رجعش إجابة، فمش هنقول إنه موجود ولا ناقص."

# dpkg's own answer, when the package cache cannot give one. Reading the installed
# database is a different question from reading the source's candidate, and a
# machine that has dpkg but a broken cache can still say "installed" honestly.
DPKG_STATUS = ("dpkg-query", "-W", "-f=${Status}", "{}")
DPKG_INSTALLED = "install ok installed"
DPKG_GONE = ("deinstall ok config-files", "purge ok config-files", "unknown ok not-installed")
DPKG_UNKNOWN = "قراءة dpkg ما رجعتش حالة مفهومة، فمش هنقول إنه موجود ولا ناقص."
# dpkg answers "no packages found matching X" when the machine simply does not have
# it. That is an answer about this machine, which is the owner's question.
DPKG_NOT_FOUND = "no packages found matching"
NOT_ON_MACHINE = "مش متثبّت على الجهاز (dpkg)."


def _names(names):
    if not isinstance(names, (list, tuple)):
        raise ValueError("names are a list")
    clean = []
    for name in names:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("every name is text")
        name = name.strip()
        if name not in clean:
            clean.append(name)
    return clean


def dpkg_status(text):
    """What dpkg's status field means, as a state or None when it says nothing useful."""
    if not isinstance(text, str):
        raise ValueError("dpkg answers with text")
    answer = text.strip()
    if answer == DPKG_INSTALLED:
        return "installed"
    if answer in DPKG_GONE:
        return "missing"
    return None


def read_from_dpkg(name, runner):
    """One row from dpkg's installed database, or None when dpkg cannot answer."""
    result = runner(list(DPKG_STATUS[:-1]) + [name])
    if not isinstance(result, tuple) or len(result) != 3:
        raise ValueError("a runner answers (code, out, err)")
    code, out, err = result
    if code != 0:
        if isinstance(err, str) and DPKG_NOT_FOUND in err:
            return {"name": name, "state": "missing", "reason": package_states.MISSING,
                    "source": "dpkg", "because": NOT_ON_MACHINE}
        return None
    if not isinstance(out, str) or not out.strip():
        return None
    state = dpkg_status(out)
    if state is None:
        return {"name": name, "state": "unknown", "reason": package_states.UNKNOWN,
                "because": DPKG_UNKNOWN}
    if state == "installed":
        return {"name": name, "state": "installed", "reason": package_states.INSTALLED,
                "source": "dpkg"}
    return {"name": name, "state": "missing", "reason": package_states.MISSING,
            "source": "dpkg"}


def read_one(name, runner, fallback=None):
    """One row, from one run of the command."""
    argv = package_source.policy_command(name)
    result = runner(argv)
    if not isinstance(result, tuple) or len(result) != 3:
        raise ValueError("a runner answers (code, out, err)")
    code, out, err = result
    if type(code) is not int:
        raise ValueError("a runner's code is a whole number")
    if not isinstance(out, str) or not isinstance(err, str):
        raise ValueError("a runner's output is text")
    if code != 0:
        # The package cache did not answer. dpkg's own database can still say
        # whether the program is on this machine, so ask it before giving up.
        if callable(fallback):
            row = read_from_dpkg(name, fallback)
            if row is not None:
                return row
        return {"name": name, "state": "unknown", "reason": package_states.UNKNOWN, "because": FAILED}
    facts = package_source.facts_for_states(name, out)
    if not facts.get("asked", True) and not facts.get("candidate") and not facts.get("installed"):
        # The source printed something, but not about this name.
        if callable(fallback):
            row = read_from_dpkg(name, fallback)
            if row is not None:
                return row
        return {"name": name, "state": "unknown", "reason": package_states.UNKNOWN}
    row = package_states.classify(name, facts)
    if row.get("state") == "unknown" and callable(fallback):
        # The cache answered, but not with anything usable. dpkg can still say
        # whether the program is on this machine.
        from_dpkg = read_from_dpkg(name, fallback)
        if from_dpkg is not None and from_dpkg.get("state") != "unknown":
            return from_dpkg
    return row


def read_states(names, runner, fallback=None):
    """One row per name, in the order asked, duplicates folded."""
    if not callable(runner):
        raise ValueError("a runner is something to call")
    if fallback is not None and not callable(fallback):
        raise ValueError("a fallback runner is something to call")
    return [read_one(name, runner, fallback) for name in _names(names)]


def summary(rows):
    """The five counts, from `package_states`, so both files speak the same way."""
    return package_states.summary(rows)
