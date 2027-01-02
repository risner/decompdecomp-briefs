# Fix 97: make Visual C++ 2017 work under wibo

Severity: medium (2017 needs wine today, on Linux and macOS). Read 00-README.md first, but **this brief's repository is decompals/wibo,
not decompdecomp**, as in brief 95: read wibo's `AGENTS.md`. Written against wibo main `ddca376` (2026-12-23), with the 32-bit 14.16
compiler of the `msvc2015` pack where nothing else is said. Branch: `visual-cpp-2017`.

**The PR makes Visual C++ 2017 work.** That's its title and its whole story: everything `cl.exe` and `link.exe` need, in one PR.

**After wibo #181** (the user's, open on 2026-12-27; since its review the data-only load is an `asData` flag of `loadModule`), which opens DLLs as data. Without it `cl.exe` can't open `1033\clui.dll`, its messages, and
stops. If it isn't merged yet, ask the user whether to start on top of it.

## No Wine code

**Wine's code can't be used here, not even a few lines.** Every rule in brief 95's "No Wine code" applies. Take what each function does
from Microsoft's documentation, not from what Wine gives back. Running the finished tests under Wine is fine, as `AGENTS.md` asks.

## The problem

`cl.exe` and `link.exe` both stop at once:

    call reached missing import EventRegister from advapi32

It's their telemetry, and it's only the first thing missing. On 2026-12-23, on the user's Mac, a throwaway wibo with #181,
exception handling and quick stubs for the nine functions below compiled a C and a C++ file, also with `/O2` and `/GL`, and exited 0.

**`14.16-x64` needs the same list.** Its compiler makes 64-bit code but is a 32-bit program itself. With the same stubs it compiled a C and
a C++ file, and `link.exe /lib` made a library. Its objects weren't compared with wine's.

## What's missing

**To compile.** In the order `cl.exe` got to them:

| | Function | DLL | What it's for, and what the stub did |
|---|---|---|---|
| | `EventRegister` | advapi32 | telemetry. **Written and tested:** see below |
| 1 | `RtlCreateUnicodeString` | ntdll | the name of the source's folder |
| 2 | `NtCreateFile` | ntdll | opens that folder: access 0x100081, share 7, `FILE_OPEN`, options 0x11 |
| 3 | `RtlFreeUnicodeString` | ntdll | |
| 4 | `GetFileInformationByHandleEx` | kernel32 | class 13 (`FileRemoteProtocolInfo`) on that folder. Failing with `ERROR_INVALID_PARAMETER` was enough |
| 5 | `NtClose` | ntdll | |
| 6 | `QueryDepthSList` | kernel32 | `c2.dll`'s threads. A `/GL` link needs it too |
| 7 | `InterlockedFlushSList` | kernel32 | same |
| 8 | `FreeLibraryAndExitThread` | kernel32 | same |
| 9 | `VariantClear` | oleaut32 | by its number, 9, at the end, on a `VT_ERROR`. Only reached once exceptions work |

`NtQueryDirectoryFile` is imported beside 1 to 5 but wasn't called.

**And exceptions:** the next section.

**For the same objects.** Without these nothing stops: the object just has no `.chks64` section, the checksums of its other sections.
`c2.dll` asks bcrypt for `BCryptOpenAlgorithmProvider` and goes on without it. It also names `BCryptGetProperty`, `BCryptCreateHash`,
`BCryptHashData`, `BCryptFinishHash`, `BCryptDestroyHash` and `BCryptCloseAlgorithmProvider`; those weren't seen to be called. Which
hash it wants isn't known. In the three objects compared, every other section was the same, paths aside. Decomp projects compare
code, so this may not matter to them, but it does to a whole-file comparison.

**For other options.** Each is where it stopped; more may follow:

| With | Stops at |
|---|---|
| `cl.exe /Zi` | `StringFromGUID2` (ole32) |
| `cl.exe /MP`, two files | not a missing function: a thread of `cl.exe` writes through a null pointer, exit code 5. `/MP1` works, and so do two files without it |
| `link.exe` on `/GL` objects | `QueryDepthSList`, number 6 |
| `link.exe`, when the import library is already there | `CoCreateGuid` (ole32) |
| `link.exe /debug` | `NdrClientCall2` (rpcrt4), but only in a 64-bit wibo, as on macOS |

