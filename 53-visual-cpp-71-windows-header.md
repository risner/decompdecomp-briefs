# 53: a file built with Visual C++ .NET 2003 (7.1) can include windows.h

Severity: medium. Read 00-README.md first for setup and the deliverables. Line numbers here are at `6f7a332` (main on
2026-12-30). Branch: `fix/visual-cpp-71-windows-header`. This brief also held the packs' static libraries until
2027-01-01; they're brief 35 now.

## The problem

The `msvc` pack's 7.1 has no Windows headers at all, so a source file with `#include <windows.h>` stops with C1083.
The archive it comes from (`OmniBlade/decomp.me`, `msvc7.0.tar.gz`) holds no Windows SDK. Compiled on 2027-01-01 with
every installed version through wibo 1.3.0: 6.0, 7.0, 8.0, 8.0SP1, 9.0, 9.0SP1, 10.0 and 10.0SP1 all compile `windows.h`.

## The fix

Take 7.1 from `archaic-msvc/msvc710`, commit `2932d76fe417b0bc49010b26d4be2e5b743cc4be` (63,166,599 bytes), instead. It's a
whole Visual C++ .NET 2003 with its own Windows SDK (`Vc7/PlatformSDK/Include`, build 3668), from the same GitHub
organisation the 2008 and 2010 packs come from. `keep` takes `Vc7/bin`, the SDK's headers, then Visual C++'s.

- **The compiler is the same:** all 26 files of `Bin` and all 155 of `Include` are byte for byte the ones of today's 7.1.
- **7.0's headers wouldn't do:** they compile with 7.1, but 391 of them differ from 7.1's own SDK.
- **`comdef.h` is in both folders and differs.** Visual C++'s must win, and the SDK spells it `ComDef.h`, so on Linux both
  would stay. One more `keep` entry writes Visual C++'s over that name too.
- It also brings `ddraw.h`, `dsound.h`, `dinput.h`, `d3d8.h` and `GL/gl.h`.
- 7.1's `MFC` folder goes: no build searched it. Brief 35 brings MFC back.

The `msvc` pack has to be installed again. PR #510 (brief 13) asks for the same, and changes the lines beside these.

## Tests

- `test_each_visual_cpp_of_the_pack_compiles_on_this_computer` (`tests/test_pc.py`) includes `windows.h`; it fails for
  7.1 without the change. It needs the pack.
- A test without the pack: the order of 7.1's `keep` entries (`tests/test_toolchains.py`).
