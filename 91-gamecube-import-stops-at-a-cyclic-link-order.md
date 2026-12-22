# Fix 91: a GameCube game whose code is in two sections can't be started: "Cyclic dependency ... link order"

Severity: medium-high (the game can't be started at all, and a tester is waiting). Read 00-README.md first for setup, tests
and the deliverables. Line numbers here are at `33510fe` (upstream/main on 2026-12-22). For issue #316, assigned to the
user. Branch: `fix/gamecube-cyclic-link-order`.

The work has two steps, and the reporter's answer comes between them. **Do step 1, then stop and report.**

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

What the app did, from the reporter's log (`~/tmp/I379/fullLog.txt`, 2026-12-10 17:05):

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

From dtk v1.8.4's source. Nothing was run, so treat it as a lead:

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

## Step 1: a test build that tells us

**First, try to reproduce it without the game.** `~/tmp/I379/fakedol.py` builds a small `.dol` with the same two code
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

**The test build.** The user makes it on their fork, as for the last two: branch `release/316-test-2`, whose version change
is `~/tmp/I379/I316-test-release-a3-version.diff`. Prepare the same diff for today's version. If the reproduction didn't
settle it, make the test build with dtk 1.9.1's pin too, so one test answers both questions. The PR doesn't have that pin.

**Tests for step 1:** a console whose `create_project` writes a config file and then raises: the copy is there, the project's
folder is gone, the error names the copy, a second failure replaces it, and a copy that can't be made leaves the first error
as it was. For the dtk run: the command is built only for this error. None needs dtk or a game.

**Then stop.** Tell the user what the reproduction showed, and draft the message for #316. It should ask for the three
files and the debug output, and say that they hold no game code.

## Step 2: the fix, once the cause is known

In the order to consider them:

1. **dtk 1.9.1**, if it fixes it: the five `url`s and `sha256`s of `[dtk]` in `src/decompnet/toolchains.toml` (:750). It is
   every GameCube and Wii project's analyser, so check more than this game:
   - An existing project keeps its `symbols.txt` and `splits.txt`: does it still rebuild, with nothing changed in them?
   - The repairs read dtk's messages (`_OVERLAP`, `_MISSING_FUNCTION`, `_DOL_ERROR`, `_drop_module`): are those the same?
   - **PR #415 (brief 57)** has a table made from v1.8.4's signatures, with a `DTK_VERSION`. If it has merged, make the
     table again.
2. **A repair in `create`'s loop:** give the units of the cycle one split of their own in `splits.txt`, so dtk has no edge
   between them, and analyse again. Coarser files for that stretch of code, but the game starts. It must stop when the same
   cycle comes back.
3. **A fix in dtk**, if it's its bug and 1.9.1 has it too. The user decides whether to send one.

## Afterwards: issue #377

The same game is the first that can answer it. `_create_code_sources` (:816) gives `.text3`'s code a `.c` file and a
`.text3` line in `splits.txt`, but CodeWarrior puts its code in `.text`. Does the link still work once such a file matches
and is linked? Test it with the synthetic program. If it fails, that's its own brief.

## Not in this PR

- `fix/316-first-build-sections` on the user's fork (`948af9f`, `~/tmp/I379/I316-first-build-sections.diff`) names the
  section in the first analysis's overlap hint as dtk does then. It was never sent as a PR. The reporter's game gets past
  that point without it. Look at whether main still needs it, and say so.
- The disc image and folder problems of the same issue: done (#389, #411, #412).
- Opening a project-mode folder again (#400).

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong. Don't name
the game in code, tests, commits or the PR.
