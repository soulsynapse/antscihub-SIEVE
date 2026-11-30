r"""The one-off of docs/spec/toward-vision2.md's box of what is configured being walked. A folder
is made of a copy of each video named, its region file beside it as `<the video's name>-geometry.json`,
a video with no region file to say why, and one document of them all: the video a selector's, the
region's file found by a selector's `{video}-geometry.json`, then coarsegrain, changeenergy, reduce
and smooth. The document is walked once by `python -m sieve_player.bare`. Then each video is made
a document of its own in a folder of its own, its video named and its shapes in its params, and
walked by the same command, and every result the one-at-a-time walks filed is looked for in the
study's results under the same node and key and compared value for value.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-29-a-folder-of-clips-walked-as-one-study.py <video> <region file> [<video> <region file> ...] 2>NUL

The videos and region files are read; what is written is under a temporary folder, removed at
the end.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

from sieve_player import configured, held  # noqa: E402
from sieve_player import document as D  # noqa: E402
from sieve_player.registry import discover  # noqa: E402

CHAIN = (("region", "region", D.VIDEO_TOOL), ("coarsegrain", "coarsegrain", "region"), ("changeenergy", "changeenergy", "coarsegrain"),
         ("reduce", "reduce", "changeenergy"), ("smooth", "smooth", "reduce"))


def document(folder, video, tools, selectors):
    """A document in `folder` of `video`, a name in it: fed by selectors, or naming it."""
    doc = D.Document(video=video)
    doc.add_node(D.VIDEO_TOOL).params[D.VIDEO_OUTPUT] = "luma"
    for nid, tool, src in CHAIN:
        doc.add_node(tool, (0.0, 100.0 * len(doc.nodes)), None, nid)
        doc.connect(src, nid)
    if selectors:
        rule = {"folder": ".", "recurse": False, "order": "name", "choice": ""}
        doc.add_node("file", (200.0, 0.0), {**rule, "pattern": "clip-*.[mM][pP]4"}, "videos")
        doc.add_node("file", (200.0, 100.0), {**rule, "pattern": D.VIDEO_NAME + "-geometry.json"}, "shapes")
        doc.connect("videos", D.VIDEO_TOOL)
        doc.connect("shapes", "region", "geometry")
    doc.resolve(tools)
    doc.path = os.path.join(folder, "study.sieve")
    return doc


def walked(path):
    """Walks the document bare: (seconds, exit status, the lines it said)."""
    began = time.perf_counter()
    done = subprocess.run([sys.executable, "-X", "utf8", "-m", "sieve_player.bare", path], cwd=ROOT, capture_output=True, text=True)
    return time.perf_counter() - began, done.returncode, [json.loads(line) for line in done.stdout.splitlines()]


def filed(path):
    """(node, key, first row, rows, cut) -> the signal of every result the document's results hold."""
    return {(nid, r["key"], run.start, run.rows, run.cut): np.asarray(r["signal"])
            for run in held.Folder(held.path_for(path)).load() for nid, r in run.results.items() if "signal" in r}


def main(*named):
    tools = {e.name: e.module for e in discover(os.path.join(ROOT, "tools")) if e.ok}
    with tempfile.TemporaryDirectory(prefix="sieve-study-walked-") as top:
        study = os.path.join(top, "study")
        os.makedirs(study)
        for n, (video, geometry) in enumerate(zip(named[::2], named[1::2])):
            name = f"clip-{n}{os.path.splitext(video)[1]}"
            shutil.copyfile(video, os.path.join(study, name))
            shutil.copyfile(geometry, os.path.join(study, f"clip-{n}-geometry.json"))
        shutil.copyfile(named[0], os.path.join(study, f"clip-none{os.path.splitext(named[0])[1]}"))
        doc = document(study, None, tools, selectors=True)
        D.save(doc, doc.path)
        the_set = configured.the_set(doc, tools)
        took, code, lines = walked(doc.path)
        print(f"the study of {len(the_set)}, walked once: exit status {code} in {took:.0f} s")
        for line in lines:
            if "walking" in line or "skipped" in line:
                print(f"  {'walking' if 'walking' in line else 'skipped'} {os.path.basename((line.get('walking') or line['skipped'])['video'])} "
                      f"{ {k: v for k, v in (line.get('walking') or line['skipped']).items() if k != 'video'} or ''} {line.get('why', '')}")
        whole, alone, took_alone = filed(doc.path), {}, 0.0
        homes = len(held.Folder(held.path_for(doc.path)).homes())
        for n, video in enumerate(dict.fromkeys(e.video for e in the_set if not e.cannot)):
            folder = os.path.join(top, f"alone-{n}")
            os.makedirs(folder)
            shutil.copyfile(video, os.path.join(folder, os.path.basename(video)))
            one = document(folder, os.path.basename(video), tools, selectors=False)
            one.node("region").params.update(configured.of_video(doc, tools, video)[0].node("region").params)
            D.save(one, one.path)
            took, code, _ = walked(one.path)
            took_alone += took
            got = filed(one.path)
            alone.update(got)
            print(f"  alone, {os.path.basename(video)}: exit status {code} in {took:.0f} s, {len(got)} results")
        same = sum(1 for k, v in alone.items() if k in whole and np.array_equal(whole[k], v, equal_nan=True))
        print(f"the study's results hold {len(whole)} results in {homes} files; of the {len(alone)} the one-at-a-time walks filed in {took_alone:.0f} s, "
              f"{same} are in the study's under the same node, key, rows and cut with every value the same")


if __name__ == "__main__":
    main(*sys.argv[1:])
