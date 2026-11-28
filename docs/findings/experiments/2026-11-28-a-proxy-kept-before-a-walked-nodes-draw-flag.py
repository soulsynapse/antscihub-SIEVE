"""A player offscreen over a clip made here, a series node with a draw() below gray and its draw
flag out: a display proxy of a row is kept under what the window says a proxy pictures, the
node's flag is lit, and the proxy is asked for under what the window says then. The worker's
thread is never started and no row is walked: the two answers are the plan's and the flags'.
Exits 1 where the proxy kept before the flag is shown after it.
Run: .venv/Scripts/python.exe -X utf8 docs/findings/experiments/2026-11-28-a-proxy-kept-before-a-walked-nodes-draw-flag.py"""
import os
import sys
import tempfile
from types import SimpleNamespace as Tool

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.getcwd())

import numpy as np  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from sieve_player import decoder, window  # noqa: E402
from sieve_player import document as D  # noqa: E402
from sieve_player.worker import Worker  # noqa: E402
from tests.test_crop import clip  # noqa: E402
from tools import gray  # noqa: E402

decoder.read_frame_times_ahead = lambda path, then=None: None
decoder.STORE = None
Worker.start = lambda self, *a: None
window.PlayerWindow.ask_unsaved = lambda self: "discard"


def main():
    QApplication.instance() or QApplication([])
    sig = Tool(NAME="sig", KIND="series", EXPECTS="gray", PRODUCES="signal",
               fold=lambda frame: np.asarray([float(frame.mean())]),
               run=lambda s, params: {"signal": np.asarray(s.data, np.float64).reshape(len(s.data), -1)[:, 0]},
               draw=lambda painter, row, result, start, params: None)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["SIEVE_STORE"] = os.path.join(tmp, "store")
        doc = D.from_tools([gray, sig], clip(os.path.join(tmp, "v.avi")))
        doc.drawn = []
        D.save(doc, os.path.join(tmp, "doc.json"))
        win = window.PlayerWindow(os.path.join(tmp, "doc.json"), "t", [gray, sig])
        if win.playing:
            win.toggle_play()
        before = win._pictured()
        win.display.set_frame(np.zeros((48, 64), np.uint8), "a key")
        win.display.keep(0, before, np.zeros((48, 64), np.uint8), None, 1 << 20)
        win.doc.drawn = ["sig"]
        win.reflag()
        after = win._pictured()
        shown = bool(win.display.show_proxy(0, after))
        print(f"sig is walked: {'sig' in win._walked_nodes()}; the display paints {[nid for nid, *_ in win.display.drawers]}; "
              f"what a proxy pictures moved with the flag: {before != after}; the proxy kept before it is shown after: {shown}")
        win.close()
    return 1 if shown or before == after else 0


if __name__ == "__main__":
    sys.exit(main())
