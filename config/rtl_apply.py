"""Arabic reads right to left, and the things that are not words do not.

The owner asked for real right-to-left, not a mirrored screenshot: windows,
dialogs, lists and tables follow the language, while a path, a link, a digest or
a version number keeps its own direction inside that text so it stays readable.

This module decides both. It walks a widget tree and sets the direction, and it
says which strings must keep left-to-right order. It changes no text and writes
nothing.
"""
import re

from PyQt6.QtCore import Qt

import language_choice

# Direction is one question with one owner: `language_choice` holds the list of
# right-to-left languages. This set stays for callers that imported it here.
RTL_LANGUAGES = frozenset(
    tag.split("-")[0] for tag, _ in language_choice.WINDOWS
    if language_choice.direction(tag) == language_choice.RTL)
# A string made of these stays left to right even inside an Arabic window.
_LEFT_TO_RIGHT_PREFIXES = ("/", "~", "http://", "https://", "file://", "C:\\", "./", "../")
_VERSION = re.compile(r"^v?\d+(\.\d+)+([-.+][0-9A-Za-z.-]+)?$")
_DIGEST = re.compile(r"^[0-9a-fA-F]{32,128}$")


def direction_for(language):
    """Return the layout direction for a language, asked of its owner."""
    if not isinstance(language, str):
        raise ValueError("the language must be text")
    try:
        right_to_left = language_choice.is_rtl(language)
    except ValueError:
        # A language nobody carries reads left to right, as it always did here.
        right_to_left = False
    return Qt.LayoutDirection.RightToLeft if right_to_left else Qt.LayoutDirection.LeftToRight


def keeps_left_to_right(text):
    """Say whether this string must keep left-to-right order inside Arabic text."""
    if not isinstance(text, str):
        raise ValueError("the text must be a string")
    value = text.strip()
    if not value:
        return False
    if value.startswith(_LEFT_TO_RIGHT_PREFIXES):
        return True
    if _VERSION.match(value) or _DIGEST.match(value):
        return True
    # A string with no letter at all (a number, a size, a percentage) keeps its order.
    return not any(char.isalpha() for char in value)


def apply_direction(root, language):
    """Set the direction on a widget and every child under it; return how many were set."""
    if root is None:
        raise ValueError("a widget is required")
    direction = direction_for(language)
    if hasattr(root, "setLayoutDirection"):
        root.setLayoutDirection(direction)
    count = 1
    for child in root.findChildren(object):
        if hasattr(child, "setLayoutDirection"):
            child.setLayoutDirection(direction)
            count += 1
    return {"direction": "rtl" if direction == Qt.LayoutDirection.RightToLeft else "ltr",
            "widgets": count, "language": language.strip().lower()}


def describe(result):
    """Return one short English sentence describing what was applied."""
    if not isinstance(result, dict) or result.get("direction") not in ("rtl", "ltr"):
        raise ValueError("result must be a returned application")
    if result["direction"] == "rtl":
        return "Right to left applied to {} widget(s).".format(result["widgets"])
    return "Left to right applied to {} widget(s).".format(result["widgets"])
