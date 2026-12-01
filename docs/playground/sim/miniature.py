"""The player in miniature, held to the oracles of docs/playground/JOURNAL.md that take the whole
player to ask: O1, an edited player holds what a fresh one of the edited document holds; O7, what
one more cut in time costs does not grow with how many there are, a clip walk's, a window moved's
and a param edited's; O8, a
bare walk and a clip walk hold the same; O9, nothing walked for the window is held, written to
the results or to the store, and a clip walk holds the same whatever the window walked first;
O10, the window shows a line of every series node the document has over its rows, a clip walk
made or not, best effort where a period runs on past the window and no clip walk was made, and
under a cutter that does not say CUT_BY_A_PART no line below it before a clip walk, its node saying it waits; O11, a full run made and the document
saved, the two copied elsewhere and opened serve every run held without walking; O14, a held run
made under a tool's older code is served after the code changes, its node marked as of other code;
O15, a player and a bare walk of one document, each walking while the other holds runs, leave on
disk every run of both; O16, a player whose results pass the bytes it may hold leaves on disk
every run it filed; O17, a document edited, walked and saved over and over keeps what it
reaches and, of what it does not, no more than the size set; O18, a setting moved and a walk begun
under it lets go of nothing the document as last saved reaches, nor does a save, and Let Go pressed after one asks first;
O19, a bare walk that dies part way and is run again walks only what the first left; O20, a bare
walk begun while another is part way walks what that one has not, and neither what the other finished;
O21, a bare walk of a document of a folder of videos walks every region of each video's own region file;
O22, a player lists that set with what is held of each, and showing one of it is no edit to the document;
O25, a bare walk of a study says the video no decoder opens, or what a tool's configured raised, and walks the rest;
and, of a cutting tool whose cut_extents raises, that its node says what was raised and nothing
below it is fed.

The player's own window, worker, plan, held runs and tools, offscreen, over a clip of tiny frames
made here whose gray cycles so that a banded `reduce` gates a `period` into one cut every PERIOD
rows, with `reduce` and `smooth` below it. The worker's thread is never started: its turns are
taken here, one at a time, and its signals land in the window's slots inside the turn, so a run
is one thread and the calls it makes are the same every time. A clip walk is asked and turned to
its end at two counts of cuts with every line run and every jump back counted to its function,
so a loop that calls nothing is counted as one that does; a function is said to grow where its
steps a cut at the larger count pass GROWS times those at the smaller; and a window moved with the
larger count held is not to take GROWS times the steps of one with the smaller, the steps of one
with none held printed beside them. The monitor's modules are
left out: the clock turns them, and what they cost a cut is not seen here. O8 to O11 are asked of
clips of CHECKED cuts; the bare walk is bare.main's, in this process, of a job and of a document saved. No results are written but
O11's and O14's, each asked of a document of its own, gray, threshold, detect and size with
detect's runs counted, and of the cutter's document with gray's counted. O14 changes what the registry says of detect's code, as imported and as on disk,
and edits no file.

Run: .venv/Scripts/python.exe -X utf8 docs/playground/sim/miniature.py [tree] [small large]
`tree` is a checkout of the repository to drive, this one with none; `0 0` leaves O7 out. Exit 1
where an oracle fails.
With MINIATURE_CUTTER set, the cutting node is not a `period` cut by its gate's runs: `pad1` and
`pad3` make it a `pad` of sim/cutters/ widening each run by that many rows, the second overlapping
its neighbours; `norun1` a `norun`, `pad` with no `run`; `gainpad` a cutter whose `run` changes the
frame; `nested` puts a second gate and `period` below the first, cutting the same rows. The cutter
that raises is `raising`, in a document of its own under every one.
With MINIATURE_WHY set to a function's name, the larger count is walked under cProfile as well and
who called it is printed.
"""
import contextlib
import cProfile
import io
import json
import os
import pickle
import pstats
import shutil
import sys
import tempfile
from pathlib import Path

args = sys.argv[1:]
TREE = Path(args.pop(0)).resolve() if args and not args[0].isdigit() else Path(__file__).resolve().parents[3]
SMALL, LARGE = (int(a) for a in args) if args else (200, 800)     # the smaller clip is several windows long, so neither count is mostly the window's own rows
PERIOD, KEPT = 8, 4     # rows from one cut's first row to the next's, and the rows of a cut
GROWS = 1.5
CHECKED = 40
SHOWN = 12

SCRATCH = tempfile.mkdtemp(prefix="sieve-miniature-")
os.environ.update(QT_QPA_PLATFORM="offscreen", SIEVE_STORE=os.path.join(SCRATCH, "store"))
sys.path.insert(0, str(TREE))
os.chdir(TREE)

import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from sieve_player import bare, decoder, held, registry, store, window  # noqa: E402
from sieve_player import document as D  # noqa: E402
from sieve_player.registry import discover  # noqa: E402
from sieve_player.stream import HAND  # noqa: E402
from sieve_player.worker import Worker  # noqa: E402

store.CHOICE = os.path.join(SCRATCH, "store.txt")
decoder.read_frame_times_ahead = lambda path, then=None: None
decoder.STORE = None
decoder.QUIET = True
WRITE, held.Folder.add = held.Folder.add, lambda self, *a: []
window.TELL = 0.0                   # every row told: no telling waits on a clock
Worker.start = lambda self, *a: None
window.PlayerWindow.ask_unsaved = lambda self: "discard"
app = QApplication([])
ROOTS = ("tools", str(Path(__file__).resolve().parent / "cutters"))
TOOLS = [e for e in discover(*ROOTS) if e.ok]
CUTTER = os.environ.get("MINIATURE_CUTTER", "period")
PAD = {"pad1": 1, "pad3": 3, "norun1": 1}.get(CUTTER, 0)
NESTED = CUTTER == "nested"
WAITS = bool(PAD) or CUTTER == "gainpad"    # a cutter that does not say CUT_BY_A_PART: it cuts nothing before a clip walk, and says it waits
CUTS_WITH = {"norun1": "norun", "gainpad": "gainpad"}.get(CUTTER, "pad" if PAD else "period")


def cuts_of(count):
    """[first, end) of every cut the document's cutting node makes of a clip `count` rows long."""
    return [(max(0, a - PAD), min(count, a + KEPT + PAD)) for a in range(0, count, PERIOD)]


