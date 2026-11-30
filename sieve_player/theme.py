"""The design language: dark first, four grays, forms as tables.

Ground is a dark gray and everything sits on it. Each surface layered on top is one STEP lighter;
nothing is inset past layer 3, so there are exactly four grays. A form is a table: descriptions
left-aligned in one column sized to the widest, every control one width and one height in the
next. Editable controls are wells the ground shows through; measured results are flat fields
lifted above their surface, so depth alone says what can be touched, but for a slider's value, a
well only under the pointer or the caret. Section names are the only white; inside a section there
is one ink and a dimmer one for readouts, and on a card's head a badge's colour and a dim close mark.
"""
from __future__ import annotations

import ctypes
import sys
import zlib
from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetrics, QPainter, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QAbstractButton, QAbstractSpinBox, QApplication, QComboBox, QFrame, QGridLayout,
                               QHBoxLayout, QLabel, QSplitter, QSplitterHandle,
                               QLineEdit, QPushButton, QVBoxLayout, QWidget)

GROUND = 31        # ground gray, 0-255
STEP = 9           # how much lighter each layer is
MAX_DEPTH = 3      # layers above ground
LABEL_MIN = 40     # a form's description column is its widest label, clamped to these, px
LABEL_MAX = 160
CONTROL_W = 160    # every control in a form, px
WIDE_W = 328       # a wide measured field, px: two controls and the gap between, for a file name
ROW_H = 22         # every form row and every control in it, px
PAD = 8            # inset per layer, px
GAP = 8            # between blocks inside a layer, px
ROW_GAP = 2        # between rows of a form, px
HEAD_GAP = 14      # below a section name, px; the room that makes it read as a title
RADIUS = 4
HEAD = 255         # section names, the only pure white on screen
INK = 200          # everything inside a section: descriptions and values alike
INK_2 = 140        # tertiary: readouts, a slider's filled groove, a grip's dots, an unchecked glyph
INK_ALPHA = 110    # a pinned node's line in the plot and the strip, of 255; the selection is in colour
SHUT_ALPHA = 45    # that line over the rows its own band shuts out
FADED_ALPHA = 18   # that line while a handle of the selection's is held
FIELD_ALPHA = 0.55 # a pinned field under the selection's lines, of 1
FADED_FIELD = 0.1  # that field while a handle is held
LINE_LIFT = 20     # a layer's hairline edge is this much lighter than the layer
MEASURED_LIFT = 18 # a measured result is a flat field this much lighter than the surface it sits on
HOVER_LIFT = 4     # a node or a drawn control under the pointer is this much lighter, its edge brightened to match
HOVER_EDGE = 125   # QColor.lighter() factor for that edge, percent
FONT_PX = 12       # integer logical pixels, so glyphs sit on the grid under display scaling; see _size
FONT_WEIGHT = 500  # regular Inter reads thin on dark; 500 fills the stroke without reading bold
HINTING = 3        # QFont.HintingPreference: full. DirectWrite ignores it; see play()
VALUE_W = 36       # a slider's mono value field
GLYPH = 16         # a line icon beside 12px text, px
GLYPH_STROKE = 2.25  # Tabler ships 2, which reads thin at GLYPH; widened at render, never in the files
CLOSE_CELLS = 5    # a CloseMark's x, cells across; odd, so its two strokes share one centre cell
CLOSE_INSET = 4    # that x from the top and the right of its button, cells
CLOSE_SIDE = CLOSE_CELLS + 2 * CLOSE_INSET   # its button, px: the x and its inset again on the far side, at one cell a px
CLOSE_INK = 100    # the x at rest: there for a pointer that looks for it, no part of the card's reading
BADGE_H = 18       # a badge beside a layer's name, px
BADGE_PAD = 6      # its text from its left and right edge, px
BADGE_GAP = 10     # between a layer's name, each badge and a corner, px
BADGE_FILL = 38    # a badge's wash of its own colour, of 255
BADGE_INK = 200    # its text in that colour, of 255
ACCENT = QColor(88, 146, 255)   # what is viewed: the loop window, a wire, a checked box
SERIES = QColor(100, 232, 204)  # a trace's series: v2's plot accent
GATE = QColor(104, 240, 130)    # the gate, and a detector trace's series: v2's detection green
OVERLAY = QColor(254, 163, 49)  # the overlay flag: a stop near the hot end of HEAT, which the overlay is drawn in
DRAWN = QColor(80, 220, 120)    # the draw flag: the green tools/_draw.py draws in unless told another
HEAT = ((48, 18, 59), (69, 91, 205), (62, 155, 254), (24, 214, 203), (72, 248, 130), (164, 252, 60),
        (226, 220, 56), (254, 163, 49), (239, 89, 17), (194, 36, 3), (122, 4, 3))  # v2's cold-to-hot ramp, RGB
