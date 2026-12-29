# Fix 02: a PC project's functions.json is read while it's half-written

Severity: low-medium (rare, and the next sync puts it right; but library code is given to agents meanwhile, and a test fails now and then). Read
00-README.md first for setup, tests and the deliverables. Line numbers here are at `4b59de4` (upstream/main on 2026-12-28). Branch:
`fix/pc-functions-json-written-whole`.

Found on 2026-12-28 while testing brief 36, which has nothing to do with it. No issue, PR or other brief was found for it.

## The problem

A PC or Xbox project keeps its functions in `config/<version>/functions.json`. The app rewrites it with `Path.write_text`, which empties the
file first and then fills it. Another thread that reads it in between finds nothing, or half of it.

The readers don't notice. `_functions_json` (`src/decompnet/consoles/pc/__init__.py:621`) returns `{}` for a file it can't parse, which is also its
answer for a project with no functions. So does `_set_aside` (`src/decompnet/app/forkengine.py:380`), which reads functions.json for the addresses in
`set_aside.json`.

The locks don't prevent it. `rename_symbol` writes while it holds the tree and the build lock, but `sync` (`forkengine.py`) lets go of the tree's lock
after the report, and reads `_set_aside`, `real_names` (:1438) and `generated_functions` (:1439) without one.

## What users get

Tried on a made-up project of five library functions, with functions.json emptied during one read of a sync:

| The read that finds it empty | Result, until the next sync |
|---|---|
| `_set_aside` | all five library functions go from set aside to **open**, so agents can take them |
| `real_names` | the functions' real names are gone from the database's rows |
| `generated_functions` | nothing for functions already set aside (`_KEPT_KEYS` keeps the reason); a new one would be open |

A draft (`_entries`, :634) finds no function and gives none. Nothing was lost for good in these tries: functions.json itself is whole again at once.

## How to see it

```text
| .venv/bin/python -I ~/tmp/decomp-PC/fix-briefs/repro/functions_json_race.py
```

It renames functions with the app's own code while two threads read. On `4b59de4`, on a Mac, 88 of 3,586 of a sync's reads found no
functions, and 553 of 120,731 of a draft's. Renames there are 50 ms apart, far more often than in use, so this shows that it happens, not how often.

The same race fails a test: `tests/test_pc.py::test_a_reimport_names_and_sets_aside_library_code_and_the_game_still_rebuilds`, 3 times in 120 on a busy
Mac at `d3ad492` (`JSONDecodeError` in the thread `index-p`). There the reader is the test's own stand-in for `ForkProject.units`, which reads functions.json;
the app's reads objdiff.json, and tries again when that's half-written (`_config_entry`, `src/decompnet/forks/project.py`).

## What a fix should do

Write the file whole. `write_whole` (`src/decompnet/forks/project.py:147`) already does: it moves a finished file over the old one, and tries again on
Windows, which refuses the move while a reader has the file open. GameCube's `set_aside.json` uses it (`consoles/gc_wii/scratch.py:643`).

- `consoles/pc/scratch.py`: the eight writes of functions.json to a project that exists (:2055, :2225, :2250, :2276, :2462, :2526, :2632, :2777) and the
  two of `set_aside.json` (:2543, :2564).
- `consoles/pc/__init__.py:599`, `rename_symbol`.
- `app/forkengine.py`: a rename or split that's undone puts the old files back with `write_text` (:2500 for a rename; look at the other `saved` loops). functions.json
  is one of them.

The first two were tried in a scratch copy: 11 lines changed, ruff passes, and the script above found none in 107,176 reads. The third wasn't.

Not needed: a lock around the readers (they'd wait for a whole rename, which builds the game), or a retry in each reader.

## To check

- `create` (:3759) writes functions.json too, before the project is registered. Nothing should read it by then: leave it if that's so.
- The other files these functions write, `file_compilers.json` and `file_flags.json`: who writes them, and whether a reader takes a half-written one for an empty one.
- The other consoles' files of the same kind (DS, PS4, GameCube). Report what you find; fix here only what's the same one-line change.
- Windows: the user runs it. Give the commands: the script above, and `tests/test_pc.py`.

## Tests

- One that fails without the fix and doesn't depend on timing: during `rename_symbol`, a reader never finds functions.json empty or half-written (for example, look at
  the file from a stand-in for `os.replace`, or check that `write_whole` is what wrote it).
- The flaky test above, 120 runs on a busy computer: none may fail. Put the count in `PR.md`.
- `tests/test_pc.py`, then the whole suite.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
