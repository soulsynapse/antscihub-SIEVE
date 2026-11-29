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

- [ ] The memo holds each array of 16 KB and more as a view into a slab it owns, and what it hands
  out reads and is written as the array given did.
  Check: `docs/findings/experiments/2026-11-28-a-walk-beside-the-arrays-an-earlier-walk-left.py`'s
  `kept` is at `control`'s rate in both walks and its heap has no more free blocks.
- [ ] What the memo's slabs take of memory is within its limit and one slab, whatever order it
  evicts in, and no pinned entry shares a slab with one that is not.
  Check: `tests/test_graph.py` or beside it, a seam: entries put past the limit and read so that
  the oldest stay, the slabs alive counted.
- [ ] The invariant that the memo keeps resident no byte it does not count holds of slabs, said of
  them: no array the memo holds shares memory with a cache's or with a buffer a run made, and
  each has no base but a slab of the memo's.
  Check: `tests/test_graph.py`, the invariant there, reworded and still red with the rule out.

Open, from a pass against the code:
- In a player the window's lane and the clip's put into the one memo by turns, and `Memo.order`
  keeps rows near the playhead back, so eviction out of the order of writing is the common case
  and not the rare one. The second box then asks either slabs by lane or survivors copied out of a
  slab mostly let go, and that is most of this deliverable's work. Neither was tried.
- The copy is made outside the memo's lock, which `peek` on the GUI thread waits on.
- `graph.to_hold` says a result that shares no buffer is held as it was made, uncopied; that
  contract changes with this, in its docstring and wherever it is cited.
- Measured on one footage size, 260 by 260. Whether arrays of a megabyte and more, which the heap
  may place apart, slow a walk at all was not asked, nor a table's object column of arrays.

## Walk reuses only what is current, and says what it reused

Assumes: nothing.

Facts to weigh. What is held and what the memo holds are keyed, and a walk drops what it was given
as a key moves; a held cut short of its rows is refused. A key does not see a tool's code
(`docs/spec/held-results.md`): a held result says the code it was made under and the cards mark
it, and a press takes it as any, so a press over results of other code ends in a turn with the
mark still on.

Opening a document is as it is: what is held loads and draws whatever code it was made under, and
nothing is walked for having opened.

- [ ] A press is given nothing held that was made under other code than the files as they lie, of
  the node or of one above it: those rows are walked, and no others.
  Check: `tests/test_cut.py` or beside it, a seam: with the clip held under the plan's keys and
  another code at one node, a press walks that node's rows and those of the nodes below it; under
  the same code it walks none.
- [ ] Where a tool's file is not the code the player runs, a press walks nothing of that node or
  below it, leaves what is held of them, and the header says the files are newer than the player
  and that a restart or Walk bare walks them.
  Check: the same seam, the tool's imported print made to differ from its file's.

Open, from a pass against the code:
- A held result that says no code, as one written before results said it, is taken as of other
  code and walked, as `held.marked` marks it. Recommended.
- A node that serves a cut file says no code of what is above it, so a file made under other code
  is reused and unmarked, as now. Not here unless Kendrick says.
- [ ] As a press ends the header says the rows walked and the rows taken from what was held, and
  of the rows walked how many ran against how many a store answered.
  Check: a one-off presses over a clip held whole, held in part and not held, and prints the line.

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
- [ ] A bare walk decodes no row of a served file twice.
  Check: `docs/findings/experiments/2026-11-28-the-clip-walked-as-bare-drives-it-under-a-ledger.py`
  under bare's own stores files no `thrash`.
- [ ] Nothing a bare walk wrote outside the document's folder outlives it.
- [ ] Which cuts in time a clip walk walks, and in what order, is said once and read by both.
  Check: `tests/test_seams.py`.

Open, from a pass against the code:
- The job file gives bare the tool folders and the video; with a document alone it has neither.
  The folders are the player's own by default. A document whose video a selector picks names
  many files and one run walks one: which, or each, is Kendrick's to say, and a run over many is
  likely what a runner with no player is for.
- A run with no player says how it ended to a script: an exit status that is not zero where a
  tool raised or the walk was refused, and the node and row on stderr. No box says so yet.
- A player with the document open writes the held file from its own runs some seconds after any
  is held, so a run with no player beside an open one has its file written over. Either the run
  refuses while a player holds the document, or the player takes the file's newer runs. Open.
- The button's walk and a document's are two ways in unless the button writes the document as it
  stands to its folder and starts the same one. Recommended: one way in.
- Why a small cache decodes a row twice is not known, so that box has no size yet.

The monitor does not see a bare walk: its rate and its end are on the header, and a walk to be
watched is Walk's.
