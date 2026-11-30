# The clip walk and the bare walk under one ledger

2026-11-28, on v5-walk-tunes-bare-is-trusted at the commit that files this, on the i9-14900KF with Kendrick at the
machine. Run as
`python -X utf8 docs/findings/experiments/2026-11-28-the-clip-walked-as-bare-drives-it-under-a-ledger.py <document> <seconds>`,
and the second walks as
`python -X utf8 docs/findings/experiments/2026-11-28-a-walk-beside-the-arrays-an-earlier-walk-left.py <document>`.
The documents are `video-tests/GoPro clip single v5.sieve`, light rows, and
`video-tests/GoPro-stress-test-periods.sieve`, heavy ones, each over a 260 by 260 crop of 11308
rows; only the clip's own range is walked and no period. A way is one process and, unless it says
more, one run.

The gap between the two walks is three things, none of them the process boundary: Windows moves a
walk's thread to the efficiency cores, the tools slow with the arrays the memo holds, and bare.py's
64 MB decode cache makes a served node's file be decoded again. The worker's clip lane with nothing
beside it walks at the bare walk's rate. The arrays slow a walk that writes none of them: a second
walk into a memo of its own, beside a full one, is the slowest here.

A game was open on the other monitor through the 2026-11-28 runs. The section next below is the
two kept scripts run again on 2026-11-29 with it closed, and where it differs from a section after
it, it stands over that section.

## With the machine quiet

The move to the efficiency cores is brief without the game. Not opted out, the thread was past
processor 15 for a stretch of 0.1 to 0.6 s, at 1360 to 2400 rows a second on the stress document
where it holds 2600 to 2900 beside, and came back; in one light run of three and both stress runs.
The clip whole, rows a second, not opted out against opted out: light 3609, 3554, 3658 against
3722, 3704, 3749; stress 2038, 2247 against 2240, 2414. Opted out, no telling was past 14, five
runs of five. So the 1.7 times of the section below is of a walk beside a game in the foreground,
and with nothing beside it the opt out is worth a twentieth to a tenth.

The second walk beside the first walk's arrays, stress document, rows a second, a line a process:

```
what became of the first walk's memo            the second walk       the first walk took
kept as it was left                             542 to 860            9.6 s
                                                493 to 749            11.8 s
kept, the collector frozen and off              394 to 686            11.6 s
emptied                                         992 to 1099           13.5 s
                                                2202 to 2419          8.5 s
its arrays copied into 58 of 64 MB, then        920 to 1025           14.2 s
emptied                                         1685 to 1856          10.8 s
none: the first walk's memo at 64 MB too        2551 to 2722          5.4 s
```

Kept is the slowest in every round and emptied and copied are alike, as before. A first walk into
the 4 GB memo still took 8.5 to 14.2 s with nothing different between them and fell from 2400 rows
a second to 450 to 870, and a second walk after a slow first is still at half its rate with the
memo emptied: neither was the game's. The machine had 34 of 64 GB free.

On the light document the same script leaves 22616 arrays of 93 MB, some 4 KB each, and the second
walk is 4809 to 5085 kept, 4644 to 4793 emptied, 4709 to 4988 with none: arrays that small cost
nothing by their count. What costs is the count of arrays of some 200 KB and more held each as its
own.

The decode cache at the player's limit is slower than at 64 MB, where the section below has it a
sixth faster. Stress document, unthrottled, a ledger on, the memo at 64 MB, two runs each: 2009
and 2067 rows a second at 64 MB, 1621 and 1598 at 4 GB; both stores at 4 GB, 1420. At 64 MB
`region`'s reader decoded again 90 rows in one run and 3515 in the other, 6 and 243 ms. So the
frames a large cache holds, an array each, cost a walk as the memo's do, and more than decoding a
third of the clip again.

## What is slow is malloc, searching the heap's free holes

