r"""What the player does for every video of a configured set under each act, counted: a document
whose selector matches made-up videos in two folders, each video cut by the two regions a file
beside it names, is opened in a player window no screen shows, at two sizes of set, and under
each act the calls that touch a video are counted: a footage print read from a file, a plan
made, a video's path inputs loaded, a results file's places read, a selector's matches listed,
a folder of the set walked for a selector, under file.one_walk or by a glob of its own.
Prints, an act, each count at the two sizes and whether it grew with the set. Behind
docs/findings/2026-11-30-what-each-act-does-over-a-set.md.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-30-what-each-act-does-over-a-set.py

The videos are a few bytes each, dated an hour back so that what is read of them is kept as of
files no longer written, and no decoder opens one, so the window has no video open and
its own walks are not among the acts. The list's and the save's turns are taken here, one after
another until nothing is left, and nothing waits on a clock: the lines are the same every run.
"""
import glob
import json
import os
import sys
import tempfile
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)
from PySide6.QtWidgets import QApplication

from sieve_player import configured, decoder, held
from sieve_player import document as D
from sieve_player.window import PlayerWindow
from tools import file, gray, reduce, region

SIZES = (40, 400)
BOX = [[2, 2], [30, 2], [30, 40], [2, 40]]
TOOLS = [file, region, gray, reduce]
COUNTED = ("footage print read", "plan made", "path inputs loaded", "results file read", "matches listed", "folder walked")
counts = dict.fromkeys(COUNTED, 0)


def counted(owner, name, word):
    inner = getattr(owner, name)

    def call(*args, **kwargs):
        counts[word] += 1
        return inner(*args, **kwargs)
    setattr(owner, name, call)


counted(decoder, "footage_print", "footage print read")
counted(configured, "planned", "plan made")
counted(configured, "load_paths", "path inputs loaded")
counted(held.File, "places", "results file read")
counted(file, "matches", "matches listed")
walk = os.walk
UNDER = ""      # the folder of the set being counted, as normcase has it


def walk_counted(top, *args, **kwargs):
    counts["folder walked"] += bool(UNDER) and os.path.normcase(str(top)).startswith(UNDER)     # the store's folder and the code's own are walked too, and are no selector's
    return walk(top, *args, **kwargs)


os.walk = walk_counted
globbed = glob.glob


def glob_counted(pattern, *args, **kwargs):
    counts["folder walked"] += bool(kwargs.get("recursive")) and bool(UNDER) and os.path.normcase(str(pattern)).startswith(UNDER)
    return globbed(pattern, *args, **kwargs)


glob.glob = glob_counted


def a_set(folder, videos):
    """A saved document under `folder` whose selector matches `videos` made-up videos in two folders below it."""
    for i in range(videos):
        at = os.path.join(folder, "am" if i % 2 else "pm")
        os.makedirs(at, exist_ok=True)
        with open(os.path.join(at, f"v{i:04d}.avi"), "wb") as f:
            f.write(f"video {i}".encode())
        with open(os.path.join(at, f"v{i:04d}-geometry.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump({"plate": [48, 64], "shapes": [{"name": s, "polygon": BOX} for s in ("left", "right")]}, f)
        for name in (f"v{i:04d}.avi", f"v{i:04d}-geometry.json"):
            os.utime(os.path.join(at, name), (time.time() - 3600,) * 2)
    doc = D.Document()
    doc.add_node(D.VIDEO_TOOL)
    doc.add_node("file", (0.0, 0.0), {"pattern": "*.avi", "recurse": True}, "videos")
    doc.add_node("file", (0.0, 0.0), {"pattern": D.VIDEO_NAME + "-geometry.json", "recurse": True}, "shapes")
    for tool in ("region", "gray", "reduce"):
        doc.add_node(tool, (0.0, 0.0), {"serve clip": False} if tool == "region" else None, tool)
    for a, b, *into in ((D.VIDEO_TOOL, "region"), ("region", "gray"), ("gray", "reduce"), ("videos", D.VIDEO_TOOL), ("shapes", "region", "geometry")):
        doc.connect(a, b, *into)
    doc.resolve({t.__name__.split(".")[-1]: t for t in TOOLS})
    path = os.path.join(folder, "doc.sieve")
    D.save(doc, path)
    return path


def acts(path):
    """(an act, what it counted) for each act, in the player's order."""
    out = []

    def act(name, do):
        for word in counts:
            counts[word] = 0
        do()
        out.append((name, dict(counts)))

    def turns(timer, turn):
        while timer.isActive():
            turn()

    win = None

    def opened():
        nonlocal win
        win = PlayerWindow(path, "t", TOOLS)

    def listed():
        win._list_the_set()
        turns(win._set_list.timer, win._set_list.turn)

    def chosen():
        d = win._set_list
        d._into(d.set.top.folders[0])
        d.table.setCurrentIndex(d.videos.index(3, 1))
        turns(d.timer, d.turn)

    def walk_line():
        d = win._set_list
        video = d.set.top.folders[0].videos[5].path
        win._all_at = {"video": video, "region choice": "left"}
        win._walked_one()
        turns(d.timer, d.turn)
        win._all_at = None

    def saved():
        win.save_document()
        turns(win._reach_turns, win._reach_turn)

    def region_file_changed():
        d = win._set_list
        video = d.set.top.folders[0].videos[7].path
        with open(os.path.splitext(video)[0] + "-geometry.json", "w", encoding="utf-8", newline="\n") as f:
            json.dump({"plate": [48, 64], "shapes": [{"name": s, "polygon": BOX} for s in ("left", "right", "middle")]}, f)
        win._look_at_the_set()
        turns(d.timer, d.turn)

    def looked():
        win._look_at_the_set()
        turns(win._set_list.timer, win._set_list.turn)

    def rule_changed():
        w = win.pane.widget("videos")
        if w is not None:
            w.set_params({**w.params(), "order": "newest"})
        else:
            win.doc.node("videos").params["order"] = "newest"
            win._params_changed("videos")

    act("the document opened", opened)
    act("the list opened and read to its end", listed)
    act("a cell of the list chosen", chosen)
    act("the list come back to, nothing moved", looked)
    act("one video's region file changed, and the list come back to", region_file_changed)
    act("a line from a walk of the set, of one video left", walk_line)
    act("the document saved, and its pass to its end", saved)
    act("a watched file changed", win._pick_paths)
    win._written = win._text()
    win.close()

    def opened_again():
        opened()
        listed()

    act("the player opened again, and the list read to its end", opened_again)
    act("the selector's rule changed", rule_changed)
    win._written = win._text()
    win.close()
    doc = D.load(path, TOOLS)
    tools = {t.__name__.split(".")[-1]: t for t in TOOLS}
    act("a bare walk's set, all of it", lambda: configured.the_set(doc, tools))
    video = configured.videos(doc, tools)[3]
    act("a bare walk's set, narrowed to one video", lambda: configured.the_set(doc, tools, {"video": video}))
    return out


def main():
    QApplication.instance() or QApplication([])
    by_size = []
    for n in SIZES:
        with tempfile.TemporaryDirectory() as folder:
            global UNDER
            UNDER = os.path.normcase(folder)
            by_size.append(acts(a_set(folder, n)))
            UNDER = ""
    small, large = SIZES
    for (name, few), (_, many) in zip(*by_size):
        print(name)
        for word in COUNTED:
            grows = "grows with the set" if many[word] > few[word] else "does not grow"
            print(f"    {word}: {few[word]} of {small} videos, {many[word]} of {large}: {grows}")


if __name__ == "__main__":
    main()
