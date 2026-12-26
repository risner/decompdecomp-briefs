# Fix 76: a PC game's standalone .dll starts a project of its own

Severity: feature (high for the games whose code is mostly in DLLs). Read 00-README.md first for setup, tests and the
deliverables. Line numbers here are at `a7b46a0` (upstream/main on 2026-12-15). Branch: `feat/standalone-dll-import`.

## Why

A PC game's code isn't always in its `.exe`. Some games keep nearly all of it in DLLs of their own, and a tool, a
mod or a game whose program a user can't or won't share leaves only a `.dll` to work on. decompdecomp already takes a
game's DLLs *beside* its `.exe` (`scratch.find_modules`, `src/decompnet/consoles/pc/scratch.py:851-907`) and makes
each a program of the project with its own `src/auto/<name>/` folder. Starting a project *from* a DLL is the same
work, one program at a time, and it is what a user does today when they own the DLL and not the `.exe`.

Today that "works" only by accident, and wrongly. `scratch.create` treats whatever it was given as the game's main
program, and the main program is, everywhere in the project, the anonymous one:

- **It is accepted.** `Build.blockers()` (`scratch.py:515-535`) looks at the machine, packing and LTCG, so a DLL
  passes and `game_info` returns facts for it (`:679-710`).
- **It is written to `orig/<id>.exe`.** `create` copies it as `f"{version}.exe"` (`:3389`), and `functions.json`'s
  `"exe"` (`:3406`), the manifest's `game.path` (`:3464`), the README (`:3475`, `:3480`), `reimport`'s error
  (`consoles/pc/__init__.py:310`) and `upload_name` (`:143-144`, which returns `game.exe` for anything sent as
  bytes) all call it an `.exe`. A user reading their own project sees their DLL named as something it isn't.
- **It drags in its neighbours as its own modules.** `find_modules(game, pe)` (`:3317`) scans the folder the DLL is in
  and makes every `.dll`/`.asi` it finds there a module *of the DLL*, rebasing each away from the DLL's address. The
  chosen DLL is the `""` program; the unrelated programs beside it become children of it.
- **Its functions lose their real names.** `exports(m.pe)` (`:3364`) is read only in the module loop. A DLL beside
  an `.exe` has its exported functions named from its export table; the same DLL started on its own keeps Ghidra's
  `func_<address>` for the functions the game's own code (and its debug information, when it has a `.pdb`) calls by
  name.
- **Three helpers assume a `""` program.** `complete_last_instructions` (`:2232`, `md = reader(pes[""])`),
  `reanalyse_program`'s fallback (`:2505`) and `tools/rebuild.py` (`:309`, `each[""]["size"]`) look up the main
  program by `""`. Any scheme that stops calling the main program `""` breaks them unless they are changed with it.

What we want instead: a DLL dropped or picked is analysed and rebuilt as **its own program**, with the same shape it
has when it is a module of a bigger project — one stable module name, its units under `src/auto/<module>/`, its
exports naming its functions — so its C, its names and its progress are what they would be in a project that also
has the `.exe`.

## What this PR does

### 1. Tell a DLL by its header, never by its name

`IMAGE_FILE_DLL` (`0x2000`) is the COFF header's flag; the file's name says nothing (`_tiny_program(..., dll=True)`
writes it, and nothing stops a `.dat` from being a DLL or a `.dll` from being a program).

- `scratch.py:721` becomes `CHARACTERISTICS_AT, RELOCS_STRIPPED, IMAGE_FILE_DLL = 18, 0x0001, 0x2000`.
- `PE` gets a field, and `read_pe` (`:335-362`) fills it: `characteristics: int = 0  # its COFF header's flags`, read
  with one `struct.unpack_from("<H", data, at + 4 + CHARACTERISTICS_AT)`. Keep it after `directories` so the existing
  positional construction (`:359`) is unchanged.
- Two properties read it: `PE.is_dll` (`bool(self.characteristics & IMAGE_FILE_DLL)`) and `PE.fixed`
  (`:175-180`), which today re-reads the same word — make it `bool(self.characteristics & RELOCS_STRIPPED)` so the
  header is read once and the two flags can't drift.
- A module-level `is_dll(data: bytes) -> bool` for the callers that have bytes and no `PE` (the GUI's answers,
  `upload_name`): `_pe_header`, then the flag, and `False` for anything that isn't a PE.
- `game_info` returns `"dll": pe.is_dll` with the rest of the facts (`:706-710`), so the app can say what the user
  picked without a second parse.