The last isn't about 2017: wibo has a stub, left out of 64-bit builds (`dll/rpcrt4.h`, "TODO"). `/Zi` with 2008, 2010 and their SP1s stops at
it on macOS too. Leave it out of this PR.

`StringFromGUID2` isn't only for `/Zi`, so don't drop it with `/Zi`: any `__interface` with a `uuid` calls it, in .NET 2003 to 2010 (seen
on 2027-01-01 with wibo 1.3.0; 2017 wasn't tried). MFC's `afxwin.h` and ATL's `atlstr.h` have one, so they stop the compiler (brief 35). The
smallest file: `__interface __declspec(uuid("00000000-0000-0000-C000-000000000046")) I { void __stdcall f(); };`

## Exceptions

**What 2017 does.** At the very end `cl.exe` and `link.exe` look for their telemetry's pipe, then for .NET, find neither, and throw a C++
exception (0xe06d7363) that they catch themselves. The object or DLL is already written, and right. But wibo's `RaiseException`
(`dll/kernel32/errhandlingapi.cpp`) ends the program, so the exit code is 99 and a build takes it for a failure. `RtlUnwind`
(`dll/kernel32/winnt.cpp`) returns without doing anything.

**What's needed:** a program can throw an exception and catch it itself.
- `RaiseException` makes the exception and context records and calls the program's handlers, from `fs:[0]` up, until one takes it. If none
  does, the program ends as now.
- `RtlUnwind` calls the handlers below the one that took it, with the unwinding flag, and takes them off the list.
- The list ends with 0xFFFFFFFF. wibo never sets it, so today it starts at zero.
- **The hard part:** a handler that catches never returns. It goes on in the program's own code, so what wibo had on its own stack for that
  call is left behind. It must neither pile up nor be used again. Look at how the generated thunks keep `TEB_SP`.

**What isn't:** turning a bad memory access into an exception, and vectored handlers. 2017 used neither in any run that worked.

Write it from Microsoft's documentation ("Structured Exception Handling", `RaiseException`, `RtlUnwind`, `EXCEPTION_RECORD`). It's the largest
part of the PR. Do it first, and if it grows past a few hundred lines, show the user before going on.

## `EventRegister`

In `~/tmp/decomp-PC/prs/97-wibo-visual-cpp-2017-eventregister/for-2017/`: `event-functions.diff`, and `NOTES.md` with what was run.

- It fails, with `ERROR_NOT_SUPPORTED` and a zero handle, since wibo has no event tracing. Microsoft's page says a failure gives a zero
  handle, and that programs should go on.
- `EventUnregister` and `EventWrite` aren't there: 2017 called neither after that.
- With it alone, `link.exe /lib` works: 54 of 54 libraries the same as Wine's. With exceptions working too, so do plain DLL links: 27 of 27.

## Other people's PRs

**We know about these, and don't wait for them or build on them.** Don't name them in the PR, the commit, the comments or `NOTES.md`, and don't
open or copy their code: ours is written from the documentation. If one is merged before ours, use what wibo then has and leave
that part out.

- **#166** (open) and **#168** (closed): exceptions. #166 was in the throwaway wibo: with it the runs above exited 0.
- **#183** (open since 2026-12-26): `NdrClientCall2` in rpcrt4, the last row of the table above, and `UuidCreate`.
- **#127 and #144** (open, Visual C++ 2013): numbers 1, 2, 3, 5, 6 and 7.
- **#167** (open, TI's compilers): `CoCreateGuid` and `StringFromGUID2`.

## What to do

1. Check that #181 is merged, and see what else wibo has added since `ddca376`.
2. Exceptions, then `EventRegister`, then what's missing "to compile", from Microsoft's documentation, where wibo has each DLL's others. Only
   what's called. `UNICODE_STRING` is in `src/types.h` already; in any new structure pointers are `GUEST_PTR`, so that it works in a
   64-bit wibo.
3. `cl.exe` again, until C and C++ compile with `/O2`, `/Od` and `/GL`, then `/GL` links. Write down any new stop. **If more than about
   five functions turn up that aren't listed here, stop and give the user the list.**
4. Ask the user about the rest: the bcrypt functions, `/Zi`, `/MP`, and a link over an old import library. The PR says 2017 works, so whatever
   is left out has to be in `NOTES.md`.

**One PR,** as wibo's #164 was for Visual C++ 2012, not one for each function.

## Test

Small tests in `test/`, one for each DLL or in the file that has its neighbours, for what Microsoft documents. Then 32-bit Linux as well as
macOS: several of these take structures with pointers in them. For exceptions: one that's caught, one that nobody takes, an unwind through
two handlers, and a loop of 100,000 caught ones, which shows whether stack is left behind.

On an Apple silicon Mac, Linux with threads can't be tested: QEMU's user mode crashes on wibo's threaded tests on main too, and Rosetta in a
Linux VM can't run 32-bit code. wibo's CI runs everything on real x86 Linux once the PR is open, or on the fork if Actions are on there.
If its macOS jobs are cancelled after 15 minutes, no runner was free: that isn't the PR.

Then the real tools, against wine:
- `cl.exe`: the objects of `repro/wibo-link-matrix.py`'s nine sources, with `/O2`, `/O1` and `/Od`, with and without `/GL`. Leave the
  timestamp and `.chks64` out of the comparison, and write every object to the same path: it's inside the object. A `/GL` object has the
  time inside its intermediate code too.
- `repro/wibo-link-matrix.py --only 14.16`, and one version that worked before.
- the same comparison of objects with `14.16-x64`, which the matrix skips.
- a few hundred compiles, several at a time, counting crashes and hangs: 2012's bug only showed that way.

**The matrix needs two changes for 2017,** or every DLL looks wrong:
- it leaves wine's `o.lib` in the folder, and that brings the `CoCreateGuid` stop: delete it, or link in an empty folder;
- 2017 writes a debug directory with a timestamp for each entry, which it doesn't clear.

It needs Python 3.10 or newer.

## What to deliver

As brief 95: a small diff, `do.sh`, and `NOTES.md` with facts for the user to write from.

**Comments and commits: short, plain, as a person would write them.** A comment is one line where it can be, and only where the code doesn't say
it. Tests need fewer still. Two from #181, before and after the user reworded them:

| Draft | What the user made of it |
|---|---|
| "A path inside a folder that can't be read has to fail, not crash. Under wibo, Z: is the host's root folder, and only root can read root's home. Windows doesn't have these folders, so there the calls fail anyway." | "Test a missing file to trigger a failure instead of a crash. Z: = host's root. No Windows test" |
| "TODO: handle the other flags" | "TODO: handle dwFlags and other flags properly" |

The commit and the PR have the same text: a title that says what it does, a sentence or two on what went wrong and with which program, and
"Tested with ...". The user's for #182 is the model:

    Fix random crashes in WaitForMultipleObjects

    Two fixes:
    - Visual C++ 2012's cl.exe crashed or hung about once in 100 compiles. The wait could return while another thread was still using data on the stack.
    - A late SetEvent could also end the next wait, even though the event had already been used up.

    Tested with 2012 Update 4: 8 of 991 compiles failed before, 0 of 1,027 now. The new test fails on main most of the time, and passes on macOS and Wine.

Here that's "Make Visual C++ 2017 work", what it needed, and what was compiled. If the user asks for a draft, write it like that.

## Not in this brief

- The unreadable-folder crash and the DLLs opened as data: #181.
- Other versions. Study 41 (`Wibo-bugs.md`, 2026-12-23) has the first stop of each: 2019 and 2022 also stop at `EventRegister`, 2017's 14.11
  and 14.12 at `CoCreateGuid`. What comes after isn't known.
- `WaitForMultipleObjects`, which made 2012 Update 4 crash in about 1% of compiles: #182, the user's, open on 2026-12-27. It now fixes the other races in the wait
  functions too; those in overlapped reads and child processes are to be a PR of their own. 2017 imports it, but wasn't seen
  to call it, and 555 compiles with the stubs had no crash or hang.
- Using it in decompdecomp, which runs 2017 through wine (`wine = true` in `toolchains.toml`).
- `GetTempPath` (brief 96). `link.exe` does call it, when the import library is already there.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
