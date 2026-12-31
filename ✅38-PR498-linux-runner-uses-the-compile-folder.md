# Fix 38: compiles in the macOS Linux runner don't use the compile folder

Severity: medium (three PS2 compilers, on a Mac only). Read 00-README.md first. Line numbers are at `724b4d5`. Branch:
`perf/linux-runner-compile-folder`. `PR.md` says "Part of #440".

**After brief 36's PR merges.** The change is written and tested. It was cut from PR #357 (brief 21) on 2026-12-25:
`~/tmp/pr357/357-trim/diffs/2-linux-runner-uses-the-compile-folder.diff`, which applies on top of brief 36's old diff (not the published
#490 version), not to main without it.

## The problem

On a Mac, three PS2 compilers run in a Linux container (`linuxvm.py`). #431's compile folder doesn't cover them. Each compile writes
its work folder in the system's temp folder, and a transfer file that hands it to the container there too (`_invoke`,
`linuxvm.py:147`). Even with a RAM disk chosen, a Deep permuter search with these compilers writes to the SSD.

## What the change does

- `compiler.py`, `_compile_parents`: these compiles work where the others do: the folder the user chose, else the app's own.
- `linuxvm.py`: a compile's transfer file goes in its work folder. The compiler's own copy, made once and tens of MB, stays in the
  system's temp folder, and a project build's transfer file never goes in the project.
- `docs/GUIDE.md` and Settings no longer say the runner is left out.

What the container writes inside itself doesn't change: its `/tmp` and `/work` are in memory already, and #375 turned its log off.

## Tested so far

On macOS, 2026-12-25, with this commit and brief 36's: 215 passed, 3 skipped, in the same files as brief 36. The whole suite, with
all six commits, compiled with the real PS2 compilers in the runner.

## To check

- With a RAM disk as the compile folder, one real compile in the runner: the work folder is on it. The test uses a stand-in container.
- Which test fails without the change.

## When it merges

As brief 36: remind the user to rebase PR #357 and to update issue #440.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
