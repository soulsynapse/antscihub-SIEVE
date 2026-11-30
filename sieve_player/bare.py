"""`python -m sieve_player.bare <job or document> [tools folder ...]`: the clip walked in a process
of its own, with no stream and no interface: the chain's results over the clip, then each cut in
time's. Stdout is one JSON object a line: `{"done", "total", "rate"}`, `{"count"}` where the
stream ended short, `{"period", "of"}`, then one of `{"results": path}`, `{"held": path}`,
`{"refused": why}` or `{"failed": [row, node, text]}`; the last two exit 1 and say it on stderr.
Of a job, which the window writes, the file pickles (the clip's results, their first row, fps,
[(a cut's results, its first row, the cut as heldwalks.period_run takes it), ...]). Of a saved
document of one video its runs go into the document's results, held.Folder's, each as it is
held and beside the runs there, so a walk that dies leaves what it finished; a walk that held no
run leaves the folder as it was. The walk is walk._Walk's, driven on this thread.
"""
import json
import os
import pickle
import sys
import time

from . import budget

TELL = 0.1      # s between the lines that say how far the walk is
HOLD = budget.here()["hold"] # what the memo and the plate's cache may each hold: nothing reads a row again but a tool reading near its own


def job(doc, video, tools, out):
    """What a bare walk is started with: the document as it stands, where it lives, the video the
    player has open, the tools by the folders their files are in and the file the results go to."""
    files = [os.path.abspath(t.__file__) for t in tools.values() if getattr(t, "__file__", None)]
    return {"document": doc.to_dict(), "path": doc.path, "video": video,
            "roots": sorted({os.path.dirname(f) for f in files}), "out": out}


class _Told:
    """A signal's place on a _Walk: what was last emitted, and a call for each."""

    def __init__(self, then=None):
        self.last, self.then = None, then

    def emit(self, *args):
        self.last = args
        if self.then is not None:
            self.then(*args)


def say(**line):
    print(json.dumps(line), flush=True)
    for word in ("refused", "failed"):
        if word in line:
            print(f"bare: {word}: {line[word]}", file=sys.stderr, flush=True)


