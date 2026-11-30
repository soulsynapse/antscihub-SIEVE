"""The saved form of a pipeline: nodes, wires, the display and overlay flags, the pinned and drawn lists, the video path
as written, and nothing of the canvas's view or the runtime's memo.

Imports neither Qt nor cv2, and of the player the registry alone. The document stores tool names
only; a function that needs a tool's facets is handed the tools, a mapping of name to module or
the modules themselves, and asks the registry of each. The video is a node under the reserved name VIDEO_TOOL so wires can name it;
its path lives on the document, resolved against the document's folder on load. A node's band is
read by the runtime before anything downstream sees the node, so it is saved with the node. A file
that holds a node of a tool the player had once loads without it, or with it as the tool that took its place: _lift_bakes, _lift_cuts.
"""
import json
import os
from dataclasses import dataclass, field

from . import registry
from .registry import by_name, cut_by, expects, inputs, is_selector, optional, paths
from .replacing import replace_retried

VERSION = 3                 # 3: pinned is a list in pin order; a 2's one id loads as a list of one. 2: the video node's scale is a rescale node's; a 1 with one loads with that node inserted
VIDEO_TOOL = "video"        # the reserved tool name of the node the decoder is
VIDEO_NAME = "{video}"     # in a selector's rule: the name of the document's video without its suffix
VIDEO_OUTPUT = "output"     # the video node's one param: what the decoder hands out, applied before its cache
VIDEO_OUTPUTS = ("bgr", "gray", "luma")    # luma: the decoder's own plane, a gray left in the stream's range
VIDEO_PRODUCES = "bgr"      # what it hands out unless its output param names another of VIDEO_OUTPUTS
RESCALE_TOOL, RESCALE_PARAM = "rescale", "scale"    # the tool and param a format-1 video node's scale becomes on load
BAKE_TOOL = "bake"          # a tool the player had once: a node of it is taken out on load, see _lift_bakes
CUT_TOOL, REGION_TOOL = "crop2", "region"   # crop2 the player had once, cutting what a region wired into it drew: see _lift_cuts
PATH = "path"               # the type the video node's input expects and a selector produces
INPUT = "in"                # every tool's first input; INPUTS declares more
LAYOUT_STEP = 100.0         # vertical spacing of a list-built document
UNREACHED = "unreached bytes"     # a document's key: the bytes its results may keep of runs it does not reach, see unreached_bytes
UNREACHED_BYTES = 1 << 30   # what a document that says none keeps
OPEN = (0.0, float("inf"))  # where a series node's handles rest while it has no band; without one nothing is gated


class FormatError(ValueError):
    """The file is not a document this module can read."""


@dataclass
class Node:
    id: str
    tool: str
    params: dict = field(default_factory=dict)
    pos: tuple = (0.0, 0.0)
    band: tuple | None = None                                       # (lo, hi) kept, of a plane's pixels or a signal's rows; None keeps every value
    extra: dict = field(default_factory=dict, repr=False)            # keys this module does not know
    unresolved: bool = field(default=False, compare=False)          # set by resolve(); not saved


@dataclass
class Wire:
    src: str
    dst: str
    input: str = INPUT


@dataclass
class Problem:
    kind: str       # "type" | "cycle" | "unfed"
    where: str      # a node id, or "src -> dst" for a wire
    text: str


