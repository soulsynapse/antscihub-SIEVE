# Toward VISION2: the files are the record, what is kept, cut files with the footage, one runner, and what is configured is walked

Read with `VISION2.md`, the story and the cases this is judged against; with
`docs/plan-toward-vision2.md`, whose six lines are the sections here, in its order, on one branch;
and with `sieve_player/held.py`, `sieve_player/bare.py` and `sieve_player/window.py`.

## How to read this

As `docs/spec/monitor.md`'s How to read this.

Words. The *results* are `<document>.results/`, a file a video and region. A *runner* is what
walks a document with no one watching: the bare process, or Walk clip in the player. The
*configured set* is every video the document's selector matches and every region of each video's
region file; with no selector, the one video, and with no region file, the whole frame.

## The files are the record

Assumes: nothing.

- [x] `docs/playground/sim/miniature.py` has an oracle that a player whose results pass its bytes
  leaves on disk every run it filed, and it fails on the tree as it is.
- [x] A writer adds a run to a results file and takes one out, by name, and does nothing else to
  it: no write makes a file equal to what a process holds. A run goes from a file where one that
  stands in for it came, where Let Go is pressed, and under "What is kept"; never for a limit on
  memory.
- [x] A player reads the files of the videos and regions its plan now walks and no other, and
  reads another's as the plan comes to it.
  Check: the miniature; `tests/test_held.py`'s seams, of adding and taking out.

Not here: a run memory let go that is asked for again is walked again and not read back.

## What is kept

Assumes: The files are the record.

- [x] A result is *reached* where the document as last saved, under any video and region of its
  configured set, has a node under the result's key and, of a result below a cut in time, makes
  that cut. A run is reached while it holds a reached result that no run filed after it holds
  over its rows. A reached run is never let go but by Let Go or by one that stands in for it.
- [x] What is not reached is kept under a size the user sets, the oldest let go first at a save,
  and a save that would let any go says how much and asks first. The size is the document's.
- [x] The player says the size of what is reached and of what is not.
- [x] A node on the canvas says its held results are of older code, as its card does.
  Check: the miniature, cases 4 and 10 of `VISION2.md` as oracles; a seam for what is reached.

## Cut files lie with the footage

Assumes: nothing.

- [ ] A region's cut file lies in a folder beside the footage it is cut from, and in the store
  where that folder cannot be written; it is found in either.
- [ ] A study's folder copied elsewhere serves what was held of each region there, with no cut
  made again.
  Check: a one-off copies a folder of a video, its region file, its cut files and a document with
  its results, and opens it on the copy.

A cut file in the store alone is found there still; none is moved.

## One runner

Assumes: The files are the record.

- [ ] A runner walks nothing a results file holds under the keys it would make, and reads what
  another filed before each cut it walks.
- [ ] A runner makes the cut file a region asks for where there is none, and then walks it.
- [ ] Walk clip in the player and the bare process are one walk: the miniature's O8 holds of both
  as it does.
  Check: the miniature, cases 1 and 9 as oracles; the one-off of a bare walk killed part way,
  whose second walk walks only what the first left.

## What is configured is walked

Assumes: One runner; What is kept.

- [ ] A runner of a document walks every region of the video's region file, each filed in its
  own results file, and says of each as it goes.
- [ ] A runner of a document whose video a selector feeds walks every video it matches. A video's
  region file is found by the video's name; a video with none is said, with why, and the rest
  are walked.
- [ ] The player lists the configured set, and of each video and region what is held, what can
  run and what cannot and why; choosing one shows it, and is no edit to the document.
  Check: the miniature, case 6 as an oracle; a one-off over a folder of clips against the same
  clips walked as documents one at a time.

## A check of a tool alone

Assumes: nothing.

- [ ] A command asks of one tool, on made footage, that its result over a cut is its result over
  the whole, twice, under two counts of rows, in a new process, and says which of its declarations
  a difference means.
  Check: the command on every tool under `tools/`, and on a tool made wrong in each way.
