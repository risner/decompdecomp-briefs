# Fix 94: the patch tools are offered on consoles they've never been run on

Severity: low-medium. Read 00-README.md first for setup, tests and the deliverables. Line numbers here are at `33510fe`
(upstream/main on 2026-12-22). Part of issue #393: item 3 without its file cap, and what's left of item 4. Branch:
`test/patch-tools-on-each-console`.

**Partly open by n-delic: #475 does problem 2.** The user asked for changes there on 2026-12-28. #477 (brief 93, approved, not merged) changes the tools that the runs here are to cover. Problems 1 and 3 are in no PR.

It doesn't depend on briefs 92 and 93. If they're close to done, do it after them: the runs then cover their changes too.

## The problems

**1. Offered, not run.** `FORK_ONLY` (`src/decompnet/app/tools.py:379`) offers `function_brief`, `compile_patch` and `try_recipes` in
every project-mode project. ROADMAP.md:28 has a ✓ only for PS4. GameCube and Wii, PC, Xbox and DS say "— test written; needs its
tools", and AGENTS.md ("Check every feature on the console you touch") reads "—" as not there yet. The column for public decomps
says "shared project engine", which is how it's built, not a check that ran.

**2. The tool presets name nine tools that don't exist** (`src/decompnet/app/tool_policy.py:13`): `get_candidate`,
`compile_variants`, `get_assembly`, `try_local_repairs`, `compile_family`, `family_targets`, `report_candidate_issue`,
`compiler_experiments` and `get_compiler_trial`. The issue lists six. They do nothing, but someone who reads a preset is told
something false. Does another name do what `get_assembly` was meant to keep? Then the preset is hiding that tool.

**Check first: open PR #475 [n-delic] takes all nine names out** and adds a test for it (checked again on 2026-12-28, `93eaf41`: still so; the user asked for
other changes that day). If it has merged, check that the names are gone from main, and skip this problem, step 5 and the preset test. If it's still open,
leave them to it. Do them here only if it was closed, or merged without them.

**3. A guide sends agents to a file they can't open.** `src/decompnet/app/guide/fork.md:97` points to `docs/COMPILE_PATCHES.md`
"outside your project". Check whether any tool an agent has can read it.

## What the PR does

1. **Run the test that exists**, `test_each_project_demo_dispatches_briefs_patches_and_reversible_recipes`
   (`tests/test_compile_tools_integration.py:89`), for each console:
   - **PC, then Xbox, first.** The user's Mac seems to have what the PC demo needs (`msvc`, `wibo`, `ghidra`, `objdiff-cli`; Java not checked): `_missing`
     (`tests/test_consoles.py:209`) says exactly.
   - **GameCube and DS** need tools that Mac doesn't have now. Installing them is a download, so ask the user first.
   - The test uses one small function. On PC also try a C++ method, and a unit in harness mode (/GL): PR #413 brought those to PC.
2. **ROADMAP.md:28:** a ✓ for each console it ran on, with "demo", as PS4 has.
3. **A console where it fails:** hold the three tools back there, through a flag on the console that
   `_supports` (`tools.py`) reads, as it does for `get_class`. Fix a failure here if it's small; else tell the user.
   **A console it couldn't run on keeps the tools, as on main, and the PR asks the reviewer:** see "The question for the
   reviewer".
4. **Public decomps:** run the three tools once on one real public decomp, and write what was run. Brief 92 has the file cap that
   probably stops them there.
5. **The presets** (only if #475 didn't do it, see problem 2): take the nine names out, or put the right name in. Add a test that every name in a preset is a handler.
6. **The guide:** say what an agent needs in `fork.md` itself, and drop the pointer if it can't be opened.

## The question for the reviewer

This goes at the very top of `PR.md`, above "What it fixes or adds", so it can't be missed. It isn't one for "Not in this PR",
where 00-README.md puts questions. Fill in the consoles, keep it this short, and repeat it as the last line of `PR.md`:

```markdown
> [!IMPORTANT]
> **Question for the reviewer, please answer before merging:** should `function_brief`, `compile_patch` and `try_recipes` be
> held back on a console where they haven't been run yet?
>
> Not run yet: **{consoles}**. This PR leaves them on there, as they are on main. If you'd rather hold them back, it's one line
> for each console, and I'll add it here.
```

If every console was run, there is no question: leave it out, and tell the user.

## Tests

- The preset test above, only if #475 didn't do it: fails on main.
- If a console is held back because it failed: its projects aren't offered the three tools, and the others are.
- `PR.md` lists each console, with the command and its result, and says which weren't run.

## Not in this PR

- **Item 4's style bullet** (quotes and long lines in `compile_tools.py`): leave it. It would conflict with 92 and 93 and change
  nothing for users. New lines follow the repository's style.
- When all three PRs are in, #393 has nothing left. The user closes it.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
