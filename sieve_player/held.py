"""A document's results, a folder beside it that opens it on the runs its walks made, good under
their keys alone. A run is a Run, a walk's results over rows inside a cut and the file of the folder
it is of. Folder is a File for each home, a video and a region of it, so a writer writes the file
of what it walked; a File is the stamp and then a record a run, which a writer adds to and takes
out of by name and never makes what it holds, so no process loses another's. Runs is the runs held and which of them
a range is served from, a node at a time, told the chain as a Chain, and a node's values in a cut
listed as a Listed; `marked` is the nodes whose held results were made under other code than lies on
disk, and `made_now` what a Chain is told so that a walk is served none of them. Imports nothing of
sieve_player but cut and replacing; the window says when a run is held and written, and what the
chain now is."""
import errno
import hashlib
import json
import os
import pickle
import struct
import threading
import time
from contextlib import contextmanager
from typing import NamedTuple

import numpy as np

from .cut import read, reading
from .replacing import replace_retried

try:
    import msvcrt
except ImportError:
    msvcrt = None
    import fcntl

DIR = ".results"
EXT = ".results"
UNFILED = "unfiled"     # the file of a run that says no home
VIDEOS = "videos.jsonl"  # in a document's folder, a line a home a run was added to: the home, the video walked, the rows its stream has
PRINTS = "footage-prints.jsonl"     # beside the files of runs, and none of them
LOCK_WAIT = 0.02        # seconds between tries at a file's lock
LOCK_DENIED = 50        # tries at a lock's file that may be refused before the refusal is raised: Windows refuses one while a file of its name is being removed
VERSION = 13
SAMPLE = 256    # the most rows per_row pickles
COPY = 1 << 20  # the most bytes of a kept record in memory as the file is made again
_LENGTH = struct.Struct("<Q")     # the bytes of what follows it, before a record's place and before its body


def path_for(document):
    """The folder the results of the document saved at `document` lie in; None for one never saved."""
    return f"{document}{DIR}" if document else None


def prints_for(document):
    """The file in the results folder of the document saved at `document` that decoder.Prints keeps its footage prints in."""
    return os.path.join(path_for(document), PRINTS)


def home(record):
    """Which file of a document's folder a run walked of the cut.Record `record` is of: a digest of
    the footage, the pixels the cut keeps of it and the file that serves them, and of no row, so
    every cut in time of one region is of one home and a region drawn or cut otherwise is of another.
    A rect is of one home whatever kind of integer says it."""
    rect = record.extent.rect
    said = (record.footage, rect and tuple(int(v) for v in rect), record.file and record.file[1])
    return hashlib.sha1(repr(said).encode()).hexdigest()[:16]


def home_of(entries, nodes):
    """The home a run of the chain `nodes` is filed in, by a plan's `entries`: that of the cuts
    the input of the first of them the plan has is of, None where it is of none."""
    read = next((entries.get(entries[nid].src, entries[nid]) for nid in nodes if nid in entries), None)
    return home(read.cuts[0]) if read is not None and read.cuts else None


STAMP = (VERSION,)      # what a file begins with: the form of its records, and nothing of the tools' code or the footage, which a run's keys name


def _stamped(said):
    """Whether `said`, what a file begins with, is a stamp of this form."""
    return said == STAMP


class Run(NamedTuple):
    """A walk's results over `rows` rows from `start`, node to result, the bytes they hold, and
    `cut`, (first row, row past the last) of the cut it was walked inside, None the whole footage,
    and `walked`, a (node, key, its `rows` rows) for each walked node the walk stacked, or None. `size`
    counts the walked rows too. `home` is the file of the folder it is of, as `home()` names it,
    None for the one of runs that say none. Equal to itself alone: its results are arrays, whose
    equality is not a truth value."""
    start: int
    rows: int
    results: dict
    size: int
    cut: tuple | None = None
    walked: tuple | None = None
    home: str | None = None

    def __eq__(self, other):
        return self is other

    def __ne__(self, other):
        return self is not other

    __hash__ = object.__hash__


_FLAT = "held:flat"


def _flat(v, rows):
    """`v` as a record holds it: an object array of `rows` arrays of one dtype and row shape as
    their concatenation and lengths, since pickle spends its time on the count of arrays and not
    their bytes; anything else as it is."""
    if not (isinstance(v, np.ndarray) and v.dtype == object and v.ndim == 1 and len(v) == rows and rows):
        return v
    kinds = {(a.dtype, a.shape[1:]) if isinstance(a, np.ndarray) and a.ndim and not a.dtype.hasobject else None for a in v}
    if len(kinds) != 1 or None in kinds:
        return v
    return (_FLAT, np.concatenate(list(v)), np.fromiter((len(a) for a in v), np.int64, rows))


def _rows(v):
    """What `_flat` made of a value, as the value was."""
    if not (isinstance(v, tuple) and len(v) == 3 and isinstance(v[0], str) and v[0] == _FLAT):
        return v
    _, flat, lengths = v
    ends = np.cumsum(lengths).tolist()
    out = np.empty(len(ends), object)
    for i, (a, b) in enumerate(zip([0, *ends[:-1]], ends)):
        out[i] = flat[a:b]
    return out


