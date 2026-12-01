"""What is kept of a configured set is what working it out from nothing says, after each thing that moves it, and is worked out again only of what moved; what the list of it shows and asks to be walked is what was chosen in it."""
import json
import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import numpy as np

from sieve_player import configured, decoder, held, setlist, store
from sieve_player import document as D
from sieve_player.heldwalks import held_chain
from sieve_player.setlist import TheSet
from sieve_player.stating import KEPT, STILL_WRITTEN_NS, Kept, Stating
from tools import file, gray, reduce, region

BOX = [[2, 2], [30, 2], [30, 40], [2, 40]]
TOOLS = {"file": file, "region": region, "gray": gray, "reduce": reduce}


def geometry(tmp_path, video, shapes):
    (tmp_path / f"{video}-geometry.json").parent.mkdir(exist_ok=True)
    (tmp_path / f"{video}-geometry.json").write_text(json.dumps({"plate": [48, 64], "shapes": [{"name": s, "polygon": BOX} for s in shapes]}), encoding="utf-8")


def a_set(tmp_path, videos, serve=False):
    """A saved document of every `<name>.avi` under tmp_path, to any depth, each cut by the regions its own `<name>-geometry.json` names and reduced below them."""
    for video, shapes in videos:
        (tmp_path / f"{video}.avi").parent.mkdir(exist_ok=True)
        (tmp_path / f"{video}.avi").write_bytes(video.encode())
        if shapes:
            geometry(tmp_path, video, shapes)
    doc = D.Document(video=f"{videos[0][0]}.avi")
    doc.add_node(D.VIDEO_TOOL)
    doc.add_node("file", (0.0, 0.0), {"pattern": "*.avi", "recurse": True}, "videos")
    doc.add_node("file", (0.0, 0.0), {"pattern": D.VIDEO_NAME + "-geometry.json", "recurse": True}, "shapes")
    for tool in ("region", "gray", "reduce"):
        doc.add_node(tool, (0.0, 0.0), {"serve clip": serve} if tool == "region" else None, tool)
    doc.connect(D.VIDEO_TOOL, "region")
    doc.connect("region", "gray")
    doc.connect("gray", "reduce")
    doc.connect("videos", D.VIDEO_TOOL)
    doc.connect("shapes", "region", "geometry")
    doc.resolve(TOOLS)
    D.save(doc, tmp_path / "doc.sieve")
    return doc


