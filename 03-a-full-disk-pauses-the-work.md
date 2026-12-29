# Fix 03: when a disk is full, pause and say so instead of failing one thing after another

Severity: medium (nobody has reported it; when it happens, agents and searches go on for hours, failing everything). Read 00-README.md first for
setup, tests and the deliverables. Line numbers here are at `4b59de4` (upstream/main on 2026-12-28). Branch: `fix/pause-when-a-disk-is-full`.

The user asked for this on 2026-12-29, while brief 36 was tested. **This brief says what to look into. Only "What is known" was checked.** Do "Find out
first", tell the user what you found and what you'd build, and wait for the answer before building it.

## The problem

"No space left on device" is the system's own error, and any write can get it. The app has no common answer to it: `src/` never looks for it
(no `ENOSPC`, `disk_usage` or `SQLITE_FULL` at `4b59de4`). Each place fails in its own way, and the work goes on to the next function, which fails too.

## What the user wants

- The app notices that a disk is full, whichever write found it, and **pauses** what can't work: compiles above all, and with them the
  agents, the permuters and the autopilot.
- One clear message, once: which disk, which folder, and what to do.
- Nothing is blamed on the C, and no try or turn is counted.
- Work goes on when there's room again. Whether by itself or by a button is to be decided.

## What is known

Tried on tiny disks, on a Mac:

| What meets the full disk | What happens on main |
|---|---|
| A compile's setup, in a chosen folder (`compile_source`, `compiler.py`) | done again in the app's own folder, and said once in the log |
| The same, with nowhere else to go; or in WSL (brief 36) | `OSError`, errno 28, goes up to the caller |
| The compiler, while it writes its object | a failed `CompileResult`: it looks like C that doesn't compile, and "No space left" is only in its log |
| The database (`Store.tx`, `src/decompnet/store.py:415`) | `sqlite3.OperationalError`, "database or disk is full", `sqlite_errorname` `SQLITE_FULL`. It rolls back, and the next write works once there's room. It is **not** an `OSError` |

Read in the code, not tried:

- The permuter logs the error and takes the next function (`_turn`, `app/permute.py`). The autopilot counts the function as failed (`one`, `app/engine/autopilot.py`).
- `Network` records an agent's try whose compile failed (`network.py`, after `_compile`), so a full disk is recorded as a compile error.
- `Path.write_text` empties a file before it fills it. On a full disk that can leave a project's file empty: worse than a failed compile. `write_whole`
  (`forks/project.py:147`) writes beside the file first, so the old one stays.

The script for the database, with the commands to make a small disk for it, is `repro/full_disk_database.py`.

## What this overlaps with

- **Brief 83**, part 1: a compile whose folder is full is done again elsewhere. That's for when there is somewhere else; this brief is for when there
  isn't, or when another disk is full. Its diff has a test for "no room" (`_NO_ROOM`: `ENOSPC` and `EDQUOT`).
- **PR #357** (brief 21), "Require it": stops compiles when the chosen folder can't be used. It already has a `WorkDirProblem` that isn't taken for
  bad C, the callers that stop for it, and `compiles_stopped` in `app/server.py`, which stops the helpers and puts the reason on their cards.
- **Brief 02**: `functions.json` written with `write_whole`.

One mechanism should serve all of them. Work out which PR should bring it, and say so: perhaps this one, with 83 and #357 on top of it.

## Find out first

1. **Every kind of write, and what a full disk does to it today.** Compiles (ROM and project mode, WSL, the Linux runner), ninja builds, the database, a project's sources
   and config, settings, saves and exports, downloads and installs, git commits, logs. For each: what is raised, who catches it, what the user sees, and whether anything is
   lost or left half-written. Try the important ones on a small disk.
2. **How each system says it.** `ENOSPC` and `EDQUOT` (a quota) on Linux and macOS; Windows' error for a full disk, and what Python makes of it; `\\wsl.localhost`, where
   the full disk is Linux's and the error passes through Windows; `SQLITE_FULL`.
3. **Programs the app starts** (compilers, ninja, git, Ghidra). They only print their own message, in their own words. Asking the disk for its free space after a failure
   may be surer than reading the text. What does that cost for a compile that failed because of its C, which is most of them?
4. **One place to notice it.** Is there a point that many writes pass through, or does each kind need a line? `Store.tx`, `Network._compile` and `ForkEngine`'s builds are
   candidates. A wrapper around every `open` is not.
5. **What "pause" is.** What can stop and start again today (`app/agents.py`, `app/permute.py`, `app/deep_permuter.py`, `app/drafts.py`, `app/twins.py`, the autopilot)? #357 stops
   the helpers, and the user starts them again. Is that enough, or should they wait and go on?
6. **Which work each disk stops.** The compile folder, the projects' disk, the database's and WSL's memory can all be different. A full compile folder needn't stop someone who
   reads code; a full database disk stops everything that's recorded.
7. **Low, not yet full.** Is a warning before it's full worth it, and at what size? For WSL's `/dev/shm`, 512 MB was estimated in brief 36 (15 MB for a compile
   with 5 MB of headers, 32 at once). It's an estimate, not a measurement.
8. **When it can't be said.** The log and the database may be on the full disk. The message has to reach the window without writing.

## What to build

Decide from the answers. The least that would do: one exception that means "the disk is full, it's not the C", raised by compiles and the database; the work that compiles stops for it, as
in #357; and one notice on the home page. If more is worth it (config files, installs, exports), propose it as briefs of its own instead of growing this PR.

Not in it: finding room by deleting anything of the user's.

## Tests

- No test may fill the computer's own disk: raise the error from a stand-in, or use a small disk made for it.
- A compile that meets a full disk isn't recorded as a try, and no turn is counted. A compile that fails because of its C still is.
- The database: after `SQLITE_FULL` and room again, the next write works, and nothing of the failed one is there.
- The notice is said once, however many compiles meet it, and goes away when there's room.
- Windows 11, with WSL: the user runs it. Give the commands.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
