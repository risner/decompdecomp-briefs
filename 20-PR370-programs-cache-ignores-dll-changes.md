# Fix 20: the parsed-programs cache doesn't see a changed DLL

Severity: low. Read 00-README.md first for setup, tests and the deliverable. Line numbers here are at `906f7bc`
(main on 2026-12-02).

## The problem

- `src/decompnet/consoles/pc/scratch.py`: `_programs_of` (:2780-2791) parses the user's copies (the .exe, then the
  game's DLLs from functions.json's "modules") once and keeps them in `_PROGRAMS` (:2777).
- Its key (:2784-2785) is the path and modification time of the .exe and of functions.json only. A DLL's file isn't
  in it, so when a DLL in `orig/` changes and the .exe and functions.json don't, the old parse is used.
- What reads it: `_program_at` (:2794-2796), so `data_bytes` (:2799-2808, the diff's values; called from
  `consoles/pc/__init__.py:431` and `:476`) and `read_data` (:2821-...). In the app (a long-running process), the
  stale DLL stays until the .exe or functions.json changes, or the app restarts.
- The DLLs' paths are known without parsing: `programs` (:895-900) gets them from the project's
  `tools/delink.py` `programs(info)` (`project_template/tools/delink.py:126-132`, each module's `"exe"`).
- `tests/test_pc.py:3726` (from brief 09's PR, in `test_a_dlls_data_functions_and_files_are_its_own`) has to call
  `scratch_pe._PROGRAMS.clear()` after writing to `orig/data/logic.dll`. Without it the test fails: `read_data`
  shows the DLL's old bytes (`90 90 90 90`, not the pointer just written).

## What a fix should do

- Put every program's file in the key: the .exe, functions.json, and each module's file (its path and modification
  time), read from functions.json before the key is made.
- A module whose file is missing: today `programs` raises when it reads it (`data_bytes` catches that and gives no
  values; `read_data` raises). Keep that behaviour; the key must not raise a different error first (stat a missing
  file as "missing" in the key, or let the same error through). See `missing` (:866) and the test's
  `orig/engine.dll` case (`tests/test_pc.py:3739-3740`).
- Keep one entry in the cache (it clears before adding) and keep parsing only when something changed.

## Tests

- In `tests/test_pc.py`, `test_a_dlls_data_functions_and_files_are_its_own`: remove the `_PROGRAMS.clear()` at
  :3726. The test passes only with the fix.
- A test that writes to a DLL in `orig/` (only), and checks `data_bytes` gives the new bytes without clearing the
  cache. `_project_with_dlls` (tests/test_pc.py:3624) makes a project with DLLs.

If brief 09's PR hasn't merged when this is worked on, the test at :3726 isn't there yet: write the second test
only, and say so in the PR so the `clear()` can be removed after both merge.
