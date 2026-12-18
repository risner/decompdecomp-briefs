# Fix 07: calls through an incrementally linked program's thunk table are named as data

Severity: low to medium. Read 00-README.md first for setup, tests and the deliverable.

**Status: done.** PR #382 was approved at `c3d4eba`, rebased onto main after #372, #370, #380 and #386 merged, and
merged on 2026-12-15 as `0af8ba3`. Its review had no follow-ups.

## Background

A program linked with `/INCREMENTAL` (Visual C++ 6.0's default with `/DEBUG`) starts its code with a table of
`jmp rel32` thunks, one per function, and every call goes to a thunk instead of the function. PR #220 (merged) keeps
that table out of the function list. But calls into it still need a name.

## Files

- `src/decompnet/consoles/pc/scratch.py`
  - `_thunk_table_end` (:1528-1546), `_in_table` (:1549-1551).
  - `analyse` (:1461-1525): `tables` (:1478-1479) drops the table's rows; `names` (:1514-1522) has only real
    functions.
  - `_relocations` (:1565-1603): `symbol()` (:1573-1580) names an address that isn't a function `_D_<address>`, so a
    call to a thunk becomes `call _D_<thunk>` (REL32 at :1585-1592).
  - x64: `_analyse_x64` (:1157-1194) also builds `tables` (:1170-1173); `_relocations_x64` (:1606-1651).
  - `merge_pieces` (:1694-1744) uses relocation names to see who reaches a piece.
- `src/decompnet/consoles/pc/project_template/tools/rebuild.py`: `from_c` (:179-228) resolves a compiled
  `call _func_X` to the function's address (`Program.address`, :113-122), while the original calls the thunk.
- Tests: `tests/test_pc.py:1823` (`test_an_incrementally_linked_programs_thunk_table_is_no_function...`), :1838,
  :3626 (x64).

## The problem

Repro (`repro/repro_analysis.py`, case 1): thunks at 0x401000 (-> 0x401020) and 0x401005 (-> 0x401030); the
function at 0x401030 calls 0x401000:

```
_func_00401020 at 0x401020: relocs []
_func_00401030 at 0x401030: relocs [(1, 20, '_D_00401000', 0)]
```
objdiff ignores relocation names (functionRelocDiffs none), so this doesn't block a match, but:
- briefs, diffs and Ghidra's drafts of the delinked object show every call as a call to data (`D_00401000`), so
  agents can't see which function is called;
- `rebuild.from_c` places the compiled `call _func_00401020` at 0x401020, not at the thunk the original calls, so
  the rebuild never takes C for any function that calls another.

## What the fix should do

- In analysis, for a call/jump target inside a thunk table, follow the thunk's `jmp` and name the function it jumps
  to, so the relocation reads `_func_00401020` (x86 decoration as usual; x64 undecorated).
- The rebuild must still come out byte-identical: the delinked code has to be filled in with the *thunk's*
  address, and so should C's call. Options: keep a map thunk address -> function in functions.json (e.g. a
  top-level `"thunks"` entry) that rebuild.py and delink.py read, filling a call to that function from a caller with
  the thunk's address; or name the thunk with a separate symbol that `names.py` maps C's call to. Pick one, keep
  tools standard-library-only (they run in the project without decompdecomp), and explain the choice.
- Existing projects get it only by Reimport or a new analysis step (`WindowsPC.ANALYSIS`,
  `consoles/pc/__init__.py:88-102`); say which. Template tool changes reach projects through `tools_version`.

## Tests to add

- The case-1 layout: the caller's relocation names `_func_00401020`.
- Rebuild of such a program (delinked only, and with a "compiled" object that calls `_func_00401020`) is identical
  to the original and, for the compiled one, takes the C (`report["c"]`).
- x64 equivalent if you touch `_analyse_x64`.

## Related PRs

PRs 302, 342 and 343 (merged) changed `analyse` around the thunk table and section bounds, so its line numbers have
moved; PR 237 and PR 196 (open) edit `_relocations`. Read them first.
