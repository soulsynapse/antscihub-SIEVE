"""What is kept of a configured set is what working it out from nothing says, after each thing that moves it, and is worked out again only of what moved."""
import json
import os

from sieve_player import configured, decoder, held
from sieve_player import document as D
from sieve_player.stating import Stating
from tools import file, gray, reduce, region

BOX = [[2, 2], [30, 2], [30, 40], [2, 40]]
TOOLS = {"file": file, "region": region, "gray": gray, "reduce": reduce}


def geometry(tmp_path, video, shapes):
    (tmp_path / f"{video}-geometry.json").write_text(json.dumps({"plate": [48, 64], "shapes": [{"name": s, "polygon": BOX} for s in shapes]}), encoding="utf-8")


def a_set(tmp_path, videos):
    """A document of every `<name>.avi` under tmp_path, each cut by the regions its own `<name>-geometry.json` names and reduced below them."""
    for video, shapes in videos:
        (tmp_path / f"{video}.avi").write_bytes(video.encode())
        if shapes:
            geometry(tmp_path, video, shapes)
    doc = D.Document(video=f"{videos[0][0]}.avi")
    doc.add_node(D.VIDEO_TOOL)
    doc.add_node("file", (0.0, 0.0), {"pattern": "*.avi"}, "videos")
    doc.add_node("file", (0.0, 0.0), {"pattern": D.VIDEO_NAME + "-geometry.json"}, "shapes")
    for tool in ("region", "gray", "reduce"):
        doc.add_node(tool, (0.0, 0.0), {"serve clip": False} if tool == "region" else None, tool)
    doc.connect(D.VIDEO_TOOL, "region")
    doc.connect("region", "gray")
    doc.connect("gray", "reduce")
    doc.connect("videos", D.VIDEO_TOOL)
    doc.connect("shapes", "region", "geometry")
    doc.resolve(TOOLS)
    doc.path = str(tmp_path / "doc.sieve")
    return doc


def test_what_is_kept_of_a_set_is_what_from_nothing_says_after_each_thing_that_moves_it_and_only_what_moved_is_worked_out_again(tmp_path, monkeypatch):
    doc = a_set(tmp_path, (("a", ("left", "right")), ("b", ("left",)), ("c", ())))
    folder = held.Folder(held.path_for(doc.path))
    planned, read = [], []
    state, whole = configured.stated_each, decoder.footage_print
    monkeypatch.setattr(configured, "stated_each", lambda doc, tools, each, folder=None: planned.append(name(each)) or state(doc, tools, each, folder))
    monkeypatch.setattr(decoder, "footage_print", lambda path: read.append(path) or whole(path))
    name = lambda each: (os.path.basename(each.video), *(v for *_, v in each.chosen))
    s = Stating(doc, TOOLS, folder)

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
    s.moved(s.videos[0])                                                            # as whoever saw a cut file of it land says
    assert settled() == [("a.avi", "left"), ("a.avi", "right")]
