# 35: each Visual C++ that decompdecomp offers also has its static libraries: the C and C++ runtime, ATL and MFC

Severity: medium (brief 51 needs it; no bug). Read 00-README.md first for setup and the deliverables. Line numbers here
are at `6f7a332` (main on 2026-12-30). Comes from study 39 and was part of brief 53 until 2027-01-01. Do it after 53
merges and just before 51: until 51, nothing reads these libraries, and users would only see bigger packs.
Branch: `feat/visual-cpp-runtime-libraries`.

## The problem

This is the first step of what issue #299 asks for; brief 51 is the second.

A PC game's program holds Microsoft's code beside the game's: the C and C++ runtime, often ATL or MFC. Brief 51 finds that
code by comparing it with the `.lib` files of the Visual C++ that built the game, names it, and sets it aside. The packs
keep only `Bin` and `Include`, so those files aren't installed.

decompdecomp doesn't link with them, and this brief doesn't change that. `ninja rebuild` runs no linker, the
link-time-code-generation harness links with `/NODEFAULTLIB` and stubs of its own (`tools/ltcg.py`), and `cl.exe` and
`link.exe` need DLLs, not these.

## Where the libraries are

Release libraries for x86, checked on 2027-01-01 in the archives or in GitHub's file lists. Sizes in MB.

| Version | Archive | Runtime and ATL | MFC |
|---|---|---|---|
| 6.0 | `archaic-msvc/msvc600` (new): `VC98/Lib`, `VC98/MFC/Lib` | 3.2 (`libc`, `libcmt`, `libcp`, `libcpmt`; no `atls`) | 8.6 (`nafxcw`; no `uafxcw`) |
| 7.0 | `archaic-msvc/msvc700` (new): `Vc7/lib`, `Vc7/atlmfc/lib` | 12.9 | 33.2 |
| 7.1 | `archaic-msvc/msvc710`, which brief 53 pins: the same folders | 14.1 | 34.1 |
| 8.0 | `widberg/msvc8.0`, pinned: `lib`, `atlmfc/lib` | 13.7 | 37.7 |
| 8.0SP1 | `archaic-msvc/msvc800_sp1` (new): `VC/lib`, `VC/atlmfc/lib` | 13.7 | 38.5 |
| 9.0 | `archaic-msvc/msvc900`, pinned: `VC/lib`, `VC/atlmfc/lib` | 15.7 | 38.9 |
| 9.0SP1 | `Marvisak/msvc900_sp1`, pinned: `VC/lib` | 14.6 (no `atls`) | none |
| 10.0 | `archaic-msvc/msvc1000`, pinned: as 9.0 | 26.5 | 124.4 |
| 10.0SP1 | `archaic-msvc/msvc1000_sp1`, pinned: as 9.0 | 26.5 | 127.4 |
| 14.16, 14.16-x64 | `ojdkbuild/tools_toolchain_vs2017bt_1416`, pinned: `lib/x86`, `lib/x64` | 16.5, 18.9 (`libcmt`, `libcpmt`, `libvcruntime`) | none |
| 2015+'s `libucrt` | `ojdkbuild/tools_toolchain_sdk10_17763`, pinned: `Lib/10.0.17763.0/ucrt` | 63.1 (x86), 65.5 (x64) | - |

About 140 MB for 6.0 to 10.0SP1, 585 MB with MFC, and 165 MB for 2017. Those two packs take about 730 MB today. The user
decided on 2027-01-01 that the runtime, ATL and MFC all go in.

What to know about the three new archives:

- Brief 53's first version said 6.0, 7.0, 7.1 and 8.0SP1 had no source. They do, in the organisation the packs already use.
- Only their file lists were read, not the files. Ask the user before downloading them (about 150 MB), then pin each
  commit's archive by sha256.
- Keep the packs' own compilers and take only the libraries from these, as a second part with the same `into`.
  `msvc800_sp1`'s compiler is the pack's (every file the pack has is the same). `msvc700`'s is too, but for
  `msvcr70.dll`. **`msvc600`'s isn't**: 23 of 32 files differ. Find out which 6.0 each one is before pairing them.
- `archaic-msvc` also has `msvc600_sp3` to `sp6`, `msvc700_sp1` and `msvc710_sp1`: the service packs' own libraries.

PR #510 (brief 13) adds the Processor Pack, 2012, 2013, 2015, 2017 15.5 and 2019. Once it merges, look in their archives too.

## What to do

1. **Keep the libraries** of the table in each version's `Lib` folder, file by file
   (`"VC/lib/libcmt.lib" = "Lib/libcmt.lib"`). No debug forms (`libcmtd`): a shipped game rarely has them. Put
   `libucrt.lib` in the SDK's own toolchain, one folder per architecture, as 14.16 and 14.16-x64 share it.
   Archives already in `.downloads` aren't downloaded again; the packs are installed again.
