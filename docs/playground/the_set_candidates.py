"""A mock-up of the list of configured videos and regions, to click through: the folders as a tree
beside a table of the chosen folder's folders and videos by region. The footage is made up, no
file is read and nothing is walked; what is held is read a few videos a tick and a walk is a
timer, so a row's state comes in as it would from a thread. `--grab <folder>` writes pictures of
it there and opens no window.
"""
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from PySide6.QtCore import QAbstractItemModel, QAbstractTableModel, QEvent, QModelIndex, QObject, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (QApplication, QComboBox, QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton, QSplitter,
                               QStyledItemDelegate, QTableView, QTreeView, QVBoxLayout, QWidget)

from sieve_player import theme

STATES = ("held", "part", "cannot", "unknown", "none")   # a region's, in the order a folder's bar stacks them
NODE, BAR = Qt.UserRole, Qt.UserRole + 1
READ_MS, READ_BATCH = 50, 30    # what is held is read of this many videos a tick
WALK_MS, WALK_STEP = 40, 0.07
COLUMNS = ["", "", "held", "", "a walk of it"]
NAME, HAS, DRAWN, HELD, NOTE = range(5)


class Region:
    kids = ()

    def __init__(self, video, row, name, truth, frac=0.0, why=""):
        self.parent, self.row, self.name, self.truth, self.frac, self.why, self.walking = video, row, name, truth, frac, why, False

    @property
    def state(self):
        return "part" if self.walking else self.truth if self.parent.read else "unknown"


class Video:
    def __init__(self, folder, name, cannot=""):
        self.parent, self.name, self.cannot, self.read, self.kids, self.row = folder, name, cannot, bool(cannot), [], 0


class Folder:
    def __init__(self, parent, name):
        self.parent, self.name, self.folders, self.videos, self.row, self._counts, self._named = parent, name, [], [], 0, None, None

    @property
    def kids(self):
        return self.folders + self.videos

    def counts(self):
        """Regions by state under this folder, with "videos" and "cannot videos"."""
        if self._counts is None:
            c = Counter()
            for f in self.folders:
                c.update(f.counts())
            for v in self.videos:
                c["videos"] += 1
                if v.cannot:
                    c["cannot videos"] += 1
                c.update(r.state for r in v.kids)
            self._counts = c
        return self._counts

    def by_region(self):
        """{a region's name: its states under this folder}, in the order the names are met."""
        if self._named is None:
            named = {}
            for f in self.folders:
                for name, c in f.by_region().items():
                    named.setdefault(name, Counter()).update(c)
            for v in self.videos:
                for r in v.kids:
                    named.setdefault(r.name, Counter())[r.state] += 1
            self._named = named
        return self._named


def videos_under(node):
    if isinstance(node, Video):
        yield node
    elif isinstance(node, Folder):
        yield from node.videos
        for f in node.folders:
            yield from videos_under(f)


def regions_under(node):
    if isinstance(node, Region):
        yield node
    else:
        for v in videos_under(node):
            yield from v.kids


def path(node):
    names = []
    while node is not None:
        names.append(node.name)
        node = node.parent
    return "/".join(reversed(names))