HEAT_ALPHA = 0.6                # v2's overlay opacity, at full heat; a cold pixel is clear
RED = QColor(232, 72, 72)       # an input nothing feeds, a wire whose types no longer fit
GATED = QColor(96, 210, 120, 72)  # GATE as a trace's wash over its gated rows
LEVEL = QColor(240, 110, 100)   # a trace's handles: v2's band color, softer than RED, which is an error
EXCLUDED = QColor(0, 0, 0, 72)  # the values a trace's band shuts out
HELD = {"KB": GATE, "MB": QColor(245, 204, 72), "GB": RED, "TB": RED}   # a size's badge by its unit; one in bytes is a badge's own gray
DENSITY = ((32, 110, 138), (70, 180, 200), (190, 240, 248))   # a density's ramp above its field: v2's cyan, never HEAT, which is a value not a count
TYPE_HUES = {"bgr": 30, "gray": 165, "mask": 210, "path": 275}   # a connector's hue per product type; a type not here is hashed
TYPE_SV = (150, 225)            # every connector's saturation and value, so the hue alone says the type; a cut's spans on the strip share it
MONO = ["Cascadia Mono", "Consolas", "Menlo", "DejaVu Sans Mono", "monospace"]
FAMILIES = ["Inter", "Segoe UI Variable Text", "Segoe UI", "SF Pro Text", "Helvetica Neue", "Helvetica", "Arial"]
HERE = Path(__file__).parent
FONTS, GLYPHS = HERE / "fonts", HERE / "glyphs"   # bundled, so Mac and Windows render alike


def hashed_hue(name: str) -> int:
    """A hue for `name`, the same in every session, out of the red and the accent bands so it
    never reads as a mark."""
    h = zlib.crc32(name.encode()) % 240
    return 35 + h if h < 160 else 255 + (h - 160)


def gray(v: int) -> str:
    v = max(0, min(255, v))
    return f"rgb({v},{v},{v})"


def qgray(v: int, alpha: int = 255) -> QColor:
    v = max(0, min(255, v))
    return QColor(v, v, v, alpha)


def layer(depth: int) -> int:
    return GROUND + STEP * depth


@lru_cache(maxsize=None)
def glyph(name: str, ink: int, size: int = GLYPH, ratio: float = 1.0) -> QPixmap:
    """GLYPHS/<name>.svg drawn in the gray `ink` at `size` px, for a screen of pixel `ratio`. The
    files keep Tabler's `currentColor`, and a line glyph its 2-unit stroke; both are set here."""
    src = (GLYPHS / f"{name}.svg").read_text(encoding="utf-8")
    src = src.replace("currentColor", qgray(ink).name()).replace('stroke-width="2"', f'stroke-width="{GLYPH_STROKE}"')
    pm = QPixmap(round(size * ratio), round(size * ratio))
    pm.setDevicePixelRatio(ratio)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    QSvgRenderer(src.encode()).render(p, QRectF(0, 0, size, size))
    p.end()
    return pm


def install_font(app: QApplication) -> str:
    """Bundled faces first, then the first family the platform has; returns what was chosen."""
    for ttf in sorted(FONTS.glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(ttf))
    have = set(QFontDatabase.families())
    family = next((f for f in FAMILIES if f in have), app.font().family())
    app.setFont(ui_font(family))
    return family


