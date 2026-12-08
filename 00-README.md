# Fix briefs for the decompdecomp PC workflow review

Each numbered file is a self-contained brief for one agent: one issue, the repo files involved (with line numbers
at the reviewed commit), how to reproduce it, what a fix should do, and the tests to add. The briefs don't depend
on each other (except where one says so) and can be worked on in parallel.

Status is as of December 7, 2026. A brief that became a PR has the PR's number in its file name.

| File | Issue | Severity | Status |
|---|---|---|---|
| 19-compiler-folder-with-no-version-hides-the-next.md | a compiler folder whose c2.dll has no version hides a whole one beside it (2015's bin/x86_amd64, 2017's Hostx86/x64 and Hostx64/x86) | high | not started |
| 21-ssd-wear-guard-ram-disk.md | compiles wear out SSDs (PC fork builds on macOS; PS2 EE-GCC through WSL on Windows); compile folder on a RAM disk, WSL /dev/shm, project objects in memory | medium-high | PR #357 draft |
| 17-repair-flags-of-files-already-split.md | files split off before brief 02's fix keep building without /Oy-: repair them | medium | not started |
| 33-pc-data-reads-reparse-when-projects-alternate.md | PC data reads parse every program again when two projects take turns, and the .exe twice | low | not started |
| 35-own-copies-with-one-build-number-give-one-compiler.md | two Visual C++ copies of the user's own that differ only in their revision (2005's RTM and SP1) give one compiler id, so the second is never offered | low | not started |
| 37-visual-cpp-inventory-against-setup-msvc.md | add setup-msvc as a source in docs/VISUAL-CPP.md | low | not started |
| 36-cleanup-pc-tests.md | migrate some tests out of PC that belong elsewhere. | low (test only) | not started |
| 30-charm-library-signature-database.md | study: generate a database of signatures for libraries (CHARM) | feature study | not started |
| 27-arm-windows-and-linux.md | study: what ARM Windows (Windows' own x64 emulation) and ARM Linux (native tools only; FEX and the like out of scope) would need, by console | feature study | not started |
| 28-freebsd-x64.md | study: decompdecomp on FreeBSD amd64 like Linux today, without the Linux compatibility layer; the 32-bit wine risk on FreeBSD 15 | feature study | not started |

Briefs 01-10 come from the initial review; 11-35 were found later, while testing fixes and from user reports.
Briefs line numbers are for upstream main at time last commit.

## Common ground for every brief

- Work Directory: `~/tmp/decomp-PC/prs/{title}` where title is the markdown filename of the brief without the `.md` at the end.
  Clone the repo as a `decompdecomp/` subdirectory inside it:
  # mkdir -p ~/tmp/decomp-PC/prs/{title}
  # cd ~/tmp/decomp-PC/prs/{title}
  # git clone risner/decompdecomp
  # cd decompdecomp
  # git switch like "blah/short-desc" where blah = (feat, fix, refactor, perf, docs, test, ci, build, chore, or revert)
  All subsequent commands (git apply, pytest, ruff) run from inside that `decompdecomp/` directory.
  Deliverables with `../` paths (`../COMMIT.txt`, `../PR.md`, `../{log}.log`) land in the work directory itself.
- Repo: https://github.com/n-delic/decompdecomp, branch `main`, reviewed at commit `e37ddd2`. Line numbers are at
  that commit; check them against the current main before editing.
- Setup: `uv sync` (needs Python 3.12; `uv python install 3.12` if missing). Run tests with
  `uv run pytest -q tests/test_pc.py` (136 passed, 28 skipped at e37ddd2). Add new tests to appropriate
  test file (e.g. for Windows PC project work use `tests/test_pc.py`), unless the brief says otherwise.
  For `test_pc.py` some of its helpers `_tiny_exe(code)` (tests/test_pc.py:1616), `_row(start, end)`
  (:1634) and `TEXT = 0x401000` (:1613) build small 32-bit programs; `_tiny_exe64` (:3453) is the 64-bit one.
- Remote convention: `origin` is your fork (risner/decompdecomp) and `upstream` is n-delic/decompdecomp.
  Clone your fork as `origin` (`git clone risner/decompdecomp`), then add `upstream` pointing to n-delic
  (`git remote add upstream n-delic/decompdecomp`). Push your branch to `origin` and open the PR from
  `risner:<branch>` into `n-delic:main`.
- Output: generate a list of commands to make the PR:
  git apply; uv sync; script ../ruff.log uv run ruff check src tests
  script ../{logfilename}.log uv run pytest -q -rsfE {test files changed/added}
  script ../{logfilename}.log uv run pytest -q
  git add; git commit -F ../COMMIT.txt; git push -u origin blah/short-desc
  gh pr create --repo n-delic/decompdecomp --base main --head risner:blah/short-desc --title "{title test}" --body-file ../PR.md
- Repro scripts are in `../repro/` (repro_names.py, repro_project.py, repro_analysis.py). Run them from the repo
  root: `.venv/bin/python -I <path>/repro/repro_project.py`.
- Read the ones a brief names before editing so the fix doesn't conflict with them. Line numbers may have moved, if merges
  changed main.
- Briefs 17 give line numbers at `db5a81c` (main on 2026-11-30), not `e37ddd2`.
- Briefs 19 and 20 give line numbers at `906f7bc` (main on 2026-12-02); 19's are with brief 09's fix-09-2.diff applied.
- Briefs 25-28 give line numbers at `906cf90` (main on 2026-12-04).
- Code style: match the repo (AGENTS.md, CONTRIBUTING.md). Its comments and docstrings are plain sentences about
  what the code does and why; keep that voice.
- Deliverable: a plain unified diff (`git diff` output) of the fix and its tests, and why. Don't commit, push
  or open a PR.
- Games: Don't use the real name of any game in tests, commits, etc.

Do not invent file-management or cleanup rules for the output folder. Leave working artifacts (clones, branches, test logs) in place unless I explicitly ask you to remove them. The deliverables are the diff, and the command list (for reference). If you have performed some of the commands on the command list, they may remain in that state.

## Open / Pending
| File | Issue | Severity | Status |
|---|---|---|---|
| 05-PR363-file-ranges-noncontiguous.md | a debug-info file's range runs first-to-last, over other files | medium | PR #363 draft |
| 07-PR382-incremental-thunk-calls.md | calls through an /INCREMENTAL thunk table are named as data | low-medium | PR #382 open |
| 08-PR372-cxx-import-names.md | decorated C++ imports become `<dll>_<index>` | low-medium | PR #372 open |
| 14-PR381-github-actions-node24-upgrade.md | labels.yml warns about Node.js 20 deprecation from actions/github-script@v7 | low | PR #381 open |
| 15-PR380-own-visual-cpp-names-by-product.md | a user's own Visual C++ copy is named by its compiler's file version ("14.0.50727.42"), not "Visual C++ 2005" | low (wording) | PR #380 open |
| 20-PR370-programs-cache-ignores-dll-changes.md | the parsed-programs cache (`_PROGRAMS`) is keyed on the .exe and functions.json only, so a changed DLL isn't re-read | low | PR #370 open |
| 23-PR362-helper-stderr-race.md | a helper's stderr is read after its exit is handled, so "isn't signed in" can be missed (flaky test_agents under load) | low | PR #362 open |
| 24-PR378-ltcg-harness-compiles-skip-runner-and-dll-folders.md | LTCG harness compiles ignore the file's runner and its compiler's DLL folders | low | PR #378 open |
| 29-PR376-ui-spent-amount-confusion.md | UI shows a "$14 spent * $0.72 per match" figure that looks like a real credit-card charge | low (wording) | PR #376 open |

## Complete
| File | Issue | Severity | Status |
|---|---|---|---|
| ✅01-PR345-names-py-nested-symbols.md | names.py renames EH funclets, EH tables and local statics to the function's name | high | done |
| ✅02-PR346-split-file-drops-flags.md | split_file copies the file's compiler but not its flags (/Oy-) | high | done|
| ✅31-PR369-github-actions-pull-request-target.md | Github Security change on pull_request_target | high | done |
| ✅03-PR371-own-wine-compiler-preflight.md | a user's own Visual C++ that runs through wine skips the wine check and prefix setup | medium | done |
| ✅04-PR350-debug-units-case-collision.md | debug-info source names that differ only in case collide on macOS/Windows | medium | done |
| ✅06-PR364-base-relocations.md | numbers in the image range become relocations; base relocations are never read | medium | done |
| ✅11-PR365-reanalyse-needs-every-source.md | one agent source that doesn't compile blocks every reanalysis of a PC project (`ninja prepare` runs without `-k`) | medium | done |
| ✅18-PR351-x64-pdb-never-found.md | a 64-bit game's CodeView record is read from the wrong data directory, so its own .pdb is left out as "another build" | medium | done |
| ✅09-PR356-small-items.md | four small items (kits/visualcpp.py, read_data, docstrings) | low | done |
| ✅10-PR344-setup-x64-missing-amend-281.md | Setup says when a copy has no 64-bit compiler (issue #278; done as its own PR after #281 merged) | low | done |
| ✅13-PR353-truncated-program-crashes-reader.md | a program whose headers run past the end of the file gets a Python `struct.error` instead of a ForkError | low | done |
| ✅22-PR375-log-driver-none-linux-runner.md | the macOS Linux runner's docker keeps a log of every compile's output | low | done |
| ✅16-PR355-pc-project-header-says-codewarrior.md | a PC project's header chip says "CodeWarrior MSVC/14.16" | low (wording, but wrong) | done |
| ✅12-PR354-pc-tests-depend-on-order.md | two PC demo tests pass only after the tests before them (the module-scoped `pc` fixture) | low (tests only) | done |
| ✅26-PR368-tests-fail-on-arm-linux.md | the demo tests (test_network, test_unit_headers) and a demo-prerequisites test fail instead of skipping on ARM Linux, which decompdecomp doesn't support | low (tests only) | done |
| ✅25-PR367-tray-test-system-gi-other-python.md | the tray test fails instead of skipping where the system's PyGObject is built for another Python (Ubuntu 22.04, Debian 12) | low (tests only) | done |
