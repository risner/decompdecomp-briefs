# Fix 17: files split off before the fix in brief 02 keep building without /Oy-

Severity: medium. Read 00-README.md first for setup, tests and the deliverable.

Line numbers here are at commit `db5a81c` (main on 2026-11-30), not `e37ddd2`, except where they name brief 02's PR
(#346, branch `fix/split-keeps-file-flags`). Check them against the current main before editing. This brief needs
#346 merged first: until then every new split loses /Oy- again.

## Background

Each PC source file can have extra flags (`config/<version>/file_flags.json`), above all `/Oy-` for files whose
functions keep an ebp frame. Before #346, `split_file` gave a new file its source's compiler but not its flags, so
every file split off a file with `/Oy-` builds without it. #346 fixes future splits (`split_flags`: the new file gets
`/Oy-` as the functions moved keep a frame or not). Files split off before it are left as they are, and nothing
fixes them: the reviewer of #346 agreed this repair is its own change. #346 records the gap as an open ROADMAP
item ("Files split off before split_file kept their flags", in `### Newer Windows games`, ROADMAP.md:777-781 on
#346's branch) and a comment at `split_flags` that points to it (scratch.py:2364-2365 on #346's branch); this
change closes both.

Their open functions that keep a frame can't match without `/Oy-`, and agents don't know why: the file looks normal,
and only `search_flags` on one function at a time finds it.

## Files

- `src/decompnet/consoles/pc/scratch.py`
  - `set_frame_flags` (:2458-2475): gives `/Oy-` to each file whose functions keep a frame (`frame_flags`, :2442),
    except files that have an entry already and files in `keep` (with matched code: their C matches with the flags
    they have).
  - `keeps_frames` (:2431), `frame_flags` (:2442): the frame test, per file, with the whole program's answer for a
    file whose own functions don't say.
  - After #346: `split_flags`, the same test for the functions a split moves.
- `src/decompnet/consoles/pc/__init__.py`
  - `ANALYSIS = 7` (:104) and `on_start` (:179): a project made before a step gets it once, each step through
    `forkengine.reanalyse` (one commit, kept only if the rebuild check stays as it was). The steps are at :261-262;
    step 6 is `frames` (:248-253), which runs `set_frame_flags` with the files that have matched code as `keep`.
    The manifest's `"analysis"` records the last step tried, so step 6 never runs again for a project that has had it.
- `src/decompnet/app/forkengine.py`
  - `_split_source` (:1693): each split commits "Split <file> at <function>: <new file>" (:1768).
  - `search_flags` (:3429): when a function matches with other flags, it sets them on its file and commits "Build
    <file> with <flags>" (:3481). A file with flags chosen this way has matched code.
- `ROADMAP.md`: the Windows section (`### Newer Windows games`, :752 on); after #346, its open item "Files split off
  before split_file kept their flags" (:777-781 on #346's branch), which this change moves to `## Recently done`.

## The problem

A project that split a file with `/Oy-` before #346:

```
compilers: {'src/auto/text_00401000.cpp': '7.1', 'src/auto/text_00401010.cpp': '7.1'}
flags:     {'src/auto/text_00401000.cpp': ['/Oy-']}
```

`text_00401010.cpp` has no entry. Step 6 won't give it one, because it ran before the split, once.

## What the fix should do

- Add a step 8 to `on_start` (`ANALYSIS = 8`): `set_frame_flags` again, with the files that have matched code as
  `keep`, like step 6. A file with an entry keeps it (`set_frame_flags` skips those), and so does a file with matched
  code. A file `search_flags` gave flags to has matched code, so it's left alone too. What's left is files with
  no entry and no matched code: those split off before #346, and any other file whose functions keep a frame.
- Take the files that don't say from their source, not from the whole program. `frame_flags` gives a file whose
  functions are all small (or all have handlers) the whole program's answer; for a split-off file, its source's
  flags are better evidence. The split commits name both files ("Split <file> at <function>: <new file>",
  forkengine.py:1768), so `git log --format=%s` in the project finds the pairs. Decide whether that's worth it, or
  whether the whole program's answer is good enough (say which in the PR).
- The step's feed line says how many files got `/Oy-` and why, as step 6's does (`frames`, :251-253).
- Don't add a new ROADMAP item: #346 added the open one ("Files split off before split_file kept their flags").
  Move that item out of `### Newer Windows games` into `## Recently done` (ROADMAP.md:124 on), reworded as done:
  what the step does and which files it leaves alone (AGENTS.md: when a feature ships, move its item to done, in
  the same PR). If #346 merged without the item, add it to `## Recently done` directly.
- Remove the comment #346 put at `split_flags` that points to the open item ("files split off before split_flags
  got no flags at all ..."), or reword it to point to the new step, so no comment points to a ROADMAP item that's
  done.
- Xbox projects (`consoles/xbox/`, `Xbox(WindowsPC)`) get the same steps; check they run there too.

## Tests to add

- A project at analysis 7 with a file that has `/Oy-` and a file split off it with none, whose functions keep a
  frame (WITH_FRAME in tests/test_pc.py, added by #346): after `on_start`, the split-off file has `/Oy-` and the
  manifest says 8.
- The same with a matched function in the split-off file: it gets nothing.
- A split-off file whose functions keep no frame (NO_FRAME): it gets nothing.
- A project with no user's copy of the program: the step waits (as the others do: `missing`).
- Check `on_start`'s existing tests (`grep -n on_start tests/test_pc.py`) still pass with the new level.
- `grep -n "Files split off before split_file" ROADMAP.md src -r`: the item is only under `## Recently done`, and
  no comment still calls it open.

## Related PRs

- #346 (brief 02) must merge first. Its `split_flags` holds the frame test for a split's functions; reuse it rather
  than writing it again.
- Brief 12 (the PC demo tests that depend on test order) touches tests/test_pc.py but not these functions.
