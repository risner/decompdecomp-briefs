# Fix 66: pret/agbcc publishes a macOS build beside its Linux one

**Status (2026-12-22): not expected to merge.** pret isn't taking new PRs, and there's nothing to follow up.
decompdecomp doesn't need it: #397 builds agbcc and old_agbcc on a Mac from pret's pinned source at install time.
**2026-12-28:** in our own fork, `decompteam/agbcc`, its commit goes in with brief 07, which changes how releases are made. Then brief 70. The work folders of 66, 68 and 69 are now `~/tmp/agbcc94`, `~/tmp/agbcc95` and `~/tmp/agbcc96`.

Severity: medium. Read 00-README.md first, but **this brief's repository is pret/agbcc, not decompdecomp**: the
README's clone, `uv sync`, ruff and pytest steps don't apply, and this brief gives its own commands. Its deliverables
and who-runs-what rules do apply. Line numbers here are at pret/agbcc `da598c1` (master on 2026-01-20, the newest
commit as of 2026-12-11). Branch: `macos-release` (pret has no branch-name rule).

## Status (2026-12-14)

PR #94 is open and ready for review, with round 3 squashed into one commit (message `COMMIT4.txt`, body `PR3.md`, both
in the work folder). It doesn't wait for brief 68's pret PR, #95, but until #95 is merged every Mac build (clang), this
PR's archive included, gives different code from the Linux release, as `PR3.md` says. #95 makes every build give what
clang builds give, so after it the Linux release changes and the Mac build doesn't. `agbcc_arm`'s run-to-run `double`
constants are brief 69, a separate pret bug that the Linux release has too.

When #95 is merged (pret's deploy rebuilds `agbcc.tar.gz` from the fixed source):

1. Make `corpus3/`'s references again from the new release, on Linux: they hold the old release's output, which
   differs in `dprintf.c`. Then run `compare3.sh` with this branch's Mac build (both halves) against them. `agbcc` and
   `old_agbcc` should match on all 250 files.
2. If #94 is still open, replace `PR3.md`'s first "Not in this PR" item with a line pointing to #95, update the
   Tests section with step 1's results, and the user posts it: `gh pr edit 94 --repo pret/agbcc --body-file PR3.md`.
   If #94 merged first, there's nothing to post: give step 1's result on #95 instead, if pret wants it.

If pret asks for #95's other fix instead (keep the release's output), the Linux release doesn't change, and step 1
compares against the current references.

## Why

decompdecomp can't compile GBA code on a Mac: agbcc's only download is pret's Linux release
(`src/decompnet/toolchains.toml:976-979` at decompdecomp `19328fd`, commented "the release has no macOS build").
Brief 67 builds agbcc from source on Macs for now. A macOS archive from pret would let decompdecomp (and anyone else
building GBA decomps on a Mac) download it instead, like the Linux one.

pret already builds agbcc on a Mac in CI and throws the result away:

