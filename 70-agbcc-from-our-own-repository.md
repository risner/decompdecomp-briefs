# Fix 70: decompdecomp takes agbcc from our own repository, `decompteam/agbcc`

Severity: medium (high if pret's master moves: see "Until then"). Read 00-README.md first for setup, tests and the deliverables. Line numbers
here are at decompdecomp `4fb9739` (main on 2026-12-28). Branch: `fix/agbcc-from-our-repository`.

This brief was rewritten on 2026-12-28. Before, it waited for pret to merge briefs 66, 68 and 69, which isn't expected.

## Start when

`decompteam/agbcc` is our fork of pret/agbcc. On 2026-12-28 it was the same as pret's master (`da598c1`), with no PR, no release and no workflow run.
Briefs 68, 69 and 07 come first, and none of this is this brief's work:

1. The user opens PRs there from `cse-signed-overflow` (brief 68, pret's #95) and `arm-double-constants` (brief 69, #96), and someone who can write to that repository merges them.
2. GitHub Actions is on in that repository (GitHub leaves it off in a new fork).
3. Brief 07 is merged and has made a release: one for each tag, whose files are never replaced. It has brief 66's Mac builds (pret's #94) in it. If the only release is one named `release`, it's
   the old kind, whose files change on each push: stop and tell the user.

If one is missing, say which and stop.

## Until then

The app downloads agbcc from pret's moving release. If anything is pushed to pret's master (`git ls-remote https://github.com/pret/agbcc.git master` isn't `da598c1`), agbcc can no
longer be installed on Linux and Windows. Then this is urgent: tell the user. If brief 07 kept a copy of pret's file, pointing the
app at that copy (same SHA-256) fixes it without waiting for the rest.

## What is there now

`src/decompnet/toolchains.toml`, `[agbcc]` and `[old_agbcc]`, each with two parts:

- Linux (and Windows, through WSL 2): pret's `releases/download/release/agbcc.tar.gz`, sha256 `bcf0197e…`.
- Macs: pret's source at `da598c1`, built when it's installed (`_build_agbcc`, `toolchains.py`). It edits `gcc/cse.c` (`_AGBCC_CSE_EDITS`), so that a Mac gives the code of pret's Linux release.

## What the PR does

1. **Linux:** both toolchains' part takes our release's file and its SHA-256.
2. **Macs: change them in the same PR.** Our source has brief 68's fix, and it isn't the edit the app makes: it changes the *Linux* output for a few functions (libc's `get_number`, and 64-bit additions of
   -2147483648, which pret's release gets wrong). With only Linux moved, the two would differ again. Ask the user which:
   - **Our Mac archives** (`agbcc-macos-arm64.tar.gz`, `agbcc-macos-x86_64.tar.gz`), if the release has them: no build at install, and no Xcode tools. `_build_agbcc`, its edits, its helpers if nothing
     else uses them, and their tests go. This removes the most code, so propose it.
   - **Our source,** at the release's commit: only `_AGBCC_CSE_EDITS`, its comment and its loop go.
3. **`keep` on every part that is an archive of builds:** it holds `agbcc`, `old_agbcc` and `agbcc_arm`. A folder with `agbcc` beside `old_agbcc` is read as agbcc's (`kits/owncompiler.py`), so
   `[old_agbcc]` keeps only `bin/old_agbcc` and `include`. On a Mac `[agbcc]` holds only `bin/agbcc` and `include` today; on Linux it's unpacked whole, and `tests/test_gba.py` uses its `agbcc_arm`.
4. `source`, `description` and the comments in `toolchains.toml` name our repository, and say what differs from pret's. The licence stays GPL-2.0.
5. Anything else that says pret publishes or builds it: search for `pret`, `agbcc` and `da598c1` in `src`, `docs`, `README.md`, `ROADMAP.md` and `tests`.

## Check first

- `gh api repos/decompteam/agbcc/compare/pret:master...decompteam:master`: only the changes of briefs 66 to 69 and 07 (and any that study 08 brought), and what the release was built from.
- **Everyone with agbcc is asked to install it again:** a part's address and SHA-256 are in its fingerprint (`changed`). Say so in `PR.md`.
- **Some functions can change:** a project matched on Linux with the old release could lose a match where brief 68's fix matters. Its tests on pret's eight GBA decomps found none. Say this too.
- `_mirror_url` (#473) looks for each open-source file on files.decompdecomp.xyz by its SHA-256, and falls back to the real address. Ask the user to have the new files put there.

## Tests

- The registry tests: `test_agbcc_builds_natively_on_macs` (`tests/test_macos.py`), `test_old_agbcc_comes_from_agbccs_own_release_and_can_be_picked` (`tests/test_gba.py`), and the `_build_agbcc` ones
  in `tests/test_toolchains.py`, for the way chosen in step 2.
- Same code everywhere: `~/tmp/agbcc94/compare3.sh` with the 250 files of `corpus3/`, our Mac build against our Linux build, for `agbcc` and `old_agbcc`. All must be the same. `corpus3/`'s own references
  are pret's release: against those only `libc_misc_dprintf` should differ, and its new output is `~/tmp/agbcc95/linux68-dprintf-*.s`. `~/tmp/agbcc95/int-min-64.c` gives `linux68-int-min-64-*.s`.
- With an empty toolchains folder of the work directory's own (`DECOMPNET_TOOLCHAINS`), install both on a Mac and on Linux, then `tests/test_gba.py` and `tests/test_consoles.py -k gba`: the demo runs, not skips.

## Not in this PR

- Making `agbcc_arm` selectable: brief 69, "Afterwards". Our release has its fix, so nothing is in its way after this.
- Clang for the PS4, from `decompteam/clang-5.0.2`: brief 01.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
