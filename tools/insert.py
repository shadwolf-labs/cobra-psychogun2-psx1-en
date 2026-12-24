"""English balloons into the chapter files.  python tools/insert.py N [N...]  -> work/new/VOL_2_n.LDT
Only the 1 KB slots of the changed panel blobs are rewritten, in place; the command lists (.LTP) stay as they are."""
import hashlib, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import balloons, letter, ltp, lz, paths
import numpy as np

def texts():
    r = {}
    for l in open(os.path.join(paths.ROOT, "script", "balloons.tsv"), encoding="utf8"):
        f = l.rstrip("\n").split("\t"); r[int(f[0])] = f[1]
    return r

def visible(b):
    """columns of the balloon that are on screen (a little in from the edge); LOAD_FK_ANM word 5 = x<<16 | y"""
    l, r = 0, 9999
    for u in b["uses"]:
        x = (u[7][1] >> 16) + min(p[0] for p in u[5]); l = max(l, 22 - x); r = min(r, 618 - x)
    return l, r

def put(blob, sheets, parts, old, new):
    """write the balloon picture back into its pieces on the 4-bit sheet(s)"""
    x0 = min(p[0] for p in parts); y0 = min(p[1] for p in parts)
    for dx, dy, w, h, tp, u, v in parts:
        L = sheets[tp & 15]
        for yy in range(h):
            row = v + yy
            if row > 255: break
            o, y = next((o, y) for o, y, hh in reversed(L) if y <= row < y + hh)   # the sheet visible at this row
            base = o + 0x40 + (row - y) * 128
            for xx in range(min(w, 256 - u)):
                a = old[dy - y0 + yy, dx - x0 + xx]; b = new[dy - y0 + yy, dx - x0 + xx]
                if a == b: continue
                p = base + (u + xx) // 2; c = blob[p]
                if (c >> 4 if (u + xx) & 1 else c & 15) == 15: continue            # transparent in this piece
                blob[p] = (c & 15 | int(b) << 4) if (u + xx) & 1 else (c & 0xF0 | int(b))

def blank(blob, L):
    """clear what the panel loads but never shows (balloons of the panel before/after on a shared sheet): saves room"""
    used = {}
    for parts, sheets, _, _ in L:
        for slot, sh in sheets.items(): used.setdefault(slot, (sh, np.zeros((256, 256), bool)))
        for dx, dy, w, h, tp, u, v in parts: used[tp & 15][1][v:v + h, u:u + w] = True
    for sh, m in used.values():
        for row in range(256):
            L2 = [(o, y) for o, y, hh in sh if y <= row < y + hh]
            for o, y in L2:
                base = o + 0x40 + (row - y) * 128
                hidden = (o, y) != L2[-1]
                for b in range(128):
                    a, c = m[row, 2 * b], m[row, 2 * b + 1]
                    if hidden or not (a or c): blob[base + b] = 0xFF

# Balloons drawn by animations instead of balloon records (LOAD_TEX 0x1019 + LOAD_ANM 0x101a), found by looking at every such
# sheet (work/fx.py -> captures/fx.png): {(chapter, record of the 0x101a): (Japanese, English)}
PLACES = {(5, 545): ("ヤツラヲオエ……", "AFTER|THEM..."), (6, 2237): ("コブラ——", "COBRAAA!")}
PLACES_JA = {k: v[0] for k, v in PLACES.items()}

