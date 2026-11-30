r"""The one-off of docs/spec/walk-tunes-bare-is-trusted.md's box of a saved document walked bare
with no player. A copy of a document, its video named by its whole path, is walked in a folder of
its own by `python -m sieve_player.bare`, and the checkpoint that leaves is read back by held.File
and asked of a new Graph's chain as a player opening the document asks it: whether the runs serve
every chain node over the clip, and every cut in time whole, the footage's count brought down
to where the walk said the stream ended. Then a copy whose video node a
selector feeds is walked so, for its refusal. Prints each process's exit status and last lines.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-29-a-document-walked-bare-with-no-player.py <document> 2>NUL

The document is read; what is written is under a temporary folder, removed at the end.
"""
import json
import os
import subprocess
import sys
import tempfile

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

from sieve_player import document as D  # noqa: E402
from sieve_player import held  # noqa: E402
from sieve_player.decoder import Decoder  # noqa: E402
from sieve_player.graph import Graph  # noqa: E402
from sieve_player.heldwalks import gate_result, held_chain  # noqa: E402
from sieve_player.registry import cut_by, defaults, discover  # noqa: E402


def bare(path):
    done = subprocess.run([sys.executable, "-X", "utf8", "-m", "sieve_player.bare", path], cwd=ROOT, capture_output=True, text=True)
    out = done.stdout.strip().splitlines()
    print(f"  exit status {done.returncode}; {len(out)} lines on stdout, the last {out[-1] if out else None}")
    for line in done.stderr.strip().splitlines():
        if line.startswith("bare:"):
            print(f"  stderr: {line}")
    return next((json.loads(line)["count"] for line in out if line.startswith('{"count"')), None)


def main(source):
    tools = {e.name: e.module for e in discover(os.path.join(ROOT, "tools")) if e.ok}
    doc = D.load(source, tools)
    video = doc.video_path()
    with tempfile.TemporaryDirectory(prefix="sieve-bare-headless-") as folder:
        path = os.path.join(folder, "copy.json")
        doc.video = video
        D.save(doc, path)
        print(f"{os.path.basename(source)}, a copy walked bare:")
        ended = bare(path)
        runs = held.Runs(1 << 62, lambda nid, r: 0)
        runs.take(held.File(held.path_for(path)).load())
        opened, footage = D.load(path, tools), Decoder(video)
        if ended is not None:       # as the window takes the line: the stream ended short of the rows its header says
            footage.ends_at(ended)

        def cut_result(nid, key, within):
            by = cut_by(tools.get(opened.node(nid).tool))
            wired = by and opened.source(nid, by[0])
            return gate_result(runs, wired.src, key, within, footage.count) if wired else None
        g = Graph(opened, footage, tools, cut_result=cut_result)
        g.sync()
        p = g.snapshot()
        whole = runs.over(0, g.count, held_chain(p, p.chain), (0, g.count))
        print(f"  the checkpoint holds {len(runs)} runs of {os.path.getsize(held.path_for(path))} bytes; under a new Graph's keys they serve "
              f"{'every chain node' if whole is not None else 'not the chain'} over the clip's {g.count} rows: {sorted(whole or ())}")
        cuts = [(w, c) for w in p.timed for c in w.cuts]
        served = sum(runs.over(a, b - a, held_chain(p, w.chain), (a, b), (a, b)) is not None for w, c in cuts for a, b in [c.extent.rows])
        print(f"  cuts in time: {len(cuts)}, of them served whole {served}, provisional {sum(c.provisional for _, c in cuts)}")
        g.close()
        if "file" in tools:
            sel = opened.add_node("file", (0.0, 0.0), {**defaults(tools["file"]), "folder": os.path.dirname(video), "pattern": os.path.basename(video)}).id
            opened.connect(sel, D.VIDEO_TOOL)
            picked = os.path.join(folder, "picked.json")
            D.save(opened, picked)
            print("the copy with a selector on its video, walked bare:")
            bare(picked)
            print(f"  a checkpoint was left: {os.path.exists(held.path_for(picked))}")


if __name__ == "__main__":
    main(sys.argv[1])
