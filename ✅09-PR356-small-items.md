# Fix 09: four small PC items

Severity: low. Read 00-README.md first for setup, tests and the deliverable. These are independent; one diff with
all four is fine.

## a. kits/visualcpp.py prefers the 64-bit-hosted x64 compiler over the 32-bit cross compiler

- `src/decompnet/kits/visualcpp.py`: `X64_BIN` (:36) lists `bin/amd64` before `bin/x86_amd64`; `_bin` (:46-52) takes
  the first that exists; `compilers()` (:104-125) sets `runner` from it (:118, `_host_is_64bit` :55-59).
- Problem: a 2005-2013 copy with both folders gets `bin/amd64`, a 64-bit cl.exe that needs wine, though
  `bin/x86_amd64` is a 32-bit cross compiler wibo can run (compile.py's `_dll_dirs`, :66-96, already handles its
  mspdb DLLs in the parent bin).
- Fix: for copies below WINE_FROM (c2.dll major < 19), try `bin/x86_amd64` before `bin/amd64`; 2017+ keep
  `Hostx64/x64` / `Hostx86/x64` as today, or prefer Hostx86 the same way if it changes nothing else. Test with
  `make_vc` from `tests/test_kits.py`: a copy with both folders gets runner "wibo" and the x86_amd64 cl.exe.

## b. kits/visualcpp.py's locate keeps only the newest MSVC toolset

- `locate` (:71-81) walks `Tools/MSVC` / `VC/Tools/MSVC` children newest first and returns the first with a
  compiler. A Visual Studio folder with 14.16 (v141) beside 14.29 exposes only 14.29.
- Fix (pick one, say which): have Setup's message say to add the version's own folder for another toolset; or let
  the kit return every toolset (this touches how `kits.compilers` reads copies, `kits/__init__.py:150-164`, and
  `toolchains._link_local`, `toolchains.py:518-536`, which records one folder per copy). Keep x86-first preference.

## c. read_data shows pointers only into the datum's own program

- `src/decompnet/consoles/pc/scratch.py`: `read_data` (:2747-2785) lists words that point into `pe` only
  (:2774-2775, `pe.contains(w)`), so a pointer from the exe into a game DLL (or back) isn't shown. `_programs_of`
  (:2706-2717) has every program.
- Fix: test each word against all programs from `_programs_of(root, manifest)`. Test: a project with a module whose
  data holds a pointer into the exe (tests/test_pc.py has module tests: `grep -n modules tests/test_pc.py`).

## d. Docstrings give c2.dll's 2008 version wrongly

- `src/decompnet/kits/visualcpp.py:15` says c2.dll's version is "9.0.30729.1" (for 2008); `visualcpp.py:84`
  (`build`'s docstring) too. Visual C++ 2008's c2.dll is 15.0.30729.x, which `scratch.rich_version`
  (`scratch.py:487-500`) correctly expects (major 15 -> "9.0").
- Fix: correct the examples (e.g. "15.0.30729.1"). No test needed.
