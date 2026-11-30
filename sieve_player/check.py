"""`python -m sieve_player.check <tool> [tools folder ...]`: one tool asked, on footage made here,
whether its result is what the player takes it to be. A node of it is fed by the tools of FEED and
its result read as the player reads it, a frame node's by Graph.compute and a series node's by
bare's walk: over the whole twice, over each of CUTS as a `period` above it cuts, under each
count of ROWS, and over the whole in a new process; a frame tool that says STATIC, a row at a time
without it; one with a key_params, under each param moved that its key does not move with. A row
is compared where what the tool and its feeders say they read of it by reach_in_rows lies in
both. `main` prints a line a question and returns 0 where every answer was the same, 1 where one
differed, saying which declaration that means, and 2 where it could not be asked and why.
"""
import contextlib
import io
import json
import os
import pickle
import subprocess
import sys
import tempfile
import types

import cv2
import numpy as np

ROWS = (48, 72)
SIZE = (96, 72)
FEED = {"bgr": (), "gray": ("gray",), "mask": ("gray", "threshold"), "hsv": ("hsv",), "flow": ("gray", "flow"),
        "blobs": ("gray", "threshold", "blobs"), "tracks": ("gray", "threshold", "blobs", "track"), "signal": ("gray", "reduce")}
CHECKED = "checked"
FUNCTION = ("its result is not a function of what it is handed: it keeps something from one call to the next, or reads a clock or a "
            "random number, and every key the player makes of it takes it for one")
PROCESS = "its result is of the process that made it, so one held on disk is not what another player would make"
AFTER = "reach_in_rows, the rows after: its result at a row reads rows after those it says, or the footage's count of rows"
BEFORE = "reach_in_rows, the rows before: its result at a row reads rows before those it says, or where the row lies in what was walked"
STATIC = "STATIC: its output is not the same at every row"
KEY = "key_params: it leaves out a setting the result reads, so a result held under one value of it is served under another"


class Unasked(Exception):
    """The tool could not be asked on made footage; its text says why."""


class Differs(Exception):
    """The asking ends at a difference: the player itself refused the tool over a declaration, or
    an answer leaves the questions after it meaningless; its text says which."""


def cuts(count):
    """The cuts of a footage of `count` rows a tool is asked over: one from the first row, one inside."""
    return (0, count // 2), (count // 3, count - count // 4)


def footage(path, rows):
    """A clip of `rows` rows at `path`: two bright discs crossing a dim field that slowly brightens, a row what its number makes it."""
    w, h = SIZE
    wr = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"MJPG"), 30, SIZE)
    for r in range(rows):
        f = np.full((h, w, 3), 30 + r % 40, np.uint8)
        cv2.circle(f, (10 + (2 * r) % (w - 20), 20 + (r % 7)), 6, (230, 220, 210), -1)
        cv2.circle(f, (w - 12 - (3 * r) % (w - 24), 50 - (r % 5)), 4, (200, 240, 250), -1)
        wr.write(f)
    wr.release()


def same(a, b):
    """Whether two values a node hands out are one value, a NaN the same as a NaN."""
    if isinstance(a, np.ma.MaskedArray) or isinstance(b, np.ma.MaskedArray):
        a, b = np.ma.asarray(a), np.ma.asarray(b)
        return same(np.ma.getmaskarray(a), np.ma.getmaskarray(b)) and same(np.ma.filled(a, 0), np.ma.filled(b, 0))
    if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        if not (isinstance(a, np.ndarray) and isinstance(b, np.ndarray)) or a.dtype != b.dtype or a.shape != b.shape:
            return False
        if a.dtype.names:
            return all(same(a[n], b[n]) for n in a.dtype.names)
        if a.dtype == object:
            return all(same(x, y) for x, y in zip(a.ravel(), b.ravel()))
        return bool(np.array_equal(a, b, equal_nan=a.dtype.kind in "fc"))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and isinstance(b, float) and a != a and b != b:
        return True
    return bool(a == b)


def moved(said):
    """Another value of a param than its default, by what its PARAMS entry `said` says of it; the
    default itself where it says none to move to."""
    default, kind = said.get("default"), said.get("kind")
    if kind == "bool":
        return not default
    if kind in ("int", "float") and said.get("range"):
        lo, hi = said["range"]
        return next((v for v in (default + 1, default - 1, hi, lo) if lo <= v <= hi and v != default), default)
    if kind == "choice":
        return next((c for c in said.get("choices", ()) if c != default), default)
    return default


