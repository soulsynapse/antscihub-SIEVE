"""Twelve ways the monitor said what was not so, or said nothing, each driven and printed.

A second reader was set against the monitor with one question, where does it lie and where is it
blind, and these are its scripts as it left them, put end to end: hand-built event streams into a
Ledger watched by a Log first, then a real Graph and Worker on handed-in clocks with the worker's
turns taken on this thread. The finding beside this file says what each section showed before the
change it was filed with and what it shows after.

Run from the repo root: .venv/Scripts/python.exe -X utf8 docs/findings/experiments/2026-11-28-where-the-monitor-lied-or-was-blind.py
"""
# ruff: noqa
# ---- s
import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.getcwd())
from sieve_player.stream import Event
from sieve_player.ledger import Ledger
from sieve_player.catalogue import Log, asked_of, with_legs, needs

CUT = [None]

def ev(kind, t, node=None, row=None, key=None, ms=0.0, cpu=None, thread="worker", length=None, keys=None, reader=None,
       demand=None, asked=None, lane=None, facts=None, nbytes=0):
    return Event(node, row, key, kind, nbytes, ms, t, thread, ms if cpu is None else cpu, "walk", length, keys, reader, demand, asked, lane, facts, None, CUT[0] if lane is not None else None)

def node(kind="frame", reads=None, steps=False):
    return {"kind": kind, "fed": True, "static": False, "served": False, "steps": steps, "whole_by": None, "reads": reads or {}}

def plan(walk="A", chain=("S",), nodes=None):
    return {"nodes": nodes or {"video": node(), "A": node(reads={"in": "video"}), "P": node(reads={"in": "A"}), "S": node("series", {"in": "A"}, True),
                               "T": node("series", {"in": "P"}), "U": node("series", {"in": "T"})},
            "chain": list(chain), "walk": walk, "shown": "A", "over": None, "pinned": [], "selected": None}

KEYS = {"video": "kv", "A": "ka", "P": "kp", "S": "ks", "T": "kt", "U": "ku"}

class L:
    def __init__(self, **kw):
        self.led = Ledger(watch=Log(), **kw)
        self.t = 100.0
        self.e(ev("wake", self.t))
        self.e(ev("sync", self.t, keys=dict(KEYS), facts=plan()))
    def e(self, x):
        self.led.event(x)
    def walk(self, lane, start, n, cut=None, by="hand", per=None, row_ms=2.0, seeks=0, hits=None, slot=None, demand="walk", asked=None, gap=0.0, stack=None, refold=False):
        """A walk of n rows; per: {node: (kind, ms)} spans each row."""
        per = per or {"A": ("run", row_ms)}
        CUT[0] = tuple(cut) if cut else None
        self.e(ev("begin", self.t, row=start, length=n, lane=lane, facts={"by": by} | ({"refold": True} if refold else {})))
        for i in range(n):
            for nid, (kind, ms) in per.items():
                k = "seek" if (nid == "video" and i < seeks) else kind
                self.e(ev(k, self.t, nid, start + i, KEYS.get(nid), ms, lane=lane, demand=demand, asked=asked or nid, nbytes=100))
                self.t += ms / 1000
            if slot:
                self.e(ev("slot", self.t, slot, ms=0.2, thread="MainThread"))
            self.t += gap
            self.e(ev("progress", self.t, row=i + 1, length=n, lane=lane,
                      facts={"hits": hits or {}, "fold_hits": {}, "memo": {"bytes": 0, "limit": 1000}, "caches": {}} | ({"stack": {"bytes": stack, "limit": 10**9}} if stack is not None else {})))
    def quiet(self, s):
        self.t += s
        self.e(ev("rest", self.t)); self.t += 0.001; self.e(ev("wake", self.t))
    def view(self):
        return self.led.view()
# ---- f
def show(tag, v):
    print(tag, {k: e.holds for k, e in v.found.entries.items()}, "checked", sorted(v.found.checked))

