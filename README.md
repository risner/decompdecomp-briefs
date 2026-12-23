# decompdecomp briefs

Work briefs for [decompdecomp](https://github.com/decompteam/decompdecomp): one Markdown file per bug, small feature or
study, each written to be handed to a coding agent, together with [00-README.md](00-README.md), as a self-contained
work item. These are a contributor's working notes, not the project's own documentation, and not an official issue
tracker: decompdecomp's issues and pull requests are on its own repository.

## What's here

- **[00-README.md](00-README.md)**: the common ground every brief assumes: where the work happens, what gets
  delivered (a diff, `do.sh`, `COMMIT.txt`, `PR.md`), who runs which commands, and the status tables. It's written for
  the agent doing the work.
- **`NN-short-name.md`**: a brief. "Fix" briefs describe a problem, the files involved, what a fix should do and the
  tests to add. "Study" briefs (Severity: feature study) ask a question and end in a write-up and new briefs, not a
  pull request.
- **`NN-PRnnn-short-name.md`**: a brief that became pull request #nnn on decompdecomp.
- **`✅NN-…`**: the brief is complete. For `✅NN-PRnnn-short-name.md`, its pull request was merged; for a study, its
  write-up is done and its briefs are written.
- **[_deprecated.md](_deprecated.md)**: the finished briefs that nothing refers to any more. Their numbers are used
  again after 99.

Each brief names the commit its line numbers are at. Code moves after that; the briefs are expected to have errors,
and the agent working one checks every claim before acting on it.

## How a brief is used

1. A person gives an agent `00-README.md` and one brief.
2. The agent checks the brief's claims against the code, asks about what doesn't hold, and prepares the change in its
   own workspace as a plain diff.
3. In a work folder it clones the person's fork, makes the branch, applies the diff and runs the checks, and writes the
   commit message and the pull request's text.
4. The person reviews it, commits, pushes and opens the pull request. Nothing public is done by the agent.

## Rules every brief follows

- No game data, and no game's real name: a game is described by its kind ("a Visual C++ 6.0 game").
- Briefs follow decompdecomp's own AGENTS.md and CONTRIBUTING.md; where they disagree, those win.

## Corrections

A brief that's wrong, out of date or unclear: open an issue here saying which brief and what's wrong, with a file and
line in decompdecomp where it helps.

## License

The briefs and READMEs are under [CC BY 4.0](LICENSE): reuse them, changed or not, with credit. decompdecomp itself is
under its own license (GNU AGPL 3.0).
