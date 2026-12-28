# Fix 10: 13 GameCube tests fail on main, and what the reviews of #449 to #465 left

Severity: low (no user meets the failing tests; the rest are small). Read 00-README.md first for setup, tests and the deliverables. Line numbers
here are at `92bf1fa` (upstream/main on 2026-12-27). Branch: `fix/review-follow-ups-449-to-465`. One PR.

**Done: PR #479, merged on 2026-12-28.** Work folder: `~/tmp/decomp-PC/prs/10-review-follow-ups-449-to-465`. The PR's text says which notes were left out, and why.

It goes before briefs 06 and 12: they change GameCube code, and their full test run fails on main until part 1 is in.

## 1. The 13 tests

`tests/test_gc.py`: `test_an_editors_save_during_a_real_build_is_kept` (12 cases) and
`test_an_editors_save_while_the_best_attempt_is_really_built_is_kept`. They fail where CodeWarrior is installed; CI doesn't have it and skips them.

#452 added them, and #449 made GameCube tries build in a copy of the project. Both merged on 2026-12-27, seconds apart. Git had no conflict, but the
tests still expect what happened without a copy. **The app is right:** in all 13 the editor's text is still in the file afterwards.

| Cases | What happens now |
|---|---|
| 10 of the 12 | the agent's change is refused, but by `ForkProject.save`, with another message |
| header baseline, header build | the save comes while `ForkEngine.work` makes the copy, so it's part of the project before the edit. Both changes are kept |
| the best attempt | it's built in the copy, so there is nothing to refuse |

With this diff all 13 pass on `92bf1fa` (run on an Apple silicon Mac with the real tools, 2026-12-27):

```diff
@@ test_an_editors_save_during_a_real_build_is_kept
             assert "_WIN32" in path.read_text()
+        net.forks.work(slug)  # (its copy is made first: a save during that is part of the project)
         net.forks._scores.clear()  # (so the file is built as it is first)
@@
-            net.store.conn.execute("UPDATE functions SET status='matched' WHERE id=?", (other["id"],))
+            with net.store.tx() as db:
+                db.execute("UPDATE functions SET status='matched' WHERE id=?", (other["id"],))
@@
-        with pytest.raises(NetworkError, match=target.name + " doesn't have"):
+        with pytest.raises(NetworkError, match=target.name + " was changed in the project"):
@@
-        net.store.conn.execute("UPDATE functions SET status=? WHERE id=?", (other_status, other["id"]))
+        with net.store.tx() as db:
+            db.execute("UPDATE functions SET status=? WHERE id=?", (other_status, other["id"]))
@@ test_an_editors_save_while_the_best_attempt_is_really_built_is_kept
-        assert "doesn't have" in net.forks.function_diff(slug, name, "best")["error"]
+        assert "error" not in net.forks.function_diff(slug, name, "best")  # built in the copy: their file isn't touched
```

The `tx()` lines are a note from #452's review. Forks of public decomps still build in place, with the old message: check that a test still covers it.

## 2. Worth fixing

Read in the code, not reproduced, but for the last one. Reproduce each first.

| From | Where | What |
|---|---|---|
| #465 | `app/agents.py:716`, `_launch` | when the first save fails, the helper is saved again as paused. If that fails too, its error is raised instead of the first one |
| #458 | `app/saves.py:614`, `restore` | a `decompdecomp.json` that is valid JSON but not an object (a list) gives `AttributeError`, not a message |
| #453 | `app/progress.py:223` | `"size": false` equals 0, so the entry is left out as an empty function instead of refused |
| #453 | `app/progress.py`, the check of `set_aside` | `not_c`'s `t` takes `true` for a number. #453 refused that for sizes and addresses |
| #449 | `app/forkengine.py`, `_edit_shared` | `fp.report()` writes the project's `report.json` before `save` looks for an editor's change, so a refused edit leaves its report there |
| #464 | `arch/arm.py:157`, `piece` | code that ends in a call isn't meant to be judged, but the check reads the last instruction, which can be padding or a pool word |