print("=== F: a signal a row over a leg; the plan's walked node A held by the memo, the leg's walked node P runs every row")
for walked in ("A", "P"):
    l = L()
    l.led.event(ev("sync", l.t, keys=dict(KEYS), facts=plan(walk=walked)))
    l.walk("window", 0, 400, cut=("P", 0, 400), per={"P": ("run", 0.5)}, hits={"A": 1}, slot="periodWalked")
    l.quiet(20); l.led.end()
    show(f"  plan.walk={walked}:", l.view())

print("=== G: seeks found in the window's own range, then the plot shows another node and the window refolds")
l = L()
l.walk("window", 0, 100, per={"video": ("decode", 1.0), "A": ("run", 1.0)}, seeks=5)
l.quiet(20)
show("  after the own range:", l.view())
l.walk("window", 0, 100, per={"A": ("fold", 0.2)}, demand="fold", asked="A", refold=True)
l.quiet(20)
show("  after a refold:", l.view())

print("=== E: 70 cuts on the clip lane, walks=64")
l = L()
def round_(ms):
    l.walk("clip", 0, 700, per={"A": ("run", 1.0)})
    for c in range(70):
        l.walk("clip", c * 10, 10, cut=("P", c * 10, c * 10 + 10), by="asked", per={"P": ("run", ms), "video": ("decode", 1.0)}, seeks=(5 if c == 0 else 0))
        l.quiet(0.6)
    l.quiet(20)
l.walk("window", 0, 50, per={"A": ("run", 1.0)})
round_(1.0)
v = l.view()
show("  after round 1:", v)
print("  walks held", len(v.walks), "own-range walks held:", [(w.lane, w.start, w.length) for w in v.walks if w.cut is None])
print("  asked_of lanes:", {s: [n.lane for n in ns] for s, ns in asked_of(v).items()})
print("  baselines of cuts kept:", sum(1 for k in l.led._watch._baselines if k[1] is not None), "of 70")
round_(5.0)     # every leg five times slower
v = l.view()
show("  after round 2, each leg 5x slower:", v)
print("  with_legs of the last walk: own", with_legs(v, len(v.walks) - 1)[0])
l2 = L(walks=4096)
l = l2
l.walk("window", 0, 50, per={"A": ("run", 1.0)})
round_(1.0); round_(5.0)
show("  the same stream, walks=4096:", l.view())
# ---- p2
def leg(l, t_ms, u_ms):
    l.walk("clip", 0, 100, cut=("P", 0, 100), per={"P": ("run", 1.0)})
    for nid, ms in (("T", t_ms), ("U", u_ms)):
        l.e(ev("run", l.t, nid, 99, KEYS[nid], ms, lane="clip", demand="walk", asked=nid))
        l.t += ms / 1000
    l.quiet(20)
for t_ms, u3 in ((10.0, 5000.0), (2000.0, 5000.0), (10.0, 30000.0)):
    l = L()
    leg(l, t_ms, 1000.0); leg(l, t_ms, 1000.0); leg(l, t_ms, u3)
    l.led.end()
    v = l.view()
    print(f"  T's run {t_ms:g} ms; U's run 1000, 1000, then {u3:g} ms:", {k: e.holds for k, e in v.found.entries.items()},
          "baseline holds:", sorted(l.led._watch._baselines[("clip", ("P", 0, 100), False)].ms))
# ---- p
from sieve_player.ledger import row_cost
from sieve_player.catalogue import realtime_multiple, rows, stalls
from types import SimpleNamespace as Tool
def show(tag, v):
    print(tag, {k: e.holds for k, e in v.found.entries.items()})

print("=== P: a clip leg whose chain runs once after its last row: T then U, each a whole run")
def leg(l, t_ms, u_ms):
    l.walk("clip", 0, 100, cut=("P", 0, 100), per={"P": ("run", 1.0)})
    for nid, ms in (("T", t_ms), ("U", u_ms)):
        l.e(ev("run", l.t, nid, 99, KEYS[nid], ms, lane="clip", demand="walk", asked=nid))
        l.t += ms / 1000
    l.quiet(20)
