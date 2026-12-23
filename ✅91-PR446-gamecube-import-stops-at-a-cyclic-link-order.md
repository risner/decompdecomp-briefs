# Fix 91: a GameCube game whose code is in two sections can't be started: "Cyclic dependency ... link order"

Severity: medium-high (the game can't be started at all, and a tester is waiting). Read 00-README.md first for setup, tests
and the deliverables. Line numbers here are at `33510fe` (upstream/main on 2026-12-22). For issue #316, assigned to the
user. Branch: `fix/gamecube-cyclic-link-order`.

The work has two steps. **Both are done (2026-12-23), in one PR; the reporter tests the next alpha.** The evidence (`I379/`), the reproduction
(`repro/`) and step 1's files are in `~/tmp/pr446/`.

## What step 1 found

- **Reproduced without the game:** `repro/cycledol.py` makes the program, `repro/cycle.py` analyses it as the app does.
  One analysis works and the next gives the cycle, with the log's unit names (`auto_destroy_global_chain_..._1`).
- **The cause, from dtk's code and that program:** dtk doesn't recognise the real `.ctors` (here: more than one null at
  its end) and names it `.rodata`, so the real `.dtors`, the first list of functions it does recognise, becomes `.ctors`.
  In the log, `.rodata4` is the section after `.text3`, where `.ctors` goes. The first analysis writes `_dtors` and `_ctors`
  at one address; read back, the second replaces the first, so `apply_dtors_signatures` no longer runs. `.dtors` lists
  `__destroy_global_chain` twice, which gives the `_1` and closes the cycle.
- **dtk 1.9.1 gives the same cycle.** Its #152 is about something else. Step 2's option 1 is out.
- **Naming the two sections `.ctors` and `.dtors` in `splits.txt`, and analysing again, removes it** with both versions.
- **Confirmed on the reporter's game:** they made the files by hand and posted them on 2026-12-23 (`I379/2026-12-23/`).
  `_dtors` and `_ctors` are both at 0x8005C3A0, in a section named `.ctors`; there is no `.dtors`; the section before it,
  `.rodata4`, is 0x40 bytes at 0x8005C360. No test build is needed: the reporter tests the next alpha.
- dtk's debug log has the game's strings, so only its lines about the link order are kept.
- On a Mac, GameCube builds fail in the default toolchains folder, whose path has a space: brief 98. Until then, set
  `DECOMPNET_TOOLCHAINS` to a symlink to it without one.

## What happens

The game's `main.dol` has two `.text` sections. dtk (decomp-toolkit, pinned at v1.8.4) analyses it, and the import stops:

    Failed: While processing object 'main.dol' (module ID 0)
    Caused by:
        Cyclic dependency encountered while resolving link order: auto_fn_8004D674_text3 -> auto_fn_8004D6EC_text3 -> ...
        -> auto_03_8004F4C8_text3 -> auto_fini_cpp_exceptions_text3 -> auto_destroy_global_chain_text3_1
        -> auto_03_8004D65C_text3

The disc image and its `main.dol` give the same error, on 1.0.11-alpha.3 and on the user's test build of alpha.2.
Everything named is in `.text3`, the lower code section, which `_unique_sections` (`consoles/gc_wii/scratch.py:525`)
renamed from `.text`.

What the app did, from the reporter's log (`I379/fullLog.txt`, 2026-12-10 17:05):

1. dtk stops at "Overlapping functions" at 0x80057968. `_overlap_hint` (:652) declares it.
2. dtk gets through. Read back, it stops at "Multiple sections with name .text".
3. `_unique_sections` names them `.text3` and `.rodata4`, and deletes `symbols.txt`.
4. The overlap again, and its hint again.
5. **dtk gets through:** it writes `symbols.txt` and `splits.txt`, and 339 objects.
6. `configure.py` runs, ninja runs dtk again on those two files, and **that** run finds the cycle.
7. `create`'s repair loop (:841) has no repair for it. `ForkEngine.create_scratch` deletes the project's folder
   (`app/forkengine.py:851`).

So one analysis works, and the next one, which reads back what it wrote, doesn't. The two files on disk at the end are the
ones that give the cycle, and nobody can see them: the reporter was asked for them three times.

## What is known about the cause

This was the lead before step 1; "What step 1 found" replaces it:

- `resolve_link_order` (`src/util/split.rs`) adds an edge from each split to the next one in every section, then sorts. A
  cycle means two sections have two units in opposite orders. It skips the first split of `.ctors` and `.dtors`.
- In `.text3` the order runs from 0x8004D65C up to 0x8004F4C8. The two units that close the cycle are the functions that
  `.dtors` lists first: `__destroy_global_chain` and `__fini_cpp_exceptions`.
- `apply_dtors_signatures` (`src/analysis/signatures.rs`) gives those `.dtors` entries to a unit named
  `__init_cpp_exceptions.cpp`, whatever unit their functions are in.
- **dtk 1.9.0 changed exactly that**, and 1.9.1 corrected it: "signatures: keep ctors/dtors splits with the unit that owns
  them" (its #152, `130d2413`) and "Fix cyclic link order regression from #152" (`642a7d2b`). The entry now goes to the unit
  its function is already in. Both came out on 2026-11-15. This may be the whole fix, or not touch it: #152 is about splits
  the project already has, which is what differs between steps 5 and 6.

## Step 1: a test build that tells us (done)

**First, try to reproduce it without the game.** `I379/fakedol.py` builds a small `.dol` with the same two code
sections. It has no `.ctors` or `.dtors`. Add them, with functions in the lower section that match dtk's signatures for
`__destroy_global_chain`, `__fini_cpp_exceptions` and `__init_cpp_exceptions` (`assets/signatures/`), in different orders.
Import it with dtk 1.8.4, then with 1.9.1. If 1.8.4 gives this cycle and 1.9.1 doesn't, step 2's first option is the fix,
and the program is its test. Stop at half a day: the reporter can answer it too.

**Then the change, for every project-mode console:**

- **When `create_project` fails, keep the project's `config/` folder** before `create_scratch` deletes the rest: copy it to
  `.decomp/failed-import/<slug>` in the user's Decomp folder, replacing the last one. For GameCube and Wii that is
  `config.yml`, `splits.txt` and `symbols.txt`: names, addresses and hashes.
  - Don't keep the whole folder. It holds the game (`orig/`), and `_free_slug` (:814) would then name the next try `-2`.
  - Check what the other consoles put in `config/`. Copy only text the app or its tools wrote, never the game's bytes.
  - Copying must never hide the import's own error: if it fails, log that and raise the first one.
- **The import's error says where the copy is**, so that a reporter can attach it.
- **On this error only, ask dtk why.** `dtk -L debug dol split ...` logs each edge as `Adding dependency A (address) -> B
  (address)`. Run it once more and keep the output beside the files. It works on what is there, so run it before the folder
  goes. That is GameCube code: it belongs in `consoles/gc_wii/`.

**The test build.** The user makes it on their fork, as for the last two: branch `release/316-test-3` (`-test-2` was alpha.3's), whose version change
is `I379/I316-test-release-a3-version.diff`. Prepare the same diff for today's version. If the reproduction didn't
settle it, make the test build with dtk 1.9.1's pin too, so one test answers both questions. The PR doesn't have that pin.

**Tests for step 1:** a console whose `create_project` writes a config file and then raises: the copy is there, the project's
folder is gone, the error names the copy, a second failure replaces it, and a copy that can't be made leaves the first error
as it was. For the dtk run: the command is built only for this error. None needs dtk or a game.

**Then stop.** Tell the user what the reproduction showed, and draft the message for #316. It should ask for the three
files and the debug output, and say that they hold no game code.

## Step 2: the fix (done)

`_name_ctors_dtors` in `create`'s loop: on this error, when `symbols.txt` has the `_dtors` label in a section named `.ctors` and
there is no `.dtors`, both sections get their names and dtk analyses again. The synthetic program's import then finishes.
Its `main.dol` differs only in addresses, because the program has gaps between sections that the linker closes.

- If the reporter's game still gives a cycle, the fallback is one split for the cycle's units in `splits.txt`: coarser files
  for that stretch of code, but the game starts.
- Whether dtk should be told of the bug (it's in 1.9.1 too) is the user's decision.

## Afterwards: issue #377

Brief 12. It's worse than linking: no function of the renamed section can be matched at all.

## Not in this PR

- `fix/316-first-build-sections` on the user's fork (`948af9f`, `I379/I316-first-build-sections.diff`) names the
  section in the first analysis's overlap hint as dtk does then. It was never sent as a PR. The reporter's game gets past
  that point without it. Look at whether main still needs it, and say so.
- The disc image and folder problems of the same issue: done (#389, #411, #412).
- Opening a project-mode folder again (#400).

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong. Don't name
the game in code, tests, commits or the PR.
