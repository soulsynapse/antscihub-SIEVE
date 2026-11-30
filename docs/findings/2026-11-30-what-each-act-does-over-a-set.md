# What each act of the player does for every video of a configured set, counted

2026-11-30, on v5-walk-all-over-many-videos, by
`docs/findings/experiments/2026-11-30-what-each-act-does-over-a-set.py`. Made-up sets of 40 and
of 400 videos in two folders, each video cut by the two regions a file beside it names, both
selectors with `recurse` on and `serve clip` off; a player window no screen shows, no decoder
opened, the list's and the save's turns taken one after another to their end. The lines are the
same on two runs. Nothing here is a time: what Kendrick waits over his own footage is his to
measure, and `2026-11-30-the-configured-set-over-thousands-of-videos.md` has what a call costs.

## What was counted

Calls at 40 videos / at 400. A count that is the same at both does not grow with the set.

| act | footage print read | plan made | path inputs loaded | results file read | matches listed |
| --- | --- | --- | --- | --- | --- |
| the document opened | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 6 / 6 |
| the list opened and read to its end | 40 / 400 | 80 / 800 | 120 / 1200 | 80 / 800 | 161 / 1601 |
| a cell of the list chosen | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 3 / 3 |
| the list come back to, nothing moved | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 41 / 401 |
| one video's region file changed, and the list come back to | 0 / 0 | 3 / 3 | 4 / 4 | 3 / 3 | 46 / 406 |
| a line from a walk of the set, of one video left | 0 / 0 | 2 / 2 | 3 / 3 | 2 / 2 | 4 / 4 |
| the document saved, and its pass to its end | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| a watched file changed | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 1 |
| the selector's rule changed | 1 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 3 / 3 |
| a bare walk's set, all of it | 0 / 0 | 0 / 0 | 40 / 400 | 0 / 0 | 41 / 401 |
| a bare walk's set, narrowed to one video | 0 / 0 | 0 / 0 | 1 / 1 | 0 / 0 | 2 / 2 |

## What each pass answers, and who reads the answer when

- The list opened and read to its end: what is held of every video and region. The list reads it,
  a video a turn of the player's thread, the folder in view first; the window answers between
  turns. One footage print, one plan a region, and four listings of matches a video.
- The list come back to: whether a file a video's answer was read from has moved. The list reads
  it, a video a turn. It lists the matches of each path input once a video, to see which file it
  now picks, and reads nothing else where nothing moved.
- A bare walk's set: which videos and regions the walk is of. The runner's own process reads it
  once, before its first video; the player's thread waits on none of it.
- The document saved: what the saved document reaches, read by the header's line and by Results
  Kept…. It counted nothing here because the made-up document has no results folder, and the pass
  ends at once with none. With results it makes a plan a region of every video, a video a turn;
  that is read off `stating.Reaching` and not counted.

## What stands against the spec

- A document opened lists matches six times, three a selector, where "once a change to its rule
  or its folder" says one. The number does not grow, but each listing of the video selector is
  the whole recursive walk of its folder.
- A path input's selector is asked for its matches once a video, in the list's first reading and
  again at each coming back. Where that selector has `recurse` on, each asking walks its folder,
  so the coming back costs a walk of the tree a video, taken a turn each. Nothing of it is on a
  row chosen.
- A cell chosen reads one footage print and lists matches three times: the video it opens.
