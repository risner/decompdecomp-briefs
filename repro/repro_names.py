"""names.py renames every symbol whose name holds func_<address>: a function's EH data and local statics too."""
import importlib.util, struct, sys
spec = importlib.util.spec_from_file_location("names", "src/decompnet/consoles/pc/project_template/tools/names.py")
names = importlib.util.module_from_spec(spec); spec.loader.exec_module(names)

syms = [  # what MSVC writes for `void func_00401000() { static int s; ... }` built with /GX and a local object
    ("?func_00401000@@YAXXZ", 1, 0x20, 2),
    ("__ehhandler$?func_00401000@@YAXXZ", 2, 0x20, 3),
    ("__unwindfunclet$?func_00401000@@YAXXZ$0", 2, 0x20, 3),
    ("__ehfuncinfo$?func_00401000@@YAXXZ", 3, 0, 3),
    ("?s@?1??func_00401000@@YAXXZ@4HA", 4, 0, 3),
]
strings, table = bytearray(4), bytearray()
for name, sec, typ, cls in syms:
    table += struct.pack("<IIIhHBB", 0, len(strings), 0, sec, typ, cls, 0)
    strings += name.encode() + b"\0"
struct.pack_into("<I", strings, 0, len(strings))
obj = struct.pack("<HHIIIHH", 0x14C, 0, 0, 20, len(syms), 0, 0) + bytes(table) + bytes(strings)
info = {"units": {"u": [{"name": "_func_00401000", "addr": 0x401000, "relocs": []}]}}
out = names.rename(obj, names.wanted(info), names.real_names(info))
st = 20 + 18 * len(syms)
for k, (before, *_ ) in enumerate(syms):
    off = struct.unpack_from("<I", out, 20 + 18 * k + 4)[0]
    after = out[st + off:out.index(b"\0", st + off)].decode()
    print(f"  {before:45} -> {after}")
