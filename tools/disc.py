"""Read-only reader for PlayStation disc images (.bin, MODE2/2352).

Usage:
  python -I tools/disc.py list  <image.bin>            list every file (ISO 9660)
  python -I tools/disc.py extract <image.bin> <outdir> copy every file out
  python -I tools/disc.py xa    <image.bin>            report XA (streamed audio/video) files

The disc image is only ever opened for reading.
"""
import os
import struct
import sys

SECTOR = 2352


class Disc:
    def __init__(self, path):
        self.f = open(path, "rb")
        self.size = os.path.getsize(path)
        self.sectors = self.size // SECTOR

    def raw(self, lba):
        self.f.seek(lba * SECTOR)
        return self.f.read(SECTOR)

    def subheader(self, lba):
        r = self.raw(lba)
        return r[16:20]  # file, channel, submode, coding

    def user(self, lba):
        """2048 bytes of Form 1 data (or 2324 bytes of Form 2 data)."""
        r = self.raw(lba)
        sub = r[18]
        if sub & 0x20:  # Form 2
            return r[24:24 + 2324]
        return r[24:24 + 2048]

    def read(self, lba, length):
        out = bytearray()
        while len(out) < length:
            out += self.user(lba)[:2048]
            lba += 1
        return bytes(out[:length])

    def walk(self):
        pvd = self.user(16)
        assert pvd[1:6] == b"CD001", "not an ISO 9660 disc"
        root = pvd[156:156 + 34]
        yield from self._dir(root, "")

    def _dir(self, rec, path):
        lba = struct.unpack_from("<I", rec, 2)[0]
        size = struct.unpack_from("<I", rec, 10)[0]
        data = self.read(lba, size)
        pos = 0
        while pos < len(data):
            n = data[pos]
            if n == 0:
                pos = (pos // 2048 + 1) * 2048
                continue
            r = data[pos:pos + n]
            pos += n
            nlen = r[32]
            name = r[33:33 + nlen]
            if name in (b"\x00", b"\x01"):
                continue
            name = name.decode("ascii", "replace")
            flags = r[25]
            elba = struct.unpack_from("<I", r, 2)[0]
            esize = struct.unpack_from("<I", r, 10)[0]
            # XA system-use area: attributes say whether the file is Form 2 / interleaved
            su = r[33 + nlen + (1 - nlen % 2):]
            xa = b""
            if len(su) >= 14 and su[6:8] == b"XA":
                xa = su[4:6]
            full = path + "/" + name
            if flags & 2:
                yield (full + "/", elba, esize, True, xa)
                yield from self._dir(r, full)
            else:
                yield (full, elba, esize, False, xa)


def main():
    cmd, img = sys.argv[1], sys.argv[2]
    d = Disc(img)
    if cmd == "list":
        total = 0
        for name, lba, size, isdir, xa in d.walk():
            attr = struct.unpack(">H", xa)[0] if xa else 0
            kind = "DIR " if isdir else ("XA  " if attr & 0x3000 else "FILE")
            print(f"{kind} lba={lba:7d} size={size:10d}  {name}")
            if not isdir:
                total += size
        print(f"# {d.sectors} sectors on disc, {total} bytes in files")
    elif cmd == "extract":
        out = sys.argv[3]
        for name, lba, size, isdir, xa in d.walk():
            dst = os.path.join(out, name.lstrip("/").split(";")[0])
            if isdir:
                os.makedirs(dst, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if lba == 0 or lba >= d.sectors:   # dummy entry, or a file on another track (CD audio)
                continue
            attr = struct.unpack(">H", xa)[0] if xa else 0
            if attr & 0x3000:  # streamed file: keep whole raw sectors
                with open(dst, "wb") as o:
                    for i in range((size + 2047) // 2048):
                        o.write(d.raw(lba + i))
            else:
                with open(dst, "wb") as o:
                    o.write(d.read(lba, size))
    elif cmd == "xa":
        for name, lba, size, isdir, xa in d.walk():
            if isdir:
                continue
            n = (size + 2047) // 2048
            if lba >= d.sectors:
                print(name, "(not on this track: CD audio)")
                continue
            forms = {}
            for i in range(min(n, 64)):
                sh = d.subheader(lba + i)
                key = ("F2" if sh[2] & 0x20 else "F1") + ("A" if sh[2] & 4 else "") + \
                      ("V" if sh[2] & 2 else "") + ("D" if sh[2] & 8 else "")
                forms[key] = forms.get(key, 0) + 1
            print(name, forms)


if __name__ == "__main__":
    main()
