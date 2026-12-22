# Study 38: a pull request template, from the merged PRs since #300

Severity: low (process). Read 00-README.md first for setup and the deliverables. Line numbers here are at `5182113`
(main on 2026-12-07). This is a study and a PR: first a survey of how merged PRs are written, then a PR that adds
`.github/pull_request_template.md`. It changes only `.github/`, CONTRIBUTING.md and AGENTS.md, so the README's
checks (uv sync, ruff, pytest) are skipped.

## Scope

- **In:** PRs merged into n-delic/decompdecomp numbered #300 and up (about #300-#388): the sections their bodies use,
  and what the repo's own docs ask a PR to say. One default template, `.github/pull_request_template.md`. How the
  template reaches someone opening a PR on github.com and someone using `gh pr create`.
- **Out:** closed-unmerged and draft PRs; the issue forms (`.github/ISSUE_TEMPLATE/*.yml`, already there); several
  templates chosen by `?template=`; a CI check that a PR body has the sections.

## Where things stand

- **No PR template.** `.github/` has `ISSUE_TEMPLATE/` (`bug_report.yml`, `feature_request.yml`, `config.yml`),
  `assets/` and `workflows/`; nothing for pull requests.
- **What the repo already asks of a PR**, spread over two files:
  - `CONTRIBUTING.md:404-415`, "Pull requests": talk it over first (Discord or an issue); the branch name; a change to
    a console or a feature says which of the app's features were run on it and how; one change per PR, saying what it
    fixes or adds and how it was tested; commit messages are one sentence of what users get plus a body saying why;
    don't bump the version; PRs written with an AI agent are fine, but read the diff and make sure the tests pass.
  - `AGENTS.md:116` ("Say in the pull request which features you ran and how"), `:118-121` (reviewers check every
    console and mode the change can reach, the ROADMAP table and the site's cards), `:169` (a game is described by its
    kind, never its title, in PRs too), `:183-186` (branch name), `:200-204` (`site/public/index.html` updated in the
    same PR for console or install changes), `:207` (never game data).
- **Branch names and labels.** `.github/workflows/branch-name.yml` fails a PR whose branch isn't
  `^(feat|fix|refactor|perf|docs|test|ci|build|chore|revert)/[a-z0-9][a-z0-9._-]*$`; `labels.yml` then labels it
  (`feat`/`perf` -> enhancement, `fix` -> bug, `docs` -> documentation). A template doesn't need to repeat this, but can
  remind.
- **The PR body exists only on GitHub.** PRs are squash-merged: the commit subject is the PR's title plus `(#N)`, and
  the commit body is the PR's own commit messages, not its description (checked with `git log -3` at `5182113`). So
  the template shapes only the description reviewers read.
- **Merged PRs #300 and up in main's history** at `5182113` (from the `(#N)` at the end of each subject): 302, 304,
  305, 306, 307, 314, 315, 318, 321, 322, 323, 326, 331, 336, 338, 339, 340, 342, 343, 344, 345, 346, 347, 349, 350,
  351, 352, 353, 354, 355, 356, 358, 359, 360, 364, 365, 367, 368, 369, 371, 375 (41). Some may have merged since
  2026-12-07. The bodies aren't in git, so the survey needs the GitHub API (below).

## How the template reaches a PR

- **github.com.** A file named `pull_request_template.md` in `.github/`, the repo's root or `docs/` on the default
  branch pre-fills the description box when a PR is opened in the browser. `.github/` is the usual place and keeps
  it beside the issue forms. Checked against GitHub's docs ("Creating a pull request template for your
  repository"): the three places, and only once it's merged into the default branch.
