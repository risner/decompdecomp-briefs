# Fix 81: a brief shows the definition's comment wherever it shows the definition

Severity: medium: agents rewrite, redraft and copy a function without seeing the one line that says what it does. Read
00-README.md first for setup, tests and the deliverables. Line numbers here are at `a7b46a0` (upstream/main,
2026-12-15); code moves, so find things by name and give today's numbers in what you deliver. Branch:
`feat/brief-shows-the-definition-comment`.

## Why

The comment right above a definition is treated as the function's: `csource.comment_above`
(`src/decompnet/forks/csource.py:122-137`), and polishing's brief shows it (`app/readable.py:112` passes
`comment=True`). Only polishing's brief does. The general brief slices the definition alone (`app/forkengine.py:2880-2882`),
and `_current_source` (`:2254`) defaults to `comment=False`; its other callers (`:2249` a similar matched function's
source, `:2915` a "looks like" function's, `:2966` a twin's, `:2425` `is_asm`, `:4109` the unresolved-lines check) never
ask for the comment. So a decompiling agent, a redraft, or an agent following a twin's code never sees the comment,
though the file has it and it says what the function does: the names it would pick and the behaviour it should keep.

Treat every claim below as a claim: verify it, and where it's wrong, say so to the user and in the PR.

## What to verify

- Which call sites show text to an agent and which parse it. Showing is `brief()`'s "Current source" (`:2880-2882`),
  the similar/looks-like source (`:2249`, `:2915`), the twin's source (`:2966`) and polishing (`readable.py:112`).
  Parsing is `is_asm` (`:2425`, which matches `_ASM_DEF` at the text's start: a comment above would stop it matching)
  and `_unresolved_lines` (`:4109` → `unresolved.used_by(code, missing)` in `forks/unresolved.py`, which would count
  names written in a comment as used). Verify both break with a comment, and that the change is per call site, not a
  new default on `_current_source`.
- What a non-polishing write does with a comment it was sent: `_place` (`:3321-3324`) takes the comment into the span
  only when `comment=True`; otherwise the file's comment stays above (`:3354-3356`) and `code` (`:3323`) excludes it, so
  `_record` stores the definition without it. Verify no duplication and no loss, and what the agent is told (it may
  believe its comment was written).
- Whether showing it invites the incident that made writing the comment polishing's alone: a twin's note or an agent's
  scratch comment replacing a forked decomp's doc comment. A brief that shows the comment should say whose it is and
  that only polishing rewrites it (one line near
  "Send compile_and_diff the complete function definition" at `:2939-2941`), or the comment should be shown only in the
  steps that rewrite a matched function (redraft, polishing). Decide from what the code does and say why in the PR.
- ROM mode: `readable.py:108-113` returns `matched_source` for a ROM project, comments included; check what the ROM
  brief shows and whether `comment_above` is involved there at all.

## Reproducing it

A temp project like `tests/test_readable.py:86-120` (monkeypatched `_current_source` or a real file in `tmp_path`) with
`// Does X.` above a function: today `brief()` shows the definition without the line; polishing's brief shows it. Read
both before changing anything, and compare with the ROM path.

## Tests

- A tool-free test that `brief()` shows a definition's comment (temp project, a file with the comment above the
  function, assert the brief holds it).
- A regression that `is_asm` still finds an asm definition with a comment above it, and that `_unresolved_lines` doesn't
  count a name only mentioned in a comment (if the change reaches it).
- A PC end-to-end only if the existing one can't cover it.

## Commit and PR

- Branch `feat/brief-shows-the-definition-comment` from `upstream/main`.
- Suggested title: `Agents see the comment above a function's definition in their brief`.
- `PR.md`: "What changed" per call site (show vs parse, and why the parsing ones keep the definition alone); "Not in
  this PR" if the write side stays as it is (only polishing writes a comment).
- No `Co-authored-by:` line.
