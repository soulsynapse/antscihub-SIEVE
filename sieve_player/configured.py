"""A document's configured set: every video its selector matches and, of each, every value a tool
of it says it is configured for. `planned` is the document's plan under one of the set, made with
no decoder and no walk, a cutting node's gate answered from the results on disk; `reach` says of
every run a results folder holds whether the document reaches it, and `over` which go for a size.
"""
import copy
import itertools
import os
from typing import NamedTuple

from . import held, registry
from .decoder import footage_print, footage_print_by_stamp
from .document import video_output
from .graph import cut_file_said
from .plan import base_key, plan


class Each(NamedTuple):
    """One of a configured set: the video's path, None for a document of none, and
    ((node, param, value), ...) for each param a tool is configured for several values of."""
    video: str | None
    chosen: tuple = ()


class Kept(NamedTuple):
    """A run as a results folder holds it, by held.Folder.places, and whether the document reaches it."""
    home: str | None
    place: tuple
    bytes: int
    when: float
    reached: bool


def videos(doc, tools):
    """Every video the document is of: each path its video's selector matches, or its one video."""
    sel = doc.selector()
    tool = None if sel is None else tools.get(sel.tool)
    matches = registry.matches_of(tool)
    if matches is None:
        return [doc.video_path()]
    try:
        found = matches(doc.folder(), registry.computed(tool, sel.params))
    except Exception:       # a tool's rule is user code: one that raises matches nothing
        return []
    return [os.path.normpath(p) for p in found]


def the_set(doc, tools):
    """The configured set, an Each a video and a value of each param a tool says several of, in
    the videos' order and then the values'. A tool that says none of a param leaves it as it is."""
    several = []
    for n in doc.nodes:
        said = registry.configured_of(tools.get(n.tool))
        try:
            values = {} if said is None else said(registry.computed(tools[n.tool], n.params))
        except Exception:
            values = {}
        several += [[(n.id, param, v) for v in vs] for param, vs in values.items() if vs]
    return [Each(video, chosen) for video in videos(doc, tools) for chosen in itertools.product(*several)]


def under(doc, each):
    """A copy of `doc` with the params of `each` as it says them."""
    out = copy.deepcopy(doc)
    out.path = doc.path
    for nid, param, value in each.chosen:
        out.node(nid).params[param] = value
    return out


def planned(doc, tools, each, gate=None, short=None):
    """The plan of `doc` under `each` and `tools`, name to module. `gate(node, key, rows)` answers
    (the result of `node` under `key` over the cut of `rows`, None for the clip's own, the rows
    it is over) or None, and with none no cutting node is cut by a result. `short` is the
    video's rows where its stream ended short of its container's claim."""
    d, video = under(doc, each), each.video
    try:
        footage = footage_print_by_stamp(video)
    except (OSError, TypeError):
        footage = footage_print(video)

    def cut_file(nid, up):
        node = d.node(nid)
        return cut_file_said(tools[node.tool], node.params, up or (video, footage))[0]

    count = short
    for _ in range(2):
        clips = []

        def cut_result(nid, key, within):
            by = registry.cut_by(tools.get(d.node(nid).tool))
            wired = by and d.source(nid, by[0])
            got = gate(wired.src, key, within.extent.rows) if wired and gate is not None else None
            if got is None:
                return None
            if within.extent.rows is None:
                clips.append(got[1])
            return got[0]

        p = plan(d, tools, base_key(footage, video_output(d), short), cut_file, cut_result, footage=footage, count=count)
        if short is not None or not clips or max(clips) == count:
            break
        count = max(clips)
    return p


class Filed:
    """What the held.Folder `folder` held when this was made, by name, a run read only where a
    gate is asked of it."""

    def __init__(self, folder):
        self.folder, self.said, self._read, self._by = folder, folder.places(), {}, {}
        for of, where, *_ in self.said:
            for named in where[3]:
                self._by.setdefault(named, []).append((of, where))

    def clips(self):
        """The rows of each run from the first row that is of no cut in time."""
        return sorted({where[1] for _, where, *_ in self.said if where[0] == 0 and where[2] is None})

    def gate(self, node, key, rows):
        """As `planned` asks: of the runs holding `node` under `key` over the cut of `rows`, the longest."""
        fits = [(of, where) for of, where in self._by.get((node, str(key)), ())
                if (where[0] == 0 and where[2] is None if rows is None else where[2] == tuple(rows))]
        if not fits:
            return None
        of, where = max(fits, key=lambda named: named[1][1])
        if (of, where) not in self._read:
            self._read[(of, where)] = next(iter(self.folder.of_places(of, {where})), None)
        run = self._read[(of, where)]
        return None if run is None or not held.good(run.results.get(node), key) else (run.results[node], run.rows)


def walked_under(p):
    """What a run of the Plan `p` is held as: (a node's key, None) for each node, a clip walk's,
    and (key, rows) for each node below a cut in time and each cut it is walked in."""
    return {(str(e.key), None) for e in p.entries.values()} | {
        (str(p.entries[nid].key), tuple(c.extent.rows)) for w in p.timed for c in w.cuts for nid in w.chain}


def reached_by(doc, tools, filed):
    """`walked_under` every plan `doc` has under one of its configured set, a video's stream taken
    to have ended at each count of rows a run of `filed` is of, and at none."""
    out = set()
    for each in the_set(doc, tools):
        for short in (None, *filed.clips()):
            out |= walked_under(planned(doc, tools, each, filed.gate, short))
    return out


def reach(filed, reached):
    """A Kept for every run of `filed`. A run is reached where it holds a result under a key that
    `reached`, as `walked_under` says them, has with its cut, and that no run added to its file
    after it holds under that key over its rows and cut."""
    later = {}      # (home, cut, node and key) -> [(start, end, when)] of the runs holding it
    for of, where, _, when in filed.said:
        for named in where[3]:
            later.setdefault((of, where[2], named), []).append((where[0], where[0] + where[1], when))

    def stood_in_for(of, where, when, named):
        return any(a <= where[0] and b >= where[0] + where[1] and t > when for a, b, t in later[(of, where[2], named)])

    return [Kept(of, where, size, when, any((named[1], where[2]) in reached and not stood_in_for(of, where, when, named) for named in where[3]))
            for of, where, size, when in filed.said]


def over(kept, limit):
    """The runs of `kept` no document reaches that go, the oldest first, for those left to take
    `limit` bytes or fewer."""
    loose = sorted((k for k in kept if not k.reached), key=lambda k: k.when)
    spare, out = sum(k.bytes for k in loose) - limit, []
    for k in loose:
        if spare <= 0:
            break
        out.append(k)
        spare -= k.bytes
    return out
