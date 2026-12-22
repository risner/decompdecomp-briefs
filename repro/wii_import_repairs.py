"""Brief 02: runs a Wii import with two repairs patched in: a module dtk cannot load is left out, and .sbss2 gets its name.

From a clone, with DECOMPNET_TOOLCHAINS set to a folder with no space in its path:
    PYTHONPATH=. .venv/bin/python ~/tmp/decomp-PC/fix-briefs/repro/wii_import_repairs.py GAME OUT_FOLDER
"""
import re,sys
sys.path.insert(0,'.')
from decompnet.consoles.gc_wii import scratch
real=scratch._drop_module
def drop(root,gid,tail):
    m=re.search(r"Failed: While loading object '(\w+)\.rel'",tail)
    if m:
        why=(re.findall(r'^\s+\d: (.*)$',tail,re.M) or ['?'])[-2:]
        print('DROP',m[1],why,flush=True); tail=tail.replace(m[0],f"Failed: While loading module {m[1]}")
    return real(root,gid,tail)
scratch._drop_module=drop
ru=scratch._unique_sections
def uniq(root,gid):
    out=ru(root,gid); p=root/'config'/gid/'splits.txt'
    if p.exists():
        t=p.read_text(); h,sep,rest=t.partition('\n\n'); 
        if re.search(r'^\t\.sbss\d+\b',h,re.M) and '.sbss2' not in h.replace('.sbss2 ','.sbss2 ',0).split():
            h=re.sub(r'^\t\.sbss(?=\s)','\t.sbss2',h,flags=re.M); h=re.sub(r'^\t\.sbss(?:1\d|\d{2})\b','\t.sbss',h,flags=re.M)
            p.write_text(h+sep+rest); print('SBSS2 names',[l.split()[0] for l in h.splitlines()[1:]],flush=True)
    return out
scratch._unique_sections=uniq

from pathlib import Path

from decompnet.app.engine import RomNetwork

game, home = Path(sys.argv[1]), Path(sys.argv[2])
home.mkdir(parents=True, exist_ok=True)
net = RomNetwork(home / 'app.db', home)
print(net.import_rom(game, confirmed=True, log=lambda *a: print(*a, flush=True)))
