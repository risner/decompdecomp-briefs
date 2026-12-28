# Fix 93: a batch of eight recipes builds 27 times

Severity: medium (time, and other agents wait). Read 00-README.md first for setup, tests and the deliverables. Line numbers
here are at `33510fe` (upstream/main on 2026-12-22). Part of issue #393: its item 2, and the constant values of item 4.
Branch: `perf/recipe-previews-build-once`.

**Not blocked: PR #437 (brief 87) merged on 2026-12-26.** It changed the same functions, and builds PC and Xbox previews in the compile folder. PR #449 (brief 89, merged on
2026-12-27) does the same for GameCube, Wii, DS and PS4. PR #467 [n-delic], merged on 2026-12-28, changed `_TreeLock`: read it before touching the locks.

**Open by n-delic: PR #477, approved by the user on 2026-12-28, not merged yet. Don't start this.** On 2026-12-28 (`1be86f7`) it had 10 builds for eight recipes, a draft parked in an `#if` tried where the build
sees it, and the constants' values in a recipe's diff. If it closes without merging, the user's patch for the last two is in
`~/tmp/decomp-PC/prs/93-recipe-previews-build-less`.

## The problem

`preview` (`src/decompnet/app/compile_tools.py:230`) builds three times: the unchanged file, the trial, then the file put back.
`try_recipes` (:327) calls it for the baseline and again for each recipe, so eight recipes are 9 x 3 = 27 builds. 19 of them
are of the same unchanged source. When the file is linked into the game, each call also builds the whole game.

The batch holds the unit's lock and the tree's lock (`_locked`, :218) all that time. `_TreeLock.shared` waits while a writer
waits, so one agent's header edit waits for the batch, and every other agent's compile then waits behind the edit. On an
LTCG unit one build is about 5 s, by `trial_run`'s docstring: over two minutes for a batch.

**Also:** a preview's diff leaves out the constants' values that `compile_and_diff` shows (`with_constant_values`,
`app/forkengine.py:3520`). On PC and Xbox the agent sees an address where the ordinary diff has the number to write.

## What the PR does

1. **One baseline build for a batch, one build for each recipe, one at the end to put the file back:** 10 instead of 27. Between
   recipes the source is put back without building it, as the next trial builds anyway. That is what
   `ForkEngine.trial_run` (`forkengine.py:666`) does for the permuter: use it if it fits. It leaves linked units alone, and
   `_fresh_build` deletes the object first on purpose (a stale object must never be judged), so check both.
   - `compile_patch` doesn't use `preview`. Leave it.
   - A linked file: check the whole game only for a recipe that matches, as now, and build it once at the end.
2. **Whatever goes wrong, the file and its object are put back:** a failed build, a comparison that fails, a refused recipe, an
   exception. Today each preview does that for itself. The batch must do it once for all of them, on every way out.
3. **`with_constant_values` on the preview's rows,** as `_attempt` does.
4. `docs/COMPILE_PATCHES.md`: how many builds a batch takes.

**Measure first, then decide about the locks.** Time a batch of eight before and after, on the PC demo and on an LTCG unit, and
how long a header edit started during it waits. Don't let go of the lock between recipes in this PR: a header could then change
between the baseline and a trial. If the wait is still too long with 10 builds, tell the user and give the numbers.

## Tests

In `tests/test_compile_tools.py` (no compiler needed; `rig.state.builds` counts builds):

- Eight recipes: 10 builds (27 now). One recipe: 3 (6 now).
- `test_every_call_rebuilds_an_unchanged_baseline` expects 6 builds for two previews on their own. If those stay whole, it
  passes as it is.
- After a batch whose third recipe fails to build, fails to compare, or raises: the source and the object are as before.
- A batch that stops at a match builds nothing more than putting the file back.
- A linked file: the whole game is built at the end, not for each recipe.
- A preview's diff has the constant's value, for a console whose processor has a reader.

`tests/test_compile_tools_integration.py` on every demo whose tools are there (brief 94 says which): same results as before.

## Not in this PR

- What makes a revision stale (brief 92). It also changes `compile_tools.py`, but `snapshot`, not these functions.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
