"""Chapter command lists (VOL_2_n.LTP): 32-byte records <HH7I>: opcode, short arg, 7 words.
  python -X utf8 -I tools/ltp.py dump N [N...]     readable listing
  python -X utf8 -I tools/ltp.py names             opcode table found in DEGMAN.EXE
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

def read(name):
    return open(os.path.join(paths.DISCDIR, name), "rb").read()

def names():
    """DEGMAN.EXE holds a table of name pointers; find it and return {opcode: name}."""
    d = read("DEGMAN.EXE")
    base = struct.unpack_from("<I", d, 0x18)[0] - 0x800
    pos = {}
    i = d.find(b"TPC_")
    while i >= 0:
        e = d.index(b"\0", i)
        pos[base + i] = d[i:e].decode().strip()
        i = d.find(b"TPC_", e)
    out = []
    for o in range(0x800, len(d) - 8, 4):
        w = struct.unpack_from("<I", d, o)[0]
        if w in pos:
            out.append((o, struct.unpack_from("<i", d, o - 4)[0], struct.unpack_from("<i", d, o + 4)[0], pos[w]))
    return base, out

def records(n):
    t = read(f"VOL_2_{n}.LTP")
    return [struct.unpack_from("<HH7i", t, i) for i in range(0, len(t) - 31, 32)]

if __name__ == "__main__":
    if sys.argv[1] == "names":
        b, o = names()
        print(hex(b), len(o))
        for r in o:
            print(hex(r[0]), hex(r[1] & 0xffffffff), hex(r[2] & 0xffffffff), r[3])
    elif sys.argv[1] == "dump":
        op = {0x1000 + i: r[3][4:] for i, r in enumerate(names()[1])}
        for n in sys.argv[2:]:
            for i, r in enumerate(records(n)):
                print(f"{n}:{i:04d} {r[0]:04x} {op.get(r[0], '?'):14s} {r[1]:5d} | " + " ".join(f"{v:x}" for v in r[2:]))
