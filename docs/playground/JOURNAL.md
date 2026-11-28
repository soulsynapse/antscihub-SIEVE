# Playground: a back end he does not think about

What the playground asked of the player's back end, what it is held to and what checks it. It was
written on the branch `v5-playground-one-store`, whose name is the question it was cut to ask,
answered no. Where the tree shows a line here wrong, the line goes.

## What Kendrick asked for

He develops tools and runs experiments to publish, and wants to stop thinking about the back end:
the decode cache, the memo, the series, the checkpoint, what periods and other tools keep. A
collaborator's weak computer runs it and a strong one too; above all no worry as tools are added.

1. Windows are reliable and fast.
2. A saved file opens where the user left off, as the user expects.
3. Walk bare and walk clip keep working as tools are added.
4. What is likely to be revisited does not cost the user much.

Whether holding every result in one store would get him that was the branch's first question. It
would not: `docs/findings/2026-11-27-one-store-was-simulated-and-taken-out.md`. No store is built
here and none is argued for.

The goal, restated with him on 2026-11-27 so that each part can fail a check:

- G1. Adding a tool of a kind the player has, frame, series, stepped, cutting, cut by a result,
  serving a file, edits no file of `sieve_player/` and needs no rule of keys, held runs,
  checkpoints or what is computed again but those `sieve_player/registry/README.md` says a tool
  declares.
- G2. Ordinary work, a scrub, the window moved, a param edited, a wire made or broken, a clip
  walk or a bare one, a save, a reopen, the document handed to a colleague, never shows a result
  that is wrong, missing or of older code without saying so; where the player cannot show a
  thing yet it says that, and what will make it appear.
- G3. What an ordinary act costs does not grow with what was done before it, the cuts, runs and
  nodes there are; and nothing likely to be looked at again is computed again without need.

"Never thinks about the back end" whole is more than was built: G1 to G3 are asked for the kinds
of tool the tree has now.

## The oracles

Each oracle is of G1, G2 or G3. O2, O3 and O6 were of a store's entries and went with it.

- O1, of G2. What is held or shown under a key equals what a fresh player computes of the same
  document, after any edit. `sim/adversary.py A` asks it of a cutting tool whose `run` changes
  the frame, which failed it until such a tool was keyed; the miniature asks it of its own
  document under every cutter, `gainpad` among them.
- O4, of G1. A tool of a kind the player has is added with no edit of `sieve_player/`. Asked by
  the cutters of `sim/cutters/`; no check asks it of the other kinds.
- O5, of G3. Memory held stays under the budget given; a budget too small for one row's work is
  said. Nothing checks it.
- O7, from the 850 periods: what one more cut, run or node costs a turn of either thread does
  not grow with how many there are. The miniature asks it of a clip walk's steps a cut, and of a
  window moved, whose steps with 800 cuts held are not to pass 1.5 times those with 200. A window
  moved took 193630, 338240 and 980519 steps with 200, 800 and 3200 held while it asked
  `_show_held` of every cut and run, and took 131920, 145120 and 261610 after that. What then
  grew, `_restate` on each window result asking every cut its file and its rows in time, does
  not: `sim/audit.py`'s cell of a window moved with cuts held says what it takes now. O7 is two
  acts by one size; the audit is every act by every size, and a cost is judged there.

- O8, his: a bare walk and a clip walk leave the same held; bare is only the faster for having
  no window beside it.
- O9, his: nothing computed only for the window reaches a tool, a walk of the clip or the held
  file.
- O10, his: the window shows what is asked of it, every series node's line over its rows, whether
  or not a clip walk was made. The miniature asks it over a window inside a period, one over two
  whole periods and one cutting periods at both edges; before a clip walk the lines at a period
  cut off by the window's edge are to be best effort, and after one none is. By his ruling a
  cutting tool cut by a wire whose cuts of a part of the result are not its cuts of the whole
  shows no line below it before a clip walk and its node says it waits: the tool that says
  `CUT_BY_A_PART` is cut by what the window walked, `period` among them, and one that says
  nothing waits (`sieve_player/registry/README.md`).
- O11, his: a full run made and the document saved, the document and its checkpoint copied
  elsewhere and opened: every run the first player held is served without walking.
- O14, his ruling: a held run made under a tool's older code is served after the tool's code
  changes, and its node is marked as of other code.
