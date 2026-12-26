# Abo Rawya defaults for Plasma

These settings keep the existing Plasma session and launcher. They do not change the login manager, install a different desktop, or edit existing profiles.

- New profiles start with Aurora colors in KDE apps: dark blue windows, purple selection, light text. The profile skeleton contains the actual KDE color values, and the same palette is installed as `AboRawya.colors` so it can be selected again. No login script switches the palette. Apps with their own theme may ignore it.
- New Plasma profiles carry a first-session opt-in marker. `desktop_wallpaper.sh` selects the bundled Aurora image with the Abo Rawya logo; `desktop_panel.sh` gives a single bottom panel a 28-pixel height and auto-hide. The original launcher and widgets stay. Move the pointer to the bottom edge to reveal them. Rawya's floating bar is unchanged.
- `desktop_apply.sh` uses bounded calls to the Plasma session service. Missing service or desktop objects get a short retry. Each setting is read back from Plasma before recording success. Failure logs the reason to stderr and returns nonzero, without blocking login or recording completion. The stock wallpaper/panel can remain; a previously configured desktop can already have received the new wallpaper before a later desktop reports a failure. The panel script does not touch layouts with multiple panels or a panel in another position and attempts to restore prior panel settings if its readback disagrees. A verified operation is not repeated in later logins.

- `desktop_launcher.sh` adds the Abo Rawya logo and name to the existing Kickoff button. It verifies the new icon and label and restores the old values if verification fails. It skips layouts without a single standard Kickoff in a single bottom panel and does not replace the applet, change the app list, alter favorites, or rewire shortcuts.

## First-boot checks

Check a new disposable profile so old preferences cannot mask the defaults. After login, confirm the Aurora logo background, open a KDE file window and check the colors, and check that the stock panel reappears at the bottom edge and can launch an app. Change wallpaper and panel settings, then log out and back in: the new choices must stay. To diagnose missing defaults, check the session logs for the error and the user's state directory (`$XDG_STATE_HOME/abo-rawya`, or `~/.local/state/abo-rawya`) for component completion files. Unit tests exercise scripted success and failure paths, not a running Plasma session or a booted image.
