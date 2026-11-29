# One walk: the Walk button walks as the bare walk does and shows as the clip lane does, and the bare walk goes

Read with `sieve_player/worker.py`, whose clip lane the Walk button starts; with
`sieve_player/bare.py`, the walk in a process of its own; with `sieve_player/graph.py`, whose one
memo both lanes write; and with
`docs/findings/2026-11-28-the-clip-walk-and-the-bare-walk-under-one-ledger.md`, which every figure
here is from.

## How to read this

As `docs/spec/monitor.md`'s How to read this. One thing more: the bare walk and its button stand
untouched until "Kendrick has seen Walk behave" is ticked, and that box is his to tick.

Words. *Walk* is the header's button and the clip walk it starts. *Held* is `PlayerWindow.runs`,
what earlier clip walks left. A *press* is one Walk from the button to its end or its stop.

## Why

Two walkers are kept. Bare is the one used, for its rate and for starting from nothing; the clip
lane is the one that shows rows as they land, keeps them at a stop or a raise, drops at an edit and
is in the monitor. The gap in rate is not the process: it is Windows moving the thread to the
efficiency cores, the arrays the process holds, and bare's small decode cache.

## The player is not throttled

Assumes: nothing.

- [ ] The player's process, and a bare walk's while there is one, is opted out of Windows' power
  throttling of execution speed as it starts; elsewhere than Windows nothing is done.
  Check: a one-off prints the processor a clip walk's thread is on at each telling, over the light
  document's clip, in a player and in the process a bare walk is started as: none past 15.

## A press walks from nothing held

Assumes: nothing.

Facts to weigh. `Worker.give_clip` hands the clip walk the held stepped results, and a press with
every stepped node and head held ends in a turn; the clip lane's legs are given what is held of a
cut and pass over one held whole. That passing over is also what stops a cut being walked twice in
a press: `recut` queues every cut of the plan again, and the plan's cuts move as the press's own
results are held. `bare.py` holds that with a set of the cuts it has tried. Held results of other
code than the files' are given as any are, so a press over them ends in a turn with the mark still
on the cards.

- [ ] A press walks the clip's own range from its first row and every cut in time of the plan not
  provisional, whatever is held; no cut is walked twice in a press under one plan's keys.
  Check: `tests/test_cut.py`, a seam: with the clip and every cut held under the plan's keys, a
  press walks every row of each, and a `recut` mid-press walks no cut again.
- [ ] The window is served from what is held as it is now, with no press.
  Check: the tests that hold a served window stand unedited.

Open: a series node edited below a held stepped node, after a reopen, is today a press that ends in
a turn. With this it is a whole walk, until the chain is run again over what is held with no press,
as `rerun_series` does over a standing stack. Recommended: that follows as its own deliverable and
this branch does not wait on it. A session does not build it here.

## A clip walk's rows are in a memo of its own

Assumes: nothing.

Facts to weigh. `Graph._memo_order` keeps back the rows inside `holds()`, the window's; a memo of
the clip lane's has no such rows to keep. The ledger files every `evict` under "memo" by key and
row, and would count a window's first computing of a row the clip's memo had let go as made again.
`Graph.progress` and `Graph.tally` read the one memo. A static node's result is pinned in it.

- [ ] What the clip lane computes, its own range and its cuts, is read from and put in a memo of
  the lane's, of `budget`'s `hold`; the window's memo holds nothing a clip walk made and a clip walk
  reads nothing the window made. The decoder and its cache are the one.
  Check: `tests/test_graph.py`, an invariant: a clip walk over rows the window walked runs each
  node again, and leaves the window's memo as it found it.
- [ ] A press begins with the lane's memo empty, a static node's result with the rest.
- [ ] The ledger says a result made again of the store that let it go and of no other, and a
  lane's progress carries its own memo's figures.
  Check: `tests/` beside the ledger's own, a seam: a window walk after a clip walk of the same rows
  files nothing made again.

## A walk's rate does not fall with what the window holds

Assumes: A clip walk's rows are in a memo of its own.

Facts to weigh. A walk into a memo of 64 MB runs at a third to a fifth of its rate while 22616
arrays of an earlier walk are held in the process, and at its rate once they are freed or copied
into 58. So a memo of the lane's own is not enough in a player whose window has filled its memo.
What the count of arrays costs between none and 22616 is not measured, nor whether the decode
cache's frames cost the same.

- [ ] A clip walk of the stress document in a player whose window's memo is at its limit runs
  within a tenth of the same walk in a player just opened.
  Check: a one-off fills the window's memo by walking windows down the clip on the worker's thread,
  then walks the clip, and prints both rates.

Open: how. (a) A press lets go of the window's memo but the window's own rows, and the window
computes again what it revisits after; a dozen lines, and what was measured as "emptied".
(b) The memo holds its planes in slabs; nothing is let go and window walks gain too, but an array
handed out must outlive its slot's reuse, and `docs/spec/memo-holds-no-view.md` is reopened.
Recommended: (a) here, (b) on a branch of its own through the miniature if the window's own walks
are found to pay.

## Kendrick has seen Walk behave

Assumes: every deliverable above.

- [ ] Walk and Walk bare leave the same held over the stress document and the light one.
  Check: the miniature's O8, unedited.
- [ ] Walk's rate is within a tenth of Walk bare's on the stress document and within a fifth on
  the light one, both unthrottled, in a player on the screen.
  Check: a one-off, run with his leave since it takes the screen; its figures go in a finding.
- [ ] Kendrick has used Walk in place of Walk bare and says it behaves. His to tick.

## The bare walk is gone

Assumes: Kendrick has seen Walk behave.

Facts to weigh. `bare._Told` is imported by `tests/test_cut.py`, `tests/test_graph.py` and
`tests/windowing.py`; the miniature's O8 runs `bare.main`; five scripts under
`docs/findings/experiments/` import `bare`. O8 and goal 3 of `docs/playground/JOURNAL.md` name the
bare walk, and O8's "only the faster for having no window beside it" is not what was measured.

- [ ] `sieve_player/bare.py`, the Walk bare button and all that serves only them are gone, and
  `budget`'s `hold` is the clip lane's memo's alone.
- [ ] The miniature's O8 holds a clip walk against a fresh player's walk of the same document.

Open: the experiments that import `bare`, kept broken, mended or deleted; and the journal's O8 and
goal 3 reworded. Kendrick's.

## What Walk will not do that Walk bare does

None is a box. Each is a thing a walk in the player's process cannot have, or has only by more
than is planned here.

- Run the tools' files as they lie at the press. The player runs each tool as `discover` imported
  it; a tool edited since is walked as it was and the cards say other code, until the player is
  opened again.
- Outlive a tool that takes the process down. `docs/findings/2026-11-21-bare-walk-crashes-on-the-full-file.md`
  is such a walk; in the player it takes the window and what was not saved.
- Walk while the window works. The worker's one thread turns a scrub and the window's walk before
  the clip's, so a walk under a playing or scrubbed window waits, as
  `docs/findings/2026-11-17-a-clip-walk-under-a-playing-window.md` has it.
- Be free of the window on light rows: 0.02 to 0.03 ms a row beside a paused window and 0.05 for
  the stream the monitor reads, of 0.28.
