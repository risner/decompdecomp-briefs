# Fix 18: a 64-bit game's own .pdb is always left out as "another build"

Severity: medium. Read 00-README.md first for setup, tests and the deliverable. Found while writing the fix for
brief 13. Line numbers are at main `a9adb47` (2026-12-02).

## What the user sees

A 64-bit game shipped with its .pdb (or with the .pdb put beside it) is imported without its debug information. The
import log says:

```
game.pdb is the program database of another build of the game (its signature isn't the one the program names):
left out, as its addresses aren't this program's
```

though the .pdb is the game's own. A 32-bit game with the same .pdb works.

## Why

`debuginfo.py:39` gives the debug directory's place in the optional header as `96 + 6 * 8`: PE32's data
directories start at 96. PE32+ (a 64-bit program) has an 8-byte image base and no base of data, so its directories
start at 112 (`scratch.py:205`, `DIRECTORIES_AT`). `codeview` (`debuginfo.py:61`) reads `opt + DEBUG_DIRECTORY_AT`
(`:69`) for every program, so for a 64-bit one it reads directory 4, the certificate table, not 6, the debug
directory. An unsigned program's certificate table is (0, 0), so `codeview` returns None; a signed one's address is a
file offset, not an address in the image, so it reads nothing useful either.

`find` (`debuginfo.py:477`) then refuses every .pdb it finds: `if record is None or not _matches(found, record)`
(around `:496`) treats "no CodeView record" as "another build". So the 64-bit .pdb is never used, and the name a
CodeView record gives (a .pdb named other than the program) is never looked for.

## Files

- `src/decompnet/consoles/pc/debuginfo.py`
  - `:39` `DEBUG_DIRECTORY_AT` (PE32's offset only).
  - `codeview` (`:61-85`): reads the directory itself with `struct.unpack_from` (`:69`), then calls `read_pe`
    (`:70`) anyway.
  - `find` (`:477-...`): uses `codeview`'s record to find and check the .pdb.
- `src/decompnet/consoles/pc/scratch.py`: `PE.directory` (`:169-172`), `DIRECTORIES_AT` (`:205`), and the
  directory numbers (`:207`: `EXPORTS, IMPORTS, EXCEPTIONS, BASE_RELOCATIONS`).

## How to reproduce

From a clone:

```
uv run python -c "import struct, sys; sys.path.insert(0, '.'); from tests.test_pc import _tiny_exe64; from decompnet.consoles.pc import debuginfo; e = struct.pack('<IIHHIIII', 0, 0, 0, 0, 2, 33, 0x201C, 0x41C); r = b'RSDS' + bytes(16) + struct.pack('<I', 1) + b'game.pdb' + bytes(1); print(debuginfo.codeview(_tiny_exe64(bytes.fromhex('c3'), e + r, {6: (0x2000, 28)})))"
```

Today: `None`. After the fix: `('RSDS', b'\x00...', 0, 1, 'game.pdb')`.

(A 64-bit program whose debug directory, data directory 6, points at a CodeView entry in its .rdata, the RSDS
record right after it, at file offset 0x41C.)

## What the fix should do

- `codeview` reads the debug directory through the program: `pe = read_pe(data)` first, then
  `rva, size = pe.directory(DEBUG)` with a `DEBUG = 6` beside `EXPORTS, IMPORTS, EXCEPTIONS, BASE_RELOCATIONS`
  (`scratch.py:207`), so PE32 and PE32+ both read their own directory 6. `DEBUG_DIRECTORY_AT` goes.
- Nothing else in `debuginfo.py` reads a directory by a fixed offset; check with `grep -n "opt +" debuginfo.py`.
- If brief 13 lands first, `PE.directory` already returns (0, 0) past the end of the file, and `read_pe` refuses a
  program whose headers don't fit; `codeview` needs nothing more for short files. If this lands first, keep
  `codeview`'s `_pe_header` check and let `read_pe` raise as it does today.
- Leave `find`'s rule as it is: a .pdb with no record to check it against can't be proven the game's.

## Tests to add (`tests/test_pc_debug.py`)

- `codeview` of a 64-bit program (`_tiny_exe64` from `tests/test_pc.py`, as above, or a PE32+ version of this file's
  `_exe`, `:132`) gives its RSDS record: GUID, age, the .pdb's name.
- `find` on such a program with its matching .pdb beside it (this file's `_msf` and `_streams` build one, as the
  32-bit tests at `:300-330` do): the .pdb is used, its source names come through.
- A 32-bit program's record is read as before (the existing tests).

## Related

- Brief 13 (`fix/truncated-pe`) changes `PE.directory` (`scratch.py:169-172`) and `read_pe`; this brief only calls
  them. Whichever merges second rebases trivially.
- PR #212 (64-bit games) and #277 brought 64-bit programs in; their tests didn't have a .pdb, which is why this
  wasn't seen.
