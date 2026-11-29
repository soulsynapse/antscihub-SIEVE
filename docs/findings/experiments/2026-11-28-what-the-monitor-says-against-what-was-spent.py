"""What the ledger and the catalogue say of a walk whose every cost was set here, against that cost.

The stream's clocks are handed in, so a tool's run takes the wall and CPU ms written beside it and
nothing else takes any. The worker's turns are taken on this thread, over a document with a cut in
time under a frame node and a series node either side of it: the window's walk, the clip's, a leg
for each period, the legs again with one period held, and the legs again after a param below the
cut is edited. Each tool run is written down as it is made, with the lane the stream had it in;
the ledger is fed the same events the monitor is and its view is read against that.

Run from the repo root: .venv/Scripts/python.exe -X utf8 docs/findings/experiments/2026-11-28-what-the-monitor-says-against-what-was-spent.py
"""
import os
import sys
import threading
from collections import defaultdict
from types import SimpleNamespace as Tool

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.getcwd())

import numpy as np  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from sieve_player import document as D  # noqa: E402
from sieve_player import stream  # noqa: E402
from sieve_player.catalogue import Log, stores_at  # noqa: E402
from sieve_player.graph import Graph  # noqa: E402
from sieve_player.ledger import Ledger  # noqa: E402
from sieve_player.report import report  # noqa: E402
from sieve_player.walk import HeldCut, period_keys  # noqa: E402
from sieve_player.worker import Worker  # noqa: E402
from tests.test_graph import Dec  # noqa: E402

app = QApplication.instance() or QApplication([])
wall, cpu = [100.0], [0.0]
stream.time = Tool(perf_counter=lambda: wall[0], thread_time=lambda: cpu[0])
COST = {"gray": (2.0, 1.0), "period": (1.0, 1.0), "above": (3.0, 0.5), "below": (4.0, 2.0)}      # node's tool -> (wall ms, CPU ms) a run or a step
WHOLE = {"above": (5.0, 5.0), "below": (7.0, 1.0)}                                               # the same of a series tool's run over its rows
spent = []      # (node, lane, kind, wall ms, CPU ms) of each run made, in order


def took(nid, kind, cost):
    wall[0] += cost[0] / 1000
    cpu[0] += cost[1] / 1000
    spent.append((nid, g.stream.lane, kind, *cost))


def frame(name, expects="gray", **more):
    def run(frames, row, params):
        f = frames(row)
        took(name, "run", COST[name])
        return f[..., 0] if f.ndim == 3 else f
    return Tool(NAME=name, KIND="frame", EXPECTS=expects, PRODUCES="gray", PARAMS={"k": {"default": 1}}, run=run, **more)


def series(name):
    def step(state, row, i, params):
        took(doc_id[name], "step", COST[name])
        return state, {"signal": float(row[0, 0]) + params.get("k", 1)}

    def run(s, params):
        took(doc_id[name], "run", WHOLE[name])
        return {"signal": np.asarray([float(r[0, 0]) for r in s.data]) + params.get("k", 1)}
    return Tool(NAME=name, KIND="series", EXPECTS="gray", PRODUCES="signal", PARAMS={"k": {"default": 1}}, run=run, step=step)


gray = frame("gray", "bgr")
period = frame("period", key_params=lambda params: {}, reach_in_rows=lambda params: (0, 0),
               cut_extents=lambda params, result, count: [{"rows": r} for r in params["rows"]])
period.PARAMS = {"rows": {"default": []}}
tools = {t.NAME: t for t in (gray, period, series("above"), series("below"))}
doc = D.from_tools([gray, tools["above"]])
doc.add_node("period", (0, 200), {"rows": [[2, 5], [4, 8]]})
doc.connect("gray", "period")
doc.add_node("below", (0, 300))
doc.connect("period", "below")
doc_id = {"above": "above", "below": "below"}
g = Graph(doc, Dec(), tools)
led = Ledger(watch=Log())
g.on_event = led.event
g.sync()
w = Worker(g)
told = defaultdict(list)
w.walked.connect(lambda done, n: told["window"].append((done, n)))
w.clipWalked.connect(lambda done, n: told["clip"].append((done, n)))
w.periodWalked.connect(lambda *t: told["period"].append(t))
acts = []


def turned(act):
    """The worker's turns taken here until it rests, under the worker's name; 7 ms pass between
    two that no span covers. Then the GUI thread's, under this thread's own: a slot of 5 ms, a paint
    of 3 ms and a timer that fired 40 ms late."""
    before = len(spent)
    me = threading.current_thread()
    mine, me.name = me.name, "worker"
    while True:
        with w._cv:
            turn = w._turn()
        if turn is None:
            break
        for job, step in turn[1]:
            g.serving(turn[0], job.name)
            step()
        wall[0] += 0.007
    me.name = mine
    for kind, name, ms in (("slot", "walked", 5.0), ("paint", "plot", 3.0)):
        with g.stream.turn(kind, name):
            wall[0] += ms / 1000
    led.sample("late", 40.0, wall[0])
    acts.append((act, before, len(spent)))


