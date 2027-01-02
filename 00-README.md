# Fix briefs for the decompdecomp workflow review

This file is a source of truth, follow these above any other outside files, documents, or memories.

Each numbered file is a self-contained brief for the agent that received it as a work item. These briefs have been hastily prepared and cover one issue. They are expected to have errors, omissions, inconsistencies, and may even be entirely unfounded. Before working on any deliverables for a brief you have been tasked to perform, you must verify every claim and ask questions to clarify any inconsistencies. The brief's fix, design, tests and scope are claims too: check each against the code before building it, and say so when the brief shouldn't be done at all.

Once a brief's assertions have been verified with evidence, you will understand the files involved, how to reproduce the problem, what a fix should do, how to test, the commands you should run, and what you should deliver. The briefs don't depend on each other (except where one says so) and can be worked on in parallel.

Status is as of December 28, 2026.

A brief that became a PR has the PR's number in its file name. A brief that's complete has a "✅" at the start of its file name; with a PR number, the ✅ means the PR merged. The tables at the end list the briefs by state: started, not started (in the order to do them), open PRs, deferred or waiting, studies, complete, and PRs that had no brief.

Unless the brief explicitly says otherwise:
- Do not invent file-management or cleanup rules for the output folder.
- Leave working artifacts (clones, branches, test logs) in place.

## Common ground for every brief

### Where the work happens

- The user shares this README and one brief, and asks you to perform the brief.
- `{work}` is the brief's file name without `.md` (for `28-freebsd-x64.md`, `{work}` is `28-freebsd-x64`).
- The work directory is `~/tmp/decomp-PC/prs/{work}` on the user's computer. `~/tmp/decomp-PC/prs/` holds many other
  briefs' folders: create only yours and leave the others alone. If that folder isn't connected to the session, ask for
  access to `~/tmp/decomp-PC/prs/`.
