# Fix 79: "Open a saved project" refuses the project folder, though the save is in its `progress` folder

Severity: low. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `a7b46a0`
(upstream/main on 2026-12-15). Found through issue #400 (2026-12-17), but it doesn't fix #400: see below. Branch:
`fix/restore-from-project-folder`.

This brief also carries two small items found while looking at issue #387 (a screenshot of "Couldn't import your
game" with `TypeError: 'NoneType' object is not subscriptable` and no log): see "Also in this PR" below. They don't
depend on the #400 fix; one diff with all three is fine.

**This doesn't help #400's reporter.** Their project is a GameCube or Wii `main.dol`. Those consoles are project mode
(`mode = PROJECT`, `consoles/gc_wii/__init__.py`), and `ForkEngine.create_scratch` stores their projects as
`"kind": "fork"`. `saves.save` then takes its `not net.is_rom(proj)` branch, which writes only `best/` and a README, so
such a project never has a `decompdecomp.json`, whichever folder is picked. docs/GUIDE.md ("Saving") says the same:
GameCube, Wii and PC projects keep their work in their own git repository. The reporter was told so on 2026-12-20.
Opening such a project again needs a brief of its own. What this PR does for them is a clear message (step 2).

It does help the ROM-mode consoles: N64, PS1, PS2, PS3, PSP and GBA.

## What happens

Since v1.0.7-alpha.3 (#142, `c92f4cf`), a ROM project's `progress` folder is its source of truth. The engine keeps
`progress/decompdecomp.json` (the manifest) and the C files in step with the database as work happens
(`app/progress.py:1-14`), so users don't need to press Save.

To move a project or start over after losing the database (`~/Decomp/.decomp/decomp.db`, `app/cli.py:169`, `:227`),
the user picks **New project → Open a saved project**. `saves.restore` (`app/saves.py:588`) reads
`<picked folder>/decompdecomp.json`, and stops if it isn't there (`saves.py:595-600`):

    C:\Users\name\Decomp\main-dol isn't a decompdecomp save (no decompdecomp.json in it)

Anyone who picks the project folder (`~/Decomp/<game>`) gets that. For a ROM project the save is one level down, in
`~/Decomp/<game>/progress` (`SAVE_FOLDER`, `saves.py:37`; `default_folder`, `saves.py:66`).

Nothing on screen tells the user to pick the `progress` folder:
- The dialog asks for "The save: its folder, or the git address you pushed it to", with the example
  `/home/you/saves/my-game` (`app/static/js/home.js:670-671`).
- The menu item says "your progress, saved on another computer" (`app/static/index.html:30`).
- Only the Save panel (`index.html:464`) and the README that the save writes into the `progress` folder
  (`saves.py:280`, "Continue on another computer") name it.

A user whose work saved itself and who never opened the Save panel will think of `~/Decomp/<game>` as "the project".
The error then doesn't say where the save is.

## Check before fixing

- Reproduce it: on the N64 demo (`tests/test_saves.py`'s `worked` fixture), let the project's default `progress`
  folder be written (`saves.save(net, slug)` with no folder, or a sync), then call `saves.restore` on a new database
  with the project folder (the project's `root`) as the source. Expect the "isn't a decompdecomp save" error.
- Confirm what's said above about project-mode projects: save one, and check that its `progress` folder has no
  `decompdecomp.json`. Find what tells such a project's folder apart on disk (its `.decomp.wtf.json`), for step 2's
  message.
- The same message is raised when the manifest exists but isn't valid JSON (`except (OSError, ValueError)`,
  `saves.py:597-600`), which is misleading. Decide whether to split the two messages in this PR. It's small and in
  the same lines, so it probably belongs here.
- The source path is used again after the manifest is read. The fix has to change all of these, or the project gets
  linked to the project folder instead of its `progress` folder:
  - `source_folder = Path(source).expanduser()` (`saves.py:612`) and the `same_linked_save` comparison against the
    existing project's linked folder (`:621-622`).
  - `if Path(source).expanduser().is_dir(): live = folder.resolve()` (`saves.py:647-648`): the folder that becomes
    the project's `progress_folder`.
  If `progress_folder` were set to `main-dol` itself, the next sync would treat the project folder (its `asm/`,
  build files, the game) as the save. Make sure a test covers that `progress_folder` ends up as `.../progress`.

## What the PR does

1. In `saves.restore`, after `fetch` (`saves.py:596`): if the source is a local folder, has no `decompdecomp.json`,
   and its `progress` subfolder has one, use that subfolder from here on. That means `folder`, and the paths at
   `:612` and `:647-648`. Work out the folder once and use the same variable everywhere, rather than calling
   `Path(source).expanduser()` three times. Log it so the user sees it ("the save is in its progress folder: ...").
   Only local folders: a git address's clone is the save itself, as `fetch` makes it.
2. When neither has a manifest, say where it looked: "no decompdecomp.json in it, or in its progress folder". When a
   manifest is there but can't be read, say that instead of "no decompdecomp.json". When the picked folder is a
   project-mode project (it has a `.decomp.wtf.json`), say that this game's work isn't kept as a save: its matched C is
   in that folder's own source files and git history, and decompdecomp can't open it from there yet.
3. Dialog wording (`home.js:671`): say which folder to pick, for example "The save: the project's `progress` folder
   (or the folder you saved to), or the git address you pushed it to". Keep it short. `tests/gui_restore.js` builds the
   dialog with ids only, so check it doesn't compare this text.

Nothing else changes: what a restore imports, checks and judges, the `same_game` refusal (`saves.py:623-624`), or
restoring from a git address.

## Also in this PR

### a. "That's a bug" points to a log file, not to the report text already on screen (from #387)

- `job_error` (`src/decompnet/app/support.py:74-90`) ends any unexpected error with "That's a bug: please report it
  with the log (the log: ~\Decomp\.decomp\logs\decomp.log)" (`:88-90`, the path from `hostenv.shown_path`,
  `hostenv.py:92-95`).
- The import's error screen already shows what's needed for a report: `Jobs.start` keeps the Python traceback in
  `job["trace"]` (`support.py:148-151`), `importFailed` (`app/static/js/home.js:552-573`) puts it in the
  "What happened" box (`index.html:127`, collapsed), and there's a "Copy for a bug report" button (`errCopy`,
  `index.html:130`, `home.js:570-573`) and "Show the full log" (`errLogLink`, `index.html:131`).