def _size(font: QFont) -> QFont:
    # FONT_PX as points at Qt's 96 logical dpi: the same pixels, and the font keeps a point size,
    # which Qt's combo popup asks the app font for and warns about when it is -1
    font.setPointSizeF(FONT_PX * 72 / 96)
    return font


def ui_font(family: str | None = None) -> QFont:
    font = _size(QFont(family or QApplication.font().family()))
    font.setWeight(QFont.Weight(FONT_WEIGHT))
    font.setHintingPreference(QFont.HintingPreference(HINTING))
    return font


def mono_font() -> QFont:
    font = _size(QFont())
    font.setFamilies(MONO)
    font.setHintingPreference(QFont.HintingPreference(HINTING))
    return font


def paint_caption(w: QWidget) -> None:
    """Windows 11: the title bar takes the ground gray too. Elsewhere, or on failure, a no-op."""
    if sys.platform != "win32":
        return
    try:
        hwnd = int(w.winId())
        dwm = ctypes.windll.dwmapi
        colorref = ctypes.c_int((GROUND << 16) | (GROUND << 8) | GROUND)
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(colorref), 4)   # DWMWA_CAPTION_COLOR
        text = ctypes.c_int((INK << 16) | (INK << 8) | INK)
        dwm.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(text), 4)       # DWMWA_TEXT_COLOR
    except (AttributeError, OSError):
        pass