def place(run):
    """What two runs share where one is the other written by another process: its rows, its cut and each node's key."""
    return run.start, run.rows, run.cut, tuple(sorted((nid, str(r.get("key"))) for nid, r in run.results.items()))


def _frame(f, run):
    """A record of `run` at `f`'s position: its place with the time now and then its body, each
    behind its length, the body's written last so a record cut short says none. False for a run
    that does not pickle, which leaves no record."""
    start, rows, results, size, *more = run
    cut, walked, of = (*more, None, None, None)[:3]
    body = (start, rows, {nid: {k: _flat(v, rows) for k, v in r.items()} for nid, r in results.items()}, size, cut,
            None if walked is None else tuple((*w[:2], _flat(w[2], rows)) for w in walked), of)
    was = f.tell()
    head = pickle.dumps((place(run), time.time(), {nid: r.get("code") for nid, r in results.items()}), protocol=pickle.HIGHEST_PROTOCOL)
    f.write(_LENGTH.pack(len(head)))
    f.write(head)
    at = f.tell()
    f.write(_LENGTH.pack(0))
    try:
        pickle.dump(body, f, protocol=pickle.HIGHEST_PROTOCOL)
    except (OSError, MemoryError):      # the machine's refusal and not the value's: the run is tried again
        raise
    except Exception:       # a value pickle refuses, which raises whatever the value does
        f.seek(was)
        f.truncate()
        return False
    end = f.tell()
    f.seek(at)
    f.write(_LENGTH.pack(end - at - _LENGTH.size))
    f.seek(end)
    return True


def _scan(f):
    """([(place, where its record begins, where its body does, the body's length, when it was
    added, node to what its result says under "code")], where the last whole record ends) of the
    open file `f`, no body read; None for a file that begins with no stamp of this form."""
    try:
        if not _stamped(pickle.load(f)):
            return None
    except Exception:       # a truncated or foreign pickle, which raises whatever its bytes spell
        return None
    size, out, end = os.fstat(f.fileno()).st_size, [], f.tell()
    while True:
        f.seek(end)
        raw = f.read(_LENGTH.size)
        if len(raw) < _LENGTH.size:
            break
        n = _LENGTH.unpack(raw)[0]
        if end + n + 2 * _LENGTH.size > size:
            break
        try:
            where, when, codes = pickle.loads(f.read(n))
        except Exception:
            break
        m = _LENGTH.unpack(f.read(_LENGTH.size))[0]
        body = f.tell()
        if not m or body + m > size:
            break
        out.append((where, end, body, m, when, codes))
        end = body + m
    return out, end


def _run(body):
    start, rows, results, size, cut, walked, of = body
    return Run(start, rows, {nid: {k: _rows(v) for k, v in r.items()} for nid, r in results.items()}, size,
               cut, None if walked is None else tuple((*w[:2], _rows(w[2])) for w in walked), of)


@contextmanager
def _locked(path):
    """Holds the lock of the file at `path` for the body, by `_try_lock` on a file beside it:
    waited for while another holds it, however long, and never taken from one. OSError where the
    lock's file cannot be made."""
    lock, denied = f"{path}.lock", 0
    while True:
        try:
            fd = _try_lock(lock)
        except PermissionError:
            denied += 1
            if denied > LOCK_DENIED:
                raise
            fd = None
        if fd is not None:
            break
        time.sleep(LOCK_WAIT)
    try:
        yield
    finally:
        _unlock(lock, fd)


def _try_lock(lock):
    """The descriptor of the file at `lock`, made where there is none, with the system's lock on
    it, or None while another descriptor has that, this process's or another's. The system lets
    the lock go as its descriptor closes, so one a process died holding is held by no one. OSError
    where the file cannot be made or the system refuses to lock it."""
    fd = os.open(lock, os.O_CREAT | os.O_RDWR)
    try:
        if msvcrt is not None:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if os.fstat(fd).st_ino == os.stat(lock).st_ino:     # else its last holder removed the file locked here, and another may lock the one now at the path
            return fd
    except (BlockingIOError, PermissionError, FileNotFoundError):
        pass
    except BaseException:
        os.close(fd)
        raise
    os.close(fd)
    return None


def _unlock(lock, fd):
    """Lets go of what `_try_lock` returned as `fd`, and removes the file where no other waits on it."""
    def remove():
        try:
            os.remove(lock)
        except OSError:
            pass
    if msvcrt is None:
        remove()        # while held: removed after, it could be the file another has since locked
    os.close(fd)
    if msvcrt is not None:
        remove()        # Windows removes no file a descriptor is open on, so a waiter's is left to it


