# What the monitor says against what was spent

2026-11-28, on v5-monitor-assessed at the commit that files this. Run as
`python -X utf8 docs/findings/experiments/2026-11-28-what-the-monitor-says-against-what-was-spent.py`.

The ledger's figures for a walk are what the walk spent, to the span and to the ms, over a document
with a cut in time, a held period and an edit below the cut. The report built from that ledger
shows none of what was spent below the cut.

## What was measured

The stream's clocks are handed in, so each tool run takes a wall and a CPU time written in the
script and nothing else takes any; the worker's turns are taken on the script's thread, with 7 ms
passed between two that no span covers. The document is gray, a series node `above` on it, a
period node cutting rows 2..5 and 4..8, and a series node `below` under the period. Four acts: the
window's six rows, the clip with a leg for each period, the clip again with the first period held,
and the legs again after `below`'s param is edited. Every run is written down as it is made and the
ledger's view is read against that list.

| node | spent | the ledger's walks | the ledger's buckets |
| --- | --- | --- | --- |
| gray | 10 runs, 20 ms | 10, 20 ms | 20 ms |
| period | 7 runs, 7 ms | 7, 7 ms | 7 ms |
| above | 26 steps, 78 ms | 26, 78 ms | 78 ms |
| below | 28 steps, 112 ms | 28, 112 ms | 112 ms |

Wall less CPU of the runs was 131 ms and the walks' and the buckets' `wait` are each 131 ms. The
54 turns' 7 ms are 378 ms and `unprobed` is 378 ms, in the walks and in the buckets. The ledger has
twelve walks: each lane's own range and one for each leg walked, the held period's leg absent, each
with the rows the worker told.

## What it does not show

`report()` writes its table of the first problem's walk, or with no problem of none. Here that is
the window's own range: gray, above and the video. `below`, the costliest node at 112 ms, and the
period are in ten other walks of the view and in no line of the report.

With the asks made by no hand, as `Worker.set_window` and `walk_clip` default, the catalogue files
`restarts` on the window lane: the window's own range and its two legs are three beginnings in one
bucket. That is the script's clock, on which the three fall in a quarter second, and its default;
asked by `HAND`, as the window asks, nothing is filed. Whether a real edit that begins a lane and
its legs again within `RESTARTS_OVER` is filed as one was not tried.

The `ms/MP` column runs into `p99` where a figure passes seven characters, as it does over the
script's 8 by 8 frames.

## Not measured

The machine sampler, lateness and the GUI thread's spans, the stores' bytes and what is run again
after a discard, the trace and time views' drawing of any of this, and whether the catalogue's
other problems are filed when they should be: `sieve_player/dev/simulations.py` holds a run for
each and none was run.
