# Fix 13: a program whose headers run past the end of the file crashes the PC reader with a Python error

Severity: low. Read 00-README.md first for setup, tests and the deliverable. Found by a local scan of every `.exe`
on the user's Mac (PR 345's testing), which ran decompdecomp's own `scratch.game_info` on each one.

## Background

When a user drops a program on the app, `forkengine.create_scratch` calls `console.game_info(game)`
(`app/forkengine.py:822`), which for PC is `scratch.game_info` (`consoles/pc/scratch.py:600`). It is meant to
either return the game's facts or raise `ForkError` with a sentence the user can act on ("decompdecomp can't
start this program: ..."). One program that's cut short, or whose headers say more than the file holds, gets a
Python `struct.error` instead.

## Files (lines at main db5a81c)

- `src/decompnet/consoles/pc/scratch.py`
  - `PE.directory` (:169-172): `struct.unpack_from("<II", self.data, self.directories + DIRECTORY_BYTES * number)`
    with no check that the table is inside the file.
  - `_pe_header` (:254-260), `is_pe` (:263-268): check the DOS and PE headers and the optional header's magic,
    not that the optional header and its data directories fit in the file.
  - `read_pe` (:271-292): reads the optional header's fields and the section headers with `struct.unpack_from`,
    unchecked, then `_imports` (:295), which calls `pe.directory(IMPORTS)` first (:297).
  - `describe` (:529-576) also reads header fields (machine, optional header size, linker version, section names)
    without length checks; it got past this file, but should be checked too.
  - `game_info` (:600-...) calls `describe`, then `read_pe` (:606).
  - `find_modules` (:770-...) reads every DLL beside the game: it checks `is_pe(data[:PE_PROBE_BYTES])` (:793),
    `describe` and `blockers`, then `read_pe(data)` (:800). A broken DLL in a game's folder would crash the whole
    import instead of being left out with a reason (`left_out`, as it does for a DLL of another machine).
  - Other `read_pe` callers: :818, :867, :2721, :2934, `debuginfo.py:70` and `:441`.

## The problem, as seen

```
File "src/decompnet/consoles/pc/scratch.py", line 606, in game_info
  pe = read_pe(data)
File "src/decompnet/consoles/pc/scratch.py", line 291, in read_pe
  pe.imports = _imports(pe)
File "src/decompnet/consoles/pc/scratch.py", line 297, in _imports
  rva = pe.directory(IMPORTS)[0]
File "src/decompnet/consoles/pc/scratch.py", line 171, in directory
  return struct.unpack_from("<II", self.data, self.directories + DIRECTORY_BYTES * number) \
struct.error: unpack_from requires a buffer of at least 140 bytes for unpacking 8 bytes at offset 132 (actual buffer size is 133)
```

The file was `ext/standard/tests/file/windows_acls/tiny.exe` from php-src: a 133-byte hand-made "tiny PE" (the
PE header at offset 4, overlapping the DOS header, `KERNEL32.dll` named inside the headers). Windows will run it,
but its optional header says it has more data directories than the file has bytes for. Real games won't look like
this, but a cut-off download or a damaged copy can, and so can a DLL beside a game.

## How to reproduce

The file is public (php-src, PHP License), but don't commit it: build a file like it in the test.

1. Download it to a scratch folder, outside the repo:
   https://raw.githubusercontent.com/php/php-src/master/ext/standard/tests/file/windows_acls/tiny.exe
   (133 bytes, sha1 `f5ba70e4594e957c6d25edcafb4b525eded71f36`).
2. From a clone:
   ```
   uv run python -c "from pathlib import Path; from decompnet.consoles.pc import scratch; scratch.game_info(Path('/path/to/tiny.exe'))"
   ```
   Today: `struct.error`. After the fix: `ForkError` with a sentence.
3. For the test, a synthetic file is enough: take `_tiny_exe(code)` (`tests/test_pc.py`, its helper for small
   32-bit programs) and cut it inside its optional header's data directory table, or set its section count or
   optional-header size so they run past the end. Also cut one inside the section table, and one inside the import
   directory it points to.

## What the fix should do

- A program whose headers (optional header, data directory table, section table) don't fit in the file is
  refused with a `ForkError` sentence: say that the file looks cut short or damaged, and that the game's own
  `.exe` from its install is what's needed. Keep the voice of the existing messages in `blockers()` and `read_pe`.
- Choose one place for the check. Either `is_pe`/`read_pe` check the lengths before reading, or `read_pe` turns
  a `struct.error` while reading headers into the `ForkError`. A length check is clearer; a catch-all at the
  boundary also covers what a length check forgets. Whichever is chosen, `PE.directory` must not read past the
  end: a directory outside the file reads as (0, 0), like a program without one.
- Imports whose descriptors or names point outside the file are already handled by `pe.read` returning short
  data (`_imports` breaks on a short read). Check that this holds once the directory read is safe.
- `describe` should give the same sentence for a file too short for its fields, not a `struct.error`.
- `find_modules`: a DLL that can't be read is left out with a reason (a new constant beside `OTHER_MACHINE`,
  `LATER`, `NO_ROOM`), not a crash, so the game still imports.

## Tests to add

- `game_info` on a program cut inside its data directory table, its section table and its optional header: each
  raises `ForkError` (not `struct.error`), with the new sentence.
- `read_pe` on a program whose import directory points past the end: reads with no imports, no crash.
- `find_modules` with a game folder holding one good program and one cut-off DLL: the DLL is in `left_out` with
  the reason; the program still imports.
- Existing PE tests must still pass (`tests/test_pc.py`, `tests/test_pc_debug.py`, the Xbox tests, which share
  the reader through `consoles/xbox/scratch.py`).

## Related

- PR 345 doesn't touch these files. Its scan script, `~/tmp/pr345/exescan.py`, can be run again after the fix:
  `errors.txt` should then have no `struct.error` (a ForkError is a verdict, not an error).
- Check open PRs that edit `consoles/pc/scratch.py` before starting (see 00-README.md's list).