class File:
    """The runs of one home at `path`, a record a run behind the stamp. A writer adds runs to it
    and takes runs out of it by their place, under the file's lock, and never makes it what a
    process holds: a run is in it until one is added of its place or it is dropped. One thread at
    a time may call it."""

    def __init__(self, path):
        self.path = path
        self._seen = set()      # the place of each run this File handed out, added or dropped: what the path has beside them is news

    def _records(self, f):
        """`_scan`'s records of `f` with the last of each place alone, and where the last whole record ends; None as `_scan`."""
        got = _scan(f)
        return got and (list({where: (where, *rest) for where, *rest in got[0]}.values()), got[1], len(got[0]))

    def _read(self, wanted, seen=True):
        try:
            f = open(self.path, "rb")
        except OSError:
            return []
        with f:
            runs = []
            for where, _, body, n, *_ in (self._records(f) or ([],))[0]:
                if not wanted(where):
                    continue
                f.seek(body)
                try:
                    runs.append(_run(pickle.loads(f.read(n))))
                except Exception:       # a body that does not read is no run of the file
                    continue
                if seen:
                    self._seen.add(where)
            return runs

    def load(self):
        """Every run at the path, of two of one place the one added last; [] for a file that is
        absent or begins with no stamp of this form."""
        return self._read(lambda where: True)

    def news(self):
        """The runs at the path this File has neither handed out, added nor dropped."""
        return self._read(lambda where: where not in self._seen)

    def places(self):
        """(place, the bytes its record takes of the path, when it was added, node to what its
        result says under "code") of each run at the path, no run read."""
        try:
            with open(self.path, "rb") as f:
                return [(where, body + n - was, when, codes) for where, was, body, n, when, codes in (self._records(f) or ([],))[0]]
        except OSError:
            return []

    def of_places(self, places):
        """The runs at the path of `places`, which `news` hands out still."""
        return self._read(lambda where: where in places, seen=False)

    def add(self, runs):
        """Puts `runs` behind the records the path has, each standing in for a run there of its
        place; a file absent, empty or stamped of another form is made new, and one whose first bytes do not read is left as it is with an OSError. Returns the runs that did
        not pickle, which are left out. OSError when the file cannot be written and MemoryError
        when a run cannot be pickled for want of room, the runs before it added."""
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        refused = []
        with _locked(self.path):
            try:
                f = open(self.path, "r+b")
            except FileNotFoundError:
                f = open(self.path, "w+b")
            with f:
                got = self._records(f)
                if got is None:
                    f.seek(0)
                    try:
                        f.read(1) and pickle.load(f.seek(0) or f)
                    except Exception as e:      # no stamp of another form, which is made again: bytes that did not read, which may read yet
                        raise OSError(errno.EIO, f"its first bytes do not read ({type(e).__name__}), and it is left as it is", self.path) from e
                    f.seek(0)
                    f.truncate()
                    pickle.dump(STAMP, f, protocol=pickle.HIGHEST_PROTOCOL)
                    got = ([], f.tell(), 0)
                live, end, count = got
                f.seek(end)
                f.truncate()
                places = {where for where, *_ in live}
                for run in runs:
                    if _frame(f, run):
                        count += 1
                        places.add(place(run))
                    else:
                        refused.append(run)
                    self._seen.add(place(run))
            if count > 2 * len(places):     # more records stood in for than standing: the file is made again of those that stand
                self._remake(lambda where: True)
        return refused

    def drop(self, places):
        """Takes the runs of `places` out of the path, the file made again without them, whole or
        not at all; nothing where it holds none of them. OSError when it cannot be written."""
        self._seen |= set(places)
        if not os.path.exists(self.path):
            return
        with _locked(self.path):
            with open(self.path, "rb") as f:
                got = self._records(f)
            if got is None or any(where in places for where, *_ in got[0]):
                self._remake(lambda where: where not in places)

    def clear(self):
        """Leaves the path holding no run, where there is a file."""
        if os.path.exists(self.path):
            with _locked(self.path):
                self._remake(lambda where: False)
        self._seen = set()

    def _remake(self, keeps):
        """The path made again of the records whose place `keeps` answers for, their bytes copied;
        the caller holds the lock."""
        part = f"{self.path}.part"
        try:
            with open(part, "wb") as f, open(self.path, "rb") as old:
                pickle.dump(STAMP, f, protocol=pickle.HIGHEST_PROTOCOL)
                for where, was, body, n, *_ in (self._records(old) or ([],))[0]:
                    if keeps(where):
                        old.seek(was)
                        n += body - was
                        while n and (piece := old.read(min(n, COPY))):
                            n -= f.write(piece)
            replace_retried(part, self.path)      # both are closed by here: an open reader refuses the replace on Windows
        finally:
            if os.path.exists(part):
                os.remove(part)


