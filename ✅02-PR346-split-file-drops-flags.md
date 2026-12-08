# Fix 02: split_file copies the file's compiler but not its flags (/Oy-)

Severity: high. Read 00-README.md first for setup, tests and the deliverable.

## Background

Each PC source file can have its own Visual C++ (`config/<version>/file_compilers.json`) and its own extra flags
(`config/<version>/file_flags.json`, mostly `/Oy-` for files whose functions keep an ebp frame, set at import by
`set_frame_flags` and by `search_flags`). `tools/configure.py` reads both when it writes build.ninja. Agents can
divide a source file with `split_file`: the function they name and those after it go to a new file.

## Files

- `src/decompnet/consoles/pc/scratch.py`
  - `split_unit` (:2308-2340): moves the functions in functions.json; copies the source's entry in
    file_compilers.json to the new file (:2336-2339) and returns each changed config file with its old text in
    `saved`.
  - `flags_file` (:2405), `file_flags` (:2409), `set_file_flags` (:2417), `_write_compilers` (:2355, writes either
    map atomically).
  - `FRAME_FLAG`, `keeps_frames`, `frame_flags`, `set_frame_flags` (:2397-2471): where `/Oy-` comes from.
- `src/decompnet/consoles/pc/__init__.py`: `split_source` (:339-342) calls `split_unit`; `file_flags` /
  `set_file_flags` (:364-377).
- `src/decompnet/app/forkengine.py`: `_split_source` (:1693 on) calls `console.split_source`, writes the C, rebuilds,
  and restores everything in `saved` if the split fails or a matched function would stop matching.
- `src/decompnet/consoles/pc/project_template/tools/configure.py:129-131, 184, 209`: reads file_flags.json per file.

## The problem

`split_unit` never touches file_flags.json, and `_split_source` has no step for flags. Repro
(`repro/repro_project.py`, case 3):

```
compilers: {'src/auto/text_00401000.cpp': '7.1', 'src/auto/text_00401010.cpp': '7.1'}
flags:     {'src/auto/text_00401000.cpp': ['/Oy-']}
```
The new file builds without `/Oy-`, so its functions that keep a frame can't match. Matched functions are protected
(the split is refused if one would stop matching), but open functions lose the flag silently, and agents then try
to match them without it.

## What the fix should do

- In `split_unit`, if the source has an entry in `file_flags(root, version)`, give the new file the same flags,
  save the old text of `flags_file(root, version)` in `saved` first (so `_split_source`'s rollback restores it), and
  write with `_write_compilers`.
- Update `split_unit`'s docstring (and `_split_source`'s, which says "with their C and the file's compiler") to say
  the flags go along too.

## Tests to add

- A `split_unit` test: a source with a compiler entry and `["/Oy-"]` in file_flags.json; after the split both files
  have both. `repro/repro_project.py` case 3 shows the setup (temp root, functions.json with two functions in one
  unit). Also check the returned `saved` includes file_flags.json with its old text.
- A source with no flags: no file_flags.json entry is added for the new file.
- Search tests for existing split tests (`grep -n split_unit\|split_file tests/*.py`) and extend them if one already
  covers the compiler copy.

## Related PRs

PR 318 changes how search_flags writes file_flags.json (`set_file_flags` with a variant) and edits
`consoles/pc/__init__.py`; keep the fix compatible with it.
