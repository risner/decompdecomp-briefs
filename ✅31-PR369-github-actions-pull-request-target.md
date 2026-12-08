# Fix 31: GitHub Actions pull_request_target blocked by repo security policy

Severity: medium (CI doesn't run; product code unaffected). Read 00-README.md first for setup, tests and the deliverable.
This brief concerns `.github/workflows/*.yml`, not Python code; line numbers at commit `e37ddd2` (main) apply to those YAML
files — check them against current main before editing. An example affected PR is
https://github.com/n-delic/decompdecomp/pull/368 (base `n-delic:main`, head `risner:test/skip-tests-on-arm-linux`).

## The problem

GitHub restricts `pull_request_target` on public repositories by default:

> GitHub restricts `pull_request_target` on public repositories by default. To allow the event trigger, configure an
> Actions policy.

So the affected workflow can't run at all on `n-delic/decompdecomp`. GitHub now requires repository owners to explicitly
authorize `pull_request_target` on public repos.

## What the fix must preserve

Do not lose, disable, or simplify any existing functionality. The workflow must still:

1. Automatically run test/build runners on PR creation and subsequent commits.
2. Automatically validate PR branch names.
3. Automatically apply the existing PR labels.
4. Preserve all existing workflow functionality, conditions, and integrations.
5. Avoid requiring someone to manually start runners.
6. Avoid requiring repository owners to approve individual PR workflow runs.

## What needs to be investigated

Examine the actual workflow YAML files under `.github/workflows/` (at commit `e37ddd2`; current main may differ) and produce a
concrete unified diff that satisfies all the requirements above. In particular:

- Can `pull_request` and `pull_request_target` coexist safely?
- Which existing operations genuinely require `pull_request_target`?
- Can branch validation run under `pull_request` while label application runs under `pull_request_target`?
- Can the existing functionality be preserved without executing untrusted PR code in a privileged context?
- Is there a way to eliminate the GitHub policy error without requiring repository-owner intervention?

## Security distinction (retain this)

`pull_request` and `pull_request_target` have different security contexts:

- `pull_request` runs automatically for PR activity, including from forks, with restricted permissions (read-only
  `GITHUB_TOKEN`, no secrets).
- `pull_request_target` runs in the base repository's security context and can access repository secrets and write-capable
  tokens.

`pull_request_target` is useful for privileged operations such as applying labels to fork PRs, but must never be used to execute
untrusted contributor code with those privileges.

## Approaches that were rejected

Previous troubleshooting suggested:

1. Replacing `pull_request_target` with `pull_request` — sacrifices functionality (labels/branch validation on fork PRs).
2. Removing or sacrificing PR labeling functionality — not acceptable; feature removal is not a solution.
3. Keeping `pull_request_target` and asking the repository owner to authorize it — requires owner intervention and doesn't
   investigate whether the policy error can be avoided while preserving everything.

None was adequate. Do not propose feature removal as a solution; do not provide hypothetical YAML snippets disconnected from the
actual repository; do not assume existing workflow functionality is unnecessary.

## Required deliverable

A complete, concrete unified diff against the existing repository workflows that:

- Preserves every existing feature.
- Eliminates the GitHub Actions error.
- Runs PR tests automatically.
- Preserves automatic branch validation.
- Preserves automatic label application.
- Maintains appropriate security boundaries.

If achieving all requirements requires a repository-owner setting change, explain precisely why rather than silently dropping
functionality.

## How to verify

- Clone `https://github.com/n-delic/decompdecomp.git` (branch `main`, commit `e37ddd2`), then `uv sync`.
- Inspect `.github/workflows/`; validate each edited YAML (e.g. `python -I -c "import yaml; yaml.safe_load(open(path))"`
  or `yamllint`).
- Where possible, run the workflows locally with `act` (`nektos/act`) against a fork/PR to confirm they trigger and run
  without the `pull_request_target` policy error.
- Confirm a push to a test branch still runs tests/build automatically and that branch validation and label application still
  fire.

## Reference

- GitHub: Securely using `pull_request_target`:
  https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target
- Example Affected PR: https://github.com/n-delic/decompdecomp/pull/368