def test_what_is_kept_of_a_set_is_what_from_nothing_says_after_each_thing_that_moves_it_and_only_what_moved_is_worked_out_again(tmp_path, monkeypatch):
    doc = a_set(tmp_path, (("a", ("left", "right")), ("b", ("left",)), ("c", ())))
    folder = held.Folder(held.path_for(doc.path))
    planned, read = [], []
    state, whole = configured.stated_each, decoder.footage_print
    monkeypatch.setattr(configured, "stated_each", lambda doc, tools, each, *more: planned.append(name(each)) or state(doc, tools, each, *more))
    monkeypatch.setattr(decoder, "footage_print", lambda path: read.append(path) or whole(path))
    name = lambda each: (os.path.basename(each.video), *(v for *_, v in each.chosen))
    later = lambda: time.time_ns() + 10 * STILL_WRITTEN_NS      # every file here was written long before it is read
    s = Stating(doc, TOOLS, folder, now=later)

    def settled():
        """Steps to the end; the Eaches planned on the way, having found no step planned two and what is kept to be what from nothing says."""
        del planned[:]
        while True:
            before = len(planned)
            if s.step() is None:
                break
            assert len(planned) - before <= 1
        got = list(planned)
        assert [s.stated[each] for video in s.videos for each in s.eaches[video]] == configured.stated(doc, TOOLS, folder)
        return sorted(got)

    assert s.step() is True and [os.path.basename(v) for v in s.videos] == ["a.avi", "b.avi", "c.avi"] and not read     # the videos are there before any is read
    s.want([s.videos[1]])
    s.step()
    s.step()
    assert planned == [("b.avi", "left")]                                           # what is wanted is first
    assert settled() == [("a.avi", "left"), ("a.avi", "right"), ("c.avi",)]
    of_a_left = s.stated[s.eaches[s.videos[0]][0]]
    assert not of_a_left.cannot and of_a_left.reads

    def after(move):
        move()
        s.look_again()
        return settled()

    assert after(lambda: None) == []                                                # nothing moved
    assert after(lambda: (tmp_path / "a.avi").write_bytes(b"another")) == [("a.avi", "left"), ("a.avi", "right")]
    assert after(lambda: geometry(tmp_path, "b", ("left", "right"))) == [("b.avi", "left"), ("b.avi", "right")]
    assert after(lambda: geometry(tmp_path, "c", ("left",))) == [("c.avi", "left")]             # a region file where none was
    assert after(lambda: (tmp_path / "b-geometry.json").unlink()) == [("b.avi",)]
    of_a_left = s.stated[s.eaches[s.videos[0]][0]]
    os.makedirs(folder.path, exist_ok=True)
    assert after(lambda: [open(path, "wb").close() for path in of_a_left.reads]) == [("a.avi", "left"), ("a.avi", "right")]     # a run another process filed in the video's results file
    assert after(lambda: (tmp_path / "d.avi").write_bytes(b"d")) == [("d.avi",)]                # the selector matches one more
    assert after(lambda: (tmp_path / "d.avi").unlink()) == [] and len(s.videos) == 3
    s.moved(s.videos[0])
    assert settled() == [("a.avi", "left"), ("a.avi", "right")]
    s = Stating(a_set(tmp_path, (("a", ("left",)),), serve=True), TOOLS, folder, now=later)
    doc = s.doc
    assert ("a.avi", "left") in settled() and after(lambda: None) == []      # one a walk still writes a cut file of is planned again when it is said to have moved, and not at a look
    s.moved(s.videos[0])
    assert ("a.avi", "left") in settled()

    def another_session(under="u", now=later):
        nonlocal s
        s = Stating(doc, TOOLS, folder, Kept(os.path.join(folder.path, KEPT), under, now), now)
        return settled()

    everything = lambda: sorted(name(each) for each in configured.the_set(doc, TOOLS))
    assert another_session() == everything() and another_session() == []                                   # what one session said, the next takes
    geometry(tmp_path, "b", ("left", "right"))
    assert another_session() == [("b.avi", "left"), ("b.avi", "right")] and another_session() == []
    pending = s.stated[s.eaches[s.videos[0]][0]]
    os.makedirs(next(r for r in pending.reads if not r.startswith(folder.path)))    # as a clip of it landing makes or moves its folder
    assert another_session() == [("a.avi", "left")]
    os.rmdir(next(r for r in pending.reads if not r.startswith(folder.path)))      # as its clip deleted
    assert another_session() == [("a.avi", "left")]
    assert another_session("another document") == everything()
    kept = os.path.join(folder.path, KEPT)
    with open(kept, encoding="utf-8") as f:
        lines = [line for line in f.read().split("\n") if line]
    with open(kept, "w", encoding="utf-8", newline="\n") as f:      # as a process ended in its last line, after lines that are no line of it
        f.write("\n".join([*lines[:-1], "[1, 2]", json.dumps(["another document", s.videos[0], 0, 0, 0]), lines[-1][:len(lines[-1]) // 2]]))
    last = json.loads(lines[-1])[1]
    assert another_session("another document") == [n for n in everything() if n[0] in {os.path.basename(v) for v in (s.videos[0], last)}]
    assert another_session("another document") == []
    assert another_session("kept at no time", lambda: 0) == everything() == another_session("kept at no time", lambda: 0)      # a file changed too near its reading is not kept
    s.look_again()
    assert settled() == everything()                                 # nor trusted at the next look
    with open(kept, "a", encoding="utf-8", newline="\n") as f:
        f.write("[1, 2]\n" * 200)
    assert another_session() == [] and "[1, 2]" not in open(kept, encoding="utf-8").read()
    assert another_session("another document") == []                 # a file made again keeps the lines of another digest
    with monkeypatch.context() as raising:
        raising.setattr(configured, "filed_under", lambda *a: 1 / 0)
        assert another_session("a rule raises") == everything()
    assert another_session("a rule raises") == everything()          # what a rule raised is no answer kept


def test_a_cell_chosen_is_its_video_and_region_a_video_chosen_by_name_is_at_the_region_last_chosen_or_its_first_and_a_walk_of_what_is_chosen_is_of_it_alone(tmp_path):
    doc = a_set(tmp_path, (("am/a", ("left", "right")), ("am/b", ("left", "right")), ("pm/a", ("left",)), ("pm/d", ("other",))))     # two of one name, in two folders
    s = Stating(doc, TOOLS)
    while s.step() is not None:
        pass
    the = TheSet(s)
    am, pm = the.top.folders
    (a, b), (c, d) = am.videos, pm.videos
    right = the.eaches(b)[1]
    assert the.choose(right) == right and the.choose(a) == the.eaches(a)[1]
    assert the.choose(d) == the.eaches(d)[0] and the.choose(a) == the.eaches(a)[1]      # its first where it has none of that name, which the name is not then
    assert the.choose(pm) is None
    whole = configured.the_set(doc, TOOLS)
    for node, of in ((pm, [e for e in whole if e.video in (c.path, d.path)]), (a, [e for e in whole if e.video == a.path]), (right, [right]), (the.top, whole)):
        assert configured.the_set(doc, TOOLS, the.only(node)) == of and of


def test_a_region_is_said_held_only_of_a_run_a_walk_begun_now_is_served_from_the_first_row_over_all_its_videos_rows_and_of_the_tools_code_as_it_lies(tmp_path):
    doc = a_set(tmp_path, (("a", ("left",)),))
    (each,) = configured.the_set(doc, TOOLS)
    folder = held.Folder(held.path_for(doc.path), each.video, 40)
    p = configured.planned(doc, TOOLS, each)
    chain, made = held_chain(p, p.chain), configured._made_now(p)

    def held_with(start, rows, code=made):
        folder.clear()
        folder.add([held.Run(start, rows, {n: {"signal": np.zeros(rows), "key": k, "code": code.get(n)} for n, k in chain.keys.items()}, 0, None, None, chain.home)])
        said = configured.stated_each(doc, TOOLS, each, folder)
        return said.held, said.note

    of = configured.stated_each(doc, TOOLS, each, folder).of
    assert of and held_with(0, 40) == (of, "")
    assert held_with(5, 10) == held_with(0, 30) == (0, "held over part of its rows")                # a window played, a walk stopped short
    assert held_with(0, 40, {n: {n: "other"} for n in chain.keys}) == (0, "held under other code than the tools' files are now, and walked again")


def test_a_cell_chosen_in_the_list_states_no_video_and_lists_the_videos_no_more_and_a_walk_gone_on_from_a_video_states_that_one_and_none_with_no_list_shown(tmp_path, monkeypatch):
    from PySide6.QtCore import QProcess
    from PySide6.QtWidgets import QApplication

    from sieve_player.window import PlayerWindow

    QApplication.instance() or QApplication([])
    doc = a_set(tmp_path, (("am/a", ("left", "right")), ("am/b", ("left", "right")), ("pm/c", ("left",))))
    win = PlayerWindow(doc.path, "t", [file, region, gray, reduce])
    stated, listed = [], []
    state, matches = configured.stated_each, file.matches
    monkeypatch.setattr(configured, "stated_each", lambda doc, tools, each, *more: stated.append(os.path.basename(each.video)) or state(doc, tools, each, *more))
    monkeypatch.setattr(file, "matches", lambda folder, params: listed.append(params["pattern"]) or matches(folder, params))
    win._list_the_set()
    d = win._set_list

    def turned():
        while d.timer.isActive():
            d.turn()
        got = sorted(stated)
        del stated[:]
        return got

    assert turned() == ["a.avi", "a.avi", "b.avi", "b.avi", "c.avi"]
    a, b = d.set.top.folders[0].videos
    of_a = d.set.eaches(a)[0]
    del listed[:]
    d._into(d.set.top.folders[0])
    d.table.setCurrentIndex(d.videos.index(1, 2))
    assert win._shown == d.set.eaches(b)[1] == d.set.shown and turned() == [] and "*.avi" not in listed
    win._all_at = {"video": a.path, "region choice": "left"}       # as a line of a walk of the set named the one it is at
    win._walked_one()
    assert turned() == ["a.avi", "a.avi"]
    d.hide()
    win._walked_one()
    assert turned() == []
    was = win._stating[0]
    win.doc.node("reduce").params = {**win.doc.node("reduce").params, "method": "max"}
    d.show()
    win._look_at_the_set()
    assert win._stating[0] is not was and turned() == ["a.avi", "a.avi", "b.avi", "b.avi", "c.avi"]       # a param edited: all of it from nothing
    was = win._stating[0]
    monkeypatch.setenv(store.STORE_ENV, str(tmp_path / "another store"))
    win._look_at_the_set()
    assert win._stating[0] is not was                                # the store chosen anew: a cut file is looked for in another
    d.hide()
    win._list_the_set()
    turned()
    at = d.table.currentIndex()
    assert win._shown == d.set.eaches(b)[1] and (at.data(setlist.NODE), d.videos.folder) == (win._shown, d.set.top.folders[0])     # the list opened is at what is shown, and shows nothing by it
    walk = win._all = QProcess(win)
    win.show_each(of_a)
    assert win._all is walk                                          # another of the set shown leaves a walk of it under way
    win.close()
