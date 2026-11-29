r"""Which reads have a bare walk's decoder decode a row it had decoded: a copy of a document, its
video named by its whole path, is walked by bare.main in this process in a folder of its own, with
Decoder._read and Decoder._put counted from outside. Prints, a file, the rows put into the cache a
second time and more, the reads that found the cursor elsewhere than their row by the function
that asked and whether ahead or behind, the gaps of those `samples_of` asked, and the decoder's
own counts and its measured cost of a step and of a seek. Behind
docs/findings/2026-11-28-the-clip-walk-and-the-bare-walk-under-one-ledger.md.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-29-who-has-a-bare-walk-decode-a-row-again.py <document> 2>NUL

The document is read; what is written is under a temporary folder, removed at the end.
"""
import collections
import contextlib
import io
import os
import sys
import tempfile

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

from sieve_player import bare, decoder  # noqa: E402
from sieve_player import document as D  # noqa: E402
from sieve_player.registry import discover  # noqa: E402


def main(source):
    tools = {e.name: e.module for e in discover(os.path.join(ROOT, "tools")) if e.ok}
    doc = D.load(source, tools)
    doc.video = doc.video_path()
    jumps, puts, decoders = [], collections.Counter(), []
    read_, put_ = decoder.Decoder._read, decoder.Decoder._put

    def read(self, row):
        cur = self._cursors[self._use]
        if not any(d is self for d in decoders):
            decoders.append(self)
        if cur is not None and cur.pos is not None and row != cur.pos:
            jumps.append((sys._getframe(4).f_code.co_name, int(row) - int(cur.pos)))
        return read_(self, row)

    def put(self, row, bgr):
        puts[(self.path, int(row))] += 1
        return put_(self, row, bgr)

    decoder.Decoder._read, decoder.Decoder._put = read, put
    try:
        with tempfile.TemporaryDirectory(prefix="sieve-decoded-again-") as folder:
            path = os.path.join(folder, "copy.json")
            D.save(doc, path)
            with contextlib.redirect_stdout(io.StringIO()):
                status = bare.main(path)
    finally:
        decoder.Decoder._read, decoder.Decoder._put = read_, put_
    print(f"{os.path.basename(source)}: exit status {status}")
    for d in decoders:
        again = sum(n - 1 for (p, _), n in puts.items() if p == d.path)
        print(f"  {os.path.basename(d.path)}: {d.count} rows, {d.reads} reads, {d.cache_hits} the cache answered, {d.decodes} frames handed out, "
              f"{d.seeks} seeks; {again} puts of a row already put; a step {d.step_ms:.3f} ms, a seek {d.seek_ms or 0:.1f} ms")
    by = collections.Counter((who, "ahead" if gap > 0 else "behind") for who, gap in jumps)
    print(f"  reads that found the cursor elsewhere: {dict(by)}")
    gaps = [gap for who, gap in jumps if who == "samples_of"]
    if gaps:
        print(f"  samples_of's: {len(gaps)} of {min(gaps)} to {max(gaps)} rows ahead, {sum(gaps)} rows between them")


if __name__ == "__main__":
    main(sys.argv[1])
