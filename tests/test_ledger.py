"""The ledger: buckets and walks off the stream alone, the same from a dump as live."""
import copy
import threading
from collections import defaultdict
from types import SimpleNamespace

import numpy as np
import pytest

from sieve_player import document as D
from sieve_player.graph import Graph
from sieve_player.catalogue import asked_of, needs, shut, stores_at, with_legs
from sieve_player.ledger import BACKLOG, PARTS, Ledger, replay, save, saved
from sieve_player.report import report
from sieve_player.stats import Stats
from sieve_player.stream import Event
from sieve_player.trace import FIELDS, Dump
from sieve_player.worker import Worker
from tests.test_graph import TOOLS, Dec, add, gray


def walk(g, rows, every=1, cut=None):
    g.serving("walk", "window")
    g.inside(cut)
    g.began(rows[0], len(rows))
    for i, r in enumerate(rows):
        g.walk_row(r)
        if (i + 1) % every == 0 or i + 1 == len(rows):
            g.progress(i + 1, len(rows))


def event(kind, t, ms=0.0, node=None, row=None, **more):
    return Event(**{f: None for f in FIELDS} | {"kind": kind, "t": t, "ms": ms, "cpu_ms": ms, "node": node, "row": row, "bytes": 0,
                                                "thread": "w", "lane": "window"} | more)


def runs(node, kind="run"):
    return sum(r.count for u, r in node.runs.items() if u.kind == kind)


def test_a_dump_replays_into_the_ledger_the_live_one_was(tmp_path):
    doc = D.from_tools([gray, add])
    g = Graph(doc, Dec(), TOOLS)
    live = Ledger()
    g.on_event = live.event
    dump = Dump(g, tmp_path / "d.jsonl")
    g.sync()
    walk(g, range(6))
    doc.node("add").params["k"] = 2
    g.sync()
    walk(g, range(6))
    walk(g, range(2, 5), cut=("gray", 2, 5))
    t = live.view().walks[-1].t1
    for led in (live, dump):
        led.sample("late", 40.0, t)
    dump.close()
    seen = live.view()
    assert replay(dump.path).view() == seen and max(b.late for b in seen.buckets) == 40.0
    first, second, leg = seen.walks
    assert leg.cut == ("gray", 2, 5) and with_legs(seen, 2) == with_legs(seen, 1) == (second, [leg]) and with_legs(seen, 0) == (first, [])
    assert [n.bytes for n in asked_of(seen)["memo"]] == [needs(seen, second)["memo"]] != [needs(seen, leg)["memo"]]    # what a lane needs is its own range's
    assert "LEG      window · rows 2..4 · inside gray's rows 2..4 · 3 done" in report([], seen)     # a walk inside a cut in time is told beside its lane's own range
    assert (first.lane, first.start, first.length, first.done) == ("window", 0, 6, 6) and first.t0 < first.t1 <= second.t0
    assert first.plan["walk"] == "add" and first.keys["gray"] == second.keys["gray"] and first.keys["add"] != second.keys["add"]
    assert {n: runs(v) for n, v in first.nodes.items()} == {"add": 6, "gray": 6, "video": 0} and runs(first.nodes["video"], "decode") == 6
    assert {n: runs(v) for n, v in second.nodes.items() if v.runs} == {"add": 6}       # gray was held: only what changed ran, and all of it
    assert set(first.nodes["gray"].runs) == {("run", "walk", "add")} and not (first.replanned or second.replanned)
    assert sum(b.rows.get("window", 0) for b in seen.buckets) == 15 and seen.buckets[-1].stores["memo"] == (g.memo.bytes, g.memo.limit)
    save(seen, tmp_path / "history.json", document=doc.to_dict())      # the hand-over for a slowdown of no class: history, plans, document
    back, more = saved(tmp_path / "history.json")
    assert back.view() == seen and D.Document.from_dict(more["document"]).node("add").params["k"] == 2
    short = Ledger()
    short.event(event("sync", 0.0, facts={k: v for k, v in first.plan.items() if k != "pinned"}))
    with pytest.raises(ValueError, match="a sync's facts.*pinned"):      # a fact gone from a sync fails where the ledger takes it, not where one is read
        short.view()
    queued = Ledger()
    for t, (by, cut) in enumerate((("asked", None), ("asked", ["gray", 2, 5]), ("shape", ["gray", 2, 5]))):
        queued.event(event("begin", float(t), row=2, length=3, facts={"by": by}, cut=cut))
    assert [b.begins for b in queued.view().buckets if b.begins] == [{"window": {"asked": 1}}, {"window": {"shape": 1}}]   # a lane going on to its next cut has not begun again
    stacked = Ledger()
    for t, kind, cut, facts in ((0.0, "begin", None, None), (0.01, "progress", None, {"stack": {"bytes": 5, "limit": 9}}),
                                (0.02, "begin", ["gray", 2, 5], None), (0.03, "progress", ["gray", 2, 5], {"stack": {"bytes": 3, "limit": 9}})):
        stacked.event(event(kind, t, row=1, length=3, facts=facts, cut=cut))
    assert stacked.view().buckets[-1].stores == {"window stack": (5, 9), "window cut stack": (3, 9)}    # the lane's own stack is held beside the cut's
    stacked.event(event("begin", 0.04, row=1, length=3))
    assert stacked.view().buckets[-1].stores == {"window stack": (0, 9), "window cut stack": (3, 9)}    # a walk begun again holds no row yet


