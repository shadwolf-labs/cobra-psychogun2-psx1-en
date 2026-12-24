"""Cut every sample out of the per-page sound banks (SETVH/SETVB, played by SETSND).
  python tools/voices.py N   -> work/audio/vN/PPP_TT.wav + work/audio/vN.tsv (record, page, panel, prog, tone, wait, seconds, rate)"""
import os, struct, sys, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltp, paths
import numpy as np
F = [(0, 0), (60, 0), (115, -52), (98, -55), (122, -60)]

def adpcm(b):
    out = np.zeros(len(b) // 16 * 28, "i2"); s1 = s2 = 0; o = 0
    for i in range(0, len(b) - 15, 16):
        sh = b[i] & 15; f = min(b[i] >> 4, 4); k0, k1 = F[f]; sh = 9 if sh > 12 else sh
        for c in b[i + 2:i + 16]:
            for n in (c & 15, c >> 4):
                v = ((n - 16 if n > 7 else n) << 12 >> sh) + (s1 * k0 + s2 * k1 + 32 >> 6)
                v = max(-32768, min(32767, v)); out[o] = v; o += 1; s2 = s1; s1 = v
        if b[i + 1] & 1: break
    return out[:o]

def bank(vh, vb):
    """-> {(program, tone): (vag number, centre note, shift, volume)}, [vag bytes]"""
    assert vh[:4] == b"pBAV", vh[:4]
    ps, ts, vs = struct.unpack_from("<HHH", vh, 18)
    tones = {}; slot = 0
    for p in range(128):
        nt = vh[32 + p * 16]
        if nt:
            for t in range(nt):
                o = 0x820 + slot * 512 + t * 32
                tones[p, t] = (struct.unpack_from("<h", vh, o + 22)[0], vh[o + 4], vh[o + 5], vh[o + 2])
            slot += 1
    sz = struct.unpack_from("<256H", vh, 0x820 + ps * 512); pos = 0; v = [b""]
    for k in range(1, vs + 1):
        v.append(vb[pos:pos + sz[k] * 8]); pos += sz[k] * 8
    return tones, v

def main(n):
    d = ltp.read(f"VOL_2_{n}.LDT"); R = ltp.records(n); out = f"work/audio/v{n}"; os.makedirs(out, exist_ok=True)
    page = panel = 0; tones = {}; vags = []; rows = []; vh = None; done = {}
    for i, x in enumerate(R):
        op = x[0]
        if op == 0x1002: page += 1; panel = 0
        elif op == 0x107a: panel += 1
        elif op in (0x106a, 0x106f): vh = d[x[3]:x[3] + x[2]]
        elif op in (0x106b, 0x1070):
            try: tones, vags = bank(vh, d[x[3]:x[3] + x[2]])
            except AssertionError as e: print("bad bank", n, i, e); tones = {}
        elif op == 0x105a:
            w = struct.unpack_from("<8I", struct.pack("<HH7i", *x))
            prog, delay = w[3] >> 16, w[3] & 0xffff
            tn = 0
            key = (prog, tn)
            if key not in tones: rows.append((i, page, panel, hex(w[1]), delay, "?", 0, x[1])); continue
            vn, cen, sh, vol = tones[key]
            rate = 44100 * 2 ** ((x[1] - cen - sh / 128) / 12)
            name = f"{page:02d}_{prog:02d}_{x[1]}"
            if name not in done:
                pcm = adpcm(vags[vn]); done[name] = len(pcm) / rate
                with wave.open(f"{out}/{name}.wav", "wb") as f:
                    f.setnchannels(1); f.setsampwidth(2); f.setframerate(int(rate)); f.writeframes(pcm.tobytes())
            rows.append((i, page, panel, hex(w[1]), delay, name, round(done[name], 2), int(rate)))
    open(f"work/audio/v{n}.tsv", "w").write("\n".join("\t".join(map(str, r)) for r in rows))
    print(n, "pages", page, "snd", len(rows), "missing", sum(r[5] == "?" for r in rows), "clips", len(done), "total s", round(sum(done.values())))

if __name__ == "__main__": main(int(sys.argv[1]))
