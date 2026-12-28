"""Developer Studio: the tools that are really here, and a guard on running anything.

The owner asked for a local place to write and build code, with the installed tools
told apart from the ones that only could be installed, and with no untrusted code
starting by itself. This module is the list and the guard.

It says which of the studio's tools are on this machine and which are only
available, and it refuses a build or a test unless the tool is installed, the
project is marked as trusted, and the owner asked for that run. Opening a project
never runs anything: there is no path through this module that starts code on open.
"""
TOOLS = (
    {"name": "text editor", "kind": "editor", "optional": False},
    {"name": "python3", "kind": "build", "optional": False},
    {"name": "git", "kind": "build", "optional": False},
    {"name": "unittest runner", "kind": "test", "optional": False},
    {"name": "code editor (IDE)", "kind": "ide", "optional": True},
    {"name": "container runtime", "kind": "build", "optional": True},
)
ACTIONS = ("build", "test")
TRUSTED = ("trusted",)
UNTRUSTED = ("unknown", "untrusted", "downloaded")
OK = "ok"
REFUSED = "refused"
STATES = (OK, REFUSED)


def _names(value):
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)):
        raise ValueError("the installed tools are a list of names")
    kept = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ValueError("a tool name is written as text")
        kept.append(item.strip())
    return tuple(kept)


def _checked(inventory_list):
    if not isinstance(inventory_list, (list, tuple)):
        raise ValueError("the inventory is a list")
    kept = []
    for item in inventory_list:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise ValueError("each tool is a mapping with a name")
        if not isinstance(item.get("installed"), bool):
            raise ValueError("each tool is either installed or not")
        kept.append(item)
    return kept


def inventory(installed=None):
    """Every tool the studio knows, with whether it is here and whether it is optional."""
    here = _names(installed)
    return [{"name": tool["name"], "kind": tool["kind"], "optional": tool["optional"],
             "installed": tool["name"] in here}
            for tool in TOOLS]


def available(inventory_list):
    """The tools that are installed and ready to use."""
    return [item["name"] for item in _checked(inventory_list) if item["installed"]]


def offered(inventory_list):
    """The optional tools that could be installed but are not here."""
    return [item["name"] for item in _checked(inventory_list)
            if item["optional"] and not item["installed"]]


def missing(inventory_list):
    """The tools the studio cannot work without and this machine does not have."""
    return [item["name"] for item in _checked(inventory_list)
            if not item["optional"] and not item["installed"]]


def _action(value):
    if not isinstance(value, str) or value.strip() not in ACTIONS:
        raise ValueError("the studio builds and tests, nothing else")
    return value.strip()


def plan_run(inventory_list, tool, action, trust, asked):
    """Whether this build or test may start, and why not when it may not."""
    wanted = _action(action)
    if not isinstance(tool, str) or not tool.strip():
        raise ValueError("a run needs the tool it uses")
    name = tool.strip()
    if not isinstance(trust, str) or trust.strip() not in TRUSTED + UNTRUSTED:
        raise ValueError("a project is trusted, or it is not")
    if not isinstance(asked, bool):
        raise ValueError("a run is asked for, or it is not")
    if name in missing(inventory_list):
        return {"state": REFUSED, "action": wanted, "tool": name,
                "reason": "{} is not installed".format(name)}
    if name in offered(inventory_list):
        return {"state": REFUSED, "action": wanted, "tool": name,
                "reason": "{} is only available, not installed".format(name)}
    if name not in available(inventory_list):
        return {"state": REFUSED, "action": wanted, "tool": name,
                "reason": "the studio has no tool called {}".format(name)}
    if trust.strip() not in TRUSTED:
        return {"state": REFUSED, "action": wanted, "tool": name,
                "reason": "this project is not marked as trusted"}
    if not asked:
        return {"state": REFUSED, "action": wanted, "tool": name,
                "reason": "nothing runs until you ask for it"}
    return {"state": OK, "action": wanted, "tool": name,
            "reason": "{} with {}".format(wanted, name)}


def on_open(project_trust):
    """What happens when a project is opened. Nothing runs, whatever it is marked."""
    if not isinstance(project_trust, str):
        raise ValueError("a project is trusted, or it is not")
    return {"state": OK, "action": "open", "ran": False,
            "reason": "the project is open; nothing was run"}


def describe(result):
    """One short English sentence describing a run."""
    if not isinstance(result, dict) or result.get("state") not in STATES:
        raise ValueError("result must be a returned plan")
    if result["state"] == OK:
        return "Done: {}.".format(result["reason"])
    return "Nothing changed: {}.".format(result["reason"])