for t_ms in (10.0, 2000.0):
    l = L()
    leg(l, t_ms, 1000.0); leg(l, t_ms, 1000.0); leg(l, t_ms, 30000.0)
    l.led.end()
    v = l.view()
    show(f"  T's run {t_ms:g} ms; U's run 1000, 1000, then 30000 ms:", v)
    print("    the last walk's record holds U:", round(sum(r.ms for r in v.walks[-1].nodes["U"].runs.values())), "ms")

print("=== row_cost of a series node under a cut, run whole (not in the whole plan's chain)")
l = L()
leg(l, 200.0, 50.0)
print("  row_cost T:", row_cost(l.view().walks, "T", "kt"), " plan chain:", l.view().walks[-1].plan["chain"])

print("=== a display request that never returns, every walk done")
l = L()
l.walk("window", 0, 50)
l.e(ev("progress", l.t, row=50, length=50, lane="window", facts={}))
for s in range(1, 30):
    l.led.sample("still_out", {"worker": ["A", l.t, s * 1000.0, 0.0]}, l.t + s)
v = l.view()
print("  now - last event:", v.now - l.t, "no_row_since:", v.no_row_since, "still_out:", v.still_out, "entries:", list(v.found.entries))

print("=== Table's 'if free' and the stores panel's 'again'")
from PySide6.QtWidgets import QApplication
app = QApplication.instance() or QApplication([])
from sieve_player.dev.timeview import Table, StoresPanel
l = L()
for r in range(60):
    l.e(ev("evict", l.t, None, r, "ka", nbytes=100))
l.walk("window", 0, 100, per={"A": ("run", 2.0)}, gap=0.002, stack=1000)
l.walk("window", 0, 10, cut=("P", 0, 10), by="asked", per={"P": ("run", 30.0)}, gap=0.010, stack=10)
v = l.view()
w = max((w for w in v.walks if w.done), key=lambda w: w.t1)
rate = realtime_multiple(w, 30.0)
table = Table()
table.refresh(Tool(walk=w, view=v, nodes={}, rate_of=lambda x: realtime_multiple(x, 30.0), marked=frozenset()))
for line in table.lines:
    print("   ", line)
own = v.walks[0]
print("  the walk the window shows:", w.cut, "its rate", round(rate, 3), "x; the own range's rate", round(realtime_multiple(own, 30.0), 3), "x; own range free of A:", round(realtime_multiple(own, 30.0) * rows(own)["A"].free, 3))
print("  own range ran again:", own.recomputed)
sp = StoresPanel()
for ln in sp.read(Tool(view=v, walk=w)):
    print("   ", ln.name, "|", ln.value, "|", ln.note)
# ---- h
import os
import sys
import threading
from types import SimpleNamespace as Tool

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.getcwd())

import numpy as np  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from sieve_player import document as D  # noqa: E402
from sieve_player import stream  # noqa: E402
from sieve_player.catalogue import Log  # noqa: E402
from sieve_player.graph import Graph  # noqa: E402
from sieve_player.ledger import Ledger  # noqa: E402
from sieve_player.worker import Worker  # noqa: E402
from tests.test_graph import Dec  # noqa: E402

app = QApplication.instance() or QApplication([])
wall, cpu = [100.0], [0.0]
stream.time = Tool(perf_counter=lambda: wall[0], thread_time=lambda: cpu[0])
COST = {"gray": (2.0, 1.0), "period": (1.0, 1.0), "above": (3.0, 0.5), "below": (4.0, 2.0), "mid": (2.0, 2.0)}
WHOLE = {"above": (5.0, 5.0), "below": (7.0, 1.0)}


