# Deprecated: finished briefs and PRs that nothing refers to any more

Every PR here is merged. 00-README.md ("For audits only") says when a row comes here. If something needs one again, move its row back,
unless its number has been used again.

A brief's file is removed when its row comes here, and earlier commits have it: `git log --all -- '<file>'` finds them. The first 23 were removed on 2026-12-28.
The numbers are free, and newer briefs use some of them.

## Briefs

| File | Issue | Severity |
|---|---|---|
| ✅01-PR345-names-py-nested-symbols.md | names.py gives EH funclets, EH tables and local statics the function's name | high |
| ✅02-PR346-split-file-drops-flags.md | split_file drops the file's compiler flags | high |
| ✅03-PR371-own-wine-compiler-preflight.md | an own Visual C++ that needs wine skips the wine check | medium |
| ✅04-PR350-debug-units-case-collision.md | source names that differ only in case collide on macOS/Windows | medium |
| ✅06-PR364-base-relocations.md | plain numbers become relocations; base relocations are never read | medium |
| ✅07-PR382-incremental-thunk-calls.md | calls through an /INCREMENTAL thunk table are named as data | low-medium |
| ✅08-PR372-cxx-import-names.md | C++ imports lose their names | low-medium |
| ✅10-PR344-setup-x64-missing-amend-281.md | Setup doesn't say a copy has no 64-bit compiler (issue #278) | low |
| ✅11-PR365-reanalyse-needs-every-source.md | one broken source blocks every reanalysis | medium |
| ✅12-PR354-pc-tests-depend-on-order.md | two PC demo tests depend on test order | low (tests only) |
| ✅13-PR353-truncated-program-crashes-reader.md | a truncated program gives a Python error | low |
| ✅14-PR381-github-actions-node24-upgrade.md | GitHub Actions' Node.js 20 warnings | low |
| ✅15-PR380-own-visual-cpp-names-by-product.md | an own Visual C++ is named by file version, not product | low (wording) |
| ✅16-PR355-pc-project-header-says-codewarrior.md | a PC project's header says "CodeWarrior" | low (wording) |
| ✅19-PR419-compiler-folder-with-no-version-hides-the-next.md | a compiler folder with no version hides the whole one beside it | low |
| ✅22-PR375-log-driver-none-linux-runner.md | the macOS Linux runner logs every compile's output | low |
| ✅29-PR376-ui-spent-amount-confusion.md | the "$14 spent" figure looks like a real charge | low (wording) |
| ✅31-PR369-github-actions-pull-request-target.md | GitHub's security change to `pull_request_target` | high |
| ✅35-PR434-own-copies-with-one-build-number-give-one-compiler.md | own 2005 RTM and SP1 copies share one id, so the second is never offered | low |
| ✅36-PR386-cleanup-pc-tests.md | tests in test_pc.py that belong elsewhere | low (tests only) |
| ✅38-PR388-pull-request-template.md | a pull request template | low (process) |
| ✅56-PR412-gamecube-wii-folder-holds-no-game-file.md | a GameCube/Wii folder is refused with a message about Windows games | low |
| ✅71-PR448-restore-keeps-data-names.md | opening a save loses data names, so matches that use a global are lost | high |
| ✅80-PR445-compiles-that-dont-land.md | a match can be recorded for code that never reached the file | medium-high |
| ✅83-PR417-windows-forced-sync-misses-an-in-place-edit.md | on Windows a forced sync can miss a file just edited in place (`_signature`, `progress.py:397-417`) | low (tests only) |

## PRs without a brief

The user's own, all merged. They come here as soon as they merge, even when something still names one.

| PR | What it does |
|---|---|
| #406 | the TUI map tests no longer fail on slow Windows CI (#405) |
| #409 | an import that finds no readable code says why (#408) |
| #389 | big games are read in place on Windows (WebView2 only); follow-ups to #216 (#154) |
| #392 | a batch of recipes counts against the claim's compile limit |
| #399 | macOS Intel CI runs its tests again; Intel Mac support ends August 2027 (ROADMAP.md) |
| #402 | review follow-ups to #392, #394 and #401 |
| #439 | review follow-ups to #413, #433 and #434 |
| #452 | review follow-ups to #415, #423, #425, #436, #439, #445, #446, #447, and #450 |
| #453 | review follow-ups to #431 and #448 |
| #463 | on Windows, a window as tall as the screen keeps its size when it's restored (a case #426 left) |
| #465 | review follow-ups to #422, #427, #428, #429, #430, #442, #443, #444, #448, #451 and #454 |
| #470 | a progress test no longer fails now and then when another test's app still saves (met by #452's CI) |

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