- O12 and O13 were of a frame node's small rows in the checkpoint, which he ruled out of it.

## What checks the work

- `sim/miniature.py`, the player itself over a clip made for it, the worker's turns taken on one
  thread, says which of O1, O7 to O11 and O14 hold and what a cutter that raises leaves, under the
  cutter `MINIATURE_CUTTER` names, the tools of `sim/cutters/` among them.
  It writes nothing outside a temp folder. It does not see real threads, decode or disk.
- What caught real defects: an adversary told to prove a break in a scratch copy; an unanchored
  reader tracing one path; a profile of the real document
  (`docs/findings/experiments/2026-11-21-the-gui-thread-while-the-clip-lane-walks-periods.py`).
- What did not: a ledger of my own beliefs rechecked on a file's change. A belief that bites is
  one never written down.
- `contract.md` is the design as assertions. Most of it is not built; a line of it is no
  evidence about the tree.

## The audit of what each act costs

Asked for by him on 2026-11-27, the defects of cost having been found one at a time by whoever
picked a case: every act against every size that can grow, measured, and set against what the
act is to cost. It is G3 made a table. It is `sim/audit.py`, and a run of it is filed as
`docs/findings/2026-11-27-what-each-act-costs-against-each-size.md`: what it found, and the work
that follows of it, is there. A change meant to take a cost away is judged by
the cells of its column going to what they are to be, and by no other cell passing it.

The method is empirical growth, as Goldsmith, Aiken and Wilkerson's "Measuring Empirical
Computational Complexity" has it: one size is varied over three or four values spaced by
doubling with the others fixed, the steps of each function are counted, and the slope of log
steps on log size is the exponent, 0 flat, 1 linear, 2 quadratic. A cell is a finding where the
exponent measured passes the one expected by more than a quarter and the steps at the largest
size are more than noise; the finding lists the functions by how much of the growth is theirs.

How it is built, each a thing found while planning it:
- It execs the miniature's text up to `failed = False` as `sim/adversary.py` does, and sets the
  miniature's globals in that namespace before a player is opened: `PERIOD` and `KEPT` for the
  rows of a cut, `BELOW` lengthened by `smooth` nodes each reading the last for the chain,
  `opened(name, cuts)` for the cuts. `held.File.write` is put back to `WRITE` so a save writes.
- Two counts an act: the steps of the act alone, which is the window's thread at once, and the
  steps of `settled(win)` after it, the worker's turns and the slots they land in.
- The sizes: cuts 50, 100, 200, 400; rows a cut 4, 8, 16 (`KEPT`, `PERIOD` twice it); the
  window's length 1, 2, 4 times three cuts, so the longest lengthened ends inside the shortest
  clip, which the script asserts; nodes added to the chain 0, 2, 6. The base
  is 100 cuts, 4 rows, 1, 0. It is run under `MINIATURE_CUTTER` unset and `nested`, depth being
  two points and no slope.
