# Fix 16: CI's Windows job saves another Ghidra with every toolchain change

Severity: low (CI only; nothing changes for users). Read 00-README.md first. Branch: `ci/ghidra-cache-key-windows`.

**After PR #514 (brief 90) and PR 515 (`ci/ghidra-cache-key`) have both merged.** The diff below needs both and applies to neither
alone. 515 stands for that PR's number, which it didn't have when this was written. Line numbers are in
`.github/workflows/check.yml` at `6f7a332` with both PRs applied.

## The general problem

CI installs Ghidra for `tests/test_ghidra.py` and keeps it in GitHub's Actions cache, about 560 MB for each system. A cache is found by
its key. The key was a hash of all of `src/decompnet/toolchains.toml`, which lists every tool, so changing any other tool gave Ghidra
a new key. The pull request then saved its own copy for each system, and pull requests can't read each other's caches, only `main`'s.

On 2027-01-01:
- The repository had 11 GB of caches. Ghidra was 8.4 GB of it, in 15 copies: 12 for macOS and Linux, 3 for Windows.
- GitHub's default limit is 10 GB. Over it, GitHub deletes the least recently used caches, which can include `main`'s. Jobs then
  download or build Ghidra again.
- `toolchains.toml` had had 11 versions on `main` since 2026-11-08, and Ghidra's entry was the same in all of them.

The fix is a key made only from what the cached folder holds. `toolchains.fingerprint()` (`src/decompnet/toolchains.py`) already gives
that: a hash of an entry's archives and the other fields that change an install. The app uses it to tell whether an installed tool has
to be installed again.

## Prior work: PR 515

PR 515 made that change for the `macos` and `check` (Linux) jobs. Each has a step with `id: ghidra` that writes the fingerprint to
`$GITHUB_OUTPUT`, and the cache key uses `steps.ghidra.outputs.key`. The comment that says why is in the `macos` job.

It left out the `windows` job because #514 changes the same lines there. `main` only takes squash merges, and in a local simulation
every version that included Windows conflicted once #514 was squashed, even one stacked on its branch. Resolving that takes a push, and
`main` dismisses approvals on a push. This brief is that left-out part.

## What this PR does

The `windows` job (:20) still has the old key (:35). Give it the same step and key, with two differences:
- **The JDK's fingerprint too.** Since #514 this job has no `setup-java`: Ghidra's install brings the JDK, and the job caches it beside
  Ghidra. With Ghidra's fingerprint alone, a new JDK wouldn't change the key. CI would restore the old JDK, install the new one
  again in every run, and never save it.
- **`shell: bash`.** Windows runs steps in PowerShell, where `"$GITHUB_OUTPUT"` isn't the environment variable.

The diff, also in `~/tmp/decomp-PC/prs/ci-ghidra-cache-key/windows-after-both.diff`:

```diff
diff --git a/.github/workflows/check.yml b/.github/workflows/check.yml
index 0f2721c..8c30182 100644
--- a/.github/workflows/check.yml
+++ b/.github/workflows/check.yml
@@ -26,13 +26,19 @@ jobs:
       - run: uv run ruff check src tests projects
       # No setup-java here: the runner's default Java (17) is too old for Ghidra, so Ghidra's install brings the
       # pinned JDK, as it does on a user's computer that has none
-      - name: Cache Ghidra and its JDK (again when toolchains.toml changes)
+      - name: Ghidra's and its JDK's fingerprints, for the cache key (see the macos job)
+        id: ghidra
+        shell: bash
+        run: >-
+          uv run python -c "from decompnet import toolchains as t;
+          print('key=' + '-'.join(t.fingerprint(t.get(i)) for i in ('ghidra', 'jdk')))" >> "$GITHUB_OUTPUT"
+      - name: Cache Ghidra and its JDK (again when their entries change)
         uses: actions/cache@v6
         with:
           path: |
             ~/AppData/Local/decompnet/toolchains/ghidra
             ~/AppData/Local/decompnet/toolchains/jdk
-          key: ghidra-${{ runner.os }}-${{ runner.arch }}-${{ hashFiles('src/decompnet/toolchains.toml') }}
+          key: ghidra-${{ runner.os }}-${{ runner.arch }}-${{ steps.ghidra.outputs.key }}
       - name: Ghidra (on a Mac its decompiler is built), for tests/test_ghidra.py
         run: uv run python -c "from decompnet import toolchains; toolchains.install('ghidra')"
       - name: Native Windows and portable regression tests
```

## Verify first

- Both PRs are merged, and the `windows` job caches `toolchains/ghidra` and `toolchains/jdk`. If either merged in another form, make the
  change by hand instead of forcing the diff.
- If #514 was closed, or the job has `setup-java` again and no longer caches the JDK, use Ghidra's fingerprint alone, as the other jobs do.
- The Windows job in PR 515's or a later run on `main` still makes a copy for each `toolchains.toml` version:
  `gh cache list --repo decompteam/decompdecomp --key ghidra-Windows --limit 100`.
- PR 515 did what it says: after a merge that changed another tool in `toolchains.toml`, macOS and Linux kept their keys
  (`--key ghidra-macOS`, `--key ghidra-Linux`). If they didn't, stop and tell the user: this has the same fault.

## Tests

It changes only a `.github/` file, so 00-README.md's `uv sync`, ruff and pytest steps are skipped, and there's no `small.log` or `full.log`.

Done on 2027-01-01 on macOS, with both PRs and this diff applied to `6f7a332`: the three jobs' commands, taken from `check.yml`, ran with each
system's platform set in place of the real one. Each wrote one `key=` line. Changing another tool's entry changed no key, changing Ghidra's
archive changed all of them, and changing the JDK's archives changed only the Windows key. Do it again on the merged `main`.

**Never run on Windows.** This PR's own Windows job is the first to. Before asking for a review, look at it:
- the cache step's key ends in two fingerprints joined by `-`;
- the first run installs Ghidra and the JDK and saves them, because the key is new. Run the job again: it restores them.

## Not in this PR

- `toolchains-wibo` (:136), the Linux compilers' cache, 1.7 GB in 4 copies, still hashes the whole file. It holds many tools, so more of the
  file's changes do concern it.
- A change to the code that builds Ghidra's decompiler (`_build_ghidra_decompiler`), without one to Ghidra's entry, doesn't renew the
  cache. It didn't with the old key either.
- Old copies need no clearing: GitHub removes caches unused for 7 days.
