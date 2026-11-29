# Walk tunes and bare is trusted: two buttons, each sure of what it is for

Read with `sieve_player/worker.py`, whose clip lane the Walk button starts; with
`sieve_player/bare.py`, the walk in a process of its own; and with
`docs/findings/2026-11-28-the-clip-walk-and-the-bare-walk-under-one-ledger.md`, which every figure
here is from.

## How to read this

As `docs/spec/monitor.md`'s How to read this.

Words. *Walk* is the header's button and the clip walk it starts in the player. *Bare* is the Walk
bare button and `bare.py`. *Held* is `PlayerWindow.runs`, what earlier walks left.

## Why

The branch asked whether the two could be one. They are two for reasons: Walk reuses what the
player holds, shows rows as they land and is in the monitor, which is tuning; bare starts from
nothing, runs the tools' files as they lie, outlives a tool that takes its process down and is not
slowed by what the window holds, which is the run that is trusted. Walk cannot have bare's without
a second memo, the ledger taught of it and the memo let go at each press, and bare cannot reuse. So
both stay, Kendrick's word of 2026-11-28, and each is made sure: Walk says what it reused and
reuses nothing of other code, and bare asks nothing of him.

## Neither is throttled

Assumes: nothing.

- [x] The player's process and a bare walk's are opted out of Windows' power throttling of
  execution speed as they start, by `machine.full_speed`; elsewhere than Windows nothing is done.
  Check: `docs/findings/experiments/2026-11-28-the-clip-walked-as-bare-drives-it-under-a-ledger.py`'s
  `cores-unthrottled`, which opts out by the same call, prints no processor past the machine's
  performance cores, 15 on the i9-14900KF. That `play` and `bare.main` call it is read, not run.

Facts to weigh. Beside a game in the foreground a walk's thread was moved to the efficiency cores
and left there in every process that did not opt out, a player on the screen and the bare walk it
started among them, at a rate 1.7 times lower. With the machine quiet it is moved for a fraction of
a second and comes back, a twentieth to a tenth of the walk. Opted out it was not moved in either.

## What the memo holds does not slow a walk

Assumes: nothing.

Facts to weigh. A walk into the player's memo falls to a quarter of its rate as the memo fills,
and a walk beside a full memo starts there: each temporary a tool frees is a hole between two
arrays the memo keeps, and `malloc` of a block larger than the holes passes over every one. With
`Memo.put` holding a view into a slab in place of each array of 16 KB and more, both walks are at
the rate of a memo of 64 MB, for a copy of 28 us an array. The decode cache's frames in slabs
added nothing. A view keeps its whole slab, so a memo evicting out of the order it was written in
may hold slabs its limit does not count, and an entry pinned to an owner would keep one for good.
`tests/test_graph.py` holds as an invariant that no array the memo holds has a base larger than
itself, so that the memo keeps resident no byte it does not count and what it discards is freed;
`docs/spec/memo-holds-no-view.md` is where that is from. A view into a slab is such an array.

- [x] The memo holds each image-shaped array of 16 KB to an eighth of a slab as a view into a slab
  it owns, read-only as what it held before was, and one of a megabyte and more, which the heap
  places apart, as its own.
  Check: `docs/findings/experiments/2026-11-28-a-walk-beside-the-arrays-an-earlier-walk-left.py`'s
  `kept` is at `control`'s rate in both walks and its heap has no more free blocks.
- [x] What the memo's slabs take of memory is within its limit, a quarter of it and four slabs,
  whatever order it evicts in, and no pinned entry lies in a slab.
  Check: `tests/test_graph.py`, a seam: entries put past the limit with one in eight kept back,
  the slabs' bytes read at each put.
- [x] The invariant that the memo keeps resident no byte it does not count holds of slabs, said of
  them: no array the memo holds shares memory with a cache's or with a buffer a run made, and
  each has no base but a slab of the memo's.
  Check: `tests/test_graph.py`, the invariant there, reworded and still red with the rule out.

Open, from a pass against the code:
- In a player the window's lane and the clip's put into the one memo by turns, and `Memo.order`
  keeps rows near the playhead back, so eviction out of the order of writing is the common case.
  Views left in a slab mostly let go are copied on into a slab apart from the one new entries are
  put in. Its bound and its cost are measured in a loop of puts and not in a player.
- The copy is made under the memo's lock, which `peek` on the GUI thread waits on: 28 us an
  array, and a slab emptied is at most seven megabytes copied.
- Measured in walks on one footage size, 260 by 260. A table's object column of arrays is held
  as it was.

## Walk reuses only what is current, and says what it reused

Assumes: nothing.

Facts to weigh. What is held and what the memo holds are keyed, and a walk drops what it was given
as a key moves; a held cut short of its rows is refused. A key does not see a tool's code
(`docs/spec/held-results.md`): a held result says the code it was made under and the cards mark
it, and a press takes it as any, so a press over results of other code ends in a turn with the
mark still on.

Opening a document is as it is: what is held loads and draws whatever code it was made under, and
nothing is walked for having opened.

- [x] A press is given nothing held that was made under other code than the files as they lie, of
  the node or of one above it: those rows are walked, and no others.
  Check: `tests/test_held.py`, a seam: with a run held under the chain's keys and another code at
  one node, a chain told the code on disk is served neither that node's result nor the one
  below's, and the run a walk then makes takes the held one's place; under the same code it is
  served both. `docs/findings/experiments/2026-11-29-a-press-over-results-of-other-code.py`
  takes a Worker's turns over the light document so given: 11308 rows stepped with the stepped
  node of other code, none on the press after.
