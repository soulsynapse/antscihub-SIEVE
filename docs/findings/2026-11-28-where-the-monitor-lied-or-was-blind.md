# Where the monitor lied or was blind

2026-11-28, on v5-monitor-reports-legs-under-a-cut at the commit that files this. Run as
`python -X utf8 docs/findings/experiments/2026-11-28-where-the-monitor-lied-or-was-blind.py`.

A second reader was set against the monitor to find where it says what is not so and where it says
nothing. It found twelve, each printed by a section of the script. Before the change this is filed
with, every one printed a wrong figure or no entry; after it, each prints the right one, but for
the two under "Left as they are".

## What was wrong, and what now holds

The ledger kept one walk a lane and took an event for that walk, where a lane walks its own range,
each cut in time and its refolds in turns of one thread. Every event now says the cut it is of
(`Event.cut`, set by the walk as it is turned) and the ledger keeps a walk for each.

| what was driven | said before | says now |
| --- | --- | --- |
| a lane asked again with a leg under way | the leg's halt booked to the new walk: 24 rows said of 21 walked | 21 |
| a refold begun with a leg under way | the rest of the leg filed as the lane's own range | the leg's own record |
| the worker resting 3 s inside a leg | 3070 ms unprobed where 70 was spent | 70 |
| what a clip needs of the memo, a node below a 4-row cut | 30400 B where the memo holds 5312 | 5312 |
| 70 cuts walked twice, the second round 5 times slower | seeks cleared, no `slower` | both held |
| a refold after a walk that sought | seeks cleared | held |
| a whole run landing after the walk's last row, 2 s or 30 s late | never judged by `slower` | judged |
| a signal a row over a leg whose upstream the memo holds | `signals` not judged | filed |
| the time view's "if free" of the own range beside a slow leg | 1.7× for 16.7×, "none again" for 60 | 16.7×, 60 |
| a stack dropped by a begin over no rows | 3520 B said, 0 held | 0 |
| `row_cost` of a series node run whole under a cut | 200 ms "a row" | None |
| a display request not returned for 29 s, every walk done | no entry | `stalls` on the node |

## Left as they are

A begin over rows drops the walk's stack and the stores say the old bytes until that walk's first
progress, one turn later. The time view's interface and machine panels are of the buckets under
the last walk with a row done, which beside legs is the last leg and not the whole of what the
table shows.

## Not examined

`save`/`saved`, `machine.py`, `trace.py`, `stats.py`, and events from a second emitting thread.