def clip(path, cuts):
    """A clip of `cuts` * PERIOD rows whose first KEPT rows of each PERIOD are bright."""
    wr = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 30, (64, 48))
    for r in range(cuts * PERIOD):
        wr.write(np.full((48, 64, 3), 200 if r % PERIOD < KEPT else 20, np.uint8))
    wr.release()
    return str(path)


LOWEST = "inner" if NESTED else "period"     # the cutting node the series nodes read
BELOW = (("below", "reduce", LOWEST), ("smooth", "smooth", "below"))
INNER = (("gate2", "reduce", "period", None), ("inner", "period", "period", None), ("inner", None, "gate2", "gate")) if NESTED else ()


def document(path, video):
    """gray, a gate and the cutting node it cuts, `period` or with MINIATURE_CUTTER pad1 or pad3 a
    `pad` of that many rows, and BELOW; with nested, a second gate below the period cutting a
    second period by the same band, whose cuts are the first's."""
    doc = D.Document(video=video)
    doc.add_node(D.VIDEO_TOOL)
    for nid, tool, src, into in (("gray", "gray", D.VIDEO_TOOL, None), ("gate", "reduce", "gray", None),
                                 ("period", CUTS_WITH, "gray", None), ("period", None, "gate", "gate"),
                                 *INNER, *((n, t, s, None) for n, t, s in BELOW)):
        if tool is not None:
            doc.add_node(tool, (0.0, 100.0 * len(doc.nodes)), None, nid)
        doc.connect(src, nid, *([into] if into else []))
    for gate in ("gate", "gate2")[:1 + NESTED]:
        doc.node(gate).band = (100.0, 255.0)
    if PAD:
        doc.node("period").params["pad"] = PAD
    D.save(doc, path)
    return str(path)


def turned(win):
    """Takes the worker's turns until none is due, the window's wait to answer of every cut over at once."""
    w, g = win.worker, win.graph
    while True:
        with w._cv:
            turn = w._turn()
        if turn is None and win._whole_due.isActive():
            win._show_held_whole()
            continue
        if turn is None:
            return
        for job, act in turn[1]:
            g.serving(turn[0], job.name)
            act()


def opened(name, cuts=CHECKED):
    """A player on a clip of `cuts` cuts made under `name`, its first window walked."""
    folder = Path(SCRATCH) / name
    folder.mkdir()
    win = window.PlayerWindow(document(folder / "doc.json", clip(folder / "v.avi", cuts)), "t", TOOLS)
    if win.playing:
        win.toggle_play()
    turned(win)
    return win


def settled(win):
    for _ in range(4):          # a held run makes cuts, whose runs held may make more: turned until nothing is due
        turned(win)
        app.processEvents()


def holds(win):
    """(node, its cut's rows or None, first row) -> the signal held of it under the key the node now has."""
    return {(nid, run.cut, run.start): r["signal"] for run in win.runs for nid, r in run.results.items() if held.good(r, win._key(nid))}


def apart(a, b):
    """What `a` and `b`, each as `holds` answers, do not hold alike."""
    return sorted(map(str, a.keys() ^ b.keys())) + sorted(str(k) for k in a.keys() & b.keys()
                                                         if not np.array_equal(a[k], b[k], equal_nan=a[k].dtype.kind == "f"))


def bare_and_clip():
    """O8: what a bare walk's file leaves held, before the worker has a turn, against a clip walk's."""
    by_clip = opened("clip")
    by_clip._toggle_clip()
    settled(by_clip)
    by_bare = opened("bare")
    job, out = Path(SCRATCH) / "bare" / "job.json", Path(SCRATCH) / "bare" / "results.pkl"
    job.write_text(json.dumps(bare.job(by_bare.doc, by_bare.decoder.path, by_bare.tools, str(out))), encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()) as said:
        code = bare.main(str(job))
    if code:
        return [f"the bare walk ended with {code}: {said.getvalue().splitlines()[-1]}"]
    with open(out, "rb") as f:
        left = pickle.load(f)
    by_bare._take_bare(*left) if hasattr(by_bare, "_take_bare") else by_bare._clip_ready(*left)
    want = holds(by_clip)
    return [f"a clip walk holds {len(want)} results and none"] * (not want) + apart(want, holds(by_bare))


def bare_document_and_clip():
    """O8, of a saved document: a player opened on one bare.main walked serves what a clip walk's player holds, without walking."""
    by_clip = opened("clip-of-a-document")
    by_clip._toggle_clip()
    settled(by_clip)
    want = holds(by_clip)
    folder = Path(SCRATCH) / "bare-document"
    folder.mkdir()
    document(folder / "doc.json", clip(folder / "v.avi", CHECKED))
    held.Folder.add = WRITE
    try:
        with contextlib.redirect_stdout(io.StringIO()) as said:
            code = bare.main(str(folder / "doc.json"), *ROOTS)
    finally:
        held.Folder.add = lambda self, *a: []
    if code:
        return [f"the bare walk of the document ended with {code}: {said.getvalue().splitlines()[-1]}"]
    return served_unwalked(want, folder, BY_NAME["gray"])[1]


def two_writers():
    """O15: a player and a bare walk of one document, each walking while the other holds runs, leave on disk every run of both."""
    def filed(path):
        return {(nid, r.get("key"), run.cut, run.start) for run in held.Folder(held.path_for(path)).load() for nid, r in run.results.items()}
    held.Folder.add = WRITE
    try:
        win = opened("two-writers")
        win._toggle_clip()
        settled(win)
        win.save_document()
        win._write_held(wait=True)
        path = win.doc.path
        mine = filed(path)
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        other = D.load(path, win.tools)
        other.node("smooth").params["reach"] += 2       # what the bare walk walks is the player's document under another setting
        D.save(other, path)
        with contextlib.redirect_stdout(io.StringIO()) as said:
            code = bare.main(path, *ROOTS)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        both = filed(path)
        win.doc.node("smooth").params["reach"] += 4
        win._params_changed("smooth")
        walked_again(win)
        win._write_held(wait=True)
        left = filed(path)
    finally:
        held.Folder.add = lambda self, *a: []
    if code:
        return [f"the bare walk of the document ended with {code}: {said.getvalue().splitlines()[-1]}"]
    return (["the player wrote nothing before the bare walk"] * (not mine) + ["the bare walk held nothing the player had not"] * (not both - mine)
            + [f"the bare walk's write lost the player's {k}" for k in sorted(map(str, mine - both))]
            + ["the player wrote nothing after the bare walk"] * (not left - both)
            + [f"the player's write lost {k}" for k in sorted(map(str, both - left))])


