# A review of the set-of-thousands spec: what it had wrong and what the first finding missed

2026-11-30, on v5-walk-all-over-many-videos at `8fba062a`. A second agent, told to break
`docs/spec/a-set-of-thousands.md` and
`docs/findings/2026-11-30-the-configured-set-over-thousands-of-videos.md`, read the tree and ran
`plan()` on `D:\BeeAnnex\B-annex.sieve` and `tools/file.matches` on a made-up folder, headless.
Its lines are its own reading. The session that wrote the spec saw for itself only the three
marked *seen*; the rest is to be checked where it is built on.

## What changes the spec

1. A recursive `*.mp4` selector matches the clips a walk writes. Clips lie under
   `<video's folder>/sieve-cuts/` (`tools/_cutfile.py:34`, *seen*) and `tools/file.py`'s glob
   leaves nothing out; the reviewer's run of `matches` over a video and a clip beside it gave
   both. After one walk with `serve clip` on, the set is every video and every clip of it.
2. `B-annex.sieve` as on disk that afternoon walks nothing: video, region, inrange, detect, all
   frame tools, and `plan()` gave no chain, so every row says "cannot" and a bare walk refuses
   every video. Its region has `serve clip` off. A walk of it measures refusals.
3. `PlayerWindow.kept` adds what the open video's live plan reaches
   (`sieve_player/window.py:754`, *seen*), since a stream that ended short is known only to its
   decoder. A pass over the saved document alone calls that video's results unreached. And the
   box now asks at the moment live and saved agree; a button that stands is pressed later, over
   whatever has moved since.
4. What a video's keys and its results file's name are of is more than the document, its file,
   its region file and its results file: a cut file landed or deleted (`configured.planned`
   reads `cut_file_said`, and `held.home` is of the clip's print), the store's folder, which
   file a selector picks (a folder's listing, with `newest` or a `{video}` rule), the selector's
   matches (a bare walk globs afresh), a results file that comes to be, and the document's own
   path. Stated before a clip is cut and not again after, a walked video reads "none held" and
   its results unreached.
5. The bare runner says `walking` before a video and nothing after it; the refill at the next
   line is what shows the one before as held. "The videos a line names" is the wrong video.
6. A row chosen globs the whole set three times by `show_each` and `_pick_video`
   (`window.py:857`, `:1412`, `:1522-1523`), with an `isfile` and a card row a match; so do a
   document opened, every canvas change, a store chosen and a selector's param changed. A seam
   that counts only what states a video passes with all of it standing.
7. A thread does not free the window: the plans are Python and share the GIL;
   `Folder.places` holds the results' lock across every file while the player's thread wants it
   (`held.py:432-435`); a deep copy of the live document races `show_each`, which edits it in
   place.

## Passes the first finding missed

- Results Kept… calls `kept()` on the player's thread (`window.py:786-792`).
- `_set_list` is set to `None` only where the window is made (`window.py:523`, *seen*), so the
  list closed is still filled at every line of a walk; with lines faster than a fill,
  `while canReadLine` does not return while the walk lasts.
- Plans are an Each, a video and region, and not a video; `planned` can call `plan()` twice;
  path inputs load once a video and again (1 + lengths) an Each.
- A save over results with no runs plans the whole set for an answer that is empty whatever is
  planned.
- Rows and "why" are matched by a file's name without its folder (`window.py:971`, `:1039`):
  under a recursive selector two videos of one name share a note.
- The watch's reload calls `_pick_paths` (`window.py:578`) and not `_note_selectors`; the
  glob's 0.4 s is not once.
- The minute Kendrick waited is mostly footage prints read cold, 100 s of about 122, and not
  the count of plans.

## Not verified by the reviewer either

- A `{video}` region rule in one big folder is a glob a video a plan, quadratic in the set.
- A bare walk begun again after dying opens a decoder and unpickles every run of each held
  video before saying it is held.
- `decoder._times` is never emptied; over a walk of thousands it may grow.
- The list says "nothing to walk" by key alone where bare walks again what other code made.

## Read and found sound

`Filed.clips` is of every results file; `planned` is called 1 + lengths an Each; the print
cache is the process's; a home is of footage, rect and clip print and not of the length, so a
video's own homes can narrow its lengths; the region card's unused sweep is a footage's and not
the set's; D: had room for the clips.
