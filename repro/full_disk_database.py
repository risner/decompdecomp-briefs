"""Brief 03: what the app's database does when its disk is full, on a small disk of its own.
Give it an empty folder on a disk of a few MB: it fills that disk, then makes room again.

    hdiutil create -size 4m -fs HFS+ -volname brief03 -layout NONE /tmp/brief03.dmg
    mkdir /tmp/brief03
    hdiutil attach -nobrowse -mountpoint /tmp/brief03 /tmp/brief03.dmg
    .venv/bin/python -I ~/tmp/decomp-PC/fix-briefs/repro/full_disk_database.py /tmp/brief03
    hdiutil detach /tmp/brief03
"""
import os
import shutil
import sys
from pathlib import Path

from decompnet.store import Store

folder = Path(sys.argv[1])
if shutil.disk_usage(folder).total > 64 * 1024 * 1024:
    sys.exit(f"{folder} is on a disk of more than 64 MB: this fills the disk, so give it a small one")
store = Store(folder / "decomp.db")
with store.tx() as db:
    db.execute("CREATE TABLE IF NOT EXISTS big(x BLOB)")


def write(label, size):
    try:
        with store.tx() as db:
            db.execute("INSERT INTO big VALUES(zeroblob(?))", (size,))
        print(f"{label}: written")
    except Exception as e:
        print(f"{label}: {type(e).__name__}, {e} ({getattr(e, 'sqlite_errorname', None)})")


write("with room", 1000)
filler = folder / "filler"
fd = os.open(filler, os.O_CREAT | os.O_WRONLY)
try:
    while True:
        os.write(fd, b"x" * 4096)
except OSError as e:
    print(f"a file, on the full disk: {type(e).__name__}, errno {e.errno}, {e.strerror}")
os.close(fd)
write("on the full disk", 400_000)
write("again", 20_000)
filler.unlink()
write("with room again", 20_000)
