"""The one door to the installer window: it opens the window, and that is all.

Everything about writing a disk already exists and is tested: `install_flow` says
which question is open, `install_window` draws it, `disk_write_guard` answers
whether a write may happen, and `install_write` holds the commands. What was
missing was a way to start the window at all on a machine that is not set up yet.

Three rules hold:

* Opening the installer runs no command. Not a probe, not a `lsblk`, nothing that
  writes: this module reads the disk inventory and hands the window a flow. The
  write happens only if the owner confirms it in the window.
* Nothing is preselected. The window opens on the disk question with no device
  chosen, because "the biggest disk" is not a choice the owner made.
* The runner is not created here. `main()` passes the window an `on_write` that
  runs the plan with the runner it was given, so a caller that has no business
  writing to a disk cannot get one by opening the installer.
"""
import install_flow

DEFAULT_LANGUAGE = "ar"


def request_from(disk=None, action=None, words=None, system_disk=False, other_system=False):
    """The request the guard will be asked about, with only what the owner gave."""
    asked = {"action": action, "device": disk, "chosen_device": disk,
             "system_disk": system_disk, "other_system": other_system}
    if words is not None:
        asked["words"] = words
    return asked


def flow_for(inventory, request=None, profile_document=None, preflight_state=None,
             storage_summary=None, driver_summary=None, language=DEFAULT_LANGUAGE):
    """The flow the window draws: no request means the disk question, unanswered."""
    return install_flow.build(inventory=list(inventory or []), request=dict(request or {}),
                              profile_document=dict(profile_document or {}),
                              preflight_state=dict(preflight_state or {}),
                              storage_summary=dict(storage_summary or {}),
                              driver_summary=dict(driver_summary or {}),
                              language=language)


def build_window(inventory, runner=None, request=None, language=DEFAULT_LANGUAGE, **parts):
    """The installer window, with the write routed through the runner it was given."""
    # Imported here, not at the top: `install_window` needs PyQt6, and a machine
    # checking the launcher (or a CI run without a display) must be able to read
    # this module without one.
    import install_window
    import install_write

    made = flow_for(inventory, request=request, language=language, **parts)
    on_write = None
    if runner is not None:
        on_write = lambda planned: install_write.execute(planned, runner)
    return install_window.build(made, inventory=inventory, language=language, on_write=on_write)


def main(argv=None, inventory=(), runner=None, request=None, language=DEFAULT_LANGUAGE,
         show=None, **parts):
    """Open the installer window. It returns when the owner closes it.

    `show(window)` is the one place a caller can change how the window appears, and
    a test passes one that only records. Nothing here runs a command: `runner` is
    used only if the owner confirms a write inside the window.
    """
    window = build_window(inventory, runner=runner, request=request, language=language, **parts)
    if show is not None:
        show(window)
        return window
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(argv or [])
    window.show()
    app.exec()
    return window
