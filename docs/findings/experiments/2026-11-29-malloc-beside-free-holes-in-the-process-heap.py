r"""What the C runtime's malloc and free of one block take in a process whose heap holds free holes
between blocks in use, by the count of holes and by the block's size against the holes'. Nothing of
sieve_player is imported. Behind
docs/findings/2026-11-28-the-clip-walk-and-the-bare-walk-under-one-ledger.md.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-29-malloc-beside-free-holes-in-the-process-heap.py

Each count of holes is a process of its own. A hole is HOLE bytes freed between two blocks of KEPT
bytes that stay, so no two holes join. Windows only.
"""
import ctypes
import subprocess
import sys
import time

HOLE, KEPT = 65 << 10, 270400
COUNTS = [0, 1000, 2000, 4000, 8000, 16000]
ASKED = [4 << 10, 32 << 10, 60 << 10, 100 << 10, 202800, 270400, 900 << 10, 1000 << 10, 1100 << 10, 2 << 20]


def timed(holes):
    crt = ctypes.CDLL("ucrtbase")
    crt.malloc.restype = ctypes.c_void_p
    crt.malloc.argtypes = [ctypes.c_size_t]
    crt.free.argtypes = [ctypes.c_void_p]
    between, kept = [], []
    for _ in range(holes):
        between.append(crt.malloc(HOLE))
        kept.append(crt.malloc(KEPT))
    for p in between:
        crt.free(p)
    out = []
    for size in ASKED:
        t = time.perf_counter()
        for _ in range(1000):
            crt.free(crt.malloc(size))
        out.append(f"{(time.perf_counter() - t) * 1000:8.1f}")
    print(f"{holes:6d} holes of {HOLE >> 10} KB:" + "".join(out), flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 2:
        timed(int(sys.argv[1]))
    else:
        print("microseconds a malloc and its free, by KB asked:" + "".join(f"{s >> 10:8d}" for s in ASKED), flush=True)
        for n in COUNTS:
            subprocess.run([sys.executable, "-X", "utf8", __file__, str(n)])
