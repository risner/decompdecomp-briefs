# Bug 71: opening a save keeps data names only where a function is, so matches that name a global are lost

Severity: high. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `19328fd`
(1.0.11-alpha.3, main on 2026-12-14). Found on 2026-12-14 while writing PR #401's GBA demo test (brief 65). Branch:
`fix/restore-keeps-data-names`. #401 changes the same function (`_mirror_layout`) and merged on 2026-12-15
(`85bf3e2`), so this starts from `upstream/main`; `rooms.py` moved with #401: find code by name.

## What happens

A save writes every name given in a project, data names included, to its manifest's `symbols` (`app/saves.py:367`,
`layout_symbols` in `app/engine/rooms.py:287`, which leaves out the import's own `D_`/`func_` names). A restore hands
them to `apply_remote_layout` (`saves.py:733-741`). Its names pass (`rooms.py:240-261`) renames only a function at
the name's address (`by_vram`): a data name has no function there, so `len(at) != 1` skips it (:247-248).

The restored project then keeps the import's `D_XXXXXXXX` name at that address, or has no symbol there at all, when
only a function the import missed refers to it. Saved C that names the global (`g_player`) no longer links against
that address. Every match whose C names a global comes back as "no longer match", and its best attempt with it.
On main this hits any ROM console:

- GBA demo (`projects/demo-gba`): import, set the context (`tests/test_gba.py` `_game_context`), name everything
  (`_name_demo`), match `abs_s32`, `game_tick` and `entity_spawn` with their real C, save, and restore on a new
  database. The log says "restored: 1 matched functions, 0 best attempts; 2 no longer match". `abs_s32`, which names
  no global, keeps its match; `game_tick` comes back at 77.7% (score 1200). The save's `symbols` hold `g_player`,
  `g_score`, `g_entities`, `g_frame_count` and `g_rng_state` (kind `data`); the restored project has none of them.
- N64 demo (`tests/test_rom.py`'s `built`): `rename_symbols` `D_800082B0` to `g_named`, save, restore: the restored
  project has `D_800082B0` again.

Brief 65's reporter has about 4,300 matches; any whose C names a global would be lost this way.

## Check before fixing

- Room guests get the host's names through the same pass (`app/collab.py:301-306` sends `symbols`; `:813` applies
  them). Renames go from guests to the host (`collab.py:438-441`). Check whether a guest ends up without the host's
  data names, and whether its compiles of C that names them then fail or link elsewhere.
- Overlays: two overlays' data can share an address. `layout_symbols` gives a function's `unit` only for function
  twins (:291-298). A data symbol has no unit in the database, so nothing says which overlay a data name is for. Leave
  an address alone when it has more than one symbol, or add the saved name beside them; never take away a name the
  project still has. PR #427 (issue #169, open) settles the same question for functions that way: a row at the same
  address is a rename only when the project no longer has the old name. It changes the first sync and
  `_join_saved_layout`, not this names pass, so the two don't conflict. If it has merged, add a test with two
  overlays' data at one address.
- `_layout_matches_db` (`saves.py:883`): when the saved layout already matches, the names pass doesn't run at all
  (:737-738). That's a restore into the database the save came from, which already has its names: check that it
  needs nothing.

## What a fix should do

In the names pass, a saved name whose address holds no function (kind `data`, or any kind that isn't `func`):

- replace the symbol at that address when it has the import's own name (`AUTO_NAME`), or add it when there's none,
  with the saved size and kind;
- leave a name the project already gave there (not an automatic one) and log one line;
- free the name if another symbol holds it at another address, as `free_name` does for functions (#107: the saved or
  host layout is authoritative);
- rewrite the old automatic name in matched and best C and headers (`_rename_in_code`'s `moves`), as `rename_symbols`
  (`app/engine/editing.py:219`) does, for a guest's own C.

Function names stay as they are.

## Tests

- `tests/test_saves.py`, N64 demo (`built`): a renamed data symbol comes back after a restore, and a matched function
  whose C names it stays matched.
- The GBA demo: `game_tick` stays matched through a restore (needs agbcc; skips on a Mac until #397). With #401
  merged, `rng_next`, which the import misses and which names `g_rng_state`, comes back matched.
- A room guest (`apply_remote_layout` with the host's `functions` and `symbols`) gets the host's data name.

Each must fail on main. The tests for functions' names (`tests/test_collab.py`, the #107 tests) must still pass.

## Deliverables

00-README.md's.
