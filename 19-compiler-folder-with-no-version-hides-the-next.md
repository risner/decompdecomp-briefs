# Fix 19: a compiler folder whose c2.dll has no version hides a whole one beside it

Severity: low. Read 00-README.md first for setup, tests and the deliverable. Needs brief 09's PR merged first: it
adds `_build` and `_x64_bin` to `kits/visualcpp.py`. Line numbers here are at `906f7bc` (main on 2026-12-02) with
brief 09's `fix-09-3.diff` applied.

## The problem

- `src/decompnet/kits/visualcpp.py`: `_bin` (:48-54) returns the first folder of a list (`BIN` :34, `X64_BIN` :36)
  that has a cl.exe and a c2.dll or c2.exe. It doesn't check that the c2.dll has a version resource, so a folder
  whose c2.dll has none is still taken, and the folders after it in the list are never looked at.
- `_x64_bin` (:62-70) looks past the first folder for one case only: a 2005-2013 copy (c2.dll major below
  `WINE_FROM`) takes `bin/x86_amd64` over `bin/amd64` (brief 09). Every other copy keeps the first of `X64_BIN`.
- `compilers()` (:121-...) then reads no version from that folder and offers no compiler for that target.
- `build()` (:101-103) reads `_bin(folder) or _x64_bin(folder)` (brief 09's review), so on a copy whose first folder
  is the version-less one (an x86 one, or a 2015+ x64-only copy's), Setup says the whole copy has no version.
- `verify` (:158-187): the x64 note (:169-180) names `_bin(folder, X64_BIN)` (:172), the version-less folder.

What happens (made with `make_vc` from `tests/test_kits.py`, writing `b""` over one c2.dll):

| Copy | Version-less c2.dll | Whole one beside it | Result |
|---|---|---|---|
| 2015, VC/bin + both x64 folders | bin/amd64 | bin/x86_amd64 | no 64-bit compiler; verify: "its 64-bit compiler (bin/amd64) has a c2.dll with no version resource" |
| 2017, Hostx86/x86 + both x64 folders | bin/Hostx64/x64 | bin/Hostx86/x64 | the same, naming bin/Hostx64/x64 |
| 2015 or 2017, x64 compilers only | bin/amd64 or bin/Hostx64/x64 | bin/x86_amd64 or bin/Hostx86/x64 | no compilers at all; verify: "its c2.dll has no version resource: decompdecomp can't tell which build it is" |
| 2017, both x86 folders | bin/Hostx86/x86 | bin/Hostx64/x86 | no compilers at all; the same "can't tell which build" |

A c2.dll with no version comes from a broken or partly copied install (#349 added the note for it), so this is
rare, but the copy has a compiler that works and Setup says it doesn't.

## What a fix should do

- When picking a folder from `BIN` or `X64_BIN`, skip one whose compiler has no version (`_build(...)` is None)
  when a later folder in the list has one. Keep the list's order otherwise, and keep brief 09's 2005-2013 preference
  for `bin/x86_amd64`.
- `build()` reads the same folder `compilers()` uses, so a copy whose first folder is version-less gives the whole
  one's version.
- `verify`'s notes (:169-180) and `compilers()` must still agree (the comment at :169 says so): no note when a whole
  folder is used; when no folder has a version, the note names the first one, as today.
- The runner needs no change: it follows the folder picked (`_host_is_64bit`, :73), and 2015 and newer run through
  wine either way.
- Check `locate` (:89-99): it calls `_bin` to choose between a Visual Studio's toolsets. A toolset whose only
  x86 folder is version-less should not be preferred over a whole one, or should be: say which, and why.

## Tests

In `tests/test_kits.py`, with `make_vc`, writing `b""` over one c2.dll (as
`test_a_2005_to_2013_copy_with_both_x64_compilers_takes_the_cross_one_wibo_runs`, :581, does):

- each row of the table above gives the whole folder's compiler (its `exe`, its `build`) and the runner wine;
- verify has no "no version resource" note for them, and the x64-only copies give the build, not "can't tell";
- with both folders version-less, there is still no compiler for that target and the note names the first folder
  (`test_setup_says_when_a_copy_has_no_64_bit_compiler`, :196, keeps passing unchanged).

Draft PR #237 also edits `kits/visualcpp.py`, from an older base.
