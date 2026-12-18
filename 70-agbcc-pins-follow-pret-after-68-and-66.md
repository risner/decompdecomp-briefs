# Fix 70: decompdecomp's agbcc follows pret's source once briefs 68 and 66 merge there

Severity: high once triggered (the Linux download stops installing), nothing to do before. Read 00-README.md first for
setup, tests and the deliverables. Line numbers here are at #397's rework commit `f92bf0b` (brief 67, branch
`feat/agbcc-built-on-macos` in `~/tmp/pr397/decompdecomp`, stacked on #395 at `a9402bb`), at decompdecomp main
`19328fd`, and at pret/agbcc `da598c1`. Branch: `fix/agbcc-follows-pret-source` (or, if #397 is still open, the work
goes into #397 instead: see "Which case").

**Status (2026-12-15): waiting, and may never start.** pret/agbcc isn't taking new PRs, so #94, #95 and #96 may never
merge and pret's master may stay at `da598c1`: then the pins never go stale. Start when the first of these happens:

- brief 68's PR to pret/agbcc merges, or pret answers it (fix 1 or fix 2);
- PR #94 to pret/agbcc (brief 66) merges;
- anything else is pushed to pret/agbcc's master (check `git ls-remote https://github.com/pret/agbcc.git master`:
  it's `da598c1` until then).

Brief 68's PR: pret/agbcc #95, from `risner:cse-signed-overflow`, commit `05e56c1` on `da598c1`; its diff is
`~/tmp/decomp-PC/prs/68-agbcc-built-with-clang-gives-different-code/68-agbcc-built-with-clang-gives-different-code.diff`.
CI passed on the fork (build-linux and build-macos, run 49211607264, 2026-12-14). A squash merge or a reviewer's edit
can change what lands: compare pret's merged `gcc/cse.c` and `gcc_arm/cse.c` with that diff before anything else.

## Why

decompdecomp pins two things from pret/agbcc, and both go stale when pret merges:

1. **The Linux download.** `agbcc` and `old_agbcc` download pret's release archive,
   `https://github.com/pret/agbcc/releases/download/release/agbcc.tar.gz`, with sha256 `bcf0197e…` pinned at
   `toolchains.toml:987` and `:1015` (`:978` on main). pret's deploy rebuilds that archive on **every push to
   master** (brief 66's "Watch out"), so its sha256 changes even when the code doesn't, and every Linux (and WSL 2,
   `toolchains.toml:988`) install of agbcc then fails its hash check until the pin is updated.
2. **The Mac build.** #397 builds `agbcc` and `old_agbcc` on a Mac from pret's source at `da598c1`
   (`toolchains.toml:977-978` and `:1007-1008`), and changes `gcc/cse.c` at build time with brief 68's fix 1
   (`_AGBCC_CSE_EDITS`, `toolchains.py:965-975`, applied at `:1016-1023`), so a Mac gives the same code as pret's
   GCC-built Linux release. Each edit must be found exactly once or the build stops, so once the pinned source has
   68's change, the edits must go.

The two must change **in one PR**. Brief 68's PR proposes fix 2 (compare with the smallest negative number), which
changes the Linux release's output for libc's `get_number` and for 64-bit additions of -2147483648 (pret's current
release miscompiles those; see 68's `PR.md`). If decompdecomp re-pinned the Linux release but kept the Mac at
`da598c1` with fix 1, a Mac would again give different code from Linux, the problem brief 67 fixed, in reverse.

PR #94 (brief 66) adds a macOS archive to pret's release. Once it's there, decompdecomp could download it instead of
building agbcc on the Mac, which would remove most of #397's build code. But a macOS archive built before 68's change
is a clang build of the old code, and gives different code from the Linux release on `get_number`
(brief 68): use it only if it was built from a commit that has 68's change.

## Which case

Check pret's master and its releases first (`git ls-remote`, `gh api repos/pret/agbcc/commits/master`,
`gh api repos/pret/agbcc/releases`), and tell the user which case this is before preparing the diff.

1. **68's PR merged (fix 2, or fix 1 if pret asked for it):**
   - Pin the merged commit's source for the Mac: `url` and `sha256` at `toolchains.toml:977-978` and `:1007-1008`
     (codeload's `tar.gz/<commit>`; download it and take its sha256, as #397 did for `da598c1`).
   - Drop `_AGBCC_CSE_EDITS` and its comment (`toolchains.py:965-975`) and the edit loop (`:1016-1023`). Keep the
     rest of `_build_agbcc` and its smoke test.
   - Re-pin the Linux release at `:987` and `:1015`: download it and take its sha256.
   - Leave `build_version` (`:984` and `:1012`) alone: an install's fingerprint hashes every key of its parts but
     `platforms` (`fingerprint`, `toolchains.py:281-287`), so a new `url` or `sha256` already marks every earlier
     install as changed (`changed`, `:290-314`), and every caller then offers to install it again (`:237-243`). Check
     this with a test, and say in `PR.md` that anyone with agbcc or old_agbcc installed is asked to install it again.
   - Change `source` (`:969` and `:999`) to the merged commit's date.
2. **#94 merged after 68's PR:** case 1, plus the macOS archive question below. Its merge rebuilds the release, so
   re-pin again if it merged after case 1's PR was prepared.
3. **#94 merged, 68's PR not yet:** only re-pin the Linux release (both lines). Keep the Mac build and its fix 1
   edits, and **don't** use pret's macOS archive (see "Why").
4. **Something else merged at pret:** only re-pin the Linux release, after checking with brief 66's
   `compare3.sh` that its code didn't change.
5. **#397 is still open** in any of these: the change goes into #397 as a new commit (and its `PR.md`), not into a
   new PR. #397's "Not in this PR" names this follow-up; update that item.

### The macOS archive (case 2)

Decide this with the user before writing the diff; the default is to keep building from source. Weigh:

- For the archive: no Xcode Command Line Tools needed, and no build at install time.
- Against it: a second sha256 that changes on every push to pret's master; whatever architectures pret's archive
  holds (brief 66's round 3 made universal arm64 and x86_64 binaries: check the merged version); and an archive
  that may have been built before 68's change (check the release's date against 68's merge). With fix 2, a clang
  build of `da598c1` gives the fixed code on everything brief 68 tested (250 libc and libgcc files, 25,490 decomp
  objects, `int-min-64.c`); but clang and GCC can still treat the nine other signed overflows differently in code
  nobody tested, so prefer an archive built from the merged commit, and check it with `compare3.sh` and
  `int-min-64.c` as below.
- If it's used: the macOS parts become downloads with `keep` like the Linux ones, `_build_agbcc` and its tests go,
  and `tests/test_macos.py:289` changes to match.

## Check before you start

- That 68's merged change is what its `PR.md` describes: `gcc/cse.c` and `gcc_arm/cse.c` compare with
  `(HOST_WIDE_INT) (1U << (HOST_BITS_PER_WIDE_INT - 1))` (fix 2), or pret's own version. If pret changed it, say how.
- The new Linux release, with brief 66's `compare3.sh` against `corpus3/`
  (`~/tmp/decomp-PC/prs/66-agbcc-upstream-macos-release`): with fix 2 merged, expect exactly
  `libc_misc_dprintf` to differ for `agbcc` and `old_agbcc` (corpus3's references are the old release), and its new
  output to equal brief 68's `linux68-dprintf-agbcc.s` and `linux68-dprintf-old_agbcc.s`; and `int-min-64.c` to give
  68's `linux68-int-min-64-*.s` (all in `~/tmp/decomp-PC/prs/68-agbcc-built-with-clang-gives-different-code`).
- Whether pret's deploy published the release for the merge commit (the archive's date, or its `agbcc` compiled
  output above): a release from an older commit would be pinned by mistake.

## Where the work happens

The README's commands, for a new PR from `upstream/main`. Case 5 (into #397) works in `~/tmp/pr397/decompdecomp`
instead, on `feat/agbcc-built-on-macos`, as brief 67 did. If #397 merged, its code is on main and the line numbers
above have moved: find them by name.

## Tests

- `tests/test_toolchains.py`: drop the `cse.c` parts. `_CSE` (`:747`) and `_fake_agbcc`'s `cse` argument (`:756`),
  the `cse.c` asserts in `test_agbcc_builds_one_program_from_the_pinned_source` (`:796`), and
  `test_agbcc_build_stops_when_the_pinned_source_changed` (`:817`), which tests only the edits. The other `_build_agbcc` tests (`:826`, `:842`)
  stay.
- `tests/test_macos.py:289` (`test_agbcc_builds_natively_on_macs`): the new `url` and `sha256`; or, with pret's
  macOS archive, the download parts.
- `tests/test_gba.py:182` and `:201` (#395's): they must still pass.
- On the user's Mac, after installing the new agbcc and old_agbcc (`DECOMPNET_TOOLCHAINS` of the work directory's
  own, as brief 67's feature run did):
  - brief 66's `compare3.sh` against the **new Linux release's** output for the 250 files (not corpus3's old
    references): every file the same for both programs; and `int-min-64.c` the same as 68's Linux files.
  - `tests/test_consoles.py -k gba`: the GBA demo runs, not skips, and its matched C still matches.
- On Linux (or the agent's workspace): the re-pinned release installs, and the same GBA demo test passes.
- The README's checks (ruff, the relevant tests, then all of them, with `script`).

## Deliverables

The README's: `do.sh`, the diff, `COMMIT.txt`, `PR.md`, `small.log`, `full.log`. `COMMIT.txt`'s first line says what
users get (for example, that GBA's agbcc installs again on Linux and gives the same code on a Mac and on Linux).
`PR.md`'s Tests include the comparisons above. For case 5 the README's PR commands change to brief 67's
(`gh pr edit 397`).

## Afterwards

- Brief 67: #397's "Not in this PR" item ("Brief 68's PR to pret: when it merges, a later PR pins the new source and
  drops the build-time `cse.c` edit") becomes a link to this PR; if #397 is merged, nothing to change there.
- 00-README.md: this brief's row moves to "Open, pending and draft" with its PR number, as the others do.
- Brief 66's `PR3.md`: once 68's PR merged, its first "Not in this PR" item points to 68's PR (68's "Afterwards").
- If the Linux pin has to follow every push to pret's master, it will keep breaking: #397's review question (should
  Linux also build from the pinned source, or should decompdecomp host its own copy?) becomes a brief of its own if
  pret's answer doesn't settle it.

## Not in this PR

- `agbcc_arm`: brief 69.
- The nine other signed overflows that 68's `PR.md` lists stay in pret's source; nothing in decompdecomp changes for
  them.
