"""The same keyboard promises for every window: Escape closes, Ctrl+S saves.

Keeping this in one place means a new window gets the behaviour by calling
`install` instead of remembering to reimplement it.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QKeySequence, QShortcut


def install(window, save=None, close_key=True):
    """Give a window Escape-to-close and, when given, Ctrl+S to run `save`."""
    original = getattr(window, "keyPressEvent", None)
    if close_key and original is not None and not getattr(window, "_escape_installed", False):
        def keyPressEvent(event):
            if event.key() == Qt.Key.Key_Escape:
                window.close()
                return
            original(event)

        window.keyPressEvent = keyPressEvent
        window._escape_installed = True
    if save is not None and not getattr(window, "_save_installed", False):
        shortcut = QShortcut(QKeySequence.StandardKey.Save, window)
        shortcut.activated.connect(save)
        window._save_shortcut = shortcut
        window._save_installed = True
    return window
