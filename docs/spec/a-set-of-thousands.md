# A set of thousands: what the player does of the whole configured set, where it goes, and the list as folders and a table

Read with `docs/findings/2026-11-30-the-configured-set-over-thousands-of-videos.md`, what was
seen and timed and what each pass is for; with
`docs/findings/2026-11-30-a-review-of-the-set-of-thousands-spec.md`, what a review of this spec
found and where in the tree; with `docs/playground/the_set_candidates.py`, the list
as Kendrick chose it; and with `sieve_player/configured.py`, `sieve_player/window.py` and
`sieve_player/bare.py`.

## How to read this

As `docs/spec/monitor.md`'s How to read this.

No answer the player gives is given up here. Every pass over the set answers something, the
finding says what, and a deliverable changes when and where an answer is worked out and never
whether it is right. A pass that turns out to answer nothing anyone reads is a `Fork:` for
Kendrick and is not cut by a session.

Words. The *configured set*, the *results* and a *runner* are `docs/spec/toward-vision2.md`'s.
A *pass over the set* is work done once for every video of it. The *player's thread* is the one
that draws the window and takes its input. *Stated* of a video and region is what the list says
of it: what is held, whether a walk walks it and why not.

## Every pass over the set is known

Assumes: nothing.

The finding has three, found by reading, on one document with no region. What else grows with
the set is not known, and the rest of this spec is only as whole as that list.

- [x] A one-off counts, against made-up sets of several sizes, the calls that touch a video
  (a footage print, a plan, a path input loaded, a results file opened, a selector's matches
  listed) under each act: a document opened, a selector's param changed, a watched file
  changed, the list opened, a row chosen, a save, a line from a walk of the set, a bare walk
  begun. It prints, an act, which counts grow with the set and how.
  Check: the one-off, no decoder opened and its lines the same every run; its output in a
  finding.
- [ ] The same acts are timed once in the player over the footage of the finding, with
  Kendrick's own document, regions and all, and the finding says of each what Kendrick waited.
  Check: the finding. The acts are Kendrick's to do; a session does not take his screen for them.
- [x] The finding says of each pass what it answers and who reads the answer when.
  Check: the finding, a line a pass the one-off counted.

Fork: a pass over the set the list above does not name. It is added under "The player's thread
does not grow with the set" as a box, with the count that showed it.

## The player's thread does not grow with the set

Assumes: Every pass over the set is known.

The window stops answering because each of these is worked out for every video, on the thread
that draws, each time any one of them could have moved.

- [x] What is stated of a video and region, and what is said to be reached, is what working it
  out from nothing would say, after each of: a param edited, a video's file replaced, a region
  file changed, added or removed, a cut file landed or deleted, a run filed by another process,
  the store chosen anew, the selector's matches changed. It is worked out again only for what
  one of those moved.
  Check: a seam test, each of those in turn against the answer from nothing.
- [x] A file a cutting tool wrote is no video of the configured set, whatever a selector's rule
  matches.
  Check: a seam test.
- [x] A row chosen in the list works out nothing of any other video and lists no selector's
  matches again.
- [x] What a walk filed of a video is stated by the time the walk says the next, and of the last
  when it ends; no other video is stated again for it, and none while no list is open.
- [x] Two videos of one name in two folders are two rows, each with its own note.
- [x] A video is planned against the lengths its own results say and no other video's.
- [x] The list is shown, every folder and video of it, before any video's file is read; what is
  held of each comes after, of what is in view first, the player's thread doing no more of it a
  turn however large the set; until then a folder's bar and count say how many of the videos
  under it are yet to be read.
  Check: a seam test, the turns taken on the test's thread and the files read counted: the rows
  are there with none read, and a turn reads no more for a set ten times the size.
- [x] A save only saves: it returns with no plan of the set made on the player's thread and asks
  nothing. What the saved document does not reach is worked out after it, the player's thread
  doing no more of it a turn however large the set, and the player says in a line that stays
  how far that has got, a count of the videos, and then how much nothing reaches; where that
  passes the size set under Results kept, a button beside the line lets the oldest go. What
  `toward-vision2`'s "What is kept" says stands: nothing the saved document reaches under any
  video and region is let go, nor anything the open video's plan reaches, and nothing is let go
  unasked. The button is of a pass that finished on the document as last saved; a save, a
  results file changed or a cut file landed since takes it away until a pass finishes again.
  Results Kept… reads the same pass. That pass is worked out from nothing each time, of no
  answer kept for the list: what is kept for the list is only ever shown. On Kendrick's word of
  2026-11-30.
