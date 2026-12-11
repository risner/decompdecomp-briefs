# 50: a PC or Xbox game's library functions that Ghidra's Function ID knows are named and set aside

Severity: medium. Read 00-README.md first for setup and the deliverables. Line numbers here are at `5182113` (main on
2026-12-09). Comes from study 39 (`39-library-functions-named-by-ghidra-function-id-study.md`, with its measurements).
Branch: `feat/library-functions-from-function-id`.

## The problem

A PC or Xbox import runs Ghidra's analysis (`forks/ghidra.py:135` `functions`, called from
`consoles/pc/scratch.py:3157` and, for a game's DLLs, :3181 through `module_rows`). That analysis includes Function
ID, which is on by default. Function ID matches the game's statically linked C/C++ runtime, MFC and ATL against the
databases Ghidra ships (Visual C++ 6.0, 2003, 2005, 2008, 2010, 2012, 2015, 2017, 2019; x86 and x64) and names
those functions. decompdecomp throws the names away. `analyse` (`consoles/pc/scratch.py:1623`) and `_analyse_x64`
(:1292) keep a Ghidra name only when its source is `IMPORTED` or `USER_DEFINED`, and Function ID's are `ANALYSIS`.
So library functions stay open to agents as `func_<address>`. Agents spend compiles on code that can't match
without the library's own build, and the progress counts include it.

In study 39's measurements on MFC and ATL 7.1, Function ID matched 38-39% of all library functions and 69-77% of
those of 32 bytes or more. Its single matches had the right name 99.4% of the time, and every match was library
code. On 247 functions of non-library code it matched none. Real games still have to confirm that last number: see
"Before you start".

## Before you start

1. Check every claim here (00-README.md). In particular, open Ghidra 12.1.4's `ApplyFidEntriesCommand.java` (tag
   `Ghidra_12.1.4_build`). Check that Function ID's labels are `SourceType.ANALYSIS`. Check that a single match keeps
   its decorated name as a second label, while the primary symbol is renamed by the demangler. Check that the
   bookmark ("Function ID Analyzer" category) has the first candidate's decorated name after the comma.
