# Desktop direction, dock and settings

Three pieces of the desktop the owner asked for by name: Arabic that really reads
right to left, a dock he arranges himself, and settings that can always be taken
back. Patches 219 to 221 add them, and each is a decision module with no drawing
and no writing of its own.

| Module | Question it answers |
|---|---|
| `usr/lib/abo-rawya/rtl_apply.py` | Which way does this window read, and what stays left to right inside it? |
| `usr/lib/abo-rawya/dock_model.py` | What is on the dock, in what order, and what is open? |
| `usr/lib/abo-rawya/settings_history.py` | Is this value allowed, and can it be taken back? |

## Direction

`apply_direction(widget, language)` sets the layout direction on a widget and
every child under it: Arabic, Hebrew, Farsi and Urdu read right to left, anything
else left to right, and an unknown language falls back to left to right rather
than guessing.

`keeps_left_to_right(text)` says which strings must not be flipped inside an
Arabic window: absolute and home paths, links, digests, version numbers, and any
string with no letter in it at all, such as `1,900,000,000` or `42%`.

The tests need PyQt6 and skip themselves on a runner that does not have it, so the
rest of the suite still runs there.

## The dock

`pin`, `unpin` and `move` arrange the list; `indicators` says, for each pinned
application, whether it is `idle`, `running` or `focused`. The rules are:

- at most 12 applications;
- no duplicates;
- only applications that are installed;
- a position outside the list is clamped to the nearest end.

A refused change returns the list unchanged with its reason, so a click that
cannot happen never leaves the dock half-arranged.

## Settings

`change(settings, history, key, value)` accepts a value only inside its range —
opacity 20 to 100, scale 80 to 150 — keeps the previous value, and refuses a key
this screen does not own instead of raising. The history is bounded at 50 steps,
and `undo` walks back one step at a time, including removing a key that did not
exist before the change. `reset` returns the defaults and records the way back.

`save_steps(directory, filename, payload)` returns the order a save must follow:
write a temporary file in the same folder, flush it, rename it over the target,
then flush the folder. That order is what stops a power loss from leaving half a
settings file behind.

## Tests

- `tests/test_rtl_apply.py`: 22 tests, skipped without PyQt6.
- `tests/test_dock_model.py`: 25 tests.
- `tests/test_settings_history.py`: 24 tests.

## Limits

- The direction helper sets a property on widgets that already exist. A window
  built after it runs has to ask again.
- The dock model is the list, not the drawing: the caller paints the indicators.
- The save steps are a plan. The module does not write the file, and it cannot
  promise the caller follows the order.