@dataclass
class Document:
    nodes: list = field(default_factory=list)
    wires: list = field(default_factory=list)
    display: str | None = None
    overlay: str | None = None                                      # heated over the displayed frame; None is off
    pinned: list = field(default_factory=list)                      # the nodes the plot and the strip draw beside the selection, in pin order
    drawn: list | None = field(default_factory=list)                # the nodes whose tool's draw() is wanted over the frame; None, a file that held no list, until resolve() is handed the tools
    video: str | None = None                                      # as written
    extra: dict = field(default_factory=dict, repr=False)
    path: str | None = field(default=None, compare=False)           # where it was loaded from or saved to

    def node(self, nid):
        for n in self.nodes:
            if n.id == nid:
                return n
        raise KeyError(nid)

    def video_node(self):
        return next((n for n in self.nodes if n.tool == VIDEO_TOOL), None)

    def source(self, dst, input=INPUT):
        """The wire into `dst`'s input, or None."""
        return next((w for w in self.wires if w.dst == dst and w.input == input), None)

    def add_node(self, tool, pos=(0.0, 0.0), params=None, id=None):
        """A new node; its id is `id` or the tool name, suffixed if taken, and as a file's is a
        string and not empty: ValueError for one that is not."""
        ids = {n.id for n in self.nodes}
        nid = id or tool
        if not isinstance(nid, str) or not nid:
            raise ValueError(f"node id {nid!r} is not a string or is empty")
        k = 2
        while nid in ids:
            nid, k = f"{tool}_{k}", k + 1
        node = Node(nid, tool, dict(params or {}), tuple(float(v) for v in pos))
        self.nodes.append(node)
        return node

    def remove_node(self, nid):
        """Removes the node, every wire into or out of it, and any flag it carried."""
        self.nodes = [n for n in self.nodes if n.id != nid]
        self.wires = [w for w in self.wires if nid not in (w.src, w.dst)]
        if self.display == nid:
            self.display = None
        if self.overlay == nid:
            self.overlay = None
        self.pinned = [p for p in self.pinned if p != nid]
        if self.drawn is not None:
            self.drawn = [p for p in self.drawn if p != nid]

    def pin(self, nid, tools):
        """Adds `nid` to the end of the pinned set, once; a frame node, by kind_of under `tools`,
        replaces any frame node pinned before it. One field under the lines is the plot's rule, the
        first shown with one; the document keeps it so the file never holds a pin that is never drawn
        and the strip and the plot read one set."""
        if nid in self.pinned:
            return
        if kind_of(self, tools, nid) == "frame":
            self.pinned = [p for p in self.pinned if kind_of(self, tools, p) != "frame"]
        self.pinned.append(nid)

    def unpin(self, nid):
        self.pinned = [p for p in self.pinned if p != nid]

    def set_drawn(self, nid, on):
        """Puts `nid` on the drawn list, once, or takes it off; of a document resolve() has made the list of."""
        self.drawn = [p for p in self.drawn if p != nid] + [nid] * bool(on)

    def connect(self, src, dst, input=INPUT):
        """Wires `src` into `dst`'s input, replacing whatever fed it."""
        self.disconnect(dst, input)
        self.wires.append(Wire(src, dst, input))

    def disconnect(self, dst, input=INPUT):
        self.wires = [w for w in self.wires if not (w.dst == dst and w.input == input)]

    def resolve(self, known):
        """Marks each node whose tool name `known` does not contain; the video node is always known.
        Given the tools themselves, a mapping of name to module, a resolved node's params are laid
        over its tool's defaults, so a param the file lacks, one the tool gained since it was
        saved, has its value, and a document whose file held no drawn list has on it every node
        whose tool has a draw(), which is what was painted before there was one."""
        if self.drawn is None and hasattr(known, "get"):
            self.drawn = [n.id for n in self.nodes if registry.draws(known.get(n.tool))]
        for n in self.nodes:
            n.unresolved = n.tool != VIDEO_TOOL and n.tool not in known
            tool = known.get(n.tool) if hasattr(known, "get") else None
            if tool is not None:
                n.params = {**registry.defaults(tool), **n.params}

    def folder(self):
        """Where relative paths resolve: the document's folder, else the working directory."""
        return os.path.dirname(os.path.abspath(self.path)) if self.path else os.getcwd()

    def video_path(self):
        """The path to open: relative paths resolve against the document's folder."""
        if self.video is None or os.path.isabs(self.video) or self.path is None:
            return self.video
        return os.path.normpath(os.path.join(self.folder(), self.video))

    def selector(self, nid=None, input=INPUT):
        """The node wired into `nid`'s `input`, by default the video node's, or None."""
        if nid is None:
            v = self.video_node()
            if v is None:
                return None
            nid = v.id
        w = self.source(nid, input)
        return None if w is None else self.node(w.src)

    def to_dict(self):
        return {
            "version": VERSION,
            "video": self.video,
            "display": self.display,
            "overlay": self.overlay,
            **({"pinned": list(self.pinned)} if self.pinned else {}),
            **({"drawn": list(self.drawn)} if self.drawn is not None else {}),     # an empty list is written: no list is every draw()
            "nodes": [{"id": n.id, "tool": n.tool, "params": n.params, "pos": list(n.pos),
                       **({"band": list(n.band)} if n.band is not None else {}), **n.extra} for n in self.nodes],
            "wires": [{"from": w.src, "to": w.dst, "input": w.input} for w in self.wires],
            **self.extra,
        }

    @classmethod
    def from_dict(cls, d, known=None):
        v = d.get("version")
        if not isinstance(v, int) or v > VERSION:
            raise FormatError(f"document is format version {v!r}; this module reads up to {VERSION}")
        top = {"version", "video", "display", "overlay", "pinned", "drawn", "nodes", "wires"}
        node_keys = {"id", "tool", "params", "pos", "band", "mode", "baked"}    # the last two were a bake node's, and are dropped
        pinned, drawn = d.get("pinned"), d.get("drawn")
        doc = cls(video=d.get("video"), display=d.get("display"), overlay=d.get("overlay"),
                  pinned=[] if pinned is None else [str(pinned)] if isinstance(pinned, str) else [str(p) for p in pinned],
                  drawn=None if drawn is None else [str(p) for p in drawn],
                  extra={k: v for k, v in d.items() if k not in top})
        for nd in d.get("nodes", []):
            if not isinstance(nd["id"], str) or not nd["id"]:
                raise FormatError(f"node id {nd['id']!r} is not a string or is empty")
            if any(n.id == nd["id"] for n in doc.nodes):
                raise FormatError(f"node id {nd['id']!r} appears twice")
            doc.nodes.append(Node(nd["id"], nd["tool"], dict(nd.get("params", {})),
                                  tuple(float(x) for x in nd.get("pos", (0, 0))),
                                  None if nd.get("band") is None else tuple(float(x) for x in nd["band"]),
                                  {k: v for k, v in nd.items() if k not in node_keys}))
        ids = {n.id for n in doc.nodes}
        for wd in d.get("wires", []):
            if wd["from"] not in ids or wd["to"] not in ids:
                raise FormatError(f"wire {wd['from']!r} -> {wd['to']!r} names a node the document lacks")
            doc.wires.append(Wire(wd["from"], wd["to"], wd.get("input", INPUT)))
        for nid in doc.pinned:
            if nid not in ids:
                raise FormatError(f"pinned {nid!r} names a node the document lacks")
        doc.pinned = list(dict.fromkeys(doc.pinned))
        for nid in doc.drawn or ():
            if nid not in ids:
                raise FormatError(f"drawn {nid!r} names a node the document lacks")
        doc.drawn = None if doc.drawn is None else list(dict.fromkeys(doc.drawn))
        doc._lift_scale()
        doc._lift_bakes()
        doc._lift_cuts()
        if known is not None:
            doc.resolve(known)
        return doc

    def _lift_scale(self):
        """A video node carrying a scale, format 1's, loses it, and one under 1 becomes a rescale
        node of that factor between the video node and every node that read it, so what reaches
        each reader is the plane it read before."""
        v = self.video_node()
        if v is None or RESCALE_PARAM not in v.params:
            return
        try:
            s = float(v.params.pop(RESCALE_PARAM))
        except (TypeError, ValueError):
            return
        if not 0.0 < s < 1.0:
            return
        readers = [w for w in self.wires if w.src == v.id]
        node = self.add_node(RESCALE_TOOL, (v.pos[0], v.pos[1] + LAYOUT_STEP / 2), {RESCALE_PARAM: s})
        for w in readers:
            w.src = node.id
        self.wires.append(Wire(v.id, node.id))

    def _lift_bakes(self):
        """Every node of BAKE_TOOL goes, each of its readers wired to what it read, or unwired when
        it read nothing, and a flag it carried moved to what it read."""
        for bake in [n for n in self.nodes if n.tool == BAKE_TOOL]:
            fed_by = self.source(bake.id)
            for w in [w for w in self.wires if w.src == bake.id]:
                if fed_by is not None:
                    w.src = fed_by.src
            was = (self.display == bake.id, self.overlay == bake.id)
            self.remove_node(bake.id)
            if fed_by is not None:
                self.display = fed_by.src if was[0] else self.display
                self.overlay = fed_by.src if was[1] else self.overlay

    def _lift_cuts(self):
        """Every node of CUT_TOOL becomes a REGION_TOOL node under the id it had: it takes the
        plate, shapes and choice of the region that was wired into its `regions`, and that region's
        geometry wire, and the region goes, its display flag moved to the node, when nothing else
        reads it."""
        for cut in [n for n in self.nodes if n.tool == CUT_TOOL]:
            cut.tool = REGION_TOOL
            fed_by = self.source(cut.id, "regions")
            self.wires = [w for w in self.wires if (w.dst, w.input) != (cut.id, "regions")]
            was = self.node(fed_by.src) if fed_by is not None else None
            if was is None or was.tool != REGION_TOOL:
                continue
            cut.params = {**cut.params, **{k: was.params[k] for k in ("plate", "shapes", "choice") if k in was.params}}
            geometry = self.source(was.id, "geometry")
            if geometry is not None:
                self.wires.append(Wire(geometry.src, cut.id, "geometry"))
            if not any(w.src == was.id for w in self.wires):
                shown = self.display == was.id
                self.remove_node(was.id)
                self.display = cut.id if shown else self.display


