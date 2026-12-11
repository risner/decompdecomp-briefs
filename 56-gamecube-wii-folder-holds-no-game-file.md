# Fix 56: a GameCube or Wii game's folder "holds no game file", with a message only about Windows games

Severity: low. Read 00-README.md first for setup, tests and the deliverable. Line numbers here are at `19328fd`
(1.0.11-alpha.3, main on 2026-12-10). Found from issue #316's log (Windows, a GameCube game).

## The problem

- A big disc image is too big to copy through the window, so the import asks for its path instead
  (`src/decompnet/app/static/js/home.js`, `tooBigToCopy` :388-393, `askPath` :608-...). The path field is "Path to
  the game file, or a Windows game's folder" (:612).
- The user gave folders: first an extracted disc's `sys` folder (holding `main.dol`), then the folder holding the
  disc image. Both times:

  ```
  <folder> holds no game file decompdecomp starts from a folder (a Windows game's .exe): pick the game's file itself
  ```

- `src/decompnet/app/engine/importing.py:67-69`: a folder goes to `consoles.game_in`.
- `src/decompnet/consoles/__init__.py`: `game_in` (:727-...) asks each console's `program_in` (default :199-202:
  None). Only the PC console has one (`consoles/pc/__init__.py:146-150`); the Xbox says on purpose that its games are
  never folders (`consoles/xbox/__init__.py:77-78`). GameCube and Wii (`consoles/gc_wii/__init__.py`, :35 and :188)
  keep the default.
- So a GameCube user gets a message about Windows games, and isn't told what to pick for theirs. `games_in_folders`
  (:651) is how the page knows which consoles take folders.

## What a fix should do

Two ways; say in the PR which one and why, and ask in "Not in this PR" if the other might be wanted:

1. GameCube and Wii take a folder too: `program_in` returns the disc image in it, or `sys/main.dol` of an extracted
   disc (dtk-template's `orig/<id>/sys/main.dol` layout), or a `main.dol` at the top. More than one candidate: say
   which it takes and why (the import logs "the game's program in that folder", `importing.py:69`). Check that an
   extracted disc's `main.dol` imports the same as the `main.dol` picked on its own.
2. Only the message: `game_in`'s error says what to pick for each console that doesn't take folders (the disc image
   or `main.dol` for GameCube and Wii), from the consoles' own facts rather than a list typed into the message.

Either way, the path field's label (`home.js:612`) and `askPath`'s text should match what's accepted.

## Tests

- `tests/test_pc.py` has the folder import tests (`test_a_folder_imports_its_biggest_program_decompdecomp_can_start`
  :4691, `test_importing_a_folder_starts_from_its_program` :4704): follow them for GameCube and Wii, in the GameCube
  tests' own file.
- Fix 1: a folder with `sys/main.dol` (a tiny made-up DOL, no game data) finds it; a folder with nothing GameCube
  still gets the message.
- Fix 2: the message for a folder names what GameCube and Wii take.