- **`gh pr create`.**
  - With `--body` or `--body-file`, gh sends that text as it is: the template isn't added.
  - Without them, run interactively, gh offers the repo's template as the starting body in the editor.
  - `-T`/`--template <file>` names a template file to start from (per gh's manual: "Template file to use as starting
    body text").
  - The manual says nothing on how `--template` mixes with `--body-file`; this workflow doesn't use `--template`.
- **This workflow** writes `PR.md` and passes it with `--body-file`, so the template doesn't arrive by itself: the
  agent writing `PR.md` reads the template from the clone and follows it. The README's second diff
  (`readme-2-after-template-merged.diff`) says so once this PR is merged.
- **Comments.** `<!-- ... -->` guidance is visible while the description is edited and hidden once it's posted, so the
  template can explain each section without leaving text in the PR.

## Survey (`pulls.json`, run 2026-12-08)

`gh pr list --state merged --limit 200` returned 200 PRs; the 41 numbered #300 and up are exactly the list above, so
none merged after `5182113`. Authors: risner 31, n-delic 9, RetroGameDeveloper 1. Branches: fix 31, feat 4, test 3,
perf, chore, ci 1 each.

| What | PRs (of 41) | Notes |
|---|---|---|
| An opening paragraph saying what was wrong and what users get | nearly all | usually with no heading; headed ones vary: "What this fixes", "What it fixes", "What went wrong", "The problem", "Why", "Cause" |
| "What changed" / "Changes" / "What" | 21 with a heading | the rest say it in paragraphs or a list |
| A tests section: "Tests" (17), "Verification" (3), "Testing" (2), "How I tested it" (2), "How it was tested" (1) | 25 with a heading | 29 give pass counts ("28 passed, 17 skipped"); 20 say a new test fails without the change; 32 mention ruff |
| An issue link, "Fixes #N" or "Closes #N" | 9 | at the top (n-delic's style) or the bottom; 31 mention some #N |
| "Not in this PR" / "Not covered" / "What this doesn't fix" | 5 | |
| Questions for review | 3 | |
| Which app features were run (CONTRIBUTING.md asks for it on console/feature changes) | 3 | 346, 351, 371 |
| A "Generated with [redacted] AI" footer | 8 | all from n-delic or RetroGameDeveloper |
| A checklist (`- [ ]`) | 0 | |

What the docs ask that PRs most often leave out: which features were run (3 of 41). What no PR used: checklists.

## The template (as delivered)

- `## What it fixes or adds` (CONTRIBUTING.md's words), with the issue link inside it: most PRs open with this,
  and the issue link sits at the top in n-delic's PRs.
- `## What changed`, `## Tests` (the most used names), `## Not in this PR` (optional, with questions for review).
- Guidance only in `<!-- -->` comments, taken from CONTRIBUTING.md and AGENTS.md: the title becomes the squash
  commit's subject (one sentence of what users get); a game by its kind; tests that fail without the change; the
  ruff and pytest commands with results; the features run for a console or feature change.
- No checklist: no merged PR used one, and the docs' rules are already checked by CI (branch name, ruff) or reviewers.
- One sentence each in CONTRIBUTING.md ("Pull requests") and AGENTS.md ("Conventions", after the branch rule): `gh pr
  create --body`/`--body-file` doesn't fill the template in, so write its sections yourself. Most PRs come from
  agents (branch-name.yml's comment), which use `gh`, so AGENTS.md is where they'll see it.

The squash merge doesn't lose the description: it stays on the PR's page; it just isn't copied into git. The template
doesn't change for that, but it says the title is what git keeps.

## What it would take

1. The user runs one read-only gh command, saving every merged PR's body to `pulls.json` in the work directory.
2. Survey it (above), then write `.github/pull_request_template.md`.
3. One sentence each in CONTRIBUTING.md and AGENTS.md pointing at the template.
4. The PR: branch `docs/pull-request-template` (labelled documentation), the README deliverables, `PR.md` written to
   the new template.
5. After it's merged: apply `readme-2-after-template-merged.diff` to 00-README.md.

## Correctness

Do not assume anything in this brief is necessarily correct; independently verify my assertions, question my
assumptions and convictions, and challenge or correct me whenever you believe I may be wrong.