def past_its_bytes():
    """O16: a player whose results pass the bytes it may hold leaves on disk every run it filed."""
    def filed(path):
        return {(nid, r.get("key"), run.cut, run.start) for run in held.Folder(held.path_for(path)).load() for nid, r in run.results.items()}
    held.Folder.add = WRITE
    try:
        win = opened("past-its-bytes")
        win._toggle_clip()
        settled(win)
        win.save_document()
        win._write_held(wait=True)
        before = filed(win.doc.path)
        win.runs.limit = sum(run.size for run in win.runs)      # full: each run that comes sends one held out of memory
        win.doc.node("smooth").params["reach"] += 4     # other keys below the cuts, so no run that comes stands in for one filed
        win._params_changed("smooth")
        walked_again(win)
        win._write_held(wait=True)
        left = filed(win.doc.path)
    finally:
        held.Folder.add = lambda self, *a: []
    return (["the player filed nothing before its bytes ran out"] * (not before) + ["the player filed nothing after"] * (not left - before)
            + [f"a run memory let go is gone from the results: {k}" for k in sorted(map(str, before - left))])


def reach_read(win):
    """The pass over what `win`'s saved document reaches, turned to its end: configured.reach's list, [] where none was made."""
    while win._reach_turns.isActive():
        win._reach_turn()
    r = win._reaching
    return [] if r is None or r.kept is None else r.kept


def saved_asking(win, answer):
    """`win` saved, its pass turned to its end and Let Go pressed, the asking answered `answer`; the bytes each asked of."""
    asked = []
    win.ask_unreached = lambda runs, size: asked.append(size) or answer
    win.save_document()
    reach_read(win)
    win._let_go_unreached()
    return asked


def tuned_under_a_size():
    """O17: a document edited, walked and saved over and over keeps what it reaches and, of what it does not, no more than the size set."""
    held.Folder.add = WRITE
    try:
        win = opened("tuned")
        win._toggle_clip()
        settled(win)
        win.save_document()
        once = sum(k.bytes for k in reach_read(win))
        win.doc.extra[D.UNREACHED] = limit = once + once // 2       # room for one tuning left behind, and not two
        said, asked = [], []
        for n in range(4):
            win.doc.node("smooth").params["reach"] += 2
            win._params_changed("smooth")
            walked_again(win)
            asked += saved_asking(win, True)
            kept = reach_read(win)
            loose = sum(k.bytes for k in kept if not k.reached)
            said += [f"after edit {n + 1} the results keep {loose} bytes no setting reaches, over the {limit} set"] * (loose > limit)
            said += [f"after edit {n + 1} the saved document reaches {sum(k.reached for k in kept)} runs of the {len(win.runs)} it would walk"] * (
                sum(k.reached for k in kept) < CHECKED * (1 + NESTED) + 1)
            said += [f"after edit {n + 1} a held run of the document as saved is not in the results: {k}"
                     for k in sorted(map(str, {held.place(r) for r in win.runs if all(held.good(x, win._key(nid)) for nid, x in r.results.items())} - {k.place for k in kept}))]
    finally:
        held.Folder.add = lambda self, *a: []
    return said + ["Let Go never asked before letting go"] * (not asked) + ["nothing was left unreached"] * (not once)


def moved_by_accident():
    """O18: a setting moved and a walk begun under it lets go of nothing the document as last saved reaches, nor does a save, and Let Go pressed after one asks first."""
    def filed(path):
        return {(of, where) for of, where, *_ in held.Folder(held.path_for(path)).places()}
    held.Folder.add = WRITE
    try:
        win = opened("accident")
        win._toggle_clip()
        settled(win)
        win.save_document()
        before = filed(win.doc.path)
        win.doc.node("gate").band = (101.0, 255.0)
        win._params_changed("gate")
        walked_again(win)
        win._write_held(wait=True)
        walked = filed(win.doc.path)
        win.doc.extra[D.UNREACHED] = 0
        asked = saved_asking(win, False)
        kept_all = filed(win.doc.path)
        asked_again = saved_asking(win, True)
        left = reach_read(win)
    finally:
        held.Folder.add = lambda self, *a: []
    return ([f"a walk under a setting moved let go of what the saved document reached: {k}" for k in sorted(map(str, before - walked))]
            + ["the walk under the setting moved filed nothing"] * (not walked - before)
            + ["Let Go pressed with more unreached than the size set did not ask"] * (not asked or not asked[0])
            + [f"Let Go answered no let go of {k}" for k in sorted(map(str, walked - kept_all))]
            + ["Let Go answered yes left runs no setting reaches"] * any(not k.reached for k in left)
            + ["Let Go answered yes left nothing the document reaches"] * (not left) + ["Let Go pressed a second time did not ask"] * (not asked_again))


def bare_counted(path, add=None, at_period=None):
    """bare.main of the document at `path`: (its exit status, the runs it added to the results).
    `add` stands for the results' add, handed the true one; `at_period(n)` is called as the walk
    says its n'th period."""
    added, say, was = [], bare.say, held.Folder.add

    def adds(self, runs):
        got = WRITE(self, runs) if add is None else add(lambda: WRITE(self, runs))
        added.extend(runs)
        return got

    def said(**line):
        say(**line)
        if at_period is not None and "period" in line:
            at_period(line["period"])
    held.Folder.add, bare.say = adds, said
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return bare.main(path, *ROOTS), added
    finally:
        held.Folder.add, bare.say = was, say


def a_document_of(name):
    folder = Path(SCRATCH) / name
    folder.mkdir()
    return document(folder / "doc.json", clip(folder / "v.avi", CHECKED))


def places_filed(path):
    return sorted(map(str, (where for _, where, *_ in held.Folder(held.path_for(path)).places())))


