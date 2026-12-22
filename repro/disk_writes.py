"""What the app writes, by place: A (the project's folder), B (its working copy in the temp folder) and the database.
A development check, not a CI test. Written for briefs 87 and 88.

    cd <a decompdecomp clone with its .venv>
    .venv/bin/python -I ~/tmp/decomp-PC/fix-briefs/repro/disk_writes.py try [TRIES]
        A few tries on the PC demo (Visual C++ 6.0, Ghidra and objdiff installed): bytes written per try, by place.
        The files are counted by content: every file that changed counts whole, once per write seen after each try.
        So it's the least a try writes; the compiler's own temporary files aren't seen. About a minute.
    .venv/bin/python -I ~/tmp/decomp-PC/fix-briefs/repro/disk_writes.py history [decomp.db]
        What a real database says happened: tries that gained or didn't, by whom, how fast, and how rare splits are.
        Read-only. Default: ~/Decomp/.decomp/decomp.db.
"""
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def history(path):
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    rows = db.execute("SELECT t.function_id, t.score, length(t.source), t.created_at, COALESCE(a.name, '?') "
                      "FROM attempts t LEFT JOIN agents a ON a.id=t.agent_id ORDER BY t.id").fetchall()
    best, by = {}, {}
    for fn, score, size, at, who in rows:
        who = who if "ermut" in who or who in ("autopilot", "twins") else "agents"
        gained = score is not None and (fn not in best or score < best[fn])
        if gained:
            best[fn] = score
        b = by.setdefault(who, {"gained": 0, "not": 0, "bytes": 0, "wasted": 0, "hours": set()})
        b["gained" if gained else "not"] += 1
        b["bytes" if gained else "wasted"] += size or 0
        b["hours"].add(int(at // 3600))
    print(f"{'who':<16}{'gained':>8}{'did not':>9}{'C saved, KB':>13}{'of it for nothing':>19}{'rows per busy hour':>20}")
    for who, b in sorted(by.items()):
        n = b["gained"] + b["not"]
        print(f"{who:<16}{b['gained']:>8}{b['not']:>9}{(b['bytes'] + b['wasted']) / 1024:>13.0f}{b['wasted'] / 1024:>19.0f}"
              f"{n / len(b['hours']):>20.1f}")
    events = dict(db.execute("SELECT kind, COUNT(*) FROM events GROUP BY kind"))
    print(f"\nkept splits: {events.get('split', 0)}, beside {events.get('match', 0)} matches "
          f"(a split that failed leaves no event)")


def tries(n):
    sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "tests")]
    import test_pc as t
    from decompnet.app.engine import RomNetwork

    if not t.MAP.exists():
        subprocess.run([sys.executable, str(t.DEMO / "build.py")], check=True)
    work = Path(tempfile.mkdtemp(prefix="disk-writes-"))
    net = RomNetwork(work / "app.db", work)
    slug = net.import_rom(t.EXE, confirmed=True, log=lambda *_: None)
    proj, engine = net.project_row(slug), net.forks
    a, agent = Path(proj["root"]), net.local_agent("writes")[0]
    code = t._by_address()(t.csource.get(t.GAME.read_text(), "clamp_s32"))
    name = next(r["name"] for r in net.store.all("SELECT name FROM functions WHERE project_id=?", proj["id"])
                if t._addresses()["clamp_s32"] in r["name"])
    unit = net._function(name, slug)["unit"]
    began = time.time()
    b = engine.work(slug)[1].root if hasattr(engine, "work") else None
    wal = work / "app.db-wal"

    def seen(root):
        return {p: (p.stat().st_mtime_ns, p.stat().st_size) for p in root.rglob("*")
                if p.is_file() and not {"__pycache__", ".decomp-wtf"} & set(p.parts)} if root else {}

    if b and b != a:
        files = seen(b)
        print(f"B made in {time.time() - began:.1f} s: {len(files)} files, {sum(s for _, s in files.values()) / 1024:.0f} KB "
              "(with what its links point to)")

    def measure(label, count, run):
        net.store.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        wrote, last = {a: 0, b: 0}, {a: seen(a), b: seen(b)}
        for i in range(count):
            run(i)
            for root in {a, b} - {None}:
                now = seen(root)
                wrote[root] += sum(s for p, (m, s) in now.items() if last[root].get(p) != (m, s))
                last[root] = now
        print(f"{label:<44}{wrote[a] / count:>9.0f}{wrote[b] / count if b != a else 0:>9.0f}"
              f"{wal.stat().st_size / count:>11.0f}")

    def worse(i):  # another constant each time, always the same wrong branches
        return re.sub(r"\{", "{ if (lo == %d) return %d; if (hi == %d) return 1;" % (i + 7, i + 3, i + 9), code, count=1)

    print(f"\n{'bytes per try':<44}{'A':>9}{'B':>9}{'database':>11}")
    now = time.time()
    with net.store.tx() as db:  # held for the whole search, as the permuter's
        db.execute("INSERT INTO claims VALUES(?,?,?,?)", (net._function(name, slug)["id"], agent.id, now, now + 7200))
    with engine.trial_run(proj, unit):
        measure("permuter: gains nothing", n, lambda i: engine.attempt(agent, slug, name, worse(i), keep=False, quiet=0))
        measure("permuter: better, not a match", n,
                lambda i: engine.attempt(agent, slug, name, worse(i), keep=False, quiet=10**6))
    measure("agent: its first", 1, lambda i: engine.attempt(agent, slug, name, worse(900)))
    measure("agent: gains nothing", n, lambda i: engine.attempt(agent, slug, name, worse(1000 + i)))
    measure("agent: a match", 1, lambda i: engine.attempt(agent, slug, name, code))


if __name__ == "__main__":
    if sys.argv[1:2] == ["history"]:
        history(sys.argv[2] if len(sys.argv) > 2 else Path.home() / "Decomp/.decomp/decomp.db")
    elif sys.argv[1:2] == ["try"]:
        tries(int(sys.argv[2]) if len(sys.argv) > 2 else 20)
    else:
        sys.exit(__doc__)