class Folder:
    """The results of a document, the folder at `path`: a File for each home, named by it. Its
    calls take one another's turn, so a writer's thread and another may both call it. `video` is
    the video the runs it is handed were walked of and `rows` the rows its stream has, which
    `add` notes of each home it writes."""

    def __init__(self, path, video=None, rows=None):
        self.path, self.video, self.rows = path, video, rows
        self._noted = set()     # (home, video, rows) this has noted
        self._notes = (None, {}, {})    # the notes' file as last read: its stamp, home -> videos, video -> rows
        self._files = {}        # home -> its File
        self._turn = threading.RLock()

    def _file(self, of):
        if of not in self._files:
            self._files[of] = File(os.path.join(self.path, f"{of or UNFILED}{EXT}"))
        return self._files[of]

    def at(self, of):
        """The path of the file of the home `of`, there or not."""
        with self._turn:
            return self._file(of).path

    def homes(self):
        """The home of each file the folder has, None the one of runs that say none."""
        try:
            names = sorted(n for n in os.listdir(self.path) if n.endswith(EXT))
        except OSError:
            return []
        return [None if n[:-len(EXT)] == UNFILED else n[:-len(EXT)] for n in names]

    def _by_home(self, runs):
        by = {}
        for run in runs:
            by.setdefault(run.home, []).append(run)
        return by

    def load(self, homes=None):
        """Every run of the files of `homes`, every file's with none, as File.load reads them."""
        with self._turn:
            return [run for of in (self.homes() if homes is None else sorted(homes, key=str)) for run in self._file(of).load()]

    def news(self, homes=None):
        """The runs of the files of `homes`, every file's with none, that this Folder has neither
        handed out, added nor dropped: of a home not read before, all of them, and after that
        what another process added."""
        with self._turn:
            return [run for of in (self.homes() if homes is None else sorted(homes, key=str)) for run in self._file(of).news()]

    def add(self, runs):
        """Each of `runs` added to its home's file by File.add; the runs that did not pickle."""
        with self._turn:
            by = self._by_home(runs)
            self._note(by)
            return [run for of, mine in by.items() for run in self._file(of).add(mine)]

    def _note(self, homes):
        video = self.video and os.path.abspath(self.video)
        new = [(of, video, self.rows) for of in homes if video and (of, video, self.rows) not in self._noted]
        try:
            if new:
                os.makedirs(self.path, exist_ok=True)
                with open(os.path.join(self.path, VIDEOS), "a", encoding="utf-8", newline="\n") as f:
                    f.write("".join(json.dumps(line) + "\n" for line in new))
                self._noted.update(new)
        except OSError:      # a home with no video noted is one `videos` names none for
            pass

    def _noted_now(self):
        path = os.path.join(self.path, VIDEOS)
        with self._turn:
            try:
                st = os.stat(path)
                if self._notes[0] != (st.st_size, st.st_mtime_ns):
                    with open(path, encoding="utf-8") as f:
                        lines = f.read().split("\n")
                    of_home, rows_of = {}, {}
                    for line in lines:
                        try:
                            of, video, rows = json.loads(line)
                            of_home.setdefault(of, set()).add(os.path.normcase(video))
                            if isinstance(rows, int):
                                rows_of[os.path.normcase(video)] = rows
                        except (ValueError, TypeError):
                            continue
                    self._notes = ((st.st_size, st.st_mtime_ns), of_home, rows_of)
            except OSError:
                self._notes = (None, {}, {})
            return self._notes

    def videos(self):
        """home -> the videos, each os.path.normcase of its path, that a Folder handed one noted its
        runs walked of; a home of runs none was noted for is not in it."""
        return self._noted_now()[1]

    def rows_of(self, video):
        """The rows the stream of `video` has, as last noted by a Folder that added a run walked of it; None where none was."""
        return self._noted_now()[2].get(os.path.normcase(os.path.abspath(video)))

    def drop(self, runs):
        """Each of `runs` taken out of its home's file by its place, by File.drop."""
        self.drop_places([(run.home, place(run)) for run in runs])

    def drop_places(self, named):
        """Each (home, place) of `named` taken out of that home's file, by File.drop."""
        by = {}
        for of, where in named:
            by.setdefault(of, set()).add(where)
        with self._turn:
            for of, places in by.items():
                self._file(of).drop(places)

    def places(self, homes=None):
        """(home, place, bytes, when) of every run of the files of `homes`, every file's with
        none, as File.places says them."""
        with self._turn:
            return [(of, *said) for of in (self.homes() if homes is None else sorted(homes, key=str)) for said in self._file(of).places()]

    def of_places(self, of, places):
        """The runs of `places` in the file of the home `of`, by File.of_places."""
        with self._turn:
            return self._file(of).of_places(places)

    def clear(self):
        """Leaves every file of the folder holding no run, another process's runs gone with them."""
        with self._turn:
            for of in self.homes():
                self._file(of).clear()
            for file in self._files.values():
                file._seen = set()


class Chain(NamedTuple):
    """The series chain as the plan now has it: `keys`, node to key in the chain's order; `steps`,
    the nodes of it a walk steps; `reach`, node to (rows before, rows after) a row that its result
    there reads, None a side without bound, as a node it does not name. `made`, with one, is node
    to the {node: digest} a result of it is to say under "code" to serve, as `made_now` makes it:
    a node it does not name is served by a result of any code, as every node is with None.
    `home` is the home a run held under it is of, None for none said."""
    keys: dict
    steps: frozenset
    reach: dict = {}
    made: dict | None = None
    home: str | None = None


