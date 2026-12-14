# App gap 61: the older GBA compiler is not selectable upstream

Severity: high. Read 00-README.md first for the matching loop and what gets delivered.

State: written 2026-12-12; upstream fork checked 2026-12-12. Compiler names and struct offsets recovered from assembly are not game data.

## Background

A large cluster of functions late in the ROM belongs to a prebuilt sound engine that ships with the platform SDK.
It was built with the older compiler, `old_agbcc`, not the project's newer `agbcc` — the same split other open-source
GBA projects make, where the sound object is compiled with the old compiler specifically.

## Upstream status (checked 2026-12-12)

- `risner/decompdecomp` main at `19328fd` lists only `agbcc` in `src/decompnet/consoles/gba/__init__.py`. Its module
  docstring still says `old_agbcc`/`agbcc_arm` are not yet selectable compilers.
- `ROADMAP.md` says the same: agbcc's release contains the other builds, but the console lists only `agbcc`;
  per-file selection and compiler-map/range work are MIPS only.
- `src/decompnet/toolchains.toml` has one GBA compiler entry, `[agbcc]`. `old_agbcc` and `agbcc_arm` occur only in
  its description; `agbcp` is absent.
- `kits/owncompiler.py` generates IDs like `agbcc-own-<8-hex-digest>` from a user's own copy of the pinned `agbcc`
  pack. `kits/__init__.py:own_compiler()` resolves those generated IDs. That mechanism does not provide
  `old_agbcc`, `agbcc_arm` or `agbcp`.
- The local app's five names (`agbcc`, `old_agbcc`, `agbcc_arm`, `agbcp`, `agbcc-own-...`) are not explained by the
  published fork; the local installation, a patch or a project configuration must be supplying them. That doubt is
  enough to keep this brief as an app gap: a stock-looking setup cannot be assumed to contain the older compiler.
  Retire it if a future app release or documented setup makes the compiler reliably selectable.

## Evidence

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
2. Discriminator: for nonvolatile constant read-modify-write and bit tests, the old compiler materialises the
   constant before loading memory, while the newer one loads first. The prologue-bugfix flag on the newer compiler
   emulates the old leaf prologue, but not this ordering. The old compiler rejects that flag.
3. Where the app exposes it, try `try_compiler` with `old_agbcc` first; only apply function-only. If it is not
   listed, fix the app/setup before changing C. A non-match does not retire the family — the ROM's library revision
   may be older or newer than the one compared against.

## Checks

- Cross-check a claimed old-compiler match against the ROM bytes at the function's own address, not just against
  another project's source.
- Do not generalise the compiler choice to neighbours: most functions in the same address range are game code built
  with the default profile.

## PR #395 and the other agbcc briefs (2026-12-14)

- PR #395 (fork branch `feat/gba-old-agbcc`, `a9402bb`) adds `[old_agbcc]` as its own toolchain, from pret's Linux
  release (`toolchains.toml:983-1000`), and the console's `old_agbcc` compiler. It's Linux (and WSL) only.
- **Status: draft, not being worked. No agent is needed now:** brief 67 (PR #397, rework `f92bf0b` on
  `feat/agbcc-built-on-macos`) is stacked on #395 and gives `[old_agbcc]` a macOS build from pret's pinned source,
  with brief 68's fix. Nothing in #395 has to change for that.
- #397 changes two things in #395's code:
  1. **`[old_agbcc]`'s `source` date.** At `a9402bb`, `toolchains.toml:989` says `"pret/agbcc release (2023-09-03)"`
     (as `[agbcc]`'s `:969` does on main), but the pinned release was built 2026-01-20. #397 corrects both
     (`toolchains.toml:969` and `:999` at `f92bf0b`).
  2. **#395's test** `tests/test_gba.py:182` (`test_old_agbcc_comes_from_agbccs_own_release_and_can_be_picked`)
     compares the two toolchains' parts without `keep` (`:187`); #397 compares them without `keep` and `program`
     (`:187-189` at `f92bf0b`), since each part there names the program a Mac builds.
- **If #395 is reworked:** fix `[old_agbcc]`'s date to 2026-01-20 there too, as a new commit. Both sides then change
  that line to the same text, so #397's rebase doesn't conflict. If the rework changes the test at `:182`, tell brief
  67 (#397), whose change to that test has to follow it.
- `agbcc_arm` stays out of #395 and #397: brief 69 (its run-to-run `double` bug in pret first).

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify these claims, question the
assumptions and challenge or correct them wherever they may be wrong.
