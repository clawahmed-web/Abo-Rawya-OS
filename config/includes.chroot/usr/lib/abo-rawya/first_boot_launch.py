"""The login-time start: ask the setup questions once, and never again.

The image starts the Abo Rawya desktop and deliberately closes KDE's own welcome
experience, so on a machine that has never been set up nothing would ask these
questions at all - the owner would land on a desktop that never introduced itself.
This is the piece that runs at login: it asks when the record says the machine still
owes a first start, and it opens no window at all after that.

Three rules hold:

* Nothing opens when the record says the setup is complete. A login is not a place
  for a window nobody asked for.
* The questions are the ones `first_boot_gate` hands over; nothing is asked here.
* The answers are recorded through the gate, so a start that stops half way keeps
  what it got and the next start asks only the questions still owed.
"""
import first_boot_gate

ASK = "الأسئلة هتتسأل: الجهاز ده لسه ماتظبطش."
QUIET = "الجهاز متظبط، ومفيش نافذة هتفتح."


def plan(path=None):
    """What a login should do: ask, or stay out of the way."""
    needed = first_boot_gate.needs_setup(path)
    return {"ask": needed, "line": ASK if needed else QUIET}


def main(argv=None, path=None):
    """Run the setup when it is owed, and return 0 either way."""
    decision = plan(path)
    if not decision["ask"]:
        return 0
    import sys

    from PyQt6.QtWidgets import QApplication

    import first_boot_window
    import localization
    import themes

    app = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    setup = first_boot_gate.start(path)
    shown = {}

    def finished():
        result = first_boot_gate.finish(setup, path)
        if result["complete"] and "window" in shown:
            shown["window"].close()
        return None

    try:
        language = localization.load_language()
    except Exception:
        language = None
    window = first_boot_window.build(setup, theme=themes.AURORA, language=language,
                                     on_finish=finished)
    shown["window"] = window
    window.resize(1100, 760)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
