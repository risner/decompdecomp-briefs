# Fix 36: compilers that run in WSL write every compile to the SSD

Severity: high (the PS2 report in issue #440). Read 00-README.md first. Line numbers are at `724b4d5`. Branch:
`perf/wsl-compiles-in-memory`. `PR.md` says "Part of #440".

**The change is written and tested.** It was cut from PR #357 (brief 21) on 2026-12-25:
`~/tmp/pr357/357-trim/diffs/1-wsl-compiles-in-memory.diff`, which applies to `724b4d5`. It's the first of six; briefs 38 and 83
build on it, and the last one stays in PR #357. Your work is to check it, bring it to today's main and prepare the PR.

**Prepared on 2026-12-27** in the work directory, on `d3ad492`, and not committed. Checked on 2026-12-28: its diff applies to main (`4fb9739`) and conflicts with no open PR but the user's own #357.
WSL's folder is now asked for again every minute, and a cancelled compile's folder there is removed. Left, all the user's: commit and push, the Windows checks in `WINDOWS.txt`, then the PR.
`PR.md` still counts 13 failing GameCube tests: #479, merged since, fixed them.

## The problem

On Windows, the compilers that exist only for Linux run in WSL 2: PS2's EE-GCC, and those of the GBA, PS1, PS3, PSP and one
of the N64's. #431 gave compiles a folder of the user's choice, but not these. Each of their compiles still writes:
- its work folder (the C, a copy of the project's headers, the object) in Windows' `TEMP` (`compile_source`, `compiler.py:528`);
- a small script in `TEMP` (`wsl.run`, `wsl.py:171`);
- a second copy in WSL's `/tmp` (`stage_dir`, `wsl.py:134`), which is on WSL's virtual disk, a file on the same SSD.

A Deep permuter search compiles every variant it tries. A user on Windows 11 with a PS2 game (EE-GCC 2.95.2) reported the wear.

## What the change does

- `wsl.py`, `_stage_root`: WSL's copy goes in its `/dev/shm`, which is memory, when that's a tmpfs with 256 MB free and
  without `inode64` (the old 32-bit compilers can't take 64-bit inode numbers). Else `/tmp`, as now. WSL is asked once; no
  answer is asked again after 60 seconds.
- `wsl.py`, `windows_shm` and `path`: Windows reaches the same folder as `\\wsl.localhost\<distribution>\dev\shm`, or `\\wsl$\…`
  on Windows 10. The work folder goes there, so there's nothing to set up.
- `compiler.py`, `_compile_parents`: a compile folder the user chose comes first when WSL sees its drive (`wsl.sees`). When it
  doesn't, the log says so once and WSL's memory is used: every compile there would fail as C that doesn't compile.
- `wsl.py`, `run`: a compile's script goes in its work folder, and `TMPDIR` is the stage folder.
- `docs/GUIDE.md`, `docs/CONVENTIONS.md` and the text in Settings.

## Tested so far

- macOS, 2026-12-25: `tests/test_wsl.py`, `test_compile_work_dir.py`, `test_linuxvm.py`, `test_app_server.py`, `test_gui.py` and
  `test_deep_permuter.py` with this commit alone: 214 passed, 3 skipped. The whole suite and CI ran only with all six commits.
- **The user's Windows PC**, WSL 2 with Debian, this commit alone (`a967c81`), 2026-12-25:
  - `tests/test_wsl.py`: 17 passed, 7 skipped. The skips run the probe with the system's `sh`. The real compile test ran.
  - `~/tmp/pr357/357-trim/wsl-check.py`: `gcc-2.7.2-kmc` and `ee-gcc-2.95.2` compiled with the work folder in
    `\\wsl.localhost\Debian\dev\shm`, the stage in `/dev/shm`, and nothing left in `TEMP`.
- With all six commits, a compile folder on a `subst` drive WSL can't see: the compile worked in WSL's `/dev/shm`.

**Not tested:** Windows 10 (`\\wsl$`), a `/dev/shm` with `inode64`, and how much less is written. Don't give a number in `PR.md`
without measuring it. `wsl-check.py` looks at what's left in `TEMP`, so it can't see a file written there and deleted.

## To check

- Which of the new tests fail without the change, for `PR.md`.
- Whether a WSL compile that runs out of memory in `/dev/shm` can hurt the rest of WSL (its `/dev/shm` is half of WSL's memory
  by default). The check is 256 MB free, made once per run of the app.
- If you change `wsl.py` or `compiler.py`, the user has to run both Windows checks again: ask, and give them the commands.
- On `92bf1fa` the diff conflicts in `docs/GUIDE.md` and `index.html`, whose text PR #437 changed (merged 2026-12-26), and in `tests/test_compile_work_dir.py`, which
  PR #453 changed (merged 2026-12-27). Keep both.

## When it merges

PR #357 has to be rebased without this commit, and its line in issue #440 gets the PR's number and a tick. Those are the user's to do: remind them.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