def save(doc, path):
    """Writes the document, whole or not at all, and records `path` as where it lives."""
    part = f"{os.fspath(path)}.part"
    try:
        with open(part, "w", encoding="utf-8") as f:
            json.dump(doc.to_dict(), f, indent=2, ensure_ascii=False)
            f.write("\n")
        replace_retried(part, path)
    except OSError:
        if os.path.exists(part):
            os.remove(part)
        raise
    doc.path = os.fspath(path)


def load(path, known=None):
    """Reads a document. `known`, if given, is the tool names the registry resolves (see resolve)."""
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    doc = Document.from_dict(d, known)
    doc.path = os.fspath(path)
    return doc


def video_written_in(path):
    """The video the document at `path` names, as the file has it written; "" for none, and for a
    file that will not read as a document's. Nothing else of the file is checked, its version
    included."""
    try:
        with open(path, encoding="utf-8") as f:
            video = json.load(f).get("video")
    except (OSError, ValueError, AttributeError):
        return ""
    return video if isinstance(video, str) else ""


def frame_inputs(tool):
    """Every input `run` reads through `frames`: INPUT first, then each of INPUTS."""
    return [INPUT, *inputs(tool)]


def inputs_of(doc, tools, nid):
    """[(input name, types it expects or None)]: PATH on the video node, none on a selector, else
    the frame inputs, each path input and then the input a cutting tool is cut by."""
    node = doc.node(nid)
    if node.tool == VIDEO_TOOL:
        return [(INPUT, (PATH,))]
    tool = by_name(tools).get(node.tool)
    if tool is None:
        return [(INPUT, None)]
    if is_selector(tool):
        return []
    return [(INPUT, expects(tool)), *inputs(tool).items()] + [(name, (PATH,)) for name in paths(tool)] + ([cut_by(tool)] if cut_by(tool) else [])