def test_an_event_is_of_the_walk_its_cut_names_and_a_rest_is_no_walks_time():
    """A lane's own range and each cut in time are walked in turns of one thread: an event is kept
    in the walk of its own cut whichever began last, a rest between two rows is not their unprobed
    time, a walk with its rows done is not shut until its thread says something else, and a refold
    is no walk of the range."""
    led, leg = Ledger(), ["gray", 2, 8]

    def tell(*events):
        for t, kind, row, length, cut, facts in events:
            led.event(event(kind, t, row=row, length=length, cut=cut, facts=facts))
        return led.view()

    view = tell((0.0, "wake", None, None, None, None), (0.0, "begin", 0, 3, None, None), (0.01, "progress", 3, 3, None, None))
    assert view.walks[0].closing and not shut(view, view.walks[0])      # its whole runs may be still to come
    tell((0.02, "begin", 2, 6, leg, None), (0.03, "progress", 3, 6, leg, None), (0.04, "rest", None, None, None, None),
         (3.04, "wake", None, None, None, None), (3.05, "progress", 4, 6, leg, None),
         (3.06, "begin", 0, 3, None, None),             # the lane is asked again with the leg under way
         (3.07, "progress", 4, 4, leg, None))           # and the leg, halted, says where it stopped
    view = tell((3.08, "progress", 1, 3, None, None))
    assert [(w.cut, w.start, w.done, w.length) for w in view.walks] == [(None, 0, 3, 3), (tuple(leg), 2, 4, 4), (None, 0, 1, 3)]
    assert round(view.walks[1].unprobed) == 50 and sum(n for b in view.buckets for n in b.rows.values()) == 8
    assert shut(view, view.walks[0]) and shut(view, view.walks[1]) and not any(w.closing for w in view.walks)
    view = tell((3.09, "progress", 3, 3, None, None), (3.10, "rest", None, None, None, None), (3.11, "wake", None, None, None, None),
                (3.12, "begin", 0, 3, None, {"refold": True}), (3.13, "progress", 3, 3, None, None))
    own, legs = with_legs(view, len(view.walks) - 1)
    assert own.id == view.walks[2].id and [w.fold for w in legs] == [True] and shut(view, own)
    g, told = Graph(D.from_tools([gray, add]), Dec(), TOOLS), []
    g.on_event = lambda ev: told.append((ev.cut, ev.facts["hits"])) if ev.kind == "progress" else None
    g.serving("walk", "window")
    g._hit("gray", 0)
    for cut in (tuple(leg), None):
        g.inside(cut)
        g.progress(1, 3)
    assert told == [(tuple(leg), {}), (None, {"gray": 1})]      # what the memo held for the range is not told by a leg's progress


