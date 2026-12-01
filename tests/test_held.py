"""What a later session reads back of the held file and what it refuses, that a write's cost is
the runs it adds, which run a range is served from, which goes at the limit and is not said replaced, and
which nodes are said stale by the code their held results were made under, what a replace refused
or cut short leaves of the file, what two writers of one folder leave of each other's, which runs a document reaches, and what a player's save leaves in the results and its Let Go leaves held,
under `period` and under a tool that cuts by no part of a result."""
import copy
import os
import pickle
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from sieve_player import configured, cut, held, replacing, stating, theme


def test_a_held_file_reads_back_by_the_form_of_its_records_alone(tmp_path):
    path = str(tmp_path / "east.results")
    read = lambda: held.File(path).load()
    result = {"signal": np.arange(4, dtype=np.float32), "key": "k", "said": (0, 1, 2, 3), "code": {"count": "d"}}      # a tuple as long as the run is no row of it
    tables = np.empty(4, object)
    tables[:] = [np.zeros(i, [("x", "f4")]) for i in range(4)]
    held.File(path).add([held.Run(10, 4, {"count": result}, 16, (10, 14), (("blobs", "kb", tables), ("motion", "km", np.arange(4.0))), "east")])
    (run,) = read()
    assert (run.start, run.rows, run.cut, run.home) == (10, 4, (10, 14), "east")
    assert held.rows_of(run.results["count"], 4, 1, 2)["signal"].tolist() == [1.0, 2.0]
    assert held.rows_of(run.results["count"], 4, 1, 2)["said"] == (0, 1, 2, 3) and run.results["count"]["code"] == {"count": "d"}
    assert [w[:2] for w in run.walked] == [("blobs", "kb"), ("motion", "km")]
    assert [len(t) for t in run.walked[0][2]] == [0, 1, 2, 3] and run.walked[1][2].tolist() == [0.0, 1.0, 2.0, 3.0]
    with open(path, "rb") as f:
        assert pickle.load(f) == (held.VERSION,)        # nothing of the tools' code: an edited tool leaves the runs serving
        records = f.read()

    def begun_with(stamp):
        with open(path, "wb") as f:
            pickle.dump(stamp, f)
            f.write(records)
        return read()
    assert begun_with((held.VERSION + 1,)) == [] and begun_with(held.VERSION) == [] and len(begun_with((held.VERSION,))) == 1
    with open(path, "wb") as f:
        f.write(b"not a pickle")
    assert read() == [] and held.File(str(tmp_path / "absent")).load() == []
    with pytest.raises(OSError):                            # bytes that do not read may read yet: the file is left as it is
        held.File(path).add([run])
    assert open(path, "rb").read() == b"not a pickle"
    assert begun_with((held.VERSION + 1,)) == []
    held.File(path).add([run])                              # a file stamped of another form is made new
    assert len(read()) == 1


def test_a_write_pickles_the_runs_it_adds_alone_and_one_cut_short_or_refused_leaves_no_file_broken(tmp_path, monkeypatch):
    file = held.File(str(tmp_path / "east.results"))
    tables = np.empty(3, object)
    tables[:] = [np.zeros(n, [("id", "<i4")]) for n in (2, 0, 1)]
    run = lambda start, key="k", **more: held.Run(start, 3, {"track": {"signal": np.full(3, start, np.float32), "key": key, **more}}, 0)
    starts = lambda: [r.start for r in held.File(file.path).load()]
    scalars = np.empty(3, object)
    scalars[:] = [np.array(float(n)) for n in range(3)]     # arrays with no rows to concatenate
    a, b, c, d = run(0, rows=tables, scalars=scalars), run(10), run(20), run(30)
    file.add([a, b])
    for was in (a, b):
        was.results["track"]["unpicklable"] = lambda: None  # a second pickling of a run the file has would raise
    file.add([c])                                           # added behind
    file.drop({held.place(b)})                              # the file made again of the others' bytes
    never = run(40, long=np.zeros(1 << 17), fn=lambda: None)      # long enough that pickle writes it before it meets what it refuses
    size = os.path.getsize(file.path)
    assert file.add([d, never]) == [never] and starts() == [0, 20, 30]
    kept = held.File(file.path).load()
    first = kept[0].results["track"]["rows"]
    assert [len(t) for t in first] == [2, 0, 1] and first[0].dtype == tables[0].dtype
    assert [float(x) for x in kept[0].results["track"]["scalars"]] == [0.0, 1.0, 2.0]
    whole = os.path.getsize(file.path)
    assert whole > size
    with open(file.path, "r+b") as f:
        f.truncate(whole - 4)                               # a write cut short in its last record
    assert starts() == [0, 20]
    file.add([d])
    assert starts() == [0, 20, 30] and os.path.getsize(file.path) == whole     # written over what was cut short, not behind it
    was, tries = Path(file.path).read_bytes(), []

    def refused(part, path):
        tries.append(path)
        raise PermissionError(13, "Access is denied")

    with monkeypatch.context() as patched:
        patched.setattr(replacing, "WAITS", (0, 0))
        patched.setattr(os, "replace", refused)
        with pytest.raises(PermissionError):
            file.drop({held.place(d)})                      # the file made again, its replace refused after every wait
    assert len(tries) == 3 and Path(file.path).read_bytes() == was and not os.path.exists(f"{file.path}.part") and not os.path.exists(f"{file.path}.lock")
    file.drop({held.place(d)})
    assert starts() == [0, 20]
    again = [run(20) for _ in range(3)]                     # of a place the file has: each stands in for the one before
    for r in again:
        file.add([r])
    assert starts() == [0, 20] and held.File(file.path).load()[1].results["track"]["signal"].tolist() == [20.0] * 3
    assert os.path.getsize(file.path) < whole               # and the file is made again of those that stand, not grown by each


