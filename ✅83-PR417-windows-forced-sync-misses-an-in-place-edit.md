# Fix 83: on Windows, a forced progress sync can miss a file edited just before it

Severity: low (a test that fails now and then on Windows CI; the same gap could hide a user's edit for one sync). Read
00-README.md first for setup, tests and the deliverables. Line numbers here are at `645c3da` (upstream/main on
2026-12-18). Found on PR #397's Windows check (brief 67). Branch: `fix/windows-sync-sees-in-place-edits` (or `test/...`
if the cause turns out to be in the test alone).

**What it turned out to be (PR #417):** the lead below is wrong. Windows' folder listing wasn't stale in
any of 1,700 runs. The edit had the same size and the same time as the file it replaced: `write_text` makes
`known match` 13 bytes on Windows (CRLF), the same as `compile error`, and both writes can fall in one 15.6 ms tick of
Windows' clock.

**Status: done, in the tests only.** PR #417 was approved by n-delic and merged on 2026-12-22 as `c9992d1`. An earlier
version hashed recently changed files in `Progress.sync`; what merged only gives the tests' edits another size. So the app
can still miss an edit of the same size made in the same clock tick as a sync. No brief covers that. The rest of this
brief is as it was written, before the cause was known.

## What happens

`tests/test_progress.py:465` (`test_a_failed_edited_match_keeps_the_last_match_as_a_best_backup`) failed on Windows
CI for PR #397 (run `50338929015`, job `check/windows`, 2026-12-18; log in `~/tmp/pr397/win-397.log`):

    assert fn["status"] == "open" and fn["best_source"] == "known match"
    AssertionError: assert ('matched' == 'open'

It was the only failure (1 failed, 2072 passed, 518 skipped). The log has nothing else from the test (no captured
output). #397 changes nothing that this test or `app/progress.py` uses, and main's own run at `645c3da` (the commit
#397 sits on) passed `check/windows` hours earlier. It passes on Linux and macOS every time. So it fails only
sometimes, and only on Windows.

The test (`test_progress.py:465-475`, fixture `project` at `:20-46`) marks `f` matched in the database, runs a forced
sync (which writes `progress/src/f.c`), overwrites `src/f.c` in place with `compile error` (11 bytes to 13), and runs a
second forced sync. That sync should read the edit, judge it (the fixture's `attempt` returns no match for `compile
error`) and leave `f` open with the old match as its best. On Windows the function stayed `matched`: the second sync
did not apply the edit.

`app/progress.py:9-13` promises the opposite: "a forced check ... compares every file's name, size and mtime, so an
editor's in-place write (which leaves its directory's mtime alone) is seen before code is judged".

## The lead to check first

A forced sync with no database change returns early when the folder's signature equals the cached one
(`progress.py:731-736`). The signature (`_signature`, `progress.py:397-417`) takes each file's size and mtime from
`os.scandir`'s entries: `child.stat(follow_symlinks=False)` at `:413` (and `_expected_signature` at `:453`, which
decides whether a sync's own writes are cached). On Windows, `DirEntry.stat()` doesn't ask the file: Python fills it
from the directory listing (FindFirstFile/FindNextFile). If the listing still shows the file's old size and time just
after an in-place write, the second sync sees the cached signature, returns `False` at `:736`, and the edit is never
judged. That matches the failure exactly. On Linux and macOS `DirEntry.stat()` is a real `stat` of the file.

This is a lead, not a finding: confirm or rule it out before fixing anything.

## Check before fixing

1. **Make it fail on the user's Windows PC** (native Windows Python through uv, not WSL), on main. As #405's fix did:
   run the test in a loop with the CPU kept busy (8 busy loops pinned to one CPU), e.g. 100 runs of
   `uv run pytest -q tests/test_progress.py -k failed_edited_match`, and count the failures. Then the whole of
   `tests/test_progress.py` the same way, since other tests edit files in place and sync too.
2. **Test the lead directly**: a short script (in `~/tmp/decomp-PC/repro`, README "Other rules") that writes a
   file, rewrites it in place with a different length, and at once compares `os.scandir`'s `entry.stat()` with
   `os.stat(path)`, many times, with and without the busy loops. Any run where the entry's size or `st_mtime_ns` is
   the old one confirms it.
3. **If it's confirmed**, also add a temporary log line at `progress.py:733` in a failing run, to show the early
   return is where the sync stops.
4. **If it isn't**, find where the second sync goes instead: is `self.signatures` set after the first sync
   (`:758-760`)? Does `_sync` read the new text (`_read`, `:110`)? Does `applied_changed` (`:1036-1040`) include
   `src/f.c`? Is `needs_judging` (`:1013`) true? Report what the log shows before changing code.

## What the PR does (if the lead is confirmed)

- `_signature` and `_expected_signature` take each file's stats from `os.stat(child.path, follow_symlinks=False)`
  on Windows rather than `child.stat(...)`, so the forced check compares what the file says now. Decide with
  measurements whether to do it only on Windows or everywhere: a forced check runs often (judging, tools, routes,
  the autosave), and on big projects that is thousands of files. Give the cost on a large project's `progress`
  folder (Windows and macOS) in `PR.md`.
- A comment at the change says why, in the voice of the surrounding docstrings.
- If the cause is something else, the fix follows what step 4 found; say so in `PR.md`.

## Tests

- A test that fails without the change on every platform, not only now and then on Windows: for example, a fake
  `os.scandir` whose entries return stale stats (the old size and mtime) while `os.stat` returns the new ones; the
  forced sync must still see the edit. Keep `test_a_failed_edited_match_keeps_the_last_match_as_a_best_backup` as is.
- On the Windows PC: the loop from step 1, before (failures counted) and after (100 of 100 passed), with the busy
  loops. The numbers go in `PR.md`.
- Then the README's checks (`tests/test_progress.py` first, then all), on the Mac.

## Not in this PR

- Any other test that fails now and then on Windows: one brief each.
- The non-forced check (`_stamp`, directories only) is meant to miss in-place edits until the autosave
  (`progress.py:9-11`); leave it.

## Commit and PR

`COMMIT.txt`'s first line says what users get (for example, "An in-place edit to a progress file is seen by the next
forced sync on Windows too"), its body why. `PR.md`: what was wrong (the failing test, the run), the evidence from
steps 1-3, the change, and the loop's numbers.
