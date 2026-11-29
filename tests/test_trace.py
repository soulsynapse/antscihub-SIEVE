"""The dump: what a recorder derives, derived from the file and not from memory."""
import json
from collections import Counter
from types import SimpleNamespace

from sieve_player import document as D
from sieve_player.graph import Graph
from sieve_player.stats import Stats
from sieve_player.stream import Event
from sieve_player.trace import FIELDS, Dump, read_dump, to_trace, totals
from tests.test_graph import TOOLS, Dec, add, gray


def walk(g, rows):
    for r in rows:
        g.compute("add", r)
        g.progress(r + 1, len(rows))


def dump_of(tmp_path):
    """Two walks of six rows with a param change between them, over a memo too small to hold one
    walk, so the second recomputes and redecodes; one more read of row 0 at the end."""
    doc = D.from_tools([gray, add])
    g = Graph(doc, Dec(), TOOLS, memo_bytes=200)
    Stats(g)
    dump = Dump(g, tmp_path / "d.jsonl")
    g.sync()
    walk(g, range(6))
    doc.node("add").params["k"] = 2
    g.sync()
    walk(g, range(6))
    g.compute("video", 0)
    dump.close()
    assert g.on_event is not None and g.on_event.__self__.__class__ is Stats     # the chain restored
    return g, dump.path


def test_a_recorder_derives_from_the_file(tmp_path):
    g, path = dump_of(tmp_path)
    header, events, samples = read_dump(path)
    assert header["path"] == "fake.mp4" and header["count"] == 10 and header["memo_bytes"] == 200 and "keys" in header["fields"]
    reads = Counter(ev.row for ev in events if ev.node == "video" and ev.kind != "cache")
    assert reads[0] >= 2 and all(n >= 1 for n in reads.values())                       # redecodes: one row read uncached twice
    runs = Counter((ev.key, ev.row) for ev in events if ev.kind == "run")
    assert any(n == 2 and k == g.key("gray") for (k, _), n in runs.items())           # recomputes: one key and row run twice
    b0, b1 = (i for i, ev in enumerate(events) if ev.kind == "sync")
    assert [n for n in events[b1].keys if events[b1].keys[n] != events[b0].keys[n]] == ["add"]

    def means(evs):
        by = {}
        for ev in evs:
            if ev.kind == "run":
                by.setdefault(ev.node, []).append(ev.ms)
        return {n: sum(v) / len(v) for n, v in by.items()}
    before, after = means(events[b0:b1]), means(events[b1:])
    assert set(before) == set(after) == {"gray", "add"} and all(v >= 0 for v in after.values())   # what the change cost, per node
    progress = [ev for ev in events if ev.kind == "progress"]
    assert [ev.row for ev in progress] == list(range(1, 7)) * 2 and {ev.length for ev in progress} == {6}
    (t0, r0), (t1, r1) = (progress[0].t, progress[0].row), (progress[5].t, progress[5].row)
    assert (r1 - r0) / (t1 - t0) > 0                                                   # the walk's rate
    batches = [ev for ev in events if ev.kind == "dump"]
    assert batches and all(ev.node == ev.thread == "dump" and ev.ms >= 0 and ev.bytes > 0 for ev in batches)   # the writer's own cost
    assert all(ev.thread == "MainThread" and ev.serves is None for ev in events if ev.kind != "dump")
    assert [s["t"] for s in samples] == [ev.t for ev in progress] and all(s["sample"] == "rss" and s["value"] > 1 << 20 for s in samples)


def test_the_trace_has_a_timestamp_duration_and_thread_on_every_event(tmp_path):
    g, path = dump_of(tmp_path)
    doc = json.loads(json.dumps(to_trace(path, tmp_path / "t.json")))
    spans = [e for e in doc["traceEvents"] if e["ph"] == "X"]
    assert spans and all({"ts", "dur", "tid"} <= set(e) for e in spans)
    assert {e["name"] for e in doc["traceEvents"] if e["ph"] == "M"} == {"thread_name"}
    assert sum(e["ph"] == "C" and e["name"] == "rss" for e in doc["traceEvents"]) == 12
    _, events, _ = read_dump(path)
    total = totals(events)
    first = {ev.node: ev for ev in events if ev.row == 0 and ev.kind in ("run", "decode")}
    assert total[id(first["add"])] >= first["add"].ms + total[id(first["gray"])]           # a run's total holds its reads
    assert total[id(first["video"])] == first["video"].ms                                 # a read opens nothing
    read, cancelled = (Event(**{f: None for f in FIELDS} | {"kind": k, "ms": 1.0, "t": t, "thread": "w"}) for k, t in (("decode", 1.0), ("cancel", 0.0)))
    assert totals([read, cancelled])[id(cancelled)] == 2.0                                # a cancelled run is a span too


