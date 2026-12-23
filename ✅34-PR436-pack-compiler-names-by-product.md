# Fix 34: the downloadable compiler packs' compilers are named by version, not by product

Severity: low (wording). Read 00-README.md first for setup, tests and the deliverable. Line numbers here are at
`9161cc5` (upstream/main on 2026-12-21), before the fix. Brief 15 (PR #380) has merged: it names a copy of the user's
own by its product and keeps the ids; this brief names the packs' own compilers by product too. Found while testing
brief 15.

**Revised on 2026-12-21, after a review of the first draft:**
- The name keeps its version: "Visual C++ 2008 SP1 (9.0)", not "Visual C++ 2008 SP1". See "Why the version stays".
- The Xbox is in scope. It lists `MSVC/7.0` and `MSVC/7.1` itself, which the first version of this brief missed.
- Every text that names one of these compilers to a reader is in scope, not only the list of compilers: see "Everywhere
  a compiler is named".
- A small `pack_name` is needed after all, but it takes the product from `product_name`.
- The tests list every id and name, instead of working the names out as the code does.

## The problem

A game's compiler is named by product (`Build.compiler`, `consoles/pc/scratch.py`):
"Visual C++ 2008 SP1 (9.0, build 30729)". So is a copy of the user's own, since brief 15:
"your Visual C++ 2008 SP1 (15.0.30729.1)". But the compilers of the downloadable packs are named by version
(`MSVC_NAMES` and the `compilers` block in `consoles/pc/__init__.py`): "Visual C++ 9.0 SP1", "Visual C++ 14.16 (2017)".

Settings' compiler list, the header chip (the small label with the compiler's name at the top of a project's page) and
the compiler map can show both kinds. A user can think they're different compilers, or that the pack's 2008 isn't
installed.

| Compiler id | Before | With the fix |
|---|---|---|
| `MSVC/6.0` | Visual C++ 6.0 | Visual C++ 6.0 |
| `MSVC/7.0` | Visual C++ 7.0 | Visual C++ .NET 2002 (7.0) |
| `MSVC/7.1` | Visual C++ 7.1 | Visual C++ .NET 2003 (7.1) |
| `MSVC/8.0` | Visual C++ 8.0 | Visual C++ 2005 (8.0) |
| `MSVC/8.0SP1` | Visual C++ 8.0 SP1 | Visual C++ 2005 SP1 (8.0) |
| `MSVC/9.0` | Visual C++ 9.0 | Visual C++ 2008 (9.0) |
| `MSVC/9.0SP1` | Visual C++ 9.0 SP1 | Visual C++ 2008 SP1 (9.0) |
| `MSVC/10.0` | Visual C++ 10.0 | Visual C++ 2010 (10.0) |
| `MSVC/10.0SP1` | Visual C++ 10.0 SP1 | Visual C++ 2010 SP1 (10.0) |
| `MSVC/14.16` | Visual C++ 14.16 (2017) | Visual C++ 2017 (14.16) |
| `MSVC/14.16-x64` | Visual C++ 14.16 (2017, 64-bit) | Visual C++ 2017 (14.16, 64-bit) |

Only the shown name changes. Ids are stored in projects' manifests and `file_compilers.json`.

Two places look a compiler up by its shown name, so a new name changes what they take: `suggest` for projects
(`app/filecompilers.py:326`, PC and Xbox included) and `_toolchain_named` for ROM projects
(`app/engine/compilers.py:658`), which have no Visual C++. (This brief first said that nothing did.)

## Why the version stays

Agents give `try_compiler` an id (`MSVC/7.1`), and some lines of `compiler_map` have only the name. A game's own name
has its version too. The cost is a longer header chip; the header's row wraps.

## Everywhere a compiler is named

The rule: a text for a reader has the name (`consoles.compiler_name`); a value has the id. Values are
`try_compiler`'s arguments and answers, `project_info`'s list, manifests, `configure.py` and the project's commits.

| Where | Before |
|---|---|
| The button of a suggested compiler (`tcName`, `app/static/js/steering.js:123`): only looked in the toolchains, where a pack's versions aren't. DS, GameCube and Wii too | "Use MSVC/7.1" |
| The import's log and errors, and the project's README (`consoles/pc/scratch.py`, `create`) | "Visual C++ 9.0SP1", "Visual C++ own-15.0.30729" |
| Why the Xbox's import picked a compiler (`consoles/xbox/scratch.py`, `game_info`) | "Visual C++ 7.1" |
| Settings' "stays with" (`app/forkengine.py:4726`) and the survey's log (`app/filecompilers.py:292`) | "MSVC/7.1" |
| `search_flags`' refusal (`consoles/pc/clflags.py:225`) | "Visual C++ 9.0SP1 (x86)" |
| The three packs' names and descriptions (`toolchains.toml:1073`, `:1108`, `:1191`, both consoles' `packs`, `home.js:162-172`) | "6.0, 7.0 and 7.1", "2005, 2008 and 2010", "2017" |
| `docs/GUIDE.md`, `ROADMAP.md`'s table, `site/public/index.html`, the x86 and Xbox guides | "7.0", "7.1", "2005" |

