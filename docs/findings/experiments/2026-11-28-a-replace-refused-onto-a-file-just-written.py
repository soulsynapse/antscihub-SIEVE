"""os.replace of a .part onto a destination, a round at a time over four destinations: one that
never existed, one written before the first round, one written in place just before, and one
replaced onto just before. Says, of each, how many replaces were refused of how many, by what, and
the longest a refusal took to clear when tried again with no wait; then how many of as many
replaces onto a file just written sieve_player.replacing.replace_retried raised. Measures the
machine it runs on and asserts nothing of it: exits 1 only where replace_retried raised.
Run: .venv/Scripts/python.exe -X utf8 docs/findings/experiments/2026-11-28-a-replace-refused-onto-a-file-just-written.py [rounds]"""
import os
import sys
import tempfile
import time

sys.path.insert(0, os.getcwd())

from sieve_player.replacing import replace_retried  # noqa: E402

ROUNDS = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
BYTES = b"x" * 4096


def written(path):
    with open(path, "wb") as f:
        f.write(BYTES)
    return path


def main():
    folder = tempfile.mkdtemp(prefix="sieve-replace-")
    at = lambda name: os.path.join(folder, name)
    old = [written(at(f"old-{n}")) for n in range(ROUNDS)]
    written(at("landed"))
    refused, said, longest = {}, set(), 0.0

    def replaced(what, part, onto):
        nonlocal longest
        began = time.perf_counter()
        try:
            os.replace(part, onto)
            return
        except PermissionError as e:
            refused[what] = refused.get(what, 0) + 1
            said.add(f"{type(e).__name__} winerror {getattr(e, 'winerror', None)}")
        while True:
            try:
                os.replace(part, onto)
                break
            except PermissionError:
                pass
        longest = max(longest, time.perf_counter() - began)

    for n in range(ROUNDS):
        replaced("never existed", written(at("part")), at(f"new-{n}"))
        replaced("written before the first round", written(at("part")), old[n])
        replaced("written in place just before", written(at("part")), written(at("fresh")))
        replaced("replaced onto just before", written(at("part")), at("landed"))
    for what in ("never existed", "written before the first round", "written in place just before", "replaced onto just before"):
        print(f"onto a destination {what}: {refused.get(what, 0)} of {ROUNDS} refused")
    print(f"refused by: {sorted(said) or 'nothing'}; the longest to clear, tried again with no wait: {longest * 1000:.1f} ms")
    raised = 0
    for n in range(ROUNDS):
        try:
            replace_retried(written(at("part")), at("landed"))
        except PermissionError:
            raised += 1
    print(f"replace_retried onto a file just replaced: {raised} of {ROUNDS} raised")
    return 1 if raised else 0


if __name__ == "__main__":
    sys.exit(main())