class H:
    def __init__(self, periods=((2, 5), (4, 8)), mid=False, count=None, walks=64):
        self.spent = []
        me = self

        def took(nid, kind, cost):
            wall[0] += cost[0] / 1000
            cpu[0] += cost[1] / 1000
            me.spent.append((nid, me.g.stream.lane, kind, *cost))

        def frame(name, expects="gray", **more):
            def run(frames, row, params):
                f = frames(row)
                took(name, "run", COST[name])
                return f[..., 0] if f.ndim == 3 else f
            return Tool(NAME=name, KIND="frame", EXPECTS=expects, PRODUCES="gray", PARAMS={"k": {"default": 1}}, run=run, **more)

        def series(name):
            def step(state, row, i, params):
                took(name, "step", COST[name])
                return state, {"signal": float(row[0, 0]) + params.get("k", 1)}

            def run(s, params):
                took(name, "run", WHOLE[name])
                return {"signal": np.asarray([float(r[0, 0]) for r in s.data]) + params.get("k", 1)}
            return Tool(NAME=name, KIND="series", EXPECTS="gray", PRODUCES="signal", PARAMS={"k": {"default": 1}}, run=run, step=step)

        gray = frame("gray", "bgr")
        period = frame("period", key_params=lambda params: {}, reach_in_rows=lambda params: (0, 0),
                       cut_extents=lambda params, result, count: [{"rows": r} for r in params["rows"]])
        period.PARAMS = {"rows": {"default": []}}
        midt = frame("mid")
        tools = {t.NAME: t for t in (gray, period, midt, series("above"), series("below"))}
        doc = D.from_tools([gray, tools["above"]])
        doc.add_node("period", (0, 200), {"rows": [list(r) for r in periods]})
        doc.connect("gray", "period")
        if mid:
            doc.add_node("mid", (0, 250))
            doc.connect("period", "mid")
        doc.add_node("below", (0, 300))
        doc.connect("mid" if mid else "period", "below")
        self.doc = doc
        dec = Dec()
        if count is not None:
            dec.count = count
        self.g = Graph(doc, dec, tools)
        self.led = Ledger(watch=Log(), walks=walks)
        self.g.on_event = self.led.event
        self.g.sync()
        self.w = Worker(self.g)

    def turn(self, n=None, gap=0.007):
        """Takes up to `n` worker turns (all with None); returns how many were taken."""
        me = threading.current_thread()
        mine, me.name = me.name, "worker"
        k = 0
        try:
            while n is None or k < n:
                with self.w._cv:
                    t = self.w._turn()
                if t is None:
                    break
                for job, step in t[1]:
                    self.g.serving(t[0], job.name)
                    step()
                wall[0] += gap
                k += 1
        finally:
            me.name = mine
        return k

    def as_worker(self, f):
        me = threading.current_thread()
        mine, me.name = me.name, "worker"
        try:
            return f()
        finally:
            me.name = mine

    def walks(self, view=None):
        view = view or self.led.view()
        for wk in view.walks:
            nodes = {nid: (sum(t.count for t in n.runs.values()), round(sum(t.ms for t in n.runs.values()), 3)) for nid, n in wk.nodes.items()}
            print(f"  lane {wk.lane} cut {wk.cut} rows {wk.start}+{wk.length} done {wk.done} unprobed {wk.unprobed:g}: {nodes}")
        return view
# ---- a
from sieve_player.catalogue import asked_of, stores_at, with_legs
h = H(periods=((0, 10),), count=40)
print("plan facts walk/chain:", h.g.snapshot().walk, h.g.snapshot().chain, [ (t.heads, t.chain) for t in h.g.snapshot().timed])
h.w.set_window(0, 6, by=stream.HAND)
k = h.turn(6 + 1 + 4)   # six own rows, the leg's begin, four leg rows
print("turns", k)
v = h.walks()
print("-- window asked again by a hand, mid-leg")
h.w.set_window(0, 6, by=stream.HAND)
h.turn(1)
v = h.walks()
print("rows by bucket:", [dict(b.rows) for b in v.buckets if b.rows])
print("stores:", stores_at(v))
print("actual: window stack", h.w._win.bytes, "leg stack", h.w._window_legs.walk.bytes)
h.turn()
v = h.walks()
print("rows total said:", sum(b.rows.get("window", 0) for b in v.buckets))
print("log baselines:", {k: (b.length, b.ms and sorted(b.ms)) for k, b in h.led._watch._baselines.items()})
h.led.end()
v = h.led.view()
print("entries:", [(k, e.holds) for k, e in v.found.entries.items()])
from sieve_player.report import report
print(report([], v))
# ---- b
from sieve_player.catalogue import asked_of, stores_at, with_legs
from sieve_player.walk import HeldCut, period_keys
print("=== B: the plot comes to show another node mid-leg (refold)")
h = H(periods=((0, 10),), count=40)
h.w.set_window(0, 6, by=stream.HAND)
h.turn(6 + 1 + 3)
h.w.watch(["gray"])
h.turn()
v = h.walks()
print("rows said:", sum(b.rows.get("window", 0) for b in v.buckets), "stores:", {k: s[0] for k, s in stores_at(v).items()}, "actual win", h.w._win.bytes, "leg", h.w._window_legs.walk.bytes)
print("asked_of:", {s: [(n.lane, n.bytes) for n in ns] for s, ns in asked_of(v).items()})

