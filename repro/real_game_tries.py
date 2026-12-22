"""Brief 87 on a real program, without the app's window: what a try writes in A (the project) and B (the working copy).

    cd <a decompdecomp clone on brief 87's branch, after `uv sync`>
    uv run python <this file> <the program .exe> <an empty or new folder to work in>

Imports the program, then: a try that doesn't compile, one that's kept, a permuter search, and a restart (a second
process). The C is for the function at 0x402A2C of the program the brief's tests used. About a minute. Needs Visual C++
6.0-7.1, objdiff, Ghidra and Java, as the PC tests do.
"""
import os
import subprocess
import sys
from pathlib import Path

NAME = "_func_00402A2C"
CODE = """int func_00402A2C(int a, int b, int c, int *d)
{
    if (((int *)a)[1] & 6) {
        *d = b;
        return 3;
    }
    return 0;
}"""
failed = []


def check(what, ok, more=""):
    print(f"{'PASS' if ok else 'FAIL'}  {what}{'  ' + str(more) if more != '' else ''}", flush=True)
    if not ok:
        failed.append(what)


def files(root):
    return {p.relative_to(root).as_posix(): p.stat().st_mtime_ns for p in root.rglob("*")
            if p.is_file() and not {".git", ".decomp-wtf", "__pycache__"} & set(p.parts)}


def main(exe, work, again):
    home, b = work / "home", work / "B"
    for folder in (home, b):
        folder.mkdir(parents=True, exist_ok=True)
    os.environ["DECOMP_COMPILE_DIR"] = str(b)  # as Settings -> Compile folder
    from decompnet.app import deep_permuter
    from decompnet.app.engine import RomNetwork

    net = RomNetwork(home / "app.db", home)
    if again:
        slug = net.store.one("SELECT slug FROM projects")["slug"]
        before = files(Path(net.project_row(slug)["root"]))
        score = net._function(NAME, slug)["best_score"]
        d = net.forks.function_diff(slug, NAME)
        check("after a restart: the best score is still there", score == int(again), score)
        check("after a restart: the kept C is compared", d.get("percent") is not None, d.get("percent"))
        after = files(Path(net.project_row(slug)["root"]))
        wrote = sorted(f for f in before.keys() | after.keys() if before.get(f) != after.get(f))
        check("after a restart: in A only what the kept C builds", all(f.startswith(("build/", ".ninja")) for f in wrote),
              [Path(f).name for f in wrote] or "nothing")
        return
    if net.store.one("SELECT slug FROM projects"):
        sys.exit(f"{home} has a project already: give a new folder")
    print("importing (Ghidra: 10 to 60 seconds)", flush=True)
    slug = net.import_rom(exe, confirmed=True, log=lambda *_: None)
    a = Path(net.project_row(slug)["root"])
    unit = net.forks.get(slug)[1].unit(net._function(NAME, slug)["unit"])
    agent = net.local_agent("you")[0]
    at = net.forks.work(slug)[1]
    check("B is in the compile folder", b.resolve() in at.root.parents, at.root)

    def step(what, run, in_a):
        was_a, was_b = files(a), files(b)
        said = run()
        now_a, now_b = files(a), files(b)
        wrote_a = {f for f in was_a.keys() | now_a.keys() if was_a.get(f) != now_a.get(f)}
        wrote_b = sorted({Path(f).name for f in now_b if was_b.get(f) != now_b[f]})
        check(f"{what}: A", wrote_a == in_a, sorted(wrote_a) or "nothing")
        check(f"{what}: B", bool(wrote_b), wrote_b)
        return said

    said = step("a try that doesn't compile", lambda: net.attempt(agent, NAME, CODE.replace("return 0;", "return 0"), slug), set())
    check("  it didn't compile", "BUILD ERROR" in said["text"])
    said = step("a kept try", lambda: net.attempt(agent, NAME, CODE, slug), {unit.source})
    check("  its match", said["score"] is not None, said["text"].splitlines()[0])
    with net.store.tx() as db:  # let go, as the app does when you open another function
        db.execute("DELETE FROM claims")

    class Log:
        def __call__(self, *_):
            pass

        def check_cancel(self):
            pass

        def __getattr__(self, _):
            return lambda *a, **k: None
    said = step("a search of 60 variants", lambda: deep_permuter.run(net, slug, NAME, 2, 60, Log()), set())
    check("  it tested variants", said["tested"] > 0, said)
    print("SCORE", net._function(NAME, slug)["best_score"], flush=True)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    exe, work, again = Path(sys.argv[1]), Path(sys.argv[2]).resolve(), sys.argv[3:]
    if again:
        main(exe, work, "" if again[0] == "first" else again[0])
        sys.exit(len(failed))
    ran = subprocess.run([sys.executable, __file__, str(exe), str(work), "first"], stdout=subprocess.PIPE, text=True)
    print(ran.stdout, end="")
    score = next((ln.split()[1] for ln in ran.stdout.splitlines() if ln.startswith("SCORE ")), None)
    if score is None:
        sys.exit("stopped before the end")
    left = [p.name for p in (work / "B").iterdir()]
    check("after quitting: B is empty", not left, left or "")
    second = subprocess.run([sys.executable, __file__, str(exe), str(work), score]).returncode
    bad = ran.returncode + len(failed) + second
    print("\nALL PASS" if not bad else f"\n{bad} FAILED")
    sys.exit(bool(bad))
