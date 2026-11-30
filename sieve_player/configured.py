"""A document's configured set: every video its selector matches and, of each, every value a tool
of it says it is configured for. `planned` is the document's plan under one of the set, made with
no decoder and no walk, a cutting node's gate answered from the results on disk; `reach` says of
every run a results folder holds whether the document reaches it, `over` which go for a size,
and `stated` of each of the set what is held of it and whether it is walked.
"""
import copy
import itertools
import os
from typing import NamedTuple

from . import held, registry
from .decoder import footage_print, footage_print_by_stamp
from .document import load_paths, video_output
from .graph import cut_file_said
from .plan import base_key, plan


class Each(NamedTuple):
    """One of a configured set: the video's path, None for a document of none, and
    ((node, param, value), ...) for each param a tool is configured for several values of.
    `cannot` is why the document is not walked under the video, "" where it is."""
    video: str | None
    chosen: tuple = ()
    cannot: str = ""


class Kept(NamedTuple):
    """A run as a results folder holds it, by held.Folder.places, and whether the document reaches it."""
    home: str | None
    place: tuple
    bytes: int
    when: float
    reached: bool


class Stated(NamedTuple):
    """One of a configured set as a player lists it: of the (key, cut) a walk under it holds, as
    far as the results on disk say its cuts, `held` are on disk of `of`; `cannot` is why it is
    not walked, "" where it is; `note` is what a walk of it does first or does not yet know."""
    each: Each
    held: int
    of: int
    cannot: str
    note: str


def stated(doc, tools, filed=None):
    """A Stated for each of the configured set, against the Filed `filed`, a document with no
    results having none. A video's stream is taken to have ended where that holds most."""
    have = set() if filed is None else {(key, where[2]) for _, where, *_ in filed.said for _, key in where[3]}
    out = []
    for each in the_set(doc, tools):
        cannot = each.cannot or ("" if each.video and os.path.isfile(each.video) else f"{each.video} is not a file")
        best, note = (-1, 0), ""
        for short in () if cannot else (None, *(filed.clips() if filed is not None else ())):
            try:
                p = planned(doc, tools, each, None if filed is None else filed.gate, short)
            except Exception as e:      # a tool's rule is user code
                cannot = f"{type(e).__name__}: {e}"
                break
            need = {(str(p.entries[n].key), None) for n in p.chain} | {
                (str(p.entries[n].key), tuple(c.extent.rows)) for w in p.timed for c in w.cuts if not c.provisional for n in w.chain}
            if len(need & have) > best[0]:
                cuts_first = [nid for nid, e in p.entries.items() if e.file is None and e.standing and registry.write_cut_files_of(e.tool) is not None]
                best = (len(need & have), len(need))
                note = "; ".join([f"a walk writes {nid}'s file first" for nid in cuts_first]
                                 + ["its cuts in time are known once its clip is walked"] * bool(p.unheld))
        if not cannot and not best[1] and not note:
            cannot = "nothing reaches a walked node"
        out.append(Stated(each, max(best[0], 0), best[1], cannot, "" if cannot else note))
    return out


def videos(doc, tools):
    """Every video the document is of: each path its video's selector matches, or its one video.
    Raises what the selector's `matches` does."""
    sel = doc.selector()
    tool = None if sel is None else tools.get(sel.tool)
    matches = registry.matches_of(tool)
    if matches is None:
        return [doc.video_path()]
    return [os.path.normpath(p) for p in matches(doc.folder(), registry.computed(tool, sel.params))]


def of_video(doc, tools, video):
    """(a copy of `doc` of `video`, its nodes' path inputs loaded as the video has them, and why
    it is not walked under it, "" where every one loaded)."""
    out = copy.deepcopy(doc)
    out.path = doc.path
    if video is not None:
        out.video = video
    return out, "; ".join(load_paths(out, tools))


def the_set(doc, tools):
    """The configured set, an Each a video and a value of each param a tool says several of
    under that video, in the videos' order and then the values'. A tool that says none of a
    param leaves it as it is, and a video the document is not walked under is one Each saying why:
    a file not loaded, or what a tool's `configured` raised, so no video is walked under the one
    value the document has where its tool could not say them all. Where the selector's `matches`
    raised, the set is the document's own video as one Each saying so."""
    try:
        found = videos(doc, tools)
    except Exception as e:      # a tool's rule is user code
        return [Each(doc.video_path(), (), f"{doc.selector().id} matches raised {type(e).__name__}: {e}")]
    out = []
    for video in found:
        d, cannot = of_video(doc, tools, video)
        several = []
        for n in () if cannot else d.nodes:
            said = registry.configured_of(tools.get(n.tool))
            try:
                values = {} if said is None else said(registry.computed(tools[n.tool], n.params))
            except Exception as e:
                cannot = f"{n.id} configured raised {type(e).__name__}: {e}"
                break
            several += [[(n.id, param, v) for v in vs] for param, vs in values.items() if vs]
        out += [Each(video, (), cannot)] if cannot else [Each(video, chosen) for chosen in itertools.product(*several)]
    return out


def under(doc, tools, each):
    """`of_video`'s copy of `doc` for `each`, with the params of `each` as it says them."""
    out = of_video(doc, tools, each.video)[0]
    for nid, param, value in each.chosen:
        out.node(nid).params[param] = value
    return out


def planned(doc, tools, each, gate=None, short=None):
    """The plan of `doc` under `each` and `tools`, name to module. `gate(node, key, rows)` answers
    (the result of `node` under `key` over the cut of `rows`, None for the clip's own, the rows
    it is over) or None, and with none no cutting node is cut by a result. `short` is the
    video's rows where its stream ended short of its container's claim."""
    d, video = under(doc, tools, each), each.video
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
        if each.cannot:
            continue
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
