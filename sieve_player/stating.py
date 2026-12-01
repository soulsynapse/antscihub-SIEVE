"""What a player says of a document's configured set, worked out a unit a `step` so the thread
that draws does a bounded amount a turn whatever the set's size. `Stating` is configured.Stated
of every video and region, those wanted first, kept and worked out again only of what moved;
`Kept` is what one said, in a file for another session; `Reaching` is which runs of a results
folder the document reaches, from nothing each time and of nothing a Stating or a Kept has.
No Qt, and no thread: whoever holds one calls `step`.
"""
import json
import os
import time
from collections import deque

from . import configured


def stamp(path):
    """(size, mtime) of the file at `path`, None with none there or no path."""
    try:
        st = os.stat(path)
    except (OSError, TypeError):
        return None
    return st.st_size, st.st_mtime_ns


KEPT = "stated.jsonl"               # in a document's results folder: what a Stating said of each video, for another session
STILL_WRITTEN_NS = 2_000_000_000    # a file changed this near its reading may be written again under the same time
UNDERS_KEPT = 4                     # the digests whose lines a Kept made again keeps: an edit made and taken back finds its own


def settled(files, began):
    """Whether every (path, stamp) of `files` was last changed STILL_WRITTEN_NS or more before `began`, the time its reading began."""
    return all(s is None or s[1] <= began - STILL_WRITTEN_NS for _, s in files)


class Kept:
    """What a Stating said of each video, kept in the file at `path`: a JSON line a video, each
    with `under`, configured.said_under's digest, when it was kept by `now`, and the size and
    time of every file it was read from. `take` answers a line only as far as it is of `under`
    and those files are as they were and were not changed within STILL_WRITTEN_NS of the
    keeping; a later line of a video stands for an earlier, and the file is made again of the
    lines that stand, of the UNDERS_KEPT digests last written under, once most of it is lines
    that do not. A file dated after `now` is not taken until `now` has passed it. A file that
    does not read or write keeps nothing and raises nothing. Nothing here is read to decide
    what is let go."""

    def __init__(self, path, under, now=time.time_ns, fresh=False):
        self.path, self.under, self.now = path, under, now
        self._had = {} if fresh else None

    def _read(self):
        if self._had is None:
            self._had, lines, every = {}, 0, {}
            try:
                with open(self.path, encoding="utf-8") as f:
                    for line in f:
                        if not line.strip():
                            continue
                        lines += 1
                        try:
                            under, video, at, of, eaches = json.loads(line)
                        except (ValueError, TypeError):     # a line cut short by a process that ended in it
                            continue
                        if not isinstance(under, str) or not isinstance(video, str):
                            continue
                        of_under = every.pop(under, {})
                        of_under[video] = (at, of, eaches)
                        every[under] = of_under
                stand = {under: every[under] for under in [*every][-UNDERS_KEPT:]}
                if lines > 2 * sum(map(len, stand.values())) + 64:
                    part = self.path + ".part"
                    with open(part, "w", encoding="utf-8", newline="\n") as f:
                        f.writelines(json.dumps([under, video, *had]) + "\n" for under, of_under in stand.items() for video, had in of_under.items())
                    os.replace(part, self.path)
            except OSError:
                pass
            self._had = every.get(self.under, {})
        return self._had

    def take(self, video, of):
        """[(Each, its Stated or None, the files the Stated was read from as `of` is)] as kept
        of `video`, a Stated None where a file of its own moved; None with nothing kept of the
        video as `of`, its (path, stamp(path)) of each file configured.read_for names, has it."""
        try:
            return self._taken(video, of)
        except (ValueError, TypeError, IndexError, KeyError, AttributeError):     # a line that is not as `put` writes one keeps nothing
            return None

    def _taken(self, video, of):
        had = self._read().pop(video, None)
        if had is None:
            return None
        at, was, eaches = had
        stands = lambda files: settled(files, at)
        if was != _plain(of) or not stands(was):
            return None
        out = []
        for chosen, cannot, said, files in eaches:
            each = configured.Each(video, tuple(tuple(c) for c in chosen), cannot)
            hash(each)
            whole = said is not None and files == _plain([(p, stamp(p)) for p, _ in files]) and stands(files)
            out.append((each, configured.Stated(each, *said[:4], tuple(p for p, _ in files), tuple(said[4])) if whole else None,
                        tuple((p, None if s is None else tuple(s)) for p, s in files)))
        return out

    def put(self, video, of, eaches):
        """Keeps of `video`, read from `of`, its `eaches`: (Each, its Stated or None to keep none of it, the (path, stamp) of each file of the Stated's `reads`)."""
        said = [[e.chosen, e.cannot, None if s is None else [s.held, s.of, s.cannot, s.note, s.lacks], files] for e, s, files in eaches]
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "a", encoding="utf-8", newline="\n") as f:
                f.write("\n" + json.dumps([self.under, video, self.now(), of, said]) + "\n")      # on a line of its own though the last was cut short
        except (OSError, TypeError):
            pass