def killed_and_run_again():
    """O19: a bare walk that dies part way and is run again walks only what the first left, and a third walks nothing."""
    path, n, dies = a_document_of("killed"), [0], CHECKED // 2

    def dying(write):
        n[0] += 1
        if n[0] > dies:
            raise OSError(28, "the walk dies here")
        return write()
    first, _ = bare_counted(path, dying)
    left = places_filed(path)
    second, again = bare_counted(path)
    whole = places_filed(path)
    third, more = bare_counted(path)
    return ([f"the first walk ended with {first} having filed {len(left)} runs, not {dies}"] * (first != 1 or len(left) != dies)
            + [f"the second walk ended with {second}"] * bool(second)
            + [f"the second walk walked {len(again)} runs where the first left {len(whole) - len(left)} unwalked of {len(whole)}"] * (len(again) != len(whole) - len(left))
            + [f"a third walk ended with {third} and walked {len(more)} runs of a document wholly held"] * bool(third or more))


def started_twice():
    """O20: a bare walk begun while another is part way walks what that one has not, and the first then walks nothing the second finished."""
    path, inner, begun = a_document_of("twice"), [], []

    def other(period):
        if period == CHECKED // 4 and not begun:
            begun.append(period)
            inner.append(bare_counted(path))
    code, mine = bare_counted(path, at_period=other)
    if not inner:
        return ["the second walk was never begun"]
    theirs = inner[0][1]
    filed = places_filed(path)
    twice = sorted({str(held.place(r)) for r in mine} & {str(held.place(r)) for r in theirs})
    return ([f"the walks ended with {code} and {inner[0][0]}"] * bool(code or inner[0][0])
            + [f"both walked {k}" for k in twice]
            + [f"the results hold {len(filed)} runs where the two walked {len(mine) + len(theirs)}"] * (len(filed) != len(mine) + len(theirs))
            + ["the second walk walked nothing"] * (not theirs))


def a_study(name):
    """A folder of three clips fed by a selector, a region file of two shapes named for the first,
    one of one shape for the second and none for the third, and a document of region, gray and a
    reduce whose region file a selector finds by the video's name."""
    folder = Path(SCRATCH) / name
    folder.mkdir()
    for n, (video, shapes) in enumerate((("a", ("left", "right")), ("b", ("left",)), ("c", ()))):
        clip(folder / f"{video}.avi", CHECKED + n)
        if shapes:
            boxes = {"left": [[2, 2], [30, 2], [30, 40], [2, 40]], "right": [[34, 6], [60, 6], [60, 44], [34, 44]]}
            (folder / f"{video}-geometry.json").write_text(json.dumps({"plate": [48, 64], "shapes": [{"name": s, "polygon": boxes[s]} for s in shapes]}), encoding="utf-8")
    doc = D.Document(video="a.avi")
    doc.add_node(D.VIDEO_TOOL)
    rule = {"folder": ".", "recurse": False, "order": "name", "choice": ""}
    doc.add_node("file", (0.0, 0.0), {**rule, "pattern": "*.avi"}, "videos")
    doc.add_node("file", (0.0, 100.0), {**rule, "pattern": "{video}-geometry.json"}, "shapes")
    for nid, tool, src in (("region", "region", D.VIDEO_TOOL), ("gray", "gray", "region"), ("below", "reduce", "gray")):
        doc.add_node(tool, (0.0, 100.0 * len(doc.nodes)), None, nid)
        doc.connect(src, nid)
    doc.connect("videos", D.VIDEO_TOOL)
    doc.connect("shapes", "region", "geometry")
    doc.resolve({e.name: e.module for e in TOOLS})
    doc.node("region").params.update({"serve clip": False, "choice": "left"})
    D.save(doc, folder / "doc.json")
    return str(folder / "doc.json")


def every_video_and_region():
    """O21: a bare walk of a document of a folder of videos files each region of each video's own region file in a results file of its own, says the video that has no region file, and run again walks nothing."""
    path, lines, say = a_study("study"), [], bare.say
    bare.say = lambda **line: lines.append(line)
    try:
        code, walked = bare_counted(path)
        again, more = bare_counted(path)
    finally:
        bare.say = say
    homes = {of for of, *_ in held.Folder(held.path_for(path)).places()}
    told = [line for line in lines if "c.avi" in json.dumps(line) and "geometry" in json.dumps(line)]
    refused = [line["refused"] for line in lines if "refused" in line]
    return ([f"the results hold {len(homes)} files where the videos' region files have 3 regions; the walk refused: {refused[:1]}"] * (len(homes) != 3)
            + [f"the walk walked {len(walked)} runs, not one a region"] * (len(walked) != 3)
            + ["the video with no region file was not said with why"] * (not told)
            + [f"a second walk walked {len(more)} runs"] * bool(more))


def a_region_added():
    """O23: a region added to one video's region file is the one thing the next bare walk of the study walks, and nothing held is let go."""
    path = a_study("added")
    bare_counted(path)
    before = places_filed(path)
    file = Path(path).parent / "b-geometry.json"
    shapes = json.loads(file.read_text(encoding="utf-8"))
    shapes["shapes"].append({"name": "right", "polygon": [[34, 6], [60, 6], [60, 44], [34, 44]]})
    file.write_text(json.dumps(shapes), encoding="utf-8")
    code, walked = bare_counted(path)
    after = places_filed(path)
    return ([f"the walk walked {len(walked)} runs where one region was added"] * (len(walked) != 1)
            + [f"{len(set(before) - set(after))} of the {len(before)} runs held before are not held after"] * bool(set(before) - set(after))
            + [f"the results hold {len(after)} runs, not the {len(before)} held and the one added"] * (len(after) != len(before) + 1))


def a_tool_wired_in_below():
    """O24: a tool wired in below what is held is walked by the next bare walk with no node above it computed again, and nothing held is let go."""
    path, tools = a_study("wired"), {e.name: e.module for e in TOOLS}
    gray, calls = tools["gray"], [0]
    run = gray.run

    def counted(*a, **k):
        calls[0] += 1
        return run(*a, **k)
    gray.run = counted
    try:
        bare_counted(path)
        first = calls[0]
        doc = D.load(path, tools)
        doc.add_node("smooth", (0.0, 900.0), None, "after")
        doc.connect("below", "after")
        doc.resolve(tools)
        D.save(doc, path)
        calls[0] = 0
        code, walked = bare_counted(path)
    finally:
        gray.run = run
    lacking = [run.home for run in held.Folder(held.path_for(path)).load() if not {"below", "after"} <= set(run.results)]
    return ([f"the first walk never ran gray, so the count shows nothing"] * (not first)
            + [f"the walk held {len(walked)} runs, not one a region"] * (len(walked) != 3)
            + [f"gray, above the node wired in, was run {calls[0]} times again where the first walk ran it {first}"] * bool(calls[0])
            + [f"{len(lacking)} of the runs held after lack the result held before or the new node's"] * bool(lacking))


