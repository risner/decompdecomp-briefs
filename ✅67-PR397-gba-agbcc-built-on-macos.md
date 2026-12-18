# Fix 67: GBA games compile on a Mac: agbcc and old_agbcc are built from pret's source there

Severity: high. Read 00-README.md first for setup, tests and the deliverables. This brief is the **rework** of PR #397
(fork branch `feat/agbcc-built-on-macos`, head `f674655`: commits `5818367` and `f674655`). Line numbers here are at
`f674655` for #397, at `a9402bb` for PR #395 (brief 61, fork branch `feat/gba-old-agbcc`), and at `da598c1` for
pret/agbcc. Branch: `feat/agbcc-built-on-macos`, **stacked on #395** (see "Where the work happens").

## #395 merged (2026-12-18): a rebase onto main is what's left

#395 was squash-merged on 2026-12-18 (`f735251`). n-delic approved #397's own commit the same day (`_build_agbcc`
with `_AGBCC_CSE_EDITS`, `truststore`, Arm GNU `14.2.Rel1` for Intel Macs, CI's GBA tools step, docs and tests; on
Windows 175 passed, 59 skipped, and all 5 checks passed) but didn't merge it: the branch still carries #395's pre-squash
commit (`c643b6b`), which conflicts with main in `src/decompnet/toolchains.toml` and `tests/test_gba.py`. Left, in
`~/tmp/pr397/decompdecomp` (the fork is `origin`, n-delic's repository `upstream`): `git fetch upstream`, then
`git rebase --onto upstream/main c643b6b feat/agbcc-built-on-macos` (n-delic wrote `git rebase --onto origin/main
c643b6b`, where `origin` is the upstream in their clone; the squashed #395 drops out of the branch), force-push, and
take "Stacked on #395" out of the PR body (`PR.md` in the work folder, then `gh pr edit 397 --repo
n-delic/decompdecomp --body-file ../PR.md`). No code changes are asked for. #397 changes `.github/workflows/check.yml`,
so n-delic clicks the merge in GitHub's UI once the checks pass on the rebased branch.

## Rebased onto #395's review fixes (2026-12-15)

#395's review fixes were amended into its commit (`c643b6b`), and #397 was moved onto it with
`git rebase --onto origin/feat/gba-old-agbcc cef8f8b feat/agbcc-built-on-macos`: now `4f8342b`, no conflicts, the
same files as `62bd85d`. Both merge into main (`a7b46a0`) without conflicts. Still held until #395 merges.

## Review (2026-12-15): approved in substance, waiting for #395 to merge

n-delic reviewed #397's own commit (`62bd85d`, on #395's `cef8f8b`): `_build_agbcc` with `_AGBCC_CSE_EDITS`,
`truststore` for `_download`, Arm GNU `14.2.Rel1` for Intel Macs, CI's GBA tools step and the new tests are clean.
Approval and merge wait for #395 (brief 61's review: ROADMAP.md and `site/public/index.html`). #395's fixes are
pushed (`c643b6b`) and #397 is rebased onto them (`4f8342b`, 2026-12-15). Left: once #395 merges, rebase onto
`upstream/main` (`git rebase --onto upstream/main c643b6b feat/agbcc-built-on-macos`; squashed, #395's commit drops
out), force-push, and take "Stacked on #395" out of the PR body. No code changes are asked for. #397 changes `.github/workflows/check.yml`,
so n-delic may have to click the merge in GitHub's UI. As of main `85bf3e2`, #397 merges without conflicts, and so
does #399 beside it.

## Why

On a Mac, a GBA project says "agbcc has no build for this computer yet" and nothing compiles: agbcc's only download is
pret's Linux release. #397 builds it from pret's pinned source at install time, like GCC 2.6.3 for PlayStation
(`toolchains.toml:104-114` and `_build_psx_gcc_263`, `toolchains.py:800`). A review of #397 on 2026-12-13 found
these problems, which this rework fixes:

1. **A Mac build gives different code from pret's Linux release** (brief 68): a signed overflow in `gcc/cse.c`
   that GCC and clang compile differently. Every Mac build uses clang.
2. **`old_agbcc` is in the wrong place.** #397 installs it in agbcc's folder (`bin/old_agbcc`). #395 makes
   `[old_agbcc]` its own toolchain (`toolchains.toml:983-1000` at `a9402bb`), keeping only `bin/old_agbcc` and
   `include/`, because a folder that also holds agbcc is read as agbcc's by `kits/owncompiler.py` (#395's comment at
   `toolchains.toml:981-982`). On a Mac, #395's `[old_agbcc]` has no build at all.
3. **`agbcc_arm` is built with hand-made host files and unpinned downloads** (`_build_agbcc`,
   `toolchains.py:999-1062` and `:1128-1175`): its own `xm-aarch64.h`/`xm-x86_64.h`, `configure` changed by string
   replacement that silently does nothing when the text isn't found, and `config.guess`/`config.sub` fetched from
   gcc-mirror's `master` with no sha256, outside the fingerprint, and not through `_download`. Nothing in
   decompdecomp can select `agbcc_arm`, and pret's own `agbcc_arm` puts garbage into some `double` constants on any
   64-bit host (brief 69).
4. **`libgcc.a` and `libc.a` are built and installed, and nothing uses them**: decompdecomp reads only agbcc's
   `bin/` and `include/` (`toolchains.toml:975`; `consoles/gba/export_build.py`; `projects/demo-gba/build.py`).
   They're the only reason for the build-time `arm-gnu` PATH and its `arm-none-eabi-ar` check.
5. **Nine copies of the same `subprocess.run` and `ToolchainError` block** (`toolchains.py:1070-1270`): every error
   says to install Xcode's tools even when the build itself failed, and the `clean` steps for libgcc and libc aren't
   checked.
6. **Imports inside the function**: `platform` (`:999`) and `urllib.request` (`:1128`) are already imported at the
   top of the file.
7. **No smoke test** of the built compiler, where the PS1 recipe compiles a file after building (`:952`).
8. **Changes `PR.md` doesn't explain**: the Intel runner's `llvm@18` in `check.yml:53-65`, the new `arm-gnu`
   14.2.rel1 part for Intel Macs (`toolchains.toml:1006-1009`), and the `getattr` in `tests/test_kits.py:532`.
   The `llvm@18` change is now superseded: PR #399 (`2b868dd`, "macOS Intel checks run their tests again instead of
   building LLVM for hours") fixes the same failing job for every PR by running the "Demo linker and object tools"
   step only on ARM64 runners.

What stays from #397, checked in the review: the pinned source (`toolchains.toml:976-982`, pret `da598c1`, its
sha256 confirmed by a real install), downloads through truststore (`_tls`, `toolchains.py:388`; macOS's
`/etc/ssl/cert.pem` lacks the root `developer.arm.com` uses), the header tree from `f674655`, the CI install step
(`check.yml:75`), the docs lines, the corrected `source` date, and `test_agbcc_builds_natively_on_macs`
(`tests/test_macos.py:289`).