def test_two_writers_of_a_documents_results_add_and_take_out_by_name_and_neither_loses_the_others(tmp_path):
    def run(start, of, key="k"):
        return held.Run(start, 2, {"count": {"signal": np.arange(2.0), "key": key}}, 16, None, None, of)

    def left():
        return sorted((r.home, r.start, r.results["count"]["key"]) for r in held.Folder(path).load())

    told = lambda runs: [(r.home, r.start) for r in runs]
    path = held.path_for(str(tmp_path / "doc.sieve"))
    one, other = held.Folder(path), held.Folder(path)
    a, b, c, d = run(0, "east"), run(10, "east"), run(0, "west"), run(20, "east")
    assert one.add([a]) == [] and one.news() == []
    assert told(other.news(["east"])) == [("east", 0)]      # a home not read before: all of it
    other.add([b, c])                                       # of one region, and of another: a file each
    assert sorted(os.listdir(path)) == [f"east{held.EXT}", f"west{held.EXT}"] and one.homes() == ["east", "west"]
    west = os.stat(os.path.join(path, f"west{held.EXT}")).st_mtime_ns
    assert told(one.news(["east"])) == [("east", 10)] and one.news(["east"]) == []      # what another added, once
    one.add([d])
    one.drop([b])
    assert left() == [("east", 0, "k"), ("east", 20, "k"), ("west", 0, "k")]
    assert os.stat(os.path.join(path, f"west{held.EXT}")).st_mtime_ns == west      # a region it held no run of is not its to write
    other.add([run(0, "east", "edited")])                   # a run under another key lies beside the one of its rows
    assert left() == [("east", 0, "edited"), ("east", 0, "k"), ("east", 20, "k"), ("west", 0, "k")]
    assert told(one.news()) == [("east", 0), ("west", 0)]   # the edited one, and a home it had not read
    one.clear()
    lock = os.path.join(path, f"east{held.EXT}.lock")
    assert left() == [] and not os.path.exists(lock) and other.news() == []
    mine = held._try_lock(lock)
    os.utime(lock, (0, 0))
    assert mine is not None and held._try_lock(lock) is None        # a writer still writing keeps its lock however long ago it took it
    held._unlock(lock, mine)
    assert not os.path.exists(lock)
    rect = lambda said: SimpleNamespace(footage="print", extent=cut.Extent(None, said), file=None)
    assert held.home(rect((0, 10, 0, 10))) == held.home(rect(tuple(np.array([0, 10, 0, 10]))))     # one region, one file, whatever said its rect


def test_a_run_is_reached_by_a_key_and_cut_the_document_has_that_no_later_run_holds_over_its_rows_and_the_oldest_unreached_go_for_a_size():
    class Filed:
        said = [("east", (0, 20, None, (("a", "ka"), ("b", "kb"))), 100, 1.0),         # its a is held by the run after it, its b under a key left
                ("east", (0, 20, None, (("a", "ka"), ("b", "kb2"))), 100, 2.0),
                ("east", (0, 10, (0, 10), (("c", "kc"),)), 30, 3.0),
                ("east", (10, 10, (10, 20), (("c", "kc"),)), 30, 4.0),                # of a cut the document no longer makes
                ("west", (0, 20, None, (("a", "ka"),)), 100, 0.5)]                    # another file's: no run of east stands in for it
    reached = {("ka", None), ("kb2", None), ("kc", (0, 10))}
    kept = configured.reach(Filed, reached)
    assert [k.reached for k in kept] == [False, True, True, False, True]
    assert [k.reached for k in configured.reach(Filed, reached | {("kb", None)})][0]
    assert [k.when for k in configured.over(kept, 130)] == [] and [k.when for k in configured.over(kept, 129)] == [1.0]
    assert [k.when for k in configured.over(kept, 0)] == [1.0, 4.0]


