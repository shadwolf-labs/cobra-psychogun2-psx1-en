"""Menu pictures in English.  python tools/menus.py [--test]  -> work/new/TIM.LPK, CHARGRP.NPK; previews captures/menus/
TIM.LPK (12 pictures, table of offset/size, plain LZSS): 0 title (credit line), 6 balloon, 7 name list, 10 OPTION.
CHARGRP.NPK: 16 encyclopedia pages. Text: script/menus.json. --test: name list filled solid, to measure its rectangles."""
import json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import letter, lz, pages, paths
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ProcessPoolExecutor
DISC = os.path.join(paths.ROOT, "work", "disc"); OUT = os.path.join(paths.ROOT, "work", "new")
SANS = "C:/Windows/Fonts/arialbd.ttf"; COMIC = os.path.join(paths.ROOT, "tools", "fonts", "comicneue_ComicNeue-Bold.ttf")
NAME_SPRITES = [0x146c, 0x166c, 0x162c, 0x17ec, 0x182c, 0x15ac, 0x14ec, 0x15ec, 0x14ac, 0x172c, 0x156c, 0x16ac, 0x16ec, 0x142c, 0x152c, 0x186c]
ASPECT = 1.6                                    # 512 dots across the screen: a dot is 1.6 times taller than wide

def plain(new):
    """one LZSS stream, smallest"""
    t = lz.best_parse(new); out = bytearray()
    for i in range(0, len(t), 8):
        f = 0; b = bytearray(1)
        for k, (p, s, n) in enumerate(t[i:i + 8]):
            if s is None: f |= 1 << k; b.append(new[p])
            else: r = (0xFEE + s) & 4095; b += bytes((r & 255, (r >> 8) << 4 | n - 3))
        b[0] = f; out += b
    return bytes(out)

def text_mask(lines, w, h, size, pitch, font=SANS, center=False, stretch=ASPECT):
    """0..1 coverage of the text, w x h screen dots"""
    S = 4; im = Image.new("L", (round(w / stretch * S), h * S)); d = ImageDraw.Draw(im); f = ImageFont.truetype(font, size * S)
    for i, l in enumerate(lines):
        x = (im.width - f.getlength(l)) / 2 if center else 0
        d.text((x, i * pitch * S), l, font=f, fill=255)
    return np.asarray(im.resize((w, h), Image.BOX), float) / 255

def wrap(text, w, size, font=SANS, stretch=ASPECT):
    f = ImageFont.truetype(font, size * 4); L = []; cur = ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if f.getlength(t) <= w / stretch * 4: cur = t
        else: L.append(cur); cur = word
    return L + [cur]

def grow(m, n):
    for _ in range(n):
        k = m.copy(); k[1:] |= m[:-1]; k[:-1] |= m[1:]; k[:, 1:] |= m[:, :-1]; k[:, :-1] |= m[:, 1:]; m = k
    return m

