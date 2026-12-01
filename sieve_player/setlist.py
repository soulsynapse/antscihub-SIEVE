"""The list of a document's configured set: its folders as a tree beside a table of the chosen
folder's folders and videos by region. `TheSet` is what a stating.Stating keeps arranged as
folders, with what is chosen, shown and walked, and no Qt; `SetList` is the dialog over it,
which steps the Stating on a timer while it is shown and asks its window, by signals, to show
one of the set or to walk some of it. It reads no file of its own.
"""
import os
import time
from collections import Counter
from contextlib import contextmanager

from PySide6.QtCore import QAbstractItemModel, QAbstractTableModel, QEvent, QModelIndex, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QHeaderView, QLabel, QPushButton, QSplitter, QStyledItemDelegate, QTableView,
                               QTreeView, QVBoxLayout, QWidget)

from . import theme

STATES = ("held", "part", "cannot", "unknown", "none")   # a region's, in the order a folder's bar stacks them
NODE, BAR = Qt.UserRole, Qt.UserRole + 1
TURN_S = 0.012      # how long a turn of the timer steps the Stating before the window draws again


class Folder:
    def __init__(self, parent, name, path):
        self.parent, self.name, self.path, self.folders, self.videos, self.row = parent, name, path, [], [], 0
        self.counts = self.named = None


class Video:
    def __init__(self, folder, path):
        self.parent, self.path, self.name, self.row = folder, path, os.path.basename(path) if path else "no video", len(folder.videos)
        self.counts = self.named = None


def name_of(each):
    """The region `each` is of its video, as a column is headed: the values it has chosen."""
    return " · ".join(str(value) if param == "choice" else f"{param} {value}" for _, param, value in each.chosen)


def _same(path):
    return os.path.normcase(os.path.abspath(path)) if path else path


