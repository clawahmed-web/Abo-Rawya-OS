"""The login-time start: the update first, then the setup questions, once.

The image starts the Abo Rawya desktop and deliberately closes KDE's own welcome
experience, so on a machine that has never been set up nothing would ask these
questions at all - the owner would land on a desktop that never introduced itself.
This is the piece that runs at login: it settles an update that never finished, it
asks the setup questions while the record says the machine still owes them, and it
opens no window at all after that.

Four rules hold:

* The update check comes first. An update that may not have finished is a bigger
  question than any setup question, and the answer changes what the rest means.
* An update that needs the owner stops the setup questions until he answers. The
  window names what he can do and does nothing on its own.
* Nothing opens when the record says the setup is complete and no update is waiting.
  A login is not a place for a window nobody asked for.
* The questions are the ones `first_boot_gate` hands over; nothing is asked here, and
  the answers are recorded through the gate, so a start that stops half way keeps
  what it got and the next start asks only the questions still owed.
"""
import first_boot_gate
import update_at_start

ASK = "الأسئلة هتتسأل: الجهاز ده لسه ماتظبطش."
QUIET = "الجهاز متظبط، ومفيش نافذة هتفتح."
DECISION = "التحديث اللي كان شغال محتاج قرارك قبل أي سؤال تاني."


def plan(path=None, config_home=None, running=None, actual_snapshot=None, environ=None):
    """What a login should do: ask the owner about an update, ask the setup, or nothing.

    `decision` is the update that needs the owner; while it is true nothing else is
    asked, because a setup answer on top of an unfinished update is an answer to the
    wrong question.
    """
    update = update_at_start.check(running=running, config_home=config_home,
                                   actual_snapshot=actual_snapshot, environ=environ)
    if update["action"] == update_at_start.ASK:
        return {"ask": False, "decision": True, "update": update, "line": DECISION}
    needed = first_boot_gate.needs_setup(path)
    return {"ask": needed, "decision": False, "update": update,
            "line": ASK if needed else QUIET}


def _application(argv=None):
    import sys

    from PyQt6.QtWidgets import QApplication

    return QApplication.instance() or QApplication(argv if argv is not None else sys.argv)


def _language():
    import localization

    try:
        return localization.load_language()
    except Exception:
        return None


def _show_update(update, config_home=None):
    """The window for an update that needs the owner, and the answer he gives there."""
    import themes
    import update_decision
    import update_decision_window

    app = _application(None)

    def chosen_continue():
        # The answer is written where the next login reads it, tied to this marker.
        update_decision.record(update_decision.CONTINUE, update.get("marker"), config_home)

    window = update_decision_window.build(update, theme=themes.AURORA, language=_language(),
                                          on_continue=chosen_continue)
    window.show()
    return app.exec()


def _show_setup(argv, path):
    """The setup questions, while the record says they are still owed."""
    import first_boot_window
    import themes

    app = _application(argv)
    setup = first_boot_gate.start(path)
    shown = {}

    def finished():
        result = first_boot_gate.finish(setup, path)
        if result["complete"] and "window" in shown:
            shown["window"].close()
        return None

    window = first_boot_window.build(setup, theme=themes.AURORA, language=_language(),
                                     on_finish=finished)
    shown["window"] = window
    window.resize(1100, 760)
    window.show()
    return app.exec()


def main(argv=None, path=None, config_home=None, running=None, actual_snapshot=None,
         environ=None, show_update=None, show_setup=None):
    """Settle the update, run the setup when it is owed, and return 0 when nothing is."""
    app = _application(argv)
    import qt_texts
    import window_title

    qt_texts.install(app)  # the standard buttons speak the interface language too
    # The application names itself before any window opens: a window that never set
    # a title takes this name, not the name of the file that started it.
    window_title.identify(app, _language())
    decision = plan(path, config_home=config_home, running=running,
                    actual_snapshot=actual_snapshot, environ=environ)
    if decision["decision"]:
        (show_update or _show_update)(decision["update"], config_home)
        return 0
    if not decision["ask"]:
        return 0
    return (show_setup or _show_setup)(argv, path)


if __name__ == "__main__":
    raise SystemExit(main())
