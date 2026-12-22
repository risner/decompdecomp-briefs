# Fix 96: wibo's GetTempPath ignores a TMP the program set itself

Severity: low, until a real program is found that needs it. Read 00-README.md first, but **this brief's repository is
decompals/wibo, not decompdecomp**, as in brief 95: read wibo's `AGENTS.md`. Written against wibo main `f951cde` (2026-12-22).
Branch: `temp-path-from-tmp`.

**After briefs 95 and 97.** Those fix programs that stop, and 97 is needed to answer this one's first question.

## No Wine code

**Wine's code can't be used here, not even a few lines.** Wine is LGPL and wibo is MIT. Every rule in brief 95's "No Wine code"
applies, and one more: there's an earlier draft in `~/tmp/wibo/GetTempPathW/wibo` that was made with Wine's source at hand.
**Don't open the draft, its tests, or `~/tmp/wibo/GetTempPathW/reference/` (Wine's source).** Write this from Microsoft's documentation
and wibo's main.

## The problem

Windows' `GetTempPath` uses the program's own `TMP`, then `TEMP`, then `USERPROFILE`, then the Windows folder. wibo's
(`getTempPath` in `dll/kernel32/fileapi.cpp`) reads only the computer's `TMPDIR`, or `/tmp`. So after
`SetEnvironmentVariable("TMP", ...)` a program still gets the old folder.

`GetTempPathW` also returns the length of the path before it's made wide, which is wrong for a path that isn't ASCII.

It's less visible than it sounds. When `TMP` or `TEMP` isn't set, wibo sets it from `TMPDIR` (`ensureTempEnvVariables` in
`processenv.cpp`). decompdecomp's PR #431 sets all three to the same folder.

## First: does anything need it?

**Find a real program that goes wrong today, before writing code.** Two needs have been suggested. Check both, and say what you find.

**1. "`cl.exe` sets `TMP` for the programs it starts", and "2015 and newer fail without this".** Tried on 2026-12-22 on the user's Mac, with
`WIBO_DEBUG=1`: `cl.exe` of 2005 SP1, 2008 SP1, 2010 SP1 and 2017 (14.16), and the linkers of 2008 SP1, 2010 SP1 and 2017.
- None of them set `TMP` or `TEMP`, and none called `GetTempPath`. The only variable they set was `MSC_CMD_FLAGS`.
- 2017 does fail, but for other reasons (brief 97), and it fails the same with the earlier draft.
- That was one or two tiny files each, and 2017 never got to the end of a compile. `cl.exe`, `c2.dll` and `link.exe` of 2017 do import
  `GetTempPathW`, and `cl.exe` and `c2.dll` have the text `TMP` in them. So **try again once brief 97 lets 2017 compile**, with `/Zi`,
  `/MP`, `/P`, a response file, a `/GL` link, and an import library.
- 2013, 2015, 2019 and 2022 weren't tried: they aren't on that Mac.

**2. The buffer handling** (clearing a buffer that's too small, and filling the rest of one that fits). It was added because of what tests showed
on Windows, not because a program broke. Nothing in the runs above needs it. Is there a program that reads the buffer after a
failed call, or past the end of the path? If so, name it in `NOTES.md` and put it in. If not, leave it out.

If nothing needs either, stop and tell the user. The wide length is then a small bug fix of its own, if they want one.

## What the PR does

- `getTempPath` asks for the guest's `TMP`, then `TEMP`. Through `getEnvValueForWindows` they have a value unless the
  program removed both. For that case keep today's folder: leave `USERPROFILE` and the Windows folder out.
- The result is a full path with one backslash at the end. The computer's links stay resolved, as now: on macOS `/var` is one.
- `GetTempPathW` returns the wide length.

**Watch for:** someone who set both `TMPDIR` and `TMP` to different folders on their computer gets the other one after this.

Only what the checks above showed is needed. `GetWindowsDirectoryW` too: wibo adds a function when a program calls it, not before. Of the
tools here only `mspft80.dll` (the `/analyze` checker) imports it.

## Test

In `test/test_temppath.c`: set `TMP`, and both functions give it, with one backslash however many it had; without it, `TEMP`. Put
the variables back at the end. Run it under Wine first (brief 95 has the path), then under wibo.

**Real Windows.** The user ran the comparison in `~/tmp/wibo/GetTempPathW/compare` on Windows, but its output isn't in that folder:
there's no `windows_output.txt`. `.cases.windows`, which `compare.sh` makes from it, is there (2026-12-20 09:48) and equals wibo's. That's what
a passing comparison leaves, but a trial of the script on wibo's own output would too. The file is lost (2026-12-22), so the comparison has to
be run again. When the brief gets here, ask the user to run `build_and_run_windows.bat` on their Windows PC (its `README.md` says how). Then compare with `compare.sh`. Run the programs, but don't read
`temppath_suite.c`: it was written with the draft. Until the new file is here, don't say what Windows does.

## What to deliver

As brief 95: a small diff, `do.sh`, and `NOTES.md` with facts for the user to write from. Two things must be right in it:
- where the expected results come from: Microsoft's documentation, and the runs under Wine or Windows that were really made;
- that it was written without Wine's source, only if it was.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
