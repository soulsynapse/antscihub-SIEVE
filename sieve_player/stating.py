"""What a player says of a document's configured set, worked out a unit a `step` so the thread
that draws does a bounded amount a turn whatever the set's size. `Stating` is configured.Stated
of every video and region, those wanted first, kept and worked out again only of what moved;
`Reaching` is which runs of a results folder the document reaches, from nothing each time and
of nothing a Stating keeps. No Qt, and no thread: whoever holds one calls `step`.
"""
import os
from collections import deque

from . import configured


def stamp(path):
    """(size, mtime) of the file at `path`, None with none there or no path."""
    try:
        st = os.stat(path)
    except (OSError, TypeError):
        return None
    return st.st_size, st.st_mtime_ns


class Stating:
    """What is said of the configured set of `doc`, a document nothing else changes, against
    the held.Folder `folder`: `videos` once listed, `eaches` of a video once its files are read,
    `stated` of an Each once planned. `step` does the next unit and names the video it was of.

    What is kept is checked by `look_again` against the files it was read from, a video's own,
    those its path inputs pick, its results files and the files it is served, and worked out
    again where one moved, the videos not yet read first; `moved` works a video out again
    whatever its files say. No file kept tells of a cut file landing where none was: whoever
    saw one land says `moved`."""

    def __init__(self, doc, tools, folder=None):
        self.doc, self.tools, self.folder = doc, tools, folder
        self.videos = None      # in the selector's order; None until listed
        self.listed = 0         # how many times the videos were listed to another answer: what a view of them is made again by
        self.eaches, self.stated = {}, {}     # video -> its Eaches; Each -> its Stated
        self._of = {}           # a video or an Each -> the stamps of the files what is kept of it was read from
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
        return tuple(stamp(path) for path in configured.read_for(self.doc, self.tools, video))

    def _work(self, queue):
        video = queue[0]
        left = self._left[video]
        if left is None:
            self._forget(video)
            self._of[video] = self._read_for(video)
            self.eaches[video] = configured.eaches_of(self.doc, self.tools, video)
            left = self._left[video] = list(self.eaches[video])
        elif left:
            each = left.pop(0)
            said = self.stated[each] = configured.stated_each(self.doc, self.tools, each, self.folder)
            self._of[each] = tuple(stamp(path) for path in said.reads)
        if not left:
            del self._left[video]
        return video

    def _looked(self, video):
        if self._of.get(video) != self._read_for(video):
            self._left[video] = None
        else:
            again = [each for each in self.eaches[video] if each in self.stated and self._of.get(each) != tuple(stamp(path) for path in self.stated[each].reads)]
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
    `done` say how far it is. `failed` is why it could not be worked out, and `kept` is then
    never made: what is not known to be unreached is not said to be."""

    def __init__(self, doc, tools, folder, also=()):
        self.doc, self.tools, self.folder = doc, tools, folder
        self.reached, self.kept, self.failed = set(also), None, ""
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
            elif self._eaches:
                self.reached |= configured.reached_under(self.doc, self.tools, self._eaches.popleft(), self._filed)
            elif self._videos:
                self._eaches.extend(configured.eaches_of(self.doc, self.tools, self._videos.popleft()))
                self.done += 1
            else:
                self.kept = configured.reach(self._filed, self.reached)
        except Exception as e:      # a tool's rule is user code
            self.failed = f"{type(e).__name__}: {e}"
        return self.kept is None and not self.failed

    def stands(self):
        """Whether the results files are those this read, none added, gone or written since."""
        return {of: stamp(self.folder.at(of)) for of in self.folder.homes()} == self._stamps
