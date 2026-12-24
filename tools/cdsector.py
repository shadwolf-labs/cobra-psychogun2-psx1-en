"""CD-ROM Mode 2 sector checksums (EDC = CRC, ECC = P/Q error correction), so rebuilt sectors are exactly
what a pressed disc would hold. Real drives use ECC to correct read errors; we always write correct values.

  python -I tools/cdsector.py IMAGE.bin [COUNT]   self-test: recompute EDC/ECC of Form 1 sectors and compare
"""
import struct
import sys

# EDC: CRC-32 with polynomial 0x8001801B, reflected (0xD8018001), init 0, no final xor.
_EDC = []
for i in range(256):
    e = i
    for _ in range(8):
        e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    _EDC.append(e)

# GF(2^8) tables for ECC (polynomial x^8+x^4+x^3+x^2+1)
_F = [0] * 256
_B = [0] * 256
for i in range(256):
    j = (i << 1) ^ (0x11D if i & 0x80 else 0)
    _F[i] = j & 0xFF
    _B[i ^ _F[i]] = i


def edc(data):
    e = 0
    for b in data:
        e = (e >> 8) ^ _EDC[(e ^ b) & 0xFF]
    return e


try:  # much faster when available
    import zlib  # noqa: F401
except ImportError:
    pass


def _ecc_block(sector, major_count, minor_count, major_mult, minor_inc, dest):
    size = major_count * minor_count
    for major in range(major_count):
        index = (major >> 1) * major_mult + (major & 1)
        a = b = 0
        for _ in range(minor_count):
            t = sector[0xC + index]
            index += minor_inc
            if index >= size:
                index -= size
            a ^= t
            b ^= t
            a = _F[a]
        a = _B[_F[a] ^ b]
        sector[dest + major] = a
        sector[dest + major + major_count] = a ^ b


def fix_form1(sector):
    """sector: bytearray(2352) holding sync, header, subheader (8 bytes at 16) and 2048 bytes of data at 24.
    Writes EDC (2072) and ECC (2076..2351). ECC is computed with the 4 header bytes zeroed (Mode 2)."""
    struct.pack_into("<I", sector, 2072, edc(sector[16:2072]))
    hdr = bytes(sector[12:16])
    sector[12:16] = b"\0\0\0\0"
    _ecc_block(sector, 86, 24, 2, 86, 0x81C)   # P parity
    _ecc_block(sector, 52, 43, 86, 88, 0x8C8)  # Q parity
    sector[12:16] = hdr
    return sector


def fix_form2(sector):
    """Form 2 (XA audio/video): optional EDC over subheader + 2324 bytes, stored at 2348."""
    struct.pack_into("<I", sector, 2348, edc(sector[16:2348]))
    return sector


def main():
    img = open(sys.argv[1], "rb")
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    bad = n = 0
    for lba in range(16, 16 + count):
        img.seek(lba * 2352)
        raw = img.read(2352)
        if raw[18] & 0x20:
            continue
        n += 1
        if bytes(fix_form1(bytearray(raw))) != raw:
            bad += 1
    print(f"{n} Form 1 sectors checked, {bad} differ")


if __name__ == "__main__":
    main()
