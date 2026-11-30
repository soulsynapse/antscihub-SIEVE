# Held filed by video and region: what is held of each is a file of its own, and no writer loses another's

Read with `sieve_player/held.py`, the checkpoint as it was; with `sieve_player/bare.py` and
`sieve_player/window.py`, its two writers; with `tools/_cutfile.py`, which names a cut file by what
it holds; and with `docs/plan-toward-vision2.md`, whose second line this is and whose "Settled"
says what Kendrick ruled of it.

## How to read this

As `docs/spec/monitor.md`'s How to read this.

Words. A *held file* is what is held of one video and one region. A region here is one set by
hand, a cut in pixels; a cut in time is not one. The *folder* is where a document's held files
lie: `<document>.results/`, beside it. To the user what is held is the document's *results*, the
work done and returned to, not a checkpoint and not a cache; `held` stays the code's word for how.

## Why

`<document>.checkpoint` is one file every writer writes whole. A bare walk of a document wrote its
own runs over the rest, a save left out every run of a region not shown, and a player open beside a
bare walk still writes over what that walk left. Each was patched where it was found
(`docs/spec/walk-tunes-bare-is-trusted.md`). A cut file has none of this: it is named by what it
holds and never written over (`docs/spec/cut-files.md`). Periods are why a held run is not a file
each: they move with a band, and a thousand files would be made and orphaned at a move.

## The miniature shows it first

Assumes: nothing.

- [x] `docs/playground/sim/miniature.py` has an oracle that a player and a bare walk of one
  document, each walking while the other holds runs, leave every run of both, and it fails on the
  checkpoint as it is.
  Check: the miniature, run before and after.

## A held file for each video and region

Assumes: The miniature shows it first.

- [x] What is held of a video and a region is one file in the folder, named by a digest of the
  footage's print, the region's extent and how it is cut, as that region's cut file is; a region
  drawn again is another file.
- [x] A run is filed under the innermost region that holds all its results read: the video's own
  file where a node is above every region or reads two, a nested region's own where it is inside
  one. A cut in time's run is a record in its region's file.
- [x] A player opens on every held file of its document, and what it holds is what it held of the
  one checkpoint: the miniature's O8, O11 and O14 hold as they did.
  Check: the miniature; `tests/test_held.py`'s seams, of files in place of the one.

`<document>.checkpoint` is read no more: what was held under it is walked again, and the file is
left where it lies. Said to Kendrick before it landed.

## No writer loses another's

Assumes: A held file for each video and region.

- [x] A writer writes only the held file of what it walked, whole or not at all, its runs held
  among the runs the file has as it is written, under a lock held for that write alone.
- [x] A player reads a held file again where its size or time moved since it read or wrote it,
  and shows what came.
- [ ] A bare walk of a document writes a region's held file as each run of it is held, so a walk
  that dies leaves what it finished.
  Check: `tests/test_held.py`, a seam: two writers of one region by turns, and of two regions; a
  one-off kills a bare walk part way and opens a player on what it left.

Not here: what is kept and what is let go, which is the plan's third line. Until then a held
file keeps every run under the byte budget, as the checkpoint does.
