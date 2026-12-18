# Fix 17: files split off before the fix in brief 02 keep building without /Oy-

Severity: medium. Read 00-README.md first for setup, tests and the deliverable.

**Status (2026-12-18): PR #404 draft** (fork branch `fix/repair-split-flags`, `9198518`, one commit, opened
2026-12-15). It depended on #394, which merged on 2026-12-18 (`43269a2`) and took analysis level 8 for its "Reimport
to name and set aside library code" line. So this repair is level 9, and #404 has to be rebased onto main: both PRs
add a step 8 to `consoles/pc/__init__.py` (`ANALYSIS`, `on_start`), and #404's tests say 7 → 8 where they should say
8 → 9.

Line numbers here are at `5182113` (main on 2026-12-07). Brief 02's PR (#346) is merged: `split_flags`, its ROADMAP
item and its comment are on main.

## Background

Each PC source file can have extra flags (`config/<version>/file_flags.json`), above all `/Oy-` for files whose
functions keep an ebp frame. Before #346, `split_file` gave a new file its source's compiler but not its flags, so
every file split off a file with `/Oy-` builds without it. #346 fixes future splits (`split_flags`: the new file gets
`/Oy-` as the functions moved keep a frame or not). Files split off before it are left as they are, and nothing
fixes them: the reviewer of #346 agreed this repair is its own change. #346 records the gap as an open ROADMAP
item ("Files split off before split_file kept their flags", in `### Newer Windows games` (:770), ROADMAP.md:795-799)
and a comment in `split_flags` that points to it (scratch.py:2500-2501); this change closes both.

Their open functions that keep a frame can't match without `/Oy-`, and agents don't know why: the file looks normal,
and only `search_flags` on one function at a time finds it.

## Files

- `src/decompnet/consoles/pc/scratch.py`
  - `set_frame_flags` (:2634): gives `/Oy-` to each file whose functions keep a frame (`frame_flags`, :2618),
    except files that have an entry already and files in `keep` (with matched code: their C matches with the flags
    they have).
  - `keeps_frames` (:2607), `frame_flags` (:2618): the frame test, per file, with the whole program's answer for a
    file whose own functions don't say.
  - `split_flags` (:2492, from #346): the same test for the functions a split moves.
- `src/decompnet/consoles/pc/__init__.py`
  - `ANALYSIS = 7` (:109) and `on_start` (:184): a project made before a step gets it once, each step through
    `forkengine.reanalyse` (one commit, kept only if the rebuild check stays as it was). The steps are at :268-269;
    step 6 is `frames` (:255-260), which runs `set_frame_flags` with the files that have matched code as `keep`.
    The manifest's `"analysis"` records the last step tried, so step 6 never runs again for a project that has had it.
- `src/decompnet/app/forkengine.py`
  - `_split_source` (:1935): each split commits "Split <file> at <function>: <new file>" (:2012). Another split
    path commits "Split <file> at 0x<address>: <new file>" (:1890): find which makes which, and read both.
  - `search_flags` (:3684): when a function matches with other flags, it sets them on its file and commits "Build
    <file> with <flags>" (:3661, :3734). A file with flags chosen this way has matched code.
- `ROADMAP.md`: the Windows section (`### Newer Windows games`, :770 on); its open item "Files split off before
  split_file kept their flags" (:795-799, from #346), which this change moves to `## Recently done`.

## The problem

A project that split a file with `/Oy-` before #346:

```
compilers: {'src/auto/text_00401000.cpp': '7.1', 'src/auto/text_00401010.cpp': '7.1'}
flags:     {'src/auto/text_00401000.cpp': ['/Oy-']}
```

`text_00401010.cpp` has no entry. Step 6 won't give it one, because it ran before the split, once.

## What the fix should do

- Add a step 9 to `on_start` (`ANALYSIS = 9`; #394 took 8): `set_frame_flags` again, with the files that have matched code as
  `keep`, like step 6. A file with an entry keeps it (`set_frame_flags` skips those), and so does a file with matched
  code. A file `search_flags` gave flags to has matched code, so it's left alone too. What's left is files with
  no entry and no matched code: those split off before #346, and any other file whose functions keep a frame.
- Take the files that don't say from their source, not from the whole program. `frame_flags` gives a file whose
  functions are all small (or all have handlers) the whole program's answer; for a split-off file, its source's
  flags are better evidence. The split commits name both files ("Split <file> at <function>: <new file>",
  forkengine.py:2012), so `git log --format=%s` in the project finds the pairs. Decide whether that's worth it, or
  whether the whole program's answer is good enough (say which in the PR).
- The step's feed line says how many files got `/Oy-` and why, as step 6's does (`frames`, :255-260).
- Don't add a new ROADMAP item: #346 added the open one ("Files split off before split_file kept their flags").
  Move that item out of `### Newer Windows games` into `## Recently done` (ROADMAP.md:129 on), reworded as done:
  what the step does and which files it leaves alone (AGENTS.md: when a feature ships, move its item to done, in
  the same PR).
- Remove the comment #346 put at `split_flags` that points to the open item ("files split off before split_flags
  got no flags at all ..."), or reword it to point to the new step, so no comment points to a ROADMAP item that's
  done.
- Xbox projects (`consoles/xbox/`, `Xbox(WindowsPC)`) get the same steps; check they run there too.

## Tests to add

- A project at analysis 8 with a file that has `/Oy-` and a file split off it with none, whose functions keep a
  frame (WITH_FRAME in tests/test_pc.py, added by #346): after `on_start`, the split-off file has `/Oy-` and the
  manifest says 9.
- The same with a matched function in the split-off file: it gets nothing.
- A split-off file whose functions keep no frame (NO_FRAME): it gets nothing.
- A project with no user's copy of the program: the step waits (as the others do: `missing`).
- Check `on_start`'s existing tests (`grep -n on_start tests/test_pc.py`) still pass with the new level.
- `grep -n "Files split off before split_file" ROADMAP.md src -r`: the item is only under `## Recently done`, and
  no comment still calls it open.

## Related PRs

- #346 (brief 02), merged. Its `split_flags` holds the frame test for a split's functions; reuse it rather than
  writing it again.
- Brief 12 (the PC demo tests that depend on test order) touches tests/test_pc.py but not these functions.