def _plain(value):
    return json.loads(json.dumps(value))


class Stating:
    """What is said of the configured set of `doc`, a document nothing else changes, against
    the held.Folder `folder`: `videos` once listed, `eaches` of a video once its files are read,
    `stated` of an Each once planned. `step` does the next unit and names the video it was of.

    What is kept is checked by `look_again` against the files it was read from, a video's own,
    those its path inputs pick, its results files and the files it is served, and worked out
    again where one moved, the videos not yet read first; `moved` works a video out again
    whatever its files say. What was read of a file changed within STILL_WRITTEN_NS of `now`
    as its reading began, and what a tool's rule raised in place of an answer, is worked out
    again at every look and is not put in `kept`. A cut file landing where none was moves a folder kept, where its
    tool says cut_folders; of another tool's, whoever saw one land says `moved`.

    With `kept`, a Kept, what it has of a video is taken in place of reading and planning it,
    as far as Kept.take answers, and what is worked out of a video is put there."""

    def __init__(self, doc, tools, folder=None, kept=None, now=time.time_ns):
        self.doc, self.tools, self.folder, self.kept, self.now = doc, tools, folder, kept, now
        self.videos = None      # in the selector's order; None until listed
        self.listed = 0         # how many times the videos were listed to another answer: what a view of them is made again by
        self.eaches, self.stated = {}, {}     # video -> its Eaches; Each -> its Stated
        self._of = {}           # a video or an Each -> (path, stamp) of each file what is kept of it was read from, None where a look is to work it out again
        self._left = {}         # video -> its Eaches still to state, None where its Eaches are not known: every video with work left
        self._now, self._first, self._look, self._rest = deque(), deque(), deque(), deque()
        self._list = True
        self._walked = {}       # configured.walked_once's: the selectors' folders as last walked, emptied at each look

    def want(self, videos):
        """`videos` are worked out before any other that nothing moved under."""
        self._first = deque(v for v in videos if v in self._left)

    def look_again(self):
        """The videos are listed again and every video's files looked at, a unit each."""
        self._list = True
        self._look = deque(self.eaches)
        self._walked = {}

    def moved(self, video):
        """What is said of `video` is worked out again from its files, before anything else."""
        if video in self._left or video in self.eaches:
            self._left[video] = None
            self._now.append(video)

    def left(self):
        """How many videos have something still to work out."""
        return len(self._left) if self.videos is not None else None

    def step(self):
        """Does one unit of what is left: the videos listed, one video's files read or looked
        at, or one Each planned. Returns the video it was of, True for the listing, None with
        nothing left."""
        with configured.walked_once(self.tools, self._walked):
            return self._step()

    def _step(self):
        if self._next(self._now) is not None:
            return self._work(self._now)
        if self._list:
            self._list = False
            self._listed()
            return True
        if self._next(self._first) is not None:
            return self._work(self._first)
        if self._next(self._rest) is not None:      # a video not yet read is before one read looked at again: a list opened again goes on reading
            return self._work(self._rest)
        while self._look:
            video = self._look.popleft()
            if video in self.eaches:
                self._looked(video)
                return video
        return None

    def _next(self, queue):
        """The first of `queue` with work left, those before it with none taken off; None with none."""
        while queue and queue[0] not in self._left:
            queue.popleft()
        return queue[0] if queue else None

    def _listed(self):
        try:
            found, cannot = configured.videos(self.doc, self.tools), ""
        except Exception as e:      # a tool's rule is user code
            found, cannot = [self.doc.video_path()], f"{self.doc.selector().id} matches raised {type(e).__name__}: {e}"
        if found == self.videos and not cannot:
            return
        had = set(self.videos or ())
        for gone in had - set(found):
            self._forget(gone)
            self._left.pop(gone, None)
        self.videos, self.listed = found, self.listed + 1
        for video in found:
            if cannot:
                self._forget(video)
                self.eaches[video], self._left[video] = [configured.Each(video, (), cannot)], [configured.Each(video, (), cannot)]
            elif video not in had:
                self._left[video] = None
            if cannot or video not in had:
                self._rest.append(video)

    def _forget(self, video):
        for each in self.eaches.pop(video, ()):
            self.stated.pop(each, None)
            self._of.pop(each, None)
        self._of.pop(video, None)

    def _read_for(self, video):
        return tuple((path, stamp(path)) for path in configured.read_for(self.doc, self.tools, video))

    def _stamped(self, each):
        return tuple((path, stamp(path)) for path in self.stated[each].reads)

    def _work(self, queue):
        video = queue[0]
        left = self._left[video]
        if left is None:
            self._forget(video)
            began = self.now()
            of = self._read_for(video)
            self._of[video] = of if settled(of, began) else None
            had = None if self.kept is None or self._of[video] is None else self.kept.take(video, of)
            if had is None:
                self.eaches[video] = configured.eaches_of(self.doc, self.tools, video)
            else:
                self.eaches[video] = [each for each, _, _ in had]
                for each, said, files in had:
                    if said is not None and configured.landing_shows(self.doc, self.tools, said.lacks):
                        self.stated[each], self._of[each] = said, files
            left = self._left[video] = [each for each in self.eaches[video] if each not in self.stated]
            taken = had is not None and not left
        else:
            taken = False
            if left:
                each, began, raised = left.pop(0), self.now(), []
                self.stated[each] = configured.stated_each(self.doc, self.tools, each, self.folder, raised)
                files = self._stamped(each)
                self._of[each] = files if not raised and settled(files, began) else None
        if not left:
            del self._left[video]
            if self.kept is not None and not taken and self._of.get(video) is not None:
                self.kept.put(video, self._of[video], [(each, self.stated[each] if self._of[each] is not None else None, self._of[each] or ()) for each in self.eaches[video]])
        return video

    def _looked(self, video):
        if self._of.get(video) != self._read_for(video):
            self._left[video] = None
        else:
            again = [each for each in self.eaches[video] if each in self.stated and self._of.get(each) != self._stamped(each)]
            for each in again:
                del self.stated[each]
            if again:
                self._left[video] = [*again, *(self._left.get(video) or ())]
        if video in self._left:
            self._now.append(video)