`suffix` is not consulted anywhere in the import. A file named `.dll` that is a program imports as a program, and a
`.exe` that is a DLL imports as a DLL.

### 2. Give the project a module name, by the one rule modules already use

`find_modules` names a module with
`re.sub(r"[^a-z0-9_]+", "_", path.stem.lower()).strip("_") or "dll"` (`:902`). Lift that into

```python
def module_name(path: Path) -> str:
    """A program's folder of source files: its file's name, lowercased, anything but a letter, a digit or an
    underscore made one underscore (a DLL beside a game's .exe, or one started from on its own)."""
    return re.sub(r"[^a-z0-9_]+", "_", path.stem.lower()).strip("_") or "dll"
```

and call it from both places (`:902` keeps its `while name in names: name += "_"` collision loop). One rule means the
same DLL is `src/auto/<module>/` in a project made from the `.exe` and in one made from the DLL: its files, its
symbols and any notes about them line up.

`game_info`'s `id` (`:686`, `re.sub(r"[^a-z0-9]+", "", ...)`) stays what it is: it names `config/<id>/` and the
project, and changing it would move every existing project's config. So a `my-engine.dll` has id `myengine` (its
config folder, its `orig/` file, the manifest's `version`) and module name `my_engine` (its units). Say so in a
comment where both are computed; they are different things.

### 3. Keep the kind in paths, words and the schema

- `create`: compute `module = module_name(game) if pe.is_dll else ""` and `ext = ".dll" if pe.is_dll else ".exe"`.
  Use `f"{version}{ext}"` for the `orig/` copy (`:3389`), for `functions.json["exe"]` (`:3406`), for the manifest's
  `game.path` (`:3464`) and in both README sentences (`:3475`, `:3480`; `tools/rebuild.py:348-354` writes the output
  at `build/<version>/<the same name>`, which is what `:3480` already describes).
- `create`'s `what` parameter (`:3275`) defaults to `None`, set after `pe` is read:
  `what = what or f"your copy of the game's program ({ext})"`. The Xbox console passes its own `what`
  (`consoles/xbox/__init__.py:126`), so `None` changes nothing for it.
- `functions.json` gets an optional top-level `"module"`: the program's module name, present only for a project
  started from a DLL. `"exe"` stays the key that names the program's file — it is the schema every project and
  `tools/configure.py` already read, and renaming it would break every project made before this — so a DLL project
  has `"exe": "orig/<id>.dll"` and `"module": "<module>"`. Exe projects and legacy projects have no `"module"`.
- `delink.programs` (`tools/delink.py:126-132`) keys the main program by `info.get("module", "")`:
  `out = {info.get("module", ""): (info["exe"], info.get("sha1"), None)}`. Every reader of `programs()` — `scratch.programs`
  (`:952-955`), `missing` (`:917-923`), `rebuild.py`, `configure.py`, `rtti.py` — then works unchanged for either kind,
  and a project without `"module"` is keyed exactly as before.
- `pc/__init__.py:upload_name` (`:143-144`): `"game.dll" if scratch.is_dll(data) else "game.exe"`, so a file sent
  as bytes is saved, and later named in `orig/`, as what it is.
- `reimport` (`:298-324`) analyses the main program under its key:
  `found = {_functions_json(fp, manifest["version"]).get("module", ""): ghidra.functions(game)}`, and its SHA-1 error
  (`:310`) says "choose the same program (the .exe or .dll this project was started from)".

### 4. Make it the project's only program, and name its functions from its exports

In `create`:

- Skip `find_modules` for a DLL: `modules, left_out = ([], []) if pe.is_dll else find_modules(game, pe)`. The user
  pointed at one program; the programs in that folder are not its DLLs. Log it once, in place of the "the game's own
  DLLs beside ..." line
  (`:3319-3321`): `<file> is a DLL: this project is for it alone, not for a program beside it`.
- Key the program and prefix its units:
  `pes = {module: pe}` (today `{"": pe}`, `:3339`), and
  `groups = {f"{module}/{u}": fns for u, fns in groups.items()} if module else groups` after `_program_units`
  (`:3335`). Then `unit_module(u)` is the module name and `pes[unit_module(u)]` resolves, exactly as it does for a
  module today; `_entry(pes[unit_module(u)], f)` (`:3411`) needs no change.
- Name its functions from its exports, as a module's are. The module loop's naming (`:3361-3374`) is the rule to
  reuse: debug information's names first, then the export table's (`func_<address>` where the export is a code
  address, `D_<address>` where it is data), each name skipped if another program already took it, a C++ method's
  overloads staying by address. Extract it into one helper —
  `_export_names(pe, starts, real, taken, prefix: str) -> int` returning how many were named — and call it for the main
  program when `module` is set (`prefix` = the module name, as the module loop's `f"{m.name}_{name}"` does at
  `:3369`) and for each module as today. Do not change what a module's naming does.
