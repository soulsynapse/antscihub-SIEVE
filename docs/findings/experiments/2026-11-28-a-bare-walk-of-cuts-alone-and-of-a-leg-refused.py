"""A bare walk, in this process, of a document with no series node over the clip: gray, a `period`
of six periods fed it by a file and a `reduce` below it. First as it is: the rows the clip's own
walk told, the periods the file holds and the code main ended with. Then with the walk's stack
limited to less than one period's rows take, so every leg is refused: what main said last and the
code it ended with. Exits 1 where the first does not end 0 with six periods and no row of the clip
told, or the second does not end 1 saying refused.
Run: .venv/Scripts/python.exe -X utf8 docs/findings/experiments/2026-11-28-a-bare-walk-of-cuts-alone-and-of-a-leg-refused.py"""
import contextlib
import io
import json
import os
import pickle
import sys
import tempfile

sys.path.insert(0, os.getcwd())

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from sieve_player import bare, decoder, walk  # noqa: E402
from sieve_player import document as D  # noqa: E402
from sieve_player.registry import discover  # noqa: E402

ROWS, PERIOD, KEPT = 48, 8, 4
decoder.QUIET = True


def walked(job):
    """(the code main ended with, each line it said)."""
    with contextlib.redirect_stdout(io.StringIO()) as said:
        code = bare.main(job)
    return code, [json.loads(line) for line in said.getvalue().splitlines()]


def main():
    tools = {e.name: e.module for e in discover("tools") if e.ok}
    tmp = tempfile.mkdtemp(prefix="sieve-bare-")     # left behind: main closes no decoder, and Windows removes no clip one has open
    video, out, job = (os.path.join(tmp, f) for f in ("v.avi", "results.pkl", "job.json"))
    wr = cv2.VideoWriter(video, cv2.VideoWriter_fourcc(*"MJPG"), 30, (64, 48))
    for r in range(ROWS):
        wr.write(np.full((48, 64, 3), r, np.uint8))
    wr.release()
    doc = D.Document(video=video)
    doc.add_node(D.VIDEO_TOOL)
    periods = [{"name": str(a), "first": a, "end": a + KEPT} for a in range(0, ROWS, PERIOD)]
    for nid, tool, src, params in (("gray", "gray", D.VIDEO_TOOL, None), ("period", "period", "gray", {"rows": ROWS, "periods": periods}),
                                   ("below", "reduce", "period", None)):
        doc.add_node(tool, (0.0, 100.0 * len(doc.nodes)), params, nid)
        doc.connect(src, nid)
    doc.add_node("file", (0.0, 400.0), None, "pick")      # wired and matching nothing: the periods are in the params, as the window leaves a file's
    doc.connect("pick", "period", "periods")
    doc.path = os.path.join(tmp, "doc.json")
    with open(job, "w", encoding="utf-8", newline="\n") as f:
        json.dump(bare.job(doc, video, tools, out), f)

    code, said = walked(job)
    told = max((line["total"] for line in said if "total" in line), default=0)
    held = 0
    if code == 0:
        with open(out, "rb") as f:
            held = len(pickle.load(f)[3])
    print(f"no chain over the clip: ended {code}, {told} rows of the clip told, {held} periods of {len(periods)} in the file")
    ok = (code, told, held) == (0, 0, len(periods))

    stack, walk.STACK_BYTES = walk.STACK_BYTES, 8
    try:
        code, said = walked(job)
    finally:
        walk.STACK_BYTES = stack
    print(f"the stack limited to 8 bytes: ended {code}, said last {said[-1]}")
    return 0 if ok and code == 1 and "refused" in said[-1] else 1


if __name__ == "__main__":
    sys.exit(main())