2. Ask the user for the results of study 39's measurement kit (`measure_fid.py`) on their own games. If any game
   shows false matches (the `FALSE` lines: the game's own functions that Function ID matched), use the gate in "What
   a match does" below. If none do, set aside every match.

## Where things are

- `src/decompnet/forks/ghidra_scripts/DecompWtfFunctions.java`: writes one JSON row per function. Its `"name"` is
  `f.getName()`, the demangled short name without its class (`Empty`, `operator>>`), so it can't be used as is.
- `src/decompnet/forks/ghidra.py:135` `functions`: returns those rows. `_run_script` (:58) runs analyzeHeadless with
  every default analyser.
- `src/decompnet/consoles/pc/scratch.py`:
  - `analyse` (:1565) and `_analyse_x64` (:1261): rows → `Function`s. Leave their naming (:1292, :1623) alone: those
    names become the functions' symbols. A library name goes in `"names"` instead, as debug information's does.
  - `create` (:3104): reads the game's debug information (`debuginfo.find`, :3162), makes `real` from it
    (`debug_names`, :2877, at :3171), adds each DLL's debug names and exports (the loop at :3196), and writes
    `functions.json` with `"names": real` (:3241).
  - `module_rows` (:3088): a DLL's rows, which keep only addresses and conventions (`"source": "DEFAULT"`).
  - `reanalyse_program` (:2385): what Reimport (`consoles/pc/__init__.py:297`) runs. It keeps the project's real
    names (its docstring: "The real names and each file's compiler stay").
- `src/decompnet/consoles/pc/debuginfo.py:86` `plain_name`: a decorated symbol → a real name (`?Get@CFoo@@QAEHXZ` →
  `CFoo::Get`), or None for operators and templates. `REAL_NAME` (:35) is what `names.py` pairs.
- `src/decompnet/app/forkengine.py:335` `_set_aside` and `src/decompnet/forks/objdiff.py:137` `expand_set_aside`:
  `config/<version>/set_aside.json`, whose `"functions": {"0x<address>": why}` marks functions as not the game's own
  (`meta.set_aside`: out of progress, and agents can't claim them). It applies while `fp.scope` is `GAME`
  (`forks/project.py:378`, the default).
- Xbox: `XboxConsole.create_project` (`consoles/xbox/__init__.py:105`) imports through PC's `create`, so the Xbox gets this too. Its XDK matches
  (`consoles/xbox/xdklib.py:219`, `generated`) stay as they are: exact matches against the user's own XDK come
  first.

## What a match does

1. **The script reports it.** `DecompWtfFunctions.java` adds two fields to each row:
   - `"library"`: Function ID's decorated name (the bookmark's text after the comma, or the decorated label at the
     entry), only for a single match ("Single Match") or several matches with one name ("Multiple Matches, Same").
   - `"library_from"`: the plate comment's `Library:`/`Libraries:` line (`Visual Studio 2003 Release`).
   A conflict (`FID_conflict:`, several different names) gets no `"library"`: its name is a guess between functions.
   Study 39's `DecompFidReport.java` reads the same bookmarks, and can be used as the model.
2. **`create` names it.** For each row with `"library"`, where `plain_name` gives a real name and `real` has no name
   for `func_<address>` yet, add one. Use the same dedup as debug names (`debuginfo._key`), so two `CFoo::Get`
   overloads don't share one. Debug information and exports come first and always win. Do it for the .exe and, with
   `module_rows` carrying the two fields, the DLLs.
3. **`create` sets it aside.** Write `config/<version>/set_aside.json` as
   `{"functions": {"0x00401A20": "library code: CFoo::Get (Visual Studio 2003 Release), as Ghidra's Function ID matches it"}}`
   for every row with `"library"`, except template instantiations (a decorated name starting `??$`, or with `?$` in
   its scopes: `std::vector<Foo>::push_back`). Those are header code the game's own compile instantiated into its
   objects, so they can match with the game's compiler. Name them, but don't set them aside (study 39, test game B).
   Use the plain name in the reason, or the decorated one when there is none. If the
   user's measurements showed false matches, set aside only single matches of 32 bytes or more, and keep naming the
   rest. The study's data: single matches were 99.4% right, and only 9% of functions under 32 bytes matched.
4. **The rebuild check stays identical.** Set-aside functions build from their delinked objects, like any function
   without matching C. `check_code`'s result must not change. A test should show it.
5. **Projects made before** get it by Reimport (`reimport`, `consoles/pc/__init__.py:297`), which runs Ghidra again.
   Give `reanalyse_program` the same two steps (names only where the project has none; `set_aside.json` rewritten
   from the new rows, keeping entries the user added). Don't add an `ANALYSIS` level: it would run Ghidra at the
   app's start, which takes minutes per game.
6. **Agents and the user can tell, and the user can give one back.** A set-aside function's page already shows
   its reason (`network.set_aside`, `network.py:351`). Giving one back is the open question. `reopen`
   (`network.py:1026`) clears `asm_code` and agents' verdicts, but the next sync reads `set_aside.json` again
   (`app/forkengine.py:1355-1357`), and `joined`'s docstring (`network.py:1009`) says "Library code stays where the project put it". So a wrong
   match needs a way out: `reopen` could drop the function's entry from `set_aside.json`, or the reason could say to
   change the scope. Pick one and test it.

Decide with the user whether PC should set `sets_aside = True` (`consoles/__init__.py:105`). That makes the import ask
for a scope, the game's own code or the whole program. A project of the whole program keeps library code open,
which is what someone matching the runtime itself would want. It is a one-line change with a GUI question attached.
If unsure, leave it `False`: the scope defaults to `GAME`.

## How to reproduce

The PC demo has no C runtime (`projects/demo-pc/build.py`: "No C runtime"), so Function ID matches nothing in it.
Use a game the user owns, read only: any 6.0-2019 game that links the runtime statically. Import it. Every function
Ghidra's bookmarks call a Function ID match (study 39's `measure_fid.py` lists them) is `func_<address>`, open, and
counted in progress.

## Tests

`tests/test_pc.py`'s helpers (`_tiny_exe`, `_row`, `TEXT = 0x401000`) build rows by hand, so no Ghidra is needed:

- Rows with `"library"` give `functions.json` the plain names, and debug names and exports win over them.
- `operator=` and template symbols (`plain_name` → None) are set aside but not named.
- Two rows whose plain names are the same get different real names.
- `set_aside.json` lists exactly the matched functions, with their reasons. `_set_aside` reads them back, and a
  project of the whole program (scope `PROGRAM`) doesn't set them aside.
- With the gate on: a 20-byte single match is named but not set aside.
- The rebuild check stays identical after the set-aside (the demo's `check_code`, with one row marked by hand).
- Reimport keeps a name the user gave (`rename_symbol`) over a Function ID name.

The Java change can only be checked with Ghidra. Check it by hand on a game, and say so in `PR.md`'s Testing
section with the numbers from that run.

Commands: as 00-README.md, with `tests/test_pc.py` (and `tests/test_xdklib.py` if the Xbox path is touched) as the
relevant tests.

## Correctness

Do not assume anything in this brief is necessarily correct. Check its claims yourself, question its assumptions,
and correct it wherever it is wrong.