- `README`: the sentence about the game's own DLLs (`:3487-3493`) is only for a project with modules; for a DLL
  project say instead that this project is one program of the game's, and that its own code's other programs aren't
  part of it.

### 5. Read the main program by its module key

- `complete_last_instructions` (`:2232`): `md = reader(pes[info.get("module", "")])`, and its comment about the
  game's DLLs becomes "a project's programs are all of one processor".
- `reanalyse_program` (`:2465-2472`, `:2505`): the docstring's `"" the .exe` becomes "`""` a project's own program
  (a DLL started from on its own has its module name)", and the fallback
  `next((name for name, pe in pes.items() if pe.section_at(f.addr) is not None), "")` becomes
  `..., info.get("module", ""))` — a function in no program goes to the project's own program, not to a key that
  doesn't exist.
- `tools/rebuild.py:297-311`: report the project's own program's size and output rather than the `""` entry:
  `primary = next(iter(each))` (dict order is `programs()`' order: the project's program first), then
  `"size": each[primary]["size"], "output": each[primary]["output"]`. Update the docstring's `"" for the .exe` in
  `rebuild` (`:298-301`) and `_rebuild_program` (`:314-315`). Exe projects are unchanged: `primary` is `""`.
- `_programs_of` (`:3079-3102`) and the docstrings of `programs`/`program` (`:946-955`), `module` (`:786-788`),
  `missing` (`:917-918`), `read_data` (`:3132-3134`) say `.exe` where they mean "the project's own program"; say the
  DLL case too. No logic changes: `_programs_of` already reads the file `manifest["game"]["path"]` names, and
  `if info.get("modules")` is `False` for a standalone DLL, so `dlls` is empty and the DLL is the one program.

### 6. The window and the docs

- `app/static/js/home.js:299-305` labels every PE `Windows program (.exe)`. Read the COFF flags —
  `dv.getUint16(pe + 22, true) & 0x2000`, i.e. `pe + 4 + 18` — and say `(.dll)` or `(.exe)`.
- `home.js:344-360` (`notSupported`) says "starts PC games from their 32-bit or 64-bit x86 .exe" three times; make it
  ".exe or .dll".