def test_the_configured_set_is_each_video_under_every_region_of_the_file_its_own_name_finds_and_one_it_is_not_walked_under_says_why(tmp_path, monkeypatch):
    import json

    from sieve_player import document as D
    from tools import file, region

    box = [[2, 2], [30, 2], [30, 40], [2, 40]]
    for video, shapes in (("a", ("left", "right")), ("b", ("left",)), ("c", ())):
        (tmp_path / f"{video}.avi").write_bytes(b"")
        if shapes:
            (tmp_path / f"{video}-geometry.json").write_text(json.dumps({"plate": [48, 64], "shapes": [{"name": s, "polygon": box} for s in shapes]}), encoding="utf-8")
    tools = {"file": file, "region": region}
    doc = D.Document(video="a.avi")
    doc.add_node(D.VIDEO_TOOL)
    doc.add_node("file", (0.0, 0.0), {"pattern": "*.avi"}, "videos")
    doc.add_node("file", (0.0, 0.0), {"pattern": D.VIDEO_NAME + "-geometry.json"}, "shapes")
    doc.add_node("region", (0.0, 0.0), None, "region")
    doc.connect(D.VIDEO_TOOL, "region")
    doc.connect("videos", D.VIDEO_TOOL)
    doc.connect("shapes", "region", "geometry")
    doc.resolve(tools)
    doc.path = str(tmp_path / "doc.sieve")
    the_set = configured.the_set(doc, tools)
    assert [(os.path.basename(e.video), [v for *_, v in e.chosen], bool(e.cannot)) for e in the_set] == [
        ("a.avi", ["left"], False), ("a.avi", ["right"], False), ("b.avi", ["left"], False), ("c.avi", [], True)]
    assert "shapes matched nothing" in the_set[3].cannot and doc.node("region").params["shapes"] == []
    under = configured.under(doc, tools, the_set[1])
    assert under.node("region").params["choice"] == "right" and len(under.node("region").params["shapes"]) == 2

    opened = []

    class Folder:
        def places(self, homes=None):
            opened.append(homes)
            return []

        def at(self, of):
            return f"the file of {of}"
    said = configured.stated_each(doc, tools, the_set[0], Folder())
    files = [r for r in said.reads if r.startswith("the file of")]
    assert opened and None not in opened and files == sorted(f"the file of {of}" for of in opened[0])     # of the results, only its own files
    assert bool(said.lacks) == (len(said.reads) > len(files))        # and, of one a walk writes a clip of first, the folders the clip lands in

    cut_of_a = tmp_path / "sieve-cuts" / "print" / "left-0123456789abcdef.mp4"
    cut_of_a.parent.mkdir(parents=True)
    cut_of_a.write_bytes(b"")
    doc.node("videos").params.update(recurse=True, pattern="*.[am][vp][i4]")
    assert cut_of_a in map(Path, file.matches(str(tmp_path), doc.node("videos").params))
    assert [os.path.basename(v) for v in configured.videos(doc, tools)] == ["a.avi", "b.avi", "c.avi"]      # a clip a walk wrote is no video of the set
    doc.node("videos").params.update(recurse=False, pattern="*.avi")

    def raising(*said):
        raise ValueError("no rule")
    with monkeypatch.context() as patched:
        patched.setattr(region, "configured", raising)      # the regions are not known: no video is walked under the document's one
        assert [(os.path.basename(e.video), e.chosen, "configured raised ValueError: no rule" in e.cannot) for e in configured.the_set(doc, tools)][:2] == [
            ("a.avi", (), True), ("b.avi", (), True)]
    monkeypatch.setattr(file, "matches", raising)
    assert [(e.chosen, e.cannot) for e in configured.the_set(doc, tools)] == [((), "videos matches raised ValueError: no rule")]


def test_bytes_are_said_in_the_first_unit_that_holds_them_under_1024_and_a_badge_has_a_colour_for_no_other():
    assert [held.in_units(n) for n in (0, 1024, 1536, 3 << 30, 1 << 50)] == [("0", "B"), ("1.0", "KB"), ("1.5", "KB"), ("3.0", "GB"), ("1024.0", "TB")]
    assert set(theme.HELD) <= set(held.UNITS)