The last one, tried: `push {lr}; bl` gives no reason, and the same with `mov r8, r8` after it gives "never returns". The function is then set aside, though C makes it.
The last instruction that is neither padding nor in `pool` is the one to look at. Functions already set aside for it stay so unless they're reopened, as #464 did for
its own reason (`_reopen_stale` and `_CACHE_VERSION` in `app/twins.py`). #464's author left this for another PR, and had opened none on 2026-12-27. **The user took it out of this PR that day,** to give
them time: the change is ready and tested in the work folder's `left-for-464/`, for the next round of follow-ups after 2027-01-01.

## 3. Small

Skip any that makes the code worse, and say which.

- #449, `forks/project.py:83`: `_in_folder`'s pattern can match in the middle of a path. `:595`: the folder's name isn't escaped and has no end.
- #452, `app/forkengine.py`, `_edit_shared`: `check_landed()` right after `_build_all` saves a check of the whole game. `unmatch`: "doesn't have the file without X in it" reads badly.
- #453, `app/collab.py:821`: the symbols' defaults are filled again in `app/engine/rooms.py:163`.
- #458, `app/support.py:77`: `~` is taken for the home folder in `~name` too. `app/saves.py:598`: should a `progress` folder that is a link be refused, as the files in it are?
- #465, `app/static/js/home.js:430`: "none" is shown by asking for `win32`; the entry is `null` only for a DLL without one. `app/forkengine.py`, `unmatch`: the claims are deleted before
  the row is known to be matched still.
- #464, `app/engine/core.py:166`: the comment belongs above `done`. `app/twins.py`: the feed counts the functions it meant to reopen, not those it did.
- #443, `.github/workflows/check.yml`: add `ee-gcc-2.95.2`, which is free, to the compilers the Linux checks install, so that they run a compiler through wibo. Check its license entry first.
- #461, in the spam moderator, two parts:

```diff
--- a/tests/moderate_malware.js
+++ b/tests/moderate_malware.js
@@ -192,7 +192,10 @@
         eventName: 'pull_request_review_comment',
         repo,
-        payload: { comment: { id: 99, user: { login: 'badactor' }, author_association: 'NONE', body: payloadText } },
+        payload: {
+          repository: { owner: { type: 'Organization' } },
+          comment: { id: 99, user: { login: 'badactor' }, author_association: 'NONE', body: payloadText },
+        },
       },
--- a/.github/workflows/moderate-malware.yml
+++ b/.github/workflows/moderate-malware.yml
@@ -10,9 +10,10 @@
-# With an optional MODERATION_TOKEN repository secret (a token with org-blocking permission — e.g. a
-# classic PAT with `admin:org`, or a fine-grained token with organization `Blocking users: Read and write`;
-# plus `repo` to also hard-delete spam issues), the offending account is also blocked on the owning org.
+# With an optional MODERATION_TOKEN repository secret, the offending account is also blocked on the owning
+# org. Prefer a fine-grained token with only the organization permission `Blocking users: Read and write`.
+# A classic PAT with `admin:org` also works but can manage the whole org; adding `repo` to it also
+# hard-deletes spam issues.
```

## Tests

- Part 1's, with CodeWarrior. In `PR.md`: they fail on main, and CI skips them.
- One for each fix in part 2 that fails without it. None needs a compiler but perhaps #449's.
- Part 3 needs none of its own, but for #461's.

## Not in this PR

- #463's two notes need nothing: no maximum size is ever set, and the late window state can't be tested here.
- #417: a file edited in the same moment, to the same size, is still missed by a forced sync.
- PRs #202 and #467, open, change `agents.py` and `forkengine.py`. Look at both again before the PR goes out.

## Correctness

Do not assume anything in this brief is necessarily correct; verify each claim first, and say which were wrong.
