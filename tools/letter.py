"""Letter a balloon in English: erase the Japanese inside the outline, fit the text to the balloon's real shape.
The game shows 640x240 pixels on a 4:3 screen (a pixel is twice as tall as wide), so text is laid out in a space
with doubled height and squeezed at the end. Colours: only the balloon's own 16 (index 6 = paper)."""
import functools, os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "comicneue_ComicNeue-Bold.ttf")
S = 4                                   # supersampling
PAPER = 6
# palette index by darkness (0 = paper colour ... 1 = ink); opaque ink shades and the balloon's own edge shades
RAMP = [(28, 6), (26, 10), (21, 8), (18, 7), (16, 13), (13, 11), (10, 12), (7, 3), (6, 14), (4, 2), (2, 1)]

def _flood(mask, seeds):
    """pixels of mask connected (4 ways) to the seeds: sweeps with running fills, numpy only"""
    m = Image.fromarray(np.where(mask, 255, 0).astype("u1")).copy()
    for y, x in seeds:
        if m.getpixel((int(x), int(y))) == 255: ImageDraw.floodfill(m, (int(x), int(y)), 128)
    return np.asarray(m) == 128

def fill_holes(mask):
    p = np.pad(mask, 1)
    return ~_flood(~p, [(0, 0)])[1:-1, 1:-1]

def erode(mask, rx, ry):
    p = np.pad(mask, 32); m = p.copy()
    for d in range(1, rx + 1): m &= np.roll(p, d, 1) & np.roll(p, -d, 1)
    q = m.copy()
    for d in range(1, ry + 1): m &= np.roll(q, d, 0) & np.roll(q, -d, 0)
    return m[32:-32, 32:-32]

def dilate(mask, rx, ry): return ~erode(~np.pad(mask, 32), rx, ry)[32:-32, 32:-32]

def clean(img):
    """-> (balloon without lettering, inside mask)"""
    solid = fill_holes(erode(dilate(img != 15, 1, 1), 1, 1) | (img != 15))   # closes the 1-pixel seams between pieces
    core = dilate(erode(solid, 14, 7), 14, 7) & solid       # the body: spikes and tail fall away
    deep = erode(core, 7, 4)                                # surely inside the outline
    ys, xs = np.nonzero((img == PAPER) & deep)
    k = np.linspace(0, len(ys) - 1, 40).astype(int)
    paper = _flood((img == PAPER) | deep, zip(ys[k], xs[k]))
    inside = fill_holes(paper)                              # letters are holes in the paper
    out = img.copy(); out[inside | erode(core, 6, 3)] = PAPER    # also letters that touch the outline
    inside |= erode(core, 6, 3)
    ins = erode(inside & core, 1, 1)
    return out, ins

@functools.lru_cache(None)
def font(size, path): return ImageFont.truetype(path, size)

def spans(ins):
    """per raw row: left and right limit of the inside"""
    h, w = ins.shape; r = []
    for y in range(h):
        x = np.flatnonzero(ins[y])
        r.append((x[0], x[-1] + 1) if len(x) else (w // 2, w // 2))
    return np.array(r)

def wrap(words, f, widths):
    """break the words into exactly len(widths) lines that fit, as evenly as the balloon's shape asks; None if impossible"""
    n, m = len(widths), len(words); sp = f.getlength(" "); W = [f.getlength(w) for w in words]
    pre = [0]
    for w in W: pre.append(pre[-1] + w)
    full = pre[-1] + sp * (m - n); share = full / sum(widths)
    INF = 1e18; cost = [[INF] * (m + 1) for _ in range(n + 1)]; back = [[0] * (m + 1) for _ in range(n + 1)]; cost[0][0] = 0
    for k in range(n):
        for i in range(m):
            if cost[k][i] >= INF: continue
            for j in range(i + 1, m + 1):
                l = pre[j] - pre[i] + sp * (j - i - 1)
                if l > widths[k]: break
                c = cost[k][i] + (l - widths[k] * share) ** 2
                if j < m and words[j - 1][-1] in ".!?,": c -= 150            # nicer to break after punctuation
                if c < cost[k + 1][j]: cost[k + 1][j] = c; back[k + 1][j] = i
    if cost[n][m] >= INF: return None
    L = []; j = m
    for k in range(n, 0, -1): i = back[k][j]; L.append(" ".join(words[i:j])); j = i
    return L[::-1]

def fit(text, ins, path, hi, lo, margin=5, vis=None):
    sp = spans(ins).copy()
    if vis: sp[:, 0] = np.maximum(sp[:, 0], vis[0]); sp[:, 1] = np.minimum(sp[:, 1], vis[1])   # part on the screen
    rows = np.flatnonzero(sp[:, 1] > sp[:, 0]); y0, y1 = rows[0] * 2, rows[-1] * 2 + 2
    cy, cx = (y0 + y1) / 2, np.median((sp[rows, 0] + sp[rows, 1]) / 2)
    words = re.sub(r'\.{4,}', '...', text).split()
    for size in range(hi, lo - 1, -1):
        f = font(size, path); cap = f.getbbox("H"); ch = cap[3] - cap[1]; pitch = max(ch + 4, round(size * 0.96)); best = None
        pitch += pitch % 2
        for n in range(1, min(12, len(words) + 1)):
            H = pitch * (n - 1) + ch
            if H > y1 - y0 - 6: break
            top = cy - H / 2; ws = []; ls = []
            for k in range(n):
                a = int((top + k * pitch) // 2); b = int((top + k * pitch + ch) // 2)
                a, b = max(a, 0), min(b, len(sp) - 1)
                half = min(cx - sp[a:b + 1, 0].max(), sp[a:b + 1, 1].min() - cx) - margin
                ws.append(2 * half)
            if min(ws) < 8: continue
            L = wrap(words, f, ws)
            if not L: continue
            best = (size, L, top, pitch, cx, cap[1]); break
        if best: return best
    return None

def letter(img, text, path=FONT, hi=24, lo=13, vis=None):
    """-> new index image, font size (None if it can't fit)"""
    out, ins = clean(img); h, w = img.shape
    r = fit(text, ins, path, hi, lo, vis=vis)
    if not r: return out, None
    size, L, top, pitch, cx, capy = r
    big = Image.new("L", (w * S, h * 2 * S), 0); dr = ImageDraw.Draw(big); f = font(size * S, path)
    cy = f.getbbox("H")[1]
    for k, l in enumerate(L):
        y = round((top + k * pitch) / 2) * 2                # every line starts on a whole raw row
        dr.text((round(cx * S - f.getlength(l) / 2), y * S - cy), l, fill=255, font=f)
    a = np.asarray(big, float).reshape(h, 2 * S, w, S).mean((1, 3)) / 255
    a = np.clip(a * 1.25, 0, 1)
    lum = 28 - 26 * a; idx = np.array([i for _, i in RAMP]); lv = np.array([l for l, _ in RAMP])
    q = idx[np.abs(lum[..., None] - lv).argmin(-1)].astype("u1")
    m = (a > 0.04) & (out != 15); out[m] = q[m]
    return out, size