def sheet() -> str:
    """The application stylesheet. Controls are wells: the ground shows through them at every depth."""
    ctl = GROUND
    return f"""
    QWidget {{ color: {gray(INK)}; }}
    QMainWindow, QMainWindow > QWidget, QDialog {{ background: {gray(GROUND)}; }}
    QDialog QPushButton {{ background: {gray(layer(1))}; padding: 0px 12px; min-height: {ROW_H}px; }}
    QTreeWidget {{ background: {gray(layer(1))}; border: none; border-radius: {RADIUS}px; outline: none; padding: 4px; }}
    QTreeWidget::item {{ padding: 4px 8px; border: none; }}
    QTreeWidget::item:hover {{ background: {gray(layer(2))}; }}
    QTreeWidget::item:selected {{ background: {gray(layer(3))}; }}
    QHeaderView {{ background: transparent; }}
    QTreeWidget QProgressBar {{ background: {gray(layer(3))}; border: none; border-radius: 3px; max-height: 6px; min-height: 6px; }}
    QTreeWidget QProgressBar::chunk {{ background: {GATE.name()}; border-radius: 3px; }}
    QTreeWidget QProgressBar[walking="true"]::chunk {{ background: {ACCENT.name()}; }}
    QHeaderView::section {{ background: transparent; color: {gray(INK_2)}; border: none;
                            border-bottom: 1px solid {gray(layer(1) + LINE_LIFT)}; padding: 4px 8px; }}
    QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QSplitter::handle {{ background: {gray(GROUND)}; }}
    QMenuBar {{ background: {gray(GROUND)}; padding: 2px {PAD}px 0px {PAD}px; }}
    QMenuBar::item {{ background: transparent; padding: 2px 8px; border-radius: {RADIUS}px; }}
    QMenuBar::item:selected, QMenuBar::item:pressed {{ background: {gray(layer(1))}; color: {gray(HEAD)}; }}
    QMenu {{ background: {gray(layer(2))}; border: 1px solid {gray(layer(2) + LINE_LIFT)}; border-radius: {RADIUS}px; padding: 4px; min-width: {CONTROL_W + 40}px; }}
    QMenu::item {{ padding: 3px 8px; border-radius: {RADIUS}px; }}
    QMenu::item:selected {{ background: {gray(layer(3))}; }}
    QMenu::item:disabled {{ color: {gray(INK_2 - 50)}; }}
    QMenu::separator {{ height: 1px; background: {gray(layer(2) + LINE_LIFT)}; margin: 4px 8px; }}
    QMenu::right-arrow {{ image: url("{(GLYPHS / 'chevron.svg').as_posix()}"); width: 14px; height: 14px; margin-right: 6px; }}
    QLabel[role="desc"] {{ color: {gray(INK)}; }}
    QLabel[role="name"] {{ color: {gray(HEAD)}; }}
    QLabel[role="readout"] {{ color: {gray(INK_2)}; }}
    QLabel[role="measured"] {{ border: none; border-radius: {RADIUS}px; padding: 0px 6px;
                               background: {gray(layer(1) + MEASURED_LIFT)}; }}
    """ + "".join(
        f'Layer[depth="{d}"] QLabel[role="measured"] {{ background: {gray(layer(d) + MEASURED_LIFT)}; }} '
        for d in range(MAX_DEPTH + 1)   # deepest rule last, so the nearest layer wins
    ) + f"""
    QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit, QPushButton {{
        background: {gray(ctl)};
        border: none;
        border-radius: {RADIUS}px;
        padding: 0px 6px;
    }}
    QLineEdit[role="value"] {{ background: transparent; padding: 0px; }}
    QLineEdit[role="value"]:hover, QLineEdit[role="value"]:focus {{ background: {gray(ctl)}; }}
    QListWidget {{ background: {gray(ctl)}; border: none; border-radius: {RADIUS}px; outline: none; padding: 2px; }}
    QListWidget::item {{ padding: 1px 4px; border-radius: {RADIUS}px; }}
    QListWidget::item:hover {{ background: {gray(layer(2))}; }}
    QListWidget::item:selected {{ background: {gray(layer(3))}; }}
    QPushButton:hover {{ background: {gray(layer(2))}; }}
    QPushButton:pressed {{ background: {gray(layer(3))}; }}
    QPushButton:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled {{ color: {gray(INK_2 - 50)}; }}
    QComboBox::drop-down {{ border: none; width: 18px; }}
    QSpinBox::up-button, QSpinBox::down-button,
    QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ subcontrol-origin: padding; width: 18px; border: none; }}
    QComboBox QAbstractItemView {{
        background: {gray(layer(2))};
        border: 1px solid {gray(layer(2) + LINE_LIFT)};
        selection-background-color: {gray(layer(3))};
        outline: none;
    }}
    QCheckBox::indicator {{
        width: 14px; height: 14px; border-radius: 3px;
        background: {gray(ctl)}; border: 1px solid {gray(layer(2) + LINE_LIFT)};
    }}
    QCheckBox::indicator:checked {{
        background: {ACCENT.name()}; border: 1px solid {ACCENT.name()};
        image: url("{(GLYPHS / 'check.svg').as_posix()}");
    }}
    QSlider::groove:horizontal {{
        height: 4px; border-radius: 2px; background: {gray(layer(MAX_DEPTH) + LINE_LIFT)};
    }}
    QSlider::sub-page:horizontal {{ height: 4px; border-radius: 2px; background: {gray(INK_2)}; }}
    QSlider::handle:horizontal {{
        width: 12px; height: 12px; margin: -4px 0; border-radius: 6px; background: {gray(INK)};
    }}
    QSlider::handle:horizontal:hover {{ background: {gray(HEAD)}; }}
    QScrollBar:vertical {{ width: 8px; margin: 0; background: transparent; }}
    QScrollBar::handle:vertical {{ background: {gray(layer(1) + LINE_LIFT)}; border-radius: 4px; min-height: 24px; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
    QToolTip {{ background: {gray(layer(2))}; color: {gray(INK)}; border: 1px solid {gray(layer(2) + LINE_LIFT)}; padding: 2px 6px; }}
    """


def round_menu(menu: QWidget) -> None:
    """Lets a QMenu's rounded corners show what is under them: the sheet rounds its panel, and a
    popup's own window is a square with the system's shadow until it is frameless and clear."""
    menu.setWindowFlags(menu.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
    menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)