def a_video_unopened_and_a_rule_that_raises():
    """O25: a bare walk of a study says the video no decoder opens and walks the rest, and one of a tool whose configured raises says so of each video and walks none of them under one region for all."""
    path, ruled, lines, say = a_study("unopened"), a_study("ruled"), [], bare.say
    (Path(path).parent / "a.avi").write_bytes(b"no container")
    region = {e.name: e.module for e in TOOLS}["region"]
    was = region.configured

    def raising(params):
        raise ValueError("no rule")
    bare.say = lambda **line: lines.append(line)
    try:
        try:
            code, walked = bare_counted(path)
        except Exception as e:
            code, walked = f"raised {type(e).__name__}", []
        of_a = [line for line in lines if "failed" in line and "a.avi" in json.dumps(line)]
        del lines[:]
        region.configured = raising
        again, more = bare_counted(ruled)
    finally:
        bare.say, region.configured = say, was
    told = [line for line in lines if "skipped" in line and "no rule" in line.get("why", "")]
    return ([f"the walk of a study whose first video no decoder opens ended with {code}, not 1"] * (code != 1)
            + [f"it walked {len(walked)} runs where one region of one video was left to walk"] * (len(walked) != 1)
            + ["the video no decoder opens was not said with why"] * (not of_a)
            + [f"the walk under a configured that raises ended with {again} and walked {len(more)} runs"] * (again != 1 or bool(more))
            + [f"{len(told)} videos were said with what configured raised, not the two it was asked of"] * (len(told) != 2))


def the_set_listed_and_shown():
    """O22: a player lists every video and region of the study with what is held of each and why one cannot be walked, and showing another of them serves it without a walk and leaves the document and its file as they were."""
    path = a_study("listed")
    bare_counted(path)
    win = window.PlayerWindow(path, "t", TOOLS)
    if win.playing:
        win.toggle_play()
    settled(win)
    win.save_document()     # the shapes its first video's file loaded are the document's from here
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    win._list_the_set()
    while win._set_list.timer.isActive():
        win._set_list.turn()
    the = win._set_list.set
    stated = [the.stating.stated[each] for video in the.stating.videos for each in the.stating.eaches[video]]
    shown = next((n for n, s in enumerate(stated) if s.each == the.shown), None)
    said = [(os.path.basename(s.each.video), [v for *_, v in s.each.chosen], s.held == s.of > 0, bool(s.cannot)) for s in stated]
    want = [("a.avi", ["left"], True, False), ("a.avi", ["right"], True, False), ("b.avi", ["left"], True, False), ("c.avi", [], False, True)]
    win.show_each(stated[2].each)
    settled(win)
    p = win.graph.snapshot()
    there = (os.path.basename(win.decoder.path), win.doc.node("region").params["choice"], len(win.doc.node("region").params["shapes"]))
    served = win.runs.over(0, win.count, win._chain(), (0, win.count)) is not None
    differs = win.differs()
    win.save_document()
    with open(path, encoding="utf-8", newline="") as f:
        saved = f.read()
    win.show_each(None)
    settled(win)
    back = (os.path.basename(win.decoder.path), len(win.doc.node("region").params["shapes"]), win.differs())
    win._unload()
    win.close()
    return ([f"the set is listed as {said}"] * (said != want)
            + ["the video with no region file is not said with why"] * ("matched nothing" not in stated[3].cannot)
            + [f"the document's own is row {shown}, not the first"] * (shown != 0)
            + [f"b under left shown is {there}"] * (there != ("b.avi", "left", 1))
            + ["what a bare walk filed of the one shown is not served"] * (not served)
            + ["showing another of the set made the document differ"] * differs
            + ["a save while another is shown wrote another document"] * (json.loads(saved) != json.loads(text))
            + [f"the document's own shown again is {back}"] * (back != ("a.avi", 2, False)))


def stored():
    """Every file under the store's folder."""
    return {str(Path(d) / f) for d, _, fs in os.walk(store.folder()) for f in fs}


