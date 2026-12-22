# Fix 34: the downloadable compiler packs' compilers are named by version, not by product

Severity: low (wording). Read 00-README.md first for setup, tests and the deliverable. Line numbers here are at
`5182113` (main on 2026-12-07). Brief 15 (PR #380) has merged: it names a copy of the user's own by its product and
keeps the ids; this brief names the packs' own compilers by product too. Found while testing brief 15.

**Since #380 merged:** `VISUAL_STUDIO`, `RELEASES` and `product_name(version, number, revision)` are in
`kits/visualcpp.py`. Take the name from `product_name`, as "Already done upstream?" says, not from a new `pack_name`.
Where the text below still weighs the two orders, this is the one that happened.

## The problem

A game's compiler is named by product (`Build.compiler`, `consoles/pc/scratch.py:455`):
"Visual C++ 2008 SP1 (9.0, build 30729)". A copy of the user's own is named by product after brief 15:
"your Visual C++ 2008 SP1 (15.0.30729.1)". But the compilers of the downloadable packs are named by version
(`consoles/pc/__init__.py`, `MSVC_NAMES` :56 and the `compilers` block :72-75):
"Visual C++ 8.0 SP1", "Visual C++ 9.0 SP1", "Visual C++ 10.0", "Visual C++ 14.16 (2017)".

The same list shows both at once (Settings' compiler choice, the header chip, the compiler map, `consoles.describe()`
at `consoles/__init__.py:644`). One sentence can call the same compiler two ways: the import's verdict names a game
"Visual C++ 2008 SP1", while Settings offers the pack compiler as "Visual C++ 9.0 SP1". A user can think they're
different compilers, or that the pack's 2008 isn't installed.

Current vs. wanted:

| Compiler id | Today | With the fix |
|---|---|---|
| `MSVC/6.0` | Visual C++ 6.0 | Visual C++ 6.0 |
| `MSVC/7.0` | Visual C++ 7.0 | Visual C++ .NET 2002 |
| `MSVC/7.1` | Visual C++ 7.1 | Visual C++ .NET 2003 |
| `MSVC/8.0` | Visual C++ 8.0 | Visual C++ 2005 |
| `MSVC/8.0SP1` | Visual C++ 8.0 SP1 | Visual C++ 2005 SP1 |
| `MSVC/9.0` | Visual C++ 9.0 | Visual C++ 2008 |
| `MSVC/9.0SP1` | Visual C++ 9.0 SP1 | Visual C++ 2008 SP1 |
| `MSVC/10.0` | Visual C++ 10.0 | Visual C++ 2010 |
| `MSVC/10.0SP1` | Visual C++ 10.0 SP1 | Visual C++ 2010 SP1 |
| `MSVC/14.16` | Visual C++ 14.16 (2017) | Visual C++ 2017 |
| `MSVC/14.16-x64` | Visual C++ 14.16 (2017, 64-bit) | Visual C++ 2017, 64-bit |

Only the shown name changes: ids ("MSVC/8.0SP1", ...) are stored in projects' manifests and `file_compilers.json`,
and nothing parses a display name (grep found none).

## Files

- `src/decompnet/consoles/pc/__init__.py`
  - `MSVC_VERSIONS` (:52-54): the pack compiler ids, unchanged.
  - `MSVC_NAMES` (:56): the version-style names for 2017's compilers; replaced by one derivation.
  - `compilers` (:72-75): builds `Compiler(v, MSVC_NAMES.get(v, fallback), ...)`; the fallback
    `f"Visual C++ {v.removeprefix('MSVC/').replace('SP', ' ')}"` ("Visual C++ 9.0 SP1") is what names a pack compiler
    by version.
  - `kit_compilers` (:169-174): the user's own copies, named by brief 15's kit (`OwnCompiler.name`); they already
    say the product.
- `src/decompnet/consoles/pc/scratch.py`
  - `VISUAL_STUDIO` (:87) and `RELEASES` (:92): the one product-year table and the release table, already used by
    `Build.compiler` (:455-463) to name a game's compiler. Pack versions ("8.0SP1") are version strings, not build
    numbers, so `RELEASES` isn't consulted for them: strip the trailing `SP1`, look the version up in
    `VISUAL_STUDIO`, re-append ` SP1`.
- `src/decompnet/app/forkengine.py:4492`, `_compiler_label`: the header chip, which shows `consoles.compiler_name`
  for the project's compiler — pack or own.
- `src/decompnet/consoles/__init__.py:644`: `describe()` sends every compiler's `name` to the GUI state, so Settings'
  select and the header chip both change with `compilers`.
- `tests/gui_header.js:31-32`: expects "Visual C++ 14.16 (2017)" for a pack compiler; becomes "Visual C++ 2017".
- `tests/test_pc.py:3783, :3801`: compiler-map output shows "Visual C++ 7.1"; becomes "Visual C++ .NET 2003".
- `tests/test_pc.py:4027, :4033`: brief 16's header test expects "Visual C++ 14.16 (2017)" for a project built with the
  2017 pack; becomes "Visual C++ 2017" (`:4030`'s "Visual C++ 6.0" is unchanged).
- Not affected (they use the version string, not the display name): `tests/test_pc.py:359`
  ("Visual C++ 14.16's headers aren't where", from `configure.py:94`'s `{version}`), `:1755-1756` and `:1814`
  ("decompdecomp builds with Visual C++ 14.16", from `scratch.py:3136`'s `{compiler}` = `pack_version`), and the
  skip-reason comments at :1801-1804. Version strings stay as they are; only display names change.

## What the fix should do

- **One mapping, not two.** Product years come from `VISUAL_STUDIO` (`scratch.py:87`, the table `Build.compiler`
  already uses), never from a second table in the console. Pack version strings carry no build number, so `RELEASES`
  isn't used for packs: strip `SP1`, look up the product year, re-append ` SP1`.
- **Where the mapping lives.** `VISUAL_STUDIO` and `RELEASES` live in `scratch.py` today, and the console imports
  scratch lazily in its methods; a module-level `from .scratch import VISUAL_STUDIO, RELEASES` was checked for an
  import cycle and has none. A small `pack_name(version)` function in `scratch.py` derives a pack compiler's name
  from `VISUAL_STUDIO`, and the `compilers` block calls it instead of `MSVC_NAMES`/the version fallback. `MSVC_NAMES`
  goes away.
  If brief 15 lands first, `VISUAL_STUDIO`/`RELEASES` move to `kits/visualcpp.py`: the console imports the kit
  (no cycle: `kits/` never imports `consoles/`), and `pack_name` imports them from there instead. Brief 34 touches
  `MSVC_NAMES`, which brief 15 doesn't, so either order works.
- **Ids unchanged.** `MSVC/8.0SP1` etc. stay as stored in projects, `file_compilers.json`, configure.py's
  `MSVC_VERSION`, `clflags.version_key` (which parses the id string, not the name) and the compiler map.
- **Display only.** Settings' compiler list, the header chip, `compiler_name`, `describe()`'s compilers list and
  `compiler_map_text` all show product names; a game's `Build.compiler` already did.
- `MSVC_NAMES` entries for 2017 ("Visual C++ 14.16 (2017)") are subsumed: "Visual C++ 2017" and "Visual C++ 2017,
  64-bit".

Known limit: `Visual C++ 7.0`/`Visual C++ 7.1` become "Visual C++ .NET 2002"/"Visual C++ .NET 2003" (their real
products). Two existing assertions name them ("Visual C++ 7.1" at `tests/test_pc.py:3783` and :3801) and must move
with the names. If you'd rather keep 7.0/7.1 as-is, carve them out — but two schemes remain in the same list, which
is what this fix removes.

## Tests to add

In `tests/test_pc.py`:
- Each pack compiler's display name and unchanged id: 6.0 -> "Visual C++ 6.0", 7.0 -> "Visual C++ .NET 2002",
  7.1 -> "Visual C++ .NET 2003", 8.0 -> "Visual C++ 2005", 8.0SP1 -> "Visual C++ 2005 SP1", 9.0 -> "Visual C++ 2008",
  9.0SP1 -> "Visual C++ 2008 SP1", 10.0 -> "Visual C++ 2010", 10.0SP1 -> "Visual C++ 2010 SP1", 14.16 ->
  "Visual C++ 2017", 14.16-x64 -> "Visual C++ 2017, 64-bit". Via `consoles.get("pc").compilers` and
  `consoles.compiler_name("MSVC/8.0SP1")` etc.
- A project built with a pack compiler shows its product name in the header chip (`_compiler_label` / `describe`)
  and in `compiler_map_text`.
- Update the existing assertions at :3783 and :3801 ("Visual C++ 7.1" -> "Visual C++ .NET 2003") and at :4027 and
  :4033 ("Visual C++ 14.16 (2017)" -> "Visual C++ 2017").

In `tests/gui_header.js`:
- `:31-32`: `project("pc", "MSVC/14.16", ...)` expects "Visual C++ 2017".

Also grep the tests for any other old pack name ("Visual C++ 8.0 SP1", "Visual C++ 9.0 SP1", "Visual C++ 10.0 SP1",
"Visual C++ 14.16 (2017)") outside game naming (`Build.compiler` output keeps build numbers, so it isn't one of
these) and update them.

## Related

- Brief 15 (`prs/15-own-visual-cpp-names-by-product/`): names a copy of the user's own by product and keeps ids;
  after it, the mixed list shows "your Visual C++ 2008 SP1 (15.0.30729.1)" beside "Visual C++ 9.0 SP1", which is
  what this fix removes.
- Brief 19 (`prs/19-compiler-folder-with-no-version-hides-the-next/`): the other way a kit hides a whole compiler
  beside a version-less one.
- `RELEASES`/`VISUAL_STUDIO` are the same tables `Build.compiler` uses to name a game's compiler (`Build.compiler`,
  `scratch.py:455-463`): one compiler is never named two ways once packs and copies both use them.

## Already done upstream?

Checked on 2026-12-08 against `n-delic/decompdecomp`'s pull requests and issues (`gh pr list` / `gh issue list`,
saved in `~/tmp/pr388`: the 25 open PRs, the 200 merged #31-#375, the 50 closed without merging, and the 100
issues, open and closed), and `upstream/main` at `5182113` (nothing merged after #375). Nothing does this.
The nearest:

- PR #380 (brief 15, merged): names a copy of the user's own by product. It leaves the packs out on purpose: its PR text
  says the packs' compilers keep their names ("Visual C++ 9.0 SP1") because they are the PC console's (`MSVC_NAMES`),
  not the kit's, and that naming them by product from the same `product_name` "would be its own change". This brief
  is that change. #380 merged first, so take the name from its `product_name(version, number, revision)`
  (`kits/visualcpp.py:118` on #380's branch, beside `VISUAL_STUDIO` and `RELEASES`, which #380 moves there) rather
  than a new `pack_name`, so one function names a compiler by product. A pack has a version and no build number.
- PR #209 (closed, not merged, 64-bit games) touched `program_compilers`, not the names. No issue asks for this.
