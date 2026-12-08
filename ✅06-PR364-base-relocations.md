# Fix 06: numbers in the image's address range become relocations; base relocations are never read

Severity: medium. Read 00-README.md first for setup, tests and the deliverable.

## Background

The PC analysis turns each function's references into relocations, so the delinked target object matches whatever
names the C uses. On 32-bit x86 it guesses which immediates and displacements are addresses: anything inside
`[image_base, image_base + image_size)`. Programs built without relocations (most games before 2005) leave no
other choice. But every DLL, and many exes from 2005 on, carry a base relocation table (`.reloc`) that lists the
exact location of every absolute address in the image.

## Files

- `src/decompnet/consoles/pc/scratch.py`
  - `_relocations` (:1565-1603): the x86 guess: displacements (:1594-1596) and immediates (:1597-1600), excluding
    masks (`_MASKS`, :1449) and values inside another function's code (`_mid_code`, :1452-1458, whose docstring says
    objdiff sees a mismatch when only one side has a relocation).
  - `_relocations_x64` (:1606-1651): x64's are mostly rip-relative and exact; its ADDR32/ADDR64 cases (:1641-1647)
    guess the same way.
  - `PE.directory` (:169-172), `BASE_RELOCATIONS = 5` (:207), `find_modules` (:805-814, already requires base
    relocations for a DLL it moves), `analyse` (:1461-1525), `join` (:1679-1691) and `cut` (:2100-2105), which
    re-run `_relocations`.
- `src/decompnet/consoles/pc/project_template/tools/delink.py`: `rebase` (:93-123) already parses the base
  relocation blocks (HIGHLOW, DIR64); `scratch.rebase` (:697-698) loads it.
- `src/decompnet/forks/objdiff.py:24`: `functionRelocDiffs: "none"` (relocation *targets* aren't compared, but a
  relocation on one side only still differs).

## The problem

Repro (`repro/repro_analysis.py`, case 6): `cmp eax, 0x00402000; ret` in a program whose image covers 0x402000:

```
relocs [(1, 6, '_D_00402000', 0)]
```
Any constant that happens to fall in the image range (a size, a flag, a count above 4 MB) becomes `_D_<value>`, so
C that writes the number can't match in objdiff. The opposite also happens: a real address the heuristics exclude
(a mask-like instruction on an address, a value inside another function) gets no relocation, and C that names it
can't match.

## What the fix should do

- Read the program's base relocations once (a helper returning the set of absolute addresses of HIGHLOW fields on
  x86, DIR64 on x64; reuse or mirror delink.py's parsing, but analyse has the `PE` object with `read`).
- When the program has them (`pe.directory(BASE_RELOCATIONS)[1]` non-zero and not stripped), `_relocations` makes a
  DIR32 (x86) / ADDR32 or ADDR64 (x64) relocation exactly for the fields listed there, and none for other
  immediates/displacements. Calls/jumps (REL32) and jump-table handling stay as they are.
- Without base relocations, keep today's heuristics unchanged.
- A DLL that `find_modules` moved was rebased with its relocations applied: the table's locations don't change, so
  the set still applies (check this with a moved-DLL test).
- Think about existing projects: this changes functions.json's relocations, so it would reach a project only by
  Reimport (`reanalyse_program`) or a new on_start analysis step. Say which you chose; adding a step means bumping
  `WindowsPC.ANALYSIS` in `consoles/pc/__init__.py:88-102` and keeping the rebuild check identical.

## Tests to add

- A tiny 32-bit program with a `.reloc` section listing only a real address: `mov eax, [0x403000]` gets a
  relocation, `cmp eax, 0x00402000` doesn't. (`_tiny_exe` has one section; extend it or write a helper that adds a
  second section and the data directory; the base relocations directory is at optional header + 136, see
  delink.py:32.)
- The same program without `.reloc`: today's behaviour (both get relocations).
- An x64 case if you change `_relocations_x64`.
- Rebuild still identical for the demo-style tests (`grep -n check_code\|rebuild tests/test_pc.py`).

## Related PRs

PR 237 and PR 196 (open) both edit `_relocations`; PRs 302, 342 and 343 (merged) changed `analyse`. Read their changes
to these functions first.
