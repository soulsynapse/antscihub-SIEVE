"""Selector nodes, the video node's path input, and path inputs on tools."""
import os
import subprocess
import sys
import time
from types import SimpleNamespace as Tool

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from sieve_player import document as D  # noqa: E402
from sieve_player.graph import Graph  # noqa: E402
from sieve_player.registry import defaults  # noqa: E402
from tools import file, inrange  # noqa: E402

gray = Tool(NAME="gray", KIND="frame", EXPECTS="bgr", PRODUCES="gray", run=lambda f, r, p: f(r)[..., 0])
TOOLS = [file, gray]


class Dec:
    fps, count = 30.0, 3
    decodes = seeks = 0

    def __init__(self, path):
        self.path = self.footage_print = path

    def read(self, row):
        return None


def tree(tmp_path):
    """doc.json beside a.mp4 and b.mp4, with sub/c.mp4 below; b is newest."""
    for name in ("a.mp4", "b.mp4", "sub/c.mp4"):
        p = tmp_path / name
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(b"")
    now = time.time()
    os.utime(tmp_path / "a.mp4", (now - 20, now - 20))
    os.utime(tmp_path / "b.mp4", (now, now))
    os.utime(tmp_path / "sub" / "c.mp4", (now - 10, now - 10))
    doc = D.from_tools([file, gray])
    D.save(doc, tmp_path / "doc.json")
    return doc


def test_selector_feeds_the_video_node_and_the_registry_knows(tmp_path):
    doc = tree(tmp_path)
    assert doc.selector().id == "file" and D.is_selector(file)
    path, why = D.pick_video(doc, TOOLS)
    assert why == "" and path == os.path.normpath(tmp_path / "a.mp4")
    subprocess.check_call([sys.executable, "-m", "sieve_player.registry", "--check"])


def test_the_answer_is_written_into_video_relative_to_the_document(tmp_path):
    doc = tree(tmp_path)
    doc.node("file").params["order"] = "newest"
    D.pick_video(doc, TOOLS)
    D.save(doc, tmp_path / "doc.json")
    assert D.load(tmp_path / "doc.json").video == "b.mp4"
    doc.node("file").params.update(recurse=True, pattern="c.*")
    D.pick_video(doc, TOOLS)
    assert doc.video == os.path.join("sub", "c.mp4")


def test_neither_the_video_input_nor_a_selector_is_unfed(tmp_path):
    doc = tree(tmp_path)
    assert D.validate(doc, TOOLS) == []
    doc.disconnect("video")
    assert D.validate(doc, TOOLS) == []


def test_a_path_fits_only_a_path_input(tmp_path):
    doc = tree(tmp_path)
    doc.connect("file", "gray")
    assert [p.kind for p in D.validate(doc, TOOLS)] == ["type"]
    doc = tree(tmp_path)
    doc.connect("gray", "video")
    assert [(p.kind, p.where) for p in D.validate(doc, TOOLS) if p.kind == "type"] == [("type", "gray -> video")]


def test_runtime_selector_is_none_and_video_key_follows_the_file(tmp_path):
    doc = tree(tmp_path)
    path, _ = D.pick_video(doc, TOOLS)
    g = Graph(doc, Dec(path), TOOLS)
    assert g.compute("file", 0) is None and g.compute("file", 1) is None
    before = g.key("video")
    doc.remove_node("file")
    doc.add_node("file", params={**defaults(file), "order": "newest"})
    doc.connect("file", "video")
    path2, _ = D.pick_video(doc, TOOLS)
    assert path2 != path
    assert Graph(doc, Dec(path2), TOOLS).key("video") != before


def test_a_rule_matching_nothing_is_reported_on_the_video_node(tmp_path):
    from PySide6.QtWidgets import QApplication
    from sieve_player.window import PlayerWindow

    from tools import gray as real_gray

    QApplication.instance() or QApplication([])
    tree(tmp_path)
    doc = D.from_tools([file, real_gray])        # a window asks each tool for its settings widget
    doc.node("file").params["pattern"] = "*.nothing"
    D.save(doc, tmp_path / "doc.json")
    win = PlayerWindow(str(tmp_path / "doc.json"), "t", [file, real_gray])
    assert win.graph is None
    why = win.canvas.errors["video"]
    assert "file" in why and win.pane.video.info.text() == why      # names the selector; the pane says the same
    assert not win.pane.video.button.isEnabled()
    win.close()