class TheSet:
    """The configured set the Stating `stating` keeps, as folders under the one all its videos
    share, each with its videos, a video's regions being its Eaches. `chosen` is the Folder,
    Video or Each last chosen, `shown` the Each the player shows, `at` the one a walk is at and
    `at_frac` how far, and `told` an Each to why the last walk did not walk it."""

    def __init__(self, stating):
        self.stating, self.top, self._videos, self._listed = stating, Folder(None, "", ""), {}, None
        self.chosen, self.shown, self.region, self.at, self.at_frac, self.told = None, None, None, None, 0.0, {}
        self.arrange()

    def arrange(self):
        """The folders made again where the Stating listed other videos; whether they were."""
        if self.stating.videos is None or self._listed == self.stating.listed:
            return False
        self._listed, self._videos = self.stating.listed, {}
        folders = [os.path.dirname(os.path.abspath(v)) if v else "" for v in self.stating.videos]
        try:
            root = os.path.commonpath([f for f in folders if f]) if any(folders) else ""
        except ValueError:      # on more than one drive
            root = ""
        self.top, made = Folder(None, root, root), {}
        for video, folder in zip(self.stating.videos, folders):
            at, path = self.top, root
            for part in (os.path.relpath(folder, root) if root and folder else folder).split(os.sep):
                if part in (".", ""):
                    continue
                path = os.path.join(path, part) if path else part + os.sep * part.endswith(":")
                if path not in made:
                    made[path] = Folder(at, part, path)
                    made[path].row = len(at.folders)
                    at.folders.append(made[path])
                at = made[path]
            at.videos.append(Video(at, video))
            self._videos[_same(video)] = at.videos[-1]
        self.chosen = made.get(self.chosen.path, self.top) if isinstance(self.chosen, Folder) else self.top
        return True

    def folder(self, path):
        """The Folder at `path`, the top with none there."""
        stack = [self.top]
        while stack:
            f = stack.pop()
            if f.path == path:
                return f
            stack += f.folders
        return self.top

    def video(self, path):
        return self._videos.get(_same(path))

    def eaches(self, video):
        """The regions of `video`, None while its files are not read and [] where it cannot be walked."""
        eaches = self.stating.eaches.get(video.path)
        return eaches if eaches is None else [e for e in eaches if not e.cannot]

    def cannot(self, video):
        eaches = self.stating.eaches.get(video.path)
        return eaches[0].cannot if eaches else ""

    def state(self, each):
        if each == self.at:
            return "part"
        said = self.stating.stated.get(each)
        if said is None:
            return "unknown"
        if said.cannot:
            return "cannot"
        return "held" if said.of and said.held == said.of else "part" if said.held else "none"

    def frac(self, each):
        if each == self.at:
            return self.at_frac
        said = self.stating.stated.get(each)
        return said.held / said.of if said is not None and said.of else 0.0

    def touch(self, path):
        """What is said of the video at `path` moved: it is counted again, and each folder over it
        that was counted has what the video's counts moved by, no other video looked at."""
        video = self.video(path)
        if video is None:
            return
        was, was_named = video.counts, video.named
        video.counts = video.named = None
        if was is None:
            return
        now = self.counts(video)
        folder = video.parent
        while folder is not None and folder.counts is not None:
            folder.counts.subtract(was)
            folder.counts.update(now)
            for name, n in was_named.items():
                folder.named[name].subtract(n)
            for name, n in video.named.items():
                folder.named.setdefault(name, Counter()).update(n)
            for name in [name for name in was_named if not +folder.named[name]]:
                del folder.named[name]
            folder = folder.parent

    def walk_at(self, each, frac=0.0):
        """A walk is at `each`, `frac` through it, or at none: the video it was at and the one it is at are counted again."""
        was, self.at, self.at_frac = self.at, each, frac
        for e in (was, each):
            if e is not None:
                self.touch(e.video)

    def counts(self, node):
        """The regions under `node`, a Folder or a Video, by state, with "videos", those "unread"
        whose files are not read, "to read" with anything not yet said, "cannot videos" not
        walked at all and "clips" a walk writes a file of first."""
        if isinstance(node, Video):
            if node.counts is None:
                c, named, eaches = Counter(videos=1), {}, self.stating.eaches.get(node.path)
                if eaches is None:
                    c["unread"] = c["to read"] = 1
                elif eaches[0].cannot:
                    c["cannot videos"] = 1
                else:
                    c.update(self.state(e) for e in eaches)
                    c["to read"] = int(c["unknown"] > 0)
                    c["clips"] = int(any(self.stating.stated[e].lacks for e in eaches if e in self.stating.stated))
                    for e in self.eaches(node):
                        named.setdefault(name_of(e), Counter())[self.state(e)] += 1
                node.counts, node.named = c, named
            return node.counts
        if node.counts is None:
            c, named = Counter(), {}
            for f in node.folders:
                c.update(self.counts(f))
                for name, n in f.named.items():
                    named.setdefault(name, Counter()).update(n)
            for v in node.videos:
                c.update(self.counts(v))
                for name, n in v.named.items():
                    named.setdefault(name, Counter()).update(n)
            node.counts, node.named = c, named
        return node.counts

    def by_region(self, folder):
        """{a region's name: its states under `folder`}, in the order the names are met."""
        self.counts(folder)
        return folder.named

    def videos_under(self, node):
        if isinstance(node, Video):
            yield node.path
        else:
            for v in node.videos:
                yield v.path
            for f in node.folders:
                yield from self.videos_under(f)

    def choose(self, node):
        """`node` is chosen, and is what a walk of what is chosen walks: a Folder, a Video chosen
        by its name, or an Each, a cell. Returns the Each to show: the cell's; of a video, its
        region of the name last chosen by a cell where it has one and else its first; None of a
        folder, of a video with no region read, and of one that cannot be walked."""
        self.chosen = node
        if isinstance(node, Folder):
            return None
        if isinstance(node, Video):
            eaches = self.eaches(node) or []
            each = next((e for e in eaches if name_of(e) == self.region), eaches[0] if eaches else None)
        else:
            each, self.region = node, name_of(node)
        said = self.stating.stated.get(each)
        return None if each is None or (said is not None and said.cannot) else each

    def only(self, node=None):
        """What configured.the_set's `only` is for a walk of `node`, of what is chosen with none: None for all of the set."""
        node = self.chosen if node is None else node
        if isinstance(node, Folder):
            return None if node is self.top else {"under": node.path}
        if isinstance(node, Video):
            return {"video": node.path}
        return {"video": node.video, "chosen": [list(c) for c in node.chosen]}

    def each_of(self, of):
        """The Each a line of a walk names by `of`, its video and "<node> <param>" to a value; None where it is not read."""
        video = self.video(str(of.get("video")))
        return next((e for e in (self.eaches(video) or ()) if all(of.get(f"{nid} {param}") == value for nid, param, value in e.chosen)), None) if video else None

    def said(self, node):
        """(the name, what is held, what a walk does) of a Folder or a Video as a row words it."""
        c = self.counts(node)
        n = sum(c[s] for s in STATES)
        if isinstance(node, Folder):
            held = f"{c['held']:,} of {n:,} held" + (f" · {c['to read']:,} to read" if c["to read"] else "")
            note = (f"{c['cannot videos']:,} video{'s' * (c['cannot videos'] != 1)} cannot be walked" if c["cannot videos"]
                    else "" if c["to read"] else "nothing to walk" if n and c["held"] == n else "can run")
            return node.name, held, note
        if c["cannot videos"]:
            return node.name, "", f"cannot: {self.cannot(node)}"
        if c["unread"]:
            return node.name, "…", "…"
        eaches = self.eaches(node)
        whys = ([f"cannot: {self.stating.stated[e].cannot}" for e in eaches if e in self.stating.stated and self.stating.stated[e].cannot]
                + [f"not walked: {self.told[e]}" for e in eaches if e in self.told])
        notes = [self.stating.stated[e].note for e in eaches if e in self.stating.stated and self.stating.stated[e].note]
        return (node.name, f"{c['held']} of {n}",
                "walking" if self.at in eaches else whys[0] if whys else "…" if c["unknown"] else notes[0] if notes
                else "nothing to walk" if c["held"] == n else "can run")


