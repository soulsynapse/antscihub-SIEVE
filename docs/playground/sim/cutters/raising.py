"""Frame tool of the miniature alone: the footage cut at each run of rows a gate keeps, or, with
`raises` set, a `cut_extents` that raises, for docs/playground/sim/miniature.py to ask what the
player makes of a cutting tool whose rule fails.
"""
import numpy as np

SIEVE_TOOL = True
NAME, KIND, EXPECTS, PRODUCES = "raising", "frame", ("bgr", "gray", "mask", "hsv", "flow"), "same"
PARAMS = {"raises": {"default": False, "kind": "bool"}}
CUT_BY = {"gate": ("signal", "tracks")}
SAID = "raised as asked"


def cut_extents(params, result, count):
    if params["raises"]:
        raise ValueError(SAID)
    if result is None:
        raise ValueError("no gate; wire a series node into gate")
    n, gate = len(result["signal"]), result.get("gate")
    g = np.concatenate([[False], np.ones(n, bool) if gate is None else np.asarray(gate, bool), [False]])
    edges = np.flatnonzero(g[1:] != g[:-1])
    return [{"rows": (int(a), int(b))} for a, b in zip(edges[::2], edges[1::2])]


def reach_in_rows(params):
    return 0, 0