def made_up(levels=2, regions=0):
    """A selector's matches as D:/BeeAnnex has them: a hive, a folder a half day, a video every four
    minutes. `levels` of 3 puts a folder a week between the two and a second hive, not walked,
    beside the first; `regions` gives every video that many, and 0 the four or five of a comb."""
    rng = random.Random(7)
    top = Folder(None, "BeeAnnex")

    def under(parent, name):
        folder = Folder(parent, name)
        folder.row = len(parent.folders)
        parent.folders.append(folder)
        return folder

    for h, letter in enumerate("BC" if levels > 2 else "B"):
        hive = under(top, letter)
        for d in range(15):
            if levels > 2 and d % 5 == 0:
                week = under(hive, f"2025-01 week {d // 5 + 1}")
            for half in ("AM", "PM"):
                day = f"202501{d + 1:02d}"
                folder = under(week if levels > 2 else hive, day + half)
                names = ([f"frame-{k + 1:02d}" for k in range(regions)] if regions
                         else ["entrance", "comb-left", "comb-right", "feeder"] + ["annex"] * (d >= 10))
                for i in range(180):
                    minute = i * 4 + (720 if half == "PM" else 0)
                    name = f"{letter}-{day}-{minute // 60:02d}{minute % 60:02d}09-7.mp4"
                    v = Video(folder, name, f"comb geometry: {name[:-4]}-geometry.json matched nothing" if rng.random() < 0.02 else "")
                    v.row = len(folder.videos)
                    folder.videos.append(v)
                    done = h == 0 and (d < 6 or (d == 6 and (half == "AM" or i < 70)))
                    for k, region in enumerate(() if v.cannot else names):
                        if done and rng.random() < 0.01:
                            v.kids.append(Region(v, k, region, "none", why=f"not walked: the decoder raised at row {rng.randrange(200, 14000):,}"))
                        elif h == 0 and d == 6 and half == "PM" and i == 70:
                            v.kids.append(Region(v, k, region, ("held", "part", "none", "none")[min(k, 3)], 0.4 if k == 1 else float(k == 0)))
                        else:
                            v.kids.append(Region(v, k, region, "held" if done else "none", float(done)))
    return top


class Sim(QObject):
    """The made-up set, what is shown, what is read of it so far and the walk under way."""
    changed = Signal()

    def __init__(self, top):
        super().__init__()
        self.top = top
        self.videos = list(videos_under(self.top))
        self.shown, self.region, self.scope, self.prefer = (None, None), None, self.top, self.top
        self._next, self._todo, self.at = 0, None, None
        self.reader, self.walker = QTimer(self), QTimer(self)
        self.reader.timeout.connect(self._read)
        self.walker.timeout.connect(self._walk)
        self.reader.start(READ_MS)

    def touch(self, video):
        node = video.parent
        while node is not None:
            node._counts = node._named = None
            node = node.parent

    def _read(self):
        """Reads what is held of the next videos, those under the folder last looked at first."""
        batch = [v for v in videos_under(self.prefer) if not v.read][:READ_BATCH]
        while len(batch) < READ_BATCH and self._next < len(self.videos):
            if not self.videos[self._next].read and self.videos[self._next] not in batch:
                batch.append(self.videos[self._next])
            self._next += 1
        if not batch:
            self.reader.stop()
        for v in batch:
            v.read = True
            self.touch(v)
        self.changed.emit()

    def read_all(self):
        for v in self.videos:
            v.read = True
            self.touch(v)

    def show(self, video, name=None):
        """`video` is the one shown, at the region `name`, or with none the region last shown where it has it."""
        self.region = name or self.region
        region = next((r for r in video.kids if r.name == self.region), video.kids[0] if video.kids else None)
        self.shown, self.prefer = (video, region), video.parent
        self.changed.emit()

    def walk(self, scope):
        self._todo = (r for r in regions_under(scope) if r.truth in ("none", "part"))
        self.walker.start(WALK_MS)

    def stop(self):
        self.walker.stop()
        if self.at is not None:
            self.at.walking, self.at.truth = False, "part" if self.at.frac else "none"
            self.touch(self.at.parent)
        self._todo = self.at = None
        self.changed.emit()

    def _walk(self):
        if self.at is None:
            self.at = next(self._todo, None)
            if self.at is None:
                return self.stop()
            self.at.walking, self.at.parent.read, self.at.why = True, True, ""
        self.at.frac = min(1.0, self.at.frac + WALK_STEP)
        if self.at.frac >= 1.0:
            self.at.walking, self.at.truth = False, "held"
            self.touch(self.at.parent)
            self.at = None
        else:
            self.touch(self.at.parent)
        self.changed.emit()