- [x] What the list said of a video is kept for another session in one file of the document's
  results folder, and taken only where the document, the tools' and the player's code and the
  store are the same and every file it was read from is as it was and was not changed too near
  the keeping; a clip landing where none was moves a folder kept. On Kendrick's word of
  2026-11-30, over the line above as first written, which had it gone with the player's memory.
  Check: a seam test, a session after a session: nothing planned, then only what moved.
- [x] A file's footage print is read from the file once while its size and time stand, in any
  session: what was read is kept in the document's results folder by the file's path, size and
  time, and the list and a save's pass take it from there. Losing what is kept costs the reading
  again and nothing else. A print kept of a file whose time is not older than the keeping is not
  trusted, the file being one that may still be written. In the results folder on Kendrick's
  word of 2026-11-30.
  Check: a seam test, the files read counted: asked again with the process's own memory of it
  emptied, none is read; with the file's size changed, it is.
- [ ] A selector's matches are listed once a change to its rule or its folder, and its card
  takes them with no row a match made on the player's thread.
  Check: a seam test, with what states a video and what lists a selector's matches handed in
  and counted on the test's thread: none of either on a row chosen, the one video on a line
  from a walk; a one-off for the rest, timed over the footage of the finding and written there.

Not here: a faster plan. A plan a video is a few milliseconds; the cost is how many are made,
and the footage prints read cold.

## The list is folders and a table

Assumes: The player's thread does not grow with the set.

The mock-up is the form, on Kendrick's word of 2026-11-30: folders and a table over the other
two.

- [x] The folders under the selector's own are a tree on the left, to any depth, each with a
  bar of what is held of the regions under it and that as a count.
- [x] The table on the right is of the folder chosen: its own folders, then its own videos, a
  row each, and a column a region any video under it has. A video's cell is that region of it;
  a folder's cell is that region over every video under it. A row of a folder, entered, is the
  folder chosen.
- [x] A cell chosen is the video and region shown, as a row chosen is now.
- [x] The region columns share the width the table has, down to a floor, and a column too
  narrow for its name says it slanted; with more regions than fit, the table scrolls sideways
  with the name of the folder or video still in view.
- [x] A video the document is not walked under is a row saying why, with no cell.
- [x] The window has a title bar's maximize.
  Check: a one-off that hands the list made-up sets, three folders deep and 16 and 40 regions
  a video, and writes its pictures with no window opened.
- [x] Beside Walk All is a walk of what is chosen: a folder and all under it, a video, or one
  region of one video.
- [x] A folder's note says how many videos under it cannot be walked, in the colour a video's
  own "cannot" is in.
- [x] Where a region node has `serve clip` on, the list says, before a walk is begun, that the
  walk writes clips first and of how many of the videos it is about to walk, Walk All's and the
  walk of what is chosen each of its own.
- [x] A video chosen by its name and not by a cell is shown at the region last shown, where it
  has one of that name, and else at its first.
  Check: a seam test of what the runner is asked to walk with a folder, a video and one region
  chosen: those and no other. A test of the list's model, no window: a cell chosen gives its
  video and region, and a video chosen by its name after it gives that region where it has one
  and else its first. The one-off's pictures, its made-up set with a video that cannot be
  walked and `serve clip` on, for the note and the line about clips.
  Worth a look: the list over the footage of the finding.

## What a walk of the set costs is known

Assumes: nothing.

The first walk of footage this size has not been made, and nothing here guesses where its time
goes. It waits on the machine and the footage being Kendrick's to give, and the branch merges
with this box unticked.

- [ ] A finding says, of a bare walk of a document of Kendrick's whose selector is on one folder
  of the footage of the finding, where a video's time went: its decoder opened, its regions'
  clips written, its rows walked, its runs filed; and what the results and the clips took of
  the disk. The document has a node a walk walks and, for the clips' figures, `serve clip` on,
  and the finding says which document and what was on.
  Check: the finding, from the bare runner's own lines and a one-off beside them.

Fork: what that shows. Whether a walk of a set writes clips is the region tool's `serve clip`,
as now, and the list says so before the walk, on Kendrick's word of 2026-11-30; where the clips
written first are the cost, what is left is how the region tool writes many videos' at once.
Where one process a video at a time is, the paragraph below says whose that is.
Where neither, the finding names what is. A session takes none of these unasked.

How many videos are walked or cut at once is nothing the user sets, on Kendrick's word of
2026-11-30: a tool says what a walk writes, the region tool by `serve clip`, and the runner
says how many at once, from what the machine has and what it sees of its own rate. That is a
spec of its own, written once the finding above says what there is to share out; nothing of it
is built here.

Not here: the runner that walks several videos at once; a cut in time over a set; a set over more than
one selector.