2. **One function that says where a version's libraries are**: the pack's `Lib`, else the user's own copy of that build
   (`kits/visualcpp.py`: `lib`, `atlmfc/lib`; `MFC/lib` and `ATL/lib` in 6.0; `lib/x86` and `lib/x64` from 2017; the Windows Kits'
   `ucrt`), else none. Brief 51 calls it, for PC and Xbox.
3. **Compilers & tools says which version has none**, in one line, if any is left. Games still build without them.
4. **`docs/VISUAL-CPP.md`**: a new section after "The builds decompdecomp has". Write only what was checked, and say what wasn't.
   - For each step (import, compile, compare, rebuild, the link-time-code-generation harness): which headers, libraries and
     DLLs it uses. Compiling makes objects only, comparing reads them, and `ninja rebuild` runs no linker. The harness links
     with `/NODEFAULTLIB` and stubs of its own. `/MD` changes the code but loads no DLL.
   - For each version: its headers and what it lacks (the table below), its static libraries, and the runtime DLLs its
     `cl.exe` needs on Windows (brief 44's table, as it stands by then). wibo has the older runtimes built in.
   - For the Xbox, one short paragraph, as the page is about PC games: the XDK is the user's own, and what it's used for
     (brief 51).
5. **License:** the packs' terms are unchanged and decompdecomp ships nothing of them. Say so in `PR.md`.

Weigh one alternative with brief 51: a small file of each library's patterns (`xdklib._pattern`), made on the user's computer,
instead of the `.lib` files. It would save most of the space.

## The headers each version has

Compiled on 2027-01-01 through wibo 1.3.0, a file for each header, with the version's `Include` only. All of them compile C, C++,
`windows.h`, `winsock2.h` and `GL/gl.h` (7.1 with brief 53's change), and none finds `atlbase.h` or `afxwin.h`.

| Version | Also compiles | Missing |
|---|---|---|
| 6.0 | `ddraw.h`, `dsound.h`, `dinput.h` | `d3d8.h`, `d3d9.h`, `xmmintrin.h` |
| 7.0, 7.1 | `ddraw.h`, `dsound.h`, `dinput.h`, `d3d8.h`, `xmmintrin.h` | `d3d9.h` |
| 8.0, 8.0SP1 | `xmmintrin.h` | `ddraw.h`, `dsound.h`, `dinput.h`, `d3d8.h`, `d3d9.h` |
| 9.0, 9.0SP1 | `ddraw.h`, `d3d9.h`, `xmmintrin.h` | `dsound.h`, `dinput.h`, `d3d8.h` |
| 10.0, 10.0SP1 | `ddraw.h`, `dsound.h`, `dinput.h`, `d3d9.h`, `xmmintrin.h` | `d3d8.h` |
| 14.16, 14.16-x64 | not checked: they need wine | not checked |

Games took the missing DirectX headers from the separate DirectX SDK, which no pack brings. Adding it isn't part of this brief.

## MFC's and ATL's headers

These are apart from the libraries: a game's file that includes `afxwin.h` or `atlbase.h` can't compile with any version. Put
them in this PR only if it stays small.

- They can go into `Include` with the rest: in the versions checked (6.0, 7.1, 8.0, 9.0, 10.0, 10.0SP1) no name is in both
  with different contents. 6.0's are installed already, in `ATL/Include` and `MFC/Include`, where no build looks.
- Under wibo 1.3.0, `atlbase.h` and `atlcom.h` compile with all six. `afxwin.h` compiles only with 6.0, and it and
  `atlstr.h` **crash the compiler from 7.1 on**: an `__interface` with a `uuid` calls ole32's `StringFromGUID2`, which
  wibo doesn't have. The smallest file that does it:
  `__interface __declspec(uuid("00000000-0000-0000-C000-000000000046")) I { void __stdcall f(); };`
- Brief 97 has that function on its list for wibo, and wibo PR #167 (open, by someone else) adds it too: brief 97 says how
  to treat that PR. So MFC's headers wait for a wibo release that has it. Windows wasn't tried.

## Tests

- Each `keep` entry names a file its archive has (only where the archives are).
- The function of step 2: a pack version with `Lib`; one without it but with a user's copy of that build; neither.
- The line of step 3 appears for a version without libraries and not for one with them.

Relevant tests: `tests/test_toolchains.py`, `tests/test_kits.py`, `tests/test_wine.py`, `tests/test_pc.py`.

## Not in this brief

Finding the code in a game: brief 51. The DLLs compilers need on Windows: brief 44. Other consoles' libraries: brief 30.

## Correctness

Do not assume anything in this brief is necessarily correct. Check its claims yourself, question its assumptions,
and correct it wherever it is wrong.