def inpaint(im, m):
    """fill the masked dots smoothly from their surroundings"""
    a = im.astype(float); known = ~m; left = m.copy()
    while left.any():
        s = np.zeros_like(a); c = np.zeros(m.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            k = np.roll(known, (dy, dx), (0, 1)); s += np.roll(a, (dy, dx), (0, 1)) * k[..., None]; c += k
        n = left & (c > 0)
        if not n.any(): break
        a[n] = s[n] / c[n][:, None]; known |= n; left &= ~n
    for _ in range(20):
        s = sum(np.roll(a, q, (0, 1)) for q in ((0, 1), (0, -1), (1, 0), (-1, 0))) / 4; a[m] = s[m]
    return a

def nearest(cl, im, old, changed):
    """picture -> palette numbers, only where changed; colours the picture already uses"""
    use = np.unique(old); pal = pages.rgb(cl, use[None])[0].astype(int); out = old.copy()
    px = im[changed]; d = ((px[:, None, :] - pal[None]) ** 2).sum(-1); out[changed] = use[d.argmin(1)]
    return out

def store(o, a):
    """indices back into the TIM bytes"""
    fl, cr, cl, r, old = pages.tim(o); n = r[2] * 2 * r[3]
    b = a.astype("u1") if fl & 3 else (a[:, 0::2] | a[:, 1::2] << 4).astype("u1")
    return o[:len(o) - n] + b.tobytes() if len(o) - n == 20 + (struct.unpack_from("<I", o, 8)[0]) else splice(o, b.tobytes())

def splice(o, b):
    j = 8 + (struct.unpack_from("<I", o, 8)[0] if o[4] & 8 else 0) + 12
    return o[:j] + b + o[j + len(b):]

def ency(o, e):
    fl, cr, cl, r, a = pages.tim(o); im = pages.rgb(cl, a).astype(float); x, y, w, h = e["rect"]
    sub = im[y:y + h, x:x + w]; lo, hi = sub.min(-1), sub.max(-1)
    m = np.zeros(a.shape, bool); m[y:y + h, x:x + w] = (lo > 95) & (hi - lo < 40)
    for X, Y, W2, H2 in e.get("also", []): m[Y:Y + H2, X:X + W2] = True
    m = grow(m, 2)
    if e.get("black"): m[y:y + h, x:x + w] = True; im[m] = 0
    else:
        im = inpaint(im, m); g = grow(m, 2); g &= (im.max(-1) < 60) & (im.max(-1) - im.min(-1) < 14); im[g] = 0; m |= g   # no grey traces on black
    for size in range(14, 8, -1):
        L = wrap(e["title"], w, size) + [q for p in e["text"].split("\n") for q in wrap(p, w, size)]; pitch = round(size * 1.12)
        if len(L) * pitch <= h: break
    else: raise ValueError(e["title"])
    pitch = min(h // len(L), round(size * 1.35))            # spread over the height of the original text
    t = text_mask(L, w, h, size, pitch); full = np.zeros(a.shape); full[y:y + h, x:x + w] = t
    k = grow(full > .25, 1); im[k] *= .25                   # dark edge, so the letters stand out over the art
    im = im * (1 - full[..., None]) + 235 * full[..., None]
    return splice(o, nearest(cl, im, a, m | k | (full > 0)).tobytes()), size

def option(o, T):
    fl, cr, cl, r, a = pages.tim(o); im = pages.rgb(cl, a).astype(float); ch = np.zeros(a.shape, bool)
    for y, h, text in T:
        s = im[y:y + h, 80:350]; m = np.zeros(a.shape, bool)
        m[y:y + h, 80:350] = (s[..., 2] > 105) & (s[..., 2] > s[..., 0] + 5); m = grow(m, 4); ch |= m
        im = inpaint(im, m)
    for y, h, text in T:
        t = np.zeros(a.shape); t[y + 1:y + h, 88:348] = text_mask([text], 260, h - 1, 16, 16, stretch=1.45)
        sh = np.roll(t, (1, 2), (0, 1)); im *= 1 - .8 * sh[..., None]
        g = np.linspace(0, 1, h)[:, None]; col = np.zeros(im.shape); col[y:y + h] = (g[:, None] * np.array([90, 190, 235]) + (1 - g[:, None]) * np.array([225, 250, 255]))
        im = im * (1 - t[..., None]) + col * t[..., None]; ch |= (t > 0) | (sh > 0)
    return splice(o, nearest(cl, im, a, ch).tobytes())

def balloon(o, text):
    fl, cr, cl, r, a = pages.tim(o); im = pages.rgb(cl, a).astype(float); v, c = np.unique(a, return_counts=True)
    lum = im.sum(-1); paper = max(((n, q) for q, n in zip(v, c) if pages.rgb(cl, np.array([[q]])).sum() > 380))[1]
    H, W = a.shape; yy, xx = np.mgrid[:H, :W]; ys, xs = np.where(a == paper); cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    rx, ry = (xs.max() - xs.min()) / 2, (ys.max() - ys.min()) / 2
    e = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < .86; b = a.copy(); b[e] = paper; im = pages.rgb(cl, b).astype(float)
    L = text.split("|"); size, pitch = 10, 11; t = text_mask(L, int(rx * 2), len(L) * pitch, size, pitch, COMIC, True)
    full = np.zeros(a.shape); y0, x0 = int(cy - t.shape[0] / 2), int(cx - t.shape[1] / 2); full[y0:y0 + t.shape[0], x0:x0 + t.shape[1]] = t
    im = im * (1 - full[..., None]) + 16 * full[..., None]
    return splice(o, nearest(cl, im, b, full > 0).tobytes())

def title(o, text, y):
    fl, cr, cl, r, a = pages.tim(o); im = pages.rgb(cl, a).astype(float)
    t = text_mask([text], 400, 12, 9, 12, "C:/Windows/Fonts/timesbd.ttf", True); full = np.zeros(a.shape); full[y:y + 12, 207 - 200 + 40:207 + 200 + 40] = t
    im = im * (1 - full[..., None]) + 225 * full[..., None]
    return splice(o, nearest(cl, im, a, full > 0).tobytes())

def job(k): return plain(k)

def main():
    J = json.load(open(os.path.join(paths.ROOT, "script", "menus.json"), encoding="utf8")); prev = os.path.join(paths.ROOT, "captures", "menus")
    os.makedirs(prev, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    def show(n, o): fl, cr, cl, r, a = pages.tim(o); im = Image.fromarray(pages.rgb(cl.reshape(-1), a)); im.resize((im.width * 3 // 2, im.height * 3), Image.NEAREST).save(f"{prev}/{n}.png")
    d = open(f"{DISC}/TIM.LPK", "rb").read(); E = [struct.unpack_from("<II", d, 8 * k) for k in range(12)]; raw = [lz.unpack(d, o, o + s)[0] for o, s in E]; new = {}
    if "--test" in sys.argv:
        fl, cr, cl, r, a = pages.tim(raw[7]); new[7] = splice(raw[7], bytes(a.size // 2))
    else:
        new[0] = title(raw[0], *J["title"]); new[6] = balloon(raw[6], J["balloon"]); new[10] = option(raw[10], J["option"])
        # name list: every name gets its own row; the 16 sprites are in ANM.APK (x at p, width p+16, u p+22, v p+23, half width p+32)
        fl, cr, cl, r, a = pages.tim(raw[7]); b = np.full_like(a, 2); anm = bytearray(open(f"{DISC}/ANM.APK", "rb").read())   # 0 white, 1 shadow, 2 see-through
        for i, (text, p) in enumerate(zip(J["names"], NAME_SPRITES)):
            v = i * 16; u, w, x = (0, 200, 156) if i == 14 else (0, 184, 163)
            if i == 15: x = -48                                    # the Egg's sprite is placed differently (x 0, width 88): same centre
            st = min(1.5, (w - 4) / (ImageFont.truetype(SANS, 48).getlength(text) / 4))
            t = text_mask([text], w - 1, 15, 12, 15, SANS, True, st) > .45; c = b[v:v + 16, u:u + w]; c[1:, 1:][t] = 1; c[:-1, :-1][t] = 0
            assert struct.unpack_from("<H", anm, p + 18)[0] == 16
            struct.pack_into("<h", anm, p, x); struct.pack_into("<H", anm, p + 16, w); anm[p + 22:p + 24] = bytes((u, v)); struct.pack_into("<H", anm, p + 32, w // 2)
        new[7] = splice(raw[7], (b[:, 0::2] | b[:, 1::2] << 4).astype("u1").tobytes()); open(f"{OUT}/ANM.APK", "wb").write(anm)
    with ProcessPoolExecutor(8) as ex: z = dict(zip(new, ex.map(job, new.values())))
    out = bytearray(d[:96]); 
    for k, (o, s) in enumerate(E):
        b = z.get(k, d[o:o + s]); struct.pack_into("<II", out, 8 * k, len(out), len(b)); out += b
        if k in new: assert lz.unpack(bytes(out), len(out) - len(b), len(out))[0] == new[k]; show(f"lpk{k}", new[k]); print(f"TIM.LPK {k}: {s} -> {len(b)} bytes")
    print("TIM.LPK", len(d), "->", len(out)); assert len(out) <= (len(d) + 2047) // 2048 * 2048
    open(f"{OUT}/TIM.LPK", "wb").write(out[:len(d)].ljust(len(d), b"\0") if len(out) <= len(d) else out)
    if "--test" in sys.argv: return
    d = bytearray(open(f"{DISC}/CHARGRP.NPK", "rb").read()); p = k = 0; todo = []
    while p < len(d):
        n = struct.unpack_from("<I", d, p)[0]
        if str(k) in J["ency"]:
            u, size = ency(lz.unpack_blocks(d, p), J["ency"][str(k)]); show(f"cg{k}", u); todo.append((bytes(d[p:p + n * 1024]), u, p, k, size))
        p += (n * 1024 + 2047) // 2048 * 2048; k += 1
    with ProcessPoolExecutor(8) as ex:
        for (o, u, p, k, size), z in zip(todo, ex.map(pack, todo)):
            assert lz.unpack_blocks(z, 0) == u; d[p:p + len(z)] = z; print(f"CHARGRP {k}: {len(o) // 1024} -> {len(z) // 1024} slots, letters {size}")
    open(f"{OUT}/CHARGRP.NPK", "wb").write(d)

def pack(t):
    try: return lz.repack_near(t[0], 0, t[1])
    except ValueError: return lz.repack(t[0], 0, t[1], best=True)
if __name__ == "__main__": main()
