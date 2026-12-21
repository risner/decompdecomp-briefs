# Import 60: find the GBA functions the import missed, and add them all at once

Severity: medium. Read 00-README.md first for setup and the deliverables. First written 2026-12-12 from
RetroReversing's fork, where 282 functions were added by editing the database by hand; rewritten 2026-12-20 against
n-delic's main (`9161cc5`, 1.0.11-alpha.4). The hand-editing procedure is gone: main doesn't need it.

## What main can do already

- **Add one function at a known address.** An agent calls `split_function` with an address outside the function it
  names. `EditMixin.split_function` (`app/engine/editing.py`) reads the new function from the game's bytes with the
  console's `function_at` (GBA's is in `consoles/gba/split.py`) and adds it, with its symbol, target and assembly.
- **Keep it.** A save has it in its layout, and a restore or a room puts it back at its saved size, also where the
  import misses it (PR #401). Bytes that aren't code are refused (PR #402).

## What's missing

1. **Nothing says where the missed functions are.** Agents only add one they happen to notice.
2. **One at a time, by an agent.** There's no way to add a list, and the function named in the call must be one that
   isn't matched yet.
3. **New functions aren't offered first.** On the fork they were put first in the project's `priority` list, so agents
   took them while they were fresh.

## What a fix may do (check with the user first)

- A finder over the bytes no function holds: places that a `bl` or a literal-pool pointer in a known function refers to,
  and that start with a real prologue. On the fork, such a scan found the gaps. A public static recompilation's list of
  addresses that really ran was a good second source.
- The user sees the list and adds all or some, through `_insert_function`, the same code `split_function` uses.

## Checks for each candidate

- A prologue at the start. A jump target in the middle of a function isn't a function.
- Its own literals are inside it, and no literal of another function is.
- It overlaps no function, and ends where the next one starts or before. From reading the code, `split_function` checks
  the address against the function it was given and takes the next function's start as the limit, but doesn't check
  whether a third function already holds that address. Try it: if it adds an overlapping function, fix that first.
- `function_at` ends at the first return, so a function with an early return can come out short (brief 62).

## Related

- Brief 62: functions the import finds with the wrong start or end. Its fix changes what's left to find here: do it
  first.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