def is_red(text):
    return text.startswith(("cannot", "not walked")) or " cannot" in text


FILL = {"held": theme.GATE, "part": theme.ACCENT, "cannot": theme.LEVEL}


def draw_bar(p, rect, of):
    """A Counter of regions by state as one stacked bar; (state, how far, whether shown) as a region's own."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setPen(Qt.NoPen)
    track, hatch = theme.qgray(theme.layer(3) + 14), QBrush(theme.qgray(theme.INK_2), Qt.BDiagPattern)
    y, h = rect.center().y() - 2.5, 6.0
    if isinstance(of, Counter):
        c = Counter(of)
        c["unknown"] += c["unread"]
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
        state, frac, shown = of
        cell = QRectF(rect.left(), y, rect.width(), h)
        p.setBrush(track)
        p.drawRoundedRect(cell, 3, 3)
        if state == "unknown":
            p.setBrush(hatch)
            p.drawRoundedRect(cell, 3, 3)
        elif state in FILL:
            fill = QRectF(cell)
            fill.setWidth(max(h, cell.width() * (frac if state == "part" else 1.0)))
            p.setBrush(FILL[state])
            p.drawRoundedRect(fill, 3, 3)
        if shown:
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(theme.ACCENT, 1))
            p.drawRoundedRect(cell.adjusted(-2.5, -2.5, 2.5, 2.5), 4, 4)
    p.restore()


class Bar(QStyledItemDelegate):
    def paint(self, p, option, index):
        super().paint(p, option, index)
        of = index.data(BAR)
        if of is not None:
            inset = 8 if option.rect.width() > 60 else 3
            draw_bar(p, option.rect.adjusted(inset, 0, -inset, 0), of)


class Folders(QAbstractItemModel):
    """The folders of a TheSet as a tree, the folder over them all its one first row: a name, a bar of the regions under it and that as a count."""
    HEADS = ["folder", "", "regions", ""]

    def __init__(self, the_set):
        super().__init__()
        self.set = the_set

    def index_of(self, folder):
        return self.createIndex(0 if folder.parent is None else folder.row, 0, folder)

    def node(self, index):
        return index.internalPointer() if index.isValid() else self.set.top

    def _under(self, parent):
        return parent.internalPointer().folders if parent.isValid() else [self.set.top]

    def index(self, row, column, parent=QModelIndex()):
        kids = self._under(parent)
        return self.createIndex(row, column, kids[row]) if 0 <= row < len(kids) else QModelIndex()

    def parent(self, index):
        up = self.node(index).parent if index.isValid() else None
        return QModelIndex() if up is None else self.index_of(up)

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.column() > 0 else len(self._under(parent))

    def columnCount(self, parent=QModelIndex()):
        return len(self.HEADS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        return self.HEADS[section] if orientation == Qt.Horizontal and role == Qt.DisplayRole else None

    def data(self, index, role=Qt.DisplayRole):
        folder, column = self.node(index), index.column()
        if role == NODE:
            return folder
        if role == BAR:
            return self.set.counts(folder) if column == 1 else None
        if column == 1:
            return None
        name, held, note = self.set.said(folder)
        if role in (Qt.DisplayRole, Qt.ToolTipRole):
            cannot = self.set.counts(folder)["cannot videos"]
            if role == Qt.ToolTipRole:
                return folder.path if column == 0 else note if column == 3 else None
            return (name, None, held, f"{cannot:,} cannot" if cannot else "")[column]
        if role == Qt.ForegroundRole:
            return theme.qgray(theme.HEAD) if column == 0 else theme.LEVEL if column == 3 else theme.qgray(theme.INK_2)
        return None


class FolderTree(QTreeView):
    """A tree whose branch marks are drawn in the theme's ink."""

    def drawBranches(self, p, rect, index):
        if not self.model().hasChildren(index):
            return
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.NoPen)
        p.setBrush(theme.qgray(theme.INK_2))
        x, y = rect.right() - self.indentation() / 2, rect.center().y() + 0.5
        p.drawPolygon(QPolygonF([QPointF(x - 4, y - 2), QPointF(x + 4, y - 2), QPointF(x, y + 3)] if self.isExpanded(index)
                                else [QPointF(x - 2, y - 4), QPointF(x - 2, y + 4), QPointF(x + 3, y)]))
        p.restore()


