# Todo.md

This is kendrick's running list of todos.

- 



- Figure out why track file is so big
- Tab menu filters, maximize, visual indicators, sorting..
- Make things that invalidate the cache loud so it doesn't surprise the user
- Add preferences window
- field inputs should be dropdowns, never manually entered
- A series tool whose result is set by a value inferred from the whole clip: walk the clip, fit
  two means to the signal, threshold by a rule (isodata, Otsu), and a `period` below cuts by
  that. Its kin, each a series tool on a gate with `period` cutting by it: runs padded, short
  ones dropped, those across a short gap joined, the longest kept, a bout criterion from every
  gap, two walks joined. What the back end is held to for it is in
  `docs/playground/JOURNAL.md`, "Standing words of his".

- Left out of `docs/spec/walk-tunes-bare-is-trusted.md`: where a tool's file is not the code the
  player runs, a press walks nothing of that node or below it; and the line a press ends with,
  rows walked, ran and taken, which a table of what is held of each video and region may stand
  in for (`docs/plan-toward-vision2.md`).
- A node on the canvas says its held results are of older code, as its card does
  (`pane.set_stale`).

- A saved document has an extension of its own in place of `.json`.

## Node displays

- Since nodes carry all their stuff, we can add visual toggles for stuff
  - Color coding?
  - in/out icons?
  - storage info?


## Maybe some day

- Auto arrange nodes by distance?