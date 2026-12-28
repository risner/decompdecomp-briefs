# Feature 22: a GameCube, Wii, DS, PC, Xbox or PS4 project opens again from its folder when the database is gone

Severity: medium (the work is safe on disk, but the app can't open it). Read 00-README.md first for setup, tests and the
deliverables. Line numbers here are at `724b4d5` (upstream/main on 2026-12-25). For issue #400; the reporter was told that this would be looked at.
Branch: `feat/open-a-project-from-its-folder`. Not blocked: brief 79's PR, #458, merged on 2026-12-27. It changed the same function and gives such a folder a clear error.

## The problem

Projects are listed only in the database. When it's lost, a ROM project comes back from its save (`saves.restore`), but a project-mode one has no
save: its work is in its own source files and git. Nothing can open that folder. Importing the game again makes a second, empty project beside it (`<game>-2`).

## What is on disk already (from reading the code, not run)

- `.decomp.wtf.json`, written by each console's import: `created`, `platform`, `version`, `compiler`, `game.path`, `game.sha1`, `scope`. For a GameCube or
  Wii disc image `sha1` is null. A public decomp that was cloned has no such file.
- The sources, the git history and the user's game in `orig/`.
- `register_member` (`app/forkroom.py:173`) does nearly this for someone who joins a room: it builds the project's `cfg` from a few facts and calls
  `ForkEngine._register` (`app/forkengine.py`). `create_scratch` (:857) builds the same `cfg` after an import, then calls `check`, which measures the tree.

## What the PR does

1. **`ForkEngine.reopen(root)`**: read the manifest, build the `cfg` that `create_scratch` builds, `_register` the folder where it is, then `check`. Don't copy
   or move the folder, and write nothing in it before the checks below pass.
2. **`saves.restore` calls it** where brief 79's PR says that a project-mode folder can't be opened yet. No new button. The dialog asks for the game too: see what
   to do with it when the copy in `orig/` is still there.
3. Refuse, with a sentence: a manifest that can't be read, an unknown console, a folder that a project here already uses, and a folder without the game in `orig/`
   (say where to put it).
4. **Security:** the folder may come from someone else. `ForkProject.setup` runs the manifest's `setup` commands, and `check` runs the project's build. Treat it
   as the app treats a cloned decomp (`forks/policy.py`), and say in `PR.md` what runs, and when.
5. docs/GUIDE.md, "Saving".

What can't come back: notes, attempts, scores and claims. The dialog or the log says so. Best attempts are in `best/` only when the user pressed Save: leave them for
a later PR, but say it.

## Check first

- `program_sha1` in `cfg` is what stops a second import of the same game. For a disc image the manifest has no hash, so take it as `create_scratch` does.
- `check` on a new database: does every function that matches come back as matched, with its C? That is the whole point. Try the PC demo.
- A public decomp (no manifest, `.decomp-wtf/` only): `clone` takes a local git folder, but makes a copy. Leave it out unless it's a few lines.

## Tests

- Import a demo, match a function, delete the database, open the folder: one project, at the same root, with the function matched. Use the console whose tools CI has
  (PS4 on Linux).
- Without a compiler: each refusal in step 3, and that nothing in the folder changed.

`PR.md` says "Fixes #400" only if a GameCube or Wii `main.dol` project was really reopened.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