class Listed(NamedTuple):
    """A node's values in a cut: `record`, the cut.Record they are of, and `parts`, (first row,
    result) in row order, each its result over a stretch of the cut's rows as one run serves it, no
    row twice and a row no run serves in none."""
    record: object
    parts: list


def _read(walk, cut, reach, s, n):
    """What a node's rows over `n` rows from `s` read, at their first row and their last, of a walk
    over `walk`, (first row, row past the last), inside a cut of rows `cut`, by cut.read."""
    return (read(walk, reach, s)[0], read(cut, reach, s)[0], read(walk, reach, s + n - 1)[1], read(cut, reach, s + n - 1)[1])


def _reads(walk, cut, reach, lo, hi):
    """`_read`'s four edges a row at a time over rows `lo` to `hi`, -1 where a row read none."""
    rows = np.arange(lo, hi)

    def edges(span):
        if span is None:
            return np.full(len(rows), -1), np.full(len(rows), -1)
        below, on_from = reading(span, reach)
        return np.where(rows < below, span[0], -1), np.where(rows >= on_from, span[1], -1)
    (wf, we), (cf, ce) = edges(walk), edges(cut)
    return wf, cf, we, ce


def good(result, key):
    """Whether `result` is a series node's result under `key`; never for a `key` of None, a node
    the plan does not have."""
    return key is not None and isinstance(result, dict) and "signal" in result and result.get("key") == key


def said(code, want):
    """Whether `code`, what a result says under "code" or None, says each digest of `want`."""
    return want is None or all((code or {}).get(n) == d for n, d in want.items())


def made_now(now, runs, above):
    """What Chain.made and Runs.walked_rows take, for a walk that is to be given nothing made
    under other code than lies on disk: each node at or below one of `now` to the digests of the
    nodes of `now` at or above it. `now` and `above` as `marked` takes them; `runs` is node to the
    digest of the code this process runs of it. A node at or below one whose two digests differ
    is left out, and with it the whole where there is one such: a walk of it now would be of
    other code than lies on disk as what is held is. Returns (the dict, the nodes left out)."""
    over = {}

    def up(n):
        if n not in over:
            over[n] = {}
            got = {n: now[n]} if n in now else {}
            for u in above.get(n, ()):
                got.update(up(u))
            over[n] = got
        return over[n]
    for n in above:
        up(n)
    out = {n for n, got in over.items() if any(runs.get(u) != d for u, d in got.items())}
    return {n: got for n, got in over.items() if n not in out}, out


