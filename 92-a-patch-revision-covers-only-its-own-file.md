# Fix 92: an agent's patch goes stale when another function changes, and big projects can't use patches at all

Severity: medium (agents lose finished work and compile again; nothing is matched wrongly). Read 00-README.md first for
setup, tests and the deliverables. Line numbers here are at `33510fe` (upstream/main on 2026-12-22). Part of issue #393:
its item 1, the file cap of item 3, and the constructor bullet of item 4. Branch: `fix/patch-revision-own-file-only`.

All of it is in `snapshot` (`src/decompnet/app/compile_tools.py:64`), so it's one PR. Briefs 93 and 94 have the rest of #393.

## Background

`function_brief` gives an agent a revision: a hash of what its function is built from. `compile_patch` and `try_recipes` take
it back and refuse when it changed ("Stale revision"). `try_recipes` also checks it after its builds, and throws the batch's
result away when it differs. The revision guards the edit, not the match: what's kept always goes through the ordinary judge.

## The problems

**1. Work on other functions changes the revision.** `snapshot` hashes every file under `config/` (:95). The app writes files
there for the whole project:

| Console | File | Written by |
|---|---|---|
| PC, Xbox | `functions.json` | `rename_symbol` (`consoles/pc/__init__.py:529`), a constructor's first compile (it names the function), `split_file`, joins |
| PC, Xbox, DS | `file_compilers.json` | `try_compiler` on another file |
| PC, Xbox | `file_flags.json` | `search_flags` or a split, on another file |
| GameCube, Wii, DS | `symbols.txt` | `rename_symbol`, polishing |
| GameCube, Wii | `splits.txt` | splits and joins |

Each one makes every brief in the project stale. `docs/COMPILE_PATCHES.md` says only this file's compiler counts.

**2. The scan stops at 4,096 files and folders** (`MAX_FILES`, :24), and then all three tools refuse the project. It counts
everything it walks past, `src/` included, not only what it hashes. A PC game of 7,000 source files can't use them, and most
public decomps probably can't either.

**3. Perhaps: a constructor has no revision.** `_attempt` (`app/forkengine.py:3397`) finds a constructor or destructor by the name
the agent gave its class (`CFoo::~CFoo`). `snapshot` looks only for `_names`, which has that name once a sync has read it
(:1336). Before that, does `function_brief` say "Add the definition with compile_and_diff first" about a definition that is
there? Not confirmed: try it on the PC demo first, and drop this part if it doesn't happen.

## What the PR does

1. **Leave out of the revision what the app writes for the whole project, and put back this file's part.** The console knows
   which files those are, so it says so (no `if` on a console in shared code): the files to leave out, and what this source
   file gets from them. The default is none left out, as today: an unknown file going stale is the safe side.
   - This file's compiler is in the revision already (`settings['file_compiler']`). **Its flags aren't** (`Console.file_flags`):
     add them before `file_flags.json` is left out, or a flag change would no longer be seen.
   - The target object is in it too, and it's cut out by these files. So a split, or a symbol that changes this unit's
     target, still makes the brief stale, as it should.
   - PC's `tools/names.py` also reads `functions.json`'s `names` when it writes the unit's object. A callee's new name changes
     that object, but the rename also rewrites the callers' source, which is hashed. Check that this holds for every caller.
   - `config.yml`, `set_aside.json` and the rest of `config/`: decide each one, and say why in the PR.
2. **Count only what's hashed towards the cap**, and don't walk `src/` for more than its headers. Then measure `function_brief`
   on a project of 7,000 sources and on one public decomp: it runs at every brief, and twice for each batch. If the walk is
   slow, say so with the numbers before adding a cache. The 32 MiB limit on content stays.
3. **The constructor**, if it's real: `snapshot` looks for the name `_attempt` would.
4. `docs/COMPILE_PATCHES.md`: what the revision covers, and the cap.

## Tests

In `tests/test_compile_tools.py`, beside `test_the_apps_own_manifest_bookkeeping_does_not_invalidate_the_brief` (its `rig` needs
no compiler):

- For each file in the table: a change for another function or file leaves the revision as it was.
- For each: this file's own compiler, flags or target object changes it. The flags' test must fail if they're left out.
- An unknown file in `config/` still changes it.
- A batch is applied although another function was renamed while it ran.
- A project with more than 4,096 sources gets a brief; too many inputs are still refused.
- `test_a_changed_compile_input_rejects_the_old_revision` passes as it is, or the PR says which input changed sides and why.

On the PC demo (needs Visual C++, so not in CI): rename another function between the brief and the patch.

## Not in this PR

- How many builds a preview takes (brief 93), and which consoles offer the tools (brief 94).
- PC's `build.ninja` makes every object depend on `functions.json`, so a rename also builds everything again. Not looked at.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
