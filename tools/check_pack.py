"""Independent check of the repacked chapters: unpack like the game (slot by slot, a slot starts with a new flag byte, copies
reach back) and compare old and new packing.   python tools/check_pack.py DIR_A DIR_B   (DIR_A may be work/disc)"""
import struct, sys, os
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltp
def game(d, off):
    n = struct.unpack_from("<I", d, off)[0]; ring = bytearray(4096); r = 0xFEE; out = bytearray(); big = 0
    for k in range(n):
        p = off + 1024 * k; left, used, _ = struct.unpack_from("<IHH", d, p); assert left == n - k and used <= 1024
        e = p + used; p += 8; s0 = len(out)
        while p < e:
            f = d[p]; p += 1
            for b in range(8):
                if p >= e: break
                if f >> b & 1: t = d[p:p + 1]; p += 1; out += t; ring[r] = t[0]; r = (r + 1) & 4095
                else:
                    i = d[p] | (d[p + 1] & 0xF0) << 4
                    for x in range((d[p + 1] & 15) + 3): c = ring[(i + x) & 4095]; out.append(c); ring[r] = c; r = (r + 1) & 4095
                    p += 2
            assert p <= e
        big = max(big, len(out) - s0)
    return bytes(out), big
def one(a):
    n, A, B = a; x = open(f"{A}/VOL_2_{n}.LDT", "rb").read(); y = open(f"{B}/VOL_2_{n}.LDT", "rb").read(); seen = {}; same = 0; diff = []; big = 0
    for i, r in enumerate(ltp.records(n)):
        if r[0] != 0x107a or not r[2] or r[3] in seen: continue
        seen[r[3]] = 1; o = r[3]
        if x[o:o + r[2]] == y[o:o + r[2]]: same += 1; continue
        u, _ = game(x, o); v, b = game(y, o); big = max(big, b); assert len(u) == len(v)
        if u != v: diff.append(i)
    return n, len(seen), same, len(diff), diff[:6], big
if __name__ == "__main__":
    with ProcessPoolExecutor(8) as e:
        for r in e.map(one, [(n, *sys.argv[1:3]) for n in range(1, 9)]): print("chapter %d: %d panels, %d byte-equal, %d unpack differently %s, biggest slot %d" % r)
