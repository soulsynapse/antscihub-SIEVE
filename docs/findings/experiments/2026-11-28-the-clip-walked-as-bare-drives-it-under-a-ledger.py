r"""The clip's own range of a document walked on this thread as bare.py drives it, with a ledger
on the stream bare.py has none of, the stores at bare.HOLD or at the player's limits, and which
logical processor the thread is on at each telling. Behind
docs/findings/2026-11-28-the-clip-walk-and-the-bare-walk-under-one-ledger.md.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-28-the-clip-walked-as-bare-drives-it-under-a-ledger.py <document> <seconds> [word ...]

Each word is a process of its own, `seconds` of the walk or the clip whole where that is sooner.
A word is made of: `ledger`, a Ledger on the stream and its figures printed; `memo` and `cache`,
that store at the player's limit where bare.HOLD is the other's; `live`, the chain run at the
worker's cadence where bare.py runs it once; `cores`, the processor at each telling printed;
`unthrottled`, the process opted out of Windows' power throttling first. With no word: plain,
ledger, ledger-memo, ledger-cache, ledger-memo-cache, cores, cores-unthrottled. The document is
read and nothing is written.
"""
import ctypes
import json
import os
import subprocess
import sys
import time

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
WORDS = ["plain", "ledger", "ledger-memo", "ledger-cache", "ledger-memo-cache", "cores", "cores-unthrottled"]
EXECUTION_SPEED, POWER_THROTTLING = 0x1, 4      # PROCESS_POWER_THROTTLING_EXECUTION_SPEED, and ProcessPowerThrottling of PROCESS_INFORMATION_CLASS


def unthrottle():
    """Says of this process that Windows is never to throttle its execution speed; whether it took."""
    class State(ctypes.Structure):
        _fields_ = [("Version", ctypes.c_ulong), ("ControlMask", ctypes.c_ulong), ("StateMask", ctypes.c_ulong)]

    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetProcessInformation.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_ulong]
    state = State(1, EXECUTION_SPEED, 0)
    return bool(k.SetProcessInformation(k.GetCurrentProcess(), POWER_THROTTLING, ctypes.byref(state), ctypes.sizeof(state)))


def said(view):
    from sieve_player import catalogue as C
    w = next(w for w in reversed(view.walks) if w.lane == "clip" and w.cut is None and w.done)
    wall, nodes = (w.t1 - w.t0) * 1000 / w.done, C.cost(w) / w.done
    print(f"    the ledger: {w.done} rows at {wall:.3f} ms a row, its nodes {nodes:.3f} and unprobed {w.unprobed / w.done:.3f}")
    for nid, r in sorted(C.rows(w, view).items(), key=lambda kv: -kv[1].ms_row):
        print(f"      {nid:16s} {r.ms_row:7.3f} ms a row, {r.kind} x{r.spans}")
    for store, n in w.recomputed.items():
        print(f"    made again of {store}: {n} rows, {w.recomputed_ms.get(store, 0.0):.0f} ms")
    for kind in ("thrash", "grows", "seeks"):
        for p in C.CLASSES[kind](view, w):
            print(f"    {kind}: {p.line}")


def walked(word, path, seconds):
    from sieve_player import budget
    from sieve_player import decoder as decmod
    from sieve_player.bare import HOLD, _Told
    from sieve_player.decoder import Decoder, EndOfStream
    from sieve_player.document import Document
    from sieve_player.graph import Graph
    from sieve_player.ledger import Ledger
    from sieve_player.registry import discover
    from sieve_player.walk import _Walk

    decmod.QUIET = True
    if "unthrottled" in word and not unthrottle():
        print("    the process was not unthrottled")
    tools = {e.name: e.module for e in discover(os.path.join(ROOT, "tools")) if e.ok}
    with open(path, encoding="utf-8") as f:
        doc = Document.from_dict(json.load(f), tools)
    doc.path = path
    limits = budget.here()
    g = Graph(doc, Decoder(doc.video, cache_bytes=limits["cache"] if "cache" in word else HOLD), tools,
              memo_bytes=limits["memo"] if "memo" in word else HOLD)
    ledger = Ledger() if "ledger" in word else None
    if ledger is not None:
        g.stream.on_event = ledger.event
    g.sync()
    g.serving("walk", "clip")
    processor = ctypes.windll.kernel32.GetCurrentProcessorNumber
    marks = [(time.perf_counter(), 0, processor())]
    walk = _Walk(g, name="clip", every=30 if "live" in word else g.count,
                 progress=_Told(lambda done, *_: marks.append((time.perf_counter(), done, processor()))),
                 ready=_Told(), refused=_Told(print), failed=_Told(print), tell_every=0.1, plan=g.snapshot())
    walk.begin(0, g.count)
    end = time.perf_counter() + seconds
    try:
        while walk.i < walk.length and time.perf_counter() < end:
            walk.turn()
    except EndOfStream:
        pass
    marks.append((time.perf_counter(), walk.i, processor()))
    walk.halt()
    walk.emit()
    (t0, d0, _), (t1, d1, _), (t2, d2, _) = marks[0], marks[len(marks) * 2 // 3], marks[-1]
    print(f"{word:20s} {d2} rows in {t2 - t0:.1f} s, {d2 / (t2 - t0):6.0f} a second, the last third {(d2 - d1) / (t2 - t1):6.0f}; "
          f"the memo held {g.memo.bytes >> 20} of {g.memo.limit >> 20} MB", flush=True)
    if "cores" in word:
        print("    rows a second @ the processor: " + " ".join(f"{(b[1] - a[1]) / (b[0] - a[0]):.0f}@{b[2]}" for a, b in zip(marks, marks[1:]) if b[0] > a[0]))
    if ledger is not None:
        said(ledger.view())


if __name__ == "__main__":
    path, seconds, words = os.path.abspath(sys.argv[1]), float(sys.argv[2]), sys.argv[3:]
    if len(words) == 1:
        walked(words[0], path, seconds)
    else:
        for word in words or WORDS:
            subprocess.run([sys.executable, "-X", "utf8", os.path.abspath(__file__), path, str(seconds), word], stderr=subprocess.DEVNULL)
