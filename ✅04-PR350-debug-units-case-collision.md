# Fix 04: debug-info source names that differ only in case collide on macOS and Windows

Severity: medium. Read 00-README.md first for setup, tests and the deliverable.

## Background

When a game ships debug information (a .pdb, the linker's .map, or COFF symbols), the import names source files
after the game's own (`src/auto/game.cpp` for `game.cpp`) instead of `text_<address>`. The unit name (a key of
functions.json's "units") becomes `src/auto/<unit>.cpp`, `build/<v>/target/<unit>.obj` and
`build/<v>/src/auto/<unit>.obj`.

## Files

- `src/decompnet/consoles/pc/scratch.py`
  - `_source_units` (:1911-1935): makes each source's key from its stem (:1928) and avoids duplicates with
    `while key in keys.values() or re.fullmatch(r"text_[0-9A-F]{8,16}", key)` (:1930), a case-sensitive check.
  - `units` (:1888-1908) calls it when debug sources are known; `create()` writes `src/auto/{u}.cpp` (:3040-3049).
  - `reanalyse_program` (:2278-2288) adds units via `units()` too.
- `src/decompnet/consoles/pc/debuginfo.py`: where source names come from: `_source_of` (:111-116, PDB modules),
  `from_map` (:406-430, `obj.split(":")[-1]`, e.g. `LIBCMT:crt0.obj` -> `crt0.obj`), `from_coff` (:433-474).
- `src/decompnet/consoles/pc/project_template/tools/configure.py` (build paths), `delink.py:149-154` (target
  objects), `rebuild.py:279-283`.

## The problem

Two different source files whose stems differ only in case get two keys: the game's `Util.cpp` and the CRT's
`util.c`, or `Main.cpp` and a library's `main.c`. Repro (`repro/repro_project.py`, case 4):

```
units: ['Util', 'util']
```
On a case-insensitive file system (macOS's default, Windows) both write `src/auto/Util.cpp` and
`build/<v>/target/Util.obj`: one overwrites the other's C and object, and two ninja edges claim the same file.

A related Windows-only problem: a stem that is a reserved device name (`con`, `prn`, `aux`, `nul`, `com1`-`com9`,
`lpt1`-`lpt9`, any case) can't be a file name on Windows, so a game with `con.cpp` can't build there.

## What the fix should do

- In `_source_units`, compare keys casefolded: a key is taken if `key.casefold()` matches any used key's casefold,
  so the second becomes `util_2` (follow the existing `_{n}` numbering).
- Treat Windows reserved device names as taken too (e.g. `con` -> `con_2`), casefolded.
- Keep existing projects as they are: this only affects how new units are named (import and reimport). Don't rename
  units of existing projects.

## Tests to add

- `_source_units` with `Util.cpp` and `util.c` at two addresses: two keys that differ beyond case (`Util`,
  `util_2`). `repro/repro_project.py` case 4 shows the call.
- A source named `CON.cpp`: its key isn't a reserved name.
- Existing debug-info tests (`tests/test_pc_debug.py`, and `grep -n _source_units tests/*.py`) still pass.

## Related PRs

PR 237 edits the same `while` line (it widened the `text_` pattern to 8-16 digits, already on main). Check it and
PR 196 before editing.
