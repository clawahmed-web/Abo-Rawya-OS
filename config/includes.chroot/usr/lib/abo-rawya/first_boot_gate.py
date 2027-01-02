"""What a start shows: the setup questions the first time, the hub after that.

`first_boot` owns the questions, `first_boot_state` owns the record, `first_boot_ui`
owns the drawing. This module owns the one decision a start has to make - ask, or
open the hub - so the answer is written down once instead of living in the launcher.
"""
import first_boot_state


def needs_setup(path=None):
    """Whether this machine still owes a first start."""
    return not first_boot_state.complete(path)


def start(path=None):
    """The setup to ask, already holding whatever this machine answered before."""
    return first_boot_state.load_setup(path)


def finish(setup, path=None):
    """Remember the answers, and say whether the machine is set up now.

    A start that stops half way keeps what it got: the record says which questions
    are still owed, and the next start asks only those.
    """
    record = first_boot_state.save(setup, path)
    return {"complete": bool(record["complete"]),
            "missing": list(record.get("missing") or []),
            "record": record}


def window_for(setup, theme=None, language=None, on_finish=None, ui=None):
    """The widget a start shows: the questions in a readable column."""
    if ui is None:
        import first_boot_ui as ui
    return ui.build(setup, theme=theme, language=language, on_finish=on_finish,
                    center=True)
