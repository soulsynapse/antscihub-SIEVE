# A result of the header's count served under the stream's

`experiments/2026-11-29-a-result-of-the-headers-count-served-under-the-streams.py`, on a copy of
`video-tests/GoPro-stress-test-periods.sieve`. Its walked file is a crop whose header says 11328
rows and whose stream ends at 11308. `python -m sieve_player.bare` walked it first, its decoder
saying 11328 until the walk reached the end. A Worker then walked the clip under a new Graph twice.

| the Graph began under | the checkpoint serves the chain | `reduce_4` against bare's |
|---|---|---|
| the header's count, 11328 | no | the same, every field |
| the stream's count, 11308 | yes | `signal` differs on 11307 of 11308 rows, by up to 4.04 on a mean of 39.3; `gate` on 156 |

The light document's file ends where its header says, and both walks there are bare's and are served.

`background` spaces its samples over `frames.rows`, which ends at the footage's count, so its
composite is of other rows under the two counts, and everything below it is other. Nothing
keyed sees the count: a result made under the header's is served to a Graph of the stream's,
and the cuts in time cut by it are other cuts, 1034 cuts over 4700 rows from the checkpoint
against 1042 over 4834 walked afresh. Under the header's count the run is refused only for being short of
the clip.

Which count a player's Graph begins under on this file, and whether a walk that finds the
stream short is walked again under the new count, was not read.
