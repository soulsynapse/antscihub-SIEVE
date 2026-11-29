"""`python -m sieve_player.bare <document> [tools folder ...] [--video file]`: a saved document's
clip walked in a process of its own, with no stream and no interface, the chain's results over
the clip, then each cut in time's, and its checkpoint, held.File's, written of the runs it walked
and no other, over whatever was there. Walk bare in a player starts this same command. Stdout is
one JSON object a line: `{"done", "total", "rate"}`, `{"count"}` where the stream ended short,
`{"period", "of"}`, then one of `{"held": path}`, `{"refused": why}` or `{"failed": [row, node,
text]}`; the last two exit 1 and say it on stderr. The walk is walk._Walk's, driven on this thread.
"""
import json
import os
import sys
import time

from . import budget

TELL = 0.1      # s between the lines that say how far the walk is
HOLD = budget.here()["hold"] # what the memo and the plate's cache may each hold: nothing reads a row again but a tool reading near its own


def roots(tools):
    """The folders the files of `tools`, name to module, are in, as main takes them after the document."""
    return sorted({os.path.dirname(os.path.abspath(t.__file__)) for t in tools.values() if getattr(t, "__file__", None)})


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


def main(path, *args):
    """Walks the saved document at `path` against the tools of the folders in `args`, the folder
    `tools` beside this package with none, over the video after `--video` or else the one the
    document names, and writes its checkpoint. Returns the process's exit status: 0 where the
    file was left, 1 where the walk was refused or failed. It is refused where another process
    holds the checkpoint's held.Claim, a player with the document open or another bare walk: a
    stand-in until it is said what a run beside an open player is to do, which may change."""
    args = list(args)
    video = None
    if "--video" in args:
        at = args.index("--video")
        video, args[at:at + 2] = os.path.abspath(args[at + 1]), []
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    roots = [os.path.abspath(r) for r in args] or [os.path.join(here, "tools")]
    for root in roots:
        sys.path.insert(0, os.path.dirname(root))
    from . import held
    from .document import Document
    from .machine import full_speed
    from .registry import discover

    path = os.path.abspath(path)
    claim = held.Claim(held.path_for(path))
    if not claim.take():
        say(refused="another process holds the document's checkpoint: a player with it open, or another bare walk")
        return 1
    try:
        with open(path, encoding="utf-8") as f:
            j = json.load(f)
        full_speed()
        tools = {e.name: e.module for e in discover(*roots) if e.ok}
        doc = Document.from_dict(j, tools)
        doc.path = path
        if video is None:
            if doc.selector() is not None:
                say(refused="the document's video is a selector's, and a bare walk of a document is of one video")
                return 1
            video = doc.video_path()
        if not video or not os.path.isfile(video):
            say(refused=f"the document's video is not a file: {video}")
            return 1
        return _walked(doc, video, tools)
    finally:
        claim.let_go()


def _walked(doc, video, tools):
    """main's walk of `doc` over `video`, its claim taken; the exit status."""
    from . import held, wire
    from .decoder import Decoder, EndOfStream
    from .graph import Graph
    from .heldwalks import gate_result, held_chain, period_run
    from .registry import cut_by
    from .walk import _Walk, clip_legs

    def size_of(nid, result):
        e = g.entry(nid)
        return wire.result_bytes(None if e is None else e.produces, result)
    runs = held.Runs(1 << 62, size_of)    # every run stays: the file is written of them all

    def cut_result(nid, key, within):
        by = cut_by(tools.get(doc.node(nid).tool))
        wired = by and doc.source(nid, by[0])
        return gate_result(runs, wired.src, key, within, footage.count) if wired else None

    footage = Decoder(video, cache_bytes=HOLD)
    g = Graph(doc, footage, tools, memo_bytes=HOLD, cut_result=cut_result)
    g.sync()
    p = g.snapshot()
    chained = g.fed(p.walk) and bool(p.chain)       # as the Worker: the clip's own range runs a chain or is not walked
    if not chained and not any(leg.first < leg.end for leg in clip_legs(p)):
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
    results = (ready.last or ({},))[0]
    has = {nid: r for nid, r in results.items() if isinstance(r, dict) and "signal" in r}
    rows = max((len(r["signal"]) for r in has.values()), default=0)
    runs.hold(0, rows, {nid: r for nid, r in has.items() if len(r["signal"]) == rows}, held_chain(p, p.chain))
    tried = set()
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
                run = period_run(p, got, first, of)
                if run is not None:
                    runs.hold(run.start, run.rows, run.results, run.chain, run.cut, walked=run.walked)
                say(period=len(tried), of=len(tried) + len(due) - n - 1)
    except Exception as e:
        say(failed=[leg.start + leg.i, getattr(e, "sieve_node", ""), f"{type(e).__name__}: {e}"])
        return 1
    out = held.path_for(doc.path)
    try:
        held.File(out).write(list(runs))
    except OSError as e:
        say(failed=[0, "", f"{out} was not written: {e}"])
        return 1
    say(held=out)
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
