# Fix 12: two PC demo tests pass only after the tests before them

Severity: low (tests only; the code they test is fine). Read 00-README.md first for setup, tests and the deliverable.

Line numbers here are at commit `db5a81c` (main on 2026-11-30), not `e37ddd2`. Check them against the current main
before editing.

## Background

The PC tests that build the demo game share one project: the `pc` fixture (tests/test_pc.py:633-642) is
`scope="module"`, so it imports `projects/demo-pc/build/demoquest.exe` once and every test that takes `pc` works on
the same project, in file order. They all carry `needs_tools` (:36-39: Visual C++, Ghidra, objdiff), so they skip
in CI, which has no Visual C++, and only run on a machine with the packs installed.

`test_agents_match_functions` (:665) edits `include/common.h` with the game's types (:669-673) and matches
`clamp_s32`, `player_take_damage`, `entity_default_hp`, `settings_get` and `mix_score` (:675-678), then more (the
C++ method, `settings_get` renamed). Two later tests count on those matches without making them.

## Files

- `tests/test_pc.py`
  - `pc` fixture (:633-642).
  - `test_agents_match_functions` (:665-731): makes the matches.
  - `test_agents_divide_a_file_and_give_it_its_own_compiler` (:843-893): at :856 expects Visual C++ 7.1 to be
    refused for the second file, because it would break `player_take_damage`'s match (the comment says so).
  - `test_a_file_built_with_another_visual_cpp_keeps_its_own_and_says_which_matches_need_it` (:3004-3020): at
    :3009-3010 looks up `player_take_damage`'s row among the matched functions with `next(...)`, and at :3019 says
    every file is 6.0's again "(the test before)".
  - Helpers it can reuse: `_map` (:614), `_addresses` (:620), `_by_address` (:626), `GAME` (:34).

## The problem

Run alone, the divide test fails. On macOS with the Visual C++ packs installed:

```
uv run pytest -q -rs tests/test_pc.py -k divide
...
>       with pytest.raises(NetworkError, match="stays with MSVC/6.0: .* no longer match"):  # player_take_damage, in it
E       Failed: DID NOT RAISE NetworkError
tests/test_pc.py:856: Failed
--- Captured stdout call ---
the game's program rebuilt from the project (build/demoquest/demoquest.exe, 0 of its 19 functions from C) is your copy, byte for byte
1 failed, 2 passed, 164 deselected
```

"0 of its 19 functions from C": nothing is matched, so nothing stops 7.1. The whole file passes
(`uv run pytest -q -rs tests/test_pc.py`: 167 passed), because `test_agents_match_functions` ran first.

The test at :3004 has the same dependency: run alone, nothing is matched, so its `next(...)` at :3009 has nothing
to return and raises `StopIteration`. (Not run yet: check it with `-k keeps_its_own`.)

The others that take `pc` don't depend on earlier tests: :646 checks the import, :735 matches `clamp_s32` itself,
:2616 (`guess_struct`) needs no match.

This matters when someone runs one test while working on it (`-k`), or runs the file with a plugin that reorders
or splits tests (pytest-randomly, pytest-xdist): the test then fails for a reason that has nothing to do with their
change. It cost a round trip while testing the `/Oy-` split fix (brief 02).

## What the fix should do

- Move what `test_agents_match_functions` sets up at :669-678 (the game's types in `include/common.h`, then the five
  matches) into a helper, say `_demo_matched(net, slug, agent)`, that leaves alone what's done already: it edits
  `include/common.h` only when the types aren't in it, and attempts a function only when its row isn't matched.
  `test_agents_match_functions` calls it and keeps its own asserts (`res["matched"]` for each).
- Call the helper at the start of the divide test (:843) and the test at :3004, so each makes the matches it
  needs. In file order it finds them done and changes nothing.
- Leave the fixture module-scoped: importing the demo runs Ghidra, and doing it per test would make the file much
  slower.
- The comment at :3019 ("the test before") then says what the test itself checks: the demo's Rich header names
  only 6.0, and the file it built with 7.1 is 6.0's again. Reword it so it doesn't point at another test.

## Tests to add

This is a fix to tests, so the check is running them alone and together, on a machine with the Visual C++ packs,
Ghidra and objdiff:

```
uv run pytest -q -rs tests/test_pc.py -k divide
uv run pytest -q -rs tests/test_pc.py -k keeps_its_own
uv run pytest -q -rs tests/test_pc.py -k "divide or keeps_its_own"
uv run pytest -q -rs tests/test_pc.py
```

Each must pass with no skips among the `pc` tests (`-rs` shows the reason if one skips). Say in the PR which you
ran, and that CI can't run them.

## Related PRs

- PR 185 (LTCG) edits the match loop this brief moves: it keeps the five matched names in a list, `matched`
  (its tests/test_pc.py:698-703), and at the end of `test_agents_match_functions` checks they're all still matched
  (:755-758). Read it first (`gh pr diff 185 --repo n-delic/decompdecomp`). Have the helper return the five
  names, so the loop and that check fit together whichever PR merges first.
- PR 237 touches tests/test_pc.py near the end of the test at :3004 (its hunk at :3033-3040, on its own base):
  check it doesn't edit that test before you do.
- The `/Oy-` split fix (brief 02, branch `fix/split-keeps-file-flags`) changes tests/test_pc.py at :2040-2064 only,
  so it doesn't touch these tests. Whichever merges second moves the other's line numbers below :2040.
- PRs 342, 343, 344 and 345 also edit tests/test_pc.py, in other tests (:418-512, :1231-1244, :3609-3630).
