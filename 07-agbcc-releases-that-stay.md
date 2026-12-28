# Build 07: agbcc releases that stay, in our own repository

Severity: medium (brief 70 can't start without it). Read 00-README.md first, but **this brief's repository is `decompteam/agbcc`, not decompdecomp**: the README's clone, `uv sync`, ruff and
pytest steps don't apply. Its deliverables and who-runs-what rules do. Line numbers are at pret/agbcc `da598c1`, which `decompteam/agbcc`'s master was on 2026-12-28. Branch: `releases-that-stay`, from
the user's `macos-release` (`f8bd2d6`, the branch of pret's #94, brief 66).

## Why

pret's workflow (`.github/workflows/build.yml`, `deploy`) puts every build in one release, `release`, and replaces its files on each push to master (`allowUpdates`). #94 adds two Mac archives to it, the same
way. An app that pins a file by SHA-256 stops installing at the next push, and the older build is gone. The app needs each build at an address that never changes, with the older ones kept.

`decompteam/clang-5.0.2` already works like that, and is the model (`.github/workflows/build.yml`): a pushed tag builds, checks and makes a release of its own, and `gh release create` fails if the release is
there already.

## What the PR does

1. **A release for each tag.** A push to master or a pull request only builds and checks. Pushing a tag also publishes, and nothing is ever replaced or removed. The moving `release` goes: nobody uses ours yet.
   Suggested tags: the date, `2026-12-31`, with `-2` for a second one that day. Ask the user.
2. **What a release has:** `agbcc.tar.gz` (Linux), `agbcc-macos-arm64.tar.gz`, `agbcc-macos-x86_64.tar.gz`, their SHA-256s, and in its text the commit and what differs from pret.
3. **All or nothing.** In #94 a failed build is left out, and a failed `compare-macos` doesn't stop the release. Here either one stops it.
4. **Linux compared too.** With briefs 68 and 69 in, the Linux and Mac builds should give the same objects, so `compare-macos` can include Linux. Check that first: without them they differ.
5. **Actions pinned by commit,** and `contents: write` only in the job that publishes, as in the Clang workflow. pret's uses `@main`.

## The older version

pret's current Linux file (`agbcc.tar.gz`, sha256 `bcf0197e3e27d8e08506a142e25fa68ea7f6679a98347a6406804eb3f9ff4d29`, built from `da598c1`) is the one every decompdecomp user has now, and pret's next push
replaces it. Propose to the user a release that holds that same file, unchanged, tagged on `da598c1` (`pret-2026-01-20`, say). It keeps the old output available, and the app could be pointed at it at once if pret pushes.
Its source is the tagged commit, which the GPL asks for. The new workflow must not run for that tag.

## Order

1. The PRs of briefs 68 and 69 merge in `decompteam/agbcc`.
2. This one. It has #94's commit in it, so #94 needs no PR of its own there.
3. The first tag, then brief 70.

## Check first

- GitHub Actions is on there: a new fork has it off, and there was no run on 2026-12-28. The user can't write to the repository or change its settings, so someone else turns it on, merges and pushes the tag.
- GitHub can lock a release's files after it's published ("immutable releases", a repository setting). If it's offered there, suggest it.
- Is `macos-15-intel` still offered? GitHub retires it in August 2027.

## Tests

- `actionlint` on the workflow, with no new warning.
- The packaging steps run on the user's Mac, as in brief 66. `tar tzf` lists the same paths as pret's archive.
- On the user's own fork, if they agree (it publishes there): a push to master makes no release, a tag makes one with all the files, and the same tag run again fails and changes nothing.

## Deliverables

The README's, without `small.log` and `full.log`. In `do.sh`, `gh pr create --repo decompteam/agbcc --base master --head risner:releases-that-stay`.

## Not in this PR

- The app's own change: brief 70. pret's open PRs by others: study 08.
- Clang: its workflow already does all this.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
