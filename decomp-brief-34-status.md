---
name: decomp-brief-34-status
description: Brief 34 (packs' own compilers named by product) written
  2026-12-07, where it is and what it recommends
metadata:
  node_type: memory
  type: project
  originSessionId: sess_cbf9505e-5e02-42a7-b149-e96b894cfe9c
---

Brief 34 was written on 2026-12-07 at risner's suggestion: the downloadable compiler packs' own compilers are named
by version ("Visual C++ 9.0 SP1", "Visual C++ 14.16 (2017)") while games are named by product
("Visual C++ 2008 SP1"), so the same compiler shows two ways in Settings' compiler list, the header chip and the
compiler map. The file is `~/tmp/decomp-PC/prs/34-pack-compiler-names-by-product/34-pack-compiler-names-by-product.md`.
It is not in `fix-briefs/` (risner's standing instruction) and the README table has no row for it; whether risner moved
it is unknown.

**Why:** risner's answer to "should the better name be used everywhere a name is displayed" was yes; brief 34 is the
pack-compilers half of that, complementing brief 15 (copies named by product).

**How to apply:** severity low (wording/display only; compiler ids like `MSVC/8.0SP1` are unchanged, so stored
projects, `file_compilers.json`, configure.py's `MSVC_VERSION`, `clflags.version_key` and the compiler map are
untouched). The fix derives pack names from `VISUAL_STUDIO` (`scratch.py:87`, the table `Build.compiler` already
uses): strip `SP1` from the pack version string, look up the product year, re-append ` SP1` (e.g. `MSVC/8.0SP1` ->
"Visual C++ 2005 SP1", `MSVC/14.16` -> "Visual C++ 2017"). `Visual C++ 7.0`/`7.1` become
".NET 2002"/".NET 2003" (their real products); two existing test assertions (`tests/test_pc.py:3783, :3801`) and the
GUI header test (`tests/gui_header.js:31`, `tests/test_pc.py:4027, :4033`) move with the names. Version-string
messages (`configure.py:94`, `scratch.py:3136`, tests at :359/:1755/:1756/:1814) are NOT display names and stay
unchanged. Line numbers are at upstream/main 5182113; brief 15 (unmerged) moves `VISUAL_STUDIO`/`RELEASES` to
`kits/visualcpp.py`, after which `pack_name` imports them from the kit instead — either order works. See
[[decomp-brief-15-status]] and [[decomp-fix-brief-output-conventions]].