def test_pick_resolves_against_a_tree_and_under_one_walk_answers_as_it_does_alone(tmp_path, monkeypatch):
    tree(tmp_path)
    folder = str(tmp_path)
    assert [os.path.basename(p) for p in file.matches(folder, defaults(file))] == ["a.mp4", "b.mp4"]
    assert os.path.basename(file.select(folder, {**defaults(file), "order": "newest"})) == "b.mp4"
    assert len(file.matches(folder, {**defaults(file), "recurse": True})) == 3
    assert file.select(folder, {**defaults(file), "folder": "sub", "pattern": "a*"}) is None
    (tmp_path / ".hid").mkdir()
    for name in (".hid/d.mp4", "sub/.e.mp4", "sub/C.MP4.txt"):
        (tmp_path / name).write_bytes(b"")
    rules = [{**defaults(file), "recurse": True, "pattern": p, "order": o} for p in ("*.mp4", "c.mp4", ".e.mp4", ".*", "sub/*.mp4", "nothing") for o in file.ORDERS]
    plain, kept, walks = [file.matches(folder, r) for r in rules], {}, []
    walk = os.walk
    monkeypatch.setattr(os, "walk", lambda *a, **k: walks.append(a) or walk(*a, **k))
    with file.one_walk(kept):
        assert [file.matches(folder, r) for r in rules] == plain and len(walks) == 1     # asked in one walk what each asking alone answers
        (tmp_path / "sub" / "late.mp4").write_bytes(b"")
        assert file.matches(folder, rules[0]) == plain[0]
        kept.clear()
        assert len(file.matches(folder, rules[0])) == len(plain[0]) + 1
    (tmp_path / "sub" / "later.mp4").write_bytes(b"")
    assert len(file.matches(folder, rules[0])) == len(plain[0]) + 2 and len(walks) == 2      # outside it, asked of the folder as it now is
    out = subprocess.check_output([sys.executable, "-m", "sieve_player.registry", "tools"], text=True)
    assert "file " in out


def test_canvas_inputs_on_the_video_node_and_a_selector(tmp_path):
    from PySide6.QtWidgets import QApplication
    from sieve_player.canvas import Canvas

    QApplication.instance() or QApplication([])
    doc = tree(tmp_path)
    canvas = Canvas({t.NAME: t for t in TOOLS})
    canvas.set_document(doc)
    assert canvas.inputs(doc.node("video")) == [(D.INPUT, (D.PATH,))]
    assert canvas.inputs(doc.node("file")) == [] and canvas.output_type(doc.node("file")) == D.PATH
    doc.disconnect("video")
    assert not canvas.unfed(doc.node("video")) and not canvas.unfed(doc.node("file"))


# -- Path inputs ------------------------------------------------------------------------------
def settings_tree(tmp_path, h=(20, 40)):
    import json

    tree(tmp_path)
    (tmp_path / "colour.json").write_text(json.dumps({"bounds": {"H": list(h), "S": [1, 2], "V": [3, 4]}}), encoding="utf-8")
    from tools import gray as real_gray
    doc = D.from_tools([real_gray, inrange])
    doc.add_node("file", params={**defaults(file), "pattern": "*.json"})
    doc.connect("file", "inrange", "settings")
    D.save(doc, tmp_path / "doc.json")
    return doc, [file, real_gray, inrange]


def open_window(tmp_path, tools):
    from PySide6.QtWidgets import QApplication
    from sieve_player.window import PlayerWindow

    QApplication.instance() or QApplication([])
    return PlayerWindow(str(tmp_path / "doc.json"), "t", tools)


def test_a_selector_into_a_path_input_lands_params_on_the_node(tmp_path):
    doc, tools = settings_tree(tmp_path)
    assert D.inputs_of(doc, tools, "inrange") == [(D.INPUT, inrange.EXPECTS), ("settings", (D.PATH,))]
    win = open_window(tmp_path, tools)
    said = inrange.load_bounds(str(tmp_path / "colour.json"))
    p, shown = win.doc.node("inrange").params, win.pane.widget("inrange").params()
    assert said and all(p[k] == v and shown[k] == v for k, v in said.items())
    assert "colour.json" in win.pane.notes["inrange"].text() and "inrange" not in win.canvas.errors
    win.close()


