# Fix 97: Visual C++ 2017 stops at EventRegister under wibo, and at four more things after it

Severity: medium (2017 needs wine today, on Linux and macOS). Read 00-README.md first, but **this brief's repository is decompals/wibo,
not decompdecomp**, as in brief 95: read wibo's `AGENTS.md`. Written against wibo main `f951cde` (2026-12-22). Branch for the first
PR: `advapi32-event-functions`.

## No Wine code

**Wine's code can't be used here, not even a few lines.** Wine is LGPL and wibo is MIT. Every rule in brief 95's "No Wine code" applies.

## The problem

`cl.exe` and `link.exe` of Visual C++ 2017 (14.16) both stop at once:

    call reached missing import EventRegister from advapi32

It's their telemetry (Windows' event tracing). It isn't the only thing missing. What came next, tried on 2026-12-22 on the user's Mac with a
throwaway wibo that got a quick stub for each stop:

| | Stops at | Which tool | What it is |
|---|---|---|---|
| 1 | `EventRegister`, then `EventWrite` and `EventUnregister` (advapi32) | all of them | event tracing. An answer of "registered, nobody listens" was enough |
| 2 | `clui.dll` is found but refused: "Relocation required but no relocation directory present" | `cl.exe` | a DLL with only messages in it, opened as data (`LoadLibraryExW` with flags 0x60). wibo loads it as code, so it wants relocations (`src/loader.cpp:552`) |
| 3 | `RtlCreateUnicodeString` (ntdll) | `cl.exe`, once it has started on the file | not looked at further. More may follow |
| 4 | a C++ exception that ends the link with exit code 99, after the DLL is written | `link.exe` | after a look for the telemetry's pipe and for .NET. Exceptions are wibo PR #166's subject |
| 5 | `NdrClientCall2` (rpcrt4) | `link.exe /debug` | probably the program that writes .pdb files |

With 1 alone, `link.exe /lib` made a library and ended with exit code 0. Nothing here needed `GetTempPath` (brief 96).

One more, by chance: wibo itself crashes when a folder on `PATH` can't be read (`/usr/sbin/authserver` on macOS): `loadModule` doesn't catch
the "Permission denied". It came up only because `clui.dll` was refused, so look at it with 2.

## What to do

**One small PR for each row, in this order.** Before each: check that wibo has no PR for it (none names `EventRegister` as of 2026-12-22).

1. **The event functions,** where `advapi32`'s others are. Only those a program was seen to call. Take the return values from Microsoft's
   documentation, including what `EventRegister` puts in the handle.
2. **DLLs opened as data:** honour `LOAD_LIBRARY_AS_DATAFILE`, `_EXCLUSIVE` and `LOAD_LIBRARY_AS_IMAGE_RESOURCE` in `LoadLibraryExW`: no relocations, no
   imports, no `DllMain`. The loader already has an `exec` switch. Don't just drop the relocation check: for code it's right.
3. **Then `cl.exe` again.** Go on until it compiles a C and a C++ file, and write down each stop. **If more than about five functions are
   left, stop and give the user the list:** 2017 works under wine, so it has to be worth it.
4. Rows 4 and 5 only if the user wants them. For 4, see whether PR #166 fixes it first.

## Test

For each PR a small test in `test/`, run under Wine first (brief 95 has its path), then under wibo:
- the event functions: register, write, unregister, and what a bad argument gives;
- a DLL of resources only, with no relocations, whose address is taken: it opens as data, a resource can be read from it, and opening it as code still
  fails.

Then the real tools: `repro/wibo-link-matrix.py --only 14.16`, and one version that worked before.

## What to deliver

As brief 95, for each PR: a small diff, `do.sh`, and `NOTES.md` with facts for the user to write from.

## Not in this brief

- Other versions: 2015, 2019 and 2022 weren't tried. They probably stop at the same place, but that's a guess.
- Using it in decompdecomp, which runs 2017 through wine (`wine = true` in `toolchains.toml`).

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