def test_a_range_is_served_from_the_run_that_covers_it_and_the_limit_lets_go_of_left_keys_first_and_says_none_of_them_replaced():
    own = {"a": (0, 0), "b": (0, 0)}       # each reads its own row alone, so a run serves whatever walk asks
    now, moved = held.Chain({"a": "ka", "b": "kb"}, frozenset({"a"}), own), held.Chain({"a": "ka", "b": "kb2"}, frozenset({"a"}), own)
    walk = (0, 100)
    runs = held.Runs(18, lambda nid, r: len(r))       # a run of two nodes of three values counts six
    of = lambda start, rows, chain: {nid: {"signal": np.arange(start, start + rows, dtype=np.float32), "key": k, "gate": None}
                                     for nid, k in chain.keys.items()}
    hold = lambda start, rows, chain: runs.hold(start, rows, of(start, rows, chain), chain)
    assert hold(10, 4, now) and not hold(10, 4, now) and not runs.hold(10, 5, of(10, 4, now), now)
    assert hold(0, 20, now) and [run[:2] for run in runs] == [(0, 20)]      # the window's run, covered, went
    assert [run.start for run in runs.came] == [0] and [run.start for run in runs.replaced] == [10]     # and is said replaced: the results' file lets it go too
    assert runs.over(12, 3, now, walk)["b"]["signal"].tolist() == [12.0, 13.0, 14.0] and runs.over(18, 5, now, walk) is None
    assert runs.over(12, 3, moved, walk) is None and runs.spans(moved) == [] and runs.spans(now) == [(0, 20)]
    part = runs.part(12, 3, moved, walk)
    assert list(part) == ["a"] and part["a"]["signal"].tolist() == [12.0, 13.0, 14.0]       # b is not stepped, nor under its key
    assert list(runs.part(12, 3, now, walk)) == ["a"]       # nor handed under its key, not being stepped
    assert hold(30, 4, moved) and hold(40, 4, now) and len(runs) == 3
    assert runs.from_first_row("a", "ka")[:2] == (0, 20) and runs.from_first_row("b", "kb2") is None
    assert hold(50, 4, moved) and [run[0] for run in runs] == [0, 40, 50]       # 0 has the most rows of a under its key, what part hands a walk: the oldest other goes
    assert [run.start for run in runs.came] == [50] and runs.replaced == []     # for the limit, which no file is told: it stays in the results
    assert [(at, signal.tolist()) for signal, at, _ in runs.beside("a", "ka", 41, 2)] == [
        (0, [float(i) for i in range(20)]), (40, [40.0]), (43, [43.0]), (50, [50.0, 51.0, 52.0, 53.0])]
    gone = held.Chain({"a": "ka2", "b": "kb3"}, frozenset({"a"}), own)
    assert hold(60, 4, gone) and [run[0] for run in runs] == [40, 50, 60]       # no node of 0 is under a key the chain has: it goes first, however long
    assert not runs.hold(70, 4, {nid: {**r, "key": None} for nid, r in of(70, 4, gone).items()}, gone)      # under no key, good to no reader
    twice = held.Runs(18, lambda nid, r: len(r))
    again = lambda start, chain: twice.hold(start, 4, of(start, 4, chain), chain)
    assert again(10, now) and again(10, gone) and again(30, now) and again(50, now)     # two runs over the same rows: the later goes as itself, its arrays never compared
    assert [(run.start, run.results["b"]["key"]) for run in twice] == [(10, "kb"), (30, "kb"), (50, "kb")]
    full = held.Runs(6, lambda nid, r: len(r))        # room for one run
    assert full.hold(0, 4, of(0, 4, now), now) and full.hold(0, 4, of(0, 4, moved), moved)     # as long as the run of keys left, which goes
    assert not full.hold(0, 4, of(0, 4, now), moved) and [run.results["b"]["key"] for run in full] == ["kb2"]      # let go at once: nothing held changed
    assert full.hold(10, 4, of(10, 4, moved), moved)
    assert [run.start for run in full] == [10]      # of two the chain has as much of, as long, the one held last stays
    touching = held.Runs(100, lambda nid, r: len(r))
    assert touching.hold(0, 4, of(0, 4, now), now) and touching.hold(4, 4, of(4, 4, now), now)
    assert touching.spans(now) == [(0, 8)] and touching.over(2, 4, now, walk) is None       # held across two runs, served from neither
    by_rows = held.Runs(12, lambda nid, r: len(r["signal"]))
    assert by_rows.hold(0, 5, of(0, 5, now), now) and by_rows.hold(10, 1, of(10, 1, now), now)
    assert not by_rows.hold(10, 4, of(10, 4, now), now) and [run[:2] for run in by_rows] == [(0, 5), (10, 1)]      # refused for the limit: the run it stood in for is held still
    assert by_rows.came == [] and by_rows.replaced == []
    stacked, rows = held.Runs(100, lambda nid, r: 0), (("walked", "kw", np.zeros(4), 0),)
    assert stacked.hold(0, 4, of(0, 4, now), now) and stacked.hold(0, 4, of(0, 4, now), now, walked=rows) and not stacked.hold(0, 4, of(0, 4, now), now)
    assert [run.walked is not None for run in stacked] == [True]      # the run with the walked rows came for the one without, which does not come for it
    assert stacked.hold(0, 8, of(0, 8, now), now) and [run.rows for run in stacked] == [4, 8]       # nor goes for a longer run without them