def test_loading_by_hand_twice_opens_the_second_video(tmp_path):
    import cv2
    import numpy as np

    paths = []
    for name in ("a.avi", "b.avi"):
        p = tmp_path / name
        w = cv2.VideoWriter(str(p), cv2.VideoWriter_fourcc(*"MJPG"), 30, (16, 16))
        for _ in range(3):
            w.write(np.zeros((16, 16, 3), np.uint8))
        w.release()
        paths.append(str(p))
    from tools import gray as real_gray
    D.save(D.from_tools([real_gray]), tmp_path / "doc.json")
    win = open_window(tmp_path, [real_gray])
    for p in paths:
        win.load(p)
        assert os.path.normcase(str(win.decoder.path)) == os.path.normcase(p)
        assert win.doc.video_path() == os.path.normpath(p)
    win.load(str(tmp_path / "missing.avi"))
    assert os.path.normcase(str(win.decoder.path)) == os.path.normcase(paths[1])
    assert win.doc.video_path() == os.path.normpath(paths[1])
    win.close()


def test_a_path_input_validates_like_the_video_input(tmp_path):
    doc, tools = settings_tree(tmp_path)
    doc.disconnect("inrange", "settings")
    assert D.validate(doc, tools) == []
    doc.connect("gray", "inrange", "settings")
    assert [(p.kind, p.where) for p in D.validate(doc, tools)] == [("type", "gray -> inrange")]


def test_a_file_the_loader_rejects_is_said_on_the_node_and_params_stay(tmp_path):
    doc, tools = settings_tree(tmp_path, h=(500, 1))
    win = open_window(tmp_path, tools)
    err = win.canvas.errors["inrange"]
    assert err.startswith("settings") and win.pane.notes["inrange"].text() == err     # names the input; the pane says the same
    p = win.doc.node("inrange").params
    assert {k: p[k] for k in defaults(inrange)} == defaults(inrange)
    win.close()


def test_canvas_pins_and_placing_from_a_pending_path_wire(tmp_path):
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QApplication
    from sieve_player.canvas import Canvas

    QApplication.instance() or QApplication([])
    doc, tools = settings_tree(tmp_path)
    canvas = Canvas({t.NAME: t for t in tools})
    canvas.set_document(doc)
    node = doc.node("inrange")
    a, b = canvas.pin_in(node, D.INPUT), canvas.pin_in(node, "settings")
    assert a.y() == b.y() and a.x() < b.x()
    doc.disconnect("inrange", "settings")
    canvas._pending = ("out", "file", None)
    assert ("inrange", "") in canvas.menu_entries() and ("gray", "") not in canvas.menu_entries()
    new = canvas.place("inrange", QPointF(0, 0))
    assert doc.source(new.id, "settings").src == "file" and doc.source(new.id) is None


def test_a_driven_knob_is_greyed_until_the_wire_is_broken(tmp_path):
    doc, tools = settings_tree(tmp_path)
    win = open_window(tmp_path, tools)
    w = win.pane.widget("inrange")
    said = inrange.load_bounds(str(tmp_path / "colour.json"))
    assert all(not w._rows[k].isEnabled() and "file" in w._rows[k].toolTip() for k in said)
    assert not w.button.isEnabled()
    win.doc.disconnect("inrange", "settings")
    win.sync()
    assert all(r.isEnabled() for r in w._rows.values()) and w.button.isEnabled()
    assert all(win.doc.node("inrange").params[k] == v for k, v in said.items())
    win.close()