def document(folder, video, name, tools, cut, params=None):
    """(a document in `folder` of `video` with a node CHECKED of the tool `name`, its params the
    tool's defaults under `params`, each input fed
    by FEED's tools and all of it below a `period` of the rows `cut` where one is handed, and the
    (rows before, rows after) a row that CHECKED's result there reads through them, None a side
    without bound). Unasked where FEED makes nothing an input expects."""
    from . import document as D
    from . import registry

    tool = tools[name]
    doc = D.Document(video=video)
    doc.add_node(D.VIDEO_TOOL)
    top = D.VIDEO_TOOL
    if cut is not None:
        with open(os.path.join(folder, "cuts.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump({"rows": cut[2], "periods": [{"name": "cut", "first": cut[0], "end": cut[1]}]}, f)
        doc.add_node("file", (0.0, 0.0), {"folder": ".", "pattern": "cuts.json"}, "cuts-file")
        doc.add_node("period", (0.0, 0.0), None, "cut")
        doc.connect(top, "cut")
        doc.connect("cuts-file", "cut", "periods")
        top = "cut"
    wanted = [(D.INPUT, registry.expects(tool))] + [(n, t) for n, t in registry.inputs(tool).items() if n not in registry.optional(tool)]
    chains = []
    for input, types in wanted:
        made = next((t for t in types or () if t in FEED), None)
        if made is None:
            raise Unasked(f"its input {input} expects {types}, and no footage made here is of that")
        src, chain = top, []
        for feeder in FEED[made]:
            nid = f"{input}-{feeder}"
            doc.add_node(feeder, (0.0, 0.0), None, nid)
            doc.connect(src, nid)
            src = nid
            chain.append(nid)
        chains.append((input, src, chain))
    doc.add_node(name, (0.0, 0.0), None, CHECKED)
    doc.node(CHECKED).params.update(params or {})
    for input, src, _ in chains:
        doc.connect(src, CHECKED, input)
    doc.resolve(tools)
    doc.path = os.path.join(folder, "check.sieve")
    whys = D.load_paths(doc, tools)
    if whys:
        raise Unasked("; ".join(whys))

    def reach(nid):
        n = doc.node(nid)
        return registry.reach_of(tools[n.tool], registry.computed(tools[n.tool], n.params))

    def summed(sides):
        return None if any(s is None for s in sides) else sum(sides)
    through = [[reach(nid) for nid in (*chain, CHECKED)] for _, _, chain in chains]
    sides = [[summed([r[side] for r in rs]) for rs in through] for side in (0, 1)]
    return doc, tuple(None if any(s is None for s in of) else max(of) for of in sides)


def result_over(folder, tools, name, count, cut=None, params=None):
    """({row: the value CHECKED hands out at it} over the footage of `count` rows, or over the
    rows `cut` of it as a `period` cuts them, under `params` over its defaults, and the reach
    `document` says). Unasked where it
    could not be asked, Differs where the player refused it over what it declares."""
    from . import bare
    from .decoder import Decoder
    from .graph import Graph

    video = os.path.join(folder, f"{count}.avi")
    if not os.path.exists(video):
        footage(video, count)
    doc, reach = document(folder, video, name, tools, None if cut is None else (*cut, count), params)
    decoder = Decoder(video)
    g = Graph(doc, decoder, tools)
    try:
        g.sync()
        p = g.snapshot()
        series = CHECKED in p.chain or any(CHECKED in w.chain for w in p.timed)
        out = {}
        for row in () if series else range(*(cut or (0, count))):
            try:
                v = g.compute(CHECKED, row, raw=True)
            except Exception as e:
                raise (Differs if "reach_in_rows" in str(e) else Unasked)(f"at row {row}: {type(e).__name__}: {e}")
            out[row] = v.copy() if isinstance(v, np.ndarray) else v
        if not series and all(v is None for v in out.values()):
            raise Unasked(p.entries[CHECKED].standing or "nothing reached it")
    finally:
        g.close()
        decoder.close()
    if not series:
        return out, reach
    job, left = os.path.join(folder, "job.json"), os.path.join(folder, "out.pkl")
    with open(job, "w", encoding="utf-8") as f:
        json.dump(bare.job(doc, video, tools, left), f)
    said, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(said), contextlib.redirect_stderr(err):
        code = bare.main(job)
    if code:
        why = err.getvalue().strip().splitlines()[-1:] or ["the walk ended with no word"]
        raise (Differs if "reach_in_rows" in why[0] else Unasked)(why[0])
    with open(left, "rb") as f:
        results, first, _, periods = pickle.load(f)
    if cut is not None:
        results, first = (periods[0][0], periods[0][1]) if periods else ({}, 0)
    r = results.get(CHECKED)
    if not isinstance(r, dict) or "signal" not in r:
        raise Unasked("the walk held no result of it")
    n = len(r["signal"])
    return {first + i: {f: v[i] for f, v in r.items() if isinstance(v, (np.ndarray, list)) and len(v) == n} for i in range(n)}, reach


def first_apart(a, b, rows):
    """The first of `rows` at which the two results differ, a row either lacks among them; None for none."""
    return next((r for r in rows if r not in a or r not in b or not same(a[r], b[r])), None)


def main(name, *roots):
    """Asks the tool `name`, found under `roots` and the folder `tools` beside this package, and
    prints what was found; the exit status the module's header says."""
    whole_to = None
    if name == "--whole":       # the new process's turn: the tool, a count of rows and the file its whole result goes to
        name, count, whole_to, *roots = roots
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")
    roots = list(dict.fromkeys([*(os.path.abspath(r) for r in roots), here]))
    for root in roots:
        sys.path.insert(0, os.path.dirname(root))
    from . import registry

    tools = {e.name: e.module for e in registry.discover(*roots) if e.ok}
    if whole_to is not None:
        with tempfile.TemporaryDirectory(prefix="sieve-check-") as folder, open(whole_to, "wb") as f:
            pickle.dump(result_over(folder, tools, name, int(count))[0], f, protocol=pickle.HIGHEST_PROTOCOL)
        return 0
    if name not in tools:
        print(f"{name}: no tool of that name under {', '.join(roots)}")
        return 2
    worst = 0

    def told(asked, apart, means, rows):
        nonlocal worst
        if not rows:
            print(f"{name}: {asked}: not asked, no row of it reads the same rows in both by what the tool and its feeders say")
        elif apart is None:
            print(f"{name}: {asked}: the same over {len(rows)} rows")
        else:
            worst = 1
            print(f"{name}: {asked}: differs at row {apart}. {means}")
            if means in (FUNCTION, STATIC):
                raise Differs("the questions after it compare results it does not make the same, and were not asked")
    try:
        with tempfile.TemporaryDirectory(prefix="sieve-check-") as folder:
            whole = {}
            for count in ROWS:
                whole[count], (before, after) = result_over(folder, tools, name, count)
                rows = range(count)
                told(f"the whole of {count} rows, twice", first_apart(whole[count], result_over(folder, tools, name, count)[0], rows), FUNCTION, rows)
                if registry.static(tools[name]):      # computed a row at a time, as the player does not of a tool that says STATIC
                    unsaid = types.SimpleNamespace(**{k: v for k, v in vars(tools[name]).items() if k != "STATIC"})
                    each = result_over(folder, {**tools, name: unsaid}, name, count)[0]
                    told(f"every row of {count} against the first, computed as a tool that does not say STATIC", first_apart(each, {r: each[0] for r in rows}, rows), STATIC, rows)
                head_apart = None
                for n, (lo, hi) in enumerate(cuts(count)):
                    over = result_over(folder, tools, name, count, (lo, hi))[0]
                    rows = [r for r in range(lo, hi) if (lo == 0 or (before is not None and r - before >= lo)) and (after is not None and r + after < hi)]
                    apart = first_apart(whole[count], over, rows)
                    told(f"rows {lo} to {hi} of {count} as a cut against the whole", apart, AFTER if n == 0 else BEFORE if head_apart is None else f"{BEFORE}; or {AFTER}", rows)
                    head_apart = apart if n == 0 else head_apart
            small, large = ROWS
            key = registry.key_params_of(tools[name])
            for param, said in registry.params(tools[name]).items() if key is not None else ():
                at = registry.computed(tools[name], registry.defaults(tools[name]))
                to = moved(said)
                if param in at and to != at[param] and same(key(dict(at)), key({**at, param: to})):
                    told(f"{param} at {to!r} against {at[param]!r}, which its key_params answers the same of", first_apart(
                        whole[small], result_over(folder, tools, name, small, None, {param: to})[0], range(small)), KEY, range(small))
            rows = [r for r in range(small) if after is not None and r + after < small]
            told(f"the first {small} rows of {large} against the whole of {small}", first_apart(whole[small], whole[large], rows), AFTER, rows)
            left = os.path.join(folder, "other.pkl")
            done = subprocess.run([sys.executable, "-X", "utf8", "-m", "sieve_player.check", "--whole", name, str(small), left, *roots],
                                  cwd=os.path.dirname(here), capture_output=True, text=True)
            if done.returncode:
                raise Unasked(f"a new process ended with {done.returncode}: {done.stderr.strip().splitlines()[-1:]}")
            with open(left, "rb") as f:
                other = pickle.load(f)
            told(f"the whole of {small} rows in a new process", first_apart(whole[small], other, range(small)), PROCESS, range(small))
    except Differs as e:
        print(f"{name}: {e}" if worst else f"{name}: the player refused it: {e}. reach_in_rows: it reads a row outside those it says")
        return 1
    except Unasked as e:
        print(f"{name}: could not be asked on made footage: {e}")
        return 2
    return worst


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: python -m sieve_player.check <tool> [tools folder ...]")
    sys.exit(main(*sys.argv[1:]))