def test_a_run_serves_a_node_where_its_rows_read_the_same_of_the_run_as_of_the_walk_asking():
    chain = held.Chain({"travel": "kv", "track": "kt", "count": "kc"}, frozenset({"travel", "track", "count"}),
                       {"travel": (1, 0), "track": (None, 0), "count": (None, 0)})
    of = lambda start, rows: {nid: {"signal": np.arange(start, start + rows, dtype=np.float32) + (100 * (start > 0)), "key": k}
                              for nid, k in chain.keys.items()}       # a walk's values say where it began
    runs, window, clip = held.Runs(1 << 20, lambda nid, r: 0), (40, 50), (0, 100)
    assert runs.hold(40, 10, of(40, 10), chain) and runs.hold(0, 100, of(0, 100), chain) and len(runs) == 2     # neither stands in for the other
    assert not runs.hold(40, 10, of(40, 10), chain)
    seen = lambda got: {nid: r["signal"][0] for nid, r in got.items()}
    assert seen(runs.over(41, 5, chain, window)) == {"travel": 41.0, "track": 141.0, "count": 141.0}    # travel one past the window's first row from the clip's, as from either
    assert seen(runs.over(40, 5, chain, clip)) == {"travel": 40.0, "track": 40.0, "count": 40.0}
    assert seen(runs.over(40, 5, chain, window)) == {"travel": 140.0, "track": 140.0, "count": 140.0}
    only_clip = held.Runs(1 << 20, lambda nid, r: 0)
    only_clip.hold(0, 100, of(0, 100), chain)
    assert only_clip.over(40, 5, chain, window) is None and only_clip.part(40, 5, chain, window) == {}
    assert set(only_clip.part(41, 4, chain, window)) == {"travel"}       # track's rows of row 0 hand a walk from 40 nothing to step count from
    assert set(only_clip.over(41, 4, chain, clip)) == {"travel", "track", "count"}
    assert only_clip.over(0, 5, chain, (0, 50), (0, 50)) is not None        # a cut from the footage's first row has no first row to read: the footage's is no cut's
    ends = held.Chain({"smooth": "ks"}, frozenset(), {"smooth": (2, 2)})
    short = held.Runs(1 << 20, lambda nid, r: 0)
    short.hold(0, 60, {"smooth": {"signal": np.zeros(60, np.float32), "key": "ks"}}, ends)        # a clip walk cut short at 60
    assert short.over(50, 7, ends, clip) is not None and short.over(50, 9, ends, clip) is None     # within its reach of 60, it read where the walk stopped
    assert short.over(50, 10, ends, (0, 60)) is not None
    inside = held.Runs(1 << 20, lambda nid, r: 0)
    inside.hold(20, 30, of(20, 30), chain, cut=(20, 50))         # a period's walk, from its first row
    assert seen(inside.over(30, 5, held.Chain({"track": "kt"}, frozenset({"track"}), {"track": (3, 0)}), (25, 60), (10, 60)))["track"] == 130.0
    assert inside.over(30, 5, chain, (20, 50), (20, 50)) is not None and inside.over(30, 5, chain, (20, 50)) is None
    whole = cut.Record("v")
    a, b = whole.cut(rows=(20, 50)), whole.cut(rows=(40, 70))      # two periods that overlap, under one key
    both = held.Chain({"detect": "kd", "track": "kt"}, frozenset({"track"}), {"detect": (0, 0), "track": (None, 0)})
    of_both = lambda start, rows: {"track": of(start, rows)["track"],
                                   "detect": {"signal": np.arange(start, start + rows, dtype=np.float32) + (100 * (start > 20)), "key": "kd"}}
    two = held.Runs(1 << 20, lambda nid, r: 0)
    assert two.hold(20, 30, of_both(20, 30), both, cut=(20, 50)) and two.hold(40, 30, of_both(40, 30), both, cut=(40, 70))
    spans = lambda nid, record: [(at, r["signal"][0], len(r["signal"])) for at, r in two.listed(nid, both, record, 100).parts]
    assert two.listed("detect", both, a, 100).record is a and two.listed("detect", both, b, 100).record is b
    assert spans("detect", a) == [(20, 20.0, 30)]
    assert spans("detect", b) == [(40, 40.0, 10), (50, 150.0, 20)]     # the rows they share, which read no edge, from the run that began earliest
    assert spans("track", a) == [(20, 120.0, 30)] and spans("track", b) == [(40, 140.0, 30)]    # read where each walk began
    assert spans("detect", whole) == [(20, 20.0, 30), (50, 150.0, 20)] and spans("track", whole) == []    # what read no edge is the footage's too