def texts(node, sim):
    """(name, what it has, what is held of it, what a walk of it does) as a row is worded."""
    if isinstance(node, Folder):
        c = node.counts()
        n = sum(c[s] for s in STATES)
        has = (f"{len(node.folders)} folders \u00b7 " if node.folders else "") + f"{c['videos']:,} videos \u00b7 {n:,} regions"
        held = f"{c['held']:,} of {n:,}" + (" \u00b7 reading" if c["unknown"] else "")
        note = ", ".join(([f"{c['cannot videos']} video{'s' * (c['cannot videos'] != 1)} cannot be walked"] if c["cannot videos"] else [])
                         + (["walking"] if sim.at is not None and any(r is sim.at for r in regions_under(node)) else [])) or (
            "nothing to walk" if n and c["held"] == n else "can run")
        return node.name, has, held, note
    if isinstance(node, Video):
        if node.cannot:
            return node.name, "", "", f"cannot: {node.cannot}"
        got = Counter(r.state for r in node.kids)
        whys = [r.why for r in node.kids if r.why]
        return (node.name, f"{len(node.kids)} regions", f"{got['held']} of {len(node.kids)}" if node.read else "\u2026",
                "walking" if got["part"] and sim.at is not None and sim.at.parent is node else whys[0] if whys
                else "\u2026" if not node.read else "nothing to walk" if got["held"] == len(node.kids) else "can run")
    state = node.state
    held = {"held": "all", "none": "none", "unknown": "\u2026"}.get(state) or f"{node.frac:.0%}"
    return (node.name + ("  \u00b7  shown" if node is sim.shown[1] else ""), "", held,
            "walking" if node.walking else node.why or {"held": "nothing to walk", "unknown": "\u2026"}.get(state, "can run"))


def ink(node, column, text, sim):
    if column == NAME:
        if node is sim.shown[1] or (node is sim.shown[0] and not node.kids):
            return theme.ACCENT
        return theme.qgray(theme.HEAD if isinstance(node, Folder) else theme.INK)
    if column == NOTE and text.startswith(("cannot", "not walked")) or " cannot" in text:
        return theme.LEVEL
    if column == HELD and text == "all":
        return theme.GATE
    return theme.qgray(theme.INK_2)


FILL = {"held": theme.GATE, "part": theme.ACCENT, "cannot": theme.LEVEL}


