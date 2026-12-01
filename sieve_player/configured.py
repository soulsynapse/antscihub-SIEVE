"""A document's configured set: every video its selector matches and, of each, every value a tool
of it says it is configured for. `planned` is the document's plan under one of the set, made with
no decoder and no walk, a cutting node's gate answered from the results on disk; `reach` says of
every run a results folder holds whether the document reaches it, `over` which go for a size,
and `stated_each` of one of the set what is held of it and whether it is walked, of the results
only the files a walk of it files into opened.
"""
import copy
import hashlib
import itertools
import json
import os
import time
from contextlib import ExitStack, contextmanager
from typing import NamedTuple

from . import held, registry
from .decoder import footage_print, footage_print_by_stamp
from .document import load_paths, pick_path, video_output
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
    not walked, "" where it is; `note` is what a walk of it does first or does not yet know;
    `reads` is the files it was read from beside those `read_for` names: the results files a
    walk of it files into, there or not, each file a node of it is served, and each folder a
    cut file of a node of `lacks` lands in; `lacks` is the nodes a walk of it writes a file of
    first, and `landing_shows` says whether `reads` tells of one once written."""
    each: Each
    held: int
    of: int
    cannot: str
    note: str
    reads: tuple = ()
    lacks: tuple = ()


def homes_of(p):
    """The home of each results file a walk of the Plan `p` files into."""
    return {held.home_of(p.entries, p.chain), *(held.home_of(p.entries, w.chain) for w in p.timed)}


def filed_under(doc, tools, each, folder):
    """(the Filed of the results files of the held.Folder `folder` that a walk of `doc` under
    `each` files into, no other file opened, the plan under `each` against it or None where it
    is still to make); (None, None) with no folder."""
    homes, filed = set(), None
    for _ in range(3) if folder is not None else ():     # a cut a result makes can be of another home, known once that result is read
        p = planned(doc, tools, each, None if filed is None else filed.gate)
        if filed is not None and homes_of(p) <= homes:
            return filed, p
        homes |= homes_of(p)
        filed = Filed(folder, homes)
        if not filed.said:      # nothing is held there, so no result cuts and the plan against it is the one made
            return filed, p
    return filed, None


def plans(doc, tools, each, filed=None, first=None):
    """The plan of `doc` under `each`, then one for each count of rows a run in the results files
    a walk of it files into says its stream ended at; against the Filed `filed`, and with none
    the one plan, no cutting node cut by a result. `first` is the first where it is made."""
    p = first or planned(doc, tools, each, None if filed is None else filed.gate)
    yield p
    for short in () if filed is None else filed.clips(homes_of(p)):
        yield planned(doc, tools, each, filed.gate, short)


def _lands_in(p, nid, video):
    """The folders a cut file of the node `nid` of the plan `p` under `video` lands in, as its
    tool's cut_folders says them of the file the node cuts: none where the tool says none."""
    folders = registry.cut_folders_of(p.entries[nid].tool)
    at, cut = p.entries[nid].src, None
    while at is not None and cut is None:
        cut, at = p.entries[at].file, p.entries[at].src
    return [] if folders is None else folders(*(cut or (video, footage_print_by_stamp(video))))


def landing_shows(doc, tools, lacks):
    """Whether a cut file landing for each node of `lacks`, a Stated's, moves a file its `reads`
    names: each node's tool says cut_folders."""
    return all(registry.cut_folders_of(tools.get(doc.node(nid).tool)) is not None for nid in lacks)


_PLAYER = []    # registry.package_print of this package, taken once: the code this process runs


def said_under(doc, tools, beside=""):
    """A digest that is another wherever what is stated of a video of `doc` could be for a
    reason no file of that video tells of. It is of each node's tool, band and params as its
    tool computes with them, but for those an Each sets, of the wires, of the code this process
    runs of each tool and of the player, and of `beside`, whatever else its maker says it is
    of. Nothing else of the document is in it: what a window shows of one moves it nowhere."""
    if not _PLAYER:
        _PLAYER.append(registry.package_print(os.path.dirname(os.path.abspath(__file__))))
    nodes = []
    for n in doc.nodes:
        tool = tools.get(n.tool)
        params = dict(n.params) if tool is None else registry.computed(tool, n.params)
        several = None if tool is None else registry.configured_of(tool)
        try:
            for param in several(params) if several is not None else ():
                params.pop(param, None)
        except Exception:      # a tool's rule is user code
            pass
        nodes.append([n.id, n.tool, params, n.band])
    wires = sorted([w.src, w.dst, w.input or ""] for w in doc.wires)
    code = [_PLAYER[0], *(registry.imported_print(tools[name]) or registry.code_print(tools[name]) for name in sorted(tools))]
    return hashlib.sha256(json.dumps([nodes, wires, code, beside], sort_keys=True, default=str).encode()).hexdigest()