class VideosTable(QAbstractTableModel):
    """A folder's own folders and then its own videos, a row each, and a column a region any
    video under it has: a video's cell is that region of it, a folder's that region over every
    video under it."""

    def __init__(self, the_set):
        super().__init__()
        self.set, self.folder, self.rows, self.names = the_set, the_set.top, [], []
        self.of(the_set.top)

    def of(self, folder):
        self.beginResetModel()
        self.folder, self.rows, self.names = folder, folder.folders + folder.videos, list(self.set.by_region(folder))
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return len(self.names) + 2

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation != Qt.Horizontal or role not in (Qt.DisplayRole, Qt.ToolTipRole):
            return None
        return ["folder or video", *(name or "the video" for name in self.names), "a walk of it"][section]

    def region(self, index):
        """What the cell at `index` is of: a video's Each, a folder's Counter of that region's states, None for neither."""
        node, column = self.rows[index.row()], index.column()
        if not 0 < column <= len(self.names):
            return None
        if isinstance(node, Folder):
            return self.set.by_region(node).get(self.names[column - 1])
        return next((e for e in self.set.eaches(node) or () if name_of(e) == self.names[column - 1]), None)

    def data(self, index, role=Qt.DisplayRole):
        node, column = self.rows[index.row()], index.column()
        region = self.region(index)
        if role == NODE:
            return node if region is None or isinstance(region, Counter) else region
        if role == BAR:
            return region if region is None or isinstance(region, Counter) else (self.set.state(region), self.set.frac(region), region == self.set.shown)
        if 0 < column <= len(self.names):
            if role == Qt.DisplayRole:
                return "—" if region is None and not isinstance(node, Folder) and self.set.eaches(node) else None
            if role == Qt.TextAlignmentRole:
                return int(Qt.AlignCenter)
            return theme.qgray(theme.INK_2 - 40) if role == Qt.ForegroundRole else None
        name, held, note = self.set.said(node)
        text = name if column == 0 else f"{held} · {note}" if isinstance(node, Folder) and note else held if isinstance(node, Folder) else note
        if role == Qt.DisplayRole:
            return text
        if role == Qt.ToolTipRole:
            return node.path if column == 0 else text
        if role == Qt.ForegroundRole:
            if column == 0:
                shown = self.set.shown is not None and isinstance(node, Video) and _same(self.set.shown.video) == _same(node.path)
                return theme.ACCENT if shown else theme.qgray(theme.HEAD if isinstance(node, Folder) else theme.INK)
            return theme.LEVEL if is_red(note) else theme.qgray(theme.INK_2)
        return None


