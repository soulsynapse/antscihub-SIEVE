# Where the monitor lied or was blind

2026-11-28, on v5-monitor-reports-legs-under-a-cut at the commit that files this. Run as
`python -X utf8 docs/findings/experiments/2026-11-28-where-the-monitor-lied-or-was-blind.py`.

A second reader was set against the monitor to find where it says what is not so and where it says
nothing. It found twelve, each printed by a section of the script. Before the change this is filed
with, every one printed a wrong figure or no entry; after it, each prints the right one.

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

## The stack of a walk begun again

A walk begun again drops its stack, and the stores said the old bytes until its first progress. The
ledger now holds a stack at nothing from the begin, a refold's apart, whose rows stand.

## Read afterwards, by one reader and not driven

`machine.py`: one sample over a second of one busy thread gave 1.00 of a core as this process's,
and `thread_cpu` of the calling thread equals `time.thread_time()`. Nothing found. A sampler whose
read raises says so once on stderr and takes no more; the report then says the machine was not sampled.

`trace.py`: the writer took the queued events by swapping the list for a new one, and an emitter
that had read the old list and not yet appended lost its event to a batch already written. The
queue is now taken from the left, an item at a time. Not driven: the gap is between two bytecodes.

`stats.py`: the bench's rate took a leg's progress for the window's. It reads the own range alone.

A second emitting thread: the graph tallied what the memo held by lane, so a refold's progress
told the hits of a leg under way; the tally is by lane and cut, and a test holds it. A dump and the
live ledger each take two threads' events in the order each was handed them, which for events
emitted within a few bytecodes of one another need not be one order: a sync and a begin so close
may give a walk one plan live and the other on replay. Left as it is.

## The time view, drawn

The monitor's window was drawn off screen over the walks of
`2026-11-28-what-the-monitor-says-against-what-was-spent.py` and looked at: the table holds the
clip's own range, then each period under a line naming its rows. The stores panel wrote a stack's
name under its figure, "clip cut stack" being longer than the room beside "none again"; a stack's
line now says no "again", nothing of a stack being made again, and a name is cut short of its figure.