def test_clicking_a_match_makes_it_the_choice_a_stale_choice_falls_back_and_browsing_rewrites_the_rule(tmp_path):
    tree(tmp_path)
    from tools import gray as real_gray
    doc = D.from_tools([file, real_gray])
    D.save(doc, tmp_path / "doc.json")
    win = open_window(tmp_path, [file, real_gray])
    w = win.pane.widget("file")
    assert [key for key, _ in w.chooser.rows()] == ["a.mp4", "b.mp4"]
    assert win.doc.video == "a.mp4" and w.chooser.status.text() == ""
    w.chooser.click(1)
    assert win.doc.node("file").params["choice"] == "b.mp4" and win.doc.video == "b.mp4"
    w.set_params({**w.params(), "pattern": "a*"})                   # the choice is no longer a match
    assert win.doc.video == "a.mp4" and win.doc.node("file").params["choice"] == "b.mp4"
    assert "b.mp4 is not among the matches" in w.chooser.status.text()      # and the card says so
    w.set_params({**w.params(), "pattern": "*.mp4"})
    w.chooser.click(1)                         # clicking the choice clears it
    assert win.doc.node("file").params["choice"] == "" and w.chooser.status.text() == ""
    (tmp_path / "else").mkdir()
    (tmp_path / "else" / "d.avi").write_bytes(b"")
    w.set_params({**w.params(), "recurse": True})                   # so the rule is seen to turn it off
    changes = []
    w.changed.connect(lambda: changes.append(1))
    w.choose(str(tmp_path / "else" / "d.avi"))                      # browsing to a file makes it the rule, as one change
    p = win.doc.node("file").params
    assert (p["folder"], p["pattern"], p["choice"], p["recurse"]) == ("else", "*.avi", "d.avi", False)
    assert win.doc.video == os.path.join("else", "d.avi") and len(changes) == 1
    w.choose(str(tmp_path / "sub" / "c.mp4"))                      # c.mp4 is no *.avi: the pattern follows the suffix
    assert win.doc.node("file").params["pattern"] == "*.mp4"
    assert win.doc.node("file").params["folder"] == "sub" and win.doc.video == os.path.join("sub", "c.mp4")
    assert file.rule_for(str(tmp_path / "a.mp4"), str(tmp_path), defaults(file))["folder"] == "."
    win.close()


def test_a_changed_settings_file_is_read_again_and_an_unchanged_one_is_not(tmp_path):
    import json
    from PySide6.QtWidgets import QApplication

    doc, tools = settings_tree(tmp_path)
    win = open_window(tmp_path, tools)
    path = str(tmp_path / "colour.json")
    H = lambda: [win.doc.node("inrange").params["h_lo"], win.doc.node("inrange").params["h_hi"]]  # noqa: E731
    assert H() == [20, 40] and os.path.normcase(path) in map(os.path.normcase, win._watch.files())
    reads = []
    loader = inrange.PATHS["settings"]
    inrange.PATHS["settings"] = lambda p: reads.append(p) or loader(p)
    try:
        win._pick_paths()
        assert reads == []                                             # same file, same mtime: not read again
        (tmp_path / "colour.json").write_text(json.dumps({"bounds": {"H": [50, 60], "S": [1, 2], "V": [3, 4]}}), encoding="utf-8")
        later = os.path.getmtime(path) + 5
        os.utime(path, (later, later))                                 # a save inside the mtime's grain still counts as a change
        t = time.time()
        while H() != [50, 60] and time.time() - t < 5:
            QApplication.processEvents()
            time.sleep(0.01)
        assert H() == [50, 60] and win.pane.widget("inrange").params()["h_hi"] == 60
        assert reads == [path] and os.path.normcase(path) in map(os.path.normcase, win._watch.files())
        os.remove(path)                                                 # an editor's save: the file goes, then the new one is renamed over
        t = time.time()
        while os.path.normcase(str(tmp_path)) not in map(os.path.normcase, win._watch.directories()) and time.time() - t < 5:
            QApplication.processEvents()
            time.sleep(0.01)
        assert H() == [50, 60] and "settings" in win.canvas.errors["inrange"]    # the params stand; the node says the file is gone
        (tmp_path / "colour.tmp").write_text(json.dumps({"bounds": {"H": [70, 80], "S": [1, 2], "V": [3, 4]}}), encoding="utf-8")
        os.replace(tmp_path / "colour.tmp", path)
        t = time.time()
        while H() != [70, 80] and time.time() - t < 5:
            QApplication.processEvents()
            time.sleep(0.01)
        assert H() == [70, 80] and reads[-1] == path and os.path.normcase(path) in map(os.path.normcase, win._watch.files())
    finally:
        inrange.PATHS["settings"] = loader
    win.close()


def test_a_widget_with_set_paths_is_handed_each_picked_file_and_nothing_once_unwired(tmp_path, monkeypatch):
    doc, tools = settings_tree(tmp_path)
    handed = []
    made = inrange.settings

    def recording(parent=None):
        w = made(parent)
        w.set_paths = lambda paths: handed.append(dict(paths))
        return w

    monkeypatch.setattr(inrange, "settings", recording)
    win = open_window(tmp_path, tools)
    assert handed[-1] == {"settings": os.path.abspath(tmp_path / "colour.json")}
    win.doc.disconnect("inrange", "settings")
    win.sync()
    assert handed[-1] == {}
    win.close()
