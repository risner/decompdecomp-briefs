# Fix 01: names.py renames a function's EH funclets, EH tables and local statics to the function's name

Severity: high. Read 00-README.md first for setup, tests and the deliverable.

## Background

A PC project names the game's functions and data by address (`func_0041B470`, `D_0066DDA4`). Agents write them as
free functions or C++ methods; MSVC mangles the names (`?func_0041B470@Town@@QAEXH@Z`). After each compile,
`tools/names.py` rewrites the object's symbol table so each symbol gets the original's name (`@func_0041B470@8`,
`_D_0066DDA4`) and objdiff pairs it with the delinked target.

## Files

- `src/decompnet/consoles/pc/project_template/tools/names.py`
  - `REF` (:24), `address_of` (:49-70): finds the address a symbol stands for. `REF.search(name)` at :56 matches
    `func_<address>` anywhere in the name.
  - the skip at :54 covers only names starting with `.` or `$`.
  - `rename` (:73-102) renames every symbol `address_of` gives an address.
- `src/decompnet/consoles/pc/project_template/tools/rebuild.py`
  - `from_c` (:179-228): `mine` (:184-189) is a dict keyed by symbol name over every section's defined function
    symbols, so a later symbol with the same name overwrites an earlier one.
- `src/decompnet/consoles/pc/project_template/tools/compile.py:152` runs names.py after each compile.
- `src/decompnet/forks/objdiff.py`: `_sym` (:280-296) picks the first symbol with a name; `_GENERATED` (:31) lists
  compiler-made names that never have to match.
- `src/decompnet/consoles/pc/guides/x86.md:72-75`: tells agents to write C++ with objects in scope so the compiler
  makes the exception frame (`/GX` is in the template's CL_FLAGS, `project_template/tools/configure.py:30`).
- Projects pick up template changes through `scratch.tools_version` / `write_tools` (`scratch.py:2538-2569`), so a
  fixed names.py reaches existing projects at the next app start.

## The problem

MSVC puts the function's mangled name inside the names of what it makes for that function. For
`void func_00401000() { static int s; ... }` built with /GX and a local object with a destructor, names.py gives:

```
?func_00401000@@YAXXZ                     -> _func_00401000   (correct)
__ehhandler$?func_00401000@@YAXXZ         -> _func_00401000   (wrong: the EH handler stub, .text$x)
__unwindfunclet$?func_00401000@@YAXXZ$0   -> _func_00401000   (wrong: an unwind funclet)
__ehfuncinfo$?func_00401000@@YAXXZ        -> _func_00401000   (wrong: EH data, .xdata$x)
?s@?1??func_00401000@@YAXXZ@4HA           -> _func_00401000   (wrong: the local static)
```
Repro: `.venv/bin/python -I <path>/repro/repro_names.py` (it builds a symbol-only COFF and runs `names.rename`).

Consequences:
- the object has several defined symbols named `_func_00401000` (function, funclets, data);
- `rebuild.from_c` keeps the last one (the funclet in `.text$x`) as the function, so the rebuild never takes C for
  a function with exception handling;
- diffs show `mov eax, [_func_00401000]` for the static and the handler push as a reference to the function itself;
- which symbol objdiff and `_sym` take depends on symbol order.

The same applies to `D_<address>` nested inside another name (a static's name that holds a `D_` in its scope,
a template argument).

## What the fix should do

- In `address_of`, give an address only when the symbol *is* the function or datum, not when it merely holds the
  name:
  - C names, plain or decorated: `_func_X`, `_func_X@8`, `@func_X@8`, `_D_X`; x64 (`wide`): `func_X`, `D_X`;
  - C++ names whose first identifier is the address: `?func_X@@...`, `?func_X@Town@@...`, and a datum
    `?D_X@@3HA`;
  - real names and constructors/destructors keep working as today (`??0CFoo@@...`, `??1CFoo@@...`, the `real`
    lookups at :60-70).
- Leave every other name unchanged: a local static `?s@?1??func_X@@YAXXZ@4HA`, a static's guard `?$S1@?1??func_X...`,
  and names with a `$` prefix part such as `__ehhandler$`, `__unwindfunclet$`, `__ehfuncinfo$`, `__catch$`,
  `__tryblocktable$`, `__unwindtable$`.
- Consider making `rebuild.from_c` refuse to overwrite a name already in `mine` (keep the first, or the one in a
  `.text` section rather than `.text$x`), so a duplicate can't replace the function even if one slips through.
- Check whether objdiff's diff output now shows the funclet/static names; if those names should be ignored as
  compiler-made, consider adding them to `_GENERATED` in `forks/objdiff.py` (with a comment why).

## Tests to add

- A names.py test with the five names above (and a `D_` case): only the function itself is renamed; the others keep
  their names. `tests/test_pc.py` already loads template tools in places; search it for `names.py` or `rename(` to
  follow the existing pattern.
- A `rebuild.from_c` test (or extend an existing one) where a compiled object has a function and a `.text$x` symbol
  with the same name: the function's own bytes are the ones compared.
- Existing tests for constructors, destructors, real names and x64 names must still pass.

## Related PRs

PR 237 edits names.py (the 8-16 digit `REF` and `wide`, already on main). Check it and PR 196 for overlapping edits.