def wants(doc, tools, nid, input=INPUT):
    """What `nid`'s `input` expects; None for an input nothing declares."""
    return dict(inputs_of(doc, tools, nid)).get(input)


def as_written(path, folder):
    """`path` relative to `folder` when it is under it, so a moved folder still finds it; else absolute."""
    try:
        rel = os.path.relpath(path, folder)
    except ValueError:      # another drive on Windows
        return os.path.abspath(path)
    return rel if not rel.startswith(os.pardir) else os.path.abspath(path)


def rule_of(doc, tools, sel):
    """The selector node `sel`'s params as its tool is asked with them: computed, and, of a
    selector other than the video's own, VIDEO_NAME in a text of them standing for the name of
    the document's video without its suffix."""
    params = registry.computed(by_name(tools).get(sel.tool), sel.params)
    if doc.video is None or sel is doc.selector():
        return params
    name = os.path.splitext(os.path.basename(doc.video))[0]
    return {k: v.replace(VIDEO_NAME, name) if isinstance(v, str) else v for k, v in params.items()}


def pick_path(doc, tools, nid, input=INPUT):
    """Asks the selector wired into `nid`'s `input` which file it means, under `rule_of`. Returns
    (path, reason): the path, or None and why there is none; (None, "") when nothing is wired there."""
    sel = doc.selector(nid, input)
    if sel is None:
        return None, ""
    tool = by_name(tools).get(sel.tool)
    if tool is None or not is_selector(tool):
        return None, f"{sel.id} is not a selector"
    try:
        path = tool.select(doc.folder(), rule_of(doc, tools, sel))
    except Exception as e:  # a tool's rule is user code; its failure is a report, not a crash
        return None, f"{sel.id} raised {type(e).__name__}: {e}"
    if path is None:
        return None, f"{sel.id} matched nothing"
    return os.path.normpath(os.path.join(doc.folder(), path)), ""