2026-11-29, the machine quiet. The slow walk is the C runtime's `malloc` in the process heap. As a
walk keeps some arrays and frees the temporaries made between them, each freed block is left a
hole between two kept, and a `malloc` of a block larger than the holes passes over every one of
them. Blocks under 16 KB are served another way and cost nothing by their count, which is the
light document's 4 KB arrays.

Alone, `2026-11-29-malloc-beside-free-holes-in-the-process-heap.py`, nothing of the player
imported, holes of 65 KB each between two blocks of 264 KB in use, microseconds a `malloc` and its
`free`, two runs alike:

```
holes      asked 4, 32 or 60 KB     asked 100, 198 or 264 KB
0          0.4 to 0.5               0.4 to 2.8
1000       0.5                      9.5 to 10.2
2000       0.4 to 0.5               26 to 54
4000       0.4 to 0.5               51 to 98
8000       0.5                      184 to 206
16000      0.5                      664 to 696
```

In the walk, the second-walk script now printing what the heap holds before the second walk, a
line a process, in the order of the last column:

```
what became of the first walk's memo    free blocks, the middle one    a malloc of 264 KB    the second walk
none, light document                    200, 29 KB                     2.5 us                4898 to 5133
kept, light document                    228, 30 KB                     1.2 us                4682 to 5081
none                                    331, 65 KB                     2.4 us                3436 to 3541
emptied                                 1596, 203 KB                   19.7 us               2401 to 2531
emptied                                 3064, 330 KB                   20.8 us               2329 to 2468
copied into 58, then emptied            5964, 396 KB                   58.2 us               1671 to 1780
copied into 58, then emptied            6353, 396 KB                   68.0 us               1513 to 1714
kept, the collector off                 4260, 65 KB                    182.6 us              615 to 971
kept                                    4802, 65 KB                    225.5 us              544 to 832
kept                                    6204, 65 KB                    297.1 us              433 to 740
```

The 65 KB hole is a 260 by 260 array of one byte a cell. Emptied, the holes are as many and larger
than what is asked, so a search ends early. The heap holds 11300 blocks in use with the memo
emptied, the decode cache's frame for each row, and they keep the holes apart as the memo's arrays
do: that is the large decode cache's cost.

The same holds what was left unexplained. A second walk is all user time, 27.0 s of 27.3, with no
page fault after its first half second, so nothing is committed or paged. A first walk that takes
8.5 s in one process and 14 in the next, and the second walk slower after a slow first, are the
count of holes it happened to leave, 4166 to 6204 kept and 1596 to 10303 emptied over these runs,
each walk's rate following its own count. The counters are from a scratch script, not kept.

Why one run leaves more holes than the next was not taken apart; a first walk is at 106 to 150
percent of a processor, so other threads are allocating beside it.

## The memo holding views into slabs leaves no holes

The second-walk script's `put-in-slabs`: `Memo.put` copies each array of 16 KB and more into a 64
MB array and holds the view, in both walks, the first memo kept. Stress document, a line a process:

```
                    the first walk         free blocks    a malloc of 264 KB    the second walk
put-in-slabs        2476 to 3121, 4.5 s    29             0.6 us                2889 to 3122
put-in-slabs        2625 to 3224, 4.4 s    26             0.5 us                3009 to 3139
none, memo 64 MB    2657 to 3346, 4.3 s    325            2.5 us                3347 to 3523
kept as it is       816 to 2875, 7.9 s     4012           176.7 us              614 to 941
```

Light document, whose arrays are under 16 KB and are not copied: 3349 to 3825 then 4849 to 5026,
against 3262 to 3764 then 4670 to 4905 with none.