_CODE = {}      # a tool's file -> (when its print was taken, the print): taken again a second on


def _made_now(p):
    """Node to the digests a run must say to be served under the plan `p` by a process begun now, as bare's walk asks them of held.made_now: by the tools' files as they lie."""
    ran = {nid: e for nid, e in p.entries.items() if e.file is None}
    now = {}
    for nid, e in ran.items():
        at = getattr(e.tool, "__file__", None) or id(e.tool)
        if at not in _CODE or time.monotonic() - _CODE[at][0] > 1:
            _CODE[at] = (time.monotonic(), registry.code_print(e.tool, {}))
        if _CODE[at][1] is not None:
            now[nid] = _CODE[at][1]
    above = {nid: [s for s in e.srcs.values() if s is not None] if nid in ran else [] for nid, e in p.entries.items()}
    return held.made_now(now, now, above)[0]


def stated_each(doc, tools, each, folder=None, raised=None):
    """The Stated of `each`, one of the configured set of `doc`, against the results in the
    held.Folder `folder`, a document with no results having none: of the folder, the files a
    walk of it files into are opened and no other. Its stream is taken to have ended where that
    holds most. A key is held where a run holds it that a walk begun now is served: over all the
    rows of its cut in time, or from the first row over all the folder noted its video has, and
    saying the tools' code as their files lie; the `note` says where one holds it otherwise.
    What a tool's rule raised is the Stated's `cannot`, and is added to the list `raised` where
    one is handed: it may not raise again."""
    cannot = each.cannot or ("" if each.video and os.path.isfile(each.video) else f"{each.video} is not a file")
    best, note, reads, lacks = (-1, 0), "", set(), ()
    try:
        filed, first = (None, None) if cannot else filed_under(doc, tools, each, folder)
        reads |= set() if filed is None else {folder.at(of) for of in filed.homes}
        rows = None if filed is None else folder.rows_of(each.video)
        for p in () if cannot else plans(doc, tools, each, filed, first):
            made = _made_now(p) if filed is not None and filed.said else {}
            have, short, other = set(), set(), set()
            for _, where, _, _, codes in () if filed is None else filed.said:
                whole = (where[0] == 0 and (rows is None or where[1] >= rows)) if where[2] is None else (where[0], where[0] + where[1]) == tuple(where[2])
                for nid, key in where[3]:
                    of_it = held.said((codes or {}).get(nid), made.get(nid))
                    (have if whole and of_it else other if whole else short).add((key, where[2]))
            reads |= {e.file[0] for e in p.entries.values() if e.file}
            need = {(str(p.entries[n].key), None) for n in p.chain} | {
                (str(p.entries[n].key), tuple(c.extent.rows)) for w in p.timed for c in w.cuts if not c.provisional for n in w.chain}
            if len(need & have) > best[0]:
                cuts_first = [nid for nid, e in p.entries.items() if e.file is None and e.standing and registry.write_cut_files_of(e.tool) is not None]
                best, lacks = (len(need & have), len(need)), tuple(cuts_first)
                reads |= {f for nid in cuts_first for f in _lands_in(p, nid, each.video)}
                note = "; ".join([f"a walk writes {nid}'s file first" for nid in cuts_first]
                                 + ["its cuts in time are known once its clip is walked"] * bool(p.unheld)
                                 + ["held under other code than the tools' files are now, and walked again"] * bool(need & other - have)
                                 + ["held over part of its rows"] * bool(need & short - have - other))
    except Exception as e:      # a tool's rule is user code
        cannot = f"{type(e).__name__}: {e}"
        if raised is not None:
            raised.append(e)
    if not cannot and not best[1] and not note:
        cannot = "nothing reaches a walked node"
    return Stated(each, max(best[0], 0), best[1], cannot, "" if cannot else note, tuple(sorted(reads)), () if cannot else lacks)


def stated(doc, tools, folder=None):
    """`stated_each` of every one of the configured set, in its order."""
    return [stated_each(doc, tools, each, folder) for each in the_set(doc, tools)]


def videos(doc, tools):
    """Every video the document is of: each path its video's selector matches that no tool of
    the document says is a cut file it wrote, or its one video. Raises what the selector's
    `matches` does."""
    sel = doc.selector()
    tool = None if sel is None else tools.get(sel.tool)
    matches = registry.matches_of(tool)
    if matches is None:
        return [doc.video_path()]
    wrote = [w for w in {registry.is_cut_file_of(tools.get(n.tool)) for n in doc.nodes} if w is not None]
    return [os.path.normpath(p) for p in matches(doc.folder(), registry.computed(tool, sel.params)) if not any(w(p) for w in wrote)]


def of_video(doc, tools, video):
    """(a copy of `doc` of `video`, its nodes' path inputs loaded as the video has them, and why
    it is not walked under it, "" where every one loaded)."""
    out = copy.deepcopy(doc)
    out.path = doc.path
    if video is not None:
        out.video = video
    return out, "; ".join(load_paths(out, tools))


