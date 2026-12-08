# Fix 22: the macOS Linux runner's docker keeps a log of every compile's output

Severity: low (only macOS users who set up the Linux runner for Sony's PS2 EE-GCC compilers, #197). Read
00-README.md first for setup, tests and the deliverable. Line numbers here are at `906f7bc` (main on 2026-12-02).
Split out of brief 21: it's a per-compile disk write too, but in a different place, and it stands on its own.

## The problem

- `src/decompnet/linuxvm.py`: every compile is a `docker run --rm ...` of its own (`_container`, :130-141, called
  from `run` :210 through `_invoke` :144). The compile's answer comes back on the container's stdout:
  `linuxvm_worker.py`'s `compile_job` (:161) puts the object in it base64-encoded (:195), and `main` prints the JSON
  (:211). `run` reads it from the `docker run` process's stdout (:153, :240).
- Docker's default logging driver (json-file) also writes every line a container prints to a log file in the VM:
  `/var/lib/docker/containers/<id>/<id>-json.log`, in Colima's disk image on the Mac's SSD. So each compile writes its
  object (a third bigger as base64) to that file, and `--rm` deletes it when the container ends. Nothing in
  `linuxvm.py` reads `docker logs`.
- With a deep permuter search on a PS2 project, that's one log file written and deleted per variant.

## What a fix should do

- Add `'--log-driver', 'none'` to `_container`'s `docker run` arguments, for compile and prepare containers alike.
  Attached stdout and stderr still reach `docker run` with it (only `docker logs` stops working).
- Nothing else changes: the timeout and cancellation paths remove the container by name (`docker rm --force`),
  which doesn't use its log.

## How to check it

- On a Mac with Colima, the Linux runner prepared and an EE-GCC installed: `DECOMP_LINUX_VM_TESTS=1 uv run pytest -q
  tests/test_linuxvm.py` (`test_real_vm_timeout_and_cancellation_remove_jobs` and the real compile tests run).
- While a deep permuter search runs, `colima ssh -p decompdecomp -- sudo ls /var/lib/docker/containers` shows the
  containers; with the fix, none has a `-json.log` file.

## Tests

- In `tests/test_linuxvm.py`: `_container("decomp-compile-x")` has `--log-driver none` (with `linuxvm.executable`
  monkeypatched, as the `vm` fixture does).
- The real-VM tests above, on a Mac, to show compiles still get their objects back.