class Runs:
    """The runs held, oldest first, and which of them a range is served from. `limit` is the bytes
    they may take together, each node's result counted by `size_of(node, result)`. Iterates as its runs. A result
    handed out is cut from a run's and shares its arrays."""

    def __init__(self, limit, size_of):
        self.limit, self.size_of, self.all = limit, size_of, []
        self.came, self.replaced = [], []       # of the last hold: the run it held, and the runs that went for it as ones it stands in for and not for the limit
        self._made = (None, 0, set())
        self._by_node = (None, 0, {}, {})
        self._index = (None, None, None, 0)     # (`all` as indexed, each run's first row, its row past the last, their bytes together)

    def _indexed(self):
        """`_index` of the runs as they are: made again where `all` is another list or another length,
        so a caller that sets or takes `all` needs say nothing."""
        if self._index[0] is not self.all or len(self._index[1]) != len(self.all):
            rows = np.array([(run.start, run.start + run.rows) for run in self.all], np.int64).reshape(-1, 2)
            self._index = (self.all, rows[:, 0].copy(), rows[:, 1].copy(), sum(run.size for run in self.all))
        return self._index

    def made_under(self):
        """_made_under of the runs as they are, made again where `_indexed` would be."""
        if self._made[0] is not self.all or self._made[1] != len(self.all):
            self._made = (self.all, len(self.all), _made_under(self.all))
        return self._made[2]

    def _holding(self, nodes, over=None):
        """The runs with a result of any of `nodes`, oldest first; with `over`, (first row, row past
        the last), those that hold a row of it, and any other run that does. At the cost of the
        fewer of the runs with such a result and the runs holding such a row, never of every run."""
        if self._by_node[0] is not self.all or self._by_node[1] != len(self.all):
            by = {}
            for run in self.all:
                for nid in run.results:
                    by.setdefault(nid, []).append(run)
            self._by_node = (self.all, len(self.all), by, {run: i for i, run in enumerate(self.all)})
        _, _, by, age = self._by_node
        if over is not None and len(near := self._near(*over)) <= sum(len(by.get(nid, ())) for nid in nodes):
            return near
        return sorted({run for nid in nodes for run in by.get(nid, ())
                       if over is None or (run.start < over[1] and over[0] < run.start + run.rows)}, key=age.get)

    def _near(self, a, b):
        """The runs holding a row of `a` to `b`, oldest first, at the cost of those and not of every run."""
        runs, starts, ends, _ = self._indexed()
        return [runs[i] for i in np.flatnonzero((starts < b) & (a < ends)).tolist()]

    def of_cut(self, rows):
        """The runs of the cut in time of `rows` walked whole, oldest first, at _near's cost."""
        return [run for run in self._near(*rows) if run.cut == rows and (run.start, run.start + run.rows) == rows]

    def __iter__(self):
        return iter(self.all)

    def __len__(self):
        return len(self.all)

    def take(self, runs):
        """Holds `runs`, oldest first, and no other."""
        self.all = list(runs)

    def _earliest(self, over=None):
        """The runs, the one that began earliest first; with `over`, (first row, row past the last),
        those alone that hold a row of it."""
        runs = self.all if over is None else self._near(*over)
        return sorted(runs, key=lambda run: (run.start, -run.rows))

    @staticmethod
    def _has(results, chain):
        """The chain's nodes whose result in `results` is good under the key it now has: what
        every reader here and the limit take a run to be worth."""
        return [nid for nid, key in chain.keys.items() if good(results.get(nid), key)]

    @staticmethod
    def _whole(results, chain):
        return bool(chain.keys) and len(Runs._has(results, chain)) == len(chain.keys)

    @staticmethod
    def _serves(run, nid, s, n, walk, cut, chain):
        """Whether `run` serves `nid`'s rows over `n` rows from `s` to a walk over `walk` inside a cut
        of rows `cut`: it covers them under the key the node now has, and they read the same of its
        walk and cut as of those."""
        reach = chain.reach.get(nid, (None, None))
        return (run.start <= s and s + n <= run.start + run.rows and good(run.results.get(nid), chain.keys.get(nid))
                and (chain.made is None or said(run.results[nid].get("code"), chain.made.get(nid)))
                and _read((run.start, run.start + run.rows), run.cut, reach, s, n) == _read(walk, cut, reach, s, n))

    def _serving(self, s, n, chain, walk, cut, nodes):
        """Node of `nodes` to its result over `n` rows from `s`, cut from the run that began earliest
        and serves it, for each one served."""
        out = {}
        for run in sorted(self._holding(nodes, (s, s + n)), key=lambda run: (run.start, -run.rows)):
            for nid in nodes:
                if nid not in out and self._serves(run, nid, s, n, walk, cut, chain):
                    out[nid] = rows_of(run.results[nid], run.rows, s - run.start, n)
        return out

    def hold(self, start, rows, results, chain, cut=None, worth=None, walked=None, cut_by=None, serves_nothing=None):
        """Holds `results` as a run over `rows` rows from `start` inside a cut of rows `cut` when every
        chain node has `rows` rows in it under a key, unless a run held serves every node it has over
        its rows under the same key and its walk and cut, says the code they say, and holds the
        walked rows if it has them: a run of other code goes for the one that came.
        Returns the rows, (first, row past the last), of each run that went or came, none where the
        runs held did not change. `walked` is a (node, key, its rows, the bytes they hold) for
        each walked node, or None. A run it so serves goes unless it holds walked rows it does not, and while the runs
        together pass the limit the oldest goes that is not the one
        `worth`, a Chain and `chain` with none, has most of, a run it has nothing of before any other.
        What it has of a run is the run's rows for each node of `_has`, the longer run of two it has
        as much of and the one held last of two as long. The last run stays whatever it takes, and
        where the one that came is the one to go, the runs it served stay as they were.
        `cut_by` is node to key of each result a cutting node is cut by: a run good of one goes
        after every run that is not, and of those the one held last first, so with such runs
        alone past the limit the one that came is the one refused and the runs held do not
        change. A caller that walks again what went would else walk without end.
        `serves_nothing` answers of a run whether it can serve no node as the plan now is, its keys
        good or not, as a run walked inside a cut that is no cut now: `worth` has nothing of such
        a run and it is good of no `cut_by`, so it goes before any run that serves."""
        nodes = list(chain.keys)
        if not nodes or not all(isinstance(r := results.get(nid), dict) and "signal" in r and len(r["signal"]) == rows
                                and r.get("key") is not None for nid in nodes):
            return False

        def stands_in(over, run):
            within = Chain({nid: r.get("key") for nid, r in run.results.items()}, chain.steps, chain.reach)
            return all(self._serves(over, nid, run.start, run.rows, (run.start, run.start + run.rows), run.cut, within)
                       for nid in within.keys)
        kept = {nid: results[nid] for nid in nodes}
        new = Run(start, rows, kept, sum(self.size_of(nid, r) for nid, r in kept.items()) + sum(w[3] for w in walked or ()),
                  cut, None if walked is None else tuple(tuple(w[:3]) for w in walked), chain.home)
        near = self._near(start, start + rows)      # a run that serves the new one, or that it serves, holds a row of it
        def of_its_code(run):
            return all(isinstance(r := run.results.get(nid), dict) and r.get("code") == kept[nid].get("code") for nid in nodes)
        if any(stands_in(run, new) and of_its_code(run) and (new.walked is None or run.walked is not None) for run in near):
            return False
        gone = [run for run in near if stands_in(new, run) and not (run.walked is not None and new.walked is None)]
        before, served = self.all, len(gone)
        if gone:
            self.all = [run for run in self.all if not any(run is g for g in gone)]
        runs, starts, ends, size = self._indexed()
        runs.append(new)
        self._index = (runs, np.append(starts, start), np.append(ends, start + rows), size + new.size)
        if self._made[0] is runs and self._made[1] == len(runs) - 1:
            self._made = (runs, len(runs), self._made[2] | _made_under([new]))
        if self._by_node[0] is runs and self._by_node[1] == len(runs) - 1:
            for nid in new.results:
                self._by_node[2].setdefault(nid, []).append(new)
            self._by_node[3][new] = len(runs) - 1
            self._by_node = (runs, len(runs), *self._by_node[2:])
        came = [new]
        while len(self.all) > 1 and self._indexed()[3] > self.limit:
            dead = {run for run in self.all if serves_nothing and run is not new and serves_nothing(run)}
            has = {run: 0 if run in dead else len(self._has(run.results, worth or chain)) * run.rows for run in self.all}
            most = max(reversed(self.all), key=lambda run: (has[run], run.rows))
            spare = [run for run in self.all if run is not most]
            uncut = [run for run in spare if run in dead or not any(good(run.results.get(nid), key) for nid, key in (cut_by or {}).items())]
            out = ([run for run in uncut if not has[run]] or uncut)[0] if uncut else new if came else spare[-1]
            if out is new:      # refused: the runs it stood in for stay
                came.clear()
                del gone[:served]
                served = 0
                self.all = [run for run in before if run is not new and not any(run is g for g in gone)]
            else:
                gone.append(out)
                self.all = [run for run in self.all if run is not out]
        self.came, self.replaced = came, gone[:served]
        return [(run.start, run.start + run.rows) for run in (*gone, *came)]

    def over(self, s, n, chain, walk, cut=None):
        """The chain's results over `n` rows from `s` to a walk over `walk`, (first row, row past the
        last), inside a cut of rows `cut`: each node's cut from the run that began earliest and
        serves it; None where a node has none."""
        got = self._serving(s, n, chain, walk, cut, chain.keys)
        return got if chain.keys and len(got) == len(chain.keys) else None

    def part(self, s, n, chain, walk, cut=None):
        """The stepped nodes' results that `over` would serve, each node's its own: rows a walk over
        `walk` can step the rest from as it would its own; {} with none."""
        return self._serving(s, n, chain, walk, cut, [nid for nid in chain.keys if nid in chain.steps])

    def walked_rows(self, nid, key, reach, s, n, walk, cut=None, made=None):
        """The walked node `nid`'s rows under `key` over `n` rows from `s` to a walk over `walk`
        inside a cut of rows `cut`, as `serves` serves a series node's, a row at a time from the run
        that began earliest whose row read the same of its walk and cut, `reach` the node's:
        (a bool array of which of the `n` rows are served, an object array of them), as
        walk._Walk.handed takes them. `made`, with one, is the {node: digest} the run's results are
        to say between them under "code", the rows saying none of their own."""
        out, have = np.empty(n, object), np.zeros(n, bool)
        want = _reads(walk, cut, reach, s, s + n)
        for run in self._earliest((s, s + n)):
            rows = next((w[2] for w in run.walked or () if w[:2] == (nid, key)), None)
            if rows is None or not said({k: d for r in run.results.values() for k, d in (r.get("code") or {}).items()}, made):
                continue
            a, b = max(s, run.start), min(s + n, run.start + run.rows)
            if a >= b:
                continue
            got = _reads((run.start, run.start + run.rows), run.cut, reach, a, b)
            ok = ~have[a - s:b - s] & np.all([g == w[a - s:b - s] for g, w in zip(got, want)], axis=0)
            for i in np.flatnonzero(ok).tolist():
                out[a - s + i] = rows[a - run.start + i]
            have[a - s:b - s] |= ok
        return have, out

    def listed(self, nid, chain, record, count):
        """`nid`'s values in the cut `record`, a cut.Record, as a Listed: its rows, or the footage's
        `count` rows for a record of every row, each served to a walk of the cut from its
        first row to its last from the run that began earliest and serves it, whatever the value
        read of the cut, so a row may be served by a run of another cut."""
        cut = record.extent.rows
        walk = cut or (0, count)
        before, after = chain.reach.get(nid, (None, None))
        near = self._earliest(walk)     # a run holding no row of the cut serves none of it, and where it lies moves no part
        spans = [walk, *((run.start, run.start + run.rows) for run in near), *(run.cut for run in near if run.cut)]
        marks = {m for span in spans for m in span}
        marks |= {f + before for f, _ in spans} if before is not None else set()
        marks |= {e - after for _, e in spans} if after is not None else set()
        points = sorted(m for m in marks if walk[0] <= m <= walk[1])     # between two, what a row reads of every edge is one
        parts = []
        for a, b in zip(points, points[1:]):
            run = next((run for run in near if self._serves(run, nid, a, b - a, walk, cut, chain)), None)
            if run is not None and parts and parts[-1][2] is run and parts[-1][1] == a:
                parts[-1][1] = b
            elif run is not None:
                parts.append([a, b, run])
        return Listed(record, [(a, rows_of(run.results[nid], run.rows, a - run.start, b - a)) for a, b, run in parts])

    def spans(self, chain):
        """The rows held under the keys the chain now has, as (start, rows) stretches in order,
        none touching the next: the union of those runs. `over` serves a range inside one run,
        so one that lies in a stretch across two is not served."""
        spans = []      # says whether a row is served, never how many times
        for s, n in sorted((run.start, run.rows) for run in self._holding(chain.keys) if self._whole(run.results, chain)):
            if spans and s <= sum(spans[-1]):
                spans[-1] = (spans[-1][0], max(sum(spans[-1]), s + n) - spans[-1][0])
            else:
                spans.append((s, n))
        return spans

    def from_first_row(self, nid, key):
        """The run from row 0 that reaches furthest with `nid`'s result under `key`;
        None with none."""
        return max((run for run in self.all if run.start == 0 and good(run.results.get(nid), key)), key=lambda run: run.rows, default=None)

    def beside(self, nid, key, start, rows):
        """`nid`'s signal under `key` over the rows the runs have outside the `rows`
        from `start`: [(signal, its first row, gate or None)], the run that began earliest first
        as `over` serves, and no row twice."""
        out, reached = [], 0     # reached: the row past the last an earlier run drew, each beginning no later than the next
        for s, n, results, *_ in self._earliest():
            if not good(h := results.get(nid), key):
                continue
            gate, at = h.get("gate"), max(s, reached)
            for a, b in ((start, start + rows), (s + n, s + n)):
                if at < min(a, s + n):
                    out.append((h["signal"][at - s:min(a, s + n) - s], at,
                                None if gate is None else gate[at - s:min(a, s + n) - s]))
                at = max(at, b)
            reached = max(reached, s + n)
        return out


