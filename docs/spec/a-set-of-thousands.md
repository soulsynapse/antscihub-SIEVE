# A set of thousands: what the player does of the whole configured set, where it goes, and the list as folders and a table

Read with `docs/findings/2026-11-30-the-configured-set-over-thousands-of-videos.md`, what was
seen and timed and what each pass is for; with `docs/playground/the_set_candidates.py`, the list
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

- [ ] A one-off counts, against made-up sets of several sizes, the calls that touch a video
  (a footage print, a plan, a path input loaded, a results file opened, a selector's matches
  listed) under each act: a document opened, a selector's param changed, a watched file
  changed, the list opened, a row chosen, a save, a line from a walk of the set, a bare walk
  begun. It prints, an act, which counts grow with the set and how.
  Check: the one-off, its lines the same every run; its output in a finding.
- [ ] The same acts are timed once in the player over the footage of the finding, with
  Kendrick's own document, regions and all, and the finding says of each what Kendrick waited.
  Check: the finding. The acts are Kendrick's to do; a session does not take his screen for them.
- [ ] The finding says of each pass what it answers and who reads the answer when.

Fork: a pass over the set the list above does not name. It is added under "The player's thread
does not grow with the set" as a box, with the count that showed it.

## The player's thread does not grow with the set

Assumes: Every pass over the set is known.

The window stops answering because each of these is worked out for every video, on the thread
that draws, each time any one of them could have moved.

- [ ] What is stated of a video and region is worked out when first wanted and again only when
  something it is of has moved: the document where its plan reads it, that video's file, its
  region file, or its results file.
- [ ] A row chosen in the list works out nothing of any other video.
- [ ] A line from a walk of the set has the videos it names stated again and no other.
- [ ] A video is planned against the lengths its own results say and no other video's.
- [ ] The list is shown, every folder and video of it, before any video's file is read; what is
  held of each comes after, of what is in view first, and the window takes input while it comes.
- [ ] A save returns with no plan of the set made on the player's thread. What `toward-vision2`'s
  "What is kept" says stands: nothing the saved document reaches under any video and region is
  let go, and nothing is let go unasked.
- [ ] A file's footage print is read from the file once while its size and time stand, in any
  session.
- [ ] A selector's card that lists its matches takes input with thousands of them.
  Check: a seam test, with what states a video handed in and counted on the test's thread:
  none on a row chosen, the named ones on a line from a walk; a one-off for the rest, timed
  over the footage of the finding and written there.

Open: what a save does of results nothing reaches. Now a save works out, of everything on disk,
which results no setting of the document reaches any more, and where those pass the size set
under Results kept it asks, in a box, whether the oldest go. Working that out is a plan of every
video, so it cannot be done before the save returns. Three forms: the save waits on it behind a
bar; the save returns and the box comes whenever the answer does, over whatever is being done by
then; or a save only saves, and the player says in a line that stays, once it knows, how much
nothing reaches, with the letting go behind a button beside it. Recommended: the third. Kendrick
on 2026-11-30 found the recommendation as first worded here unanswerable; not built until he
picks.

Not here: a faster plan. A plan a video is a few milliseconds; the cost is how many are made.

## The list is folders and a table

Assumes: The player's thread does not grow with the set.

The mock-up is the form, on Kendrick's word of 2026-11-30: folders and a table over the other
two. What it shows that he has not yet ruled on is under `Open:`.

- [ ] The folders under the selector's own are a tree on the left, to any depth, each with a
  bar of what is held of the regions under it and that as a count.
- [ ] The table on the right is of the folder chosen: its own folders, then its own videos, a
  row each, and a column a region any video under it has. A video's cell is that region of it;
  a folder's cell is that region over every video under it. A row of a folder, entered, is the
  folder chosen.
- [ ] A cell chosen is the video and region shown, as a row chosen is now.
- [ ] The region columns share the width the table has, down to a floor, and a column too
  narrow for its name says it slanted; with more regions than fit, the table scrolls sideways
  with the name of the folder or video still in view.
- [ ] A video the document is not walked under is a row saying why, with no cell.
- [ ] The window has a title bar's maximize.
  Check: a one-off that hands the list made-up sets, three folders deep and 16 and 40 regions
  a video, and writes its pictures with no window opened.
- [ ] Beside Walk All is a walk of what is chosen: a folder and all under it, a video, or one
  region of one video.
- [ ] A folder's note says how many videos under it cannot be walked, in the colour a video's
  own "cannot" is in.
- [ ] Where a region node has `serve clip` on, the list says, before a walk is begun, that the
  walk writes clips first and of how many of the videos it is about to walk, Walk All's and the
  walk of what is chosen each of its own.
  Worth a look: the list over the footage of the finding.

Open: which region is shown when a video is chosen by its name and not by a cell. The mock-up
shows the region last shown, where the video has one of that name, and else its first; the
other form is always its first. Built as the mock-up unless Kendrick says otherwise.

## What a walk of the set costs is known

Assumes: nothing.

The first walk of footage this size has not been made, and nothing here guesses where its time
goes.

- [ ] A finding says, of a bare walk over a folder of the footage of the finding with Kendrick's
  document, where a video's time went: its decoder opened, its regions' clips written, its rows
  walked, its runs filed; and what the results and the clips took of the disk.
  Check: the finding, from the bare runner's own lines and a one-off beside them.

Fork: what that shows. Whether a walk of a set writes clips is the region tool's `serve clip`,
as now, and the list says so before the walk, on Kendrick's word of 2026-11-30; where the clips
written first are the cost, what is left is how the region tool writes many videos' at once.
Where one process a video at a time is, see the `Open:` below.
Where neither, the finding names what is. A session takes none of these unasked.

Open: where walking the set in several processes lives. Kendrick, 2026-11-30: probably the
region tool. Against that as read: the runner walks a set whose document has no region node,
one video after another, so several processes for the walk cannot be the region tool's alone;
what can be is its clips, several videos' written at once. Which he meant is his to say.

Not here: a walk of the set in several processes; a cut in time over a set; a set over more than
one selector.