def depth_of(w: QWidget) -> int:
    """The depth of the nearest Layer `w` sits in; 0 on the ground."""
    parent = w.parentWidget()
    while parent is not None:
        if isinstance(parent, Layer):
            return parent.depth
        parent = parent.parentWidget()
    return 0


def paint_hover(p: QPainter, w: QWidget) -> None:
    """A control's lift under the pointer, over the whole of `w`: the fill and edge of the layer `w`
    sits on, each lightened. `p` is left antialiased, with that edge's pen and that fill's brush."""
    base = layer(depth_of(w) + 1)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setPen(QPen(qgray(base + LINE_LIFT).lighter(HOVER_EDGE), 1))
    p.setBrush(qgray(base + HOVER_LIFT))
    p.drawRoundedRect(QRectF(w.rect()).adjusted(0.5, 0.5, -0.5, -0.5), RADIUS, RADIUS)


class GlyphButton(QAbstractButton):
    """A square the height of a form row with a line glyph centred, as the canvas's column draws its
    buttons: lifted under the pointer, dim when disabled. Named a second glyph, it is checkable and
    shows `on` while checked, `off` otherwise."""

    def __init__(self, off: str, on: str | None = None, tip: str = "", parent=None) -> None:
        super().__init__(parent)
        self.off, self.on = off, on
        self.setCheckable(on is not None)
        self.setFixedSize(ROW_H, ROW_H)
        self.setToolTip(tip)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event) -> None:
        del event
        p = QPainter(self)
        if self.underMouse() and self.isEnabled():
            paint_hover(p, self)
        name = self.on if self.isChecked() and self.on else self.off
        ink = INK_2 - 50 if not self.isEnabled() else INK if self.isChecked() or not self.isCheckable() else INK_2
        pm = glyph(name, ink, GLYPH, self.devicePixelRatioF())
        p.drawPixmap(QPointF((self.width() - GLYPH) / 2, (self.height() - GLYPH) / 2), pm)
        p.end()

    def event(self, e):
        if e.type() in (e.Type.HoverEnter, e.Type.HoverLeave):
            self.update()
        return super().event(e)


class CloseMark(QAbstractButton):
    """An x for a layer's top right corner, where `Layer.tuck_corner` keeps it: dim at rest, in ink
    under the pointer. The x is whole device pixels with no antialiasing, a cell the whole device
    pixels in a px, rounded down, set the same count of cells from the button's top as from its
    right; so it is sharp and on the corner's diagonal at any screen scale, and under CLOSE_CELLS px
    across on a fractional one, never over.

    It is the one mark drawn this way and at this size, for a settings card's corner alone. Any
    other glyph on a card is a GlyphButton's, at GLYPH, and a close elsewhere is not built from this."""

    def __init__(self, tip: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setFixedSize(CLOSE_SIDE, CLOSE_SIDE)
        self.setToolTip(tip)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event) -> None:
        del event
        p = QPainter(self)
        to_device = p.deviceTransform()
        corner, (to_px, _) = to_device.map(QPointF(self.width(), 0)), to_device.inverted()
        cell = max(1, int(self.devicePixelRatioF()))
        left = round(corner.x()) - (CLOSE_INSET + CLOSE_CELLS) * cell
        top = round(corner.y()) + CLOSE_INSET * cell
        ink = qgray(INK if self.underMouse() else CLOSE_INK)
        for i in range(CLOSE_CELLS):
            for j in {i, CLOSE_CELLS - 1 - i}:
                p.fillRect(to_px.mapRect(QRectF(left + j * cell, top + i * cell, cell, cell)), ink)
        p.end()

    def event(self, e):
        if e.type() in (e.Type.HoverEnter, e.Type.HoverLeave):
            self.update()
        return super().event(e)