class Videos(QTableView):
    """A table whose first column is drawn again over its left edge, so a row's name stays in
    view however far its other columns are scrolled."""

    def __init__(self):
        super().__init__()
        self.frozen = QTableView(self)
        self.frozen.setObjectName("frozen")
        self.frozen.setFocusPolicy(Qt.NoFocus)
        self.horizontalHeader().sectionResized.connect(lambda *_: self.place())
        for view in (self, self.frozen):
            view.setShowGrid(False)
            view.verticalHeader().hide()
            view.verticalHeader().setDefaultSectionSize(theme.ROW_H + 6)
            view.setSelectionMode(QTableView.SingleSelection)
            view.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignBottom)
        self.frozen.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.frozen.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.frozen.horizontalHeader().setStretchLastSection(True)
        self.frozen.activated.connect(self.activated)
        self.verticalScrollBar().valueChanged.connect(self.frozen.verticalScrollBar().setValue)
        self.frozen.verticalScrollBar().valueChanged.connect(self.verticalScrollBar().setValue)
        self.frozen.verticalScrollBar().rangeChanged.connect(lambda *_: self.frozen.verticalScrollBar().setValue(self.verticalScrollBar().value()))

    def setModel(self, model):
        super().setModel(model)
        self.frozen.setModel(model)
        self.frozen.setSelectionModel(self.selectionModel())
        model.modelReset.connect(self.place)
        self.place()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.place()

    def place(self):
        """The first column drawn over is put where the table now has it."""
        for column in range(1, self.model().columnCount() if self.model() is not None else 0):
            self.frozen.setColumnHidden(column, True)
        head = self.horizontalHeader().height()
        self.frozen.horizontalHeader().setFixedHeight(head)
        self.frozen.setGeometry(self.viewport().x(), self.viewport().y() - head, self.columnWidth(0), self.viewport().height() + head)
        self.frozen.verticalScrollBar().setValue(self.verticalScrollBar().value())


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


def sheet():
    l1, l2, l3 = (theme.gray(theme.layer(d)) for d in (1, 2, 3))
    return f"""
    QTreeView, QTableView {{ background: {l1}; border: none; border-radius: {theme.RADIUS}px; outline: none; padding: 4px; }}
    QTreeView::item, QTableView::item {{ padding: 4px 8px; border: none; }}
    QTreeView::item:hover, QTableView::item:hover {{ background: {l2}; }}
    QTreeView::item:selected, QTableView::item:selected {{ background: {l3}; }}
    QTableCornerButton::section {{ background: transparent; }}
    QTableView#frozen {{ padding: 0px; border-radius: 0px; }}
    QScrollBar:horizontal {{ height: 8px; margin: 0; background: transparent; }}
    QScrollBar::handle:horizontal {{ background: {theme.gray(theme.layer(1) + theme.LINE_LIFT)}; border-radius: 4px; min-width: 24px; }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
    QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}
    """


