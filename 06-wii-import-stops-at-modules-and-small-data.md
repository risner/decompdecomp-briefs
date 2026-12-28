# Fix 06: Wii games with modules can't be started: dtk stops at a module, and the linker at `.sbss10`

Severity: medium-high (a Wii game with modules can't be started; nor one GameCube game: problems 4 and 5). Read 00-README.md first for setup, tests and the deliverables.
Line numbers here are at `33510fe` (upstream/main on 2026-12-22). Found while testing brief 92, which doesn't cause it.
Branch: `fix/wii-import-modules-and-small-data`.

Ask the user what to test with. This repository is public: write no game's name, id, module names or counts here, in tests, in
commits or in the PR.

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

Leaving it out is the wrong repair (checked 2026-12-26 on one of the two programs). `_drop_module` then also leaves out every module that needs a
module already left out, round after round: one bad module cost most of that program's modules.

The cause there: dtk takes a table of numbers for a jump table. With no symbol at its address, dtk guesses the table's length and stops at the first entry that isn't
an address (`get_jump_table_entries` in dtk's `src/analysis/mod.rs`). But the first analysis writes a symbol there with the size of all the
numbers (`type:object size:0x... data:float`). The second one trusts that size, so every entry has to be an address, and it stops.

The repair that worked, in the module's `symbols.txt`: make that symbol end where the bad entry starts (its size is the address in "Invalid jump table entry" minus the
one in "entries starting at"). dtk then loads every module, twice in a row, and gives the rest a symbol of its own. Taking the line or its size out
works once only: dtk writes the size back, and the next analysis stops again.

Not checked: the other program's bad module, where the "entry" is text. If the bad entry is the table's first, the size would be 0, and it needs another way.
The number before the address is the section's place in `splits.txt`, counted from 0. Brief 91 is about the same pattern (one analysis works, reading it back doesn't), so
read it first.

**2. The program's `.sbss` gets the wrong name.** A Wii program has two such sections: `.sbss` after `.sdata`, and `.sbss2`
after `.sdata2`. dtk calls both `.sbss`. `_unique_in` keeps the usual name on the last one and calls the first `.sbss10`.
The linker then refuses:

    Related small data sections must be contiguous and in the proper order in the linker command file.
    Should have '.sdata' and then '.sbss'.

The first is `.sbss` and the last `.sbss2`. (`dtk dol info` calls the last one `.bss2`.)

**3. One module has four `.rodata` sections**, named `.rodata1` to `.rodata3` and `.rodata`. dtk warns `Unknown section .rodata3`,
and the module's link fails. Its linker message wasn't read.

**4. A GameCube program whose exception table dtk doesn't recognise** (found 2026-12-23 while testing brief 89, which doesn't cause it). The first
analysis stops, so there is nothing to repair yet:

    WARN module{name=main}: Failed to locate extab/etabindex: Failed to locate section @ <address>
    Failed: While processing object 'main.dol' (module ID 0)
    Caused by:
        Failed to find extab section

`dtk dol info` shows why: the small section between `.init` and `extabindex`, which should be `extab`, is called `.data2`. `extabindex` has its
name, so dtk looks for its partner. (The last section, `.sdata2`, is called `.data9` too.)

**5. The same program then crashes CodeWarrior's linker.** With 4 worked around, `GC/1.3.2`'s `mwldeppc.exe` ends with code 139 (through wibo, on a
Mac) and prints no message. `_next_linker` goes on to a newer one only after "internal linker error" or a checksum that differs, so
the import stops.

## What was tried

A prototype (`repro/wii_import_repairs.py`) made `_drop_module` take the message in 1 as well, and gave the two sections in 2 their right
names:

- A `main.dol` alone: starts (it's taken for a GameCube program). `rename_symbol` and `split_file` keep it byte for byte.
- The same program with its modules: gets past 1 and 2, then stops at 3.
- Another program with modules: the bad one is left out with most of the others (problem 1), and it starts. A function compiles and is compared, and `rename_symbol` works. `split_file` was refused once: "the game didn't build identically". Not looked at.

- The GameCube program in 4, with a `splits.txt` that names all its sections written before the first analysis:
  - `extab` and `extabindex` by their right names: dtk goes on, then stops at `extabindex symbol ... has mismatched size (0x24, expected 0xC)`.
    It wants one symbol for each 12-byte entry, and its own analysis had made one of three.
  - `extab0` and `extabindex0`, names dtk gives no meaning to: dtk works. The linkers `GC/1.2.5n`, `1.3`, `1.3.2`, `2.0` and `2.6` fail (only
    1.3.2's failure was read). `GC/2.7` links, and the project is made. `main.dol` differs from the original, which the import accepts.
    Tries, matches and header edits then work.

## What the PR does

1. The names in 2, for a program only. A module has no small data.
2. The repair in 1: shorten the symbol, so that the module is kept. Leave a module out only when that can't be done, and say in the import's log how many
   others went with it.
3. Problem 3, once its cause is known: without it, one of the two Wii programs still doesn't start. If it's a different kind of problem, stop and report: it's another brief.
4. Problem 4: name the sections before the analysis when dtk stops at this message. Right names with one symbol for each entry are better than
   made-up ones, if they work: `_declare_function` reads sizes from the section named `extabindex`.
5. Problem 5: a linker that crashes without a message is a reason to try the next one. Find out first whether the crash is wibo's (try the same link on
   Windows) or comes from 4's made-up names.

If 4 and 5 turn out large, make them a PR of their own: they're about GameCube, and share only the repair loop with 1 to 3.

PR #452 (merged 2026-12-27) changed other functions of the same file, `_name_ctors_dtors` among them. #449, merged the same day, makes these consoles build in a copy in the temp folder.

dtk is pinned at v1.8.4. v1.9.1 (2026-11-15) fixes a cyclic link order. Try it on both before writing any repair, as
brief 91 may need it too. If it fixes 1, updating it is the better fix.

## Tests

In `tests/test_gc.py` or beside the tests of the other repairs, with files made by hand:

- Sections `.sdata .sbss .sdata2 .sbss`: named `.sdata .sbss .sdata2 .sbss2`. A program with two `.rodata` is named as today.
- dtk's message in 1 is repaired: the symbol ends at the bad entry, and the module stays in `config.yml`. A message naming `main.dol` isn't taken for a module.
- dtk's message in 4 is repaired, for a program with these sections. A linker that ends with no message but a crash code leads to the next one.
- The GameCube program in 4 starts, and one function compiles and is compared.
- Both Wii programs start with all their modules, and one function in a module of each compiles and is compared. Build each a second time after
  changing its `symbols.txt` (a rename): dtk reads back what it wrote then too.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