`arm-gnu` stays required: agbcc's compile command runs its `cpp` and `as` at every compile (`toolchains.toml:975`),
and the export assembles and links with it. Apple's `as` and `cpp` are not the GNU tools pret's builds use.

## What the PR does

1. **Brief 68's fix 1, applied at build time.** In the extracted source, `gcc/cse.c:5488-5493`: remove the line
   `&& - INTVAL (const_arg1) >= 0` and replace `rtx new_const = GEN_INT (- INTVAL (const_arg1));` with
   `rtx new_const = GEN_INT ((HOST_WIDE_INT) (0U - (unsigned int) INTVAL (const_arg1)));`. Both texts must be found
   exactly once, or the build stops with an error saying the pinned source changed. A comment says why, and that it
   goes away when pret merges brief 68's PR and the source is pinned again. Verified on 2026-12-13 on Linux with
   clang 18: without the fix, clang-built `agbcc` and `old_agbcc` both differ from pret's release on libc's
   `dprintf.c` (`-O2 -fno-builtin`); with it, both are byte-identical. Checked again on 2026-12-14 through the
   rework's `_build_agbcc`: all 232 of libc's files that preprocess, both programs, byte-identical.
2. **One build per toolchain.** The macOS part of `[agbcc]` builds only `agbcc` (`make -C gcc -j1`). Add a macOS part
   to #395's `[old_agbcc]` with the same `url` and `sha256` that builds only `old_agbcc` (`make -C gcc old -j1`). Give
   each part a key naming its program (for example `program = "agbcc"` / `"old_agbcc"`), so one `_build_agbcc` does
   both. Give make `CC=/usr/bin/clang` on its command line, as pret's `build.sh` does: `gcc/Makefile:25` sets
   `CC = gcc`, so #397's `CC` in the environment was never used (`/usr/bin/gcc` is Apple's clang anyway). Each installs its program as `bin/<program>`, and `include/` as now (`libc/include`'s whole tree and
   `ginclude/*`). Check that both toolchains share the one download (#395: "the archive is kept by name").
3. **Drop `agbcc_arm`, `libgcc.a` and `libc.a`**, with everything only they need: the `xm-*.h` files, the
   `configure` edits, the `config.guess`/`config.sub` downloads, and the `arm-gnu` PATH and its check.
4. **One helper for the `make` steps**, for example `_make(args, what, timeout, cwd, env)`: it runs `limits.capped`,
   raises a `ToolchainError` naming the step and ending with make's output, and keeps the Xcode advice for an
   `OSError` (the tools missing).
5. **A smoke test**: compile a small C file with each built program (`-O2`, as the PS1 recipe does at `:952`) and
   stop with an error if no assembly comes out.
6. **Bump `build_version`** (`toolchains.toml:982`) to 3, so installs from earlier versions of #397 (with
   `old_agbcc`, `agbcc_arm` and `lib/` in agbcc's folder) are installed again. Check that the reinstall leaves no old
   files in the folder: an `old_agbcc` left beside `agbcc` is exactly what #395's comment warns about.
7. **#395's `[old_agbcc]` `source`** (`toolchains.toml:989` at `a9402bb`) still says "pret/agbcc release (2023-09-03)": correct it to 2026-01-20, as #397
   did for `[agbcc]`.
8. **The CI and test leftovers**:
   - `check.yml:53-65` (Intel runner's `llvm@18`): **drop it**, and leave `check.yml`'s "Demo linker and object
     tools" step as main has it. #399 fixes that job for every PR. Decided (2026-12-13): no separate PR for it either;
     Intel Mac support goes in August 2027. #399 merged on 2026-12-15 (`a7b46a0`), so
     `check / macos (macos-15-intel)` runs its tests again once #397 is rebased onto main: every check must pass.
   - The Intel `arm-gnu` 14.2.rel1 part: keep it, and ask the user to install it on their Intel Mac
     (`toolchains.install('arm-gnu')`), since its sha256 can't be checked from the agent's workspace
     (`developer.arm.com` is refused there). The Intel Mac's clone is `~/src/pr397/decompdecomp`, with its own
     `DECOMPNET_TOOLCHAINS=~/src/pr397/toolchains`; it installs `agbcc` and `old_agbcc` too, so the build is checked on
     `macos-x86_64`.
   - `tests/test_kits.py:532`: find out why the `getattr` was needed. If the rework makes it unnecessary, drop it;
     if not, say why in `PR.md`. (Found: it stays. `consoles.CONSOLES` has the PS4 before the GBA, and the PS4 has
     no kits, so no `fixed_compilers`; with agbcc installed the `agbcc` case raises `AttributeError` without it.)
9. **agbcc's `description`** (`toolchains.toml:970`) lists "old_agbcc (early games) and agbcc_arm (ARM code)" as
   part of agbcc: since #395 old_agbcc is its own toolchain, and a Mac's agbcc has neither. Say what agbcc is, that
   old_agbcc is a toolchain of its own, and that a Mac builds it.
10. **CI** (`check.yml`, the GBA install step): install `old_agbcc` too, so both Mac builds run in CI and
    `test_old_agbcc_loads_the_constant_before_the_memory` runs there.

## Where the work happens

The work directory is `~/tmp/pr397` (moved there from `~/tmp/decomp-PC/prs/67-gba-agbcc-built-on-macos` on
2026-12-13; it holds #397's clone, `decompdecomp/`). This is a rework of an existing PR, stacked on #395, so the
README's clone steps change: there's no clone, and the moved `.venv` needs its scripts written again (README,
"Checks"):

```text
| cd ~/tmp/pr397/decompdecomp
| git fetch origin
| git fetch upstream
| git switch feat/agbcc-built-on-macos
: git rebase origin/feat/gba-old-agbcc
| git apply ../67-PR397-gba-agbcc-built-on-macos.diff
| uv sync --reinstall
```

The rebase is the user's (history-changing). #397 rebases onto #395 without conflicts (checked with `git merge-tree`
on 2026-12-13). Dropping #397's `llvm@18` lines also keeps it from conflicting with #399, which changes the same step. Prepare the diff on top of that rebased branch. The PR stays from `risner:feat/agbcc-built-on-macos`
into `n-delic:main`; until #395 merges it shows #395's commit too, so `PR.md` says "Stacked on #395" at its top.

## Tests

- `tests/test_macos.py:289`: keep it, and extend it: on `macos-arm64` and `macos-x86_64`, both `agbcc` and
  `old_agbcc` are supported, each with one part whose `build` is `"agbcc"` and whose `program` is its own name, the
  same `url` and `sha256`; the Linux parts are unchanged.
- `_build_agbcc` with `subprocess.run` faked: for each program, the `make` call (`-j1`, `old` for `old_agbcc`), the
  `cse.c` edit applied, the files installed (`bin/<program>`, `include/` with `sys/` and `machine/`), and the errors:
  Xcode's tools missing, a failed `make`, and the `cse.c` text not found. These fail without this change.
- The smoke test's error when the compiler writes no assembly.
- `tests/test_gba.py:182` (`test_old_agbcc_comes_from_agbccs_own_release_and_can_be_picked`, #395's): it compares
  `old_agbcc.parts` with `agbcc.parts`, so #397 rebased on #395 fails it on every computer (agbcc has the macOS part,
  old_agbcc doesn't). Compare them without `keep` and `program`.
- `tests/test_gba.py:633` (`test_the_arm_judge_matches_arm_code_too`): it runs agbcc's `bin/agbcc_arm`, which a
  Mac's agbcc no longer has: skip it, saying why, when that file isn't there.
- `test_downloads_trust_the_computers_own_certificates` (`tests/test_toolchains.py:726`): unchanged.
- Run them, then all of them, with `script` (README, "Checks"), on the user's Mac.

## Feature run (after the rework, on the user's Mac)

AGENTS.md ("Check every feature on the console you touch"). In a `DECOMP_HOME` and `DECOMPNET_TOOLCHAINS` of its own
in the work directory (brief 63's `do2.sh` shows the `env` line), so the real `~/Decomp` and the shared toolchains
are untouched. Write the steps into `do.sh`; the user runs them and reports back:

1. `uv run pytest -q -rsfE tests/test_consoles.py -k gba`, logged with `script`: the GBA demo (import, drafts,
   matching C scores zero, the game rebuilds byte for byte) runs, not skips. That's the check that a Mac build
   matches: the demo's matched C must still match.
2. Start the app and open `~/tmp/pr395/rom.gba`: the import installs `arm-gnu` and builds `agbcc` (its log names each
   step). Let the autopilot match some functions.
3. Give one function `old_agbcc` (`try_compiler`, or the function's compiler): `old_agbcc` is built on first use and
   the function compiles.
4. Run the permuter on a near miss, then a Deep permuter search.
5. Export, and build the exported project: the rebuilt ROM matches.
6. Stop the app.

What the run shows goes into `COMMIT.txt` and `PR.md`'s Tests section.

## Commit and PR

A new commit on top of the rebased branch (not an amend: the review can see what changed). `COMMIT.txt`'s first line
says what users get, its body why: the build gives the same code as pret's Linux release (brief 68's fix), builds
`old_agbcc` for #395's toolchain, and drops `agbcc_arm` and the libraries.

`PR.md` replaces #397's description (`gh pr edit 397 --repo n-delic/decompdecomp --body-file ../PR.md`, the user's):
"Stacked on #395" first; the certificate fix stays in it. "Not in this PR":

- `agbcc_arm`: brief 69 (pret's 64-bit `double` bug first, then making it selectable).
- Brief 68's PR to pret: when it merges, a later PR pins the new source and drops the build-time `cse.c` edit.
- Downloading pret's macOS archive in place of the build, once brief 66 is merged.
- The Linux download's pin can break: pret's deploy replaces `agbcc.tar.gz` on every push to master, so the sha256
  at `toolchains.toml:985` stops matching the next time pret merges anything (brief 66's PR and brief 68's
  included). Question for review: should Linux and Windows also build from the pinned source, or should
  decompdecomp host its own copy?

The user runs: `git add -u` (and `git add` for new files), `git commit -F ../COMMIT.txt`,
`git push --force-with-lease origin feat/agbcc-built-on-macos` (the rebase rewrote it), then the `gh pr edit`.
