"""Build a test disc: a NEW copy of track 1 with changed files (same length, in place). The originals are only read.
  python -X utf8 -I tools/build_disc.py NAME [FILE ...]   files from work/new (default: all there)
Track 2 (CD audio) is unchanged: the .cue points at the original file."""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
from cdsector import fix_form1
from disc import Disc
SECTOR = 2352

def build(name, files, log=print):
    out = os.path.join(paths.ROOT, "test_" + name); os.makedirs(out, exist_ok=True)
    binf = os.path.join(out, f"Cobra2_{name}.bin")
    assert os.path.abspath(binf) != os.path.abspath(paths.BIN)
    recs = {n.lstrip("/").split(";")[0]: (l, s) for n, l, s, d, x in Disc(paths.BIN).walk() if not d}
    shutil.copyfile(paths.BIN, binf); os.chmod(binf, 0o644)
    with open(binf, "r+b") as f:
        for fn, new in files.items():
            lba, size = recs[fn]; raw = len(new) // SECTOR * SECTOR == len(new) and len(new) // SECTOR == (size + 2047) // 2048 and len(new) != size
            c = 0
            if raw:                                   # streamed file: whole raw sectors
                for k in range(len(new) // SECTOR):
                    s = new[k * SECTOR:(k + 1) * SECTOR]; f.seek((lba + k) * SECTOR)
                    if f.read(SECTOR) != s: f.seek((lba + k) * SECTOR); f.write(s); c += 1
            else:
                assert len(new) == size, (fn, len(new), size)
                for k in range((size + 2047) // 2048):
                    a = new[k * 2048:(k + 1) * 2048]; f.seek((lba + k) * SECTOR); s = bytearray(f.read(SECTOR))
                    if s[24:24 + len(a)] == a: continue
                    s[24:24 + len(a)] = a; f.seek((lba + k) * SECTOR); f.write(fix_form1(s)); c += 1
            log(f"{fn}: {c} sectors changed")
    t2 = os.path.join("..", paths.NAME + " (Track 2).bin")
    cue = binf[:-4] + ".cue"
    open(cue, "w").write(f'FILE "{os.path.basename(binf)}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n'
                         f'FILE "{t2}" BINARY\n  TRACK 02 AUDIO\n    INDEX 00 00:00:00\n    INDEX 01 00:02:00\n')
    return cue

if __name__ == "__main__":
    d = os.path.join(paths.ROOT, "work", "new"); names = sys.argv[2:] or sorted(os.listdir(d))
    print(build(sys.argv[1], {n: open(os.path.join(d, n), "rb").read() for n in names}))