def test_a_node_is_marked_by_the_code_its_held_result_was_made_under_and_so_is_every_node_below_it():
    chain = held.Chain({"track": "kt", "count": "kc"}, frozenset({"track"}))
    above = {"video": [], "blobs": ["video"], "track": ["blobs"], "count": ["track"], "drawn": ["blobs"], "other": ["video"]}
    now = {"blobs": "b", "track": "t", "count": "c", "drawn": "d", "other": "o"}
    run = lambda code, keys=chain.keys: [(0, 2, {nid: {"signal": np.zeros(2), "key": k, **code} for nid, k in keys.items()}, 0)]
    marked = lambda code, now=now, **more: held.marked(run(code, **more), chain, now, above)
    made = {"blobs": "b", "track": "t", "count": "c"}
    assert marked({"code": made}) == set() and held.marked([], chain, now, above) == set()
    assert marked({"code": made}, {**now, "track": "t2"}) == {"track", "count"}        # blobs above it and other, of another tool, are not
    assert marked({"code": made}, {**now, "blobs": "b2"}) == {"blobs", "track", "count", "drawn"}
    assert marked({"code": made}, {**now, "other": "o2", "drawn": "d2"}) == set()      # neither is above a held result
    assert marked({}) == marked({"code": None}) == {"blobs", "track", "count", "drawn"}     # a result that says nothing of its code
    assert marked({}, keys={"track": "left", "count": "left"}) == set()                 # held under keys the chain has left


def test_a_walk_told_the_code_on_disk_is_served_no_result_of_other_code_and_its_own_takes_that_ones_place():
    above = {"video": [], "blobs": ["video"], "track": ["blobs"], "count": ["track"]}
    now = {"blobs": "b", "track": "t2", "count": "c"}
    old, new = {"blobs": "b", "track": "t"}, {"blobs": "b", "track": "t2"}
    result = lambda key, code: {"signal": np.zeros(4), "key": key, "code": code}
    walked = (("blobs", "kb", np.arange(4), 0),)
    runs = held.Runs(1 << 20, lambda nid, r: 0)
    plain = held.Chain({"track": "kt", "count": "kc"}, frozenset({"track", "count"}))
    assert runs.hold(0, 4, {"track": result("kt", old), "count": result("kc", {**old, "count": "c"})}, plain, walked=walked)
    made, left = held.made_now(now, now, above)
    assert left == set() and made["count"] == now and made["track"] == new and made["video"] == {}
    told = plain._replace(made=made)
    assert sorted(runs.part(0, 4, plain, (0, 4))) == ["count", "track"] and runs.over(0, 4, plain, (0, 4)) is not None
    assert runs.part(0, 4, told, (0, 4)) == {} and runs.over(0, 4, told, (0, 4)) is None      # track is of other code, and count was made of it
    assert runs.walked_rows("blobs", "kb", (0, 0), 0, 4, (0, 4), made=made["blobs"])[0].all()   # blobs' rows are of the code on disk
    assert not runs.walked_rows("blobs", "kb", (0, 0), 0, 4, (0, 4), made={"blobs": "b2"})[0].any()
    made, left = held.made_now(now, {**now, "track": "t"}, above)                              # this process runs track as it was: a walk now would be of other code too
    assert left == {"track", "count"} and sorted(runs.part(0, 4, plain._replace(made=made), (0, 4))) == ["count", "track"]
    again = {"track": result("kt", new), "count": result("kc", {**new, "count": "c"})}
    assert runs.hold(0, 4, again, plain, walked=walked) and len(runs) == 1                      # held though a run of the same keys covers it, which goes
    assert runs.over(0, 4, told, (0, 4)) is not None and not runs.hold(0, 4, again, plain, walked=walked)