- The acts, in this order on one player a size: a window moved with none held; a clip walk; a
  scrub; a window moved and a window lengthened with every cut held; the marks of other code
  (`_show_stale`); a save; a reopen (`player(folder)`, the new player settled); a param edited
  below the cuts (`smooth`'s `reach`); the gate's band edited to cut the same rows; let go.
- What each is to cost, the table the measures are set against, his to correct: a scrub by the
  chain alone; a window moved or lengthened by the window, the rows of a cut and the chain; a
  clip walk, a save and a reopen by cuts, rows and chain, once each; an edit at once by what the
  window shows, and until settled by all that it made stale and the window walked again; the
  marks by the chain alone, and let go at once by the chain. `EXPECTED` in the script is the
  table.
- Not measured by it: anything that is flat and dear, which a wall-time profile of the same acts
  on his GoPro document is for. A limit on the held runs is `sim/budget.py`'s, which asks whether
  a clip walk under one comes to rest and keeps no result other than a walk's under none.

## His rulings

- On a tool's code in the key: "Mark stale." A result made under older code is found by its key
  and marked; the code is not in the key. A trace on this branch (commit 16e54fe7, not reread
  since) found that such a result is drawn, feeds walks, cuts a `period` and is written to a csv
  whose card reads "on disk: this graph's", the `!` on its card the one mark.
- On the checkpoint: "if the user did a full run and hit save, it opens on that too." It holds the
  held runs, and not a frame node's small rows or the document's form.
- The footage print is v5's, size and the first and last `decoder.SLICE` bytes: sampling between
  them guarded a rare case and moved every key against v5.
- Findings of this branch: `docs/findings/2026-11-21-the-player-died-walking-856-periods.md`,
  `docs/findings/2026-11-21-bare-walk-crashes-on-the-full-file.md`,
  `docs/findings/window-against-full.md`.

## Known open, mine

- Five tools declare a reach without bound and no measurement stands behind it.
- A cut file served to a bare walk, and every key, are named by the footage print: footage
  changed only between its first and last `decoder.SLICE` bytes, at the same size, is taken for
  the one before.
- A gate's band edited moves the cuts below it, and the runs held of the cuts that were stay
  held under keys still good, as a run under a key left behind stays: a band moved back is
  served by them until a save, which leaves them out of the checkpoint (`window._runs_to_write`).
  They serve nothing meanwhile and go before any run that serves once the runs pass their limit
  (`held.Runs.hold`'s `serves_nothing`;
  `docs/findings/2026-11-27-the-nested-gopro-document-edited-against-walked-fresh.md`).
  Whether they are let go at once instead is his.
- A window's walk given held rows of its stepped nodes draws a node that reads without bound
  best effort, where the rows given may be a clip walk's and the line the clip's.
- The registry's types are unchecked for a set of periods as a value, a gate of two inputs, a
  matrix of time by scale.
- No check asks: O5, the budget on a weak machine; a tool of unbounded reach below a cut; a
  checkpoint deleted or footage replaced before a reopen; periods of a file that overlap.

## His to decide, none blocking

- Whether a csv written from a window's card says it is the window's.
- The encoder's version is in no cut file's key.
- A test in `tests/test_graph.py` asserting wall time failed once and is not marked `simulation`.
- Whether a cutting tool declares a reach over the result that cuts it. Without one the player
  cannot tell which cutter reads past a window's rows, and to say best effort it must say it of
  every provisional cut, `period`'s too.
- Whether a gate's held run is the document's and never let go for a budget. It is read by
  `plan`'s `cut_result`, so letting it go changes results and not speed alone, where every other
  holder is a cache. The referent is an analysis written into the document (Nuke's CurveTool and
  Tracker write knobs); a provisional cut is its preview.
- Whether a cutter of two gates is wanted: `registry.cut_by` answers a tool's first CUT_BY input
  and no other.
- A param edited at once under a `period` below a `period` costs more the more cuts are held, each
  plan asking `cut_result` of every outer cut; the miniature's O7 fails of it under `nested`.
  Fewer asks would close it only by a held answer kept across syncs and let go wherever a run or
  the window's walk moves.
- Whether a reopen's one pass over every cut held, and the decoder's packet times read on the
  first walk, are defects.

## Standing words of his

- A failed check is a defect to find. The processor is a hypothesis, tested against the event
  logs, and never the assumed cause.
- He reopens the player mid-change: a change that orphans held results is said before it lands.
- A run is queued through the orchestrator, whose window he opens on this project.
- No long walks or timing runs for their own sake on his machine, and no stress testing.
- SIEVE is to have series tools whose result is set by a value inferred from the whole clip, a
  `period` below cut by it (`docs/spec/todo.md`), and a fix here leaves room for them. What that holds a
  fix to: a cutting node's cuts are of the results it was handed and nothing else, and stand
  while those results do, an edit below moving none (`plan`'s `cuts_made`); a node cut by held
  results alone is cut by all of them or waits, never by a part (`plan._waits`); a sync put off
  or left out is one whose answer could not have moved. His ruling on the
  node the window walked a result of: it is cut by what the window walked alone until every cut
  it reads has a held result, and then by those, never a held one beside the provisional
  (`plan._all_held_or_seen`). A cutting node whose gate, or a node above the gate, reads
  without bound a side is cut by no result of the window's and waits for the walk, the window's
  value of such a tool being another than the clip's (`plan`, where it asks `reach_of_node` of
  the gate). The window's own line of such a node, outside any cut in time, is drawn best
  effort where its rows stop short of the clip's edge on that side and are no clip walk's
  (`window._cut_short`), as `walk.window_legs` says it of one inside a cut. Under another cut a series node runs inside one outer cut at
  a time and never over all of them together.
