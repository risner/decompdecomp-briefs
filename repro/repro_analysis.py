"""Repros for the PC analysis findings (run from the repo root with its venv)."""
import struct, sys, tempfile, json
from pathlib import Path
sys.path.insert(0, "tests"); sys.path.insert(0, "src")
from decompnet.consoles.pc import scratch
TEXT = 0x401000

def tiny_exe(code: bytes) -> bytes:
    pe_at, opt_bytes, raw_at = 0x40, 0xE0, 0x200
    head = bytearray(raw_at); head[:2] = b"MZ"
    struct.pack_into("<I", head, 0x3C, pe_at); head[pe_at:pe_at + 4] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", head, pe_at + 4, 0x14C, 1, 0, 0, 0, opt_bytes, 0x102)
    opt = pe_at + 24
    struct.pack_into("<H", head, opt, 0x10B)
    struct.pack_into("<I", head, opt + 16, TEXT - 0x400000)
    struct.pack_into("<I", head, opt + 28, 0x400000)
    struct.pack_into("<I", head, opt + 56, 0x2000)
    struct.pack_into("<8sIIIIIIHHI", head, opt + opt_bytes, b".text", len(code), TEXT - 0x400000, len(code), raw_at,
                     0, 0, 0, 0, 0x60000020)
    return bytes(head) + code

def row(s, e, thunk=False):
    r = {"entry": s, "end": e, "name": f"FUN_{s:08x}", "source": "DEFAULT", "purge": 0, "convention": "__cdecl"}
    return {**r, "thunk": True} if thunk else r

pad = lambda c: c + b"\xcc" * (-len(c) % 16)
jmp = lambda at, to: b"\xe9" + struct.pack("<i", to - (at + 5))
call = lambda at, to: b"\xe8" + struct.pack("<i", to - (at + 5))

print("== 1. incrementally linked program: a call through the thunk table")
# 0x401000: ILT (2 thunks) ; 0x401020: f() { return 0; } ; 0x401030: g() { f(); return 0; } calling via the ILT
code = (jmp(0x401000, 0x401020) + jmp(0x401005, 0x401030)).ljust(0x20, b"\xcc")
code += pad(bytes.fromhex("33c0c3"))
code += pad(call(0x401030, 0x401000) + bytes.fromhex("33c0c3"))
pe = scratch.read_pe(tiny_exe(code))
fns = scratch.analyse(pe, [row(0x401000, 0x401005, True), row(0x401005, 0x40100A, True),
                           row(0x401020, 0x401023), row(0x401030, 0x401038)])
for f in fns:
    print(f"  {f.name} at {f.addr:#x}: relocs {f.relocs}")

print("== 2. a struct field / array element of a global: its own D_ symbol, addend 0")
# mov eax, [0x00403004]  (D_00403000 + 4) ; ret
code = pad(bytes.fromhex("a104304000c3"))
exe = bytearray(tiny_exe(code))
struct.pack_into("<I", exe, 0x40 + 24 + 56, 0x4000)
pe = scratch.read_pe(bytes(exe))
f = scratch.analyse(pe, [row(0x401000, 0x401006)])[0]
print(f"  relocs {f.relocs}")

print("== 6. a number that falls in the image's address range is taken for an address")
# cmp eax, 0x00402000 (a size, a flag: 4,202,496) ; ret
code = pad(bytes.fromhex("3d00204000c3"))
exe = bytearray(tiny_exe(code))
struct.pack_into("<I", exe, 0x40 + 24 + 56, 0x4000)
pe = scratch.read_pe(bytes(exe))
f = scratch.analyse(pe, [row(0x401000, 0x401006)])[0]
print(f"  relocs {f.relocs}  (base relocations directory read by analyse: {'BASE_RELOCATIONS' in open(scratch.__file__).read().split('def analyse')[1].split('def _thunk_table_end')[0]})")
