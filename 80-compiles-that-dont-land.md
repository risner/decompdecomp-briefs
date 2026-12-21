# Fix 80: a compile whose code or comment doesn't reach the file fails, not "matches"

Severity: medium-high: the database and the decomp can disagree silently, and the app reports a match for code the file
doesn't have. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `a7b46a0`
(upstream/main, 2026-12-15); code moves, so find things by name and give today's numbers in what you deliver. Branch:
`fix/compiles-that-dont-land`.

## Why

On an Xbox game, polishing helpers sent a comment saying what each of 18 functions does, every rewrite was accepted,
and none of the comments reached the project's file. The database kept them; the decomp didn't. The comment's
placement was fixed afterwards, but not the reason it could go unnoticed: nothing in the compile path checks that the
text it just wrote is the text the file now holds. The app computes the file's new text, writes it, builds, and judges
the build. A write that lands wrongly, or not at all, is judged as the file's old code; if the old code matched, the
result says "still matches" and the rewrite is recorded against code the file doesn't have.

That is the class of bug worth closing, not the one comment. Treat every claim below as a claim: verify it, and where
it's wrong, say so to the user and in the PR.

## What to verify

Where a function's definition is written:

- `ForkEngine._place` (`src/decompnet/app/forkengine.py:3311-3370`) computes the file's new text (`after`) from the
  file's current text (`before`) and the agent's source. `_attempt` (`:3372`) writes it with `_rewrite(path, after)`
  (`:3458`) and never reads it back. Everything else follows `attempt`: polishing (`app/readable.py:291-307`), the
  permuter (`app/permute.py:380`), twins (`app/twins.py:721-747`), rooms (`app/collab.py:418`, `:1021`), saves
  (`app/saves.py:849`), the route (`app/routes/projects.py:214`) and the engine's judging wrapper
  (`app/engine/judging.py:120-170`).
- `app/compile_tools.py:225-260` (`preview`) calls `_place` itself and writes with `path.write_text(after,
  encoding="utf-8")` (`:250`), a second writer of the same computed text. Check what its error paths restore.
- `_rewrite` (`forkengine.py:96-115`) is not `write_text`: it converts `\n` to `os.linesep`, reads the old bytes, finds
  the first differing 4 KiB block, seeks there, writes the rest and truncates; when the bytes are equal it only
  `os.utime`s. There's no fsync, and nothing checks that what it wrote is what the file now returns. The tree lock
  (`:3402`) covers decompdecomp's own writers, not a build tool or the user's editor.
- PR #430 (issue #330, open) adds a third writer, `ForkEngine.unmatch`: the user takes a matched function's definition
  out of its file. It writes with `_rewrite` too. It seems safe already: after the build it refuses when the function
  still matches, which is what a write that didn't land gives. If it has merged, check that, and use the same landing
  check there only if it costs nothing.
- `edit_file` (`:4283`) writes text that isn't a definition: `replace_once` (`src/decompnet/textedit.py:45`) already
  refuses an `old` that isn't found once, and `_edit_source`/`_edit_shared` (`:4297-4400`) write with `_rewrite` and
  rebuild. Check whether they verify the edit landed, and whether the same check fits them.

Answer these with evidence, not judgement:

1. Can a compile be accepted while the file lacks the agent's code today? Construct it: make the write a no-op (or
   write `before` instead of `after`) and run an attempt on a function that already matches. Does the result say
   "still matches"/"MATCH"? Does `_commit_paths` (`:3579`, `:3588`) report success on an unchanged file? Record the
   exact text the agent sees.
2. What must the check compare? Two candidates catch different bugs: (a) the file's bytes equal `after` (catches
   truncation, CRLF/encoding, concurrent writers, a no-op `_rewrite`); (b) the definition the agent sent is in the file
   at the span `_find` gives, with the comment above it when `comment=True` (catches `after` itself placing the code
   somewhere the build doesn't read: a parked `#if` branch, a second definition, the wrong file). Decide whether both,
   and why.
3. Where does it run? After `_rewrite(path, after)` (`:3458`) and before `_build_unit` (`:3478`), so nothing is built,
   recorded or committed when the write failed; and in `compile_tools.preview` after its write. Check that the claim
   bookkeeping (`:3404-3415`) and `undo()` (`:3469`) leave the project as it was when the check fails.
4. What does a failure say and do? A `NetworkError` naming the function, the file and what's missing, with `before`
   restored through `_rewrite` and nothing recorded, is the shape the rest of the file uses (`:3490-3498` undoes a build
   error this way). Verify that a raise here reaches agents as a normal refusal, not a crash, and that a helper's
   session continues.
5. What does it cost? `_rewrite` already reads the file, so it can hand back the bytes it read/wrote instead of a
   second read; units can be a megabyte. Measure a compile before and after on a real project if you have one.

## Reproducing it

Tool-free: `tests/test_readable.py:86-120` builds a project in `tmp_path` with a monkeypatched `_current_source`; do the
same and monkeypatch `decompnet.app.forkengine._rewrite` (or the write it uses) so the write is a no-op, then call
`net.attempt` for a function whose file already holds matching C, with different C. Today it should report "still
matches" while the file is unchanged; after the fix it must refuse and name the file.

The comment half of that incident is the same failure shape with `comment=True`: a polish whose comment the file doesn't get.
`tests/test_pc.py:1359-1375` is the end-to-end test for the comment; check it still passes and add a no-landing case if
it doesn't cover one.

## Tests

- One tool-free test in `tests/test_forks.py` (or `test_readable.py`, next to its project fixture) for the no-op write,
  and one for a definition that `after` places where the build can't see it (the parked `#if` branch, if `_place` can
  still do that).
- Keep the PC end-to-end test passing; if the check needs a new case there, add it to the same test, not a new one.

## Commit and PR

- Branch `fix/compiles-that-dont-land` from `upstream/main`.
- Suggested title: `A compile whose code doesn't reach the file fails instead of counting as a match`.
- `COMMIT.txt`: what the incident saw (by kind: an Xbox game's 18 polished functions), and that the check is about every
  write, not comments.
- `PR.md`: "What it fixes or adds" is the silent divergence; "Tests" names the no-op test and says it passes before the
  change only by reporting a false success.
- No `Co-authored-by:` line.
