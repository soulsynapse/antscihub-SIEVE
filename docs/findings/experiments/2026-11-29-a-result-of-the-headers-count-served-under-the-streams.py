r"""Whether a result made while the footage's count was the header's is the one made under the
stream's own count, and whether the keys tell them apart. A copy of a document is walked by
`python -m sieve_player.bare`; the clip is then walked by a Worker over a new Graph, its turns taken
on this thread, twice: its footage's count as the header says it, and brought down to where bare
found the stream end. Prints, of each, every field of the clip's results that differs from bare's
and by how much, and whether the checkpoint serves that Graph's chain over the clip.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-29-a-result-of-the-headers-count-served-under-the-streams.py <document> 2>NUL

The document is read; what is written is under a temporary folder, removed at the end.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

from sieve_player import document as D  # noqa: E402
from sieve_player import held  # noqa: E402
from sieve_player.decoder import Decoder, EndOfStream  # noqa: E402
from sieve_player.graph import Graph  # noqa: E402
from sieve_player.heldwalks import held_chain  # noqa: E402
from sieve_player.registry import discover  # noqa: E402
from sieve_player.worker import Worker  # noqa: E402

TURNS = 2_000_000


def walked(doc, tools, ended, checkpoint):
    """(the count the Graph began under, the clip's chain results, whether `checkpoint` serves the chain over the clip)."""
    footage = Decoder(doc.video)
    if ended is not None:
        footage.ends_at(ended)
    g = Graph(doc, footage, tools)
    began = g.count
    p = g.snapshot()
    chain = held_chain(p, p.chain)
    serves = checkpoint.over(0, g.count, chain, (0, g.count)) is not None
    w = Worker(g, tell_every=3600.0)
    got = {}
    w.clipReady.connect(lambda results, start, fps: got.update(results))
    w.walk_clip()
    for _ in range(TURNS):
        with w._cv:
            turn = w._turn()
        if turn is None:
            break
        for job, act in turn[1]:
            g.serving(turn[0], job.name)
            try:
                act()
            except EndOfStream:
                job.ended()
                break
    g.close()
    return began, {nid: r for nid, r in got.items() if nid in chain.keys}, serves


def differs(a, b):
    """Of two results, field -> how its arrays differ, for each array field that does."""
    out = {}
    for f in sorted(set(a) & set(b)):
        x, y = a[f], b[f]
        if not isinstance(x, np.ndarray) or not isinstance(y, np.ndarray):
            continue
        n = min(len(x), len(y))
        x, y = x[:n], y[:n]
        if x.dtype == bool:
            if (k := int(np.sum(x != y))):
                out[f] = f"{k} of {n} rows"
        elif x.dtype.kind in "fiu":
            d = np.abs(x.astype(np.float64) - y.astype(np.float64))
            if d.max() > 0:
                out[f] = f"{int(np.sum(d > 0))} of {n} rows, by up to {d.max():.3g} on a mean of {np.abs(x).mean():.3g}"
    return out


def main(source):
    tools = {e.name: e.module for e in discover(os.path.join(ROOT, "tools")) if e.ok}
    doc = D.load(source, tools)
    doc.video = doc.video_path()
    folder = tempfile.mkdtemp(prefix="sieve-headers-count-")
    try:
        path = os.path.join(folder, "copy.json")
        D.save(doc, path)
        done = subprocess.run([sys.executable, "-X", "utf8", "-m", "sieve_player.bare", path], cwd=ROOT, capture_output=True, text=True)
        ended = next((json.loads(line)["count"] for line in done.stdout.splitlines() if line.startswith('{"count"')), None)
        checkpoint = held.Runs(1 << 62, lambda n, r: 0)
        checkpoint.take(held.File(held.path_for(path)).load())
        bare = next((r.results for r in checkpoint if r.cut is None), {})
        print(f"{os.path.basename(source)}: bare exit {done.returncode}, the stream ends at {ended}")
        for name, at in (("the header's count", None), ("the stream's count", ended)):
            began, results, serves = walked(doc, tools, at, checkpoint)
            print(f"  walked under {name}, {began} rows: the checkpoint {'serves' if serves else 'does not serve'} its chain over the clip")
            for nid in sorted(results):
                said = differs(bare.get(nid, {}), results[nid])
                print(f"    {nid}: " + ("as bare's" if not said else "; ".join(f"{f} {d}" for f, d in said.items())))
    finally:
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv[1])
