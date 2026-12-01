"""`python -m sieve_player.bare <job or document> [tools folder ...] [--only <json>]`: the clip walked in a process
of its own by walk._Walk, with no stream and no interface: a file a node is to serve written where
there is none, the chain's results over the clip, then each cut in time's. Of a job, which the
window writes, the results are pickled to its file. A saved document is walked under each of its
configured set, configured.the_set's, narrowed as `--only` says in the_set's words, each run into the document's results, held.Folder's, as it
is held, and what the results hold under the plan's keys and the tools' code is not walked, read
again before each cut in time. `main` says what it writes to stdout and what it leaves.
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


def main(path, *roots, only=None):
    """Walks the job or the saved document at `path`, a document against the tools of `roots`, the
    folder `tools` beside this package with none, and of its set what `only` narrows it to as
    configured.the_set takes it. Returns the process's exit status: 0 where the
    file was left, 1 where the walk was refused or failed, a file at `path` that does not read
    among them, and a document one of whose set was not walked. Stdout is one JSON object a
    line: of a document `{"set": how many of its set are asked for}` first, and of several or one narrowed, `{"walking": {"video", "<node> <param>": value}}` before each
    and `{"skipped": the same, "why"}` for one configured.the_set says it cannot be walked under;
    `{"cutting": [node, done, total]}` while a file a node is to serve is written, `{"done",
    "total", "rate", "fps"}`, the rate in rows a second and the video's own beside it, `{"count"}` where the stream ended short, `{"clip": "held"}` for a clip
    not walked, `{"period", "of"}` with `"held": true` for one not walked, then `{"refused":
    why}` or `{"failed": [row, node, text]}`, which exit 1 and are said on stderr too, or of a
    job `{"results": path}`, and of a document `{"held": path}` last where any of its set was
    walked. A job's file pickles (the clip's results, their first row, fps, [(a cut's results,
    its first row, the cut as heldwalks.period_run takes it), ...])."""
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
    from . import configured, decoder, held
    from .document import Document
    from .machine import full_speed
    from .registry import discover

    full_speed()
    tools = {e.name: e.module for e in discover(*j["roots"]) if e.ok}
    doc = Document.from_dict(j["document"], tools)
    doc.path = j["path"]
    if not headless:
        return _walk(doc, tools, j["video"], None, j["out"])
    folder, worst, walked = held.Folder(held.path_for(doc.path)), 0, 0
    decoder.KEPT = decoder.Prints(held.prints_for(doc.path))
    the_set = configured.the_set(doc, tools, only)
    if not the_set:
        say(refused=f"none of the document's set is {json.dumps(only)}" if only else "the document's selector matches no video")
        return 1
    say(set=len(the_set))
    for each in the_set:
        of = {"video": each.video, **{f"{nid} {param}": value for nid, param, value in each.chosen}}
        if each.cannot:
            say(skipped=of, why=each.cannot)
            worst = 1
            continue
        if only or len(the_set) > 1:
            say(walking=of)
        if not each.video or not os.path.isfile(each.video):
            say(refused=f"the document's video is not a file: {each.video}")
            worst = 1
        else:
            folder.video = each.video
            code = _walk(configured.under(doc, tools, each), tools, each.video, folder, None)
            worst, walked = worst | code, walked + (not code)
    if walked:
        say(held=folder.path)
    return worst


def _walk(doc, tools, video, folder, out):
    """Walks `doc` of `video` as `main` says: of a job into the file `out`, of a document into
    the held.Folder `folder`. Returns 0, or 1 having said why it was refused or failed, whatever
    raised: the rest of a set is the caller's to walk."""
    opened = []
    try:
        return _walked(doc, tools, video, folder, out, opened)
    except Exception as e:      # a file no decoder opens, a tool's rule
        say(failed=[0, getattr(e, "sieve_node", ""), f"{type(e).__name__}: {e}"])
        return 1
    finally:
        for o in opened:
            o.close()


