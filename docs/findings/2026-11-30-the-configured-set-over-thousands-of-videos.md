# The configured set over thousands of videos: what the list and a save do a video, and how often

2026-11-30, on v5-walk-all-over-many-videos at `9dc15113`, by
`docs/findings/experiments/2026-11-30-what-the-list-does-a-video.py` and by reading the tree. The
set is a file selector with `recurse` on over `D:\BeeAnnex`, 5,399 mp4 files of 3.13 TB on a
local disk that eight other processes were reading at the time. The document timed is
`video-tests/GoPro clip single v5.sieve` with that selector put before its video, read and never
saved: it has no region node, so nothing here is of a region file loaded a video or of a plan a
region, and Kendrick's own document, which has them, costs more by that much. Nothing was timed
in the player: its process, frozen at the time, could not be sampled, so which call it sat in is
read off the code and not seen.

## What was seen

Kendrick, in the player, with the selector on the whole folder: the header's Walk all…, which
only opens the list, left the window answering nothing for over a minute; a save did the same.

## What was timed

Over 40 of the matches spread evenly through them:

| | a video | over 5,399 |
| --- | --- | --- |
| the selector's matches, the recursive glob | | 0.4 s, once |
| `configured.of_video`: the document copied, its path inputs loaded | 0.2 ms | 1 s |
| `decoder.footage_print`, files not read before | 18.6 ms | 100 s |
| `decoder.footage_print`, the same files a second time | 2.9 ms | 16 s |
| `configured.planned` | 3.8–4.0 ms | 21–22 s |

The footage print reads a megabyte from each end of a file, so the first row is the disk and the
second the system's cache. `footage_print_by_stamp` keeps a print while a file's size and time
stand, in the process and not across sessions.

Not timed: the rows themselves, a `QProgressBar` in a widget of its own a row; `Folder.places`,
which opens every results file the document has; anything with results on disk, the document
having none.

## How often, read off the tree

Each line is a pass over the whole set on the player's thread.

- `PlayerWindow._fill_the_set` calls `configured.stated`, which for each video copies the
  document and loads its path inputs (`the_set`), then plans it (`planned`, which copies and
  loads again and takes the footage print) once, and once more for every length `Filed.clips`
  says a clip's run in the results is of. `Filed.clips` is of every results file and not of the
  video asked about, so with the set walked a video is planned once a distinct length any video
  has. It is called when the list opens, at Read Again, at Show the Document's Own, when a row
  is chosen (`_set_row_chosen`), at each `walking`, `skipped`, `refused` and `failed` line a walk
  of the set says (`_walk_all_said`), and when the walk ends.
- `PlayerWindow.kept`, at every save by `_keep_under_the_size`, calls `configured.reached_by`:
  the same plans, every video and every length, with `configured.Filed` reading every results
  file's records' places first.
- `PlayerWindow._note_selectors` runs each selector's `matches` and hands the whole list to its
  card. When it runs was not traced past `_pick_video` and the watch's reload.

So a row chosen, or a line from the walk, costs what opening the list does less the footage
prints already taken; and a walk of the whole set fills the list at least once a video.

## What each pass is for

Read off the docstrings and `docs/spec/toward-vision2.md`; none is idle.

- The footage print is which footage a file is wherever it lies and however it is named. A
  node's key and a results file's home are of it, so results follow a file moved or renamed.
- A plan under a video and region gives the keys a walk of it would hold: the list's "held"
  is those against the results' names, and a save's "reached" is those against every run, so a
  save lets go of nothing any video and region of the set reaches.
- A plan once a length is for a video whose stream ended short of what its container claims:
  its keys are of the rows it had, and the results say that length where the file does not.
- The path inputs loaded a video are that video's own region file, which says its regions.

## What was not looked at

A walk of the set itself. `bare.main` walks it one video after another in one process; with
`serve clip` on, a region's clip of every shape is written from the whole video by ffmpeg before
that video is walked; the results are a file a video and region in one folder. What any of that
costs over this footage is not known.
