r"""The one-off of docs/spec/toward-vision2.md's box of a check of a tool alone. `python -m
sieve_player.check` is run on every tool under `tools/`, and then on seven tools written here into
a temporary folder, each wrong in one way: one adds a random number, one adds its process's id,
one says it reads no row but its own and takes off the mean of every row it is handed, one says
the same and adds up the rows before, one says its output is the same at every row and hands
out the row's frame, one says it reads no row but its own and reads the next, and one's
key_params leaves out a setting its result is multiplied by. What the
command printed of each is printed: for a tool under `tools/` its exit status and its lines that
are not "the same", and for a tool made wrong every line that differs.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-29-the-check-of-a-tool-on-tools-made-wrong.py 2>NUL

Nothing is read but the tools; what is written is under temporary folders, removed at the end.
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

from sieve_player.registry import discover  # noqa: E402

SERIES = '''import os
import random

import numpy as np

SIEVE_TOOL = True
NAME, KIND, EXPECTS, PRODUCES = "{name}", "series", "signal", "signal"


def reach_in_rows(params):
    return 0, 0


def run(series, params):
    x = np.ma.filled(np.ma.asarray(series.data, np.float64), np.nan).reshape(-1)
    return {{"signal": ({body}).astype(np.float32)}}
'''
FRAME = '''SIEVE_TOOL = True
NAME, KIND, EXPECTS, PRODUCES = "{name}", "frame", "gray", "gray"
{said}

def reach_in_rows(params):
    return 0, 0


def run(frames, row, params):
    return {body}
'''
WRONG = {
    "wrong-random": SERIES.format(name="wrong-random", body="x + random.random()"),
    "wrong-process": SERIES.format(name="wrong-process", body="x + os.getpid()"),
    "wrong-after": SERIES.format(name="wrong-after", body="x - np.nanmean(x)"),
    "wrong-before": SERIES.format(name="wrong-before", body="np.nancumsum(x)"),
    "wrong-static": FRAME.format(name="wrong-static", said="STATIC = True\n", body="frames(row).copy()"),
    "wrong-key": FRAME.format(name="wrong-key", said='PARAMS = {"gain": {"default": 1, "kind": "int", "range": (1, 4)}}\n\n\ndef key_params(params):\n    return {}\n',
                              body="frames(row) // params['gain']"),
    "wrong-reach": FRAME.format(name="wrong-reach", said="", body="frames(row) if frames(row + 1) is None else frames(row + 1)"),
}


def checked(name, *roots):
    done = subprocess.run([sys.executable, "-X", "utf8", "-m", "sieve_player.check", name, *roots], cwd=ROOT, capture_output=True, text=True)
    return done.returncode, [line for line in done.stdout.splitlines() if line.startswith(name + ":")]


def main():
    names = [e.name for e in discover(os.path.join(ROOT, "tools")) if e.ok]
    by = {0: [], 1: [], 2: []}
    for name in names:
        code, lines = checked(name)
        by[code].append(name)
        for line in lines:
            if "the same over" not in line and "not asked" not in line:
                print(f"  exit status {code}. {line[:230]}")
    print(f"of the {len(names)} tools under tools/: {len(by[0])} the same at every question asked, {len(by[1])} differing {by[1]}, {len(by[2])} not asked {by[2]}")
    with tempfile.TemporaryDirectory(prefix="sieve-wrong-tools-") as top:
        folder = os.path.join(top, "wrong")
        os.makedirs(folder)
        for name, text in WRONG.items():
            with open(os.path.join(folder, name.replace("-", "_") + ".py"), "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        for name in WRONG:
            code, lines = checked(name, folder)
            said = [line for line in lines if "the same over" not in line and "not asked" not in line]
            print(f"{name}: exit status {code}, {len(lines) - len(said)} questions the same or not asked")
            for line in said:
                print(f"  {line[len(name) + 2:][:260]}")


if __name__ == "__main__":
    main()
