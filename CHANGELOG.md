# Changelog

Releases before 0.4.0 are described by their commits.

## 0.4.1 — 2026-12-22

- **Pictures** in Kiwi Apps, on the app's page.

## 0.4.0 — 2026-12-22

**A layout that may be the wrong one is no longer applied without asking.**

- **Screens that look alike.** With two screens of the same model, a profile
  could put the left one on the right: when the serial number or the port had
  changed, the first of them was taken. Screens that match exactly are now
  assigned first. What is left over is a guess, and is said to be one.
- **GNOME asks when it is a guess,** when a saved resolution is gone, and the
  first time a screen runs at a mode it never ran at before. If you do not
  answer, for example because the screen is black, the old layout is back
  after 20 seconds. `--temporary` applies it quietly all the same. In the
  panel, a dialog says before the switch which screen would be which.
- **At login nothing is guessed.** If it is not certain which screen is which,
  the last layout is not restored. Screens that turn up late are waited for,
  up to 10 seconds (`restore --wait`).
- A layout that GNOME asks about is not what the next login restores, unless
  you kept it: then GNOME remembers it itself.
- Profiles and settings are written whole or not at all. A full disk left an
  empty profile.
- Releases are signed. kiwi checks every later release against the same key.
