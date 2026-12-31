# Fix 83: a compile folder that fills, goes away or isn't mounted

Severity: medium. Read 00-README.md first. Line numbers are at `724b4d5`. Branch: `fix/compile-folder-that-fails`. `PR.md` says
"Part of #440".

**After brief 38's PR merges.** One PR with three parts, which all change the same compile-folder code. The change is written and
tested. It was cut from PR #357 (brief 21) on 2026-12-25: `~/tmp/pr357/357-trim/diffs/3-a-compile-folder-that-fails.diff`, which
applies on top of briefs 36's (diff based on old version, PR #490 has newest brief 36) and 38's diffs. What's left of #357,
"Require it", needs parts 1 and 3.

**No user has reported parts 1 or 2.** They came from the reviews of #357. #431 left both checks out on purpose; its docstring in
`_why_unusable` (`compiler.py:263`) says "No free-space or mount-point check: a folder that fills or unmounts says so when a compile is in
it". `PR.md` has to say why that isn't enough, so check both claims below on main first. If one is wrong, tell the user before
preparing the PR: that part can be left out.

## Part 1: a full or vanished folder isn't the C's fault

**The problem.** On main a compile moves elsewhere only when its own setup fails (`compile_source`, `compiler.py:528`). When the
folder fills or goes away while the compiler runs, the compiler fails and an agent is told its C doesn't compile. The agent then
changes C that may be right. "No space left" is only in the compiler's log.

**The change** (all in `compiler.py`):
- A failed compile asks whether its folder is full or gone, before its files are removed, since that gives the room back. If so, it's
  done once more where compiles work without that folder. A compile that works asks nothing more, and one that fails in a folder
  that's fine isn't done again.
- A chosen folder, or `/dev/shm`, with less than 256 MB free is passed over. Why 256: up to one compile per core at once, each with
  a copy of the headers and `context.h`, a few MB for a big game.
- Fills are counted, and said in the log at the 1st, 10th and 100th.
- `docs/GUIDE.md` and `README.md`: how to make a RAM disk on macOS, and AIM Toolkit for Windows.

**To check:** since #431 the headers are written once, not per compile, so 256 MB may be more than compiles that run directly on the
computer need. WSL and the Linux runner still copy them. Someone with a small RAM disk (256 MB or less) that works today would have
it passed over after this: say so in `PR.md`, or lower the number.

## Part 2: the empty folder under a RAM disk

**The problem.** On Linux, the folder a tmpfs was mounted on stays when the mount is gone, such as after a restart. It's empty, on the disk,
writable and has room, so compiles use it and write to the SSD without a word. macOS removes the folder in `/Volumes`, and a Windows
drive letter goes away, so this is about Linux, or a mount point the user made.

**The change:** Settings saves whether the folder was a mount point (`compile_dir_mount`), and one that was must still be. A folder seen as a
mount point while the app runs counts too. Saving the folder again uses it as it is.

**What it can't see:** a folder saved before this change, or one from `DECOMP_COMPILE_DIR`, when it isn't mounted at the app's start.

**To check:** Linux uses `/dev/shm` by default, so this helps only someone who chose a tmpfs of their own. Is it worth its code? Say what you think.

## Part 3: Settings and the home page say where compiles work

**The problem.** On main, Settings says why the chosen folder isn't used, but only there. The log says it once. A user whose RAM disk is gone
after a restart can go on writing to the SSD without noticing.

**The change:**
- `compile_dir_status` in `compiler.py`, and `GET /api/compile-dir`: the folder in use, why that one, the room left, and what's wrong.
- Settings gets a **Check** button. The home page shows a notice while the chosen folder isn't used, or after it filled.
- The log says where compiles work at each start.
- It replaces `compile_dir_problem`, which leaves `/api/state`'s settings. Search for other readers, the TUI included.

**To check:** look at the panel and the notice in the running app: only their text was tested, in node. `/api/state` now asks for the
folder's free space on every call: see that it isn't slow with a folder on a network drive.

## Tested so far

On macOS, 2026-12-25, in brief 36's files, with briefs 36's and 38's: 226 passed, 3 skipped. One
of part 1's tests failed on Linux in CI (`prlimit` starts the compiler there) and is fixed in the diff. With all six commits, CI on Linux, Windows and
Apple silicon passed.

## When it merges

As brief 36: remind the user to rebase PR #357 and to update issue #440.

PR #437 (merged 2026-12-26) changed the same paragraph of `docs/GUIDE.md` and the same text in Settings: expect a conflict there, and keep both.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