w.set_window(0, 6, by=stream.HAND)
turned("the window's six rows")
w.walk_clip(by=stream.HAND)
turned("the clip's ten rows and a leg for each period")
q = g.snapshot()
(timed,) = q.timed
w.give_periods({("period", (2, 5)): HeldCut(period_keys(q.of(timed)), True, {}, None)})
w.walk_clip(by=stream.HAND)
turned("the clip again, the first period held")
doc.node("below").params["k"] = 2
g.sync()
w.give_periods({})
w.recut()
turned("a param below the cut edited, the legs again")
view = led.view()


def total(rows):
    out = defaultdict(lambda: [0, 0.0, 0.0])
    for nid, lane, kind, ms, cpu_ms in rows:
        for key in ((nid, None), (nid, lane)):
            out[key][0] += 1
            out[key][1] += ms
            out[key][2] += cpu_ms
    return out


print("== what each act spent, by the runs written down")
for act, a, b in acts:
    by = total(spent[a:b])
    print(f"  {act}: " + ", ".join(f"{nid} {n}x {ms:g} ms" for (nid, lane), (n, ms, _) in sorted(by.items(), key=str) if lane is None))

print("\n== the walks the ledger has, against what the worker told")
for wk in view.walks:
    nodes = {nid: (sum(t.count for t in n.runs.values()), round(sum(t.ms for t in n.runs.values()), 3)) for nid, n in wk.nodes.items()}
    print(f"  lane {wk.lane} rows {wk.start}+{wk.length} done {wk.done} replanned {wk.replanned} unprobed {wk.unprobed:g} wait {wk.wait:g}: {nodes}")
print("  told:", dict(told))

print("\n== each node: spent against the ledger's walks and the ledger's buckets")
truth, wrong = total(spent), 0
in_walks, in_buckets = defaultdict(lambda: [0, 0.0]), defaultdict(float)
for wk in view.walks:
    for nid, n in wk.nodes.items():
        for under, t in n.runs.items():
            if under.kind in ("run", "step"):
                in_walks[nid][0] += t.count
                in_walks[nid][1] += t.ms
for b in view.buckets:
    for thread, by in b.ms.items():
        for nid, ms in by.items():
            in_buckets[nid] += ms
for nid in ("gray", "period", "above", "below"):
    n, ms, _ = truth[(nid, None)]
    ok = (n, round(ms, 6)) == (in_walks[nid][0], round(in_walks[nid][1], 6)) and round(ms, 6) == round(in_buckets[nid], 6)
    wrong += not ok
    print(f"  {nid}: spent {n}x {ms:g} ms; walks {in_walks[nid][0]}x {in_walks[nid][1]:g} ms; buckets {in_buckets[nid]:g} ms  {'' if ok else '<-- differs'}")

print("\n== time no span covers")
print(f"  the ledger's buckets say {sum(b.unprobed for b in view.buckets):g} ms unprobed, its walks {sum(wk.unprobed for wk in view.walks):g} ms")
print(f"  wall less CPU of the tool runs spent: {sum(r[3] - r[4] for r in spent):g} ms; the walks' wait {sum(wk.wait for wk in view.walks):g} ms, the buckets' {sum(b.wait for b in view.buckets):g} ms")

print("\n== the stores, against what is held")
held = {"memo": g.memo.bytes, "window stack": w._win.bytes, "clip stack": w._clip.bytes,
        "window cut stack": w._window_legs.walk.bytes, "clip cut stack": w._clip_legs.walk.bytes}
said = {s: b for s, (b, _) in stores_at(view).items()}
for store, b in held.items():
    wrong += said.get(store) != b
    print(f"  {store}: held {b} bytes, said {said.get(store)}  {'' if said.get(store) == b else '<-- differs'}")

print("\n== what the catalogue found")
found = view.found
print("  entries:", list(found.entries) if found is not None else None)
print("\n== the report")
try:
    print(report(list(found.entries.values()), view))
except Exception as exc:
    print("  the report raised:", type(exc).__name__, exc)
print("\n== the time view's table, of the last walk with a row done")
print("== the GUI thread, against the turns taken")
turns, calls = defaultdict(float), defaultdict(int)
for b in view.buckets:
    for name, ms in b.turns.items():
        turns[name] += ms
    for name, n in b.calls.items():
        calls[name] += n
for name, ms in (("slot walked", 5.0), ("paint plot", 3.0)):
    ok = (round(turns[name], 6), calls[name]) == (ms * len(acts), len(acts))
    wrong += not ok
    print(f"  {name}: taken {len(acts)}x {ms * len(acts):g} ms, said {calls[name]}x {turns[name]:g} ms  {'' if ok else '<-- differs'}")
late = max(b.late for b in view.buckets)
wrong += late != 40.0
print(f"  the worst lateness sampled 40 ms, said {late:g}")

from sieve_player.dev.timeview import Table  # noqa: E402

table = Table()
table.refresh(Tool(walk=max((x for x in view.walks if x.done), key=lambda x: x.t1), view=view, nodes={}, rate_of=lambda walk: None, marked=frozenset()))
for line in table.lines:
    print("  " + "  ".join(f"{cell:<14}" for cell in line[:2]))
print(f"\n{wrong} figure(s) that differ")