def place(n, R, i, text, blob):
    """5-05: Cobra taps a message on Lady's hand, one letter (12 of them, like the Japanese) at a time over an empty box.
    6-21: a balloon that shrinks away. Sheets are 256x256, 4 bits, colours as the balloons."""
    from PIL import Image, ImageDraw
    o, tex = R[i][3], R[i - 1][3]; assert R[i][0] == 0x101a and R[i - 1][0] == 0x1019 and struct.unpack_from("<I", blob, o)[0] == 801
    raw = np.frombuffer(bytes(blob[tex + 0x40:tex + 0x40 + 32768]), "u1").reshape(256, 128); px = np.stack([raw & 15, raw >> 4], -1).reshape(256, 256).copy()
    if n == 6:
        new, size = letter.letter(px[120:208, 64:192], text); assert size; px[120:208, 64:192] = new; px[:112] = 15       # the upper balloon is never shown
    else:
        S = letter.S; size = 28; f = letter.font(size * S, letter.FONT); cap = f.getbbox("H")[1]; tiles = []; px[112:] = 15; U = 0; V = 120
        idx = np.array([k for _, k in letter.RAMP]); lv = np.array([l for l, _ in letter.RAMP])
        for row, line in enumerate(text.split("|")):
            x = 70 - f.getlength(line) / S / 2
            for c in line:
                w = 32; im = Image.new("L", (w * S, 32 * S)); frac = x - int(x); ImageDraw.Draw(im).text(((4 + frac) * S, 4 * S - cap), c, font=f, fill=255)
                m = np.clip(np.asarray(im, float).reshape(16, 2 * S, w, S).mean((1, 3)) / 255 * 1.25, 0, 1)
                q = idx[np.abs((28 - 26 * m)[..., None] - lv).argmin(-1)]; t = np.where(m > .04, q, 15).astype("u1")
                if U + w > 256: U = 0; V += 16
                px[V:V + 16, U:U + w] = t; tiles.append((int(x) - 4, 270 + row * 15, w, 16, U, V)); U += w; x += f.getlength(c) / S
        cnt, steps = struct.unpack_from("<HH", blob, o + 4); q = o + 8 + 8 * steps; assert len(tiles) == 12 and cnt == 16
        for k in range(cnt):
            m = struct.unpack_from("<I", blob, q)[0]; q += 4
            for j in range(m):
                if j and k < 13:
                    x, y, w, h, u, v = tiles[j - 1]; struct.pack_into("<hh", blob, q, x, y); struct.pack_into("<HH", blob, q + 16, w, h)
                    blob[q + 22], blob[q + 23] = u, v; struct.pack_into("<HH", blob, q + 32, w // 2, h // 2)
                q += 44
    blob[tex + 0x40:tex + 0x40 + 32768] = (px[:, ::2] | px[:, 1::2] << 4).astype("u1").tobytes()

def pack(d, off, blob):
    """repacked blob, remembered in work/cache (packing is slow)"""
    fn = os.path.join(paths.ROOT, "work", "cache", hashlib.md5(blob).hexdigest() + f"_{struct.unpack_from('<I', d, off)[0]}_near.lz")
    if os.path.exists(fn): return open(fn, "rb").read()
    try: z = lz.repack_near(d, off, blob)
    except ValueError:
        print("whole panel packed again", hex(off), flush=True)
        try: z = lz.repack(d, off, blob)
        except ValueError: z = lz.repack(d, off, blob, best=True)
    os.makedirs(os.path.dirname(fn), exist_ok=True); open(fn, "wb").write(z)
    return z

def chapter(n):
    T = texts(); B = balloons.all_balloons(); d = bytearray(ltp.read(f"VOL_2_{n}.LDT")); R = ltp.records(n)
    todo = {}; rep = []
    for k, b in enumerate(B):
        mine = [u for u in b["uses"] if u[0] == n]
        if not mine: continue
        t = T.get(k, "")
        new, size = letter.letter(b["img"], t.upper(), vis=visible(b))
        if size is None: rep.append(f"#{k} DOES NOT FIT: {t}"); continue
        if size < 15: rep.append(f"#{k} small ({size}): {t}")
        for u in mine: todo.setdefault(u[4], []).append((u[5], u[6], b["img"], new))
    worst = 0; P = {}
    for (c, i), (_, lines) in PLACES.items():
        if c == n:
            ci = max(k for k in range(i) if R[k][0] == 0x107a and R[k][2]); P[ci] = (i, lines); todo.setdefault(ci, [])
    for ci, L in sorted(todo.items()):
        orig = balloons.blob(n, ci); blob = bytearray(orig); off = R[ci][3]
        for parts, sheets, old, new in L: put(blob, sheets, parts, old, new)
        blank(blob, L)
        if ci in P: place(n, R, *P[ci], blob)
        try: z = pack(d, off, bytes(blob))
        except ValueError as e: rep.append(f"panel {n}_{ci}: {e}"); continue
        assert lz.unpack_blocks(z, 0) == bytes(blob), (n, ci)
        # every slot must also unpack by itself the way the game does it (a slot starts with a new group)
        worst = max(worst, max(sum(t[2] for t in s) for s in lz.tokens(z, 0)))
        assert len(z) <= R[ci][2]; d[off:off + len(z)] = z
    os.makedirs("work/new", exist_ok=True); open(f"work/new/VOL_2_{n}.LDT", "wb").write(d)
    return n, len(todo), worst, rep

if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    ns = [int(a) for a in sys.argv[1:]] or range(1, 9)
    with ProcessPoolExecutor(8) as e:
        for n, c, w, rep in e.map(chapter, ns):
            print(f"chapter {n}: {c} panels rewritten, biggest slot {w}"); [print("  ", r) for r in rep]