def test_a_walk_says_how_cold_it_was_and_what_a_store_made_it_compute_again():
    for every in (1, 4):        # a row counts once however many rows a progress tells of
        g = Graph(D.from_tools([gray, add]), Dec(), TOOLS)
        led = Ledger()
        g.on_event = led.event
        g.sync()
        walk(g, range(6), every)
        walk(g, range(6), every)
        walk(g, range(3, 9), every)
        cold, held, half = ({n: (v.ran, v.held, v.served) for n, v in w.nodes.items()} for w in led.view().walks)
        assert cold == {"add": (6, 0, 0), "gray": (6, 0, 0), "video": (6, 0, 0)}
        assert held == {"add": (0, 6, 0)} and half == {"add": (3, 3, 0), "gray": (3, 0, 0), "video": (3, 0, 0)}
        assert not any(w.recomputed for w in led.view().walks)

    led = Ledger()      # two rows run and folded and two held, told at once: a row its run and its fold were both of is one row
    led.event(event("begin", 0.0, row=0, length=4))
    for r in (0, 1):
        led.event(event("run", float(r), 1.0, "a", row=r))
        led.event(event("fold", r + 0.5, 1.0, "a", row=r))
    led.event(event("progress", 4.0, row=4, length=4, facts={"hits": {"a": 2}, "fold_hits": {"a": 2}}))
    assert (led.view().walks[0].nodes["a"].ran, led.view().walks[0].nodes["a"].held) == (2, 2)

    g = Graph(D.from_tools([gray, add]), Dec(), TOOLS, memo_bytes=3 * 48)      # a row is gray's plane and add's, 24 bytes each
    led = Ledger()
    g.on_event = led.event
    g.memo.order = None     # the memo as an LRU, which the count below is of
    walk(g, range(6))
    discarded = 12 - len(g.memo._big)
    walk(g, range(6))
    first, second = led.view().walks
    # Under an LRU the second walk discards, before it reaches them, the rows the first left held: every row is computed again.
    assert not first.recomputed and discarded == 6 and second.recomputed == {"memo": 12} and second.recomputed_ms["memo"] > 0
    assert sum(b.recomputed.get("memo", 0) for b in led.view().buckets) == 12