def test_a_gate_inside_a_cut_in_time_is_answered_by_the_windows_walk_of_that_cut_alone():
    from sieve_player.heldwalks import Shown, window_gate_result
    root = cut.Record("f")
    a, b = root.cut(rows=(8, 12)), root.cut(rows=(16, 20))
    r = {"signal": np.arange(3.0), "key": "k"}
    shown = {("gray", a): Shown(9, {"gate": r}, frozenset(), False), ("gray", b): Shown(16, {}, frozenset(), False)}
    assert window_gate_result({}, 0, shown, "gate", "k", a) == (r, (9, 12))
    assert window_gate_result({}, 0, {("other", a): Shown(8, {}, frozenset(), False), **shown}, "gate", "k", a) == (r, (9, 12))     # another walked node's walk of an equal cut has no gate
    assert window_gate_result({}, 0, shown, "gate", "other", a) is None
    assert window_gate_result({"gate": r}, 0, shown, "gate", "k", b) is None
    assert window_gate_result({"gate": r}, 4, shown, "gate", "k", root) == (r, (4, 7))


@pytest.mark.parametrize("cuts_with", ("period", "padded"))
def test_a_save_and_a_bare_walk_leave_the_results_every_run_they_had_a_bare_walk_walks_none_held_and_let_go_leaves_none_held(tmp_path, monkeypatch, cuts_with):
    import cv2
    from PySide6.QtWidgets import QApplication

    from sieve_player import document as D
    from sieve_player import window
    from sieve_player.worker import Worker
    from tools import gray, period, reduce

    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(Worker, "start", lambda self, *a: None)     # its turns are taken here
    monkeypatch.setattr(window, "TELL", 0.0)
    wr = cv2.VideoWriter(str(tmp_path / "v.avi"), cv2.VideoWriter_fourcc(*"MJPG"), 30, (64, 48))
    for r in range(48):         # four bright rows of every eight: the gate's band cuts six periods
        wr.write(np.full((48, 64, 3), 200 if r % 8 < 4 else 20, np.uint8))
    wr.release()
    def padded_extents(params, result, count):     # each run of rows the gate keeps and three rows either side: cuts that overlap, of a tool that cuts by no part of a result
        g = np.concatenate([[False], result["gate"], [False]])
        edges = np.flatnonzero(g[1:] != g[:-1])
        return [{"rows": (max(0, int(a) - 3), min(count, int(b) + 3))} for a, b in zip(edges[::2], edges[1::2])]

    padded = SimpleNamespace(SIEVE_TOOL=True, NAME="padded", KIND="frame", EXPECTS=period.EXPECTS, PRODUCES="same", PARAMS={},
                             CUT_BY=period.CUT_BY, cut_extents=padded_extents, reach_in_rows=lambda params: (0, 0), __name__="padded")
    cuts = {"period": [(a, a + 4) for a in range(0, 48, 8)], "padded": [(max(0, a - 3), min(48, a + 7)) for a in range(0, 48, 8)]}[cuts_with]
    doc = D.Document(video=str(tmp_path / "v.avi"))
    doc.add_node(D.VIDEO_TOOL)
    for nid, tool, src, into in (("gray", "gray", D.VIDEO_TOOL, ()), ("gate", "reduce", "gray", ()), ("period", cuts_with, "gray", ()),
                                 ("period", None, "gate", ("gate",)), ("below", "reduce", "period", ())):
        if tool:
            doc.add_node(tool, (0.0, 100.0 * len(doc.nodes)), None, nid)
        doc.connect(src, nid, *into)
    doc.node("gate").band = (100.0, 255.0)
    path = str(tmp_path / "doc.json")
    D.save(doc, path)
    win = window.PlayerWindow(path, "t", [gray, reduce, period, padded])
    if win.playing:
        win.toggle_play()

    def turned():
        for _ in range(4):      # a run held makes cuts, whose runs held may make more
            while True:
                with win.worker._cv:
                    turn = win.worker._turn()
                if turn is None and win._whole_due.isActive():
                    win._show_held_whole()
                elif turn is None:
                    break
                else:
                    for job, act in turn[1]:
                        win.graph.serving(turn[0], job.name)
                        act()
            app.processEvents()

    def saved_with(method):
        win.doc.node("below").params["method"] = method
        win._params_changed("below")
        assert win.save_document()
        return len(held.Folder(held.path_for(path)).load())

    turned()
    win._toggle_clip()
    turned()
    assert sorted(r.cut for r in win.runs if r.cut) == cuts and len(win.runs) == 7 and len(win.window_runs) == 1
    assert (saved_with("mean"), saved_with("max"), saved_with("mean")) == (7, 7, 7)     # a run under a key its node has left is written still: the setting moved back is served after a reopen

    def unreached():
        while win._reach_turns.isActive():
            win._reach_turn()
        return len(win._unreached()[1])

    def pressed(answer, meanwhile=lambda: None):
        """Let Go pressed and its asking answered `answer` after `meanwhile`; how many times it asked, and the runs the results then have."""
        asked = []
        with monkeypatch.context() as asking:
            asking.setattr(window.PlayerWindow, "ask_unreached", lambda self, *of: (asked.append(of), meanwhile(), answer)[2])
            win._let_go_unreached()
        return len(asked), len(held.Folder(held.path_for(path)).load())

    def put_back():
        win.doc.node("below").params["method"] = "mean"
        win._params_changed("below")

    win.doc.extra[D.UNREACHED] = 0
    assert saved_with("max") == 7 and unreached() == 6                  # the periods' runs under the setting left, over the size kept
    note, was = os.path.join(held.path_for(path), held.VIDEOS), os.stat(path)
    os.replace(note, note + ".aside")
    win._reach_from_nothing()
    assert unreached() == 0                                             # of results no video the document matches is noted for, none is let go
    os.replace(note + ".aside", note)
    os.utime(path, ns=(was.st_atime_ns, was.st_mtime_ns + 10 ** 9))
    assert pressed(True) == (0, 7) and unreached() == 0                 # nor of a document another has written since it was opened here
    os.utime(path, ns=(was.st_atime_ns, was.st_mtime_ns))
    win._reach_from_nothing()
    assert unreached() == 6
    was_pass = win._reaching
    assert win.save_document() and win._reaching is was_pass            # saved again as it was, over results as they were: the pass stands
    assert pressed(False) == (1, 7)                                     # kept where the asking is answered so
    assert pressed(True, put_back) == (1, 7)                            # and where the setting came back while it asked
    assert unreached() == 0 and pressed(True) == (0, 7)                 # what the window's own plan reaches is not unreached, saved or not
    assert "below" in win.header.edits.text() and "gate" not in win.header.edits.text()      # the edit not saved names the node a save leaves computing other than as saved
    assert saved_with("mean") == 7 and not win.header.edits.text()
    of_no_video = copy.deepcopy(win._saved)
    of_no_video.path, of_no_video.video = win._saved.path, "gone.avi"
    pass_ = stating.Reaching(of_no_video, win.tools, held.Folder(held.path_for(path)))
    while pass_.step():
        pass
    assert pass_.failed and pass_.kept is None                          # of a video that is no file, nothing is said to be unreached

    def refused(part, path):
        raise PermissionError(13, "Access is denied")

    with monkeypatch.context() as patched:
        patched.setattr(replacing, "WAITS", ())
        patched.setattr(os, "replace", refused)
        win.let_go()
    assert not len(win.runs) and not len(win.window_runs) and len(held.Folder(held.path_for(path)).load()) == 7
    win._write_held(wait=True)                              # the write of no runs that was refused is made again with the next
    assert held.Folder(held.path_for(path)).load() == []
    turned()
    left = win.graph.snapshot().entries["period"]         # cut by no run that is gone: by the window's walk where the tool cuts by a part, and else not at all
    assert (left.cuts and all(c.provisional for c in left.cuts)) if cuts_with == "period" else (left.cuts == () and "waits" in left.standing)
    win.close()
    if cuts_with == "period":       # bare finds its tools by their folder, and `padded` is of none
        import sys

        from sieve_player import bare
        monkeypatch.setattr(sys, "path", list(sys.path))
        counts, walked, add = [], [], held.Folder.add
        monkeypatch.setattr(held.Folder, "add", lambda self, runs: (walked.extend(runs), add(self, runs))[1])
        for method in ("mean", "max", "max"):
            saved = D.load(path, [gray, reduce, period])
            saved.node("below").params["method"] = method
            D.save(saved, path)
            assert bare.main(path) == 0
            counts.append((len(held.Folder(held.path_for(path)).load()), len(walked)))
        assert counts == [(7, 7), (13, 13), (13, 13)]    # the second walk's runs beside the first's, the gate's run of both walked once, and a walk made again walks nothing
