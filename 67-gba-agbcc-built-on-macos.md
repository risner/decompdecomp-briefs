# Fix 67: GBA games compile on a Mac: agbcc is built from pret's source there

Severity: high. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `19328fd`
(1.0.11-alpha.3, main on 2026-12-10). Branch: `feat/agbcc-built-on-macos`.

## Why

On a Mac, a GBA project says "agbcc has no build for this computer yet. Pick another compiler in this project's
Settings." and nothing compiles: no autopilot, permuter, Deep permuter, agents or export. agbcc's only download is
pret's Linux release (`src/decompnet/toolchains.toml:963-979`, `platforms = ["linux-x86_64"]`, commented "the
release has no macOS build"), and agbcc isn't marked `linux_vm = true`, so the Mac's Linux runner doesn't run it
either (`src/decompnet/toolchains.py:105-108`, `via_vm`). The banner is `src/decompnet/app/static/js/project.js:375`,
shown when `Toolchain.supported` is False (`toolchains.py:113-116`). Found in brief 63's live run.

pret's agbcc builds on a Mac: their CI does it (`.github/workflows/build.yml:50-63` at pret/agbcc `da598c1`), and
brief 66 asks them to publish that build. Until they do, decompdecomp builds it on the user's Mac at install time,
as it already does for GCC 2.6.3 for PlayStation (`toolchains.toml:104-114`, `build = "psx-gcc-2.6.3"`;
`toolchains.py:787`, `_build_psx_gcc_263`).

What was found while writing this brief (check each):

- decompdecomp uses only agbcc's `bin/agbcc` and `include/` (`toolchains.toml:971-975`): `lib/` (libgcc.a, libc.a)
  isn't used by the judge, the export (`consoles/gba/export_build.py`) or the demo (`projects/demo-gba/build.py`).
- `make -C gcc -j1` in pret's source builds `agbcc` in about 10 seconds, with no ARM binutils. `-j2` fails (a race
  on the generated `genrtl.h`), which is why pret's `build.sh` uses `-j1` (`da598c1`, "Avoid multithreaded make").
- The headers come from the source tree: pret's `install.sh` copies `libc/include` and `ginclude/*` into `include/`.
- Built from source on Linux at `da598c1`, agbcc gave byte-identical assembly to pret's released binary for a test
  file. Brief 63's live run did the same comparison on the user's Mac
  (`~/tmp/decomp-PC/prs/63-database-reads-and-syncs-for-busy-projects/agbcc-check-macos.s` against
  `agbcc-check-linux.s`): ask the user for the result.

## What the PR does

1. **A macOS part for `[agbcc]`** (`toolchains.toml:963-979`), like `gcc-2.6.3-psx`'s (`toolchains.toml:104-114`):
   `platforms = ["macos-arm64", "macos-x86_64"]`, `url` = pret/agbcc's source at a pinned commit
   (`https://codeload.github.com/pret/agbcc/tar.gz/<commit>`, the same form as `patches_url` at
   `toolchains.toml:109`), its `sha256`, and `build = "agbcc"`. Pin `da598c1d918402c42c0c0d7128ba14567f3175e9`, the
   commit pret's current `agbcc.tar.gz` was built from (its files are dated 2026-01-20; the `release` tag itself
   still names `bfa92a1`). Correct `source = "pret/agbcc release (2023-09-03)"` (`toolchains.toml:969`) while there:
   the download it pins was built on 2026-01-20.
2. **`_build_agbcc(archive, dest, part, log)`** in `toolchains.py`, beside `_build_psx_gcc_263` (`:787`), called
   from the `build` dispatch (`:655-660`). It needs only Xcode's clang and make (the same check and message as
   `:793-797`). It extracts the source into a temporary folder and runs, with `-j1`:
   `make -C gcc old` (then moves `gcc/old_agbcc` out), `make -C gcc clean`, `make -C gcc` (`gcc/agbcc`). It installs
   `bin/agbcc` and `bin/old_agbcc`, and `include/` from `libc/include` and `ginclude/*` as `install.sh` does. A
   failed build raises a ToolchainError with the end of make's output.
   - `old_agbcc`: nothing selects it yet (brief 61), but building it is one more `make`, and 61 needs it on Macs too.
   - `agbcc_arm`: `build.sh` configures it with `--host=i386-linux-gnu`. Find out whether it builds on a Mac; if
     not, leave it out and say so in `PR.md` (the console lists only `agbcc`, `consoles/gba/__init__.py:44`).
3. **CI installs it on the Macs**, so the GBA demo's tests run there: add `agbcc`, `arm-gnu` and `luvdis` (the
   console's `demo_tools`, `consoles/gba/__init__.py:53`) to the macOS job's install list
   (`.github/workflows/check.yml:63-66`).
4. **Docs**: wherever GBA is listed with its platforms or setup (README.md:124, docs/GUIDE.md:208, ROADMAP.md's
   "Game Boy Advance from your own copy" at :747-768), say that on a Mac agbcc is built at install time and needs
   Xcode's command-line tools (README already asks for them for some Mac tools).

## Tests

- `tests/test_macos.py`, like `test_early_ps1_compiler_builds_natively_on_macs` (`:277-284`): on `macos-arm64` and
  `macos-x86_64`, agbcc is `supported`, has one part with `build == "agbcc"` and a 64-character sha256, and its Linux
  part is unchanged. It fails without this change.
- `_build_agbcc` with `subprocess.run` faked: the three `make` calls in order with `-j1`, the files it installs, and
  the error when Xcode's tools are missing.
- On the user's Mac (it's arm64): `uv run python -c "from decompnet import toolchains; toolchains.install('agbcc')"`
  builds and installs it. Then `uv run pytest -q -rsfE tests/test_consoles.py -k gba` runs the GBA demo
  (import, drafts, matching C scores zero, the game rebuilds byte for byte) instead of skipping. That's the check
  that the Mac build matches: the demo's matched C must still match.
- AGENTS.md ("Check every feature on the console you touch"): on the user's Mac, import a GBA ROM (the user has
  `~/tmp/pr395/rom.gba`), let the autopilot run, try the permuter and a Deep permuter search, and export, in a
  `DECOMP_HOME` of its own (brief 63's `do.sh` shows how). Say what was run in `PR.md`.

## Not in this PR

- Downloading pret's macOS archive in place of the build, once brief 66 is merged: a later, smaller PR.
- **The Linux download's pin can break.** pret's deploy replaces `agbcc.tar.gz` on every push to master, so the
  sha256 pinned at `toolchains.toml:978` stops matching the next time pret merges anything (brief 66's PR included).
  Ask in `PR.md` whether Linux and Windows should also build from this pinned source, or whether decompdecomp should
  host its own copy. Don't change the Linux part here.
- old_agbcc and agbcc_arm as selectable compilers (brief 61). The Linux runner route for agbcc: not needed once this
  is in.
