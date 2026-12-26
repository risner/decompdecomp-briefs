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
| ✅10-PR344-setup-x64-missing-amend-281.md | Setup doesn't say a copy has no 64-bit compiler (issue #278) | low |
| ✅11-PR365-reanalyse-needs-every-source.md | one broken source blocks every reanalysis | medium |
| ✅12-PR354-pc-tests-depend-on-order.md | two PC demo tests depend on test order | low (tests only) |
| ✅13-PR353-truncated-program-crashes-reader.md | a truncated program gives a Python error | low |
| ✅14-PR381-github-actions-node24-upgrade.md | GitHub Actions' Node.js 20 warnings | low |
| ✅19-PR419-compiler-folder-with-no-version-hides-the-next.md | a compiler folder with no version hides the whole one beside it | low |
| ✅22-PR375-log-driver-none-linux-runner.md | the macOS Linux runner logs every compile's output | low |
| ✅29-PR376-ui-spent-amount-confusion.md | the "$14 spent" figure looks like a real charge | low (wording) |
| ✅31-PR369-github-actions-pull-request-target.md | GitHub's security change to `pull_request_target` | high |
| ✅36-PR386-cleanup-pc-tests.md | tests in test_pc.py that belong elsewhere | low (tests only) |
| ✅38-PR388-pull-request-template.md | a pull request template | low (process) |
| ✅56-PR412-gamecube-wii-folder-holds-no-game-file.md | a GameCube/Wii folder is refused with a message about Windows games | low |
| ✅83-PR417-windows-forced-sync-misses-an-in-place-edit.md | on Windows a forced sync can miss a file just edited in place (`_signature`, `progress.py:397-417`) | low (tests only) |

## PRs without a brief

| PR | What it does |
|---|---|
| #406 | the TUI map tests no longer fail on slow Windows CI (#405) |
| #409 | an import that finds no readable code says why (#408) |

## PRs by others that the user reviewed

| PR | What it does |
|---|---|
| #228 [RetroGameDeveloper] | limits what native compilers and builds can start |
| #240 [RetroGameDeveloper] | the Functions list shows when a function last improved and was last checked |
| #275 [n-delic] | the Compiler panel says "checking…" only while it checks (#260) |
| #358 [n-delic] | stopping a helper on Windows no longer loops or stops the app itself |
| #359 [n-delic] | claims and rebuilds work with Windows' coarse clock |
| #360 [n-delic] | GameCube and Wii imports find renamed code sections when functions overlap |
| #361 [n-delic] | the server on Windows goes on after a client resets |
| #390 [abilliontokens] | Oh My Pi helpers keep the app's MCP server |