def test_two_threads_and_either_install_order_write_one_whole_dump(tmp_path):
    """The worker and the GUI thread both emit; every line reads back whole. Stats installed after
    the dump still passes events on to it, and a close under a thread mid-walk drops that event
    without raising."""
    import threading
    g = Graph(D.from_tools([gray, add]), Dec(), TOOLS)
    dump = Dump(g, tmp_path / "d.jsonl")
    stats = Stats(g)
    ts = [threading.Thread(target=walk, args=(g, range(10))) for _ in range(3)]
    [t.start() for t in ts], [t.join() for t in ts]
    for _ in range(50):
        g.sync()
    t = threading.Thread(target=walk, args=(g, range(10)))
    t.start()
    dump.close()
    t.join()
    header, events, _ = read_dump(dump.path)
    queued = len(dump._buf)
    dump.event(events[0])
    assert len(dump._buf) == queued     # dropped, not queued for a writer that has gone
    assert header["count"] == 10 and sum(ev.kind == "sync" for ev in events) == 50
    assert 30 <= sum(ev.kind == "progress" for ev in events) <= 40 and stats.snapshot()["nodes"]["add"]["n"] >= 10   # the memo dedups the three walks
    (tmp_path / "empty.jsonl").write_bytes(b"")
    assert read_dump(tmp_path / "empty.jsonl") == ({}, [], [])


def test_a_dump_cut_mid_line_reads_to_the_line_before(tmp_path):
    _, path = dump_of(tmp_path)
    _, whole, samples = read_dump(path)
    data = path.read_bytes()
    path.write_bytes(data[: data.rfind(b"\n", 0, -1) + 8])     # a crash: the last line half written
    _, cut, cut_samples = read_dump(path)
    assert cut == whole[:-1] and cut_samples == samples


def test_the_window_samples_how_late_its_timer_fired_while_a_dump_is_attached(tmp_path, monkeypatch):
    """The timer's firings are made here at times handed in: on time, early, and 250 ms after it was due."""
    from PySide6.QtWidgets import QApplication
    from sieve_player.window import Lateness
    QApplication.instance() or QApplication([])
    now = [0.0]
    monkeypatch.setattr("sieve_player.window.time", SimpleNamespace(perf_counter=lambda: now[0]))
    g = Graph(D.from_tools([gray, add]), Dec(), TOOLS)
    dump = Dump(g, tmp_path / "d.jsonl")
    late = Lateness(dump.sample, interval_ms=20)
    late.stop()
    for at in (1.0, 1.02, 1.03, 1.3):
        now[0] = at
        late._fired()
    dump.close()
    _, _, samples = read_dump(dump.path)
    assert [(round(s["value"]), s["t"]) for s in samples if s["sample"] == "late"] == [(0, 1.02), (0, 1.03), (250, 1.3)]


def test_the_window_attaches_a_ledger_that_holds_the_gui_threads_slots_and_paints(tmp_path):
    import threading

    import numpy as np
    from tests.test_plot import PlayerWindow, QApplication, clip, series, settle
    from tools import gray as gray_tool
    QApplication.instance() or QApplication([])
    head = series("head", lambda v: np.arange(len(v), dtype=np.float64))
    D.save(D.from_tools([gray_tool, head], clip(tmp_path / "v.avi")), tmp_path / "doc.json")
    win = PlayerWindow(str(tmp_path / "doc.json"), "t", [gray_tool, head])
    win.resize(900, 600)
    win.show()
    settle(win, "head")
    events, ledger = [], win.graph.on_event
    win.graph.on_event = lambda ev: (events.append(ev), ledger(ev))
    win.worker.invalidate()                                     # the window walked again, every signal of a walk fired under the tap
    win.results = {}
    settle(win, "head")
    win.plot.grab()
    QApplication.processEvents()
    turns = {(ev.kind, ev.node) for ev in events if ev.kind in ("slot", "paint")}
    assert {("slot", "walked"), ("slot", "seriesReady"), ("slot", "densityReady"), ("paint", "plot")} <= turns
    assert {ev.thread for ev in events if ev.kind in ("slot", "paint")} == {threading.main_thread().name}
    assert threading.main_thread().name not in {ev.thread for ev in events if ev.kind in ("run", "decode", "progress")}
    view = win.ledger.view()
    assert {"slot walked", "slot seriesReady", "paint plot"} <= {name for b in view.buckets for name in b.turns}
    assert view.walks[-1].lane == "window" and view.walks[-1].plan["walk"] == "gray"
    win.close()
    assert win.ledger is None
