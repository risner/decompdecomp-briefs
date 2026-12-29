"""Brief 02: the app's own rename_symbol writes functions.json while two threads read it, as a sync and a draft do.
Counts the reads that found a project with no functions. Takes 10 seconds, and works in a temporary folder.

    .venv/bin/python -I ~/tmp/decomp-PC/fix-briefs/repro/functions_json_race.py
"""
import json
import tempfile
import threading
import time
import types
from pathlib import Path

from decompnet.consoles import pc

COUNT = 3000
with tempfile.TemporaryDirectory() as folder:
    config = Path(folder) / "config" / "game" / "functions.json"
    config.parent.mkdir(parents=True)
    addresses = [0x401000 + 16 * i for i in range(COUNT)]
    functions = [{"name": f"_func_{a:08X}", "addr": a, "size": 16, "relocs": [], "generated": "a stub"} for a in addresses]
    config.write_text(json.dumps({"units": {"u": functions}, "names": {}}, indent=1), encoding="utf-8")
    fp = types.SimpleNamespace(root=Path(folder), manifest={"version": "game"})
    until, reads, empty, renames = time.monotonic() + 10, {}, {}, 0

    def read(kind, get):
        reads[kind] = empty[kind] = 0
        while time.monotonic() < until:
            reads[kind] += 1
            empty[kind] += len(get()) != COUNT

    threads = [threading.Thread(target=read, args=("sync", lambda: pc.PC.generated_functions(fp, "game"))),
               threading.Thread(target=read, args=("draft", lambda: pc._entries(fp)))]
    for t in threads:
        t.start()
    while time.monotonic() < until:
        pc.PC.rename_symbol(fp, "game", f"_func_{addresses[renames % COUNT]:08X}", f"Name{renames}")
        renames += 1
        time.sleep(0.05)
    for t in threads:
        t.join()
    print(f"{renames} renames;", "; ".join(f"{kind}: {empty[kind]} of {reads[kind]} reads found no functions" for kind in reads))
