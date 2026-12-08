# Fix 38: labels.yml GitHub Actions job warns about Node.js 20 deprecation

Severity: low (CI warning only). Read 00-README.md first for setup, tests and the deliverable. Line numbers are at `906cf90` (main on 2026-12-05). Paths are relative to the repo root.

## The problem

GitHub Actions runners now use Node.js 24 (`ubuntu-24.04`), and Node.js 20 is deprecated. The `labels` workflow job in `.github/workflows/labels.yml` uses `actions/github-script@v7` (line 34), which targets Node.js 20. GitHub forces it to run on Node.js 24 anyway, producing this warning on every `workflow_run`:

```
Annotations: 1 warning
label: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/github-script@v7
```

## Files

- `.github/workflows/labels.yml`: line 34 uses `actions/github-script@v7`.

## What the fix should do

Bump `actions/github-script@v7` to `actions/github-script@v8` on line 34. v8 supports Node.js 24, eliminating the deprecation warning. No other change is needed — the script body and workflow logic are unchanged.

Verify by checking that `actions/github-script@v8` exists and supports Node.js 24 (it was released for that purpose).

## Tests to add

None. This is a CI workflow YAML change; there are no repo tests for it. The agent should confirm the workflow YAML is valid (e.g., `yamllint` if available, or just confirm the version string matches a published release).

## Related

- `.github/workflows/labels.yml:34` — the `uses: actions/github-script@v7` line.
- GitHub changelog: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- The failing run: https://github.com/n-delic/decompdecomp/actions/runs/47960117301
