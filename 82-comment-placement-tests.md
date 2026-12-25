# Fix 82: the comment rules are tested without a compiler, and the paths left untested

Severity: low-medium (tests only, but the rules have broken three times). Read 00-README.md first for setup, tests and
the deliverables. Line numbers here are at `a7b46a0` (upstream/main, 2026-12-15); code moves, so find things by name
and give today's numbers in what you deliver. Branch: `test/comment-placement-without-a-compiler`.

## Why

A definition's comment goes in its file with it, and three bugs were fixed in that rule: every compile wrote the
comment (so a twin's note replaced a doc comment), any `// WORD:` counted as a reccmp marker (so `// NOTE:` comments
were dropped), and a `#pragma` wrapper's push wasn't popped when a later rewrite carried no comment. Those rules are
tested today, but the end-to-end tests need Visual C++ and a demo game, so CI runs none of them:

- `tests/test_forks.py:113-129`: `comment_above` with `//` and `/* */` lines, a blank line, a marker, `// NOTE:`, the
  start of a file; `marker_above` with and without an annotation above.
- `tests/test_forks.py:132-142`: `_pragmas_around` takes a wrapper with the comment inside it.
- `tests/test_pc.py:1359-1375`: a polish's comment lands above the definition, a new one replaces it once, a rewrite
  without one keeps the file's, and a non-polishing attempt writes none.
- `tests/test_pc.py:5699`: a polish's comment lands in the file.

Treat every claim below as a claim: check the code and tests at today's main, list what's already covered before adding
anything, and where a claim is wrong, say so to the user and in the PR.

## What to verify

- The parked-draft path (`app/forkengine.py:3347-3350`): a definition parked in an `#if` branch the build leaves out,
  its annotation and comment carried to where the build sees it, and a rewrite sent without a comment. Does the carried
  comment survive, and is it tested?
- `kept` with a wrapper (`:3354-3362`): a polish put `#pragma push` + comment + definition; a later rewrite without a
  comment must keep the file's comment inside the wrapper and not add a second push. `_pragmas_around` is tested alone;
  the `kept`/`above` interaction is not, unless `test_pc.py`'s function has a wrapper (check the demo source).
- A C++ method or constructor (`structor`, `:3386-3394`) with a comment: the rename path and the comment placement
  together.
- `_current_source(comment=True)` through an `#include`d source (`_SOURCE_INCLUDE`, `:2254-2277`): the comment above a
  definition in a file the unit includes.
- CRLF: `_rewrite` (`:96-115`) writes `os.linesep`; `comment_above` (`src/decompnet/forks/csource.py:122-137`) strips
  each line. A file written with `\r\n` and read back.
- Two definitions in one submission: one's comment must not attach to the other. `_place` takes the span of the named
  function (`:3315`), but a batch is cut up before that, and the cut leaves comments behind. `ForkEngine.one_definition`
  removes the other functions with `_pragmas_around`, which takes the comment above a definition only when there's a
  `#pragma` above it. Given `// A: adds one.`, `A`, `// B: doubles.`, `B`, removing `A` leaves both comments above `B`,
  and `comment_above` then gives both as B's. Project mode only writes a comment when polishing, so check whether a
  polish can send a batch. PR #424 (issue #420, open) does the same cut for ROM projects (`csource.without`), where the
  whole text is saved as the function's matched C. Since 2026-12-22 its `without` takes the comment out too, with a test.
  So project mode's `one_definition` is what's left: test it, and fix it the same way.
- `_pragmas_around` itself: PR #424 moves it to `csource.pragmas_around`, leaves the old name as an alias and changes
  which pragmas it takes. The review of 2026-12-25 asks to put it back in `forkengine.py` as main has it, so start after #424
  merges, see where it ended up, and add only what its tests leave out.
- Unmatch (PR #430, issue #330, merged 2026-12-22): `ForkEngine.unmatch` takes out the definition with the comment and the marker
  above it, but leaves a `#pragma` wrapper. Is the function's own comment gone, is the comment of the
  function before it still there, and what happens to a polish's `#pragma push` and `pop` around it?
- A comment-only submission (no definition): "send the complete definition of ..." (`:3316-3317`), not a comment
  written into the file.
- ROM mode: a polished function's comment lives in `matched_source` (`app/readable.py:108-113`); what a re-polish does
  with it, and whether the rules differ enough to need their own test.

## What the PR does

- A tool-free test for the placement rules that today only the PC end-to-end test covers. The decision `_place` makes
  from (the file's text, the submitted source, the names, `comment`) is worth a helper the test can call without a
  project, if `_place` can be split that way without changing behaviour; otherwise drive `_place` with the smallest
  project the tests already build (`tests/test_readable.py:86-120`) or a demo project. Say which you chose and why.
- Tests for whichever untested paths above are real, one test each, named for the behaviour.
- Nothing in the app changes unless a test finds a bug; if one does, that's a finding for the user, and the brief can
  grow a fix.

## Tests

The new tests plus the existing ones; ruff and the full suite as 00-README.md says. CI has no Visual C++, so say in
`PR.md` which tests run without tools and which still skip.

## Commit and PR

- Branch `test/comment-placement-without-a-compiler` from `upstream/main`.
- Suggested title: `The comment rules for a definition are tested without a compiler`.
- `PR.md`'s Tests section says what was already covered and what wasn't, and that the new tests fail if the placement
  rules regress.
- No `Co-authored-by:` line.
