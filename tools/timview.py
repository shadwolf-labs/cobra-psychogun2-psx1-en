"""Render the TIM pictures inside DATA.DAT type-1 entries (contact sheets for surveys).
  python -X utf8 tools/timview.py OUTDIR
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datadat
from PIL import Image, ImageDraw


def rgb(v):
    return ((v & 31) << 3, (v >> 5 & 31) << 3, (v >> 10 & 31) << 3)


def tims(b):
    """yield (offset, Image) for every TIM found at 4-byte steps"""
    k = 0
    while k + 20 <= len(b):
        if b[k:k + 4] == b'\x10\0\0\0' and struct.unpack_from('<I', b, k + 4)[0] in (0, 1, 2, 3, 8, 9):
            fl = struct.unpack_from('<I', b, k + 4)[0]
            p = k + 8
            clut = None
            try:
                if fl & 8:
                    cl, cx, cy, cw, ch = struct.unpack_from('<IHHHH', b, p)
                    clut = [rgb(v) for v in struct.unpack_from('<%dH' % (cw * ch), b, p + 12)]
                    p += cl
                il, x, y, w, h = struct.unpack_from('<IHHHH', b, p)
                bpp = fl & 3
                W = w * (4 if bpp == 0 else 2 if bpp == 1 else 1)
                if not (0 < W <= 1024 and 0 < h <= 512) or p + 12 + w * 2 * h > len(b):
                    k += 4
                    continue
                d = b[p + 12:p + 12 + w * 2 * h]
                im = Image.new('RGB', (W, h))
                if bpp == 0:
                    im.putdata([clut[d[(yy * w * 2) + xx // 2] >> (4 * (xx & 1)) & 15] for yy in range(h) for xx in range(W)])
                elif bpp == 1:
                    im.putdata([clut[d[yy * w * 2 + xx]] for yy in range(h) for xx in range(W)])
                else:
                    im.putdata([rgb(struct.unpack_from('<H', d, (yy * w + xx) * 2)[0]) for yy in range(h) for xx in range(W)])
                yield k, (x, y), im
                k = p + il
                continue
            except (struct.error, IndexError, TypeError):
                pass
        k += 4


if __name__ == '__main__':
    out = sys.argv[1]
    a = datadat.Archive()
    tiles = []
    for (t, i, o) in a.toc:
        if t != 1 or 315 <= i <= 394:
            continue
        b = a.get(1, i, exact=True)
        for k, xy, im in tims(b):
            tiles.append(('%d+%x %dx%d' % (i, k, im.width, im.height), im))
    for s in range(0, len(tiles), 16):
        sh = Image.new('RGB', (4 * 260, 4 * 210), (40, 40, 60))
        d = ImageDraw.Draw(sh)
        for n, (lab, im) in enumerate(tiles[s:s + 16]):
            im = im.copy(); im.thumbnail((256, 190))
            cx, cy = (n % 4) * 260, (n // 4) * 210
            sh.paste(im, (cx, cy + 14)); d.text((cx + 2, cy + 1), lab, fill=(255, 255, 0))
        sh.save(os.path.join(out, 's%03d.png' % (s // 16)))
    print(len(tiles), 'pictures')