print("=== B2: leg longer than the window's done (leg rows past refold's count)")
h = H(periods=((0, 30),), count=40)
h.w.set_window(0, 4, by=stream.HAND)
k = h.turn(4 + 1 + 0)
# reach is 0, so leg = window rows; use legs reaching no further. Skip.

print("=== C: walk_clip again while a clip leg is under way")
h = H(periods=((0, 10),), count=40)
h.w.walk_clip(by=stream.HAND)
h.turn(1 + 40 + 1 + 4)
h.walks()
h.w.walk_clip(by=stream.HAND)
h.turn(2)
v = h.walks()
print("rows said:", sum(b.rows.get("clip", 0) for b in v.buckets), "true 40+4+1")

print("=== D: clip leg under way, give_periods(whole=False), the worker rests 3 s")
h = H(periods=((0, 10),), count=40)
h.w.walk_clip(by=stream.HAND)
h.turn(1 + 40 + 1 + 4)
h.w.give_periods({}, None, whole=False)
print("turns taken while not whole:", h.turn())
h.as_worker(lambda: h.g.stream.rest(True))
wall[0] += 3.0
h.w.give_periods({}, None, whole=True)
h.as_worker(lambda: h.g.stream.rest(False))
h.turn()
v = h.walks()
print("unprobed in buckets:", round(sum(b.unprobed for b in v.buckets), 1))
# ---- st
from sieve_player.catalogue import stores_at, machine
h = H(periods=((0, 10),), count=40)
h.w.set_window(0, 6, by=stream.HAND)
h.w.walk_clip(by=stream.HAND)
h.turn()
print("before the edit: said", {k: s[0] for k, s in stores_at(h.led.view()).items() if "stack" in k}, "held clip", h.w._clip.bytes, "clip cut", h.w._clip_legs.walk.bytes)
h.w.invalidate()
h.turn()
wall[0] += 5
v = h.led.view()
print("after invalidate(): said", {k: s[0] for k, s in stores_at(v).items() if "stack" in k}, "held: window", h.w._win.bytes, "window cut", h.w._window_legs.walk.bytes, "clip", h.w._clip.bytes, "clip cut", h.w._clip_legs.walk.bytes)
# ---- n
from sieve_player.catalogue import asked_of, stores_at, needs
h = H(periods=((0, 4),), mid=True, count=200)
h.w.set_window(0, 6, by=stream.HAND)
h.turn()
h.w.walk_clip(by=stream.HAND)
h.turn()
v = h.walks()
print("memo holds", h.g.memo.bytes, "of", h.g.memo.limit, "discards", h.g.memo.evictions)
print("asked_of:", {s: [(n.lane, n.bytes, n.over) for n in ns] for s, ns in asked_of(v).items()})
own = [w for w in v.walks if w.lane == "clip" and w.cut is None][-1]
for nid, node in [(n, x) for w in v.walks for n, x in w.nodes.items()]:
    pass
print("per node bytes of a result:", {(w.lane, w.cut, n): [(u.kind, r.count, r.bytes) for u, r in x.runs.items()] for w in v.walks for n, x in w.nodes.items()})
