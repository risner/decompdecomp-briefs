# Study 08: which of pret/agbcc's open PRs are worth having in our agbcc

Severity: feature study. Read 00-README.md first: a study delivers a write-up (`08-open-pret-agbcc-prs-worth-taking-study.md`) and one brief for each PR worth taking. It opens no PR.

## The question

`decompteam/agbcc` is our own fork, and brief 70 makes decompdecomp use it. pret has seven open PRs by others (2026-12-28). For each: does it help someone who decompiles a GBA game with decompdecomp, and is it safe to take?

| pret PR | What it says it does | Size | On pret's master | First look, not checked |
|---|---|---|---|---|
| #67 | brings back `-mtpcs-frame` and `-mtpcs-leaf-frame`, "known to be required to match exactly main.c" in two games and related projects | 2 files, +294 -24 | applies | the likeliest: without it some functions can't match |
| #91 | prints the register allocator's decisions when `AGBCC_TRACE_ALLOC` is set | 2 files, +21 -1 | applies | could help agents, if the app shows it |
| #49 | `-fdwarf-bugfix`, so that readelf and Ghidra read the debug information | 3 files, +16 | conflicts | only if something here reads agbcc's debug information |
| #74 | builds on Haiku | 2 files, +11 | applies | no user here |
| #78 | CI with several GCC versions, and GCC 14 | 4 files, +39 -9 | conflicts | master has a fix for GCC 14 and 15 since (`84d56fc`). The rest is CI, which brief 07 changes |
| #63 | `install.sh` installs to `/opt/pret` by default | 1 file, +40 -25 | applies | the app doesn't use `install.sh`; the release workflow does |
| #45 | builds and installs binutils too | 8 files, +78 -61 | conflicts | the app has its own (`arm-gnu`) |

## What to find out for each

1. **Need.** Look for a real use: a public decomp, an issue, a function that can't match. For #67, find functions in public decomps that need the flag, and see whether agbcc with it matches them.
2. **Nothing else changes.** With the new flag or variable not used, `agbcc` and `old_agbcc` must give the same output as before for the 250 files of `~/tmp/agbcc94/corpus3` (`compare3.sh`), on Linux and on a Mac.
3. **The code.** Read all of it: undefined behaviour that GCC and clang treat differently (brief 68 was one), and reads of memory that was never set (brief 69).
4. **What decompdecomp would need:** the flag in `search_flags` and in the agents' guide (`guides/agbcc.md`), or a way to show the trace.
5. **Terms.** agbcc is GPL-2.0. Code that's taken keeps its author: take their commits, or give the `Co-authored-by:` line.
6. **Cost.** Each one taken moves us further from pret, and anyone who builds the same game with pret's agbcc doesn't have it. Say so where a match would depend on it (#67).

Also look at what was said on each PR and why it's still open, and whether there are new ones.

## The write-up

A table: take, don't, or later, with the reason in one line and the evidence below it. "None" is a fine answer.

## When

Any time. A PR it recommends goes into `decompteam/agbcc` after brief 07, so that each change comes out as a release of its own. Brief 70 doesn't wait for it.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