def load_paths(doc, tools):
    """Every tool node's wired path inputs: the file `pick_path` says goes through the tool's
    loader into the node's params. Returns why each that did not load did not, "node input: why"."""
    whys = []
    for n in doc.nodes:
        for name, loader in registry.paths(by_name(tools).get(n.tool)).items():
            path, why = pick_path(doc, tools, n.id, name)
            if path is not None:
                try:
                    n.params = {**n.params, **loader(path)}
                except Exception as e:      # the file is the user's
                    why = f"{os.path.basename(path)}: {type(e).__name__}: {e}"
            if why:
                whys.append(f"{n.id} {name}: {why}")
    return whys


def pick_video(doc, tools):
    """`pick_path` on the video node, recording the answer in `video` as written. Without a
    selector the answer is `video_path()` and the reason is empty."""
    v = doc.video_node()
    if v is None or doc.selector() is None:
        return doc.video_path(), ""
    path, why = pick_path(doc, tools, v.id)
    if path is not None:
        doc.video = as_written(path, doc.folder())
    return path, why


def produces(doc, tools, nid, _seen=()):
    """The type `nid` hands out, or None: unresolved, a pass-through nothing feeds, or in a cycle."""
    node = doc.node(nid)
    if node.tool == VIDEO_TOOL:
        out = video_output(doc)
        return "gray" if out == "luma" else out
    p = registry.produces(by_name(tools).get(node.tool))
    if p != "same":
        return p
    w = doc.source(nid)
    if w is None or nid in _seen:
        return None
    return produces(doc, tools, w.src, (*_seen, nid))


def shown(selection, pinned):
    """The nodes the plot and the strip draw: `selection` first when there is one, then `pinned` in
    its order, each once."""
    out = [] if selection is None else [selection]
    return out + [nid for nid in pinned if nid != selection]


def kind_of(doc, tools, nid, _seen=()):
    """The kind the plan gives `nid`: "video", "selector", else the tool's KIND; a KIND of "same"
    is the kind of the node wired into the first input, "frame" under the video node, while nothing
    is wired or in a cycle. An unresolved tool reads as "frame", as a tool that did not say does."""
    node = doc.node(nid)
    if node.tool == VIDEO_TOOL:
        return "video"
    tool = by_name(tools).get(node.tool)
    if is_selector(tool):
        return "selector"
    kind = registry.kind(tool)
    if kind != "same":
        return kind
    w = doc.source(nid)
    if w is None or nid in _seen:
        return "frame"
    up = kind_of(doc, tools, w.src, (*_seen, nid))
    return "frame" if up in ("video", "selector") else up


def unreached_bytes(doc):
    """The bytes the document's results may keep of runs no setting of it reaches: what it says
    under UNREACHED, and UNREACHED_BYTES where that is no count."""
    said = doc.extra.get(UNREACHED)
    return said if isinstance(said, int) and not isinstance(said, bool) and said >= 0 else UNREACHED_BYTES


def video_output(doc):
    """What the video node hands out, one of VIDEO_OUTPUTS; "bgr" unless its param says otherwise or with no video node."""
    v = doc.video_node()
    out = VIDEO_PRODUCES if v is None else v.params.get(VIDEO_OUTPUT, VIDEO_PRODUCES)
    return out if out in VIDEO_OUTPUTS else VIDEO_PRODUCES