- Problem: the message sends the user to a file instead. On Windows the path starts with `~`, which Explorer doesn't
  take, and `.decomp` looks like a hidden folder. #387's reporter posted only a screenshot of the message, cropped
  above the box and the buttons, and hasn't answered a request for the log in over a week.
- The TypeError itself probably has a cause now: PR #407 (brief 75, merged 2026-12-18, in 1.0.11-alpha.4) fixed an
  import of a 64-bit PC game that stopped with this same message. It isn't proven, as #387 doesn't name the game. The
  reporter was asked on 2026-12-20 to try again. This item is about the wording, so it's needed either way.
- Check first: where else `job["error"]` is shown (grep the GUI's js for `.error`, and the TUI/CLI if they read jobs).
  The buttons exist only on the import's error screen, so the wording must still make sense elsewhere.
- Fix: in the GUI's import error, tell the user to press "Copy for a bug report" (or open "What happened") and paste
  it into the issue; keep the log path as the fallback, written so it can be pasted on Windows (the full path, or
  `%USERPROFILE%\...`, rather than `~`). Either change `job_error`'s text, or leave it and add the hint in
  `importFailed`; say which and why. The `TimeoutExpired` branch (`support.py:76-79`, "please report it, with the
  log") gets the same treatment.
- Test: `tests/test_app_server.py` already builds `Jobs` (`:972`, `:1003`, `:1026`); assert the new wording for a
  `TypeError` job. If `home.js` changes, check `tests/gui_*.js` don't compare the old text.

### b. `Jobs.start` defines `progress` twice; the second drops the cancel check

- `Jobs.start` (`support.py:122-132`): the first `progress` (`:122-124`) calls `check_cancel()` and is set as
  `log.progress` (`:126`); a second `progress` (`:129-130`) without it is set right after (`:132`) and replaces it.
  The cancel check came with #318 (`7ce2de7`); the second definition looks left over.
- Effect: a cancelled job stops only at its next `log()` line or explicit `log.check_cancel()`, not at a progress
  report. Jobs that report progress: `app/compiler_cleanup.py:117`, `app/compiler_default_test.py:40`,
  `app/compiler_nonmatch_test.py:29`, `:72`, `app/engine/compilers.py:217`.
- Check first: that none of those calls `progress` where raising would be wrong (inside a `finally`, after the work
  is done, or while holding something that must be released). If one does, say so and stop to ask.
- Fix: remove the second definition (`:129-132`).
- Test: in `tests/test_app_server.py`, a job whose function calls `log.progress({...})` after the job is cancelled
  ends `cancelled`, not `done`. It fails without the fix.
- Not here: the cancel message is "opening the saved project was cancelled" (`:120`, `:144`) for every job kind,
  which reads oddly for a compiler test. Mention it in PR.md's "Not in this PR" unless it's a one-line change.

## Tests

In `tests/test_saves.py`, beside `test_a_save_restores_only_onto_the_same_game` (`:193`), which already checks the
"isn't a decompdecomp save" error:

- `test_a_save_opens_from_its_project_folder`: save to the project's default `progress` folder, restore on a new
  database (as `:202-203` does, `RomNetwork(tmp_path / "x" / "d.db", tmp_path / "x")`) with the project folder as the
  source. Assert that the matches come back, and that the new project's `progress_folder` is the `progress` folder,
  not the project folder. Without the fix, this fails with "isn't a decompdecomp save".
- Extend `:204-207` (or add a test) so a folder with neither manifest gets the new message, and a manifest that isn't
  JSON gets its own message.
- A folder with a `.decomp.wtf.json` and no manifest gets the project-mode message.
- The tests for items a and b above, in `tests/test_app_server.py`.

Then ruff, the restore tests (`tests/test_saves.py`, `tests/test_progress.py -k restor`,
`tests/test_restore_cancel.py`, `tests/test_app_server.py`, and `node tests/gui_restore.js` if `home.js` changed),
and the full suite, as
00-README.md says.

## Not in this PR

- The second project folder (`main-dol-2`) that a restore makes when the old folder is still there
  (`importing.py:121-126`). Restoring into the existing folder, or offering to restore the projects found in
  `~/Decomp/*/progress` when the database is new or empty, is a bigger change. A later brief can take it if #400
  or others ask for it. The game is already copied into the project folder at import (`importing.py:131`), so such a
  restore wouldn't have to ask for it.
- Opening a project-mode project again from its folder (#400). It needs its own brief.
- Why the reporter's app wouldn't start ("unable to access the directory"), which made them delete the database. We
  need their `.decomp\logs\decomp.log`. Leave it to #400 or a new issue.
- A project from before v1.0.7-alpha.3 that was never saved has no manifest anywhere. Its work was only in the
  database.

## Commit and PR

- Branch `fix/restore-from-project-folder` from `upstream/main` (`a7b46a0` or later).
- Suggested title: `Open a saved project finds the save in a project's progress folder`.
- `COMMIT.txt`'s body: since #142 the save is written into `progress` by itself, so users pick the project folder,
  and the error didn't say where the save was.
  Then a short paragraph each for items a and b.
- `PR.md`: "Part of #400", never "Fixes": the reporter's project still can't be opened.
  Items a and b go under "What changed" as their own bullets; name #387 for item a ("Helps with #387", not "Fixes").
- No `Co-authored-by:` line.
