# App gap 61: the older GBA compiler is not selectable upstream

Severity: high. Read 00-README.md first for where the work happens and what gets delivered.

State: written 2026-12-12; upstream fork checked 2026-12-12. Reviewed against PR #395, pret/agbcc and pret's
projects on 2026-12-14 (corrections below); rework of #395 prepared the same day. Compiler names and struct offsets
recovered from assembly are not game data.

Line numbers here are at `19328fd` (main), `a9402bb` (PR #395) and `f92bf0b` (PR #397), as each says. upstream/main
was still `19328fd` on 2026-12-14.

## Status (2026-12-18): done

PR #395 was approved by n-delic on 2026-12-18 and squash-merged the same day as `f735251`. Its review had no
follow-ups. #397 (brief 67) still carries this PR's pre-squash commit (`c643b6b`) and has to be rebased onto main.
The sections below are as they stood before the merge.

## Review fixes (2026-12-15): pushed, waiting for the second review

Amended into #395's one commit, now `c643b6b` (work folder `~/tmp/pr395`: `61-old-agbcc-library-3.diff`,
`COMMIT4.txt`, `PR4.md`, `review-reply.md`, `do4.sh`; the reply is issuecomment-7746917815). Line numbers below are
at `c643b6b`.

- `ROADMAP.md:43-44` and `:47`: the GBA column says ✓ for compiler ranges and suggestions, `search_flags`, and range
  checks ("the judge only"). Run on `projects/demo-gba` (`demo-gba-search-flags-suggest.log`,
  `demo-gba-range-check.log`, scripts in `repro/`): with the project set to `old_agbcc`, an `agbcc` range suggested
  from `player_take_damage` was confirmed by 7 neighbouring functions. Only the compiler map is MIPS-only.
  `:756-763` says so; `:764-765` names `old_agbcc` in the permuter note.
- `site/public/index.html:201`: "agbcc or old_agbcc", one compiler per function or address range.
- Found by running `search_flags`: both compilers fell under GCC's flags and refuse `-fno-schedule-insns` and `-G`
  ("Invalid option"), so one variant was always dropped and agents were offered `-G0`/`-G8`. Each now has its own
  flags (`app/engine/compilers.py:21-32`): `-O1`/`-O2`/`-O3`/`-Os`, `-fno-strength-reduce`, and on agbcc
  `-fprologue-bugfix`. Tests `tests/test_gba.py:229-262` fail without it.