A pack's name and any list of the compilers has both the product and the version: "6.0, .NET 2002 (7.0) and .NET 2003
(7.1)", "2005 (8.0), 2008 (9.0) and 2010 (10.0)", "2017 (14.16)". The packs' names end in "for PC", as "(7.1) (PC)" reads
badly. A sentence about one compiler ("Visual C++ 2017 needs wine") needs only the product.

Left as they are: comments in the code, ROADMAP.md's notes on past work, and the errors of a project's own
`tools/configure.py`, which runs without decompdecomp and gives the value to change in it.

## What the fix should do

- `kits/visualcpp.py`: `pack_name(compiler_id)`. The product is `product_name(version, None)`'s; the service pack and
  "-x64" come from the id. `PACK_VERSIONS` maps 14.16 to 14.1, `VISUAL_STUDIO`'s key for 2017. 6.0 gets no brackets:
  its product's name is its version.
- `consoles/pc/__init__.py`: `compilers` (:76) calls it, and `MSVC_NAMES` (:56) goes.
- `consoles/xbox/__init__.py`: `compilers` (:47) calls it for 7.1 and 7.0. `consoles.compiler_name` takes the first
  console that lists an id, and that's the Xbox: changed in the PC console alone, the old names would stay.
- `app/forkengine.py:4504`: `_compiler_label`'s docstring gives an old name as its example.
- `CONTRIBUTING.md` ("Adding a compiler to a console", step 4): a new version needs an entry in `VISUAL_STUDIO` or
  `PACK_VERSIONS`. Without one, importing the consoles raises a `KeyError`.
- Each place in "Everywhere a compiler is named" uses `consoles.compiler_name`; `tcName` does the same look-up on the
  page: the consoles' compilers first, then the toolchains, then the id.
- `suggest` still takes the version alone ("Visual C++ 9.0 SP1"), which was the name before.
- Ids, `configure.py`'s `MSVC_VERSION` and `clflags.version_key` stay as they are. A pack's name isn't in its install's
  fingerprint (`toolchains.fingerprint`), so a new name installs nothing again.

## Tests

In `tests/test_pc.py`:
- New: every id in `MSVC_VERSIONS` with its name, written out, through `consoles.compiler_name` and as the PC and the
  Xbox list it, and its pack's name and description with its product and version. It must fail when two products are swapped in `VISUAL_STUDIO`: a test that works the name out from
  that table doesn't.
- New: `suggest` by id, by name and by version.
- Changed: the import's messages and "stays with", also in `tests/test_pc_clflags.py` and `tests/test_xbox.py`.
- Changed, "Visual C++ 7.1" to "Visual C++ .NET 2003 (7.1)": :3308, :4635, :4651, :4777.
- Changed, "Visual C++ 14.16 (2017)" to "Visual C++ 2017 (14.16)": :5003, :5009.

In `tests/gui_header.js`, :31-32: "Visual C++ 2017 (14.16)". In `tests/gui_compiler.js`, new: the button's text.

Compare every console's compilers with main: the same ids and facts, and only these names changed.

When the whole suite is split into parts, don't run two parts that build the same demo at the same time in one
clone: they share `projects/demo-rom/build` and fail with "No such file or directory".

## Related

- Brief 15 (`prs/15-own-visual-cpp-names-by-product/`): names a copy of the user's own by product and keeps ids;
  after it, the mixed list shows "your Visual C++ 2008 SP1 (15.0.30729.1)" beside "Visual C++ 9.0 SP1", which is
  what this fix removes. (A copy's number is its c2.dll's file version, a pack's is Visual C++'s own version.)
- Brief 19 (`prs/19-compiler-folder-with-no-version-hides-the-next/`): the other way a kit hides a whole compiler
  beside a version-less one.
- `RELEASES`/`VISUAL_STUDIO` are the same tables `Build.compiler` uses to name a game's compiler (`Build.compiler`,
  `scratch.py:454-461`): one compiler is never named two ways once packs and copies both use them.

## Already done upstream?

Checked again on 2026-12-21 at `9161cc5`: none of the open PRs' titles is about this.

Checked on 2026-12-08 against `n-delic/decompdecomp`'s pull requests and issues (`gh pr list` / `gh issue list`,
saved in `~/tmp/pr388`: the 25 open PRs, the 200 merged #31-#375, the 50 closed without merging, and the 100
issues, open and closed), and `upstream/main` at `5182113` (nothing merged after #375). Nothing does this.
The nearest:

- PR #380 (brief 15, merged): names a copy of the user's own by product. It leaves the packs out on purpose: its PR text
  says the packs' compilers keep their names ("Visual C++ 9.0 SP1") because they are the PC console's (`MSVC_NAMES`),
  not the kit's, and that naming them by product from the same `product_name` "would be its own change". This brief
  is that change. #380 merged first, so the product comes from its `product_name` (`kits/visualcpp.py`), which a small
  `pack_name` calls: a pack's id has the service pack and "-x64" in it, and no build number.
- PR #209 (closed, not merged, 64-bit games) touched `program_compilers`, not the names. No issue asks for this.
