# Arabic interface for the Rawya shell (Patch 186)

Scope: the project's own Qt windows — the Top Bubble and the Design/Controls window.
This patch does not localize third-party applications, the KDE desktop, or the
installer, and it makes no claim about full desktop RTL behaviour.

## What the patch adds

- `localization.py`: one table of English and Egyptian Arabic words, `translate()`,
  `label()`, `is_rtl()`, `clock_text()`, `load_language()` and `save_language()`.
  An unknown key comes back unchanged, and an unsupported language code falls back to
  English instead of failing.
- `interface_language` preference (`en` default, `ar` accepted). The validator rejects
  anything else, and a corrupt value in the file loads as English.
- Top Bubble: every button label, the opacity label, the "More/Less" toggle, the close
  accessibility name and the clock (Arabic weekday names) follow the chosen language,
  and the layout direction flips to right-to-left. A language button in the expanded
  row switches between العربية and English and persists the choice.
- Controls window: a Language row that applies the direction live, translated title,
  intro and tooltips, and the saved choice survives a restart.

## What is verified

- `tests/test_localization.py`: 13 tests — the string table is complete in both
  languages, unknown keys and unsupported codes behave predictably, the preference
  round-trips, a rejected language changes nothing, a corrupt stored value falls back
  to English, and offscreen Qt tests build the real Bubble and Controls window, assert
  the Arabic labels and `RightToLeft` direction, and switch back to English.
- Two offscreen screenshots of the real Bubble in both languages, inspected visually.

## What is not verified

- Real KDE/Plasma rendering, the login screen, fonts at 100% scaling on the live ISO,
  and physical keyboard switching. Those need a built ISO in a disposable VM.
- Translation of dialog windows that already had their own bilingual labels
  (installation modes, defensive lab). They keep their existing per-dialog language
  control.