@contextmanager
def walked_once(tools, kept):
    """Inside, each selector of `tools` that says `one_walk` lists a folder's files once and
    answers every video's asking from them, kept in the dict `kept`: what is asked inside is of
    the folders as they were when `kept` was last empty."""
    with ExitStack() as stack:
        for name, tool in tools.items():
            scope = registry.one_walk_of(tool)
            if scope is not None:
                stack.enter_context(scope(kept.setdefault(name, {})))
        yield


def the_set(doc, tools, only=None):
    """The configured set, an Each a video and a value of each param a tool says several of
    under that video, in the videos' order and then the values'. `only` narrows it, no other
    video's files read: `{"under": folder}` to the videos under that folder, `{"video": path}`
    to that video, and with `"chosen": [[node, param, value], ...]` beside it to the one of it
    with those values. A tool that says none of a
    param leaves it as it is, and a video the document is not walked under is one Each saying why:
    a file not loaded, or what a tool's `configured` raised, so no video is walked under the one
    value the document has where its tool could not say them all. Where the selector's `matches`
    raised, the set is the document's own video as one Each saying so."""
    with walked_once(tools, {}):
        return _the_set(doc, tools, only)


def _the_set(doc, tools, only):
    try:
        found = videos(doc, tools)
    except Exception as e:      # a tool's rule is user code
        return [Each(doc.video_path(), (), f"{doc.selector().id} matches raised {type(e).__name__}: {e}")]
    same = lambda path: os.path.normcase(os.path.abspath(path))
    if only and "video" in only:
        found = [v for v in found if same(v) == same(only["video"])]
    elif only and "under" in only:
        found = [v for v in found if same(v).startswith(same(only["under"]).rstrip(os.sep) + os.sep)]
    out = [each for video in found for each in eaches_of(doc, tools, video)]
    if only and "chosen" in only:
        out = [each for each in out if [list(c) for c in each.chosen] == [list(c) for c in only["chosen"]]]
    return out


def eaches_of(doc, tools, video):
    """The Eaches of `the_set` that are of `video`, one of its videos."""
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
    return [Each(video, (), cannot)] if cannot else [Each(video, chosen) for chosen in itertools.product(*several)]


def read_for(doc, tools, video):
    """The files `eaches_of` reads for `video`: the video, and the file each path input of a
    node picks under it, None for one that picks none."""
    d = copy.copy(doc)      # of another video and otherwise the same: nothing of it is changed
    d.video = video
    return (video, *(pick_path(d, tools, n.id, name)[0] for n in doc.nodes for name in registry.paths(tools.get(n.tool))))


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
    """What the files of `homes` in the held.Folder `folder` held when this was made, every
    file's with none, by name, a run read only where a gate is asked of it."""

    def __init__(self, folder, homes=None, said=None):
        """`said` is what `folder.places(homes)` answers, where it was already asked."""
        self.folder, self.homes, self.said, self._read, self._by, self._clips = folder, homes, folder.places(homes) if said is None else said, {}, {}, {}
        for of, where, *_ in self.said:
            for named in where[3]:
                self._by.setdefault(named, []).append((of, where))
            if where[0] == 0 and where[2] is None:
                self._clips.setdefault(of, set()).add(where[1])

    def clips(self, homes=None):
        """The rows of each run from the first row that is of no cut in time, in the files of `homes` or with none in any."""
        return sorted({rows for of in (self._clips if homes is None else homes) for rows in self._clips.get(of, ())})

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


def reached_under(doc, tools, each, filed):
    """`walked_under` every plan `doc` has under `each`, as `plans` makes them against `filed`;
    nothing for one it is not walked under."""
    out = set()
    for p in () if each.cannot else plans(doc, tools, each, filed):
        out |= walked_under(p)
    return out


def reached_by(doc, tools, filed):
    """`reached_under` every one of the configured set of `doc`."""
    out = set()
    for each in the_set(doc, tools):
        out |= reached_under(doc, tools, each, filed)
    return out


def reach(filed, reached):
    """A Kept for every run of `filed`. A run is reached where it holds a result under a key that
    `reached`, as `walked_under` says them, has with its cut, and that no run added to its file
    after it holds under that key over its rows and cut."""
    later = {}      # (home, cut, node and key) -> [(start, end, when)] of the runs holding it
    for of, where, _, when, *_ in filed.said:
        for named in where[3]:
            later.setdefault((of, where[2], named), []).append((where[0], where[0] + where[1], when))

    def stood_in_for(of, where, when, named):
        return any(a <= where[0] and b >= where[0] + where[1] and t > when for a, b, t in later[(of, where[2], named)])

    return [Kept(of, where, size, when, any((named[1], where[2]) in reached and not stood_in_for(of, where, when, named) for named in where[3]))
            for of, where, size, when, *_ in filed.said]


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
