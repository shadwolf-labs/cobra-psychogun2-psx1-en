"""Release: build the disc from work/new, make the xdelta (VCDIFF) patch for Track 1, check it by applying it to the
original, write work/release/ (patch + checksums.txt).   python -X utf8 -I tools/release.py VERSION"""
import hashlib, os, shutil, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_disc, paths, vcdiff
TRACK = paths.NAME + " (Track 1)"
REDUMP = (274838256, "f40ec614ab8c3e1ac53d0f4014b88a73")

def sums(b): return "size %d, CRC32 %08X, MD5 %s, SHA-1 %s" % (len(b), zlib.crc32(b), hashlib.md5(b).hexdigest(), hashlib.sha1(b).hexdigest())

if __name__ == "__main__":
    v = sys.argv[1]; src = open(paths.BIN, "rb").read(); assert (len(src), hashlib.md5(src).hexdigest()) == REDUMP, "not the Redump dump"
    new = os.path.join(paths.ROOT, "work", "new"); out = os.path.join(paths.ROOT, "work", "release"); os.makedirs(out, exist_ok=True)
    cue = build_disc.build("release", {n: open(os.path.join(new, n), "rb").read() for n in sorted(os.listdir(new))}, log=lambda *a: None)
    tgt = open(cue[:-4] + ".bin", "rb").read(); shutil.rmtree(os.path.dirname(cue))
    n = max(k for k in range(0, len(src), 2352) if src[k:k + 2352] != tgt[k:k + 2352]); print("last changed sector", n // 2352)
    tb = os.path.join(out, "check.bin"); open(tb, "wb").write(tgt); pn = os.path.join(out, f"{TRACK} [English {v}].xdelta")
    import subprocess
    vc = os.path.join(paths.ROOT, "tools", "vcdiff.py")
    subprocess.run([sys.executable, "-X", "utf8", "-I", vc, "make", paths.BIN, tb, pn], check=True)
    subprocess.run([sys.executable, "-X", "utf8", "-I", vc, "apply", paths.BIN, pn, tb], check=True)
    assert open(tb, "rb").read() == tgt, "the patch does not give the disc"; os.remove(tb)
    open(os.path.join(out, "checksums.txt"), "w").write(f"Original (Redump) {TRACK}.bin\n  {sums(src)}\nPatched, English {v}\n  {sums(tgt)}\n")
    print("patch %.1f MB, checked by applying it" % (os.path.getsize(pn) / 1e6)); print(open(os.path.join(out, "checksums.txt")).read())
