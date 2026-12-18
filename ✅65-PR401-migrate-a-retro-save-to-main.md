# Feature 65: a RetroReversing save opens in n-delic's decompdecomp, with the functions its import missed

Severity: medium. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `19328fd`
(1.0.11-alpha.3, still main on 2026-12-14) for n-delic/decompdecomp, and at `6ec9a72` (main on 2026-12-11) for
RetroReversing/decompdecomp. Part 2 is PR #401, merged on 2026-12-15 (`85bf3e2`); it was branch `feat/restore-adds-missed-functions`, work directory
`~/tmp/pr401`. Brief 61 (`old_agbcc`, merged 2026-12-18 as #395, `f735251`) and brief 71 (data names, not merged
yet) must be in the reporter's build before step 4 of "The reporter's steps", or many of their matches come back
unmatched. Neither one is a base for #401: it starts from `upstream/main`.

## Why

Brief 59's reporter runs RetroReversing's fork. Its data folder (`~/Decomp-RetroReversing`, its `app/edition.py:28-31`)
and database are its own, and main can't open them. Moving to main means a new project, and the work in it is what
must come over: about 4,300 matched functions, the best attempts, the headers, notes and priorities, and about 500
functions the GBA import missed that were added by hand (briefs 60 and 62). Not the 1.4 million compiles: that's
attempt history, which a save doesn't carry and main doesn't need.

Both forks write a project's work as a save folder (`app/saves.py`, same `decompdecomp.json`, same `layout`,
`functions`, `headers`, `priority`, `set_aside`, `src/`, `best/`, `include/`), and main can rebuild a project from one
("Open a saved project", `saves.restore` :588), judging every match again on the way in. The reporter's public decomp
repository is such a folder, written by Retro's fork (`decompdecomp.json`, `notes.json`, `verification.json`): ask
the user for the link. It holds no game data.

Three gaps stop it today:

1. **The format.** Main reads format 1 only (`saves.py:601-602`). Retro writes format 2, or 3 when it holds
   post-import discoveries (its `saves.py:44-57`): its agents' notes and verification records in side files
   (`notes.json`, `verification.json`), and keys main doesn't know. Part 1.
2. **Functions the import didn't find.** A restore puts the saved layout back with `_apply_context` (`saves.py:725`)
   → `_join_saved_layout` (`saves.py:908`, called at :740) → `apply_remote_layout` (`app/engine/rooms.py:156`) →
   `_mirror_layout` (:202). A saved function whose address is inside exactly one unmatched local function becomes a
   split (:211-238); one whose address is inside no function is skipped without a word (:211-213). A saved function
   that runs on past where this import ends it, over bytes no function holds, keeps the import's end:
   `_join_saved_layout` joins only when the extra bytes are other functions. This is main's own bug too: a function
   an agent adds with `split_function` (`app/engine/editing.py:43-49`, `function_at`) is lost when its save is opened
   on another computer. Part 2, PR #401.
3. **Data names.** A restore puts back only names that sit on a function, so C that names a global no longer
   matches. Brief 71.

## Part 1: the converter (a one-off script, not a PR)

The script lives in the briefs repository (risner/decompdecomp-briefs, `repro/retro_save_to_main.py`; 00-README.md,
"Other rules"), never in decompdecomp, and #401's text doesn't mention it. A draft is in the work directory
(`retro_save_to_main.py`). It hasn't been reviewed or run on the reporter's repository yet. It reads a Retro save
folder and writes a new folder main can open, and never changes the folder it reads.

- Accept formats 1, 2 and 3. Join the side files back into the manifest (Retro's `join_manifest`, its
  `saves.py` `SIDE_FILES`): `notes.json` → `notes`. Write `"format": 1`.
- Compare the two forks' manifests (`saves.py` `_manifest`, main :320-378, Retro :845-900) and drop every key main
  doesn't read. Say in the output what was dropped and how many entries each had (for example
  `function_compilers`, `verification`, `global_types`, `function_headers`, `released`, `project_folder`). Keep each
  `layout` entry's name, vram, size and status; check what Retro's extra fields on them mean (`gone`) and whether
  a `gone` entry should be left out.