def main(path, *roots):
    """Walks the job or the saved document at `path`, a document against the tools of `roots`, the
    folder `tools` beside this package with none. Returns the process's exit status: 0 where the
    file was left, 1 where the walk was refused or failed, a file at `path` that does not read
    among them."""
    try:
        with open(path, encoding="utf-8") as f:
            j = json.load(f)
    except (OSError, ValueError) as e:
        say(refused=f"{path} does not read as a job or a document: {e}")
        return 1
    headless = "roots" not in j
    if headless:
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        j = {"document": j, "path": os.path.abspath(path), "video": None, "out": None,
             "roots": [os.path.abspath(r) for r in roots] or [os.path.join(here, "tools")]}
    for root in j["roots"]:
        sys.path.insert(0, os.path.dirname(root))
    from . import held, wire
    from .machine import full_speed
    from .decoder import Decoder, EndOfStream
    from .document import Document
    from .graph import Graph
    from .heldwalks import gate_result, held_chain, period_run
    from .registry import cut_by, discover
    from .walk import _Walk, clip_legs

    full_speed()
    tools = {e.name: e.module for e in discover(*j["roots"]) if e.ok}
    doc = Document.from_dict(j["document"], tools)
    doc.path = j["path"]
    if headless:
        if doc.selector() is not None:
            say(refused="the document's video is a selector's, and a bare walk of a document is of one video")
            return 1
        j["video"] = doc.video_path()
        if not j["video"] or not os.path.isfile(j["video"]):
            say(refused=f"the document's video is not a file: {j['video']}")
            return 1

    def size_of(nid, result):
        e = g.entry(nid)
        return wire.result_bytes(None if e is None else e.produces, result)
    runs = held.Runs(1 << 62, size_of)    # every run stays: the file is written of them all
    folder = held.Folder(held.path_for(doc.path)) if headless else None
    filed = []                            # the runs this walk has filed, and with them those another process filed meanwhile

    def hold(*args, **more):
        """Holds a run and, of a document, files it at once; False where the file did not land."""
        was = set(runs)
        if not runs.hold(*args, **more) or folder is None:
            return True
        new = [run for run in runs if run not in was]
        again = {held.place(run) for run in new}
        kept = [*(run for run in filed if held.place(run) not in again), *new]    # a run another walk filed of these rows, cut and keys is this one walked again
        try:
            came, _ = folder.write(kept)
        except OSError as e:
            say(failed=[0, "", f"{folder.path} was not written: {e}"])
            return False
        filed[:] = [*kept, *came]
        return True

    def cut_result(nid, key, within):
        by = cut_by(tools.get(doc.node(nid).tool))
        wired = by and doc.source(nid, by[0])
        return gate_result(runs, wired.src, key, within, footage.count) if wired else None

    footage = Decoder(j["video"], cache_bytes=HOLD)
    g = Graph(doc, footage, tools, memo_bytes=HOLD, cut_result=cut_result)
    g.sync()
    p = g.snapshot()
    chained = g.fed(p.walk) and bool(p.chain)       # as the Worker: the clip's own range runs a chain or is not walked
    if not chained and not any(c.extent.rows[0] < c.extent.rows[1] for w in p.timed for c in w.cuts):
        say(refused="nothing reaches a walked node")
        return 1
    t0 = [None]

    def told(done, total, *was):
        t0[0] = t0[0] or (time.perf_counter(), done)
        dt = time.perf_counter() - t0[0][0]
        say(done=done, total=total, rate=(done - t0[0][1]) / dt if dt > 0 else 0.0)

    ready, refused, failed = _Told(), _Told(), _Told()
    walk = _Walk(g, name="clip", every=g.count, progress=_Told(told), ready=ready, refused=refused, failed=failed, tell_every=TELL, plan=p)
    walk.begin(0, g.count if chained else 0)
    try:
        while walk.i < walk.length:
            walk.turn()
    except EndOfStream:     # as the Worker takes it: the walk closes at the rows it has
        say(count=g.count)
        walk.ended()
        if failed.last:
            say(failed=[failed.last[0], failed.last[1], "the chain raised over the rows the stream had"])
            return 1
    except Exception as e:
        say(failed=[walk.start + walk.i, getattr(e, "sieve_node", ""), f"{type(e).__name__}: {e}"])
        return 1
    if refused.last:
        say(refused=refused.last[0])
        return 1
    results, start, fps = ready.last or ({}, 0, g.fps)
    has = {nid: r for nid, r in results.items() if isinstance(r, dict) and "signal" in r}
    rows = max((len(r["signal"]) for r in has.values()), default=0)
    if not hold(0, rows, {nid: r for nid, r in has.items() if len(r["signal"]) == rows}, held_chain(p, p.chain)):
        return 1
    periods, tried = [], set()
    leg = _Walk(g, name="clip", every=1 << 62, progress=_Told(), ready=_Told(), refused=refused, failed=failed, keeps=True)
    try:
        while True:
            g.sync()
            p = g.snapshot()
            due = [leg for leg in clip_legs(p) if leg.first < leg.end and (leg.walked, leg.cut) not in tried]
            if not due:
                break
            for n, due_leg in enumerate(due):
                of, c = (due_leg.walked, due_leg.cut), due_leg.cut
                w = next(w for w in p.timed if p.entries[w.heads[0]].src == of[0] and any(c is x for x in w.cuts))
                tried.add(of)
                leg.plan, leg.walked, leg.cut, leg.ready.last = p.of(w), *of, None
                leg.begin(c.extent.rows[0], c.extent.rows[1] - c.extent.rows[0])
                while leg.i < leg.length:
                    leg.turn()
                if refused.last:
                    say(refused=refused.last[0])
                    return 1
                if leg.ready.last is None:
                    continue
                got, first, _ = leg.ready.last
                periods.append((got, first, of))
                run = period_run(p, got, first, of)
                if run is not None and not hold(run.start, run.rows, run.results, run.chain, run.cut, walked=run.walked):
                    return 1
                say(period=len(tried), of=len(tried) + len(due) - n - 1)
    except Exception as e:
        say(failed=[leg.start + leg.i, getattr(e, "sieve_node", ""), f"{type(e).__name__}: {e}"])
        return 1
    if headless:
        if not filed:
            say(refused="the walk held no run, and the results are as they were")
            return 1
        say(held=folder.path)
        return 0
    with open(j["out"], "wb") as f:
        pickle.dump((results, start, fps, periods), f, protocol=pickle.HIGHEST_PROTOCOL)
    say(results=j["out"])
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python -m sieve_player.bare <job or document> [tools folder ...]")
    sys.exit(main(*sys.argv[1:]))