- `docs/GUIDE.md:206` (the console table), `:245` (what a PC game's path is), `:260` (what Ghidra reads);
  `ROADMAP.md:97-100` and the bullet at `:269-271`; `site/public/index.html:169-170` (the PC card's "your file" and
  "split by" lines). AGENTS.md says the site's cards ship with a change to what a console supports, so the site is
  part of this PR, not a follow-up.
- Nothing changes in ROADMAP.md's "What works where" table: every feature works per program, and a DLL project is a
  project with one.

## What must keep working

- A project started from an `.exe`, with or without modules: byte-identical `ninja rebuild`, the same
  `functions.json` (no `"module"`), the same units, the same `orig/` and `build/` paths, the same manifest. The
  compatibility hinges on two lines — `delink.programs`' `info.get("module", "")` and `rebuild`'s
  `next(iter(each))` — and on leaving the main key `""` whenever `"module"` is absent.
- `find_modules` for an `.exe`: same candidates, same names (the extracted `module_name` must produce exactly the
  same string), same rebasing, same left-out rules.
- A project made before this PR: `on_start`'s `manifest.get("game", {}).get("path", f"orig/{version}.exe")`
  (`pc/__init__.py:209`) and `target`'s (`:116`) fallbacks stay, so nothing is rewritten in place.

## Not in this PR

- **No linking, no archive, no "put the game back together".** The PC pipeline rebuilds one program at a time:
  `tools/rebuild.py` starts from the user's own bytes and patches each function's code in where the project has it,
  then compares the result with the copy byte for byte. It has never produced a runnable exe+DLL pair and this PR
  doesn't start. A standalone DLL project is the same thing for one DLL: its own copy, its own functions, its own
  byte-for-byte check.
- **No distributed decomp/progress merging.** Making the same DLL startable on its own is what lets a user work on a
  DLL now and, later, in a project that also has the `.exe`: the module name, the unit folders, the symbols and the
  matched functions are the same shape in both, so a project can be built that covers both without either kind
  being rewritten. Nothing here merges two projects' databases or shares progress between them; joins, twins,
  knowledge and rooms are untouched. If n-delic wants that merge later, this PR is what makes it possible rather
  than something it forecloses.
- **No folder-of-DLLs import.** `scratch.program_in` (`:824-836`) still picks the biggest `.exe` in a folder, and
  `consoles.game_in` refuses a folder whose only game file is a DLL, on purpose (PR #412 rewrote it). Which DLL of a
  folder is "the game" isn't something to guess; the user picks the file.
- **No DLLs added to an existing project.** `functions.json`'s `"modules"` and `find_modules` are unchanged; adding a
  DLL to a project that was made from an `.exe` is the existing Reimport path, not this one.

## Tests

In `tests/test_pc.py`. The helpers are already there: `_tiny_program(code, base, *, dll=True, exports=..., relocs=...,
stripped=...)` (`:4658-4703`) writes the COFF flag from its `dll` argument, and `_project(...)` (`:2894-2916`) builds a
project as `create` writes it, with no compiler. Extend `_project` with `dll: bool = False`: with it, `orig/game.dll`,
`"module": "game"`, units `game/text_<address>`, and `thunk_calls({"game": pe}, found)`.

- `test_a_dlls_header_says_so_whatever_the_file_is_called`: `read_pe(_tiny_program(code, 0x10000000, dll=True)).is_dll`
  is `True` and `.fixed` is `False`; the same bytes with `dll=False` (and with `stripped=True`, so `0x2000` and
  `0x0001` aren't confused) are `False`; `scratch_pe.is_dll` agrees on the bytes alone. There is no file name in these
  calls, which is the point.
- `test_a_project_started_from_a_dll_rebuilds_it_byte_for_byte` (tmp_path): `_project(tmp_path, PROGRAM, ROWS,
  dll=True)`, then `scratch_pe.check_code(root, "game", log=lambda *_: None)` is `identical`, and
  `(root / "build" / "game" / "game.dll").read_bytes() == (root / "orig" / "game.dll").read_bytes()`. Without the
  `rebuild.py` and `delink.programs` changes this raises `KeyError: ''`, which is the regression this test exists for.
- `test_a_functions_json_without_a_module_is_still_the_projects_own_program`: `delink.programs({"exe":
  "orig/game.exe", "sha1": "..."})` has the single key `""`. This is the backward-compatibility test; keep it small
  and obvious.
- `test_a_dll_project_names_the_missing_program_as_a_dll`: `scratch.missing(root, "game")` on the DLL project with
  `orig/` emptied is `["orig/game.dll"]`.
- `test_a_program_sent_as_bytes_keeps_its_kind`: the PC console's `upload_name(dll_bytes) == "game.dll"` and
  `upload_name(exe_bytes) == "game.exe"` (take the console the way the file's other PC tests do).
- `test_unit_module_names_a_dll_projects_program`: `unit_module("game/text_10001000") == "game"` and
  `unit_module("text_10001000") == ""`.
- **The end-to-end one, if the tools are there**: marked like the demo tests (`needs_tools`, `:36-39`: Visual C++,
  Ghidra, objdiff), create a project from `_tiny_program(..., dll=True, exports={0: "Engine_Init"}, relocs=(...))`,
  and assert `orig/<id>.dll` is there, `functions.json` has `"module"` and `"exe"` naming the `.dll`, its units are
  under `src/auto/<module>/`, the exported function carries its export's name, `check_code` is identical, and a
  `reimport` leaves all of that as it was. It skips on CI like the others.

Run `uv run pytest tests/test_pc.py -q` first, then ruff and the full suite, as 00-README.md says.

## Commit and PR

- Branch `feat/standalone-dll-import` from `upstream/main` (`a7b46a0` or later).
- Suggested title: `A PC game's .dll can be started as a project of its own` (so the squash-merge subject says what
  users get).
- `COMMIT.txt`'s body: what happens today when a DLL is picked (named `.exe`, its neighbours imported as its
  modules, its exports not read), and that the module name, the unit folder and the manifest are now the same shape
  the DLL has when it is a module of a bigger project.
- `PR.md`: "What it fixes or adds" is the DLL import and what a user sees change; "What changed" walks the six parts
  above with their files; "Tests" names each test and says the rebuild one fails with `KeyError: ''` without the
  change, with the `small.log`/`full.log` results; "Not in this PR" is the section above, in the PR's own words.
- No `Co-authored-by:` line.

## Deliverables

As 00-README.md: `do.sh`, the `.diff`, `COMMIT.txt`, `PR.md`, `small.log`, `full.log`. This is a code change (not
docs-only), so `uv sync`, ruff and both test runs are in `do.sh`.