- `.github/workflows/build.yml:50-63`: the `build-macos` job runs `sh build.sh` on `macos-latest`, with Homebrew's
  `arm-none-eabi-binutils` and `arm-none-eabi-gcc` (added in `fb68c10` and fixed in `522e2c6`, PR #76).
- `build.yml:31-48`: only `build-linux` installs (`install.sh`), archives (`agbcc.tar.gz`: `bin include lib`) and
  uploads.
- `build.yml:65-86`: `deploy` needs only `build-linux`, and updates the `release` release with `agbcc.tar.gz`.

## What the PR does

1. **`build-macos` packages and uploads an archive** the way `build-linux` does (`build.yml:31-48`): install to a
   temporary folder with `install.sh`, `tar` the same three folders (`bin include lib`), and upload it as an artifact,
   gated on `IS_DEPLOY` like the Linux steps. Name it `agbcc-macos.tar.gz`; keep `agbcc.tar.gz` as it is, since
   projects download that file by name.
2. **`deploy` publishes both**: `needs: [build-linux, build-macos]`, download both artifacts, and list both in the
   release action's `artifacts`.
3. **Which Macs.** `macos-latest` is Apple silicon, so the binaries would be arm64 only. Find out whether a universal
   binary (arm64 and x86_64) is practical: two builds with `CC="clang -arch arm64"` and `CC="clang -arch x86_64"`
   (`build.sh:12` passes `CC` to make; a single `-arch` keeps gcc/Makefile's `-MMD` working, where two in one `CC`
   don't) and `lipo -create` for each of `agbcc`, `old_agbcc` and `agbcc_arm`. If it's simple, do it; if not, arm64
   only, and ask in `PR.md`.

## Check before you start

- Search pret's issues and PRs for an earlier request or attempt (`gh issue list --repo pret/agbcc --state all
  --search macos`, the same with `gh pr list`). If maintainers declined one, stop and tell the user why.
- Confirm the line numbers above at today's pret master. Where they've moved, give the new ones.

## Where the work happens

The work directory is `~/tmp/decomp-PC/prs/66-agbcc-upstream-macos-release`. The user forks first (a GitHub write):

```text
: gh repo fork pret/agbcc --clone=false
| mkdir -p ~/tmp/decomp-PC/prs/66-agbcc-upstream-macos-release
| cd ~/tmp/decomp-PC/prs/66-agbcc-upstream-macos-release
| git clone git@github.com:risner/agbcc.git agbcc
| cd agbcc
| git remote add upstream https://github.com/pret/agbcc.git
| git fetch upstream
| git merge --ff-only upstream/master
| git switch -c macos-release
| git apply ../66-agbcc-upstream-macos-release.diff
```

## Tests

GitHub Actions can't run locally, so check each part another way:

- **The workflow parses**: `actionlint` on `build.yml` (Homebrew has it), with no new warnings.
- **The macOS packaging steps work**: on the user's Mac, run the same commands the new steps run (`sh build.sh`,
  `install.sh` into a temporary folder, the `tar`), with `script ../macos-build.log ...`. `tar tzf` must list the
  same paths as pret's `agbcc.tar.gz`, and `file` on `bin/*` must say Mach-O (arm64, or universal). Build in a
  scratch copy so the clone stays clean for the commit.
- **The compiler gives the same output**: round 3 compared 250 preprocessed files (66's `corpus3/`, `compare3.sh`)
  with Mac-built and Linux-built agbcc and found brief 68's difference. Repeat that comparison with this build once
  brief 68 is fixed, and say the result in `PR.md`. (Brief 63's `agbcc-check.c` and `agbcc-check-linux.s` are in
  that corpus; no Mac output of it was ever made in 63's work folder.)
- **CI on the fork**: the user pushes the branch and opens a PR inside the fork (base `master` of `risner/agbcc`),
  so `pull_request` runs `build-linux` and `build-macos`. The packaging steps are gated on `IS_DEPLOY`, so they only
  run on a push to master: ask the user whether to try the whole deploy by pushing to the fork's own master (that
  publishes a `release` on `risner/agbcc`). Don't push or merge anything yourself.

## Deliverables

`do.sh`, the diff, `COMMIT.txt` and `PR.md`, in the work directory. pret has no pull request template: `PR.md`
uses the README's four sections. The commands that only the user runs:

```text
: git add -u
: git commit -F ../COMMIT.txt
: git push -u origin macos-release
: gh pr create --repo pret/agbcc --base master --head risner:macos-release --title "{title}" --body-file ../PR.md
```

## Watch out

pret's deploy **replaces** `agbcc.tar.gz` on every push to master (`build.yml:78-86`: `allowUpdates`, the same
`release` tag). The tag still points at `bfa92a1` (2023-09-03), but the asset was rebuilt on 2026-01-20 from
`da598c1`. Merging this PR rebuilds it again, and decompdecomp's pinned sha256
(`src/decompnet/toolchains.toml:978`) then stops matching on Linux and Windows (WSL) until it's pinned again. Say so
in `PR.md` as a question: would pret consider a release per commit (a tag that doesn't move) alongside `release`?
Tell the user before they open the PR, so brief 67 or a small follow-up can re-pin decompdecomp.

Not in this PR: anything in decompdecomp (brief 67, then a later PR that downloads this archive on Macs). For that
later PR (from brief 67): this archive holds `agbcc`, `old_agbcc`, `agbcc_arm` and the libraries together, so
agbcc's macOS part must keep only `bin/agbcc` and `include/`, and `[old_agbcc]`'s only `bin/old_agbcc` and
`include/`, with `keep` as their Linux parts do: an `old_agbcc` beside `agbcc` makes the folder read as agbcc's
(`kits/owncompiler.py`). It replaces #397's build (`build = "agbcc"`, `_build_agbcc`), whose cse.c edit goes too once
the archive is built from source with brief 68's fix.
