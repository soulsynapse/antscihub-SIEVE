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
  chain node unwalked, which it has no way to be told. What such a walk makes puts out no held
  run of the code on disk and is not held beside one that serves it, unless it has walked rows
  that one has not. What a press found of the code is one `held.CodeOnDisk`: `Chain.code` serves
  by it while the press stands, and `Runs.hold`'s `code` keeps by it until an edit, so a run a
  stopped press leaves is kept so too. `tests/test_held.py` holds both, and that the window's
  press hands it.

Open, from a pass against the code:
- A held result that says no code, as one written before results said it, is taken as of other
  code and walked, as `held.marked` marks it. Built so.
- The code a press found on disk is what both lanes are given by until the clip walk is stopped
  or an edit drops it, so the window's walk of a cut in time is given nothing of other code
  either while a clip walk stands asked. A window's own range is given what is held as before.
- A node that serves a cut file says no code of what is above it, so a file made under other code
  is reused and unmarked, as now. Not here unless Kendrick says.
- [x] As a press ends the header says the rows walked and the rows taken from what was held, and
  of the rows walked how many ran against how many a store answered.
  Check: `docs/findings/experiments/2026-11-29-the-line-a-press-ends-with.py`. A row is walked
  where a walked node's row was asked of the graph, and taken where what was held stood for it,
  a cut in time held whole being all of its rows. The line is told again where a recut walks
  cuts that waited on the clip's result, so it is of the press to its last cut. A walk's rows are
  counted as it ends or halts, so one begun again counts its rows once, a press begun over a
  walk under way counts that walk's rows to the press before, and a row at which no walked node
  read has a value is counted neither walked nor taken. `tests/test_cut.py` holds a Worker's line
  of each press and of one begun over a leg under way; a walk begun again is held by none. A recut after
  a press, of something else, still adds to its line. Seen on screen
  over the light document: held whole, 11308 taken; held of other code, 11308 walked, 11068 ran
  and 240 a store answered, the rows the window's own walk had put in the memo.

## Bare is a walk of a document, with or without a player

Assumes: nothing.

Facts to weigh, as the branch began. `bare.py` took a job file the window wrote and left a
pickle the window read and held; nothing but a player could start it or keep what it made. Its loop over the cuts in time
is its own, beside `worker._Legs`. Its decode cache at `HOLD` had a served file decoded again for
90 to 8787 of 11308 rows, a different count each run and at most a twentieth of the walk with the
machine quiet; a decode cache at the player's limit decodes none again and is a fifth slower for
the frames it holds, so the cache stays small. The folder `_start_bare` made was never removed.

- [x] `python -m sieve_player.bare <document>` walks a saved document with no player and leaves
  beside it the held file a player opening the document reads, as a clip walk and a save would.
  Check: a one-off walks a copy of the light document so, opens it in a player offscreen and
  prints what is held; the miniature's O8 holds that against a clip walk's.
  As built: `docs/findings/experiments/2026-11-29-a-document-walked-bare-with-no-player.py`
  walks a copy so and asks the checkpoint of a new Graph's chain, not of a player: the light
  document's one run serves every chain node over 11308 rows, and the stress document's 1035
  runs serve its chain and each of 1034 cuts in time whole. The player offscreen is the
  miniature's: `docs/playground/sim/miniature.py`'s second O8 walks a saved document by
  bare.main and opens a player on it that serves what a clip walk's player held, without
  walking. A player opened on screen on the light document's copy, by a script kept nowhere,
  held the one run and a press on Walk clip walked none. Where a file's stream ends short of its
  header, what the bare walk holds is of the header's count and is served under the stream's:
  `docs/findings/2026-11-29-a-result-of-the-headers-count-served-under-the-streams.md`.
  Not as a save would: the file is of the runs the walk made and no other, where a player's save
  keeps the runs it loaded and leaves out those walked in a cut that is no cut now.
- [ ] Nothing a bare walk wrote outside the document's folder outlives it.
  As built: Walk bare writes no folder: it saves the document and starts the walk of it, which
  writes the checkpoint beside it and the claim's file beside that, and nothing else.
- [x] Which cuts in time a clip walk walks, and in what order, is said once and read by both.
  Check: `tests/test_seams.py`. `walk.clip_legs` leaves out a cut whose walked node is not fed,
  which the Worker's lane passed over and `bare.py` walked; no test holds that.

Open, from a pass against the code:
- A document alone gives bare neither the tool folders nor the video. Built: the folders are
  those named after the document, the `tools` beside the package with
  none, and the video the one after `--video`, which Walk bare passes, else the one the document
  names. A document whose video a selector picks, with no `--video`, is
  refused, saying so: which file, or each, is Kendrick's to say, and a run over many is likely
  what a runner with no player is for.
- A run with no player says how it ended to a script. Built: exit status 1 and a line on stderr
  where the walk was refused or a tool raised, the node and row in it, 0 where the file was left.
- A cut that is provisional is walked by neither now; `bare.py` walked one before and held
  nothing of it.
- A player with the document open writes the held file from its own runs some seconds after any
  is held, so a run with no player beside an open one has its file written over. Built for now:
  the run refuses, a stand-in Kendrick may change. One process at a time has the checkpoint's
  `held.Claim`, a lock on a file beside it that the OS lets go of as the process ends; a player
  takes it as it opens the document and writes the checkpoint only under it, and a bare walk
  takes it as it begins and is refused without it, saying so. A player that opens a document
  whose claim another has writes none of its checkpoint and says so on hover. A player whose
  file another process wrote since it read or wrote it takes the file as unknown and writes it
  whole of its own runs.
- One way in. Walk bare saves the document, Save As where it has no path, lets go of the claim,
  and starts `python -m sieve_player.bare` on it over the video the player has open, writing
  nothing of the checkpoint while that runs; as it ends the player takes the claim again and
  holds the checkpoint's runs beside those it held, a file run in place of a held one walked
  alike, `held.alike`; a run under keys the saved document no longer has stays in the player
  and, by the save's rule, out of the file. The miniature's first O8 drives that path in this process.

The monitor does not see a bare walk: its rate and its end are on the header, and a walk to be
watched is Walk's.
