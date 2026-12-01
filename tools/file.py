"""Selector: which video the document means, by rule rather than by name. The first file under
`folder` (relative to the document, as Houdini's $HIP is to the hip file) whose name matches
`pattern`, by name or newest first, looking into subfolders if `recurse`; or, if `choice` names
one of the matches (relative to `folder`), that one. Its card lists the matches with the picked
one marked; clicking one makes it the choice, clicking it again clears it, and Browse opens a file
dialog whose pick becomes the rule: its folder, a pattern it matches and it as the choice. Wire it
into the video node, or into a tool's path input; that node's pane then shows what it picked.
Wired into a path input, `{video}` in `folder` or `pattern` is the name of the document's video
without its suffix (sieve_player/document.py's rule_of)."""
import fnmatch
import glob
import os
import threading
from contextlib import contextmanager

SIEVE_TOOL = True
NAME, KIND, PRODUCES = "file", "selector", "path"
ORDERS = ("name", "newest")
PARAMS = {
    "folder": {"default": ".", "kind": "text"},
    "pattern": {"default": "*.mp4", "kind": "text"},
    "recurse": {"default": False, "kind": "bool"},
    "order": {"default": "name", "kind": "choice", "choices": ORDERS},
    "choice": {"default": ""},
}


def names(folder, params, found):
    """Each match as the card shows it and `choice` stores it: relative to the rule's folder."""
    base = os.path.join(folder, params["folder"])
    return [os.path.relpath(p, base) for p in found]


_WALKED = threading.local()


@contextmanager
def one_walk(kept):
    """Inside, on this thread, a folder `matches` looks into the subfolders of is walked once and
    its files kept in the dict `kept`, a later asking answered from them: what `matches` answers
    is what it would outside while no file under the folder comes or goes. The caller empties
    `kept` to have the folders walked again."""
    was = getattr(_WALKED, "kept", None)
    _WALKED.kept = kept
    try:
        yield
    finally:
        _WALKED.kept = was


def _walked(base):
    """(name as normcase has it -> its paths, every (name, path)) of the files under `base` as
    glob's `**` finds them, no name or folder with a leading dot among them; None outside `one_walk`."""
    kept = getattr(_WALKED, "kept", None)
    if kept is None:
        return None
    if base not in kept:
        named, every = {}, []
        for at, dirs, files in os.walk(base, followlinks=True):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for name in files:
                path = os.path.join(at, name)
                every.append((name, path))
                named.setdefault(os.path.normcase(name), []).append(path)
        kept[base] = (named, every)
    return kept[base]


def _changed(path):
    try:
        return os.path.getmtime(path)
    except OSError:     # gone since it was listed
        return 0.0


def matches(folder, params):
    base = os.path.join(folder, params["folder"])
    recurse, wanted = bool(params["recurse"]), params["pattern"]
    walked = _walked(base) if recurse and wanted and not any(sep in wanted for sep in "/\\") else None
    if walked is None:
        pattern = os.path.join(glob.escape(base), "**", wanted) if recurse else os.path.join(glob.escape(base), wanted)
        found = [p for p in glob.glob(pattern, recursive=recurse) if os.path.isfile(p)]
    elif not glob.has_magic(wanted):
        found = [os.path.join(os.path.dirname(p), wanted) for p in walked[0].get(os.path.normcase(wanted), ())]     # named as asked for, as glob names it
    else:
        found = [p for name, p in walked[1] if fnmatch.fnmatch(name, wanted) and (wanted.startswith(".") or not name.startswith("."))]
    if params["order"] == "newest":
        found.sort(key=_changed, reverse=True)
    else:
        found.sort(key=lambda p: os.path.basename(p).lower())
    return found


def reach_in_rows(params):
    return None, None


def select(folder, params):
    found = matches(folder, params)
    if not found:
        return None
    choice = os.path.normcase(params.get("choice") or "")
    for p, name in zip(found, names(folder, params, found)):
        if choice and os.path.normcase(name) == choice:
            return p
    return found[0]


def rule_for(path, base, params):
    """The params that pick `path`, a file, as a rule written against `base`, the document's folder:
    `folder` the file's folder relative to `base`, or absolute when no relative path reaches it,
    `pattern` kept when the file's name matches it and else `*` plus the file's suffix, `choice`
    the file's name, and `recurse` off, since the folder is the file's own."""
    path = os.path.abspath(path)
    folder, name = os.path.split(path)
    try:
        folder = os.path.relpath(folder, base) or "."
    except ValueError:              # another drive on Windows: no relative path reaches it
        pass
    pattern = params["pattern"] if fnmatch.fnmatch(name, params["pattern"]) else "*" + os.path.splitext(name)[1]
    return {**params, "folder": folder, "pattern": pattern, "recurse": False, "choice": name}


def settings(parent=None):
    from PySide6.QtWidgets import QFileDialog, QPushButton

    from sieve_player import ParamWidget

    class _Widget(ParamWidget):
        def __init__(self, parent=None):
            super().__init__(parent)
            for name in ("folder", "pattern", "recurse", "order"):
                self.add_declared(name, PARAMS[name])
            self.base = os.getcwd()         # the document's folder, as the window last reported it
            self.browse = QPushButton("Browse…")
            self.browse.clicked.connect(self._browse)
            self.form.add_row("file", self.browse)
            self.chooser = self.add_list("choice", PARAMS["choice"]["default"])

        def _browse(self):
            start = os.path.join(self.base, self.params()["folder"])
            path, _ = QFileDialog.getOpenFileName(self, "Choose the file the rule picks", start, "All files (*)")
            if path:
                self.choose(path)

        def choose(self, path):
            """Make `path` the rule's pick, as one change."""
            self.blockSignals(True)
            try:
                self.set_params(rule_for(path, self.base, self.params()))
            finally:
                self.blockSignals(False)
            self.changed.emit()

        def show_matches(self, folder, found, picked):
            """The window's report: every file the rule matched and the one it picked."""
            self.base = folder
            shown = names(folder, self.params(), found)
            choice, order = self.chooser.value, self.params()["order"]
            status = (f"{choice} is not among the matches; picked by {order}" if choice and choice not in shown
                      else f"chosen; click again to pick by {order}" if choice else "")
            self.chooser.show([(name, name, p) for p, name in zip(found, shown)],
                              next((name for p, name in zip(found, shown) if p == picked), None), status)

    return _Widget(parent)


if __name__ == "__main__":
    import sys

    from sieve_player import play
    from tools import gray

    sys.exit(play([sys.modules[__name__], gray]))