def from_tools(tools, video=None):
    """The document `play([gray, threshold])` means: the video node first, each tool wired to the
    nearest earlier node producing what it EXPECTS (unwired if none does), laid out top to bottom,
    the flag on the last frame tool the video reaches, else on the video, and every node whose tool
    has a draw() on the drawn list."""
    doc = Document(video=video)
    doc.add_node(VIDEO_TOOL)
    for i, t in enumerate(tools, 1):
        n = doc.add_node(registry.name(t), (0.0, i * LAYOUT_STEP), registry.defaults(t))
        if is_selector(t):
            doc.connect(n.id, VIDEO_TOOL)      # a selector reads nothing and feeds the video
            continue
        want = expects(t) or ()
        for earlier in reversed(doc.nodes[:-1]):
            if produces(doc, tools, earlier.id) in want:
                doc.connect(earlier.id, n.id)
                break
    doc.display = doc.nodes[0].id
    doc.drawn = [n.id for n in doc.nodes[1:] if registry.draws(by_name(tools)[n.tool])]
    for n in doc.nodes[1:]:
        t = by_name(tools)[n.tool]
        if kind_of(doc, tools, n.id) == "frame" and fed(doc, n.id):
            doc.display = n.id
    return doc


def fed(doc, nid, tools=None):
    """Whether the video reaches `nid` through every frame input's wires. With `tools`, a node whose
    tool the names do not resolve, or a wire whose types do not fit, breaks the chain: what the
    runtime computes. Without them only the first input is known, and it alone is followed."""
    tools = None if tools is None else by_name(tools)

    def reaches(nid, stack):
        node = doc.node(nid)
        if node.tool == VIDEO_TOOL:
            return True
        if nid in stack:
            return False
        names, skip = [INPUT], ()
        if tools is not None:
            tool = tools.get(node.tool)
            if tool is None:
                return False
            names, skip = frame_inputs(tool), optional(tool)
        for name in names:
            w = doc.source(nid, name)
            if w is None and name in skip:
                continue
            if w is None or (tools is not None and not fits(doc, tools, w)) or not reaches(w.src, (*stack, nid)):
                return False
        return True

    return reaches(nid, ())


def fits(doc, tools, wire):
    """Whether the wire's source hands out something its destination expects; a source that hands
    out nothing (unresolved, an unfed pass-through) does not fit."""
    tools = by_name(tools)
    got, want = produces(doc, tools, wire.src), wants(doc, tools, wire.dst, wire.input)
    return got is not None and (want is None or got in want)


def validate(doc, tools):
    """Every wire whose destination does not expect what its source produces, every cycle, and every
    node with an input nothing feeds; the video node's input and a selector, which has none, are
    never unfed. Reports; never refuses. Needs the tools for the types and the unfed
    check; the cycle check reads the document alone."""
    tools = by_name(tools)
    out = []
    for w in doc.wires:
        got, want = produces(doc, tools, w.src), wants(doc, tools, w.dst, w.input)
        if got is not None and want is not None and got not in want:
            out.append(Problem("type", f"{w.src} -> {w.dst}", f"{w.dst} expects {want!r} but {w.src} produces {got!r}"))
    state = {}      # id -> 1 on the stack, 2 finished

    def walk(nid, stack):
        state[nid] = 1
        for w in doc.wires:
            if w.src == nid:
                if state.get(w.dst) == 1:
                    cycle = stack[stack.index(w.dst):] + [w.dst]
                    out.append(Problem("cycle", w.dst, " -> ".join(cycle)))
                elif w.dst not in state:
                    walk(w.dst, stack + [w.dst])
        state[nid] = 2

    for n in doc.nodes:
        if n.id not in state:
            walk(n.id, [n.id])
    for n in doc.nodes:
        tool = tools.get(n.tool)
        if n.tool == VIDEO_TOOL or is_selector(tool):
            continue
        for name in [INPUT] if tool is None else frame_inputs(tool):
            if doc.source(n.id, name) is None and name not in optional(tool):
                out.append(Problem("unfed", n.id, f"{n.id} has no input" if name == INPUT else f"{n.id}'s {name} is unfed"))
    return out