class Reaching:
    """Which runs the held.Folder `folder` holds the document `doc`, one nothing else changes,
    reaches under any of its configured set, with the keys `also` reached beside: `step` does a
    unit, a results file's places read, the videos listed, one video's Eaches read or one Each
    planned, and answers False once `kept`, configured.reach's list, is made. `videos` and
    `done` say how far it is. `failed` is why it could not be worked out, a rule that raised,
    no video matched or an Each that cannot be planned, and `kept` is then never made: what is
    not known to be unreached is not said to be. `away` is, once `kept` is made, the homes whose
    runs were walked of no video the document matches now, or of none the folder noted: a video
    on a drive that is away is not matched, and what is held of it is no document's to let go."""

    def __init__(self, doc, tools, folder, also=()):
        self.doc, self.tools, self.folder = doc, tools, folder
        self.reached, self.kept, self.failed, self.away = set(also), None, "", set()
        self.videos, self.done = None, 0
        self._homes, self._said, self._stamps, self._filed = None, [], {}, None
        self._videos, self._eaches = deque(), deque()
        self._walked = {}

    def step(self):
        if self.kept is not None or self.failed:
            return False
        with configured.walked_once(self.tools, self._walked):
            return self._step()

    def _step(self):
        try:
            if self._homes is None:
                self._homes = deque(self.folder.homes())
            elif self._homes:
                of = self._homes.popleft()
                self._stamps[of] = stamp(self.folder.at(of))
                self._said += self.folder.places([of])
            elif not self._said:
                self.kept = []
            elif self._filed is None:
                self._filed = configured.Filed(self.folder, said=self._said)
            elif self.videos is None:
                self.videos = configured.videos(self.doc, self.tools)
                self._videos = deque(self.videos)
                if not self.videos:
                    self.failed = "the document as saved matches no video"
            elif self._eaches:
                self.reached |= configured.reached_under(self.doc, self.tools, self._eaches.popleft(), self._filed)
            elif self._videos and not os.path.isfile(self._videos[0] or ""):
                self.failed = f"{self._videos[0]} is not a file"
            elif self._videos:
                eaches = configured.eaches_of(self.doc, self.tools, self._videos.popleft())
                self._eaches.extend(eaches)
                self.done += 1
                self.failed = next((f"{os.path.basename(e.video or '')}: {e.cannot}" for e in eaches if e.cannot), "")
            else:
                matched, of = {os.path.normcase(os.path.abspath(v)) for v in self.videos}, self.folder.videos()
                self.away = {home for home, *_ in self._said if not of.get(home, set()) & matched}
                self.kept = configured.reach(self._filed, self.reached)
        except Exception as e:      # a tool's rule is user code
            self.failed = f"{type(e).__name__}: {e}"
        return self.kept is None and not self.failed

    def read_stands(self):
        """Whether each results file this has read so far is as it was read, and, once `kept` is made, `stands`."""
        return all(stamp(self.folder.at(of)) == was for of, was in self._stamps.items()) and (self.kept is None or self.stands())

    def stands(self):
        """Whether the results files are those this read, none added, gone or written since."""
        return {of: stamp(self.folder.at(of)) for of in self.folder.homes()} == self._stamps
