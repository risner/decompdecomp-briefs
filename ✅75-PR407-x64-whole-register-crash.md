# Fix 75: a 64-bit PC program with an indexed operand that has no base crashes the import

Severity: high: the game can't be imported at all, and the failure is the app's generic "That's a bug" message, not a
`ForkError` about the game. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at
`a7b46a0` (upstream/main on 2026-12-15, still upstream/main on 2026-12-17). Branch: `fix/x64-whole-register-crash`.

**Status: done.** PR #407 was approved by n-delic on 2026-12-18 and merged the same day as `38c667e`. Its review had
no follow-ups. The rest of this brief is as it stood before the PR.

## Why

Starting a project from a 64-bit PC game runs Ghidra, then `scratch.analyse` reads each function's code to work out its
relocations. On the way it tracks registers by their *whole* 64-bit name, so a read through a table shows up whichever
32-bit half it went through (`lea rax, [rip + t]; mov eax, [rax + rdx*4]`). The helper that does that, `_whole_register`
(`src/decompnet/consoles/pc/scratch.py:1294-1296`), assumes capstone can always name the register it's given:

```python
def _whole_register(ins, reg: int) -> str:
    name = ins.reg_name(reg)
    return _WHOLE_REGISTER.get(name, name.rstrip("bdw") if name[:1] == "r" and name[1:2].isdigit() else name)
```

It can't. A memory operand with a scaled index and no base register (`[rcx*4 + 7]`) has its `mem.base` set to
`X86_REG_INVALID` (0), and capstone's `reg_name(0)` returns `None`. `name[:1]` then raises
`TypeError: 'NoneType' object is not subscriptable`, out of `analyse` and out of `create`. The import job's error
handler, `job_error` (`src/decompnet/app/support.py:74-90`), shows it as "something went wrong inside decompdecomp
(TypeError: 'NoneType' object is not subscriptable). That's a bug: please report it with the log", which says nothing
about the game or what the user can do.

This is ordinary code: compilers use `lea` with a scaled index and no base to multiply and add. Visual C++ 2017's
64-bit compiler (`14.16-x64`, cl 19.16.27027.1, `/O2`) compiles `x*4 + 7` to `lea eax, [rcx*4 + 7]`
(`8d 04 8d 07 00 00 00`), and makes the same shape for `x*8 + 1`, `x*8 + 16`, `x*2 + 5`, and `x*3 + 5` (as
`lea eax, [rcx*2 + 5]; add eax, ecx`). gcc and clang (-O2) do it too for `x*4 + 7` and `x*8 + 1`. Not every formula
does: gcc and clang write `x*3 + 5` with a base (`[rdi + rdi*2 + 5]`), which doesn't crash. Visual C++'s table reads
have a base and don't crash either: a constant array through `lea rcx, table` (`[rcx + rax*4]`), a switch's jump
table through `__ImageBase` (`[r9 + rax*4]`).

A no-base *read* (`mov eax, [rax*4 + disp32]`) is valid too, but uncommon in 64-bit code: its address is the
sign-extended 32-bit displacement, which reaches only the lowest 2 GB (and the top 2 GB), and a default 64-bit image
loads at `0x140000000`, above 5 GB. Programs that still use it are valid, for example one linked with
`/LARGEADDRESSAWARE:NO` and loaded low enough, or hand-written assembly. The fix doesn't depend on where the
instruction came from: every instruction capstone decodes with no base register is handled the same way.

The crash is in the import path only. `analyse` (`:1553`) sends a 64-bit program to `_analyse_x64` (`:1249`), which
calls `_code_references_x64` for each `.pdata` function (`:1267`) and for each function the sweep finds between them
(`_sweep`, `:1391`). `analyse` is called by `_program_units` (`:3218`), which `create` calls for the program (`:3335`)
and for the game's DLLs (`:3356`), and by `reanalyse_program` (`:2479`), so a Reimport hits it too. Nothing on the read
path (`read_data` at `:3132`, the judge, the diff) calls it.

## The problem (at a7b46a0)

- `_whole_register` (`:1294-1296`) is the only place in the file that reads a register name without guarding it.
  `_full_reg` (`:1404-1408`), about 110 lines below, already does it the right way: `name = md.reg_name(reg) or ""`.
- Its callers are all in `_code_references_x64` (`:1299-1332`):
  - `:1318` `elif _whole_register(ins, op.mem.base) in taken and op.mem.index != x86.X86_REG_INVALID:` — the crash
    site: this branch is reached for every memory operand that isn't rip-relative (a `lea` included, unless its base
    is rip: `:1314`), and a no-base operand's `op.mem.base` is 0.
  - `:1319` `at = taken.pop(_whole_register(ins, op.mem.base))` — only reached when `:1318`'s lookup succeeded, so a
    real register.
  - `:1327` `for reg in {_whole_register(ins, r) for r in written} & set(taken):` — `written` comes from
    `ins.regs_access()` and holds real registers.
  - `:1331` `taken[_whole_register(ins, ops[0].reg)] = at` — a `lea`'s destination, also always a real register.
