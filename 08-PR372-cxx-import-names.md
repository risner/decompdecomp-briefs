# Fix 08: decorated C++ imports become `<dll>_<index>`

Severity: low to medium. Read 00-README.md first for setup, tests and the deliverable.

## Background

The analysis names each import address table slot after its import so code reads `call [__imp__Sleep]`. Many
games keep their engine in DLLs that export C++ classes (Unreal-engine games' Core.dll and Engine.dll are the
classic case), and the project supports a game's own DLLs (find_modules). Calls from the exe into those classes go
through imports with decorated names like `?start@App@@QAEXXZ`.

## Files

- `src/decompnet/consoles/pc/scratch.py`
  - `_imports` (:295-323): keeps a name only if `_IDENT.fullmatch(name)` (:321, `_IDENT` at :132); otherwise
    `f"{Path(dll).stem}_{k}"`. Ordinal imports become `<dll>_<ordinal>` (:316-317).
  - `import_symbol` (:908-910): `__imp__` + name on x86, `__imp_` + name on x64.
  - `_relocations` (:1578-1579), `_relocations_x64` (:1618-1619), `import_thunk` / `_thunk_symbol` (:1654-1671),
    `name_import_thunks` (:2148-2191, also writes thunk names into functions.json's "names").
  - `export_name` (:706-715) already turns `?start@App@@QAEXXZ` into `App::start`.
- `src/decompnet/consoles/pc/project_template/tools/rebuild.py`: `Program._imports` (:92-111, same rule at :107)
  and `Program.address` (:113-122: `__imp_` names, stripping a trailing `@N`).
- `src/decompnet/consoles/pc/project_template/tools/delink.py:27`: `DATA` pattern (`__imp_` names are data).
- `src/decompnet/consoles/pc/project_template/tools/names.py`: renames only func_/D_/real names; imports keep the
  compiler's names.
- Guide: `src/decompnet/consoles/pc/guides/x86.md:76-79` (imports are `__imp__<name>`).

## The problem

An import named `?start@App@@QAEXXZ` from engine.dll (slot 3) is named `__imp__engine_3`. Agents see
`call [__imp__engine_3]` and can't tell which method it calls. MSVC compiles a call to the dllimport method as a
reference to `__imp_?start@App@@QAEXXZ` (one underscore after `imp`, then the decorated name), which
`rebuild.Program.address` can't resolve, so the rebuild never takes C for those callers. (objdiff ignores
relocation names, so matching itself isn't blocked.)

## What the fix should do

- Keep a decorated C++ import's name as it is, and make its symbol what MSVC emits: `__imp_` + the decorated name
  (x86 and x64 alike; C names keep `__imp__Name` on x86 and `__imp_Name` on x64). Do it in both `scratch._imports`
  /`import_symbol` and `rebuild.Program._imports` so the two agree.
- Make sure the decorated name survives everywhere a relocation name goes: functions.json, delink.py's COFF string
  table (long names are fine), `DATA` (:27), the brief/diff text.
- Thunks for such imports (`jmp [__imp_?start@App@@QAEXXZ]`): decide what `_thunk_symbol` should name them (the
  decorated name itself is what MSVC's import library gives the thunk) and whether `name_import_thunks` writes a
  readable real name (`export_name`'s `App::start`).
- Ordinal-only imports (MFC's) can't be named without an import library; leave them as `<dll>_<ordinal>`.
- Existing projects: changes to functions.json reach them by Reimport or a new analysis step; template tool
  changes through `tools_version`. Say which.

## Tests to add

- A small program whose import table has a decorated name: the slot's symbol is `__imp_?start@App@@QAEXXZ`; a C
  import keeps `__imp__Sleep`. (Find an existing import-table helper: `grep -n "_imports\|import" tests/test_pc.py`.)
- `rebuild.Program.address("__imp_?start@App@@QAEXXZ")` returns the slot.
- x64 equivalent.

## Related PRs

PR 237 edits x64 import handling and rebuild.py; PR 185 edits delink-adjacent tools (dll2coff.py, export.py).
Read them first.
