"""The two programs: memory-card messages (both) and the opening credit (DGMENU) in English -> work/new.
  python tools/programs.py
The messages are drawn on a grid of 8-dot cells (a Japanese letter = 2 cells = 2 bytes), so ours is centred with spaces in the
same number of cells. Lines 1 and 2 of one window: "Memory card" + "is not inserted"."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
MSG = {"メモリーカードが": "Memory card", "初期化されていません": "is not formatted", "初期化しますか": "Format it?", "終了しますか？": "Quit?",
       "いっぱいです": "is full", "接続されていません": "is not inserted", "異常です": "error", "データが使えません": "Unusable data",
       "セーブ終了しました": "Save complete", "データがありません": "No data found", "はい": "Yes", "いいえ": "No"}
COUNT = {"DEGMAN.EXE": 12, "DGMENU.EXE": 6}

# Its length stands in the table before the pictures (offset, size; as TIM.LPK).
# Still picture shown at power-on (after "GTV", before the opening movie): 512x240, 16 colours, one LZSS stream inside DGMENU.EXE.
CREDIT_TABLE = 0x40e58; LEVELS = 5; CREDIT_JA = "原作 寺沢武一"; CREDIT_EN = [("ORIGINAL STORY", 62, 18, 1.5), ("BUICHI TERASAWA", 115, 24, 1.5)]   # text, top, capital height, stretch
def credit(d):
    import lz, menus, pages, struct, numpy as np
    from PIL import Image, ImageDraw, ImageFont
    q, size = struct.unpack_from("<II", d, CREDIT_TABLE + 16); at = CREDIT_TABLE + q; o = lz.unpack(d, at, at + size)[0]; assert len(o) == 61504; fl, cr, cl, r, a = pages.tim(o); assert r == (512, 0, 128, 240)
    full = np.zeros(a.shape)
    for text, y, h, st in CREDIT_EN:
        f = ImageFont.truetype("C:/Windows/Fonts/ariblk.ttf", 200); b = f.getbbox(text); cap = f.getbbox("H"); im = Image.new("L", (b[2] - b[0], cap[3] - cap[1] + 12))
        ImageDraw.Draw(im).text((-b[0], 6 - cap[1]), text, font=f, fill=255); w = min(440, round(im.width * h / (cap[3] - cap[1]) * st))
        t = np.asarray(im.resize((w, h + 2), Image.LANCZOS), float) / 255; x = (512 - w) // 2; full[y:y + h + 2, x:x + w] = t
    pal = pages.rgb(cl.reshape(-1), np.arange(16)[None])[0].astype(int).sum(-1); used = np.unique(a); used = used[np.argsort(pal[used])][np.linspace(0, len(used) - 1, LEVELS).round().astype(int)]; bg = np.bincount(a.ravel()).argmax(); top = used[pal[used].argmax()]
    lum = pal[bg] + (pal[top] - pal[bg]) * full; out = used[np.abs(lum[..., None] - pal[used]).argmin(-1)]; out[full < .06] = bg
    n = menus.splice(o, (out[:, 0::2] | out[:, 1::2] << 4).astype("u1").tobytes()); z = menus.plain(n)
    assert lz.unpack(z)[0] == n and len(z) <= size, (len(z), size); print("opening credit:", size, "->", len(z), "bytes")
    e = bytearray(d); e[at:at + size] = z + bytes(size - len(z)); struct.pack_into("<I", e, CREDIT_TABLE + 20, len(z)); return bytes(e)

def messages(exe, name):
    d = bytearray(exe); n = 0
    for ja, en in MSG.items():
        s = ja.encode("cp932"); t = (" " * ((len(s) - len(en)) // 2) + en).encode("ascii")
        i = d.find(s + b"\0")
        if i < 0: continue
        assert len(t) <= len(s) and d.find(s + b"\0", i + 1) < 0, ja
        d[i:i + len(s)] = t.ljust(len(s), b"\0"); n += 1
    assert n == COUNT[name], (name, n)
    return bytes(d)

if __name__ == "__main__":
    for f in COUNT:
        e = messages(open(os.path.join(paths.ROOT, "work", "disc", f), "rb").read(), f)
        if f == "DGMENU.EXE": e = credit(e)
        open(os.path.join(paths.ROOT, "work", "new", f), "wb").write(e); print(f, "written")
