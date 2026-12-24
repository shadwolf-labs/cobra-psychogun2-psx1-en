"""Decode pages: background picture + per-panel palettes (LOAD_ATTR: n x {x,y,w,h, 256 colours, 256-byte map}).
  python tools/pages.py       contact sheets of all pages -> captures/pages_N_K.png"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltp, lz, paths
import numpy as np
from PIL import Image

def tim(o, p=0):
    """-> flags, clut rect, clut, image rect, 8-bit index array"""
    fl = o[p + 4]; j = p + 8; cl = cr = None
    if fl & 8:
        n, x, y, w, h = struct.unpack_from("<IHHHH", o, j); cl = np.frombuffer(o, "<u2", w * h, j + 12); cr = (x, y, w, h); j += n
    n, x, y, w, h = struct.unpack_from("<IHHHH", o, j)
    a = np.frombuffer(o, "u1", w * 2 * h, j + 12).reshape(h, w * 2)
    if fl & 3 == 0: a = np.stack([a & 15, a >> 4], -1).reshape(h, w * 4)
    return fl, cr, cl, (x, y, w, h), a

def rgb(cl, a):
    r = cl[a].astype(int)
    return np.stack([(r & 31) << 3, (r >> 5 & 31) << 3, (r >> 10 & 31) << 3], -1).astype("u1")

def pages(n):
    """yield (record index, page number, attrs, picture array, rgb)"""
    d = ltp.read(f"VOL_2_{n}.LDT"); attr = b""; cnt = 0
    for i, x in enumerate(ltp.records(n)):
        if x[0] == 0x100f: attr = d[x[3]:x[3] + x[2]]
        elif x[0] == 0x1002:
            cnt += 1
            _, _, cl, _, a = tim(lz.unpack_file(d, x[3]))
            im = rgb(cl, a); at = []
            for k in range(len(attr) // 0x308):
                X, Y, W, H = struct.unpack_from("<4H", attr, k * 0x308)
                c = np.frombuffer(attr, "<u2", 256, k * 0x308 + 8)
                at.append((X, Y, W, H))
                im[Y:Y + H, X:X + W * 2] = rgb(c, a[Y:Y + H, X:X + W * 2])
            yield i, cnt, at, a, im

def sheet(n):
    P = list(pages(n)); W, H = 310, 232; r = []
    for s in range(0, len(P), 16):
        im = Image.new("RGB", (4 * W, 4 * H), (255, 0, 255))
        for k, p in enumerate(P[s:s + 16]):
            im.paste(Image.fromarray(p[4]).resize((W - 4, H - 4), 3), (k % 4 * W, k // 4 * H))
        fn = f"captures/pages_{n}_{s // 16}.png"; im.save(fn); r.append(fn)
    return r

if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(8) as e:
        for r in e.map(sheet, range(1, 9)): print(r)
