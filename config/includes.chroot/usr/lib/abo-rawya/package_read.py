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


def read_one(name, runner):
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
        return {"name": name, "state": "unknown", "reason": package_states.UNKNOWN, "because": FAILED}
    facts = package_source.facts_for_states(name, out)
    if not facts.get("asked", True) and not facts.get("candidate") and not facts.get("installed"):
        # The source printed something, but not about this name.
        return {"name": name, "state": "unknown", "reason": package_states.UNKNOWN}
    return package_states.classify(name, facts)


def read_states(names, runner):
    """One row per name, in the order asked, duplicates folded."""
    if not callable(runner):
        raise ValueError("a runner is something to call")
    return [read_one(name, runner) for name in _names(names)]


def summary(rows):
    """The five counts, from `package_states`, so both files speak the same way."""
    return package_states.summary(rows)
