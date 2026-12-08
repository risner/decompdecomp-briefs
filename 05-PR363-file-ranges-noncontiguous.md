# Fix 05: a debug-info source file's range runs from its first function to its last, over other files

Severity: medium. Read 00-README.md first for setup, tests and the deliverable.

## Background

Without debug information, a PC unit is a run of neighbouring functions, so one span per file is exact. With debug
information, `_source_units` puts every function of `game.cpp` in one unit wherever the linker placed it, so a
unit's functions can be far apart, with other files' functions in between.

## Files

- `src/decompnet/consoles/pc/scratch.py`
  - `_source_units` (:1911-1935): units by the game's source files (functions appended in address order).
  - `file_ranges` (:2370-2374): `{source: [(fns[0].addr, fns[-1].addr + fns[-1].size)]}`, one span per file.
  - `reanalyse_program` (:2247-2298): builds `spans` the same first-to-last way (:2270) and puts each new function
    in the first unit whose span contains it (:2273-2277).
- `src/decompnet/consoles/pc/__init__.py:392-396`: `WindowsPC.file_ranges`.
- `src/decompnet/consoles/__init__.py:544`: the base `Console.file_ranges` contract (a list of spans per file).
- Callers:
  - `src/decompnet/app/forkengine.py`: `_file_parts` (:4234-4256, one part per span), `set_compiler_ranges`
    (:4312 on: changes every file whose spans overlap the given ranges, :4320-4321).
  - `src/decompnet/app/filecompilers.py`: `_files` (:64-70, uses `spans[0][0], spans[-1][1]`), `build` (:102-116,
    the compiler map), `_file_of` (:118-119, the first file whose span holds an address).
- Compare other consoles' `file_ranges`: `consoles/nds/scratch.py:161`, `consoles/gc_wii/scratch.py:499`.

## The problem

Repro (`repro/repro_project.py`, case 5: `game.cpp` at 0x401000 and 0x450000, `lib.cpp` at 0x402000 between them):

```
src/auto/game.cpp: [('0x401000', '0x450010')]
src/auto/lib.cpp:  [('0x402000', '0x402010')]
```
- `set_compiler_ranges` over 0x402000-0x402010 changes `game.cpp`'s compiler too;
- `filecompilers._file_of(0x402000)` answers `game.cpp` (it's listed first), and the compiler map shows one block
  for `game.cpp` over all of it;
- a reimport (`reanalyse_program`) can put a new function found at 0x402800 into `game.cpp`, though `lib.cpp`'s code
  is there.

## What the fix should do

- `scratch.file_ranges`: one span per run of neighbouring functions in the unit (a new span where a function doesn't
  follow the previous one, allowing the alignment padding `units()` allows: see `_padding` / `linker_padding`,
  :1863-1885, or simply break on any gap if that's simpler and documented).
- `filecompilers._files` (and anything else using `spans[0][0], spans[-1][1]`): handle several spans per file
  (one entry per span, or check each span), so `_file_of` and the map are right.
- `reanalyse_program`: place a new function in the unit whose actual span holds it (or the unit of the function
  just before it in address order, within the same program), not the first first-to-last span that contains it.
- Leave contiguous units (projects without debug info) behaving exactly as now.

## Tests to add

- `file_ranges` for the case-5 layout returns two spans for `game.cpp` and one for `lib.cpp`.
- `set_compiler_ranges` (or the overlap computation it uses) over `lib.cpp`'s range touches only `lib.cpp`.
- `reanalyse_program`: a new function between `lib.cpp`'s functions lands in `lib.cpp`. Existing reimport tests in
  tests/test_pc.py (`grep -n reanalyse_program tests/*.py`) show how to set one up.

## Related PRs

PR 318 edits `consoles/pc/__init__.py` near `file_ranges` (:300-340 of its diff); PR 196 touches forkengine.py and
filecompilers code. Check both before editing.
