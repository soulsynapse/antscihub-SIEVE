r"""The clip walked twice in one process, driven as bare.py drives it and unthrottled: once into a
memo at the player's limit, then again into a fresh memo of bare.HOLD while what the first walk
left is kept, freed, or copied into slabs and freed. Behind
docs/findings/2026-11-28-the-clip-walk-and-the-bare-walk-under-one-ledger.md.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-28-a-walk-beside-the-arrays-an-earlier-walk-left.py <document> [word ...]

Each word is a process of its own: `control`, the first walk's memo at bare.HOLD too; `kept`, the
first memo held as the walk left it; `freed`, emptied; `collector-off`, kept with the collector
frozen and off; `slabs`, its arrays copied into 64 MB arrays and the memo emptied, the same bytes
held in few arrays; `put-in-slabs`, kept, every array of 16 KB and more copied into a 64 MB array
as the memo takes it, in both walks, and the view held. With no word, each. The decode cache is at the player's limit throughout. The
document is read and nothing is written.
"""
import ctypes
import gc
import json
import os
import subprocess
import sys
import time

import numpy as np

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
WORDS = ["control", "kept", "freed", "collector-off", "slabs", "put-in-slabs"]
SLAB = 64 << 20


def unthrottle():
    class State(ctypes.Structure):
        _fields_ = [("Version", ctypes.c_ulong), ("ControlMask", ctypes.c_ulong), ("StateMask", ctypes.c_ulong)]

    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetProcessInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
    state = State(1, 0x1, 0)
    return bool(k.SetProcessInformation(k.GetCurrentProcess(), 4, ctypes.byref(state), ctypes.sizeof(state)))


def heap():
    """What the process heap holds of blocks of 16 KB and more, and what a malloc of a frame-sized
    block and its free take in it now."""
    class Entry(ctypes.Structure):
        _fields_ = [("lpData", ctypes.c_void_p), ("cbData", ctypes.c_ulong), ("cbOverhead", ctypes.c_ubyte),
                    ("iRegionIndex", ctypes.c_ubyte), ("wFlags", ctypes.c_ushort), ("more", ctypes.c_byte * 24)]

    k, crt = ctypes.windll.kernel32, ctypes.CDLL("ucrtbase")
    k.GetProcessHeap.restype = ctypes.c_void_p
    k.HeapWalk.argtypes = [ctypes.c_void_p, ctypes.POINTER(Entry)]
    crt.malloc.restype = ctypes.c_void_p
    crt.malloc.argtypes = [ctypes.c_size_t]
    crt.free.argtypes = [ctypes.c_void_p]
    e, free, busy = Entry(), [], 0
    while k.HeapWalk(k.GetProcessHeap(), ctypes.byref(e)):
        if e.cbData >= 16 << 10:
            if e.wFlags == 0:
                free.append(e.cbData)
            elif e.wFlags & 4:      # PROCESS_HEAP_ENTRY_BUSY
                busy += 1
    t = time.perf_counter()
    for _ in range(1000):
        crt.free(crt.malloc(270400))
    pair = (time.perf_counter() - t) * 1000
    middle = sorted(free)[len(free) // 2] >> 10 if free else 0
    return f"the heap {busy} blocks in use and {len(free)} free, the middle free one {middle} KB, a malloc of 264 KB and its free {pair:.1f} us"


def slabs_of(arrays):
    out, at = [], 0
    for a in arrays:
        flat = a.reshape(-1).view(np.uint8)
        if not out or at + flat.size > SLAB:
            out.append(np.empty(SLAB, np.uint8))
            at = 0
        out[-1][at:at + flat.size] = flat
        at += flat.size
    return out


def put_in_slabs(Memo):
    """Has Memo.put hold a view into a slab in place of each array of 16 KB and more it is given."""
    from sieve_player.wire import own_bytes
    at, put = {"slab": None, "i": 0}, Memo.put

    def into_a_slab(self, k, v, owner=None, size=None):
        if isinstance(v, np.ndarray) and v.ndim >= 2 and v.nbytes >= 16 << 10:
            size = own_bytes(v) if size is None else size
            if at["slab"] is None or at["i"] + v.nbytes > SLAB:
                at["slab"], at["i"] = np.empty(SLAB, np.uint8), 0
            view = np.frombuffer(at["slab"], dtype=v.dtype, count=v.size, offset=at["i"]).reshape(v.shape)
            at["i"] += (v.nbytes + 63) & ~63
            np.copyto(view, v)
            view.setflags(write=v.flags.writeable)
            v = view
        put(self, k, v, owner, size)
    Memo.put = into_a_slab


def walked(word, path):
    from sieve_player import budget
    from sieve_player import decoder as decmod
    from sieve_player.bare import HOLD, _Told
    from sieve_player.decoder import Decoder, EndOfStream
    from sieve_player.document import Document
    from sieve_player.graph import Graph, Memo
    from sieve_player.registry import discover
    from sieve_player.walk import _Walk

    decmod.QUIET = True
    if word == "put-in-slabs":
        put_in_slabs(Memo)
    if not unthrottle():
        print("    the process was not unthrottled")
    tools = {e.name: e.module for e in discover(os.path.join(ROOT, "tools")) if e.ok}
    with open(path, encoding="utf-8") as f:
        doc = Document.from_dict(json.load(f), tools)
    doc.path = path
    limits = budget.here()
    g = Graph(doc, Decoder(doc.video, cache_bytes=limits["cache"]), tools, memo_bytes=HOLD if word == "control" else limits["memo"])
    g.sync()
    g.serving("walk", "clip")

    def once():
        marks = [(time.perf_counter(), 0)]
        walk = _Walk(g, name="clip", every=g.count, progress=_Told(lambda done, *_: marks.append((time.perf_counter(), done))),
                     ready=_Told(), refused=_Told(print), failed=_Told(print), tell_every=0.25, plan=g.snapshot())
        walk.begin(0, g.count)
        try:
            while walk.i < walk.length:
                walk.turn()
        except EndOfStream:
            pass
        marks.append((time.perf_counter(), walk.i))
        rates = sorted((b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(marks[1:], marks[2:]) if b[0] - a[0] > 0.1)
        return f"{walk.i} rows in {marks[-1][0] - marks[0][0]:.1f} s, a quarter second's rate {rates[0]:.0f} to {rates[-1]:.0f} a second"

    first = once()
    old, g.memo = g.memo, Memo(HOLD)
    g.memo.on_evict = old.on_evict
    arrays = [v for v in old._big.values() if isinstance(v, np.ndarray)]
    left = f"{len(arrays)} arrays of {sum(a.nbytes for a in arrays) >> 20} MB"
    held = None
    if word == "slabs":
        held = slabs_of(arrays)
        left += f" copied into {len(held)}"
    del arrays
    if word in ("freed", "slabs"):
        old.empty()
    gc.collect()
    if word == "collector-off":
        gc.freeze()
        gc.disable()
    print(f"{word:14s} the first walk {first}, and left {left}\n{'':14s} {heap()}\n{'':14s} the second {once()}", flush=True)


if __name__ == "__main__":
    path, words = os.path.abspath(sys.argv[1]), sys.argv[2:]
    if len(words) == 1:
        walked(words[0], path)
    else:
        for word in words or WORDS:
            subprocess.run([sys.executable, "-X", "utf8", os.path.abspath(__file__), path, word], stderr=subprocess.DEVNULL)