def draw_bar(p, rect, node, shown=None):
    """A folder as one bar stacked by its regions' states, a video as a cell a region, a region as its own."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setPen(Qt.NoPen)
    track, hatch = theme.qgray(theme.layer(3) + 14), QBrush(theme.qgray(theme.INK_2), Qt.BDiagPattern)
    y, h = rect.center().y() - 2.5, 6.0
    if isinstance(node, (Folder, Counter)):
        c = node.counts() if isinstance(node, Folder) else node
        n = sum(c[s] for s in STATES) or 1
        whole = QRectF(rect.left(), y, rect.width(), h)
        clip = QPainterPath()
        clip.addRoundedRect(whole, 3, 3)
        p.setClipPath(clip, Qt.IntersectClip)
        p.fillRect(whole, track)
        x = whole.left()
        for s in STATES[:4]:
            w = max(2.0, whole.width() * c[s] / n) if c[s] else 0.0
            p.fillRect(QRectF(x, y, w, h), hatch if s == "unknown" else FILL[s])
            x += w
    else:
        cells = [node] if isinstance(node, Region) else node.kids
        gap = 3.0
        w = (rect.width() - gap * (len(cells) - 1)) / max(len(cells), 1)
        for i, r in enumerate(cells):
            cell = QRectF(rect.left() + i * (w + gap), y, w, h)
            p.setBrush(track)
            p.drawRoundedRect(cell, 3, 3)
            if r.state == "unknown":
                p.setBrush(hatch)
                p.drawRoundedRect(cell, 3, 3)
            elif r.state in FILL:
                fill = QRectF(cell)
                fill.setWidth(max(h, w * (r.frac if r.state == "part" else 1.0)))
                p.setBrush(FILL[r.state])
                p.drawRoundedRect(fill, 3, 3)
            if r is shown:
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(theme.ACCENT, 1))
                p.drawRoundedRect(cell.adjusted(-2.5, -2.5, 2.5, 2.5), 4, 4)
                p.setPen(Qt.NoPen)
    p.restore()


class Bar(QStyledItemDelegate):
    def __init__(self, sim, parent):
        super().__init__(parent)
        self.sim = sim

    def paint(self, p, option, index):
        super().paint(p, option, index)
        node = index.data(BAR)
        if node is not None:
            inset = 8 if option.rect.width() > 60 else 3
            draw_bar(p, option.rect.adjusted(inset, 0, -inset, 0), node, self.sim.shown[1])


class Tree(QAbstractItemModel):
    """The set as folders, their videos and their regions; folders alone with `folders_only`."""

    def __init__(self, sim, folders_only=False):
        super().__init__()
        self.sim, self.folders_only = sim, folders_only

    def kids(self, node):
        if isinstance(node, Folder):
            return node.folders if self.folders_only else node.kids
        return node.kids

    def index_of(self, node):
        return QModelIndex() if node is self.sim.top else self.createIndex(node.row + self._before(node), 0, node)

    def _before(self, node):
        return len(node.parent.folders) if isinstance(node, Video) else 0

    def node(self, index):
        return index.internalPointer() if index.isValid() else self.sim.top

    def index(self, row, column, parent=QModelIndex()):
        kids = self.kids(self.node(parent))
        return self.createIndex(row, column, kids[row]) if 0 <= row < len(kids) else QModelIndex()

    def parent(self, index):
        up = self.node(index).parent if index.isValid() else None
        return QModelIndex() if up is None else self.index_of(up)

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.column() > 0 else len(self.kids(self.node(parent)))

    def columnCount(self, parent=QModelIndex()):
        return len(COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        return COLUMNS[section] if orientation == Qt.Horizontal and role == Qt.DisplayRole else None

    def data(self, index, role=Qt.DisplayRole):
        node, column = self.node(index), index.column()
        if role == NODE:
            return node
        if role == BAR:
            return node if column == DRAWN and not getattr(node, "cannot", "") else None
        if column == DRAWN:
            return None
        text = texts(node, self.sim)[column - (column > DRAWN)]
        if role == Qt.DisplayRole:
            return text
        if role == Qt.ForegroundRole:
            return ink(node, column, text, self.sim)
        return None


class View(QTreeView):
    """A tree whose branch marks are drawn in the theme's ink."""

    def __init__(self, model, sim, widths):
        super().__init__()
        self.setModel(model)
        self.setItemDelegate(Bar(sim, self))
        self.setUniformRowHeights(True)
        self.setAllColumnsShowFocus(True)
        self.header().setSectionsMovable(False)
        self.header().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for column, width in enumerate(widths):
            self.setColumnWidth(column, width)
        sim.changed.connect(self.viewport().update)

    def drawBranches(self, p, rect, index):
        if not self.rootIsDecorated() or not self.model().hasChildren(index):
            return
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(theme.qgray(theme.INK_2))
        x, y = rect.right() - self.indentation() / 2, rect.center().y() + 0.5
        p.drawPolygon(QPolygonF([QRectF(x - 4, y - 2, 0, 0).topLeft(), QRectF(x + 4, y - 2, 0, 0).topLeft(), QRectF(x, y + 3, 0, 0).topLeft()]
                                if self.isExpanded(index) else
                                [QRectF(x - 2, y - 4, 0, 0).topLeft(), QRectF(x - 2, y + 4, 0, 0).topLeft(), QRectF(x + 3, y, 0, 0).topLeft()]))
        p.restore()


def chosen(sim, node):
    """A row chosen: a region or a video is shown, and it is what Walk walks."""
    sim.scope = node
    if isinstance(node, Region):
        sim.show(node.parent, node.name)
    elif isinstance(node, Video):
        sim.show(node)
    else:
        sim.prefer = node
        sim.changed.emit()


