"""Speech balloons: a 256x256 4-bit sheet (LOAD_TEX_FK) + sprite list (LOAD_FK_ANM, 20-byte header, 44 bytes a sprite,
every sprite listed twice). A balloon wider than the sheet allows is cut into pieces.
  all_balloons() -> list of dict(id, uses, parts, img[h,w] of 4-bit indices, clut)
  python tools/balloons.py       inventory -> work/balloons.json, reading sheets captures/bal/*.png"""
import hashlib, json, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltp, pages, paths
import numpy as np
from PIL import Image, ImageDraw

def blob(n, i): return open(os.path.join(paths.ROOT, "work", "blobs", f"{n}_{i:04d}.bin"), "rb").read()

def sprites(b):
    cnt = struct.unpack_from("<I", b, 16)[0]; r = []
    for k in range(cnt):
        o = 20 + 44 * k
        dx, dy = struct.unpack_from("<hh", b, o); w, h, tp = struct.unpack_from("<HHH", b, o + 16)
        s = (dx, dy, w, h, tp, b[o + 22], b[o + 23])
        if s not in r: r.append(s)
    return r

def walk():
    """yield (chapter, page, panel, record, blob record, ANM record tuple, sheets {tpage x: (offset, TIM)}) per placement"""
    for n in range(1, 9):
        page = panel = 0; cur = None; sheets = {}
        for i, x in enumerate(ltp.records(n)):
            if x[0] == 0x1002: page += 1; panel = 0
            elif x[0] == 0x107a:
                panel += 1; sheets = {}
                if x[2]: cur = blob(n, i); ci = i
            elif x[0] == 0x1027:
                t = pages.tim(cur, x[3]); slot = 15 if x[8] == -1 else (x[8] & 0xffff) // 64   # last word: VRAM x,y (-1 = 960,256)
                y = t[3][1] & 255
                if t[3][3] < 256 and slot in sheets: sheets[slot].append((x[3], t, y))     # a partial sheet drawn over the first
                else: sheets[slot] = [(x[3], t, y)]
            elif x[0] == 0x1022: yield n, page, panel, i, ci, x, dict(sheets), cur

def canvas(L):
    c = np.full((256, 256), 15, "u1")
    for o, t, y in L: a = t[4]; c[y:y + a.shape[0], :a.shape[1]] = a[:256 - y]
    return c

def compose(parts, sheets):
    W = max(p[0] + p[2] for p in parts); H = max(p[1] + p[3] for p in parts)
    x0 = min(p[0] for p in parts); y0 = min(p[1] for p in parts)
    im = np.full((H - y0, W - x0), 15, "u1")
    for dx, dy, w, h, tp, u, v in parts:
        a = canvas(sheets[tp & 15])[v:v + h, u:u + w]
        t = im[dy - y0:dy - y0 + a.shape[0], dx - x0:dx - x0 + a.shape[1]]; t[a != 15] = a[a != 15]   # 15 = transparent
    return im

def all_balloons():
    out = {}; order = []
    for n, page, panel, i, ci, x, sheets, cur in walk():
        parts = sprites(cur[x[3]:x[3] + x[2]])
        im = compose(parts, sheets); h = hashlib.md5(im.tobytes() + repr(im.shape).encode()).hexdigest()
        if h not in out:
            out[h] = dict(id=f"{n}-{page:02d}.{panel}-{i}", img=im, clut=sheets[parts[0][4] & 15][0][1][2][:16], uses=[]); order.append(h)
        out[h]["uses"].append((n, page, panel, i, ci, parts, {k: [(o, y, t[3][3]) for o, t, y in v] for k, v in sheets.items()}, x[4:]))
    return [out[h] for h in order]

if __name__ == "__main__":
    B = all_balloons(); os.makedirs("captures/bal", exist_ok=True)
    json.dump([dict(k=k, id=b["id"], size=b["img"].shape[::-1], uses=b["uses"]) for k, b in enumerate(B)], open("work/balloons.json", "w"))
    print(len(B), "distinct balloons,", sum(len(b["uses"]) for b in B), "placements; largest", max(b["img"].shape[::-1] for b in B),
          "palettes", len({b["clut"].tobytes() for b in B}), "multi-part", sum(len(b["uses"][0][5]) > 1 for b in B))
    W, H = 400, 250
    for s in range(0, len(B), 20):
        im = Image.new("RGB", (4 * W, 5 * H), (90, 0, 90)); dr = ImageDraw.Draw(im)
        for k, b in enumerate(B[s:s + 20]):
            a = b["img"]; t = Image.fromarray(pages.rgb(b["clut"], a)); f = min(1.4, (W - 6) / t.width, (H - 18) / t.height / 1.45)
            t = t.resize((int(t.width * f), int(t.height * f * 1.45)), Image.LANCZOS)
            X, Y = k % 4 * W, k // 4 * H; im.paste(t, (X + 2, Y + 14)); dr.text((X + 3, Y + 1), f"#{s + k}  {b['id']}", fill=(255, 255, 0))
        im.save(f"captures/bal/{s // 20:02d}.png")
