# Fix 02: Wii games with modules can't be started: dtk stops at a module, and the linker at `.sbss10`

Severity: medium-high (a Wii game with modules can't be started). Read 00-README.md first for setup, tests and the deliverables.
Line numbers here are at `33510fe` (upstream/main on 2026-12-22). Found while testing brief 92, which doesn't cause it.
Branch: `fix/wii-import-modules-and-small-data`.

Ask the user what to test with. This repository is public: write no game's name, id, module names or counts here, in tests, in
commits or in the PR.

**On a Mac, use a toolchains folder without a space in its path, or brief 98's bug comes first:** make a symlink to the default
one and set `DECOMPNET_TOOLCHAINS` to it.

## The problems

All in `create`'s repair loop (`src/decompnet/consoles/gc_wii/scratch.py`, near :895).

**1. A module dtk can't read stops the import.** dtk's first analysis works. After `_unique_sections` (:525) names some sections,
dtk analyses again, and stops:

    Failed: While loading object '<module>.rel'
    Caused by:
        0: While fetching jump table entries starting at <section>:<address>
        1: Invalid jump table entry <value> at <section>:<address>
        2: Use of ObjSections::at_address in relocatable object

The loop has a repair for a module dtk can't analyse, `_drop_module` (:776): it leaves the module out. But it looks for
`Failed: ... module <name>`, and this message says `While loading object '<module>.rel'`. Seen twice, with one bad
module each time.

Leaving it out may be the wrong repair here. The first analysis got through, and the second one reads back the `symbols.txt`
and `splits.txt` the first one wrote. The first may have written down a jump table that isn't one. Then
correcting that line keeps the module. Brief 91 is about the same pattern (one analysis works, reading it back doesn't), so
read it first.

**2. The program's `.sbss` gets the wrong name.** A Wii program has two such sections: `.sbss` after `.sdata`, and `.sbss2`
after `.sdata2`. dtk calls both `.sbss`. `_unique_in` keeps the usual name on the last one and calls the first `.sbss10`.
The linker then refuses:

    Related small data sections must be contiguous and in the proper order in the linker command file.
    Should have '.sdata' and then '.sbss'.

The first is `.sbss` and the last `.sbss2`. (`dtk dol info` calls the last one `.bss2`.)

**3. One module has four `.rodata` sections**, named `.rodata1` to `.rodata3` and `.rodata`. dtk warns `Unknown section .rodata3`,
and the module's link fails. Its linker message wasn't read.

## What was tried

A prototype (`repro/wii_import_repairs.py`) made `_drop_module` take the message in 1 as well, and gave the two sections in 2 their right
names:

- A `main.dol` alone: starts (it's taken for a GameCube program). `rename_symbol` and `split_file` keep it byte for byte.
- The same program with its modules: gets past 1 and 2, then stops at 3.
- Another program with modules: the bad one is left out, and it starts. A function compiles and is compared, and `rename_symbol` works. `split_file` was refused once: "the game didn't build identically". Not looked at.

## What the PR does

1. The names in 2, for a program only. A module has no small data.
2. The repair in 1: find what is wrong in the files dtk wrote. Correct that if it's one line, else leave the module out.
3. Problem 3, once its cause is known. If it's a different kind of problem, stop and report: it's another brief.

dtk is pinned at v1.8.4. v1.9.1 (2026-11-15) fixes a cyclic link order. Try it on both before writing any repair, as
brief 91 may need it too. If it fixes 1, updating it is the better fix.

## Tests

In `tests/test_gc.py` or beside the tests of the other repairs, with files made by hand:

- Sections `.sdata .sbss .sdata2 .sbss`: named `.sdata .sbss .sdata2 .sbss2`. A program with two `.rodata` is named as today.
- dtk's message in 1 is repaired. A message naming `main.dol` isn't taken for a module.
- Both programs start with their modules, and one function in each compiles and is compared.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
