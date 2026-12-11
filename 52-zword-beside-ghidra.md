# Study 52: Zword beside Ghidra: a second opinion for drafts, function discovery and agents (issue #391)

Severity: feature study (not a bug). Read 00-README.md first for setup. decompdecomp line numbers are at `19328fd`
(upstream main on 2026-12-10); Zword's at `6770042` (sai2fast/zword main on 2026-12-11, version 0.2.1). The research
behind this brief was shallow: expect errors, and correct them.

Deliverable: not a diff. In the work directory:
- `52-zword-beside-ghidra-study.md`: what was run, what came out, and the answers to the questions below;
- the comparison scripts and the logs (`script`);
- one brief per PR-sized step the results support.

## The issue

#391, "Add Zword MCP" (enhancement, windows, pc; opened 2026-12-10): the reporter found Zword much faster than Ghidra
and asks for it in the toolkit, linking https://github.com/sai2fast/zword. The only comment so far is the user's, that
they will look into it.

**The user's position, which this study works within:** don't replace Ghidra. Ghidra stays what decompdecomp runs
today; Zword is studied as an addition that gives agents and decompdecomp more information. Where the two disagree,
the disagreement is itself useful. Don't spend the study arguing for replacement; if the numbers say Zword is better at
something, report it, and the briefs still keep Ghidra.

## What Zword is (from its README and docs; to verify)

- A reverse-engineering engine in Rust, Apache-2.0: two programs, `zword` (command line) and `zword-mcp` (an MCP
  server). Prebuilt archives for Linux, Windows and macOS on x86-64 and ARM64; no JVM. No FreeBSD build listed (see
  study 28: it may build with cargo).
- Reads PE/PE32+, ELF, Mach-O, COFF objects and static libraries; x86-64, i386, ARM32/Thumb, AArch64, MIPS32/64,
  R5900, PowerPC, Cell PPU/SPU and others; PS1-PS3 executables and the original Xbox's XBE. Not listed: SuperH, the
  Xbox 360's XEX, GameCube/Wii DOL and REL, N64 ROMs (check each against decompdecomp's consoles).
- Its own numbers (self-measured, "not yet an official leaderboard entry"): decompiles every function of eight
  binaries in 78 s where Ghidra 12.2 took 39 min, at a fraction of the memory; scores above Ghidra on DecBench, whose
  checks include whether the C recompiles to the same code; its pseudocode has fewer `goto`s and unknown values.
  Almost all of its test binaries are 64-bit (x86-64, AArch64); its emulator covers x86-64 and AArch64 only. Most PC
  games decompdecomp sees are **32-bit x86** built by Visual C++: how Zword does there is unmeasured.
- Tools agents could use: find a function, function at an address, decompile, callers, what callers pass
  (`caller_args`), string users, C++ classes and vtables, search bytes and instructions, library signatures. Answers
  say what was read and what was inferred, and mark a function `complete` or `partial`.
- `zword interop-import` reads names and prototypes from a Ghidra XML export, an IDA `.idc`/`.map`, `nm` output or
  CSV. `zword sweep-export` decompiles a whole binary to a TSV (address, status, base64 C, metadata).

## What Ghidra does in decompdecomp today

Ghidra 12.1.4 (`toolchains.toml:823`), headless, through `forks/ghidra.py` (158 lines). Two jobs:

1. **Function discovery and calling conventions** for a whole program on import: `ghidra.functions()`
   (`forks/ghidra.py:135-158`), used by PC (`consoles/pc/__init__.py:317`, `consoles/pc/scratch.py:3185-3200`,
   `:3264`) and PS4 (`consoles/ps4/scratch.py:493-523`). Conventions matter: without Ghidra's decompiler every
   `__fastcall`/`__thiscall` function was imported as `__cdecl` (`forks/ghidra.py:136-142`).