def _made_under(runs):
    """Each (node, key, the items of its "code") some series result of `runs` says, once."""
    return {(nid, r["key"], frozenset((r.get("code") or {}).items()))
            for _, _, results, *_ in runs for nid, r in results.items() if isinstance(r, dict) and "signal" in r and r.get("key") is not None}


def marked(runs, chain, now, above):
    """The nodes whose results held in `runs` under the keys of `chain` are to be said stale.
    `now` is node to the digest of its tool's code as it lies, of every node whose tool runs and
    has one; `above`, node to the nodes it reads. A run's result for a chain node says under
    "code" what it was made under, node to digest over the node and those above it: a node of
    `now`, at or above a chain node whose result is good under its key, is marked where that
    result says another digest of it or none, and with it every node below one marked. A result
    under a key the chain has left marks nothing."""
    out = set()
    for nid, key, code in runs.made_under() if isinstance(runs, Runs) else _made_under(runs):
        if key != chain.keys.get(nid):
            continue
        made = dict(code)
        todo, seen = [nid], set()
        while todo:
            n = todo.pop()
            if n in seen:
                continue
            seen.add(n)
            if n in now and made.get(n) != now[n]:
                out.add(n)
            todo += above.get(n, ())
    while more := {n for n, ups in above.items() if n not in out and any(u in out for u in ups)}:
        out |= more
    return out