- Keep the manifest's `symbols` whole, data names included: brief 71's fix puts them back.
- Retro's private headers (`function_headers`, names starting `exact_match_`/`local_source_`) are headers some
  matches compile against: check whether main can take them as unit headers, or whether those matches will need
  their declarations folded into the shared header. Count them.
- Copy `src/`, `best/` and `include/` (and anything else main's restore reads) as they are.
- Print counts: functions in the layout, matched C files, best C files, notes, set-aside, priority, data names.

Test it on the reporter's repository (a clone over HTTPS, kept in the work directory): it converts, and main's
`saves.restore` gets past its format check and reads the manifest. A full restore needs the game, which the user
doesn't have: the reporter does that part.

## Part 2: a restore puts back saved functions the import didn't find (PR #401)

Its text is about main's own case (a function an agent added with `split_function`), not Retro's fork or the
converter. What it does, in `_mirror_layout`, for a ROM console with a `function_at` of its own (GBA and PS3; test
`type(console).function_at is not Console.function_at`, since comparing the bound method is always true):

- A saved function whose address is inside no local function is read from the game's bytes over its saved extent,
  if no local function holds any of its bytes. `function_at(..., exact=True)` reads to the saved end. Without
  `exact`, GBA's `function_at` stops at the first return, and PS3's at a return followed by zeros. A function with
  an early return would come back short, and its saved C couldn't match.
- A saved function longer than the only local function at its address takes the saved end, if no other function
  holds the extra bytes, it isn't matched, and the bytes are code in its mode. Its best attempt is cleared, as a
  split head's is (`editing.py` `_cut`).
- The row and symbol are written by `_add_function`'s insert, shared as `_insert_function`, without recording an
  event: a restore isn't an agent's edit, and a room would pass the event on. Keep the full row from the database in
  `local`. The old split pass reads `status`, so a partial row crashed it.
- Each saved function it can't put back gets one log line naming it and why. The functions it put back and extended
  get one count line each. Ordinary splits log nothing.
- Rooms get the same through `apply_remote_layout`, without a log: the host's layout is authoritative (#107), so a
  guest takes the host's function its own import missed. `collab.py` doesn't change.

Tests, each failing on main:

- `tests/test_saves.py`, on a tiny hand-made GBA game (`_tiny_gba`, no toolchains): a saved function in a gap comes
  back with all its saved bytes, past an early return; a saved function that runs into another one is left out with
  its log line, while a split in the same restore isn't logged; a saved end over free bytes is taken, and one into
  another function or of a matched function is refused with its line; a room guest takes a function the host's
  agent added.
- `tests/test_gba.py`, the GBA demo: the import misses `lerp`; an agent adds and matches it; the save opened
  elsewhere brings it back matched. Use a function whose C names no global until brief 71 is fixed. It needs agbcc,
  so it skips on a Mac until #397.
- `tests/test_ps3.py`: `function_at` with and without `exact`.

Not needed, after review: a check that "the next one starts at or after its end" (the overlap check covers it);
"inserted like a split's tail" (use `_add_function`'s insert); N64 tests (N64 has no `function_at`).

## The reporter's steps (write them in `{work}-for-the-reporter.md`)

1. Keep the Retro install and its data as they are (main uses `~/Decomp`, `app/edition.py:28-31`; nothing is
   shared).
2. Make sure the save folder is current (Retro saves it as they work; it's their git repo).
3. Run the converter into a new folder.
4. Install n-delic's decompdecomp, a build of main, which has #401 (merged 2026-12-15) and brief 61's `old_agbcc`
   (#395, merged 2026-12-18), with brief 71's fix added (not merged yet; on a Mac, #397 too, for agbcc). Open a saved
   project, choose the converted folder and their own copy of the game.
5. Send back the restore's log and counts: matched before (Retro) and after (main), and the lines naming the
   functions it couldn't put back.

After that, their project on main is brief 59's real-world test: the same workload on main's code.

## Deliverables

00-README.md's, for part 2 (PR #401), plus the converter and its output on the reporter's repository (counts and what
was dropped), and the reporter's steps. No co-author line: no code is taken from Retro's fork (the converter reads its
format).