- `PR4.md`: the Mac results (75 passed, 19 skipped; 2394 passed, 167 skipped) and Linux's with the real compilers
  (87 passed, 7 skipped; 2093 passed, 460 skipped); the Intel line is gone (#399 merged).
- CI: every check passes. `check / windows` failed once in `test_forks.py` on a race in main's Windows stop,
  unrelated to this PR (reported as an issue: `~/tmp/pr395/issue-windows-build-escapes-job-2.md`), and passed when
  re-run.
- #397 rebased onto it (`4f8342b`).

## Review (2026-12-15): changes requested

n-delic reviewed #395 at `cef8f8b` (the rework below, pushed as one commit). The code, tests and guide are fine
(ruff and `tests/test_gba.py`, `tests/test_kits.py` pass on Windows, agbcc tests skipped there). Two items from
AGENTS.md's checklist must be done before merge:

1. **ROADMAP.md's "What works where" table.** `ROADMAP.md:756-758` says `try_compiler`, `search_flags`, the compiler
   comparison and suggestions can give a function or range `old_agbcc`, but the GBA column still says `—` on
   `:43` ("Compiler ranges and suggestions") and `:44` ("Flag search (`search_flags`)"). Run `search_flags` and
   `suggest` / range suggestions on `projects/demo-gba` (AGENTS.md asks for them beside `try_compiler` and the
   export), then make rows 43-44 say what those runs show. They need agbcc and old_agbcc: Linux with pret's release,
   or the Mac on #397's branch (which holds #395's commit and builds both).
2. **`site/public/index.html:201`**, the GBA card's "Built by" line, names only `agbcc`. AGENTS.md has the site
   change in the same PR when a console's compilers change: name `old_agbcc` too.

Non-blocking, do them in the same commit:
- `ROADMAP.md:761`: "(`agbcc` now maps to GCC's weights...)" should mention `old_agbcc` (`app/permute.py:66` maps
  it too).
- The PR body still has the `MAC-SMALL-RESULT` / `MAC-FULL-RESULT` placeholders: fill them or remove those lines
  (`gh pr edit 395 --body-file`).

The fix is amended into #395's one commit and force-pushed; then #397 rebases onto it (brief 67). #395 merges into
main (`85bf3e2`) without conflicts.

## Background

A large cluster of functions late in the ROM belongs to a prebuilt sound engine that ships with the platform SDK.
It was built with the older compiler, `old_agbcc`, not the project's newer `agbcc`: the same split pret's GBA
projects make. pokeemerald, pokefirered and pokeruby all build `m4a.o` (the sound engine) with
`tools/agbcc/bin/old_agbcc` and their default flags (`-mthumb-interwork ... -O2`).

pret's projects use `old_agbcc` for more than the sound engine, with other flags: the debug print library
(`isagbprn.o` in pokefirered, `libisagbprn.o` in pokeruby) with `-mthumb-interwork` and no `-O`, and pokeemerald's
`libc.o` with `-O2` alone. pret/agbcc's own `gcc/Makefile:65` calls the old build the one "used for building
libgcc".

## Upstream status (checked 2026-12-12; rechecked 2026-12-14)

- decompdecomp's main at `19328fd` (risner/decompdecomp's and n-delic's) lists only `agbcc` in
  `src/decompnet/consoles/gba/__init__.py`. Its module docstring (`:19`) still says `old_agbcc`/`agbcc_arm` are not
  yet selectable compilers.
- `ROADMAP.md` says the same: agbcc's release contains the other builds, but the console lists only `agbcc`;
  per-file selection and compiler-map/range work are MIPS only.
- `src/decompnet/toolchains.toml` has one GBA compiler entry, `[agbcc]` (`:963`). `old_agbcc` and `agbcc_arm` occur
  only in its description (`:970`).
- `agbcp` is not in decompdecomp, and not in pret/agbcc either: pret's release archive holds `bin/agbcc`,
  `bin/old_agbcc`, `bin/agbcc_arm` and `include/`, and pret's source at `da598c1` (its `build.sh`, `install.sh`)
  builds only those three.
- `kits/owncompiler.py` generates IDs like `agbcc-own-<8-hex-digest>` from a user's own copy of the pinned `agbcc`
  pack. `kits/__init__.py:172` (`own_compiler()`) resolves those generated IDs. On main that mechanism does not
  provide `old_agbcc`, `agbcc_arm` or `agbcp`. With #395, `old_agbcc` is one of the kit's packs too: a folder
  holding only `bin/old_agbcc` is offered as `old_agbcc-own-<digest>`. A folder holding both programs (a pret
  build's `tools/agbcc`) is still read as agbcc only (`kits/owncompiler.py:91-93` takes the first program when the
  folder names no version).
- The local app's five names (`agbcc`, `old_agbcc`, `agbcc_arm`, `agbcp`, `agbcc-own-...`) are not explained by the
  published fork, and `agbcp` not by pret either; the local installation, a patch, another fork (RetroReversing's)
  or a project configuration must be supplying them. That doubt is enough to keep this brief as an app gap until
  #395 merges: a stock-looking setup cannot be assumed to contain the older compiler. Retire it once #395 (and #397,
  for Macs) are merged.

## Evidence

From the reporter's game; not reproduced here (it needs the game):

- Offline byte comparisons of upstream library C compiled with a local old compiler found several functions
  byte-identical that were stuck at 10–210 under the project compiler. A tempo-control routine was 40/40 bytes
  identical; a modulation-clear routine 30/30; two player-state routines identical without any prologue flag.
- In-app results differ from offline results for some functions: one floors at 235 in-app, another at 340, with a
  diagnostic 100 under `old_agbcc -O1` where the only remaining difference is one dead zero-materialisation the
  available builds eliminate. Verify per function in the app.
- Five functions matched in-app under `old_agbcc`: two struct-field loads, a player-state setter, a modulation
  setter (which needed two assignment orders swapped) and an `-Os` case. The last was blocked because a diagnostic
  trial had already recorded a score of 0 without setting matched status; see brief 64.
- A function-only profile suggestion is the supported path. The local app exposes `old_agbcc` alongside `agbcc_arm`
  and `agbcp` for this platform, but that exposure is local-only, not in the fork's published `main`.

## What to find out

1. Identify the library from struct offsets and a distinctive magic constant before assuming a compiler difference.
   Known offsets for the sound player include a status field, three tempo fields, fade fields and an ident field;
   the track has flags, modulation depth and modulation time fields.
2. Discriminator (confirmed 2026-12-14 with pret's release, `-mthumb-interwork -O2`): for nonvolatile constant
   read-modify-write and bit tests (`|=`, `&`, `&= ~`), the old compiler materialises the constant before loading
   memory, while the newer one loads first. `-fprologue-bugfix` on the newer compiler gives the old compiler's
   prologue (a function that branches but calls nothing loses its `push {lr}` … `pop {r1}; bx r1`), but not this
   ordering: in pret/agbcc's `gcc/thumb.c:719-725`, `far_jump_used_p` is where the flag acts, and the old compiler
   (built with `-DOLD_COMPILER`) always takes the flag's path. The old compiler rejects the flag ("Invalid option",
   exit 1). The other `OLD_COMPILER` differences in pret's source are in `function.c:6136` (`use_return_register`),
   `thumb.c:1543` (`s_register_operand`), `loop.c:7207` and `unroll.c`.
3. Where the app exposes it, try `try_compiler` with `old_agbcc` first; only apply function-only. If it is not
   listed, fix the app/setup before changing C. For the debug print library or libc, give `try_compiler` pret's
   flags for them too (above). A non-match does not retire the family — the ROM's library revision may be older or
   newer than the one compared against.

## Checks

- Cross-check a claimed old-compiler match against the ROM bytes at the function's own address, not just against
  another project's source.
- Do not generalise the compiler choice to neighbours: most functions in the same address range are game code built
  with the default profile.

## PR #395 and the other agbcc briefs (2026-12-14)

- PR #395 (fork branch `feat/gba-old-agbcc`, `a9402bb`, draft, on `19328fd`) adds `[old_agbcc]` as its own
  toolchain, from pret's Linux release (`toolchains.toml:981-1000`; the table starts at `:983`), and the console's
  `old_agbcc` compiler (`consoles/gba/__init__.py:49`). It's Linux (and WSL) only. CI: every check passes but
  `check / macos (macos-15-intel)` (fixed by #399). CI and Macs skip its compile and export tests (no agbcc there);
  they passed on Linux with the real compilers (2026-12-14).
- **Status: draft. Not needed for #397:** brief 67 (PR #397, rework `f92bf0b` on `feat/agbcc-built-on-macos`) is
  stacked on #395 and gives `[old_agbcc]` a macOS build from pret's pinned source, with brief 68's fix. Nothing in
  #395 has to change for that.
- #397 changes these things in #395's code:
  1. **`[old_agbcc]`'s `source` date.** At `a9402bb`, `toolchains.toml:989` says `"pret/agbcc release (2023-09-03)"`
     (as `[agbcc]`'s `:969` does on main). 2023-09-03 is when pret's release page was first published; the pinned
     archive (sha256 `bcf0197e…`) was rebuilt 2026-01-20 from pret's `da598c1`. #397 corrects both lines
     (`toolchains.toml:969` and `:999` at `f92bf0b`).
  2. **#395's test** `tests/test_gba.py:182` (`test_old_agbcc_comes_from_agbccs_own_release_and_can_be_picked`)
     compares the two toolchains' parts without `keep` (`:187`); #397 compares them without `keep` and `program`
     (`:187-189` at `f92bf0b`), since each part there names the program a Mac builds, checks those programs
     (`:190`), and reads `old_agbcc`'s `keep` from `parts[1]` (`:191`).
  3. **`tests/test_kits.py:532`**, a test #395 doesn't touch but that crashes (PS4 has no `fixed_compilers`)
     wherever agbcc is installed: #397 makes it skip consoles without them.
- **Rework prepared (2026-12-14)**, amended into #395's one commit `a9402bb` and pushed with `--force-with-lease`
  (work folder `~/tmp/pr395`: `61-old-agbcc-library-2.diff`, `COMMIT3.txt` (the whole PR's message), `PR2.md`,
  `do3.sh`; `do2.sh` and `COMMIT2.txt` were for a second commit instead, and are superseded):
  - `[old_agbcc]`'s date to 2026-01-20, on `:989` only. Changing `[agbcc]`'s `:969` too makes #397's rebase
    conflict in `toolchains.toml` (simulated); changing `:989` alone rebases cleanly, since both sides change that
    line to the same text.
  - `tests/test_kits.py:532`: the same line as #397's, so it drops out of #397's commit. It's needed (with agbcc
    installed, the test's `agbcc` case raises `AttributeError` without it), so brief 67's item about dropping that
    `getattr` if #397's rework makes it unnecessary no longer applies: it's #395's line now.
  - The export keeps `compiler_ranges` in `build.json` (as the MIPS export does), and `build.py`'s `compiler_of`
    picks a function's own compiler, else its range's, else the project's, installing a free compiler on first
    use. Before, a function written in the exported tree after the export, in an `old_agbcc` range, was checked
    and built with `agbcc`; and `build.py` stopped where `old_agbcc` was never installed. The tree's README and
    AGENTS.md no longer say every function is built with agbcc.
  - `guides/agbcc.md`: what `-fprologue-bugfix` does (point 2 above), and pret's other `old_agbcc` libraries and
    their flags.
  - `test_the_export_builds_a_function_with_its_own_compiler` gets an `old_agbcc` case (`entity_collides`, which
    both compilers build the same); the first case only reordered agbcc's flags. The `build.py` unit test covers
    ranges and installs.
  - `PR2.md` replaces the PR body. The first body said `-fprologue-bugfix` changed nothing; it does (point 2).
  - None of this touches #395's test at `:182`, so brief 67 has nothing to follow there. Once the amended commit
    is pushed, #397 moves onto it with `git rebase --onto origin/feat/gba-old-agbcc a9402bb
    feat/agbcc-built-on-macos` (simulated: no conflicts, same files as `f92bf0b` plus the rework; `[agbcc]`'s
    date at `:969` stays #397's).
- `agbcc_arm` stays out of #395 and #397: brief 69 (its run-to-run `double` bug in pret first).
- The pinned sha256 going stale once pret's master moves past `da598c1` (the release archive is rebuilt): brief 70.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify these claims, question the
assumptions and challenge or correct them wherever they may be wrong.
