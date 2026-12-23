# Deprecated: finished briefs and PRs that nothing refers to any more

Every PR here is merged. 00-README.md ("For audits only") says when a row comes here. If something needs one again, move its row back,
unless its number has been used again.

The files are still in this folder. Their numbers are free, and newer briefs use some of them.

## Briefs

| File | Issue | Severity |
|---|---|---|
| ✅01-PR345-names-py-nested-symbols.md | names.py gives EH funclets, EH tables and local statics the function's name | high |
| ✅04-PR350-debug-units-case-collision.md | source names that differ only in case collide on macOS/Windows | medium |
| ✅06-PR364-base-relocations.md | plain numbers become relocations; base relocations are never read | medium |
| ✅11-PR365-reanalyse-needs-every-source.md | one broken source blocks every reanalysis | medium |
| ✅12-PR354-pc-tests-depend-on-order.md | two PC demo tests depend on test order | low (tests only) |
| ✅13-PR353-truncated-program-crashes-reader.md | a truncated program gives a Python error | low |
| ✅14-PR381-github-actions-node24-upgrade.md | GitHub Actions' Node.js 20 warnings | low |
| ✅22-PR375-log-driver-none-linux-runner.md | the macOS Linux runner logs every compile's output | low |
| ✅29-PR376-ui-spent-amount-confusion.md | the "$14 spent" figure looks like a real charge | low (wording) |
| ✅31-PR369-github-actions-pull-request-target.md | GitHub's security change to `pull_request_target` | high |
| ✅36-PR386-cleanup-pc-tests.md | tests in test_pc.py that belong elsewhere | low (tests only) |
| ✅38-PR388-pull-request-template.md | a pull request template | low (process) |
| ✅83-PR417-windows-forced-sync-misses-an-in-place-edit.md | on Windows a forced sync can miss a file just edited in place (`_signature`, `progress.py:397-417`) | low (tests only) |

## PRs without a brief

| PR | What it does |
|---|---|
| #406 | the TUI map tests no longer fail on slow Windows CI (#405) |
| #409 | an import that finds no readable code says why (#408) |