def test_a_span_is_spread_over_its_buckets_and_a_cost_keeps_its_place_along_the_range():
    led = Ledger(width=0.25, history=8)
    led.event(event("run", 1.0, 750.0, "slow"))
    led.event(event("decode", 2.05, 20.0, "video", reader="outer"))
    led.event(event("run", 2.0, 80.0, "outer"))                # 100 ms in all, the decode inside it from 50 to 70
    led.event(event("fold", 2.2, 100.0, "outer"))              # after the run and inside nothing: its own from where it began
    led.event(event("monitor", 2.3, 10.0, "outer"))            # a reader's own work is no node's, whatever it is named
    v = led.view()
    assert [b.ms.get("w", {}).get("slow") for b in v.buckets[:4]] == [pytest.approx(250.0)] * 3 + [None] and v.first == 4
    assert v.buckets[4].ms["w"] == {"outer": pytest.approx(80.0 + 50.0), "video": pytest.approx(20.0)}
    assert v.buckets[5].ms["w"] == {"outer": pytest.approx(50.0)} and v.buckets[5].own == {"w": {"monitor outer": pytest.approx(10.0)}}
    kept = copy.deepcopy(v)
    led.event(event("run", 2.3, 10.0, "outer"))                # into a bucket the view holds
    led.event(event("run", 100.0, 3100.0, "long"))             # thirteen buckets touched
    assert len(led.view().buckets) == 8 and led.view().first == 405 and len(v.buckets) == 6 and v == kept     # the bound; the view held is as it was

    led = Ledger(width=0.25)                                    # the GUI thread's spans apart from the worker's, and what a span spent off its CPU
    led.event(event("begin", 0.0, row=0, length=1))
    led.event(event("run", 0.0, 400.0, "tool", cpu_ms=100.0))
    led.event(event("decode", 0.4, 50.0, "video", cpu_ms=10.0))
    led.event(event("slot", 0.05, 100.0, "walked", thread="gui", lane=None))
    led.event(event("paint", 0.2, 100.0, "plot", thread="gui", lane=None))
    led.event(event("progress", 0.45, row=1, length=1))
    v = led.view()
    assert [b.turns for b in v.buckets] == [{"slot walked": pytest.approx(100.0), "paint plot": pytest.approx(50.0)}, {"paint plot": pytest.approx(50.0)}]
    assert [set(b.ms) for b in v.buckets] == [{"w"}, {"w"}] and set(v.walks[0].nodes) == {"tool", "video"}
    assert [b.wait for b in v.buckets] == [pytest.approx(187.5), pytest.approx(112.5)] and v.buckets[1].read_wait == pytest.approx(40.0)
    assert (v.walks[0].wait, v.walks[0].read_wait) == (300.0, 40.0)

    for every in (1, 32):       # a span's place is its row's, however many rows a progress tells of
        led = Ledger()
        led.event(event("begin", -2.0, row=5, length=9))            # a drag: begun and begun again with no row between
        led.event(event("run", -1.5, 1.0, "dropped", row=5))
        led.event(event("begin", 0.0, row=100, length=64))
        for r in range(64):
            led.event(event("step", r, 2.0 ** (r // 8), "grows", row=100 + r))
            led.event(event("step", r + 0.5, 3.0, "flat", row=100 + r))
            led.event(event("cache", r + 0.6, 0.0, "video", row=100 + r))
            if (r + 1) % every == 0:
                led.event(event("progress", r + 0.9, row=r + 1, length=64))
        assert [w.start for w in led.view().walks] == [100]
        nodes = led.view().walks[0].nodes
        assert len(nodes["grows"].parts) == PARTS and nodes["grows"].parts[-1] == 128 * nodes["grows"].parts[0]
        assert set(nodes["flat"].parts) == {24.0} and nodes["flat"].counts == [8] * PARTS and nodes["flat"].ran == 64
        assert nodes["video"].held == 64 and not any(nodes["video"].counts)     # a row a cache held has no place along the range
        unprobed = 63900.0 - sum(2.0 ** (r // 8) + 3.0 for r in range(64))      # from the begin to the last progress
        assert sum(b.unprobed for b in led.view().buckets) == pytest.approx(unprobed) == led.view().walks[0].unprobed

    led = Ledger()
    for t, lane in enumerate(("window", "clip", "window")):
        led.event(event("begin", float(t), row=0, length=4, lane=lane))
    assert [w.t0 for w in led.view().walks] == [1.0, 2.0]       # oldest first across lanes: a walk begun again takes no earlier walk's place

    led = Ledger(walks=2)
    for t, lane in enumerate(("clip", "window", "window", "window")):
        led.event(event("begin", float(t), row=0, length=9, lane=lane))
        led.event(event("progress", t + 0.5, row=1, length=9, lane=lane))
    assert [(w.lane, w.t0) for w in led.view().walks] == [("clip", 0.0), ("window", 3.0)]      # a walk under way is not dropped for another lane's


def test_a_view_is_the_readers_to_hold_while_another_thread_feeds():
    events = [event("begin", 0.0, row=0, length=4000)]
    for r in range(4000):
        events += [event("run", r * 0.01, 5.0, "node", row=r), event("progress", r * 0.01 + 0.009, row=r + 1, length=4000)]
    led, alone = Ledger(), Ledger()
    feeder = threading.Thread(target=lambda: [led.event(ev) for ev in events])
    feeder.start()
    early = led.view()
    kept = copy.deepcopy(early)
    while feeder.is_alive():
        led.view()
    feeder.join()
    for ev in events:
        alone.event(ev)
    assert led.view() == alone.view() and early == kept and led.view().walks[0].done == 4000


def test_the_queue_is_bounded_with_no_reader_whether_events_or_samples_feed_it(capsys):
    for feed in (lambda led, i: led.sample("late", 1.0, i * 0.1), lambda led, i: led.event(event("slot", i * 0.1, 1.0, "walked"))):
        led = Ledger()
        for i in range(3 * BACKLOG):
            feed(led, i)
            assert len(led._q) <= BACKLOG + 1
        assert not capsys.readouterr().err
        led.event(event("progress", 3 * BACKLOG * 0.1, row=1, length=1, facts={"memo": {}}))     # an event the bookkeeping fails on is the emitter's to survive
        for i in range(BACKLOG + 1):
            feed(led, i)
        assert "KeyError" in capsys.readouterr().err and len(led._q) <= BACKLOG + 1 and led.view().buckets

    class Raises:       # a watch's fault is neither the emitter's nor a reader's, and is said once
        back, final, copy, clock = (lambda self, width: 0), (lambda self, wid: True), (lambda self: self), (lambda self, view: None)

        def settled(self, view, upto):
            raise RuntimeError("the watch's")

    led = Ledger(watch=Raises())
    for i in range(2 * BACKLOG):
        led.event(event("slot", i * 0.1, 1.0, "walked"))
    view, err = led.view(), capsys.readouterr().err
    assert err.count("raised in settled") == 1 and "not kept" not in err and view.found is None and view.buckets


def test_the_ledger_says_what_a_walk_over_a_cut_in_time_spent(monkeypatch):
    """Every cost set here, on clocks handed in and with the worker's turns taken on this thread:
    the ledger's runs and ms of each node, in its walks and in its buckets, its wait, its unprobed
    time and its stores are what the window, the clip and a leg for each period spent and hold."""
    wall, cpu, spent, turns = [100.0], [0.0], defaultdict(lambda: [0, 0.0, 0.0]), 0
    monkeypatch.setattr("sieve_player.stream.time", SimpleNamespace(perf_counter=lambda: wall[0], thread_time=lambda: cpu[0]))
    cost = {"gray": (2.0, 1.0), "period": (1.0, 1.0), "above": (3.0, 0.5), "below": (4.0, 2.0)}     # a run's or a step's (wall ms, CPU ms)

    def took(nid):
        wall[0], cpu[0] = wall[0] + cost[nid][0] / 1000, cpu[0] + cost[nid][1] / 1000
        spent[nid] = [spent[nid][0] + 1, spent[nid][1] + cost[nid][0], spent[nid][2] + cost[nid][0] - cost[nid][1]]

    def frame(name, expects="gray", **more):
        def run(frames, row, params):
            f = frames(row)
            took(name)
            return f[..., 0] if f.ndim == 3 else f
        return SimpleNamespace(NAME=name, KIND="frame", EXPECTS=expects, PRODUCES="gray", PARAMS={}, run=run, **more)

    def series(name):
        def step(state, row, i, params):
            took(name)
            return state, {"signal": float(row[0, 0])}
        return SimpleNamespace(NAME=name, KIND="series", EXPECTS="gray", PRODUCES="signal", PARAMS={}, step=step,
                               run=lambda s, params: {"signal": np.asarray([float(r[0, 0]) for r in s.data])})

    period = frame("period", key_params=lambda params: {}, reach_in_rows=lambda params: (0, 0),
                   cut_extents=lambda params, result, count: [{"rows": r} for r in params["rows"]])
    period.PARAMS = {"rows": {"default": []}}
    tools = {t.NAME: t for t in (frame("gray", "bgr"), period, series("above"), series("below"))}
    doc = D.from_tools([tools["gray"], tools["above"]])
    doc.add_node("period", (0, 200), {"rows": [[2, 5], [4, 8]]})
    doc.connect("gray", "period")
    doc.add_node("below", (0, 300))
    doc.connect("period", "below")
    g, led = Graph(doc, Dec(), tools), Ledger()
    g.on_event = led.event
    g.sync()
    w = Worker(g)
    for ask in (lambda: w.set_window(0, 6, by="hand"), lambda: w.walk_clip(by="hand")):
        ask()
        while True:
            with w._cv:
                turn = w._turn()
            if turn is None:
                break
            for job, act in turn[1]:
                g.serving(turn[0], job.name)
                act()
            wall[0], turns = wall[0] + 0.007, turns + 1      # 7 ms after each turn that no span covers
    view = led.view()
    in_walks, in_buckets = defaultdict(lambda: [0, 0.0]), defaultdict(float)
    for wk in view.walks:
        for nid, n in wk.nodes.items():
            for under, t in n.runs.items():
                if under.kind in ("run", "step"):
                    in_walks[nid] = [in_walks[nid][0] + t.count, in_walks[nid][1] + t.ms]
    for b in view.buckets:
        for by in b.ms.values():
            for nid, ms in by.items():
                in_buckets[nid] += ms
    assert set(spent) == set(cost) and len({wk.cut for wk in view.walks}) == 3       # each lane's own range and both periods
    for nid, (n, ms, _) in spent.items():
        assert (n, pytest.approx(ms)) == tuple(in_walks[nid]) and in_buckets[nid] == pytest.approx(ms), nid
    waited = sum(off for _, _, off in spent.values())
    assert sum(wk.wait for wk in view.walks) == pytest.approx(waited) == pytest.approx(sum(b.wait for b in view.buckets))
    between = 7.0 * (turns - len(view.walks))       # what passes after a walk's last row is no walk's
    assert sum(wk.unprobed for wk in view.walks) == pytest.approx(between) == pytest.approx(sum(b.unprobed for b in view.buckets))
    held = {"memo": g.memo.bytes, "window stack": w._win.bytes, "clip stack": w._clip.bytes,
            "window cut stack": w._window_legs.walk.bytes, "clip cut stack": w._clip_legs.walk.bytes}
    assert {s: stores_at(view)[s][0] for s in held} == held and held["window cut stack"] and held["clip cut stack"]
    stats = Stats(g)
    for cut, row in ((None, 3), (("period", 2, 5), 1), (None, 6)):
        g.serving("walk", "window")
        g.inside(cut)
        wall[0] += 1.0
        g.progress(row, 6)
    assert stats.snapshot()["walk_rows_s"] == pytest.approx(1.5)        # the bench's rate is of the window's own range: a leg's row counts are not its rows
