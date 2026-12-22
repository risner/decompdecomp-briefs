# Fix 42: a PC game built mostly with whole-program optimisation (/GL, /LTCG) is refused; the Xbox's harness could start it

Severity: medium (a whole class of PC games can't be started at all). Read 00-README.md first for setup, tests and the
deliverable. Line numbers here are at `a7b46a0` (main on 2026-12-15). Paths are under
`src/decompnet/consoles/pc/project_template/` unless they start with `src/` or `tests/`. Related: brief 32 (the
Xbox's LTCG wine check) and brief 24 (PR #378, harness compiles' runner and DLL folders) touch the same harness.

**Status: done.** PR #413 was approved by n-delic and merged on 2026-12-22 as `3b56704`. The review's notes are in PR
#439. Briefs 32 and 85 waited for this and can start. The rest of this brief is as it stood before the merge.

## The problem

- `Build.blockers` (`src/decompnet/consoles/pc/scratch.py:515-535`): when more than half a PC game's compiled files
  were built with /GL (`whole_program * 2 > compiled`, :531, counted from the Rich header, `Build.whole_program`
  :448), the import refuses the game: "the linker made their code for the whole program at once, inlining across
  files, so no file's code can be matched on its own". A game with fewer is started, and `cannot_match` (:563-565)
  says its /GL files' functions can't match.
- ROADMAP.md, item E (:801-803): "Find out whether some functions can be judged by compiling their file with /GL and
  linking it with /LTCG against stubs; until then a mostly-/GL game isn't started."
- That's what the Xbox already does. An Xbox game built with LTCG builds its units in harness mode: the unit, a driver
  and stand-ins, compiled with /GL and linked into a DLL by Visual C++'s own linker (`src/decompnet/forks/ltcg.py`:
  `plan` :84-101, `prepare` :66-81; `tools/ltcg.py`: `write_rules` :116-177, `support` :197-215, `link` :223-250;
  standins `src/decompnet/forks/standins.py`). The Xbox is `Xbox(WindowsPC)` and goes through the PC's `create`
  (`plan=` at `scratch.py:3337`). The PC template already has `LTCG` (`KEPT_SETTINGS`, :2856) and `tools/ltcg.py`.

## Decide first

- Does the harness work for a PC game's compilers? The Xbox's are 7.0/7.1 (wibo); PC /GL games are mostly 2005 and
  newer, so 2005-2010 (wibo, but its linker: ROADMAP.md:786 says wibo 1.2.0 doesn't run these compilers' linkers) and
  2017 (wine). Try one harness build per pack on the demo, by hand.
- How much of a real /GL PC game matches in harness mode (the user's own game, read only): a few units, measured.
  If almost nothing does, post the numbers as an issue rather than a PR.

## What the fix should do (if the above holds)

- A PC game that is mostly /GL starts in harness mode as an Xbox LTCG game does: `forks/ltcg.plan` from the PC's
  `create`, with the PC's flags, instead of the refusal at :531-534. The user can say so too (`import_options`, as
  `Xbox.import_options` has, `consoles/xbox/__init__.py:55-58`).
- A game with only some /GL files: those files in harness mode, the rest as today (`cannot_match`'s sentence changes).
- Wine: the linker runs through wine on Linux and macOS (`tools/ltcg.py:230-233`), so brief 32's check applies to PC
  LTCG games too. If 32 isn't merged, say what's left for it.
- ROADMAP.md item E: done or narrowed, in the same PR; docs/GUIDE.md's PC row says /GL games start.

## Tests to add

In `tests/test_ltcg.py` (the Xbox's harness tests are the model: :191, :598, :643) and `tests/test_pc.py`:

- A PC program whose Rich header says mostly /GL: no longer refused; the plan's manifest says `"ltcg": true`.
- One with a few /GL files: started, those files in harness mode, `cannot_match` says what's left.
- The user's choice (on/off) overrides the Rich header.
- On the demo with the packs (skips without them): a harness unit links and its function matches.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
