"""Split an XA file (raw 2352-byte sectors) into one stream per (file, channel) with end-of-record/file marks
cleared, so ffmpeg decodes each channel to its very end (it stops at the first mark otherwise).
  python tools/xasplit.py work/disc/XA/N.XA OUTDIR   -> OUTDIR/N_f1c3.xa ... + a list of track boundaries
"""
import collections
import os
import sys

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
d = open(src, "rb").read()
base = os.path.splitext(os.path.basename(src))[0]
streams = collections.defaultdict(bytearray)
marks = collections.defaultdict(list)
for i in range(0, len(d), 2352):
    s = bytearray(d[i:i + 2352])
    fn, ch, sm, ci = s[16:20]
    if not sm & 0x04:           # not audio
        continue
    key = (fn, ch)
    if sm & 0x81:
        marks[key].append(len(streams[key]) // 2352)
    s[18] &= ~0x81 & 0xFF
    s[22] &= ~0x81 & 0xFF
    streams[key] += s
for (fn, ch), b in sorted(streams.items()):
    open(os.path.join(out, f"{base}_f{fn}c{ch}.xa"), "wb").write(b)
    print(base, f"file {fn} channel {ch}", len(b) // 2352, "sectors, track ends at", marks[(fn, ch)][:20])
