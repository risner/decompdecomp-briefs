# Import 62: wrong function extents at import — root cause and repair

Severity: high. Read 00-README.md first for the matching loop and who runs what.

State: written 2026-12-12 from RetroReversing's fork; the first sub-type below was reproduced on main on 2026-12-14
("Reproduced on main"). Line numbers there are at main `19328fd`. The agent writes the finding and procedure; the
user performs the data edits.

## Root cause

The wrong extents were present in the baseline, not introduced by a later migration. In the original project many
of these functions were best attempts scoring 100–1000, never matches. The defect originates in the initial
port/import: the GBA splitter records a function's end at the return instruction and excludes its own trailing
literal pool and alignment pad. The pool bytes are then either left outside the declared extent — so the compiled
object emits its own pool and can never match — or misclassified as tiny separate entries.

Two sub-types matter:

- A function start placed **on a literal-pool word** rather than at the real prologue 2–4 bytes later. The declared
  function begins with the halfwords of another function's constant; agents read them as linker leftovers or a
  non-standard calling convention and set the entry aside. Correcting the address made most such cases match.
- A large function declared as a **four-byte prologue stub** with its entire body unlisted, or a jump-table
  dispatcher ending at an indirect jump with its table and case code split into large "functions".

## Result of the repairs

Over one project session:

| Metric | Baseline | After | Delta |
|---|---:|---:|---:|
| Matched functions | 3,894 | 4,137 | +243 |
| Set aside | 368 | 317 | −51 |
| Layout entries | 4,551 | 4,797 | +246 |

A large share of new matches was directly attributable to three boundary cuts, 30+ extent extensions, one
compiler-profile correction, seven source restorations, six re-point pairs, two jump-table/data splits, three
recovered prologue stubs and numerous phantom deletions. Many agent notes had blamed terminal compiler walls; the
corrected bytes matched within 4–45 attempts.

## Procedure used

1. Confirm the proposed end from **ROM bytes**, not from agent notes: some notes contain typo'd addresses.
2. Ownership check: trailing bytes must be referenced by the function's own code (pc-relative load into the pool)
   or be the next function's prologue. A return instruction at the proposed end means the report is cutting off the
   function's own return — do not apply it.
3. Back up the project's data file and DB to `backups/` on real disk, not a small tmpfs.
4. In one transaction: extend size/instruction count/target, delete the pool phantom row, claim and symbol, update
   the symbol size; mirror the layout change in the manifest. For source restores, set the best-source digest and
   restore the saved C file.
5. Validate with the app's manifest validator; a first failure may be transient while a phantom's draft moves.
6. For a re-point, set the neighbour's address, offsets, size, count and target from the ROM at the real prologue,
   update its symbol and manifest entry, and keep the same end address. Check no other function starts inside.
7. For a missing function, close the app first: find the start from pointer/call evidence, derive the extent with the
   GBA splitter's `function_at`, reject any range containing a literal owned by an existing function, then insert
   the row, symbol, target and disassembly. Prepend the names to the priority list in both DB and manifest.
8. Let agents recompile. Do not edit the manifest while the app holds a DB lock without checking; batch work is
   safer with the app closed, backed up and validated, then restarted.

## Checks

- `function_at` is conservative (first return, ignores trailing pools) and under-reports verified extents; do not
  re-flag those as truncations.
- A cut-short extent that excludes the function's own `bx` is always wrong.

## Reproduced on main (2026-12-14, brief 67's feature run)

On main's splitter (#395 and #397 don't touch `consoles/gba/split.py`), with a real game: 17 functions start on the
previous function's literal-pool word, with that function's real code after it. luvdis names the pool word as a
start. Main's splitter takes a function's trailing pool (`consoles/gba/split.py:204-206`), but drops a start on a pool
word only when no code follows it, so the function has size 0 (`:207-211`, #297). The function before then loads
its constant from a label in another file, which `as` can't encode, so the export's rebuild stops at the first one:
`asm/sub_08007470.s:123: Error: invalid offset, value too big (0xFFFFFFFFFFFFFFFC)`
for `ldr r2, sub_080075D8 @ =0x08671BD0` (`sub_080075D8`'s first word is 0x08671BD0; its code starts at
0x080075DC). The first sub-type above, then, is main's too, and a fix belongs in the splitter (and the export can't
check a game's rebuild until it's fixed).

Test case: `~/tmp/pr397/feature/app-home/` (the project, and `source/` as exported). In the export, every case is
a pc-relative load from a function's name: `grep -nE "ldr r[0-7], sub_[0-9A-F]{8}" asm/*.s`.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify these claims, question the
assumptions and challenge or correct them wherever they may be wrong.
