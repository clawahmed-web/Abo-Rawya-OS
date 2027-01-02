"""The name in a title bar, in one place, so no window shows a file name.

Every window on this desktop is opened by a script run as
`python3 /usr/lib/abo-rawya/<file>.py`. A window that never sets its own title
takes Qt's default, and the owner ends up reading `first_boot_launch.py` in the
title bar of his own operating system. That is not a wording choice, it is the
build leaking: the title bar is the one place a program states what it is.

Two rules hold:

* The product name is the name the image registers in
  `usr/share/abo-rawya/os-release`, not a second copy typed somewhere else.
* A page is named after the page. `first_start`, `install` and `update` are the
  windows a person meets before he has a desktop, and each says which one it is
  after the product name.

`identify(app)` covers the window nobody remembered: Qt falls back to the
application display name for a window with no title of its own, so the fallback
is the product name instead of the script's file name.
"""
import localization

PRODUCT = "app_name"
FIRST_START = "window_first_start"
INSTALL = "window_install"
UPDATE = "window_update"

SEPARATOR = " — "


def name(language=None):
    """The product name in the interface language."""
    return localization.translate(PRODUCT, language)


def title(page=None, language=None):
    """`Abo Rawya OS — First start`, or the product name alone for a page-less window."""
    product = name(language)
    if page is None:
        return product
    return product + SEPARATOR + localization.translate(page, language)


def apply(widget, page=None, language=None):
    """Put the title on the window and hand it back, so a caller can chain the call."""
    widget.setWindowTitle(title(page, language))
    return widget


def identify(app, language=None):
    """Name the application itself: the fallback Qt uses for an untitled window."""
    app.setApplicationName("abo-rawya")
    app.setApplicationDisplayName(name(language))
    return app