def _a_row(v, rows):
    return isinstance(v, (np.ndarray, list)) and len(v) == rows


def rows_of(result, rows, at, n):
    """`result`, a series node's dict over `rows` rows, cut to `n` of them from `at`: every array
    or list of `rows` items is cut, and the rest, its key among them, stand."""
    return {f: v[at:at + n] if _a_row(v, rows) else v for f, v in result.items()}


UNITS = ("B", "KB", "MB", "GB", "TB")


def in_units(n):
    """(figure, unit): `n` bytes as the shortest figure, to one decimal past B, in the first of UNITS that holds it under 1024, or the last."""
    for unit in UNITS[:-1]:
        if n < 1024:
            break
        n /= 1024
    else:
        unit = UNITS[-1]
    return (f"{n:.0f}" if unit == "B" else f"{n:.1f}"), unit


def per_row(result):
    """About the bytes one row of `result`, a series node's dict, takes in the file, from its first
    SAMPLE rows as a record holds them; 0.0 for one with no signal or no rows."""
    n = len(result["signal"]) if isinstance(result, dict) and "signal" in result else 0
    if not n:
        return 0.0
    k = min(n, SAMPLE)
    return len(pickle.dumps({f: _flat(v[:k], k) for f, v in result.items() if _a_row(v, n)}, protocol=pickle.HIGHEST_PROTOCOL)) / k
