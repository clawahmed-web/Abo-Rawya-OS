"""The programs page: what the shell shows when the owner opens "البرامج".

Three modules already own the parts of this answer: `package_read` asks the
machine, `programs_view` decides the words, `programs_ui` draws them. This file
is the join the shell calls, and the only place that decides *where* the reading
comes from — a runner that runs the command on this machine, unless a caller
passes one.

Rules:

* The runner is a parameter, so a test never runs a package tool and the page can
  be checked on a machine that has none.
* A command that cannot run at all is not an empty list of programs: the page
  still shows every reviewed program, each one "مش معروف" with its reason. A
  screen that says nothing is worse than a screen that says it does not know.
* Read-only: nothing here refreshes metadata, installs, removes or asks for
  administrator rights.
"""
import subprocess

import package_read
import programs_view

TIMEOUT_SECONDS = 20


def machine_runner(argv, timeout=TIMEOUT_SECONDS):
    """Run one read-only command on this machine and answer (code, out, err)."""
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=timeout,
                              env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    except (OSError, subprocess.SubprocessError) as exc:
        # No package tool, no permission, or too slow: the machine did not answer.
        return 1, "", str(exc)
    return done.returncode, done.stdout or "", done.stderr or ""


def language_in_use():
    """The interface language, from the module that owns the choice."""
    import localization
    return localization.load_language()


def screen_for(names, runner=None, fallback=None, language=None):
    """The programs screen for these names, read fresh from the machine.

    Two readers, because one is not enough on a machine whose package cache is
    broken: the cache answers what the source offers, and dpkg answers what is
    actually installed. A program is only "unknown" when both say nothing.

    The words are the interface's words: the page asks the one module that owns
    the language when the caller did not name one, so a page opened in an Arabic
    window does not answer in English.
    """
    if runner is None:
        runner = machine_runner
    if fallback is None:
        fallback = machine_runner
    if language is None:
        language = language_in_use()
    return programs_view.screen(package_read.read_states(list(names), runner, fallback),
                                language)


def build(names, theme=None, runner=None, language=None):
    """The page widget: the reading, drawn, inside a scrolling page."""
    import app_chrome
    import programs_ui
    from PyQt6.QtWidgets import QScrollArea

    widget = programs_ui.build(screen_for(names, runner=runner, fallback=runner,
                                          language=language))
    if theme is not None:
        widget.setStyleSheet(app_chrome.glass_qss(theme))
    area = QScrollArea()
    area.setObjectName("PageScroll")
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    area.setStyleSheet("#PageScroll,#PageScroll > QWidget > QWidget{background:transparent;}")
    area.setWidget(widget)
    area.page = widget
    return area