def _walked(doc, tools, video, folder, out, opened):
    from . import held, wire
    from .decoder import Decoder, EndOfStream
    from .graph import Graph
    from .heldwalks import as_given, code_now, gate_result, held_chain, period_run
    from .registry import computed, cut_by, write_cut_files_of
    from .walk import _Walk, clip_legs

    def size_of(nid, result):
        e = g.entry(nid)
        return wire.result_bytes(None if e is None else e.produces, result)
    runs = held.Runs(1 << 62, size_of)    # every run stays: a cut walked later is cut by one and served by another
    filed = []                            # the runs this walk has added to the results

    def hold(*args, **more):
        """Holds a run and, of a document, files it at once; False where the file did not land."""
        if not runs.hold(*args, **more) or folder is None:
            return True
        again = {held.place(run) for run in runs.came}
        try:
            folder.rows = g.count
            folder.add(runs.came)
        except OSError as e:
            say(failed=[0, "", f"{folder.path} was not written: {e}"])
            return False
        filed.extend(runs.came)
        try:
            folder.drop([run for run in runs.replaced if held.place(run) not in again])
        except OSError:      # the run stood in for stays beside the one that stands in for it
            pass
        return True

    def cut_result(nid, key, within):
        by = cut_by(tools.get(doc.node(nid).tool))
        wired = by and doc.source(nid, by[0])
        return gate_result(runs, wired.src, key, within, footage.count) if wired else None

    footage = Decoder(video, cache_bytes=HOLD)
    g = Graph(doc, footage, tools, memo_bytes=HOLD, cut_result=cut_result)
    opened.extend((g, footage))
    g.sync()
    written = set()
    while lacking := {nid: of for nid, of in g.cut_files_lacking().items() if nid not in written and write_cut_files_of(tools[doc.node(nid).tool])}:
        for nid, of in lacking.items():     # a file cut of one written here is another turn's
            written.add(nid)
            tool = tools[doc.node(nid).tool]
            try:
                tool.write_cut_files(*of, computed(tool, doc.node(nid).params), lambda done, total, nid=nid: say(cutting=[nid, done, total]))
            except Exception as e:
                say(failed=[0, nid, f"its file was not written: {type(e).__name__}: {e}"])
                return 1
        g.sync()
    made = {}

    def chain_of(p, nodes):
        """`nodes` of the plan `p` as held.Runs is told a chain that is served nothing made under other code than the tools' now."""
        if id(p) not in made:
            now, above, imported = code_now(p.entries)
            made.clear()
            made[id(p)] = (p, held.made_now(now, imported, above)[0])
        return held_chain(p, nodes, made[id(p)][1])

    def read():
        """Takes into `runs` what the results hold, of the homes the plan walks, that this walk
        has not read, the plan made again of them; whether any came."""
        came = False
        while folder is not None:
            p = g.snapshot()
            news = folder.news({held_chain(p, p.chain).home, *(held_chain(p, w.chain).home for w in p.timed)})
            if not news:
                break
            runs.take([*runs, *news])
            came = True
            g.sync()
        return came

    read()
    p = g.snapshot()
    chained = g.fed(p.walk) and bool(p.chain)       # as the Worker: the clip's own range runs a chain or is not walked
    if not chained and not any(c.extent.rows[0] < c.extent.rows[1] for w in p.timed for c in w.cuts):
        say(refused="nothing reaches a walked node")
        return 1
    t0 = [None]

    def told(done, total, *was):
        t0[0] = t0[0] or (time.perf_counter(), done)
        dt = time.perf_counter() - t0[0][0]
        say(done=done, total=total, rate=(done - t0[0][1]) / dt if dt > 0 else 0.0, fps=g.fps)

    ready, refused, failed = _Told(), _Told(), _Told()
    walk = _Walk(g, name="clip", every=g.count, progress=_Told(told), ready=ready, refused=refused, failed=failed, tell_every=TELL, plan=p)
    served = int(chained and folder is not None and runs.over(0, g.count, chain_of(p, p.chain), (0, g.count)) is not None)
    if served:
        say(clip="held")
    if chained and folder is not None and not served:
        walk.given = as_given(p, runs.part(0, g.count, chain_of(p, p.chain), (0, g.count)))
    walk.begin(0, g.count if chained and not served else 0)
    if walk.length and walk.given and not walk.stale_given() and all(nid in walk.given for nid in p.chain if p.entries[nid].steps or nid in p.heads):
        walk.i = walk.length - 1    # as the Worker's clip: nothing is left to step and no head reads a row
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
    if not served and not hold(0, rows, {nid: r for nid, r in has.items() if len(r["signal"]) == rows}, held_chain(p, p.chain)):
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
                if read():
                    break       # what another filed may make other cuts: the plan is asked again, this cut still due
                tried.add(of)
                if folder is not None and runs.over(c.extent.rows[0], c.extent.rows[1] - c.extent.rows[0], chain_of(p, w.chain), c.extent.rows, c.extent.rows) is not None:
                    served += 1
                    say(period=len(tried), of=len(tried) + len(due) - n - 1, held=True)
                    continue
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
    if folder is not None:
        if not filed and not served:
            say(refused="the walk held no run, and the results are as they were")
            return 1
        return 0
    with open(out, "wb") as f:
        pickle.dump((results, start, fps, periods), f, protocol=pickle.HIGHEST_PROTOCOL)
    say(results=out)
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python -m sieve_player.bare <job or document> [tools folder ...] [--only <json>]")
    from .machine import children_end_with_this_process

    children_end_with_this_process()    # a walk stopped by its player leaves no ffmpeg writing a file it began
    args, only = sys.argv[1:], None
    if "--only" in args:
        at = args.index("--only")
        only = json.loads(args[at + 1])
        del args[at:at + 2]
    sys.exit(main(*args, only=only))
