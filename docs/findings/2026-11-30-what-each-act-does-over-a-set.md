# What each act of the player does for every video of a configured set, counted

2026-11-30, on v5-walk-all-over-many-videos, by
`docs/findings/experiments/2026-11-30-what-each-act-does-over-a-set.py`. Made-up sets of 40 and
of 400 videos in two folders, each video cut by the two regions a file beside it names, both
selectors with `recurse` on and `serve clip` off, the files dated an hour back; a player window
no screen shows, no decoder opened, the list's and the save's turns taken one after another to
their end. The lines are the same on two runs. Nothing here is a time: what Kendrick waits over his own footage is his to
measure, and `2026-11-30-the-configured-set-over-thousands-of-videos.md` has what a call costs.

## What was counted

Calls at 40 videos / at 400. A count that is the same at both does not grow with the set. A
folder walked is a walk of a selector's folder: one under `one_walk`, which every asking of
matches within the same look, pass, runner's set or pick of the video is then answered from,
or a recursive listing outside one, which is its own walk. A walk of the store's folder or of
the code's own is no selector's and is not counted.

| act | footage print read | plan made | path inputs loaded | results file read | matches listed | folder walked |
| --- | --- | --- | --- | --- | --- | --- |
| the document opened | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 6 / 6 | 1 / 1 |
| the list opened and read to its end | 40 / 400 | 80 / 800 | 120 / 1200 | 80 / 800 | 161 / 1601 | 1 / 1 |
| a cell of the list chosen | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 3 / 3 | 0 / 0 |
| the list come back to, nothing moved | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 41 / 401 | 1 / 1 |
| one video's region file changed, and the list come back to | 0 / 0 | 3 / 3 | 4 / 4 | 3 / 3 | 46 / 406 | 1 / 1 |
| a line from a walk of the set, of one video left | 0 / 0 | 2 / 2 | 3 / 3 | 2 / 2 | 4 / 4 | 0 / 0 |
| the document saved, and its pass to its end | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| a watched file changed | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 1 | 1 / 1 |
| the player opened again, and the list read to its end | 1 / 1 | 3 / 3 | 4 / 4 | 3 / 3 | 51 / 411 | 2 / 2 |
| the selector's rule changed | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 6 / 6 | 0 / 0 |
| a bare walk's set, all of it | 0 / 0 | 0 / 0 | 40 / 400 | 0 / 0 | 41 / 401 | 1 / 1 |
| a bare walk's set, narrowed to one video | 0 / 0 | 0 / 0 | 1 / 1 | 0 / 0 | 2 / 2 | 1 / 1 |

## What each pass answers, and who reads the answer when

- The list opened and read to its end: what is held of every video and region. The list reads it,
  a video a turn of the player's thread, the folder in view first; the window answers between
  turns. One footage print, one plan a region, and four listings of matches a video.
- The list come back to: whether a file a video's answer was read from has moved. The list reads
  it, a video a turn. It asks each path input's selector once a video which file it now picks,
  every asking answered from the one walk of that look, and reads nothing else where nothing
  moved.
- The player opened again: the same question of what `stating.Kept` has in the document's
  results folder from the session before. Nothing is planned of a video whose files are as they
  were; the three plans counted are of the one video whose region file the act before wrote, a
  file changed too near the keeping to be taken.
- A bare walk's set: which videos and regions the walk is of. The runner's own process reads it
  once, before its first video; the player's thread waits on none of it.
- The document saved: what the saved document reaches, read by the header's line and by Results
  Kept…. It counted nothing here because the made-up document has no results folder, and the pass
  ends at once with none. With results it makes a plan a region of every video, a video a turn;
  that is read off `stating.Reaching` and not counted.

## What stands against the spec

- A document opened asks a selector's matches six times, where "once a change to its rule or
  its folder" says once; all six are answered from one walk of the folder. A rule changed walks
  nothing, the walk kept still standing, so a file come under the folder since is not seen
  until the window is come back to.
- A watched file changed walks the folder once, outside any walk kept.
- A cell chosen reads one footage print and lists matches three times: the video it opens.

## What the branch leaves open

Of `docs/spec/a-set-of-thousands.md`: a selector's matches listed once a change, where a
  document opened asks six times and a row chosen three, each answered from the one walk of its
  folder a pick keeps; the header's button for what nothing reaches withdrawn as a
  results file changes, where it is checked only at the press; the
  save's pass counted over a document with results; the acts timed over the footage, and what a walk of
  the set costs. What a review of
  the branch found and nothing yet answers: the videos listed, and a results folder's places
  indexed, are a unit each whatever the set's size; a clip landing in a folder already there
  moves no folder's time on a FAT or exFAT volume, so the list says it waits until the list is rebuilt;
  the choice of the video's selector moves `configured.said_under` though no video's answer
  follows it; the folder over them all has no row in the list's tree, and is come back to by
  a press below the last.

What a second review found and nothing yet answers. The list says a region is held where a
  results file holds its keys under its cut, whatever rows the run is of and whatever code it
  was made under, while `bare` serves a clip only from a run from its first row over all its
  rows that says the code as it now lies: a window played or a clip walk stopped short in a
  video, or a tool's file edited since, leaves the list saying held of what the next walk of
  the set walks again. What the walk says as it ends is of what it served and walked, and is
  the one to go by. A place says neither a video's rows nor a run's code, so the list cannot
  know either without a results file's records saying more than they do, a change of their
  form. `held.File.add` makes again from nothing a file whose first bytes do not read, a read
  that failed for a moment taken with one of another form. Results of a video the document
  matches none of now, or filed before a folder noted its videos in `held.VIDEOS`, are never
  offered by the header's Let Go, and go only with File, Let Go of Held Results, which is of
  every video.