class Badge(QWidget):
    """A figure beside a layer's name: mono text in one colour on a wash of it. It takes no room
    while it has no text."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._text, self._ink = "", qgray(INK_2)
        self.setFont(mono_font())
        self.hide()

    def say(self, text: str, ink: QColor | None = None, tip: str = "") -> None:
        """Shows `text` in `ink`, the readouts' gray with none, with `tip` under the pointer; "" hides it."""
        self._text, self._ink = text, qgray(INK_2) if ink is None else QColor(ink)
        self.setToolTip(tip)
        self.setVisible(bool(text))
        self.updateGeometry()
        self.update()

    def text(self) -> str:
        return self._text

    def sizeHint(self) -> QSize:
        return QSize(self.fontMetrics().horizontalAdvance(self._text) + 2 * BADGE_PAD, BADGE_H)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def paintEvent(self, event) -> None:
        del event
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        fill, ink = QColor(self._ink), QColor(self._ink)
        fill.setAlpha(BADGE_FILL)
        ink.setAlpha(BADGE_INK)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(fill)
        p.drawRoundedRect(QRectF(self.rect()), RADIUS, RADIUS)
        p.setPen(ink)
        p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self._text)
        p.end()


class Layer(QFrame):
    """A surface one step lighter than whatever it sits on, named in white if it has a name. A named
    layer's head is a row: the name left, what `add_badge` gives it straight after the name, and
    whatever `add_corner` gives it at the right."""

    def __init__(self, depth: int, name: str = "", parent=None) -> None:
        super().__init__(parent)
        self.depth = depth
        self.setProperty("depth", str(depth))
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(PAD, PAD, PAD, PAD)
        self.body.setSpacing(GAP)
        self.head = self.head_row = self._tucked = None
        if name:
            self.head = QLabel(name[0].upper() + name[1:])
            self.head.setProperty("role", "name")
            self.head_row = QHBoxLayout()
            self.head_row.setContentsMargins(0, 0, 0, 0)
            self.head_row.setSpacing(BADGE_GAP)
            self.head_row.addWidget(self.head)
            self.head_row.addStretch(1)
            self._badges = 0
            self.body.addLayout(self.head_row)
            self.body.addSpacing(max(0, HEAD_GAP - GAP))

    def add(self, w: QWidget, stretch: int = 0) -> None:
        self.body.addWidget(w, stretch)

    def tuck_corner(self, w: QWidget) -> None:
        """Keeps `w` in the layer's top right corner, flush with its edges and outside its layout:
        it takes no room, and a head long enough to reach it runs under it."""
        self._tucked = w
        w.setParent(self)
        w.raise_()
        self._place_tucked()

    def _place_tucked(self) -> None:
        self._tucked.move(self.width() - self._tucked.width(), 0)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._tucked is not None:
            self._place_tucked()

    def add_badge(self, w: QWidget) -> None:
        """Puts `w` after the name and the badges already there; the layer must have a name. The
        head is a badge's height from then on, so one appearing moves nothing under it."""
        self._badges += 1
        self.head_row.insertWidget(self._badges, w, 0, Qt.AlignmentFlag.AlignVCenter)
        self.head.setMinimumHeight(BADGE_H)

    def add_corner(self, w: QWidget) -> None:
        """Puts `w` at the right end of the head row; the layer must have a name."""
        self.head_row.addWidget(w, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

    def paintEvent(self, event) -> None:
        del event
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        box = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(qgray(layer(self.depth) + LINE_LIFT), 1) if self.depth else Qt.PenStyle.NoPen)
        p.setBrush(qgray(layer(self.depth)))
        p.drawRoundedRect(box, RADIUS, RADIUS)
        p.end()


class Grip(QSplitterHandle):
    """A splitter handle that says it can be dragged: five dots down its middle, tertiary ink,
    white under the pointer."""
    DOT, STEP = 2, 6   # a dot's diameter and the pitch between dots, px

    def __init__(self, orientation, parent) -> None:
        super().__init__(orientation, parent)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(qgray(HEAD if self.underMouse() else INK_2))
        cx, cy, r = self.width() / 2, self.height() / 2, self.DOT / 2
        for i in range(-2, 3):
            if self.orientation() == Qt.Orientation.Horizontal:
                p.drawEllipse(QPointF(cx, cy + i * self.STEP), r, r)
            else:
                p.drawEllipse(QPointF(cx + i * self.STEP, cy), r, r)
        p.end()

    def event(self, e):
        if e.type() in (e.Type.HoverEnter, e.Type.HoverLeave):
            self.update()
        return super().event(e)


