# The clip walk and the bare walk under one ledger

2026-11-28, on v5-one-walk at the commit that files this, on the i9-14900KF with Kendrick at the
machine. Run as
`python -X utf8 docs/findings/experiments/2026-11-28-the-clip-walked-as-bare-drives-it-under-a-ledger.py <document> <seconds>`.
The documents are `video-tests/GoPro clip single v5.json`, light rows, and
`video-tests/GoPro-stress-test-periods.json`, heavy ones, each over a 260 by 260 crop of 11308
rows; only the clip's own range is walked and no period. A way is one process and, unless it says
more, one run.

The gap between the two walks is three things, none of them the process boundary: Windows moves a
walk's thread to the efficiency cores, the memo slows the tools as it fills, and bare.py's 64 MB
decode cache makes a served node's file be decoded again. The worker's clip lane with nothing
beside it walks at the bare walk's rate.

## Windows moves the walk to the efficiency cores

The processor the walking thread is on, read at each telling of a walk driven as `bare.py` drives
it. Light document, rows a second: 3100 to 3650 on processors 0 to 14 for the first 2.4 s, then
1870 to 2020 on processors 16 to 31 to the clip's end. Stress document: 2450 to 2630 for 1.3 s,
then 1310 to 1430. It moved in every run that did not opt out, five of five, one of them at
above-normal priority.

With the process opted out of power throttling, `SetProcessInformation` with
`PROCESS_POWER_THROTTLING_EXECUTION_SPEED` controlled and off, the thread stayed on processors 0
to 14 for the whole clip in four runs of four: 3110 to 3590 light, 2350 to 2670 heavy. Pinned by
affinity, light: 2893 and 3164 on processors 0 to 15, 2023 and 2022 on 16 to 31.

Every figure below that does not say unthrottled was taken by a process so moved, and each way was
moved alike.

## The memo slows the tools as it fills

Stress document, unthrottled, the memo and the decode cache at the player's 4 GB: the rate falls
from 2650 rows a second to 900 as the memo goes from nothing to 3.6 GB, on processors 0 to 7
throughout, the memo never at its limit. With the memo at 64 MB and the cache at 4 GB the same
walk holds 2240 to 2640 to the end.

The ledger puts it inside the tools' own spans: `changeenergy_3` 0.19 ms a row under the small
memo and 0.65 under the large, 0.27 at the range's start and 1.14 at the rows last walked, which
the catalogue files as `grows`. `Memo.put` is outside the span and takes no time that grows short
of the limit. Throttled, by which store is large: neither 1176 to 1190 rows a second, the cache
alone 1180 to 1420, the memo alone 754 to 772, both 630 to 822. At 512 MB each, 819, the last
third 706.

A clip walk reads none of what it leaves in the memo but the row beside its own.

## The decode cache at 64 MB

Under `bare.HOLD` the reader of `region`'s served file decoded again 2828 to 8787 of the clip's
11308 rows, a different count each run, which the catalogue files as `thrash`; with the cache at
the player's limit it decoded none again and the walk was a sixth faster, 2239 against 1890
unthrottled. Why rows in order are let go and read again was not taken apart. `bare.py` has no
stream, so nothing had said it.

## The worker's lane and the window

From a scratch script that opens a `PlayerWindow` offscreen and polls, not kept. Throttled alike.

Stress document, rows a second, large stores and small: the walk driven on its own thread 630 to
659 and 1176 to 1190; the `Worker`'s clip lane on its QThread with no window 684 and 1254; the
clip walk of a `PlayerWindow`, paused, 696 and 1095.

Light document, three rounds by turns: driven with no stream 2815, 2791, 2823; the worker's lane
with a ledger 2220, 2208, 2226; the window paused 1748, 1737, 1760; the window paused with nothing
listening to its stream 2033, 1998, 2015; playing, 1602 and 1616. On the stress document's 0.8 ms
row the window is a tenth.

The light document again with every process unthrottled, three rounds by turns, ms a row: driven
with no stream 0.284, 0.279, 0.281; driven with a ledger 0.332, 0.326, 0.327; the worker's lane
with a ledger 0.350, 0.358, 0.351; the window paused with nothing listening 0.307, 0.304, 0.303;
the window paused 0.354, 0.349, 0.371; playing 0.368, 0.364, 0.393. So the window is 0.02 to 0.03
ms a row, the stream with a ledger on it 0.05, and a playing window 0.02 more; the window paused
is the worker's lane with no window. The 0.14 a row the throttled rounds give the window is not
the window's.

The chain run at the worker's cadence against once at the end changed neither document's rate:
their chains step, and `smooth` ran 38 times for 0.002 ms a row.

## Not measured

- Whether the `QProcess` the player starts for a bare walk is moved as these console processes
  were, and whether the worker's thread of a player in the foreground on the screen is. The
  processes here were children of a terminal and had no window.
- Why the memo slows the tools. The 2026-11-21 finding met the same and pointed at the allocator
  without showing it.
- With a ledger attached the large-memo walk reached 9112 rows in 12 s and without one 11308 in
  8.5; one run each.
- A walk of a cut in time, a chain with a node that runs whole over many rows, a document whose
  head has a `fold()` of its own, footage larger than a crop, and a machine with one kind of core.
- The player on the screen with the monitor open.
