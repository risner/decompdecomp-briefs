# Fix 33: PC data reads parse every program again when two projects take turns, and the .exe twice

Severity: low; the cost on a real game is unmeasured (measure it first, see "Decide first"). Read 00-README.md first
for setup, tests and the deliverable. Line numbers here are at `9f3194f`, an earlier head of PR #370
(brief 20), which rewrote `_programs_of` and has merged.

**Mostly open by n-delic: PR #474, approved by the user on 2026-12-28, not merged yet. Wait for it.** It keeps the parsed programs of eight projects, behind a lock (`_PROGRAMS_MAX`), which is the first two points of "What a fix
should do". At `edae77a` it still parses the .exe twice on a miss. When it merges, only that is left: measure it, and drop this brief if it's a few milliseconds.

## The problem

- `src/decompnet/consoles/pc/scratch.py`: `_PROGRAMS` (:2829) holds the parsed programs of one project for the
  whole app. `_programs_of` (:2848-2871) clears it before it stores the next (:2869-2870), so its one entry belongs
  to whichever PC project was read last.
- The app reads data for several projects at once: each agent has its own thread (`app/agents.py:696`), and a
  diff's values are read while agents work. With two PC projects open, a read for one finds the other's entry and
  parses all its programs again: `read_pe` of the .exe and each DLL, and `rebase` of each DLL to the address the
  project gives it (`project_template/tools/delink.py:93-...`, every base relocation, in Python). The next read for
  the other project does the same. One project at a time is unaffected.
- What reads it: `data_bytes` (:2879-...; the diff's values, `consoles/pc/__init__.py:431` and `:476`, and
  `app/forkengine.py:295`, which reads constants one by one) and `read_data` (:2901-...; it calls `_programs_of`
  up to three times, :2874-2876 through `_program_at`, :2915 and :2928; called from `app/tools.py:329`,
  `app/readable.py:167`, `app/forkengine.py:2659` and `:3978`).
- On every miss the .exe is parsed twice. `programs` (:931-936) parses every program functions.json names, the .exe
  too (its `""` entry, from functions.json's `"exe"`), and `_programs_of` drops that entry and parses
  `manifest["game"]["path"]` again (:2868). `tests/test_pc.py` counts it: `len(parsed) == 4` at :3868 is the .exe,
  engine.dll, logic.dll, then the .exe again. Both paths are `orig/<version>.exe` (written together at import,
  `scratch.py:3169` and `:3225`), so it's the same file read twice.

## Decide first

Time one miss on a big game (its .exe and DLLs): `_PROGRAMS.clear()`, then one `data_bytes`. If it's a few
milliseconds, post this as an issue rather than a PR. Also note how much memory one project's parsed programs
hold (a `PE` keeps its sections' bytes): that sets how many projects the cache can keep.

## What a fix should do

- Keep one entry per project (keyed by `root`), each still replaced when that project's files change, as #370's
  key does. Bound the number of projects kept (the least recently read is dropped first), sized from the
  measurement above; say in the PR what bound was picked and why.
- Keep #370's thread care: return the programs found or parsed rather than looking the key up again, and don't
  iterate the shared dict while another thread may change it (a lock is fine now that there's more than one entry).
- Parse the .exe once: when functions.json has modules, use `programs`' `""` entry instead of a second `read_pe`.
  `programs` reads the .exe first, so when the .exe and a DLL are both unreadable the error is still the .exe's;
  check that, and that a project with no modules still reads `manifest["game"]["path"]` as today.

## Tests

In `tests/test_pc.py`; `_project_with_dlls` (:3624 at main; it moved with #356) makes a project with DLLs.

- Two projects read in turn, several times: each one's programs are parsed once, not on every switch (count
  `read_pe` calls, as `test_a_dll_changed_in_the_project_is_read_again_without_the_program_changing` does at
  :3850-3887).
- More projects than the bound: the least recently read one is parsed again when it's next read, the others not.
- That test's counts drop by one per miss once the .exe is parsed once (4 becomes 3, and so on); a DLL changed in
  one project still makes only that project parse again.