From a scratch script, not kept, one or two runs each. The copies took 28 us an array, 1.25 s of
two walks' 8.4. With the memo at 512 MB and evicting through the walk, and the second walk into
the same memo: 2582 to 2993 then 2917 to 2991 in slabs with the process at 2.3 GB, 1343 to 2354
then 1430 to 1552 as it is. Slabs of 2 and of 8 MB did as 64. The decode cache's frames in slabs
alone left 3539 holes and a second walk at 763 to 963; with the memo's too they changed nothing
but the first walk, slower at 1454 to 2575 for twice the page faults.

## The memo holding its arrays in slabs

`graph.Memo` holds each image-shaped array of 16 KB to an eighth of a slab as a copy in a slab of
its own, a slab the lesser of 8 MB and a sixteenth of its limit. The second-walk script, stress
document, each line a process; `-loose` is the memo holding every array as its own:

```
                 the first walk         free blocks    a malloc of 264 KB    the second walk
control          2237 to 2897, 4.9 s    30             0.5 us                2916 to 3038
control          2327 to 2923, 5.0 s    40             0.5 us                2930 to 3069
control          2383 to 2963, 4.7 s    27             0.5 us                2888 to 3071
kept             2684 to 3192, 4.3 s    25             0.5 us                2993 to 3081
kept             2435 to 3201, 4.4 s    41             0.5 us                2927 to 3073
kept             2426 to 3195, 4.6 s    51             0.5 us                2921 to 3081
control-loose    1855 to 2625, 6.0 s    1496           20.5 us               2123 to 2460
control-loose    1792 to 2613, 6.1 s    1573           24.2 us               2057 to 2340
kept-loose       448 to 2403, 14.6 s    7350           352.3 us              366 to 608
```

A memo of 64 MB with none, which is what a bare walk has, left 487 to 2008 holes over five runs
and its second walk was between 1713 to 1921 and 3173 to 3368: the spread of a bare walk between
runs is the same holes. Light document, whose arrays are under 16 KB: 3597 to 3846 then 4967 to
5104 kept, 3327 to 3886 then 4881 to 5160 control. A memo of 512 MB evicting through both walks,
from the scratch script: 2659 to 3007 then 2885 to 2947, the process at 2.3 GB.

Entries leaving out of the order they came, no walk: 20000 arrays of 250 KB put into a memo of
512 MB whose `order` keeps one key in eight back. The slabs were at most 568 MB; 3510 views were
copied on from a slab being emptied, and a put took 63 us. One in three kept back: 18545 copied
on, 113 us. One in two: 11749, 98 us. With a view copied on written into the slab new entries are
put in, and not one apart, one in eight copied 36292 on at 154 us a put. From a loop not kept.

By the size asked, `2026-11-29-malloc-beside-free-holes-in-the-process-heap.py`: beside 16000
holes of 65 KB a malloc of 900 KB and of 1000 KB and its free took up to 345 us, and of 1100 KB
and of 2 MB 5 to 9 us whatever the count of holes. The memo holds an array of 9 << 17 bytes and
more as its own.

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

A player on the screen is moved too, and the bare walk it starts. One run, the light document in a
`PlayerWindow` on the second monitor, shown and not the active window: the worker's thread walked
the clip on processors 4 and 6 at 2250 to 2850 rows a second for 2 s, then on 16 to 31 for most
tellings at 1350 to 1900; the bare walk after it ran at 3150 to 3730 with the busiest processor 4
or 6 for 2.6 s, then 2450 to 2650 with it 16, 20 or 28. From a scratch script that opens the
window and polls, not kept.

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

## It is the arrays held, not the memo the walk writes

Stress document, unthrottled, the decode cache at 4 GB. The clip is walked into a memo at 4 GB,
which it leaves holding 22616 arrays of 3645 MB, 260 by 260 of float32 and of uint8; that memo is
taken off the graph, a fresh one of 64 MB put on, and the clip walked again. Rows a second by the
quarter second over the second walk, a line a process:

```
what became of the first walk's memo            the second walk       the first walk took
kept as it was left                             669 to 984            7.8 s
                                                645 to 980            7.9 s
                                                326 to 532            16.5 s
                                                328 to 570            15.8 s
kept, the collector frozen and off              603 to 985            7.9 s
                                                321 to 613            15.1 s
emptied                                         1358 to 1536          13.0 s
                                                2326 to 2498          7.8 s
its arrays copied into 58 of 64 MB, then        1632 to 1793          12.1 s
emptied                                         2348 to 2513          7.9 s
none: the first walk's memo at 64 MB too        1480 to 1741          7.3 s
                                                1954 to 2186          6.6 s
                                                2970 to 3176          4.7 s
```

Nothing reads the first memo during the second walk. The same bytes held in 58 arrays cost
nothing and the collector is not it: the cost is of the 22616 arrays being held each as its own.
A first walk took 7.8 or 12 to 16.5 s with nothing of the script different between them, and a
second walk is slower after a slow first; that was not taken apart.

Numpy alone, a turn making two arrays of 270 KB and one of 811 KB and keeping the last 200,
microseconds a turn: 89 to 97 with nothing held; 103 to 110 beside 13898 arrays of 270 KB,
3.5 GB, made at once, and 103 to 106 beside as many made one a turn among freed temporaries; 88 to
93 beside the same bytes as one array or as 1792 of 2 MB; 90 to 98 beside them in 55 slabs. A
sixth, where the walk loses more than half: numpy holding arrays does not show it whole. From a
scratch script, not kept.

## The decode cache at 64 MB

Under `bare.HOLD` the reader of `region`'s served file decoded again 2828 to 8787 of the clip's
11308 rows, a different count each run, which the catalogue files as `thrash`; with the cache at
the player's limit it decoded none again and the walk was a sixth faster, 2239 against 1890
unthrottled. Why rows in order are let go and read again was not taken apart. `bare.py` has no
stream, so nothing had said it.

## Who has a bare walk decode a row again

`2026-11-29-who-has-a-bare-walk-decode-a-row-again.py`, a document walked by `bare.main` with the
decoder's reads counted. Stress document, the served file of 11308 rows, three runs: 16059 reads
each, 1 to 7 answered by the cache; 22709, 29125 and 28420 frames handed out with 50, 22 and 26
seeks; 11401, 17817 and 17112 puts of a row already put. The reads that found the cursor elsewhere
than their row were 49 of `background`'s `samples_of`, each 230 or 231 rows ahead and 11278 rows
between them all, and 1033 a cut in time's walk made to its first row. A step measured 0.046 to
0.051 ms and a seek 15.3 to 17.3. Light document, no `background` and no cut: 11308 reads, 11308
frames, no seek and no row put twice.

The decoder reads through to a row ahead where that is cheaper than a seek by what it has measured
of each, so the same 49 asks are a seek in one run and 230 steps in the next, and the rows stepped
through are let go by a cache of 64 MB before the walk reaches them.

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

- A player that is the active window. The one on the screen here was shown and not active.
- With the machine quiet, anything but the two kept scripts: the player on the screen, the worker's
  lane and the window's cost a row, and the numpy turns.
- Why one walk leaves more free holes in the heap than the next, and which allocations of a row
  are the ones that search.
- Another heap than the process's for numpy's arrays, which needs compiled code.
- Slabs in a player with its window: two lanes putting by turns and a playhead's rows kept back,
  in a walk and not in a loop of puts. A reader holding a view the memo copied on keeps that
  view's slab until it lets go, which no count here saw.
- A table's object column of arrays, which no slab holds, and footage whose planes are of a
  megabyte and more.
- A player whose window has filled its memo, and a clip walk in it.
- With a ledger attached the large-memo walk reached 9112 rows in 12 s and without one 11308 in
  8.5; one run each.
- A walk of a cut in time, a chain with a node that runs whole over many rows, a document whose
  head has a `fold()` of its own, footage larger than a crop, and a machine with one kind of core.
- The player on the screen with the monitor open.
