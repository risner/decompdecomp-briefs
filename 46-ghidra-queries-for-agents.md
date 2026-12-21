# Study 46: what agents could ask Ghidra while they work (a Ghidra MCP server, or decompdecomp tools of its own)

Severity: feature study (not a bug). Read 00-README.md first for setup and the deliverable. Line numbers here are at
`5182113` (main on 2026-12-07). Deliverable: a write-up and one brief per PR-sized step (00-README.md,
"Deliverables").

## The question

Agents read a game through decompdecomp's own tools. Ghidra knows more about the whole program than those tools show:
who calls a function, every reference to a piece of data, strings, the types it inferred. Would agents match more,
or faster, if they could ask Ghidra? And if so, through a Ghidra MCP server, or through new decompdecomp tools backed by
Ghidra?

Brief 52 asks the same with Zword as the tool (issue #391). Read it first: the two may end up as one set of tools.

## Where things stand

- **Agents have exactly one MCP server: decompdecomp's.** `app/tools.py:487` makes it ("decomp"). Claude Code runs
  with `--strict-mcp-config --allowedTools mcp__decomp` (`agents/claude.py:102`); Codex switches the user's other MCP
  servers off for the run (`agents/codex.py:43-50`). Its tools: `project_info`, `claim_function`, `get_function`,
  `compile_and_diff`, `last_diff`, `get_context`, `edit_context`, `rename_symbol`, `read_data`, `redraft`,
  `get_class`, `guess_struct`, `compiler_map`, `list_functions`, `search_flags`, `try_compiler`, `find_similar`,
  `search_code`, `read_file`, `edit_file`, `standins_for`, `split_function`, `split_file`, `join_functions` and more
  (`app/tools.py`).
- **`get_function` gives a function's assembly, location, the calls it makes and the data it uses** (:511), not who
  calls it. There's no tool for "every reference to this address" or "the strings near here".
- **Ghidra keeps nothing between runs.** `forks/ghidra.py:72-73` runs `analyzeHeadless` with `-deleteProject`: once at
  import (`functions`, :135, minutes for a big game) and once per source file for drafts (`decompile_object`, :112,
  cached as JSON next to the project). Asking Ghidra anything later means analysing again, or keeping a Ghidra project.

## What to find out

1. **What agents miss.** From agents' sessions on PC games (the feed, `last_diff`, notes): which questions they
   answer by hand that Ghidra could answer (callers, data references, a string's users, a struct's other users).
   Count them on a few sessions.
2. **A Ghidra MCP server, as it exists** (third-party plugins for Ghidra's GUI or headless mode). For each one found:
   its tools, whether they only read or also change Ghidra's database (renames, retypes: outside the judge and the
   project's git, and lost when the project is analysed again), whether it serves several agents at once, and its
   license.
3. **Keeping a Ghidra project per game.** The import analyses the whole program already; keeping its project
   instead of `-deleteProject` costs disk (measure on a big game) and lets later queries skip the analysis. A server
   (a long-running headless Ghidra, a JVM of 2 GB or more per project, `ghidra._env`'s heap) or a query per call
   (`analyzeHeadless -process -noanalysis` with a script: seconds each, mostly the JVM's start)?
4. **The safe shape.** Read-only queries exposed as decompdecomp tools (`callers`, `references`, `strings`), run
   against the kept project, under the memory cap and a timeout (`limits.capped`, AGENTS.md "Conventions"), so agents
   keep one MCP server and nothing outside the judge changes. Compare with letting agents use a Ghidra MCP server
   directly.
5. **Which consoles.** Ghidra runs for PC, Xbox and PS4 (brief 39 lists where); the queries help only where a
   Ghidra project exists, unless brief 39 brings Ghidra to more consoles.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
