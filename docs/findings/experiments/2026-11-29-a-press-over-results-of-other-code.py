r"""The one-off of docs/spec/walk-tunes-bare-is-trusted.md's boxes of a press over held results of
other code. A document's clip is walked by a Worker whose turns are taken on this thread and held
in a held.Runs as the window holds it, with no window, event loop or timer. The clip is then
walked again four ways by a new Graph with no memo, given of what is held what a press gives: under
the code as it lies; with the held results of the last stepped node of the chain saying another
digest of it; with those of the first saying one; and with the first's file other than the code
this process runs. Each prints the rows the clip lane stepped and ran of each chain node.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-29-a-press-over-results-of-other-code.py <document> 2>NUL

The document is read and nothing is written.
"""
import os
import sys

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

from sieve_player import document as D  # noqa: E402
from sieve_player import held, registry  # noqa: E402
from sieve_player.decoder import Decoder  # noqa: E402
from sieve_player.graph import Graph  # noqa: E402
from sieve_player.heldwalks import as_given, held_chain  # noqa: E402
from sieve_player.registry import discover  # noqa: E402
from sieve_player.worker import Worker  # noqa: E402

TURNS = 200_000


def code_now(g, doc):
    """(`now`, `above`, what this process runs) as the window's _code_now answers them."""
    entries = {n.id: e for n in doc.nodes if (e := g.entry(n.id)) is not None}
    ran = {nid: e for nid, e in entries.items() if e.file is None}
    seen = {}
    now = {nid: d for nid, e in ran.items() if (d := registry.code_print(e.tool, seen)) is not None}
    above = {nid: [s for s in e.srcs.values() if s is not None] if nid in ran else [] for nid, e in entries.items()}
    return now, above, {nid: registry.imported_print(ran[nid].tool) for nid in now}


def walked(doc, tools, runs, runs_as=None):
    """The clip walked by a Worker given what `runs` hold as a press gives it, its result held in
    `runs`: (the Graph, (node, kind) -> the count of rows the clip lane stepped or ran, the nodes
    a CodeOnDisk says are newer). `runs_as` is laid over what this process is taken to run."""
    g = Graph(doc, Decoder(doc.video), tools)
    w = Worker(g, tell_every=3600.0)
    p = g.snapshot()
    chain = held_chain(p, p.chain)
    now, above, running = code_now(g, doc)
    code = held.code_on_disk(now, {**running, **(runs_as or {})}, above)
    w.give_clip(g.count, as_given(p, runs.part(0, g.count, chain._replace(code=code), (0, g.count))))

    def ready(results, start, fps):
        has = {nid: r for nid, r in results.items() if isinstance(r, dict) and "signal" in r and len(r["signal"]) == g.count}
        if set(has) >= set(chain.keys):
            runs.hold(0, g.count, has, chain)
    w.clipReady.connect(ready)
    seen = {}

    def on_event(ev):
        if ev.lane == "clip" and ev.kind in ("run", "step"):
            seen[(ev.node, ev.kind)] = seen.get((ev.node, ev.kind), 0) + 1
    g.on_event = on_event
    w.walk_clip()
    for _ in range(TURNS):
        with w._cv:
            turn = w._turn()
        if turn is None:
            break
        serves, steps = turn
        for job, act in steps:
            g.serving(serves, job.name)
            act()
    else:
        print(f"  still turning after {TURNS} turns")
    g.close()
    return g, seen, code.newer & set(chain.keys)


def said_other(runs, nid):
    """`runs` with every held result that says a digest of `nid` saying another."""
    out = held.Runs(1 << 62, lambda n, r: 0)
    out.take([run._replace(results={n: {**r, "code": {**r["code"], nid: "other"}} if nid in (r.get("code") or {}) else r
                                    for n, r in run.results.items()}) for run in runs])
    return out


def main(path):
    tools = {e.name: e.module for e in discover(os.path.join(ROOT, "tools")) if e.ok}
    doc = D.load(path, tools)
    runs = held.Runs(1 << 62, lambda n, r: 0)
    g, seen, _ = walked(doc, tools, runs)
    p = g.snapshot()
    stepped = [nid for nid in p.chain if p.entries[nid].steps]
    print(f"{g.count} rows; the chain {list(p.chain)}, of it stepped {stepped}; {len(runs)} run held")

    def line(name, seen, left=()):
        print(f"  {name:44s}" + ", ".join(f"{nid} {kind} {n}" for (nid, kind), n in sorted(seen.items()) if nid in p.chain)
              + (f"; left as held: {sorted(left)}" if left else ""))
    line("nothing held", seen)
    line("held, the code as it lies", walked(doc, tools, runs)[1])
    if stepped:
        last = said_other(runs, stepped[-1])
        line(f"held, {stepped[-1]} of other code", walked(doc, tools, last)[1])
        line("  and pressed again", walked(doc, tools, last)[1])
        first = said_other(runs, stepped[0])
        line(f"held, {stepped[0]} of other code", walked(doc, tools, first)[1])
        _, seen, left = walked(doc, tools, said_other(runs, stepped[0]), {stepped[0]: "what was imported"})
        line(f"held so, {stepped[0]}'s file not what runs", seen, left)


if __name__ == "__main__":
    main(sys.argv[1])