class VideosTable(QAbstractTableModel):
    """A folder's own folders and then its own videos, a row each, a column a region any video
    under it has: a video's cell is its region, a folder's that region summed over the folder."""

    def __init__(self, sim):
        super().__init__()
        self.sim, self.videos, self.names = sim, [], []

    def of(self, folder):
        self.beginResetModel()
        self.folder, self.videos = folder, folder.kids
        self.names = list(folder.by_region())
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.videos)

    def columnCount(self, parent=QModelIndex()):
        return len(self.names) + 2

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation != Qt.Horizontal or role not in (Qt.DisplayRole, Qt.ToolTipRole):
            return None
        return ["folder or video", *self.names, "a walk of it"][section]

    def region(self, index):
        """What the cell at `index` is of: a video's Region, a folder's Counter of that region's states, None for neither."""
        v, column = self.videos[index.row()], index.column()
        if not 0 < column <= len(self.names):
            return None
        if isinstance(v, Folder):
            return v.by_region().get(self.names[column - 1])
        return next((r for r in v.kids if r.name == self.names[column - 1]), None)

    def data(self, index, role=Qt.DisplayRole):
        v, column = self.videos[index.row()], index.column()
        region = self.region(index)
        if role == NODE:
            return region if isinstance(region, Region) else v
        if role == BAR:
            return region
        if 0 < column <= len(self.names):
            if region is None and role == Qt.DisplayRole:
                return "\u2014"
            if role == Qt.TextAlignmentRole:
                return int(Qt.AlignCenter)
            return theme.qgray(theme.INK_2 - 40) if role == Qt.ForegroundRole else None
        name, has, _, note = texts(v, self.sim)
        text = v.name if column == 0 else f"{v.counts()['videos']:,} videos \u00b7 {note.replace(' be walked', '')}" if isinstance(v, Folder) else note
        if role == Qt.DisplayRole:
            return text
        if role == Qt.ForegroundRole:
            return ink(v, NAME if column == 0 else NOTE, text, self.sim)
        return None


NAME_W, NOTE_MIN = 230, 190
REGION_MIN, REGION_MAX = 26, 110    # a region's column, px
SLANT_UNDER, SLANT_H = 84, 86       # a column narrower than the first has its name slanted, in a header this tall


class Slanted(QHeaderView):
    """A table's header whose sections in `slanted` draw their names rising to the right, so a
    column narrower than its name still says it."""

    def __init__(self, parent):
        super().__init__(Qt.Horizontal, parent)
        self.slanted = range(0)

    def paintSection(self, p, rect, section):
        if section not in self.slanted:
            return super().paintSection(p, rect, section)
        p.save()
        p.setClipping(False)
        p.setPen(theme.qgray(theme.layer(1) + theme.LINE_LIFT))
        p.drawLine(rect.bottomLeft(), rect.bottomRight())
        p.setPen(theme.qgray(theme.INK_2))
        p.translate(rect.center().x() + 2, rect.bottom() - 8)
        p.rotate(-52)
        p.drawText(0, 0, str(self.model().headerData(section, Qt.Horizontal)))
        p.restore()