class SetList(QDialog):
    """The dialog. `of` hands it the Stating it lists and steps, `wake` says that Stating has
    work again, `show_shown` which of the set the player shows, and `walk_said` what a walk of
    the set said. It emits `shows` with the Each a choice asks to be shown, `walks` with
    configured.the_set's `only` for a walk asked for, None for all, `stops` for the walk under
    way, `owns` for the document's own to be shown, `again` for all of it to be read from
    nothing, and `looked` when it is come back to."""
    shows, walks, stops, owns, again, looked = Signal(object), Signal(object), Signal(), Signal(), Signal(), Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configured videos and regions")
        self.setWindowFlags(Qt.Window | Qt.WindowMinMaxButtonsHint | Qt.WindowCloseButtonHint)
        self.setStyleSheet(sheet())
        self.set = self.folders = self.videos = None
        self._jump = False      # the cell of what the player shows is still to be made current
        self.walking, self._wanted, self._waits = False, None, None
        self._shows = (None, None)      # show_shown's, kept for a video read after it
        self.tree, self.table = FolderTree(), Videos()
        self.tree.setItemDelegate(Bar(self.tree))
        self.tree.setUniformRowHeights(True)
        self.tree.setAllColumnsShowFocus(True)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tree.header().setSectionsMovable(False)
        self.tree.header().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.tree.header().setStretchLastSection(True)
        self.table.setItemDelegate(Bar(self.table))
        self.table.setHorizontalHeader(Slanted(self.table))
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignBottom)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setMinimumSectionSize(REGION_MIN)
        self.table.setHorizontalScrollMode(QTableView.ScrollPerPixel)
        self.table.setToolTip("A cell chosen, by a click or the arrow keys, is the video and region shown; the document is not changed")
        self.table.activated.connect(lambda index: self._into(self.videos.rows[index.row()]))
        for watched in (self.table.viewport(), self.tree.viewport(), self.table, self.tree):
            watched.installEventFilter(self)
        self.said, self.clips, self.status = QLabel(), QLabel(), QLabel()
        for label in (self.said, self.clips, self.status):
            label.setProperty("role", "readout")
        self.clips.hide()
        own, again = QPushButton("Show the Document's Own"), QPushButton("Rebuild List…")
        again.setToolTip("Forgets what the list has of every video and works it all out again from the files. No result is touched.")
        self.walk_chosen, self.walk_all = QPushButton(), QPushButton("Walk All")
        own.clicked.connect(self.owns)
        again.clicked.connect(self.again)
        self.walk_all.clicked.connect(lambda: self.stops.emit() if self.walking else self.walks.emit(None))
        self.walk_chosen.clicked.connect(lambda: self.walks.emit(self.set.only()))
        right = QWidget()
        lay = QVBoxLayout(right)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(theme.GAP)
        lay.addWidget(self.said)
        lay.addWidget(self.table)
        split = QSplitter(Qt.Horizontal)
        split.addWidget(self.tree)
        split.addWidget(right)
        split.setSizes([470, 850])
        foot = QHBoxLayout()
        foot.setSpacing(theme.GAP)
        foot.addWidget(own)
        self.pace, self.all_left = QLabel(), QLabel()
        for label in (self.pace, self.all_left):
            label.setProperty("role", "readout")
        foot.addWidget(self.status, 1)
        foot.addWidget(self.pace)
        foot.addWidget(self.all_left)
        foot.addWidget(again)
        foot.addWidget(self.walk_chosen)
        foot.addWidget(self.walk_all)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(theme.PAD, theme.PAD, theme.PAD, theme.PAD)
        outer.setSpacing(theme.GAP)
        outer.addWidget(split, 1)
        outer.addWidget(self.clips)
        outer.addLayout(foot)
        self.timer = QTimer(self)
        self.timer.setInterval(0)
        self.timer.timeout.connect(self.turn)
        self.resize(1320, 760)

    def of(self, stating):
        """`stating` is what is listed from here on, the folder chosen kept where it still has it."""
        was = self.set
        self.set = TheSet(stating)
        if was is not None:
            self.set.region, self.set.shown, self.set.told = was.region, was.shown, was.told
            self.set.chosen = self.set.folder(self.videos.folder.path)
        self._models()
        self.wake()

    def _models(self):
        self.folders, self.videos = Folders(self.set), VideosTable(self.set)
        self.tree.setModel(self.folders)
        self.table.setModel(self.videos)
        for column, width in enumerate((170, 80, 140)):
            self.tree.setColumnWidth(column, width)
        self.tree.expandToDepth(0)
        self.tree.selectionModel().currentChanged.connect(lambda now, _: now.isValid() and self.open(self.folders.node(now)))
        self.table.selectionModel().currentChanged.connect(self._cell)
        self.open(self.set.chosen if isinstance(self.set.chosen, Folder) else self.set.top)

    def wake(self):
        if self.isVisible() and self.set is not None:
            self.timer.start()

    def showEvent(self, e):
        super().showEvent(e)
        self.wake()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()

    def event(self, e):
        if e.type() == QEvent.WindowActivate:
            self.looked.emit()
        return super().event(e)

    def eventFilter(self, on, e):
        if on is self.table.viewport() and e.type() == QEvent.Resize and e.size().width() != e.oldSize().width():
            QTimer.singleShot(0, self._fit)     # after the resize: a width set within it is laid out against the old one
        elif on in (self.tree, self.table) and e.type() == QEvent.FocusIn and not on.currentIndex().isValid():
            with self._quietly(on):     # a view given the focus makes its first row current: no folder or video was chosen by that
                on.event(e)
                on.setCurrentIndex(QModelIndex())
            return True
        return False

    @contextmanager
    def _quietly(self, view):
        """Within it, what becomes current in `view` is told to nothing."""
        was = view.selectionModel().blockSignals(True)
        try:
            yield
        finally:
            view.selectionModel().blockSignals(was)

    def turn(self):
        """Steps the Stating for TURN_S or until it has nothing left, and draws what moved."""
        until, listed = time.perf_counter() + TURN_S, False
        while True:
            of = self.set.stating.step()
            if of is None:
                self.timer.stop()
                break
            if of is True:
                listed |= self.set.arrange()
            else:
                self.set.touch(of)
                if self._shows[0] and _same(of) == _same(self._shows[0]):     # the video shown, read since it was marked
                    self._mark()
                if self._waits is not None and _same(of) == _same(self._waits.path) and self.set.eaches(self._waits) is not None:
                    self._chosen(self._waits)
            if time.perf_counter() >= until:
                break
        if listed:
            self._models()
        self._go()
        self.drawn()

    def drawn(self):
        """What the list says is drawn again; the table's columns made again where the open folder has other regions."""
        if self.set is None:
            return
        if list(self.set.by_region(self.videos.folder)) != self.videos.names:
            at = self.table.currentIndex()
            row, name = at.row(), self.videos.names[at.column() - 1] if at.column() > 0 else None
            self.videos.of(self.videos.folder)
            self._fit()
            if row >= 0 and (name is None or name in self.videos.names):     # the cell chosen is still chosen under the columns made again
                with self._quietly(self.table):
                    self.table.setCurrentIndex(self.videos.index(row, 0 if name is None else self.videos.names.index(name) + 1))
        self.tree.viewport().update()
        self.table.viewport().update()
        self._say()

    def open(self, folder):
        """`folder` is the one the table is of, and its videos are read before the rest."""
        self.videos.of(folder)
        self._fit()
        self.set.choose(folder)
        self.set.stating.want(list(self.set.videos_under(folder)))
        self.wake()
        self._say()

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
        self.table.place()

    def _into(self, node):
        """A folder's row double clicked or entered: it is the folder chosen on the left."""
        if isinstance(node, Folder):
            index = self.folders.index_of(node)
            self.tree.expand(index.parent())
            self.tree.setCurrentIndex(index)

    def _cell(self, now, _):
        if now.isValid():
            self._jump = False
            self._chosen(now.data(NODE))

    def _chosen(self, node):
        each = self.set.choose(node)
        self._waits = node if isinstance(node, Video) and self.set.eaches(node) is None else None
        if self._waits is not None:
            self.set.stating.want([node.path])
            self.wake()
        if each is not None and each != self.set.shown:
            self.shows.emit(each)
        self._say()

    def show_shown(self, video, has):
        """The player shows the video at `video` with the params `has(each)` is true of: that Each is marked."""
        self._shows = (video, has)
        self._mark()
        self.drawn()

    def go_to_shown(self):
        """The video the player shows is made current, its folder the one open, as soon as the
        videos are listed, and it is read before the rest; once read, the cell of the Each shown
        is. Nothing is shown by it that was not, and a cell chosen meanwhile is left chosen."""
        self._jump = True
        self._go()

    def _go(self):
        node = self.set.video(self._shows[0]) if self._jump and self.set is not None and self.videos is not None and self._shows[0] else None
        read = node is not None and self.set.eaches(node) is not None
        if node is None or (self._jump == "placed" and not read):
            return
        after = False if read else "placed"
        if self.videos.folder is not node.parent:
            self._into(node.parent)
        if self.videos.folder is not node.parent:
            self.open(node.parent)
        self._jump = after
        if not read:
            self.set.stating.want([node.path, *self.set.videos_under(node.parent)])      # ahead of its folder's others
            self.wake()
        else:
            self._mark()
        self.drawn()
        if node not in self.videos.rows:
            return
        each = self.set.shown
        name = name_of(each) if each is not None else None
        index = self.videos.index(self.videos.rows.index(node), self.videos.names.index(name) + 1 if name in self.videos.names else 0)
        with self._quietly(self.table):
            self.table.setCurrentIndex(index)
        self.table.scrollTo(index)
        if each is not None:
            self.set.choose(each)
            self._say()

    def _mark(self):
        video, has = self._shows
        node = self.set.video(video) if video else None
        self.set.shown = next((e for e in (self.set.eaches(node) or ()) if has(e)), None) if node is not None else None

    def walk_said(self, of=None, done=0, total=0, why=None):
        """A walk is at the one of the set `of` names, `done` of `total` through it, or with
        `why` did not walk it; with no `of` it is at none. `of` is as TheSet.each_of takes it."""
        each = self.set.each_of(of) if of else None
        if why is not None and each is not None:
            self.set.told[each] = why
            each = None
        self.set.walk_at(each, done / total if total else 0.0)
        if of:
            self.set.touch(str(of.get("video")))
        self.drawn()

    def moved(self, video):
        """What is said of the video at `video`, and of no other, is worked out again from its files."""
        node = self.set.video(video)
        if node is not None:
            self.set.stating.moved(node.path)
            self.wake()

    def show_pace(self, this, every, how):
        """At the foot, right: `this`, how fast the walk goes and when the one it is at is done; `every`, when all asked for is, which says `how` it was reckoned where the pointer rests on it."""
        self.pace.setText(this)
        self.all_left.setText(every or ("all …" if how else ""))
        self.all_left.setToolTip(how)

    def set_walking(self, on):
        """A walk of the set is under way, or none is; one begun forgets why the last did not walk what it did not."""
        if on and not self.walking:
            self.set.told = {}
        self.walking = on
        self.set.walk_at(None)
        self.drawn()

    def _say(self):
        s = self.set
        c = s.counts(self.videos.folder)
        _, held, note = s.said(self.videos.folder)
        self.said.setText(f"{self.videos.folder.path}   ·   {c['videos']:,} videos   ·   regions: {held}" + (f"   ·   {note}" if note else ""))
        chosen = s.chosen if s.chosen is not None else s.top
        name = chosen.name if isinstance(chosen, (Folder, Video)) else f"{os.path.basename(chosen.video)} · {name_of(chosen) or 'the video'}"
        self.walk_chosen.setText("Walk " + (name if len(name) < 34 else name[:16] + "…" + name[-16:]))
        self.walk_chosen.setEnabled(not self.walking and chosen is not s.top)
        self.walk_all.setText("Stop" if self.walking else "Walk All")
        said = []
        for label, node in (("Walk All", s.top), (self.walk_chosen.text(), None if chosen is s.top else chosen)):
            if node is None:
                continue
            if isinstance(node, (Folder, Video)):
                k = s.counts(node)
                clips, videos, to_read = k["clips"], k["videos"], k["to read"]
            else:
                stated = s.stating.stated.get(node)
                clips, videos, to_read = int(bool(stated and stated.lacks)), 1, int(stated is None)
            if clips:
                said.append(f"{label} writes clips first, of {clips:,} of the {videos:,} video{'s' * (videos != 1)} it walks"
                            + (f" ({to_read:,} yet to be read)" if to_read else ""))
        self.clips.setText(";   ".join(said))
        self.clips.setVisible(bool(said))