class Splitter(QSplitter):
    """A QSplitter whose handles are Grips."""

    def createHandle(self) -> QSplitterHandle:
        return Grip(self.orientation(), self)


def label_col(texts: list[str]) -> int:
    """Wide enough for the widest description, so the control sits one gap from it."""
    metrics = QFontMetrics(ui_font())
    widest = max((metrics.horizontalAdvance(t) for t in texts), default=0)
    return max(LABEL_MIN, min(LABEL_MAX, widest + 2))


def desc_label(text: str) -> QLabel:
    lab = QLabel(text)
    lab.setProperty("role", "desc")
    lab.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    return lab


def readout(text: str = "", mono: bool = False, wrap: bool = True) -> QLabel:
    """A line in the dimmer ink: a path, a status, what the pipeline said."""
    lab = QLabel(text)
    lab.setProperty("role", "readout")
    if mono:
        lab.setFont(mono_font())
    lab.setWordWrap(wrap)
    lab.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return lab


def measured(text: str = "", wide: bool = False) -> QLabel:
    """A result the pipeline produced. Same slot as a control, flat and lighter, no edge, no hand
    cursor. `wide` is two controls' width, for a file name; the caller elides what is longer."""
    lab = QLabel(text)
    lab.setProperty("role", "measured")
    lab.setFont(mono_font())
    lab.setFixedHeight(ROW_H)
    if wide:
        lab.setMinimumWidth(CONTROL_W)
        lab.setMaximumWidth(WIDE_W)   # yields to the row when the column is narrow
    else:
        lab.setFixedWidth(CONTROL_W)
    lab.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    lab.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return lab


class Form(QWidget):
    """A table: descriptions in one left-aligned column, controls in the next. Rows may be added
    after construction; the description column is resized to the widest each time. A line is a
    row with no description, indented to the control column: a value that belongs to the row
    above, a path, a status."""

    def __init__(self, rows: list[tuple[str, QWidget]] = (), parent=None) -> None:
        super().__init__(parent)
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(GAP)
        self._grid.setVerticalSpacing(ROW_GAP)
        self._grid.setColumnStretch(2, 1)
        self._descs: list[QLabel] = []
        self.rows: list[tuple[QLabel | None, QWidget]] = []
        for desc, ctl in rows:
            self.add_row(desc, ctl)

    def add_line(self, w: QWidget) -> QWidget:
        r = len(self.rows)
        self.rows.append((None, w))
        self._grid.addWidget(w, r, 1, 1, 2)
        return w

    def add_row(self, desc: str, ctl: QWidget) -> QWidget:
        r = len(self.rows)
        ctl.setFixedHeight(ROW_H)
        if isinstance(ctl, (QComboBox, QAbstractSpinBox, QLineEdit, QPushButton)):
            ctl.setFixedWidth(CONTROL_W)
        lab = desc_label(desc)
        self._descs.append(lab)
        self.rows.append((lab, ctl))
        self._grid.setRowMinimumHeight(r, ROW_H)
        self._grid.addWidget(lab, r, 0)
        if ctl.property("role") == "measured" and ctl.maximumWidth() > CONTROL_W:
            self._grid.addWidget(ctl, r, 1, 1, 2)   # a wide field takes the row
        else:
            self._grid.addWidget(ctl, r, 1, Qt.AlignmentFlag.AlignLeft)
        col = label_col([d.text() for d in self._descs])
        for d in self._descs:
            d.setFixedWidth(col)
        return ctl

    def set_row_visible(self, r: int, on: bool) -> None:
        for w in self.rows[r]:
            if w is not None:
                w.setVisible(on)
        self._grid.setRowMinimumHeight(r, ROW_H if on else 0)   # a hidden row leaves no gap