class FoldersAndTable(QWidget):
    """The folders as a tree on the left, the chosen folder's folders and videos by region on the right."""

    def __init__(self, sim):
        super().__init__()
        self.sim = sim
        self.folders = Tree(sim, folders_only=True)
        self.tree = View(self.folders, sim, widths=(170, 0, 110, 150))
        self.tree.setColumnHidden(HAS, True)
        self.tree.setColumnHidden(NOTE, True)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tree.expandToDepth(0)
        self.said = QLabel()
        self.said.setProperty("role", "readout")
        self.videos = VideosTable(sim)
        self.table = QTableView()
        self.table.setModel(self.videos)
        self.table.setItemDelegate(Bar(sim, self.table))
        self.table.setShowGrid(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(theme.ROW_H + 6)
        self.table.setHorizontalHeader(Slanted(self.table))
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignBottom)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setMinimumSectionSize(REGION_MIN)
        self.table.setHorizontalScrollMode(QTableView.ScrollPerPixel)
        self.table.activated.connect(lambda index: self._into(self.videos.videos[index.row()]))
        self.table.setSelectionMode(QTableView.SingleSelection)
        right = QWidget()
        lay = QVBoxLayout(right)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(theme.GAP)
        lay.addWidget(self.said)
        lay.addWidget(self.table)
        split = QSplitter(Qt.Horizontal)
        split.addWidget(self.tree)
        split.addWidget(right)
        split.setSizes([420, 900])
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(split)
        self.tree.selectionModel().currentChanged.connect(lambda now, _: now.isValid() and self.open(self.folders.node(now)))
        self.table.selectionModel().currentChanged.connect(self._cell)
        sim.changed.connect(self._say)
        sim.changed.connect(self.table.viewport().update)
        self.table.viewport().installEventFilter(self)
        self.open(sim.top.folders[0].folders[0])

    def open(self, folder):
        self.videos.of(folder)
        self._fit()
        chosen(self.sim, folder)

    def eventFilter(self, on, e):
        if on is self.table.viewport() and e.type() == QEvent.Resize and e.size().width() != e.oldSize().width():
            QTimer.singleShot(0, self._fit)     # after the resize: a width set within it is laid out against the old one
        return False

    def _fit(self):
        """The region columns share what the name and the note leave, each between REGION_MIN
        and REGION_MAX wide; where they are too narrow for their names the names are slanted."""
        n = len(self.videos.names)
        room = self.table.viewport().width() - NAME_W - NOTE_MIN
        width = max(REGION_MIN, min(REGION_MAX, room // n)) if n else REGION_MAX
        head = self.table.horizontalHeader()
        head.slanted = range(1, n + 1) if width < SLANT_UNDER else range(0)
        head.setFixedHeight(SLANT_H if head.slanted else theme.ROW_H + 8)
        self.table.setColumnWidth(0, NAME_W)
        for column in range(n):
            self.table.setColumnWidth(column + 1, width)

    def _into(self, node):
        """A folder's row double clicked or entered: it is the folder chosen on the left."""
        if isinstance(node, Folder):
            index = self.folders.index_of(node)
            self.tree.expand(index.parent())
            self.tree.setCurrentIndex(index)

    def _cell(self, now, _):
        if now.isValid():
            region = self.videos.region(now)
            chosen(self.sim, region if isinstance(region, Region) else self.videos.videos[now.row()])

    def _say(self):
        _, has, held, note = texts(self.videos.folder, self.sim)
        self.said.setText(f"{path(self.videos.folder)}   \u00b7   {has}   \u00b7   {held} held   \u00b7   {note}")


def sheet():
    l1, l2, l3 = (theme.gray(theme.layer(d)) for d in (1, 2, 3))
    return theme.sheet() + f"""
    QTreeView, QTableView {{ background: {l1}; border: none; border-radius: {theme.RADIUS}px; outline: none; padding: 4px; }}
    QTreeView::item, QTableView::item {{ padding: 4px 8px; border: none; }}
    QTreeView::item:hover, QTableView::item:hover {{ background: {l2}; }}
    QTreeView::item:selected, QTableView::item:selected {{ background: {l3}; }}
    QTableCornerButton::section {{ background: transparent; }}
    QPushButton {{ background: {l1}; padding: 0px 12px; min-height: {theme.ROW_H}px; }}
    QComboBox {{ background: {l1}; min-height: {theme.ROW_H}px; min-width: 150px; }}
    """


class Candidates(QDialog):
    LEVELS = {"folders 2 deep": 2, "folders 3 deep": 3}
    REGIONS = {"4 or 5 regions a video": 0, "16 regions a video": 16, "40 regions a video": 40}

    def __init__(self, levels=2, regions=0):
        super().__init__()
        self.setWindowTitle("Configured videos and regions: a mock-up over made-up footage")
        self.setStyleSheet(sheet())
        self.setWindowFlags(Qt.Window | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint)
        self.sim = self.both = None
        top = QHBoxLayout()
        top.setSpacing(theme.GAP)
        top.addStretch(1)
        self.made = QLabel()
        self.made.setProperty("role", "readout")
        top.addWidget(self.made)
        self.levels, self.regions = QComboBox(), QComboBox()
        for box, choices, now in ((self.levels, self.LEVELS, levels), (self.regions, self.REGIONS, regions)):
            box.addItems(list(choices))
            box.setCurrentIndex(max(0, list(choices.values()).index(now) if now in choices.values() else 0))
            box.currentIndexChanged.connect(lambda _: self._make())
            top.addWidget(box)
        self.status = QLabel()
        self.status.setProperty("role", "readout")
        self.walk_scope, self.walk_all = QPushButton(), QPushButton("Walk All")
        self.walk_scope.clicked.connect(lambda: self.sim.stop() if self.sim.walker.isActive() else self.sim.walk(self.sim.scope))
        self.walk_all.clicked.connect(lambda: self.sim.walk(self.sim.top))
        foot = QHBoxLayout()
        foot.setSpacing(theme.GAP)
        foot.addWidget(self.status, 1)
        foot.addWidget(self.walk_scope)
        foot.addWidget(self.walk_all)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(theme.PAD, theme.PAD, theme.PAD, theme.PAD)
        lay.setSpacing(theme.GAP)
        lay.addLayout(top)
        lay.addLayout(foot)
        self.resize(1320, 760)
        self._make()

    def _make(self):
        """The made-up set the two boxes say and the list over it, in place of those there were."""
        if self.sim is not None:
            self.sim.reader.stop()
            self.sim.walker.stop()
            self.layout().removeWidget(self.both)
            self.both.deleteLater()
        self.sim = Sim(made_up(self.LEVELS[self.levels.currentText()], self.REGIONS[self.regions.currentText()]))
        self.both = FoldersAndTable(self.sim)
        self.layout().insertWidget(1, self.both, 1)
        self.made.setText(f"made-up footage: {len(self.sim.videos):,} videos")
        self.sim.changed.connect(self._say)
        self._say()

    def _say(self):
        sim, walking = self.sim, self.sim.walker.isActive()
        video, region = sim.shown
        said = [f"shown: {path(video)}" + (f" \u00b7 {region.name}" if region else "")] if video else ["nothing shown; choose a video or a region"]
        if sim.at is not None:
            said.append(f"walking {sim.at.parent.name} \u00b7 {sim.at.name}: {sim.at.frac:.0%}")
        self.status.setText("      ".join(said))
        name = sim.scope.name if len(sim.scope.name) < 30 else sim.scope.name[:28] + "\u2026"
        self.walk_scope.setText("Stop" if walking else f"Walk {name}")
        self.walk_all.setEnabled(not walking)


def grab(folder, levels, regions):
    """Writes the window as two pictures into `folder`, the set read and one region shown: a folder of videos, and the folder above it."""
    win = Candidates(levels, regions)
    sim = win.sim
    sim.reader.stop()
    sim.read_all()
    part = next(r for r in regions_under(sim.top) if r.truth == "part")
    day = part.parent.parent
    sim.show(part.parent, part.name)
    win.show()
    for name, folder_shown in (("videos", day), ("folders", day.parent)):
        win.both._into(folder_shown)
        if folder_shown is day:
            win.both.table.scrollTo(win.both.videos.index(64, 0), QTableView.PositionAtTop)
        QApplication.processEvents()
        win.grab().save(os.path.join(folder, f"the-set-{name}.png"))


if __name__ == "__main__":
    import argparse

    said = argparse.ArgumentParser(description=__doc__)
    said.add_argument("--levels", type=int, default=2, help="folders deep under the selector's own: 2, or 3 for a folder a week and a second hive")
    said.add_argument("--regions", type=int, default=0, help="regions a video; 0 for the four or five of a comb")
    said.add_argument("--grab", metavar="FOLDER")
    args = said.parse_args()
    grabbing = args.grab is not None
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen" if grabbing else "windows:fontengine=freetype" if sys.platform == "win32" else "")
    if not os.environ["QT_QPA_PLATFORM"]:
        del os.environ["QT_QPA_PLATFORM"]
    app = QApplication(sys.argv)
    theme.install_font(app)
    if grabbing:
        grab(args.grab, args.levels, args.regions)
        sys.exit(0)
    win = Candidates(args.levels, args.regions)
    win.show()
    theme.paint_caption(win)
    sys.exit(app.exec())
