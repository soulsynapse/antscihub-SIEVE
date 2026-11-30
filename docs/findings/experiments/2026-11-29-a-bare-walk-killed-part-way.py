r"""The one-off of docs/spec/held-filed-by-video-and-region.md's box of a bare walk that dies. A
copy of a document whose periods are walked, its video named by its whole path, is walked in a
folder of its own by `python -m sieve_player.bare` and the process killed at the line of its
KILL_AT'th period. What the results folder then holds is read back by held.Folder and asked of a
new Graph's chain as a player opening the document asks it. Then the copy is walked again, for
how long a lock the killed walk left holds the next one up, how much of it the second walk says
is held and does not walk, and what the folder holds after.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-29-a-bare-walk-killed-part-way.py <document> 2>NUL

The document is read; what is written is under a temporary folder, removed at the end.
"""
import json
import os
import subprocess
import sys
import tempfile
import time

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

from sieve_player import document as D  # noqa: E402
from sieve_player import held  # noqa: E402
from sieve_player.decoder import Decoder  # noqa: E402
from sieve_player.graph import Graph  # noqa: E402
from sieve_player.heldwalks import gate_result, held_chain  # noqa: E402
from sieve_player.registry import cut_by, discover  # noqa: E402

KILL_AT = 5


def bare(path, kill_at=None):
    """Walks `path` bare; killed at the line of period `kill_at` where one is said. Returns (the
    rows the stream ended at where the walk said so, the periods it said, seconds it took)."""
    began, ended, periods, unwalked = time.perf_counter(), None, 0, 0
    p = subprocess.Popen([sys.executable, "-X", "utf8", "-m", "sieve_player.bare", path], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    last = None
    for line in p.stdout:
        last = line.strip()
        said = json.loads(last)
        ended = said.get("count", ended)
        unwalked += bool(said.get("held"))
        if "period" in said:
            periods += 1
            if periods == kill_at:
                p.kill()
                break
    p.wait()
    took = time.perf_counter() - began
    print(f"  exit status {p.returncode} after {took:.1f} s and {periods} periods said, {unwalked} of them and of the clip as held and not walked; the last line {last}")
    return ended, periods, took


def read_back(path, video, tools, ended):
    folder = held.path_for(path)
    names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    runs = held.Runs(1 << 62, lambda nid, r: 0)
    runs.take(held.Folder(folder).load())
    opened, footage = D.load(path, tools), Decoder(video)
    if ended is not None:
        footage.ends_at(ended)

    def cut_result(nid, key, within):
        by = cut_by(tools.get(opened.node(nid).tool))
        wired = by and opened.source(nid, by[0])
        return gate_result(runs, wired.src, key, within, footage.count) if wired else None
    g = Graph(opened, footage, tools, cut_result=cut_result)
    g.sync()
    p = g.snapshot()
    whole = runs.over(0, g.count, held_chain(p, p.chain), (0, g.count))
    cuts = [(w, c) for w in p.timed for c in w.cuts]
    served = sum(runs.over(a, b - a, held_chain(p, w.chain), (a, b), (a, b)) is not None for w, c in cuts for a, b in [c.extent.rows])
    print(f"  the folder holds {names}: {len(runs)} runs; under a new Graph's keys the clip's {g.count} rows are "
          f"{'served' if whole is not None else 'not served'}, and of {len(cuts)} cuts in time {served} are served whole")
    g.close()


def main(source):
    tools = {e.name: e.module for e in discover(os.path.join(ROOT, "tools")) if e.ok}
    doc = D.load(source, tools)
    video = doc.video_path()
    with tempfile.TemporaryDirectory(prefix="sieve-bare-killed-") as folder:
        path = os.path.join(folder, "copy.sieve")
        doc.video = video
        D.save(doc, path)
        print(f"{os.path.basename(source)}, a copy walked bare and killed at period {KILL_AT}:")
        ended, _, _ = bare(path, KILL_AT)
        read_back(path, video, tools, ended)
        print("walked again:")
        ended, _, _ = bare(path)
        read_back(path, video, tools, ended)


if __name__ == "__main__":
    main(sys.argv[1])
