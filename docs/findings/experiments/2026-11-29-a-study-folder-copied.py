r"""The one-off of docs/spec/toward-vision2.md's box of a study's folder copied. A folder is made
of a copy of a video, its region file and a document of video handing out luma, region fed that file by a selector,
coarsegrain, changeenergy, reduce and smooth, its video named beside it. Every shape's clip is cut
by tools/_cutfile.py's Cut, the document walked by `python -m sieve_player.bare` under each of two
shapes, and the folder copied. The copy is then asked, of a new Graph on its own video under each
shape, which file the region serves and whether the runs its results hold serve the clip whole,
and the store is read before and after for a file written to it.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-29-a-study-folder-copied.py <video> <region file> 2>NUL

The video and the region file are read; what is written is under a temporary folder, removed at
the end.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

from sieve_player import document as D  # noqa: E402
from sieve_player import held, store  # noqa: E402
from sieve_player.decoder import Decoder  # noqa: E402
from sieve_player.graph import Graph  # noqa: E402
from sieve_player.heldwalks import held_chain  # noqa: E402
from sieve_player.registry import discover  # noqa: E402
from tools import _cutfile as C  # noqa: E402
from tools import region  # noqa: E402

CHAIN = (("region", "region", D.VIDEO_TOOL), ("coarsegrain", "coarsegrain", "region"), ("changeenergy", "changeenergy", "coarsegrain"),
         ("reduce", "reduce", "changeenergy"), ("smooth", "smooth", "reduce"))


def stored():
    return {os.path.join(d, f) for d, _, fs in os.walk(store.folder()) for f in fs}


def study(folder, video, geometry, tools):
    """The folder's document, saved, and the shapes of its region file."""
    os.makedirs(folder)
    shutil.copyfile(video, os.path.join(folder, "video" + os.path.splitext(video)[1]))
    shutil.copyfile(geometry, os.path.join(folder, "video-geometry.json"))
    doc = D.Document(video="video" + os.path.splitext(video)[1])
    doc.add_node(D.VIDEO_TOOL).params[D.VIDEO_OUTPUT] = "luma"
    doc.add_node("file", (0.0, 0.0), {"folder": ".", "pattern": "video-geometry.json", "recurse": False, "order": "name", "choice": ""}, "file")
    for nid, tool, src in CHAIN:
        doc.add_node(tool, (0.0, 100.0 * len(doc.nodes)), None, nid)
        doc.connect(src, nid)
    doc.connect("file", "region", "geometry")
    doc.resolve(tools)
    doc.node("region").params.update(region.load_geometry(os.path.join(folder, "video-geometry.json")))
    D.save(doc, os.path.join(folder, "study.sieve"))
    return doc


def asked(folder, tools, shapes):
    """What a player opening the folder's document finds, said a shape."""
    path = os.path.join(folder, "study.sieve")
    runs = held.Runs(1 << 62, lambda nid, r: 0)
    runs.take(held.Folder(held.path_for(path)).load())
    for shape in shapes:
        doc = D.load(path, tools)
        doc.node("region").params["choice"] = shape
        footage = Decoder(doc.video_path())
        g = Graph(doc, footage, tools)
        g.sync()
        p = g.snapshot()
        file = p.entries["region"].file
        whole = runs.over(0, g.count, held_chain(p, p.chain), (0, g.count))
        print(f"  {shape}: region serves {os.path.relpath(file[0], folder) if file else None}, standing {p.entries['region'].standing or 'none'!r}; "
              f"the clip's {g.count} rows are {'served' if whole is not None else 'not served'} by the {len(runs)} runs held")
        g.close()
        footage.close()


def main(video, geometry):
    tools = {e.name: e.module for e in discover(os.path.join(ROOT, "tools")) if e.ok}
    had = stored()
    with tempfile.TemporaryDirectory(prefix="sieve-study-copied-") as top:
        first, second = os.path.join(top, "study"), os.path.join(top, "elsewhere", "study")
        doc = study(first, video, geometry, tools)
        params, path = doc.node("region").params, os.path.join(first, "study.sieve")
        shapes = [name for name, _ in region.crops(params)][:2]
        began = time.perf_counter()
        cut = C.Cut(doc.video_path(), [C.rect_piece(name, rect) for name, rect in region.crops(params)], params["quality"])
        while (said := cut.poll()) is None:
            time.sleep(0.05)
        print(f"cut {len(cut.todo)} clips in {time.perf_counter() - began:.1f} s into {os.path.relpath(cut.folder, first)}: {said or 'landed'}")
        for shape in shapes:
            doc.node("region").params["choice"] = shape
            D.save(doc, path)
            done = subprocess.run([sys.executable, "-X", "utf8", "-m", "sieve_player.bare", path], cwd=ROOT, capture_output=True, text=True)
            print(f"walked bare under {shape}: exit status {done.returncode}, the last line {done.stdout.strip().splitlines()[-1][:120]}")
        print("the folder as made:")
        asked(first, tools, shapes)
        shutil.copytree(first, second)
        shutil.rmtree(first)
        print("copied elsewhere, the first folder removed:")
        asked(second, tools, shapes)
    print(f"files the store gained: {sorted(stored() - had)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