2. **Drafts**: decompiled C for each function of a unit's target object, where m2c can't read the code
   (`forks/ghidra.py:112-128`, `decompile_object`, cached by the object's hash). `forkengine.py:2982-2989` tries m2c
   first, then Ghidra, and marks the draft `/* m2c */` or `/* Ghidra */`; `redraft` (`forkengine.py:3051-`) and the
   background drafter (`can_draft`, `:3009-3015`) use it. PC is the console with drafts of its own
   (`consoles/pc/__init__.py:463`, `own_drafts = True`).

Agents can't ask Ghidra anything while they work: each agent CLI gets decompdecomp's own MCP server and no other
(`agents/claude.py:1-2`, `--strict-mcp-config`; `agents/codex.py:43-50` turns the user's servers off). Their tools are
decompdecomp's (`app/tools.py:316-`, `HANDLERS`). So handing agents `zword-mcp` as is would go against that design; a
decompdecomp tool that asks Zword would not.

## Related briefs and issues

- **Brief 46** (not started): "what agents could ask Ghidra while they work (a Ghidra MCP server, or decompdecomp tools
  of its own)". Same question with Ghidra as the answer. Read it; this study's agent-tool part feeds 46 or merges with
  it. Say which in the write-up.
- **Brief 39** (library functions named from Ghidra's Function ID) and **40** (names from the user's IDA): Zword's
  library signatures and `interop-import` touch both.
- **Issue #270** (feeding names, Ghidra projects and finished decomps into a project) and **#299** (library matching):
  mention where Zword helps; don't take them on.

## Scope

- **In:** PC first (32-bit and 64-bit Visual C++ programs), then a look at each other console that uses Ghidra today
  (PS4, and the fork platforms m2c doesn't read); what Zword adds to drafts, to function discovery, and to agents'
  questions; how it would be installed and pinned (`toolchains.toml`, as Ghidra is).
- **Out:** replacing Ghidra or making it optional; Zword's debugger and emulator; Apple formats; building any of it
  (that is the briefs').

## Game names

As 00-README.md says: no game's name or files in anything delivered. Ask the user which of their projects to use, call
them "test project A", "B"; name functions by address (`FUN_<address>`, `text_<address>`), not by the game's symbols;
don't copy programs, sources, drafts or objects into the work directory beyond what a comparison needs, and keep those
out of anything delivered. Before handing over, search the work directory for the projects' folder names and the
games' program names. Zword's own output quotes the program's strings: keep pseudocode out of the write-up, or only in
short generic excerpts with strings removed.

## What to do

On the user's Mac (Apple silicon), in `~/tmp/decomp-PC/prs/52-zword-beside-ghidra`. Log each run with `script`.
Commands for the user must work in csh.

1. **Install** Zword's prebuilt macOS ARM64 archive, pinned (version, sha256), in the work directory; don't run
   `zword-mcp setup` (it edits the user's agent settings). Record what's in the archive.
2. **Does it read what decompdecomp gives Ghidra?** For each test project: the whole program (32-bit and 64-bit PC),
   and a few of its delinked target objects (`build/<version>/target/text_<address>.obj`, from `tools/delink.py`). Note
   anything it can't open or reads differently.
3. **Function discovery.** Zword's functions for the whole program against the project's (`config/<version>/
   functions.json`, which came from Ghidra): boundaries that agree, that differ, functions only one finds; and
   whether Zword says anything about calling conventions on 32-bit x86 (`__thiscall`, `__fastcall`, `__stdcall`).
   Disagreements are the useful output: could they become notes for agents or checks before a split or join?
4. **Drafts, scored the way decompdecomp scores.** Take functions the test project has already matched (their C is
   known to be right) and a sample of open ones. For each: Ghidra's draft (decompdecomp's cache under the project's
   state folder, or `redraft`) and Zword's. Compile each draft with the project's compiler after
   `Console.adapt_draft`, as decompdecomp does, and score it against the target with decompdecomp's own diff
   (`compile_and_diff` / objdiff). Report per draft: compiles or not, score, and which is closer. Hundreds of
   functions, not ten. If drafts need fixing to compile, count that too.
5. **Names in.** Can Zword's output use the project's names? Try `interop-import` with a CSV made from
   `functions.json` (and from Ghidra's names), then decompile again.
6. **Speed and cost.** A whole-program import with Ghidra (as decompdecomp runs it) against a Zword sweep of the same
   program; one unit's drafts each way; memory. The user's Mac, nothing else running.
7. **Agent questions.** Which Zword answers would an agent use that decompdecomp's tools don't give today (callers,
   what callers pass, string users, vtables)? Sketch them as decompdecomp tools that ask Zword (not `zword-mcp` handed
   to the agent), and say how that fits with brief 46.
8. **Other consoles.** For each console that uses Ghidra today, whether Zword reads its programs at all, from step 2's
   method on one program each where the user has a project.
9. **Check for game names**, then **write the briefs**. Likely shapes, each only if the results support it:
   - Zword as an optional tool in `toolchains.toml` (pinned, per platform), installed beside Ghidra;
   - a second draft, `/* Zword */`, stored beside Ghidra's and shown to agents with both (where step 4 shows it helps);
   - a discovery cross-check: where Zword and Ghidra disagree on a function's bounds or convention, a note or a check;
   - one or two read-only agent tools backed by Zword (with brief 46).

## Questions the write-up answers

- Does Zword read 32-bit Visual C++ programs and decompdecomp's delinked objects well?
- On matched functions, are Zword's drafts closer than Ghidra's, by decompdecomp's own score? On which kinds of code?
- Where do Zword and Ghidra disagree on functions and conventions, and who is right (check against matched functions)?
- How much faster is it on a real game's program, and does that matter for decompdecomp (Ghidra's cost is paid once
  per import and once per unit, then cached)?
- Which agent questions would Zword answer that nothing answers today?
- What would it cost to keep it pinned and installed on every platform decompdecomp runs on?

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
