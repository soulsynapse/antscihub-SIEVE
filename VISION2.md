# VISION2.md

The second entry of the vision log `VISION.md` begins: what a study over a folder of videos is to
feel like. The story is mine, as I told it on 2026-11-29. The cases under it were added by the
session I told it to, for me to cut, and are what work on it is judged against.

## A folder of videos, written 11/29/26

I have a video folder with some ten videos in it. Each one has a different crop, and they do not
even have the same number of replicates per video. So before a full run can work on any of them,
region has to be given a file I configured for that video before the run starts.

The pipeline itself has video fed by the file tool, which is pointed at a folder where several
videos match. Of those, the videos that also have a configured region file are the ones that *can*
run. Of those regions, some of the videos have their crops cut into separate files and some do not
yet: the region tool says what it passes down is meant to be cut, a run means making those cuts,
and a check lets the files be made where they do not exist. The full run picks that up and queues
it as a job, since everything about what to do is present, and everything downstream follows the
same rules. No analysis is done on a region as it is uncut.

The cut region goes to coarse grain, change energy, reduce, smooth, and then a different tool
takes smooth and picks the break point for whether something is flying or not, from the change
energy smoothed from the coarse grain. That part can only run once the full smooth is run on the
clip, which is how periods ends up populated. Then on those periods, something runs.

All of that works. When I open the file again I can flip between the videos, and within a video
between the regions, and review the work done, possibly flagging things by hand as part of a
scoring and validation step that is built way down the line.

When I open the file I can see that for a given video some part of the pipeline cannot run, the
region file not being set for one. Each region file is different for each video. In a different
pipeline the region file is given by a file selector that picks a generic one instead, so that the
wildcard picked it up.

I might want to just do the region crops. So I build the first bit of the pipeline and go through
each file making sure it is configured for crops. I run it overnight, and then start tuning on the
crops across files to get a pipeline that works for all of them. When I run the thing that runs
across the videos, it does not crop again, because nothing about the crops changed. For one video I
notice the region was wrong because of a mouse slip, so I adjust the region. That one is cropped
again, and the new crop is not mistaken for the old one.

What holds throughout:

- Some things can be put to me.
- Most behaviour is no shock: a save does not make work I expect to return to disappear.
- I do not second guess the back end for anything.
- Files do not balloon for things that are never returned to.
- There is a command line way to run things.
- Things stay fast.
- Running all regions, and all video files in a folder or those matching some rule, is coming.
- Someone adds tools or configures things without worrying that their work gets deleted, or that
  moving a setting loses all of it by accident.
- Someone works on tools with confidence that the back end and the store are a handled, solved
  component.

Settled the same day, of what the story left open:

- The break point is picked per region, from that region's own signal.
- Whether a region is cut out, and how, standard, lossless or not at all, is the region's setting
  and mine to pick, the dear ones included. A result is of what the setting says, and a run makes
  the file where the setting asks for one and there is none.
- What it is held against is the same work done by hand: ten documents configured one at a
  time, their regions configured one at a time, the periods made automatically but still of
  each alone. The folder is that, one step further up than `VISION.md` took it, and what
  happens inside a period is the step one layer down.
- A study's held results lie beside its document.
- Results no setting of the saved document reaches are kept under a size I set.

## Cases the work is judged against

Added by a session, for me to cut. Each is a thing done to the folder above and what is then seen.

1. The overnight run is killed at the sixth video. Run again, it walks nothing the first five
   hold and takes up the sixth where a result of it was last left whole.
2. The player is open on the document, reviewing video two, while the run walks video seven. Each
   keeps what the other wrote, neither waits on the other, and video seven's results show in the
   player without a reopen.
3. A band is moved, a walk made, the band moved back, the document saved and reopened. What was
   held before the move is served.
4. The pipeline is tuned for a week of edits. What the folder holds of results no setting now
   reaches is said as a size, and stays under a figure I set.
5. A tool's file is edited. Every result made by the older file says so wherever it is shown, and
   no run takes one for its own.
6. A region is added to one video's region file. A run walks that region and no other.
7. A video shows no flight at all. The break point tool says it found no break; it does not cut
   periods from noise.
8. The folder is copied to a colleague's machine, or a video renamed. What was held of each video
   is served there, or what is not says why.
9. The same run is started twice at once by mistake. Nothing held is broken, and nothing is
   walked twice that the other had finished.
10. A setting near the top of the pipeline is moved by accident, and a walk begun under it. Nothing
    the document as last saved reaches is let go for it; where a save would leave more unreached
    than the size I set, the save says so and I choose.
11. A tool is added to the folder and wired in below what is held. No result above it is walked
    again, and none held is let go.
12. A tool whose declaration is wrong, a reach shorter than it reads, a setting its result depends
    on left out, is told so by a check run on the tool alone, before a study holds a result of it.

## The plan toward it

A session's, for me to cut. Each line is a branch and what holds when it lands; the order is the
order they depend in. Validation is not among them: it is coming, across several branches, later.

1. `v5-walk-tunes-bare-is-trusted`, as it closes. A save writes every run held; a bare walk of a
   document takes its runs into the checkpoint beside those there and leaves the file alone where
   it held none; a result made under one count of the footage's rows is not served under another.
   The checkpoint is still one file written whole, so a player open on a document while a bare
   walk of it runs elsewhere keeps only its own runs at its next write, and that is said.
2. Results named by what they hold. A held result is a file beside the document, named by its
   key, landed whole and never written over, as a cut file is; what is held in memory is a cache
   over them. Cases 1, 2, 3 and 9 hold of one video. The miniature holds it first.
3. What is kept. What the document as last saved reaches is kept, every region of it; the rest is
   kept under a size I set and shown as one, and a save that would pass it says so. Cases 4, 5
   and 10.
4. A check of a tool alone: a declaration that is wrong is told before a study holds a result of
   the tool. Cases 11 and 12.
5. One runner. A command walks a document up to a node, skipping what is held and making the cut
   files a region asks for; bare is that command and Walk clip is it in the player's process.
6. A video is the cut above a region. The file tool's matches are cuts as regions and periods
   are, a run walks each, and the player says of each what is held, what can run and what cannot
   and why. Case 6 and 8, and the story whole, held against ten documents walked one at a time.
