# Fix 15: a Visual C++ copy of the user's own is named by its compiler's version, not the product people know

Severity: low (wording). Written to be posted as an issue first; a PR follows only if the issue's discussion wants
one. Read 00-README.md for setup and the deliverable if it becomes a PR.

## What the user sees

A Visual C++ copy given in Setup is named after its code generator's file version. Copies of Visual C++ 2005, 2008
and 2017 show as:

```
your Visual C++ 14.0.50727.42
your Visual C++ 14.0.50727.42 (64-bit)
your Visual C++ 15.0.21022.8
your Visual C++ 19.16.27027.1
```

Nobody calls those "14.0", "15.0" or "19.16": they are Visual C++ 2005, 2008 and 2017. The same app names the
game's compiler by product ("Visual C++ 2008 SP1 (9.0, build 30729)", `Build.compiler` in
`consoles/pc/scratch.py`), so one sentence can call the same compiler two ways: "it was built with Visual C++ 2005
(8.0, build 50727); the nearest of your copies is your Visual C++ 14.0.50727.42". A user who gave Setup a 2005 copy
and then reads "14.0" can think it took the wrong folder, or that only newer compilers were found. (This happened:
a user listing their copies of 2005, 2008 and 2017 read the list as "only modern compilers".)

## Files (lines at main db5a81c)

- `src/decompnet/kits/visualcpp.py`
  - `VisualCpp.compilers` (:104-125): `name = f"your Visual C++ {build}" + (" (64-bit)" if suffix else "")` (:121).
  - `VisualCpp.verify` (:127-...): Setup's sentence for a copy, also `f"Visual C++ {build}"`.
  - The module docstring (:1-22) already maps the products to their compiler versions (2.x: cl 9.x, 4.x: 10.x,
    5.0: 11.0, 6.0: 12.0, .NET 2002/2003: 13.0/13.10, ...).
- `src/decompnet/consoles/pc/scratch.py`
  - `rich_version` (:491-...): a compiler build ("15.0.30729.1") to the Rich header's version and number
    ("9.0", 30729); `RELEASES` (:92) and `RICH_BUILDS` (:102) name service packs and updates; `Build.compiler`
    (:362) gives the product name the app uses for a game's compiler.
  - `game_info` (:619-621): the `compiler_why` sentences that put a copy's name next to the game's compiler.
- `src/decompnet/consoles/__init__.py:77`: a console's compilers list, `Compiler(c.version, c.name, "your own copy")`,
  which is where Setup and the import's compiler choice show it.

## What a change could do (for the issue to settle)

- Name a copy by product, keeping its exact build: "your Visual C++ 2005 (14.0.50727.42)", "your Visual C++ 2008
  (15.0.21022.8, 64-bit)", "your Visual C++ 2017 (19.16.27027.1)"; with a service pack or update where the build
  says it, the way `Build.compiler` does ("your Visual C++ 2008 SP1 (15.0.30729.1)").
- Keep the compiler id exactly as it is (`own-14.0.50727`, `own-15.0.21022-x64`): projects' manifests and
  `tools/configure.py --own` store it, so only the shown name may change.
- One mapping, not two: the product name for a build should come from the code that already names a game's
  compiler (`rich_version`, `RELEASES`, `Build.compiler`), not a second table in the kit. `kits/` doesn't import
  `consoles/` today, so the issue should decide where that mapping lives (moved to the kit, or a small shared
  module) without a circular import.
- `verify`'s Setup sentence the same way: "Visual C++ 2005 (14.0.50727.42)".

## Tests (if it becomes a PR)

- `VisualCpp.compilers` on folders laid out like 6.0, 2005 (x86 and x64), 2008 SP1 and 2017 copies, with c2.dll
  version resources (the existing kit tests show how to fake one): each name has the product and the build; each
  id is unchanged.
- `game_info`'s `compiler_why` for a game built with a copy's build reads with one product name.

## Questions for the issue

- Is the product name wanted everywhere a copy is named (Setup, the import's compiler list, the drop verdict,
  the feed), or only in Setup?
- For a build no table knows yet (a later 2019 or 2022 toolset), should the name fall back to today's
  "your Visual C++ 19.4x.xxxxx", or to the nearest product ("your Visual C++ 2022 (19.44.35207)")?

A recent PR of mine is called "A PC game started from scratch with Visual C++ 2017 showed CodeWarrior" changed things this depends on; how a Visual C++ copy of the user's own is named. With this PR the header shows that name too, so this depends on that having landed (merged) before this; Then we should check the header with an own copy.
~