- Nothing else in `scratch.py` calls `ins.reg_name` without a guard (`grep -n reg_name` finds `:1295` and `:1406`
  only).

## Reproducing it

A 64-bit program whose `.text` is `lea eax, [rcx*4 + 7]; ret` (`8d 04 8d 07 00 00 00 c3`, Visual C++ 2017's
output for `x*4 + 7`), built by the test helper `_tiny_exe64` (`tests/test_pc.py:5283`), reproduces it without a game.
With no `.pdata`, the function is found by the sweep (`:1391`):

```python
from decompnet.consoles.pc import scratch as scratch_pe
from tests.test_pc import _tiny_exe64

pe = scratch_pe.read_pe(_tiny_exe64(bytes.fromhex("8d048d07000000c3")))
scratch_pe.analyse(pe, [])   # TypeError: 'NoneType' object is not subscriptable, at scratch.py:1296
```

With the fix, `analyse` returns one function: 8 bytes at `X64_BASE + 0x1000`. With a `.pdata` entry for the
function (an unwind record `01 00 00 00` at `0x2000` in `.rdata`, the entry at `0x2004`, data directory 3), it is read
through `:1267` instead and crashes the same way. `lea rdx, [rdx*4]` (`48 8d 14 95 00 00 00 00`) and
`mov eax, [rax*4]` (`8b 04 85 00 00 00 00`) crash too.

Also worth confirming by hand, since it is what the fix turns on (capstone needs `detail` for operands, and the memory
operand is read from `ins.operands`, not `ins.mem`):

```python
import capstone
from capstone import x86
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True
ins = next(md.disasm(bytes.fromhex("8d048d07000000"), 0x140001000))
mem = ins.operands[1].mem
print(mem.base == x86.X86_REG_INVALID, ins.reg_name(mem.base))   # True None
```

`pyproject.toml:14` asks for `capstone>=5.0.9` and `uv.lock` has 5.0.9; capstone 5.0.9's own `capstone.__version__`
says `5.0.7`, so check the installed version with `importlib.metadata.version("capstone")`.

## What the PR does

Change `_whole_register` to say when there is no register, and let its callers treat that as "not one of ours":
return `None` when `ins.reg_name(reg)` gives no name, annotate it `str | None`, and give it a docstring that says when
it is `None` (an index with no base, as `lea` arithmetic makes: `lea eax, [rcx*4 + 7]`).

In `_code_references_x64`, look the base up once at `:1318` (an assignment expression) and pop `taken` with that value
at `:1319`, rather than calling `_whole_register` twice.

`None in taken` is already `False` (its keys are register names), so `:1327`, `:1331` and the rest of the function need
no change; say so in the commit message rather than adding guards that can't be reached. Keep the `str | None`
annotation: it is what stops the next reader from writing `name[:1]` again.

Nothing else changes: the shapes this function recognises, what it puts in `starts` and `data`, the order functions
are found in, and every byte of every object `tools/delink.py` makes.

## Tests

Add one test to `tests/test_pc.py`, in the 64-bit section, after
`test_a_64_bit_programs_functions_are_its_pdata_and_the_code_between` (`:5366`), the test that already reads x64
function extents through `analyse`:

- `test_an_indexed_operand_with_no_base_is_no_register` (name it for the behaviour, not the crash):
  - `lea eax, [rcx*4 + 7]; ret` (Visual C++ 2017's bytes), read with `scratch_pe.read_pe` and
    `scratch_pe.analyse(pe, [])`, twice: with a `.pdata` entry (assert `pdata_extents` lists it, so it goes through
    `:1267`), and without one (the sweep's `:1391`). Each is one 8-byte function at `X64_BASE + 0x1000`.
  - The case where `taken` is not empty when the no-base operand comes: `lea rax, [rip + 9]; mov ecx, [rax*4]; ret`,
    then `int3` and a `ret` at the lea's address (`0x1010`). Here rax holds the lea's address and is used as an index,
    not a base, so the read doesn't go through it; the address stays a function's start, as an address that's taken
    and never read through does: functions `(0x1000, 0xF)` and `(0x1010, 1)`. (`mov eax, [rax*4]` on its own adds
    nothing to the first program: it goes through the same branch with `taken` empty.)
  - All three crash with the `TypeError` without the fix.

Then ruff and the full suite, as 00-README.md says. The PC tests that need a real game or Ghidra skip where they
aren't installed; this one needs neither.

## Commit and PR

- Branch `fix/x64-whole-register-crash` from `upstream/main` (`a7b46a0` or later).
- Suggested title: `A 64-bit PC game with an indexed operand that has no base imports again` (so the squash-merge
  subject says what users get).
- `COMMIT.txt`'s body: what a no-base operand is (and that compilers use it for arithmetic), why capstone names it
  `None`, and that the import ended in the generic "That's a bug" message instead of a project. Give a count of a
  real game's instructions only if its source is found.
- `PR.md`: "What it fixes or adds" is the import crash; "Tests" names the new test and says it fails with a `TypeError`
  without the change; No `Not in this PR` section needed unless review finds one.
