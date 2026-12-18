# Fix 55: "Later" doesn't stop an update when "Install updates by itself" is on

Severity: low-medium. Read 00-README.md first for setup, tests and the deliverable. Line numbers here are at `19328fd`
(1.0.11-alpha.3, main on 2026-12-10). Found from issue #316's reporter (Windows, 1.0.11-alpha.2 test build).

## The problem

- With "Install updates by itself" on, the app offered a new version ("A new decompdecomp is ready"). The user
  clicked "Later"; the app closed and installed the update anyway. With the setting off, it didn't.
- The notice: `src/decompnet/app/static/js/pages.js`, `offerUpdate` (:332-...). "Later" (:344-346) only saves the
  version (`updateTarget`, :315) in the page's `localStorage` under `UPDATE_SKIP` (:313), so the page doesn't ask
  again (:328-329). Nothing reaches the server.
- The automatic install: `src/decompnet/app/routes/life.py`, `watch_updates` (:49-63), every `CHECK_EVERY_SECONDS`
  (:22, five minutes) after `FIRST_CHECK_SECONDS` (:21). It calls `updater.apply()` (:59-60) whenever an update is
  available, `auto_update` is on and no helper is working. It never sees the page's skip.
- The setting: `auto_update`, off unless the user turns it on (`app/support.py:312`; saved by
  `app/routes/setup.py:313-314`; the checkbox "Install updates by itself" is `pages.js:271`, saved at :292).
- So "Later" asks a question whose answer is ignored: the user picks "Later" and gets a restart into the new version
  within minutes.

## What a fix should do

Two ways; say in the PR which one and why, and ask in "Not in this PR" if the other might be wanted:

1. "Later" also stops the automatic install of that version: the page tells the server (e.g. `POST /api/update`
   with the skipped version, kept in settings like `auto_update`), and `watch_updates` doesn't apply a skipped
   version. A newer version than the skipped one installs as before.
2. With `auto_update` on, the notice doesn't ask: it says an update is coming (or shows nothing), since the setting
   already answered.

Either way:

- The skip must survive a restart and not depend on one browser's `localStorage` (the window and `decomp serve`'s
  browser are different pages).
- "Update now" and the Settings page's update section (`pages.js:310-...`) keep working as they do.
- Check `app/updates.py` (`status` :275, `apply` :282) for where a skipped version is best kept.

## Tests

- `tests/test_updates.py` and `tests/test_app_server.py` (which already writes `{"auto_update": True}` into
  `settings.json`, :198 and :222) are the places to look first.
- A test that, with `auto_update` on and a version skipped, the background check doesn't call `apply`; and that a
  newer version than the skipped one does. `watch_updates` is a nested function with sleeps: say how it's reached in
  the test (or move its body into a function that can be called once).
- If fix 2: a test that the notice isn't offered with `auto_update` on (or how the page's behaviour is tested
  today, if it is).