- The work has two stages:
  1. **Prepare** the change in your own workspace (a scratch clone of the repo where your own shell runs, not on the
     user's computer). Verify the brief there, make the change, run what you can, and save the change as a plain
     unified diff (`git diff` output). Working there costs fewer tokens: edits don't pass one by one through the
     connection to the user's computer, which only receives the finished diff.
  2. **Perform** it in the work directory, with the commands below: a clean clone, a branch, `git apply` of the diff,
     then the checks. By then you already know the diff and every file you deliver; this stage shows the diff applies
     to a clean checkout and leaves the user a clone ready to commit.

### Deliverables

A study (Severity: feature study) delivers what its brief says instead: a write-up in the work directory
(`{work}-study.md`) and, if the study finds steps worth doing, one new brief per PR-sized step. It has no `do.sh`,
diff, `COMMIT.txt` or `PR.md`, and runs none of the commands below. Every other brief delivers these, all in the work
directory:

- `do.sh`: every command of the perform stage, in order, including the ones only the user runs (see below).
- The diff: the plain unified diff from the prepare stage. Name it as you like, ending in `.diff` (e.g. `{work}.diff`);
  `do.sh` shows the exact name.
- `COMMIT.txt`: the commit message. Its first line describes what users get, in one sentence (CONTRIBUTING.md), and
  its body says why.
- `PR.md`: the pull request's body (see "The pull request" below).
- `small.log` and `full.log`: the test runs, made by `script` (not for docs-only briefs; see "Checks").

### Who runs what

- You run the local, easily undone steps yourself: `mkdir`, clone, `git remote add`, fetch, `git merge --ff-only`,
  `git switch -c`, `git apply`, `git mv`, `uv sync`, ruff, pytest, and any read-only git or `gh` command.
- If your shell on the user's computer can't reach GitHub over SSH (`git@github.com:`), say so: the user runs the
  clone, fetch and merge, and you run the rest.
- If your shell on the user's computer can't delete files there (`rm` gives "Operation not permitted"), don't run git
  in the clone: git deletes its own lock files and replaces files by deleting them, so it would leave `.lock` files
  that break the clone. Say so, and the user runs every git command in `do.sh`.
- The user runs anything public, history-changing or hard to undo: `git add`, commit, push, rebase, reset, stash,
  `git rm`, tags, deleting a branch, a clone or `.git`, and every `gh` command that writes (`gh pr create`, `gh pr edit`,
  `gh repo sync`, `gh api` with POST/PATCH/DELETE). You write these into `do.sh`; you don't run them.

### `do.sh`

- `do.sh` is a plain list of commands: no shebang, no bash-isms, literal values, one command per line. The user runs
  them in csh, so they must work there too.
- Don't put comments after `#` on lines with commands; put comments on separate lines starting with `#`.
- Below, a line beginning with `|` is a command you run and write into `do.sh`; a line beginning with `:` is a command
  only the user runs, which you write into `do.sh` too. `do.sh` itself has the plain commands, without `|` or `:`.
- All commands after the clone run from inside `decompdecomp/`. Paths beginning with `../` refer to the work
  directory.

### The commands

Make the work directory and clone the user's fork into it, as `decompdecomp/`:

```text
| mkdir -p ~/tmp/decomp-PC/prs/{work}
| cd ~/tmp/decomp-PC/prs/{work}
| git clone git@github.com:risner/decompdecomp.git decompdecomp
| cd decompdecomp
| git remote add upstream https://github.com/decompteam/decompdecomp.git
| git fetch upstream
```

The branch starts from `upstream/main`. If the fork's `main` is behind `upstream/main`, bring it up to date (this only
moves `main` forward; if it can't, the fork has commits of its own: stop and ask):

```text
| git merge --ff-only upstream/main
```

A brief can name another base instead (for example "on top of PR #NNN" for a stacked PR). Then the brief, or the chat,
gives the commands for that base.

Never commit to `upstream` or open a PR from it; the PR is from `risner:<branch>` into `decompteam:main`.

The branch is named `<type>/<short-name>`: the type is one of `feat`, `fix`, `refactor`, `perf`, `docs`, `test`, `ci`,
`build`, `chore`, `revert`, and the short name is lowercase kebab-case (`fix/ps2-long-symbol-names`).
`.github/workflows/branch-name.yml` fails a PR from any other branch name, and `labels.yml` labels the PR by its type.

```text
| git switch -c <type>/<short-name>
```

Apply the diff from the prepare stage (it is already in the work directory):

```text
| git apply ../{work}.diff
```

### Checks

A brief that changes only documentation, Markdown or `.github/` files skips these: no `uv sync`, ruff or pytest, and
`PR.md`'s Tests section says no code changed. Every other brief runs them.

Needs Python 3.12; `uv python install 3.12` if missing.

```text
| uv sync
```

A work directory that was moved (`mv`) keeps a `.venv` whose scripts still start the old path's Python: `uv run
pytest` then can't start `.venv/bin/pytest` and runs another pytest on PATH (Homebrew's, without decompnet:
`ModuleNotFoundError: No module named 'decompnet'`). After a move, write them again:

```text
| uv sync --reinstall
```

ruff checks the code for errors and style. AGENTS.md ("Conventions") says CI runs it on `src`, `tests` and
`projects`, so run the same command:

```text
| uv run ruff check src tests projects
```

Use the tests for the code you changed. For example, PC work uses `tests/test_pc.py`, whose helpers `_tiny_exe(code)`,
`_row(start, end)` and `TEXT = 0x401000` build small 32-bit programs and `_tiny_exe64` the 64-bit one. Run the relevant
tests first (they fail faster), then all of them:

```text
| script ../small.log uv run pytest -q -rsfE {tests relevant to the altered code}
| script ../full.log uv run pytest -q -rsfE
```

No test should fail. Investigate any failure and resolve it; if you can't, stop and ask the user.

### Commit, push and the pull request (the user's commands)

```text
# Add all modified tracked files (files already in the repo that you changed):
: git add -u
# Only if the diff creates new (untracked) files:
: git add {new files}
: git commit -F ../COMMIT.txt
# Only if `git merge --ff-only upstream/main` moved main, bring the fork's main up to date:
: git push -u origin <type>/<short-name>
: gh pr create --repo decompteam/decompdecomp --base main --head risner:<type>/<short-name> --title "{title}" --body-file ../PR.md
```

Choose a title that says what the PR does for users. Special circumstances, such as a PR stacked on another, may
change these commands; the brief or the chat says how.

### The pull request

`PR.md` follows the repo's pull request template, `.github/pull_request_template.md` in the clone (CONTRIBUTING.md,
"Pull requests"). `gh pr create --body-file` sends `PR.md` as it is, without the template, so write its sections
yourself:

- **What it fixes or adds:** what users get, and what was wrong before. Then the issue, if there is one ("Fixes #NNN").
- **What changed:** each change and why, with its files (file:line where it helps).
- **Tests:** the tests added or changed, whether they fail without this change, and the commands run with their
  results (from `small.log` and `full.log`).
- **Not in this PR:** related problems left for later, and questions for review. Leave it out if there are none.

Read the template itself for what each section asks; leave its `<!-- -->` comments out of `PR.md`. The PR's title
becomes the commit's subject when it's squash-merged, so it's one sentence of what users get.

### Attribution

Don't add attribution lines (`Co-Authored-By:`, "Generated with ...") to `COMMIT.txt`, `PR.md` or anything else.
The one exception: code taken from another fork or another PR gets its author's `Co-authored-by:` line, which the
brief gives.

### Other rules

- A script needed across briefs is documented in its brief and stored in `~/tmp/decomp-PC/fix-briefs/repro`. To run
  one, use `.venv/bin/python -I ~/tmp/decomp-PC/fix-briefs/repro/{script}.py`.
- Code style: match the repo (AGENTS.md, CONTRIBUTING.md). Its comments and docstrings are plain sentences about
  what the code does and why; keep that voice.
- Games: don't use the real name of any game in tests, commits, etc.
- `TODO.txt` and `PR-links.md` are the user's own notes and in `.gitignore`: don't read, change or move them unless requested by name.

## Line numbers

Each brief says, near its top, the commit its line numbers are at (e.g. "Line numbers here are at `906cf90`"). Code
moves after that: find it by name, not by line number, and give the current line numbers (at today's `upstream/main`)
in what you write and deliver. Old numbers in a brief are expected: don't report them, and don't update the brief for them.

## Started
| File | Issue | Severity | Status |
|---|---|---|---|
| 04-native-arm64-clang-for-ps4.md | the PS4's compiler as a native Apple silicon program, built once in a new `decompteam` repository | feature (medium) | started: `decompteam/clang-5.0.2` is there and its builds pass, but nothing is published. Left: the tag `5.0.2-1` (part 5 of its `do.sh`, the user's), which makes the release |
| 97-wibo-visual-cpp-2017-eventregister.md | Visual C++ 2017 doesn't run under wibo: exceptions, `EventRegister` and nine more functions (repository: decompals/wibo) | medium | started; after wibo PR #181 merges. Its review was answered on 12-26, and it waits for the reviewer |
| 53-visual-cpp-71-windows-header.md | a file built with Visual C++ .NET 2003 (7.1) can't include `windows.h` | medium | prepared and tested on macOS on 2027-01-01, not committed. Left: the user's part of `do.sh` in `prs/53-visual-cpp-71-windows-header` |


## Not started

In the order to do them.

| File | Issue | Severity | Status |
|---|---|---|---|
| 14-c-runtime-as-a-dll-before-2015.md | Uses `/MD` for older games that need it | high | not started |
| 06-wii-import-stops-at-modules-and-small-data.md | Wii games with modules can't be started | medium-high | not started; can start now (#479 and #481, in the same files, merged); read 91 first |
| 86-compile-sandbox-per-system.md | with bwrap installed, every ROM compile fails on Ubuntu 23.10 and later; each system gets its own sandbox | high | not started |
| 01-ps4-on-macos.md | the Mac app refuses PS4 projects | feature (medium) | not started; after 04 is published. This is the brief that moves the app to `decompteam/clang-5.0.2` |
| 07-agbcc-releases-that-stay.md | our agbcc needs releases that are kept and never replaced, so that the app can pin one (repository: decompteam/agbcc) | medium | not started; after the PRs of 68 and 69 are merged in `decompteam/agbcc`. Has 66's Mac builds in it |
| 70-agbcc-from-our-own-repository.md | the app downloads agbcc from pret, where our fixes won't merge; take it from `decompteam/agbcc` | medium (high if pret's master moves) | not started; after 07 and its first release |
| 74-missing-tests.md | no test covers a PC project with only the user's own x64 Visual C++ | medium (tests only) | not started; after 78 merges |
| 29-borland-and-gcc-programs-taken-for-visual-cpp-2.md | a PC program built with Borland C++ or MinGW is said to be Visual C++ 2.0 | medium | not started |
| 03-a-full-disk-pauses-the-work.md | when a disk is full, every compile and write fails in its own way and the work goes on; pause and say so once | medium | not started; can start now. Look into it first, and ask the user before building. #500 and #506 handle a full compile folder or full WSL memory. Neither pauses the work, which is what the brief asks for; Overlaps 83 and PR #357 |
| 81-brief-shows-the-definition-comment.md | agents' briefs leave out the comment above a definition | medium | not started |
| 02-functions-json-read-half-written.md | a PC project's functions.json is read while it's half-written, and its library functions are given to agents until the next sync | low-medium | not started; #502 made other project files get written in one step, but not functions.json |
| 82-comment-placement-tests.md | CI runs none of the comment-placement tests | low-medium (tests only) | not started; can start now (#424 [n-delic] merged on 12-27) |
| 16-windows-ghidra-cache-key.md | CI's Windows job saves another 560 MB Ghidra with every toolchain change | low (CI only) | not started; after PR #514 (brief 90) and PR 515 (`ci/ghidra-cache-key`) have both merged; its diff is made |
| 96-wibo-gettemppath-follows-tmp.md | wibo's `GetTempPath` ignores a `TMP` the program set itself (repository: decompals/wibo) | low | not started; after 97, and only if a real program needs it |
| 35-visual-cpp-runtime-libraries-for-each-pack-compiler.md | the Visual C++ packs have no runtime, ATL or MFC libraries, which finding a game's library functions needs (issue #299) | medium | not started; after 53 merges, just before 51 |
| 51-pc-library-functions-matched-from-own-visual-cpp.md | find a PC game's library functions byte for byte in its Visual C++'s libraries (issue #299) | medium | not started; after 35 merges |
| 32-xbox-ltcg-wine-preflight.md | nothing says an Xbox LTCG game or a PC /GL game needs wine until a build fails | low-medium | not started; can start now. With 85 merged, it's only for 2010 and newer |
| 31-compilers-and-tools-in-order.md | Compilers & tools and the compiler menus aren't in order | low | not started; its diff is made, but conflicts with main |

## Open PRs

| File | Issue | Severity | Status |
|---|---|---|---|
| 94-PR511-patch-tools-run-on-each-console-that-offers-them.md | the patch tools are offered on consoles they've never been run on (issue #393) | low-medium | PR #511 open; final bits here |
| 33-PR511-pc-data-reads-reparse-when-projects-alternate.md | two PC projects in turn parse every program again on each read | low | PR #511 open; final bits here |
| 13-PR510-visual-cpp-6pp-and-2012-to-2019.md | Adds the Processor Pack, 2012, 2013, 2015, earlier 2017 and 2019 | high | PR #510 open |
| 22-PR487-open-a-project-mode-project-from-its-folder.md | a GameCube, Wii, DS, PC, Xbox or PS4 project can't be opened again once the database is gone (issue #400) | medium | open by n-delic: PR #487; the user asked for changes on 12-28. One point isn't in that review: the brief's step 4. Complete when it merges |
| 78-PR514-wibo-only-when-needed.md | PC projects download wibo even when no compiler uses it | medium | PR #513 open |
| 83-PR500-a-compile-folder-that-fails.md | a compile folder that fills, goes away or isn't mounted (issue #440) | medium | PR #500 open; after 38 merges; its diff is made |
| 90-PR510-ghidra-on-windows-without-java.md | on Windows without a JDK the app installs a Linux one, says Ghidra is ready, and PC imports fail | medium | PR #514 open |
| 59-PR512-opening-a-project-reads-every-try.md | the app freezes on a heavily used ROM project (database bottleneck) | medium | PR #512 open; reproduce on main first (63 fixed the header look-up); #476 (merged) and #493 (open) speed up some database and config reads, but neither mentions this freeze. |
| 68-PR95-agbcc-built-with-clang-gives-different-code.md | agbcc built with clang gives different code (signed overflow, `gcc/cse.c:5491`) | medium-high | pret/agbcc PR #95 open, not expected to merge; nothing to follow up there. The user opens the same PR in `decompteam/agbcc` (none there on 12-28); then briefs 07 and 70; main has the workaround |
| 66-PR94-agbcc-upstream-macos-release.md | pret/agbcc publishes no macOS build | medium | pret/agbcc PR #94 open, not expected to merge; nothing to follow up there. In `decompteam/agbcc` it goes in with brief 07 |
| 69-PR96-agbcc-arm-doubles-differ-every-run.md | `agbcc_arm` writes wrong `double` and `float` constants that change each run | medium | pret/agbcc PR #96 open, not expected to merge; nothing to follow up there. The user opens the same PR in `decompteam/agbcc` (none there on 12-28); then briefs 07 and 70 |

## Deferred or waiting

Nothing outside this table waits for a brief in it. One brief here waits for another: 60 for 62.

| File | Issue | Severity | Status |
|---|---|---|---|
| 21-PR357-ssd-wear-guard-ram-disk.md | compiles wear out SSDs | medium-high | deferred: PR #357 was split. Its parts are briefs 72, 73, 87, 88 and 89, all merged. The rest are briefs 36, 38 and 83; what stays in PR #357 (Require it) merges after them |
| 62-import-extent-defects.md | GBA functions imported with wrong extents (17 in one real game on main) | high | deferred: from RetroReversing's fork; adapt to main first |
| 60-adding-missing-functions.md | nothing finds the GBA functions the import missed, and agents add them one at a time | medium | deferred: rewritten for main; after 62 |
| 64-tool-constraints.md | tools that don't work on GBA: phase capture, `asm`, boundary repairs (issue #317 asks for hand-written `asm`) | medium | deferred: from RetroReversing's fork; adapt to main first |

## Studies

| File | Issue | Severity | Status |
|---|---|---|---|
| 08-open-pret-agbcc-prs-worth-taking.md | which of the seven open pret/agbcc PRs by others are worth having in our agbcc | feature study | not started; what it recommends goes in after 07 |
| 11-macos-without-rosetta.md | what still runs on Apple silicon when macOS 28 drops Rosetta 2, and what replaces the rest | feature study | not started |
| 27-arm-windows-and-linux.md | ARM Windows and ARM Linux: what each console needs | feature study | not started |
| 28-freebsd-x64.md | FreeBSD amd64 without the Linux compatibility layer | feature study | not started |
| 30-charm-library-signature-database.md | a signature database for libraries Ghidra doesn't cover | feature study | not started |
| 40-ida-users-own-copy-names.md | names and library functions from the user's own IDA (issue #270 is close) | feature study | not started |
| 43-64-bit-pc-games-what-is-left.md | 64-bit PC games: the four gaps left (ROADMAP item F) | feature study | not started |
| 44-visual-cpp-2005-to-2010-what-is-left.md | Visual C++ 2005-2010: EH stubs; the runtime DLLs compilers and other tools need on Windows | feature study | not started |
| 45-visual-cpp-2017-on-windows-and-zi-under-wine.md | the 2017 pack on Windows, and /Zi under wine | feature study | not started |
| 46-ghidra-queries-for-agents.md | what agents could ask Ghidra while they work (read with 52) | feature study | not started |
| 47-tell-visual-cpp-2005-rtm-from-sp1.md | tell a 2005 RTM game from an SP1 one at import | feature study | not started |
| 48-visual-cpp-2017-native-on-macos-with-daisy.md | Visual C++ 2017's 64-bit compiler as a native Mac program (DAISY) | feature study | not started |
| 49-wibo-compilers-native-on-macos-with-daisy.md | Visual C++ 6.0-2010 as native Mac programs (DAISY) | feature study | not started; after 48 |
| 54-visual-cpp-2017-32-bit-native-on-macos-with-daisy.md | Visual C++ 2017's 32-bit compiler as a native Mac program (DAISY) | feature study | not started; after 48 |
| 52-zword-beside-ghidra.md | Zword beside Ghidra (issue #391) | feature study | not started |
| 58-ds-library-functions-named-and-set-aside.md | DS library functions named and set aside | feature study | not started |

## Complete

Every PR here is merged, and something unfinished still refers to it. The rest are in `_deprecated.md`.

| File | Issue | Severity |
|---|---|---|
| ✅38-PR498-linux-runner-uses-the-compile-folder.md | on a Mac, three PS2 compilers don't use the compile folder (issue #440) | medium | not started; after #490 (Brief 36) merges; its diff is made |
| ✅41-visual-cpp-2012-to-2022-phase-d.md | Visual C++ 2012, 2013, 2015 and 2019+ (ROADMAP item D; issue #303) | feature study |
| ✅93-PR477-recipe-previews-build-less.md | a batch of eight recipes builds 27 times (issue #393) | medium | merged by n-delic: PR #477 with 4 non-blocking not done; No PR of the user's; complete when it merges non-blocking may go in a followup |
| ✅12-PR481-gamecube-code-in-a-second-text-section-cant-match.md | in a GameCube or Wii program with two code sections, matches in the renamed one didn't last and its files couldn't be linked (issue #377 now closed) | high |
| ✅36-PR490-wsl-compiles-work-in-memory.md | on Windows, compilers that run in WSL (PS2 and others) write every compile to the SSD (issue #440) | high | merged |
| ✅19-PR462-compiler-archive-host-unreachable.md | compiler packs depended on decomp.dev's file host, and a game built with the user's own Visual C++ asked for a pack (done by #462 [n-delic]) | high while it failed, else low |
| ✅67-PR397-gba-agbcc-built-on-macos.md | GBA games can't compile on a Mac | high |
| ✅72-PR433-fork-mode-try-rewrites-claim.md | project mode writes a claim's hold to the database on every try | high |
| ✅73-PR431-compile-work-directory.md | ROM compiles copy all headers to the system disk on every try | high |
| ✅75-PR407-x64-whole-register-crash.md | some 64-bit PC games crash the import (an operand with an index and no base) | high |
| ✅61-PR395-old-agbcc-library.md | the GBA's older compiler (`old_agbcc`) can't be picked | high |
| ✅77-PR416-pc-own-compilers-alone.md | a PC project can't use only the user's own Visual C++ | high |
| ✅87-PR437-project-builds-in-the-compile-folder.md | a PC or Xbox game started from scratch writes every try in its project folder, on the disk (issue #440) | high |
| ✅88-PR44\[12\]-database-writes-that-gain-nothing.md | the database is written on tries that gain nothing (issue #440) | high |
| ✅89-PR449-gamecube-wii-ds-ps4-build-in-the-temp-folder.md | GameCube, Wii, DS and PS4 games started from scratch write every try in their project folder (issue #440) | high |
| ✅76-PR454-standalone-dll-import.md | a `.dll` picked on its own is imported as an `.exe` | feature (high for DLL-heavy games) |
| ✅91-PR446-gamecube-import-stops-at-a-cyclic-link-order.md | a GameCube game with two code sections can't be started (issue #316) | medium-high |
| ✅99-PR471-psp-on-macos.md | no PSP compiler could be installed on a Mac | feature (medium) |
| ✅17-PR404-repair-flags-of-files-already-split.md | repair files split before #346's fix | medium |
| ✅85-PR443-wibo-next-release-links-visual-cpp-2002-to-2008.md | link 2002-2008 /GL games with wibo instead of wine | medium |
| ✅92-PR444-a-patch-revision-covers-only-its-own-file.md | an agent's patch goes stale when another function changes, and projects over 4,096 files can't use patches (issue #393) | medium |
| ✅50-PR394-pc-library-functions-named-by-function-id.md | PC/Xbox library functions Ghidra names stay unnamed and open to agents | medium |
| ✅98-PR451-toolchain-path-with-a-space.md | on a Mac with the default folder, no GameCube or Wii game can be started, nor a PS2 game with two of its compilers | high |
| ✅63-PR398-database-reads-and-syncs-for-busy-projects.md | busy projects read and write the database too much | medium |
| ✅42-PR413-pc-games-with-whole-program-optimisation.md | a PC game built mostly with /GL is refused; start it in the Xbox's LTCG harness (ROADMAP item E) | medium |
| ✅65-PR401-migrate-a-retro-save-to-main.md | a restore drops functions the import didn't find (the RetroReversing save converter in `repro/` is drafted, not yet reviewed or run) | medium |
| ✅95-PR180-wibo-enumsystemlocalesex.md | wibo has no `EnumSystemLocalesEx`, so Visual C++ 2010 can't link /GL code (repository: decompals/wibo) | medium |
| ✅05-PR363-file-ranges-noncontiguous.md | a debug-info file's range covers other files | medium |
| ✅18-PR351-x64-pdb-never-found.md | a 64-bit game's own .pdb is refused | medium |
| ✅55-PR411-later-doesnt-stop-an-automatic-update.md | "Later" doesn't stop an automatic update | low-medium |
| ✅57-PR415-gamecube-wii-library-functions-dtk-names-set-aside.md | GameCube/Wii library functions that dtk names stay open to agents (part of issue #379) | low-medium |
| ✅09-PR356-small-items.md | four small items | low |
| ✅20-PR370-programs-cache-ignores-dll-changes.md | a changed DLL isn't read again | low |
| ✅79-PR458-open-a-saved-project-from-its-project-folder.md | "Open a saved project" refuses a ROM project's folder (found through issue #400, but doesn't fix it); two small fixes from #387 | low |
| ✅23-PR362-helper-stderr-race.md | a helper's "isn't signed in" can be missed | low |
| ✅24-PR378-ltcg-harness-compiles-skip-runner-and-dll-folders.md | LTCG harness compiles ignore the runner and DLL folders | low |
| ✅10-PR479-review-follow-ups-449-to-465.md | 13 GameCube tests failed on main where CodeWarrior is installed, and what the reviews of #443 to #465 left | low |
| ✅34-PR436-pack-compiler-names-by-product.md | pack compilers are named by version, a game's by product | low (wording) |
| ✅37-PR450-visual-cpp-inventory-against-setup-msvc.md | docs/VISUAL-CPP.md doesn't mention setup-msvc | low (docs only) |
| ✅25-PR367-tray-test-system-gi-other-python.md | the tray test fails where PyGObject is for another Python | low (tests only) |
| ✅26-PR368-tests-fail-on-arm-linux.md | demo tests fail instead of skipping on ARM Linux | low (tests only) |
| ✅84-PR447-unreadable-copy-tests-as-root.md | two tests rely on `chmod(0o000)`, which does nothing for root | low (tests only) |
| ✅39-library-functions-named-by-ghidra-function-id.md | library functions named by Ghidra's Function ID; became 35, 50, 51, 53, 57 and 58 | feature study |

## Other PRs (no brief)

Open ones only: the user's own, then the ones by others that the user reviews, with their author as "[name]". The user's merged ones are in `_deprecated.md`.

| PR | What it does | State |
|---|---|---|
| wibo #181 | wibo no longer crashes on a folder it can't read, and opens DLLs as data (repository: decompals/wibo) | open; its review was answered on 12-26, waiting for the reviewer. Brief 97 waits for it |
| wibo #182 | fixes races in wibo's wait functions, which made Visual C++ 2012 crash or hang (repository: decompals/wibo) | open; its review was answered on 12-27, waiting for the reviewer |
| wibo #184 | Fix races in overlapped reads and child processes | open |
| (no number yet) `fix/review-follow-ups-361-to-504` | follow-ups of #361, #423, #425, #428, #459, #491, #492, #498, #502 and #504: a compiler switch that stops halfway is undone, source files keep bytes that aren't UTF-8, helpers and file checks no longer get stuck, WSL compiles recover | prepared and tested on macOS on 12-31, not committed. Left: the user's part of `do.sh` in `prs/followups-361-to-504-helpers-and-compiles`. Conflicts with #500 in `compiler.py` and `docs/GUIDE.md` |
| (no number yet) `fix/review-follow-ups-496-to-503` | follow-ups of #496, #497, #499, #501 and #503: a cancelled import leaves nothing behind, the showcase token stays with the site, overlays at one address are exported each with its own functions | prepared and tested on macOS on 12-31, not committed. Left: the user's part of `do.sh` in `prs/followups-496-to-503-import-publish-export`. Its export with shared addresses has never been linked: watch CI |
| (no number yet) `fix/site-feed-half-an-emoji` | follow-up of #488: half an emoji in the live site feed no longer stops the app from loading | prepared and tested on macOS on 12-31, not committed; the user may not send it. `prs/followup-488-half-an-emoji` |
| #511 | 94-33-patch-tools-and-pc-reads/decompdecomp - finishes missing bits for 94 and 33 | open |
| #515 `ci/ghidra-cache-key` | CI on macOS and Linux keeps one cached Ghidra for each system instead of saving another with every toolchain change | prepared and tested on macOS on 2027-01-01, not committed. Left: the user's part of `do.sh` in `prs/ci-ghidra-cache-key`. Merges cleanly before or after #514. Brief 16 waits for it |
| #198 [RetroGameDeveloper] | N64 compiler profiles, pinned and the user's own | open; the user asked for changes on 12-25; conflicts with main in three files |
| #308 [RetroGameDeveloper] | the permuters try ordering fixes first and read a large header once | open; the user asked for changes on 12-25 |
| #246 [RetroGameDeveloper] | briefs and compile feedback say what a MIPS function's code shows | open; the user asked for changes on 12-25; conflicts with main |
| #248 [RetroGameDeveloper] | Android ARMv7 games | open; the user asked for changes on 12-25 |
| #474 [n-delic] | PC and Xbox builds and briefs repeat less work | merged with two optional not done; Does most of brief 33 |
| #476 [n-delic] | less repeated JSON reading and unit scanning | merged with 3 small non blocking not done  |
| #477 [n-delic] | the permuter, `try_recipes` and flag searches are faster | merged with 4 non-blocking not done; Does brief 93 |
| #482 [MuronaQwQ] | Keep Compilers & tools working when one tool can't be read... | open, n-delic reviewed |
| #483 [n-delic] | six tests pass on Windows with KMC GCC in WSL (#468 closed now) | merged with 1 non-blocking |
| #484 [n-delic] | an overlay's data right after its code is read when it's judged (#312) | open; the user asked for changes on 12-28 |
| #485 [n-delic] | a forced sync sees a file edited to the same size in the same clock tick (#478 closed now) | merged with 2 non-blocking |
| #486 [n-delic] | a limit on the attempts for each function (#432) | open; the user asked for changes on 12-28 |
| #487 [n-delic] | "Open a saved project" opens project-mode folders (#400) | open; the user asked for changes on 12-28. Does brief 22 |
| #496 [n-delic] | Add opt-in showcase publishing, progress summary.json, and smarter community catalog - #496⁠ |
| #491 | fix/review-follow-ups-202-to-483 | open |
| #492 | review-cleanups-202-to-485 | open |
| #493 [n-delic] | Cache ROM config parsing, avoid registry rebuilds, and reuse per-function recovery scans | open |
| #494 [n-delic] | Name fakematch tricks in matches and polishing, guard matched rewrites and edits, and filter the permuter | open |

## For audits only

If you were given a brief to work on, stop here: none of this is for you.

An audit moves the finished briefs and PRs that nothing refers to any more to `_deprecated.md`. A finished one goes there when its number
(the PR's or the brief's) is in none of these:

- another row of the tables above;
- the `PR*.md` or `COMMIT*` file of another PR that is still open, in `~/tmp/pr*` or `~/tmp/decomp-PC/prs/` (a merged PR's text doesn't count);
- an unfinished brief, or a script in `repro/`;
- `PR-links.md` or `TODO.txt`. An audit may read both.

Its row moves, and the brief's file is removed with `git rm`: earlier commits keep it. Commit unsaved changes to it first.

A study's ✅ means its write-up is done, not the work it led to. Its row names the briefs that came from it ("became 50, 51"): add each new
one there. It stays in "Complete" until all of those are finished or dropped, and then the list above applies too. Before moving it, check
its write-up's steps: which are done, which were dropped, and whether what was learned changes any that were left out. Tell the user what's
still worth doing.

Numbers have two digits and start again at 01 after 99. A number is free again once its brief's row is in `_deprecated.md`, so do that first.
"Other PRs" has open ones only. Once merged or closed, the user's own goes to `_deprecated.md`, whatever still names it, and one by someone else ("#NNN [name]") just goes.
Review notes left on a merged PR go in `TODO.txt`, or in a follow-up brief.
Issues: only those assigned to the user are followed. Another one is named only when something here needs it, and then only as an issue to watch: no brief, no to-do.
No number may be in this file twice: a new brief takes one that no row above has, and if two clash, the new brief gets another number.