- [ ] Where a tool's file is not the code the player runs, a press walks nothing of that node or
  below it, leaves what is held of them, and the header says the files are newer than the player
  and that a restart or Walk bare walks them.
  Check: the same seam, the tool's imported print made to differ from its file's.
  As built: such a node and those below are given whatever is held of them, of any code, and the
  header says so as the press begins and as it ends; the seam and the one-off hold that. Not so:
  a node of them with nothing held is walked, under the code the player runs, and a node that
  runs whole runs again as at every press, its result taking a held one's place where that said
  other code than the player runs. A press that walks none of them needs the worker to leave a
  chain node unwalked, which it has no way to be told.

Open, from a pass against the code:
- A held result that says no code, as one written before results said it, is taken as of other
  code and walked, as `held.marked` marks it. Built so.
- The code a press found on disk is what both lanes are given by until the clip walk is stopped
  or an edit drops it, so the window's walk of a cut in time is given nothing of other code
  either while a clip walk stands asked. A window's own range is given what is held as before.
- A node that serves a cut file says no code of what is above it, so a file made under other code
  is reused and unmarked, as now. Not here unless Kendrick says.
- [ ] As a press ends the header says the rows walked and the rows taken from what was held, and
  of the rows walked how many ran against how many a store answered.
  Check: a one-off presses over a clip held whole, held in part and not held, and prints the line.
  Not built: a clip walk given every stepped node takes one turn and tells its length as walked,
  and a cut in time's walk tells no count of rows that ran, so the line needs the worker to tell
  both first.

## Bare is a walk of a document, with or without a player

Assumes: nothing.

Facts to weigh. `bare.py` takes a job file the window writes and leaves a pickle the window reads
and holds; nothing but a player can start it or keep what it made. Its loop over the cuts in time
is its own, beside `worker._Legs`. Its decode cache at `HOLD` had a served file decoded again for
90 to 8787 of 11308 rows, a different count each run and at most a twentieth of the walk with the
machine quiet; a decode cache at the player's limit decodes none again and is a fifth slower for
the frames it holds, so the cache stays small. The folder `_start_bare` makes is never removed.

- [ ] `python -m sieve_player.bare <document>` walks a saved document with no player and leaves
  beside it the held file a player opening the document reads, as a clip walk and a save would.
  Check: a one-off walks a copy of the light document so, opens it in a player offscreen and
  prints what is held; the miniature's O8 holds that against a clip walk's.
  As built: `docs/findings/experiments/2026-11-29-a-document-walked-bare-with-no-player.py`
  walks a copy so and asks the checkpoint of a new Graph's chain with no player: the light
  document's one run serves every chain node over 11308 rows, and the stress document's 1035
  runs serve its chain and each of 1034 cuts in time whole. A player opened on screen on the light document's copy, by a script
  kept nowhere, held the one run, counted 11308 rows, and a press on Walk clip walked none.
  Not done: the stress document in a player, and the miniature's O8. A Decoder made bare says
  the rows the file's header says until it has read to the stream's end, 11328 for 11308 on
  this footage; the player opened so said 11308 from the start, and why was not read.
- [ ] A bare walk decodes no row of a served file twice.
  Check: `docs/findings/experiments/2026-11-28-the-clip-walked-as-bare-drives-it-under-a-ledger.py`
  under bare's own stores files no `thrash`.
  Not built, and the cause is no cache's: `background` asks 49 rows spread over the file before
  the walk, and the decoder steps through the 230 rows between two of them wherever a seek has
  measured dearer than that, which it does by the clock and so differently each run; then each
  cut in time's walk reads its rows after the clip's has. Every row passed is decoded and let go
  by a cache of `HOLD`. `docs/findings/experiments/2026-11-29-who-has-a-bare-walk-decode-a-row-again.py`
  counts it. A step is 0.05 ms on this footage, so a pass of the file again is half a second of
  a walk of five. The box holds only with every frame kept, which measured a fifth slower, or
  with the samples and the cuts read some other way; whether it stays a box is Kendrick's.
- [ ] Nothing a bare walk wrote outside the document's folder outlives it.
  As built: the folder the window makes for a job is removed as the bare walk ends, however it
  ends, and a walk of a document writes the checkpoint beside it and nothing else. Seen
  once in a player on screen: the folder was there as the walk began and gone as it ended.
  No test holds it, and the folders earlier walks left in the temp folder are still there.
- [x] Which cuts in time a clip walk walks, and in what order, is said once and read by both.
  Check: `tests/test_seams.py`.

Open, from a pass against the code:
- The job file gives bare the tool folders and the video; with a document alone it has neither.
  Built: the folders are those named after the document, the `tools` beside the package with
  none, and the video the one the document names. A document whose video a selector picks is
  refused, saying so: which file, or each, is Kendrick's to say, and a run over many is likely
  what a runner with no player is for.
- A run with no player says how it ended to a script. Built: exit status 1 and a line on stderr
  where the walk was refused or a tool raised, the node and row in it, 0 where the file was left.
- A cut that is provisional is walked by neither now; `bare.py` walked one before and held
  nothing of it.
- A player with the document open writes the held file from its own runs some seconds after any
  is held, so a run with no player beside an open one has its file written over. Either the run
  refuses while a player holds the document, or the player takes the file's newer runs. Open.
- The button's walk and a document's are two ways in unless the button writes the document as it
  stands to its folder and starts the same one. Recommended: one way in.
- Why a small cache decodes a row twice is not known, so that box has no size yet.

The monitor does not see a bare walk: its rate and its end are on the header, and a walk to be
watched is Walk's.
