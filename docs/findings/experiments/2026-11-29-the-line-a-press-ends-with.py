r"""The one-off of docs/spec/walk-tunes-bare-is-trusted.md's box of the line a press ends with. A copy
of a document is walked by `python -m sieve_player.bare`, and the checkpoint it leaves is what is
held. A Worker over a new Graph, its turns taken on this thread, is then pressed three times, given
as a press gives: all the checkpoint holds; it with every other cut in time's run left out; nothing.
The clip's result is held as the clip walk tells it and the Worker told to recut, as the window
does where a cut waited on it. Each prints every line pressWalked told, as the header says it.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-29-the-line-a-press-ends-with.py <document> 2>NUL

The document is read; what is written is under a temporary folder, removed at the end.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

from sieve_player import document as D  # noqa: E402
from sieve_player import held  # noqa: E402
from sieve_player.decoder import Decoder, EndOfStream  # noqa: E402
from sieve_player.graph import Graph  # noqa: E402
from sieve_player.heldwalks import as_given, gate_result, held_chain, held_periods  # noqa: E402
from sieve_player.registry import cut_by, discover  # noqa: E402
from sieve_player.worker import Worker  # noqa: E402

TURNS = 2_000_000


def pressed(doc, tools, runs, ended):
    """pressWalked's (rows walked, ran, taken from what was held) of a press given what `runs` hold,
    the footage's count brought down to `ended` where that is not None, as the window takes bare's line."""
    footage = Decoder(doc.video)
    if ended is not None:
        footage.ends_at(ended)
    def cut_result(nid, key, within):
        by = cut_by(tools.get(doc.node(nid).tool))
        wired = by and doc.source(nid, by[0])
        return gate_result(runs, wired.src, key, within, footage.count) if wired else None
    g = Graph(doc, footage, tools, cut_result=cut_result)
    g.sync()
    w = Worker(g, tell_every=3600.0)
    p = g.snapshot()
    chain = held_chain(p, p.chain, {})
    got = runs.part(0, g.count, chain, (0, g.count))
    w.give_clip(g.count, as_given(p, got) if got else {})
    w.give_periods(held_periods(p, runs))
    told = []
    w.pressWalked.connect(lambda *t: told.append(t))

    def ready(results, start, fps):
        has = {nid: r for nid, r in results.items() if isinstance(r, dict) and "signal" in r and len(r["signal"]) == g.count}
        if set(has) >= set(chain.keys) and runs.hold(0, g.count, has, chain):
            g.sync()
            w.give_periods(held_periods(g.snapshot(), runs))
            w.recut()
    w.clipReady.connect(ready)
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
    else:
        print(f"  still turning after {TURNS} turns")
    g.close()
    return told


def main(source):
    tools = {e.name: e.module for e in discover(os.path.join(ROOT, "tools")) if e.ok}
    doc = D.load(source, tools)
    doc.video = doc.video_path()
    folder = tempfile.mkdtemp(prefix="sieve-press-line-")
    try:
        path = os.path.join(folder, "copy.json")
        D.save(doc, path)
        done = subprocess.run([sys.executable, "-X", "utf8", "-m", "sieve_player.bare", path], cwd=ROOT, capture_output=True, text=True)
        ended = next((json.loads(line)["count"] for line in done.stdout.splitlines() if line.startswith('{"count"')), None)
        loaded = held.File(held.path_for(path)).load()
        print(f"{os.path.basename(source)}: bare exit {done.returncode}, {len(loaded)} runs held")
        whole = held.Runs(1 << 62, lambda n, r: 0)
        whole.take(loaded)
        part = held.Runs(1 << 62, lambda n, r: 0)
        part.take([r for i, r in enumerate(loaded) if r.cut is not None and i % 2])
        for name, runs in (("held whole", whole), ("held in part", part), ("held not at all", held.Runs(1 << 62, lambda n, r: 0))):
            given = len(runs)
            told = pressed(doc, tools, runs, ended)
            for walked, ran, taken in told:
                print(f"  {name:16s} {given} runs: {walked} rows walked, {ran} of them ran and {walked - ran} a store answered; "
                      f"{taken} taken from what was held")
            if len(told) != 1:
                print(f"  {name}: pressWalked told {len(told)} times")
    finally:
        shutil.rmtree(folder, ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv[1])
