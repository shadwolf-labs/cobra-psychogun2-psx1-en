"""Run the game in PCSX-Redux (headless, no window) following a plan, and convert what it saves.

  python -I tools/redux.py PLAN.lua OUTDIR [--state START.sstate] [--disc X.cue] [--bios us]

PLAN.lua: see tools/redux/drive.lua (press buttons, screenshots, memory dumps/peeks, save states).
Screenshots become *.png; video memory dumps (*.vram) also get a *.vram.png view.
Uses the Japanese BIOS (SCPH1000) and, by default, the original disc (only read, never changed).
Output is game data: keep it in captures/ (never in git). Based on the Road Rash tools/redux.py.
"""
import glob
import gzip
import os
import struct
import subprocess
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths


def png(path, w, h, rows):
    raw = b"".join(b"\x00" + r for r in rows)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def rgb15(data, w, h, stride=None):
    stride = stride or w * 2
    rows = []
    for y in range(h):
        row = bytearray()
        for x in range(w):
            p = data[y * stride + x * 2] | data[y * stride + x * 2 + 1] << 8
            row += bytes(((p & 31) << 3, ((p >> 5) & 31) << 3, ((p >> 10) & 31) << 3))
        rows.append(bytes(row))
    return rows


def convert(out):
    for raw in glob.glob(os.path.join(out, "*.raw")):
        w, h, bpp = map(int, open(raw[:-4] + ".txt").read().split())
        data = open(raw, "rb").read()
        rows = rgb15(data, w, h) if bpp == 0 else [data[y * w * 3:(y + 1) * w * 3] for y in range(h)]
        png(raw[:-4] + ".png", w, h, rows)
        os.remove(raw)
        os.remove(raw[:-4] + ".txt")
    for pb in glob.glob(os.path.join(out, "*.sstate.pb")):
        with open(pb, "rb") as f, gzip.open(pb[:-3], "wb") as g:
            g.write(f.read())
        os.remove(pb)
    for v in glob.glob(os.path.join(out, "*.vram")):
        png(v + ".png", 1024, 512, rgb15(open(v, "rb").read(), 1024, 512))


def main():
    args = sys.argv[1:]
    opt = {}
    for k in ("--state", "--disc", "--bios"):
        if k in args:
            i = args.index(k)
            opt[k] = args[i + 1]
            del args[i:i + 2]
    plan, out = os.path.abspath(args[0]), os.path.abspath(args[1])
    os.makedirs(out, exist_ok=True)
    env = dict(os.environ, YM_PLAN=plan.replace("\\", "/"), YM_OUT=out.replace("\\", "/"))
    if "--state" in opt:
        env["YM_LOAD"] = os.path.abspath(opt["--state"]).replace("\\", "/")
    bios = paths.BIOS_US if opt.get("--bios") == "us" else paths.BIOS_JP
    disc = os.path.abspath(opt["--disc"]) if "--disc" in opt else paths.DISC
    cmd = [paths.REDUX, "-cli", f"-portable={os.path.join(out, 'cfg')}", "-bios", bios, "-iso", disc,
           *os.environ.get("YM_REDUX_ARGS", "-interpreter").split(),
           "-run", "-dofile", os.path.join(paths.ROOT, "tools", "redux", "drive.lua")]
    p = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    with open(os.path.join(out, "log.txt"), "w") as log:       # streamed: survives a frozen emulator
        for line in p.stdout:
            log.write(line)
            log.flush()
            if line.startswith(("F", "HIT", "YM")) or "rror" in line:
                print(line.rstrip(), flush=True)
    p.wait()
    convert(out)
    return p.returncode


if __name__ == "__main__":
    sys.exit(main())