def window_first():
    """O9: a window walked at three places and the document saved holds nothing, writes no run to
    the results and no file to the store, a clip walk then holds what a clip walk alone holds,
    and with it walked there and an edit below the period, what a clip walk of the edited document holds."""
    had = stored()
    held.Folder.add = WRITE
    try:
        win = opened("first")
        for at in (0, 2 * PERIOD + 1, CHECKED * PERIOD // 2):
            win.set_window(at, win.window_[1], by=HAND)
            settled(win)
        win.save_document()
        win._write_held(wait=True)
    finally:
        held.Folder.add = lambda self, *a: []
    said = [f"{len(list(win.runs))} runs held of a window's walks alone"] * bool(list(win.runs))
    written = held.Folder(held.path_for(win.doc.path)).load()
    said += [f"the results hold {len(written)} runs of a window's walks alone"] * bool(written)
    said += [f"the store holds {f} of a window's walks alone" for f in sorted(stored() - had)]
    win._toggle_clip()
    settled(win)
    by_clip = opened("first-alone")
    by_clip._toggle_clip()
    settled(by_clip)
    want = holds(by_clip)
    said += [f"after the windows: {d}" for d in apart(want, holds(win))]
    win.doc.node("smooth").params["reach"] += 2
    win._params_changed("smooth")
    for at in (3 * PERIOD, 0):
        win.set_window(at, win.window_[1], by=HAND)
        settled(win)
    alone = opened("alone")
    alone.doc.node("smooth").params["reach"] += 2
    alone._params_changed("smooth")
    alone._toggle_clip()
    settled(alone)
    want = holds(alone)
    return said + [f"a clip walk holds {len(want)} results and none"] * (not want) + apart(want, holds(win))


WINDOWS = (("inside a period", 5 * PERIOD + 1, 2), ("over two whole periods", 3 * PERIOD - 2, 2 * PERIOD),
           ("cutting periods at both edges", 2 * PERIOD + 2, 2 * PERIOD),
           ("between two of the gate's runs", 3 * PERIOD + KEPT, PERIOD - KEPT - 1))    # rows of a cut only where a cut reads past its gate's run


def drawn(win, nid, s, n):
    """(the rows of the window `nid`'s line covers, those of them said best effort)."""
    rows, best = set(), set()
    for line in win.plot.lines[nid].pieces if nid in win.plot.lines else []:
        got = set(range(line.start, line.start + len(line.values))) & set(range(s, s + n))
        rows |= got
        best |= got if line.best else set()
    return rows, best


def lines_over(win, when, cut_off):
    """What of the period's rows in each of WINDOWS the lines below it miss, and where they are said
    best effort other than at a period cut off at the window's edge, where `cut_off` says they are."""
    said = []
    for name, s, n in WINDOWS:
        win.set_window(s, n, by=HAND)
        settled(win)
        window, cuts = set(range(s, s + n)), [] if cut_off and WAITS else cuts_of(win.count)
        want = {r for a, b in cuts for r in range(a, b)} & window
        edges = {r for a, b in cuts if a < s or b > s + n for r in range(a, b)} & window if cut_off else set()
        for nid in (nid for nid, *_ in BELOW):
            rows, best = drawn(win, nid, s, n)
            said += [f"{when}, a window {name}: {nid} draws {len(rows & want)} of its {len(want)} rows of periods"] * (rows != want)
            said += [f"{when}, a window {name}: {nid} is best effort at {len(best)} rows and is to be at {len(edges)}"] * (best != edges)
    return said


def window_shows():
    """O10: the series nodes the plot has no line of, in a player opened and no clip walk asked, and
    after one; and over windows inside a period, over whole ones and cutting them, the period's rows
    the lines below it miss, best effort at a period cut off at the window's edge before a clip walk alone."""
    win = opened("shows")
    nodes = {"gate", *(nid for nid, *_ in BELOW), *(["gate2"] if NESTED else [])}
    said = [f"no line of {nid} before a clip walk" for nid in sorted((nodes & {"gate"} if WAITS else nodes) - set(win.plot.lines))]
    if WAITS and "waits on" not in (standing := win.graph.standing("period")):
        said.append(f"before a clip walk the cutting node does not say it waits: {standing!r}")
    said += lines_over(win, "before a clip walk", True)
    win._toggle_clip()
    settled(win)
    win.set_window(0, round(10 * win.fps), by=HAND)
    settled(win)
    said += [f"no line of {nid} after a clip walk" for nid in sorted(nodes - set(win.plot.lines))]
    return said + lines_over(win, "after a clip walk", False)


BY_NAME = {e.name: e.module for e in TOOLS}
DETECT = BY_NAME["detect"]     # O11's and O14's frame node


def tables_home(name):
    """A folder of a clip of CHECKED cuts and a document of gray, threshold, detect and size over it."""
    home = Path(SCRATCH) / name
    home.mkdir()
    doc = D.from_tools([BY_NAME[n] for n in ("gray", "threshold", "detect", "size")], "v.avi")
    clip(home / "v.avi", CHECKED)
    D.save(doc, home / "doc.json")
    return home


def copied(home, name):
    """The document, clip and results of `home` copied to a folder `name` of nothing else."""
    away = Path(SCRATCH) / name
    away.mkdir()
    for f in ("doc.json", "v.avi"):
        (away / f).write_bytes((home / f).read_bytes())
    results = Path(held.path_for("doc.json")).name
    shutil.copytree(home / results, away / results)
    return away


def player(folder):
    """A player on the document saved in `folder`, not playing, its worker not turned."""
    win = window.PlayerWindow(str(folder / "doc.json"), "t", TOOLS)
    if win.playing:
        win.toggle_play()
    return win


def saved_full_run(name):
    """A folder `name` whose document had a clip walk and was saved, its results written, and
    what its player held; the caller sets held.Folder.add to WRITE first."""
    home = tables_home(name)
    first = player(home)
    turned(first)
    first._toggle_clip()
    settled(first)
    first.save_document()
    return home, holds(first)


def served_unwalked(want, folder, tool=None):
    """A player of the document in `folder`, opened and turned with `tool`, detect with none,
    counted, and what of `want` it does not serve, or the rows the tool ran at for a walk: at any
    but the playhead's, which the display draws and no results hold."""
    tool = tool or DETECT
    ran, run = [], tool.run
    tool.run = lambda frames, row, params: (ran.append(row), run(frames, row, params))[1]
    try:
        win = player(folder)
        got = holds(win)
        turned(win)
    finally:
        tool.run = run
    walked = [r for r in ran if r != win.row]
    return win, [f"the first player holds {len(want)} results and none"] * (not want) + apart(want, got) + (
        [f"{tool.NAME} ran at {len(walked)} rows besides the playhead's as it opened"] * bool(walked))


def saved_cut_run(name):
    """A folder `name` of the cutter's own document, a clip walk made and the document saved with
    its results, and what its player held; the caller sets held.Folder.add to WRITE first."""
    first = opened(name)
    first._toggle_clip()
    settled(first)
    first.save_document()
    return Path(SCRATCH) / name, holds(first)


def results_travel():
    """O11: a full run made and the document saved, the document and its results copied
    elsewhere and opened: every run the first player held is served without walking, of a document
    of tables and of the cutter's own."""
    held.Folder.add = WRITE
    try:
        home, want = saved_full_run("travels")
        said = served_unwalked(want, copied(home, "colleague"))[1]
        home, want = saved_cut_run("travels-cut")
        return said + [f"of the cutter's document: {d}" for d in served_unwalked(want, copied(home, "colleague-cut"), BY_NAME["gray"])[1]]
    finally:
        held.Folder.add = lambda self, *a: []


def other_code():
    """O14: a held run made under a tool's older code is served after the tool's code changes, and
    its node is marked as of other code, a node below a cut in time as one above: a full run saved, then detect's code said changed, as the
    process imported it and as its file lies, and a player of a copy opened; and the cutter's own
    document saved, reduce's code said changed and a player of a copy opened."""
    held.Folder.add = WRITE
    imported, on_disk = registry._IMPORTED[id(DETECT)], registry.code_print
    try:
        home, want = saved_full_run("other-code")
        registry._IMPORTED[id(DETECT)] = (DETECT, "other code")
        registry.code_print = lambda tool, seen=None: "other code" if tool is DETECT else on_disk(tool, seen)
        win, said = served_unwalked(want, copied(home, "other-code-away"))
        marks = {}
        win.pane.set_stale = lambda nid, tip: marks.__setitem__(nid, bool(tip))
        win._show_stale()
        detect = next(n.id for n in win.doc.nodes if n.tool == "detect")
        said += [f"{detect} is not marked as of other code"] * (not marks.get(detect))
        reduce_ = BY_NAME["reduce"]
        home, want = saved_cut_run("other-code-cut")
        registry.code_print = lambda tool, seen=None: "other code" if tool is reduce_ else on_disk(tool, seen)
        cut, unserved = served_unwalked(want, copied(home, "other-code-cut-away"), BY_NAME["gray"])
        said += [f"of the cutter's document: {d}" for d in unserved]
        marks = {}
        cut.pane.set_stale = lambda nid, tip: marks.__setitem__(nid, bool(tip))
        cut._show_stale()
        return said + [f"{nid}, of a tool of other code and below a cut in time, is not marked" for nid, tool, _ in BELOW if tool == "reduce" and not marks.get(nid)]
    finally:
        held.Folder.add, registry.code_print = (lambda self, *a: []), on_disk
        registry._IMPORTED[id(DETECT)] = imported


def walked_again(win):
    """A clip walk of `win` turned to its end, asked where an edit left none under way."""
    settled(win)
    if not win._clip_asked:
        win._toggle_clip()
        settled(win)


EDITS = (("a param below the cuts", "smooth", lambda node: node.params.update(reach=node.params["reach"] + 2)),
         *((("the cutter's gain", "period", lambda node: node.params.update(gain=2)),) if CUTTER == "gainpad" else ()),
         *((("the cutter's pad", "period", lambda node: node.params.update(pad=node.params["pad"] + 1)),) if PAD else ()),
         ("the gate's band", "gate", lambda node: setattr(node, "band", (101.0, 255.0))))


def edited_against_fresh():
    """O1: a clip walk held, then a param below the cuts, the cutter's own where it has one and
    the gate's band edited, a clip walk after each: every result a fresh player of the document
    as edited holds, the edited player holds the same."""
    win, said = opened("edited"), []
    win._toggle_clip()
    settled(win)
    for n, (what, nid, edit) in enumerate(EDITS):
        edit(win.doc.node(nid))
        win._params_changed(nid)
        walked_again(win)
        folder = Path(SCRATCH) / f"fresh-{n}"
        folder.mkdir()
        D.save(D.Document.from_dict(win.doc.to_dict(), BY_NAME), folder / "doc.json")
        fresh = player(folder)
        turned(fresh)
        fresh._toggle_clip()
        settled(fresh)
        want, got = holds(fresh), holds(win)
        said += [f"after {what}: a fresh player holds {len(want)} results and none"] * (not want)
        said += [f"after {what}: {d}" for d in apart(want, {k: v for k, v in got.items() if k in want})]
    return said


def a_cutter_raises():
    """raises: a cutting node whose cut_extents raises says what was raised, no node below it is
    fed and a clip walk holds no result of one; the param that raised put back, a clip walk holds
    what a fresh player holds; and raising again with those held, the node says so again and no
    line below it is drawn."""
    raising, below = BY_NAME["raising"], tuple(nid for nid, *_ in BELOW)
    folder = Path(SCRATCH) / "raises"
    folder.mkdir()
    doc = D.Document(video=clip(folder / "v.avi", CHECKED))
    doc.add_node(D.VIDEO_TOOL)
    for nid, tool, src, into in (("gray", "gray", D.VIDEO_TOOL, None), ("gate", "reduce", "gray", None), ("cutn", "raising", "gray", None),
                                 ("cutn", None, "gate", "gate"), *((n, t, "cutn" if s == LOWEST else s, None) for n, t, s in BELOW)):
        if tool is not None:
            doc.add_node(tool, (0.0, 100.0 * len(doc.nodes)), None, nid)
        doc.connect(src, nid, *([into] if into else []))
    doc.node("gate").band = (100.0, 255.0)
    D.save(doc, folder / "ok.json")
    doc.node("cutn").params["raises"] = True
    D.save(doc, folder / "doc.json")

    def refused(win, when):
        said = [f"{when}: the cutting node says {win.graph.standing('cutn')!r}"] * (raising.SAID not in win.graph.standing("cutn"))
        said += [f"{when}: {nid} is fed" for nid in below if win.graph.entry(nid).fed]
        return said + [f"{when}: a line of {nid} is drawn" for nid in below if nid in win.plot.lines and win.plot.lines[nid].pieces]

    win = player(folder)
    settled(win)
    win._toggle_clip()
    settled(win)
    said = refused(win, "opened raising") + [f"opened raising: {k} is held" for k in holds(win) if k[0] in below]
    win.doc.node("cutn").params["raises"] = False
    win._params_changed("cutn")
    walked_again(win)
    fresh = window.PlayerWindow(str(folder / "ok.json"), "t", TOOLS)
    if fresh.playing:
        fresh.toggle_play()
    turned(fresh)
    fresh._toggle_clip()
    settled(fresh)
    want = holds(fresh)
    said += [f"no longer raising: a fresh player holds results of {sorted({k[0] for k in want})} alone"] * (not set(below) <= {k[0] for k in want})
    said += [f"no longer raising: {d}" for d in apart(want, holds(win))]
    win.doc.node("cutn").params["raises"] = True
    win._params_changed("cutn")
    settled(win)
    return said + refused(win, "raising again")


TOOL = sys.monitoring.COVERAGE_ID
EVENTS = sys.monitoring.events.LINE | sys.monitoring.events.JUMP


CLOCKED = ("machine.py", "ledger.py", "catalogue.py")      # the monitor's: turned by the clock, so their steps follow how long a run took


def named(code, frame):
    fn = code.co_filename
    if fn == "<string>":      # a dataclass's __eq__, which a search by equality runs once a candidate; the monitor's own are left out with its modules
        of = type(frame.f_locals.get("self")).__module__.rsplit(".", 1)[-1] + ".py"
        return None if of in CLOCKED else f"generated:{code.co_name}"
    own = "sieve_player" in fn or os.sep + "tools" + os.sep in fn
    return f"{Path(fn).name}:{code.co_name}" if own and Path(fn).name not in CLOCKED else None


def stepped(act, prof=None):
    """function of the player or a tool -> its lines run and jumps back over `act()`, `prof` a
    cProfile enabled over the same where one is handed."""
    steps, names = {}, {}

    def step(code, *_):
        name = names.get(code)
        if name is None:
            name = names[code] = named(code, sys._getframe(1)) or False
        if name is False:
            return sys.monitoring.DISABLE
        steps[name] = steps.get(name, 0) + 1

    sys.monitoring.use_tool_id(TOOL, "miniature")
    sys.monitoring.register_callback(TOOL, sys.monitoring.events.LINE, step)
    sys.monitoring.register_callback(TOOL, sys.monitoring.events.JUMP, step)
    sys.monitoring.set_events(TOOL, EVENTS)
    if prof:
        prof.enable()
    act()
    if prof:
        prof.disable()
    sys.monitoring.set_events(TOOL, 0)
    sys.monitoring.free_tool_id(TOOL)
    return steps


def walked(cuts, callers=False):
    """Over a clip walk of `cuts` cuts turned to its end: function of the player or a tool -> its
    lines run and jumps back; the cuts held; with `callers` a cProfile of the same; and the player."""
    win = opened(str(cuts), cuts)
    prof = cProfile.Profile() if callers else None
    steps = stepped(lambda: (win._toggle_clip(), settled(win)), prof)
    return steps, sum(run.cut is not None for run in win.runs), prof, win


def param_edited(win):
    """(the steps of the player and the tools over a param edited below the cuts before the worker
    has a turn, those until everything it made stale is walked again)."""
    def edit():
        win.doc.node("smooth").params["reach"] += 2
        win._params_changed("smooth")
    return sum(stepped(edit).values()), sum(stepped(lambda: walked_again(win)).values())


def window_moved(win):
    """The steps of the player and the tools over the window moved to the middle of the clip and turned to its end."""
    return sum(stepped(lambda: (win.set_window(win.count // 2, win.window_[1], by=HAND), settled(win))).values())


failed = False
if LARGE:
    small, held_small, _, win_small = walked(SMALL)
    large, held_large, prof, win_large = walked(LARGE, bool(os.environ.get("MINIATURE_WHY")))
    moved_small, moved_large = window_moved(win_small), window_moved(win_large)
    moved_grew = moved_large > GROWS * moved_small
    print(f"a window moved: {moved_small} steps with {SMALL} cuts held, {moved_large} with {LARGE}, "
          f"{window_moved(opened(f'{SMALL}-unheld', SMALL))} with none held of {SMALL}")
    print(f"{TREE.name}, cut by {CUTTER}: {held_small} of {SMALL} cuts held, {held_large} of {LARGE}; steps a cut {sum(small.values()) / SMALL:.0f} and {sum(large.values()) / LARGE:.0f}")
    grew = sorted(((large[f] / LARGE) / (n / SMALL), large[f] / LARGE, n / SMALL, f) for f, n in small.items()
                  if n >= SMALL and f in large and large[f] / LARGE > GROWS * n / SMALL)
    for ratio, at_large, at_small, f in grew[::-1][:SHOWN]:
        print(f"  grows {ratio:5.1f}x  {at_small:9.1f} -> {at_large:9.1f} steps a cut  {f}")
    (once_small, after_small), (once_large, after_large) = param_edited(win_small), param_edited(win_large)
    once_grew, after_grew = once_large > GROWS * once_small, after_large / LARGE > GROWS * after_small / SMALL
    print(f"a param edited below the cuts: at once {once_small} steps with {SMALL} cuts held and {once_large} with {LARGE} ({once_large / once_small:.2f}x), "
          f"until walked again {after_small / SMALL:.0f} steps a cut and {after_large / LARGE:.0f} ({(after_large / LARGE) / (after_small / SMALL):.2f}x)")
    failed = bool(grew) or moved_grew or once_grew or after_grew or (held_small, held_large) != (SMALL * (1 + NESTED), LARGE * (1 + NESTED))
    if (held_small, held_large) != (SMALL * (1 + NESTED), LARGE * (1 + NESTED)):
        print("O7 is not shown: the cuts were not all walked and held")
    else:
        print(f"O7 {'fails' if grew or moved_grew or once_grew or after_grew else 'holds'}: {len(grew)} functions' steps a cut grew past {GROWS}x from {SMALL} cuts to {LARGE}, "
              f"a window moved {'grew' if moved_grew else 'did not grow'} past {GROWS}x ({moved_large / moved_small:.2f}x), "
              f"a param edited {'grew' if once_grew else 'did not grow'} at once and its steps a cut {'grew' if after_grew else 'did not grow'} until walked again")
    if prof:
        pstats.Stats(prof, stream=sys.stdout).strip_dirs().print_callers(os.environ["MINIATURE_WHY"])
for oracle, check in (("O1", edited_against_fresh), ("O8", bare_and_clip), ("O8", bare_document_and_clip), ("O9", window_first), ("O10", window_shows), ("O11", results_travel),
                      ("O14", other_code), ("O15", two_writers), ("O16", past_its_bytes), ("O17", tuned_under_a_size), ("O18", moved_by_accident),
                      ("O19", killed_and_run_again), ("O20", started_twice), ("O21", every_video_and_region), ("O22", the_set_listed_and_shown),
                      ("O23", a_region_added), ("O24", a_tool_wired_in_below), ("O25", a_video_unopened_and_a_rule_that_raises),
                      ("raises", a_cutter_raises)):
    try:
        said = check()
    except Exception as e:
        said = [f"{type(e).__name__}: {e}"]
    print(f"{oracle} {'fails' if said else 'holds'}: {check.__doc__.split(':', 1)[1].strip().split(chr(10))[0] if not said else ''}"
          + "".join(f"\n  {line}" for line in said[:SHOWN]) + (f"\n  and {len(said) - SHOWN} more" if len(said) > SHOWN else ""))
    failed = failed or bool(said)
sys.stdout.flush()
os._exit(1 if failed else 0)
