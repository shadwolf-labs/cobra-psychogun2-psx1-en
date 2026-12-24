"""Unpack every panel blob (LZDATALOAD) of the eight chapters -> work/blobs/N_RECORD.bin"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ltp, lz
def job(n):
    d = ltp.read(f"VOL_2_{n}.LDT"); c = bad = 0
    for i, x in enumerate(ltp.records(n)):
        if x[0] == 0x107a and x[2]:
            b = lz.unpack_blocks(d, x[3]); bad += len(b) != x[5]; c += 1
            open(f"work/blobs/{n}_{i:04d}.bin", "wb").write(b)
    return n, c, bad
if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(8) as e:
        for r in e.map(job, range(1, 9)): print("chapter, panels, size mismatches:", r)
