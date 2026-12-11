# Feature 65: a RetroReversing save opens in n-delic's decompdecomp, with the functions its import missed

Severity: medium. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `19328fd`
(1.0.11-alpha.3, main on 2026-12-10) for n-delic/decompdecomp, and at `6ec9a72` (main on 2026-12-11) for
RetroReversing/decompdecomp. Do after brief 61 (`old_agbcc`), so the matches built with it come back matched. The
research behind this brief was shallow: expect errors, and correct them. Branch (for part 2):
`feat/restore-adds-missed-functions`.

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

Two gaps stop it today:

1. **The format.** Main reads format 1 only (`saves.py:601-602`). Retro writes format 2, or 3 when it holds
   post-import discoveries (its `saves.py:44-57`): its agents' notes and verification records in side files
   (`notes.json`, `verification.json`), and keys main doesn't know.
2. **Functions in gaps.** A restore puts the saved layout back with `_apply_context` (`saves.py:725`) →
   `apply_remote_layout` (`app/engine/rooms.py:156`) → `_mirror_layout` (:201). A saved function whose address is
   inside exactly one unmatched local function becomes a split (:212-233); one whose address is inside no function
   is skipped (:211-213). Most of the import's misses are in gaps (brief 60: found from pointers and calls into code
   that had no function), so they'd be lost.

## Part 1: the converter (a one-off script, not a PR)

`~/tmp/decomp-PC/repro/retro_save_to_main.py` (00-README.md, "Other rules"): reads a Retro save folder and writes a
new folder main can open. Never changes the folder it reads.

- Accept formats 1, 2 and 3. Join the side files back into the manifest (Retro's `join_manifest`, its
  `saves.py` `SIDE_FILES`): `notes.json` → `notes`. Write `"format": 1`.
- Compare the two forks' manifests (`saves.py` `_manifest`, main :320-378, Retro :845-900) and drop every key main
  doesn't read. Say in the output what was dropped and how many entries each had (for example
  `function_compilers`, `verification`, `global_types`, `function_headers`, `released`, `project_folder`). Keep each
  `layout` entry's name, vram, size and status; check what Retro's extra fields on them mean (`gone`) and whether
  a `gone` entry should be left out.
- Retro's private headers (`function_headers`, names starting `exact_match_`/`local_source_`) are headers some
  matches compile against: check whether main can take them as unit headers, or whether those matches will need
  their declarations folded into the shared header. Count them.
- Copy `src/`, `best/` and `include/` (and anything else main's restore reads) as they are.
- Print counts: functions in the layout, matched C files, best C files, notes, set-aside, priority.

Test it on the reporter's repository (a clone over HTTPS, kept in the work directory): it converts, and main's
`saves.restore` gets past its format check and reads the manifest. A full restore needs the game, which the user
doesn't have: the reporter does that part.

## Part 2: a restore adds saved functions that fall in gaps (a PR to main)

In `_mirror_layout`, a saved function whose address is inside no local function, in ROM mode, where the console
can find a function at an address (`Console.function_at`, `consoles/__init__.py:306`; GBA `consoles/gba/__init__.py:113`,
PS3 :154):

- build it from the ROM at the saved address, with the saved size as its end (the save is the authority, and
  `function_at`'s own end is conservative, brief 62), inserted like a split's tail (:233-244: row, symbol);
- only if the whole range is free: no local function overlaps it, and the next one starts at or after its end;
- otherwise skip it, as today, and log one line naming it, so a restore says what it couldn't put back.

Also check the same for a saved function that's longer than the local one at the same address (brief 62's
extended ends, a pool the import left outside): is it applied today (`_join_saved_layout`, `saves.py:740`)? If not
and the extra bytes are free, extend it the same way; else log it.

Rooms (`apply_remote_layout`'s first caller) get this too: a guest's import that missed a host's function now takes
it. Check that's wanted (the host's layout is authoritative there, #107).

Tests (in `tests/test_saves.py` or where restore is tested; the GBA demo project, `projects/demo-gba`):

- a save whose layout has a function the import didn't find, in a gap: restored, with the ROM's bytes, and its
  saved C judged and matched;
- the same function overlapping a local one: skipped, with the log line;
- a room guest gets the host's gap function.

## The reporter's steps (write them in `{work}-for-the-reporter.md`)

1. Keep the Retro install and its data as they are (main uses `~/Decomp`, `app/edition.py:28-31`; nothing is
   shared).
2. Make sure the save folder is current (Retro saves it as they work; it's their git repo).
3. Run the converter into a new folder.
4. Install n-delic's decompdecomp (a build with part 2 and brief 61), Open a saved project, choose the converted
   folder and their own copy of the game.
5. Send back the restore's log and counts: matched before (Retro) and after (main), and the functions it couldn't
   put back.

After that, their project on main is brief 59's real-world test: the same workload on main's code.

## Deliverables

00-README.md's, for part 2, plus the converter and its output on the reporter's repository (counts and what was
dropped), and the reporter's steps. No co-author line: no code is taken from Retro's fork (the converter reads its
format).
