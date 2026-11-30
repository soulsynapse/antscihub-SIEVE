r"""What the list of configured videos and regions does for one video of a set, timed: a document
read from disk and never saved has a file selector put before its video, matching `pattern` under
`folder` and every folder below it, and of a sample of the matches spread evenly through them
`configured.of_video`, `decoder.footage_print` and `configured.planned` are each timed. Prints
the matches and how long finding them took, then each of the three a video and over every match.
Behind docs/findings/2026-11-30-the-configured-set-over-thousands-of-videos.md.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-30-what-the-list-does-a-video.py <document> <folder> [pattern] [sample]

Every file is read and none written. The times are the machine's and the disk's that day: of a
file read before, the footage print is the system's cache and not the disk.
"""
import json
import os
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)
from sieve_player import configured, document
from sieve_player.decoder import footage_print
from sieve_player.registry import discover

path, folder = sys.argv[1], sys.argv[2]
pattern = sys.argv[3] if len(sys.argv) > 3 else "*.mp4"
sample_of = int(sys.argv[4]) if len(sys.argv) > 4 else 40
tools = {e.name: e.module for e in discover(os.path.join(REPO, "tools")) if e.ok}
with open(path, encoding="utf-8") as f:
    d = json.load(f)
d["nodes"].append({"id": "every-video", "tool": "file", "params": {"folder": folder, "pattern": pattern, "recurse": True, "order": "name", "choice": ""}})
d["wires"] = [w for w in d.get("wires", []) if not (w.get("to") == "video" and "input" not in w)] + [{"from": "every-video", "to": "video"}]
doc = document.Document.from_dict(d, tools)
doc.path = os.path.abspath(path)

t = time.perf_counter()
found = configured.videos(doc, tools)
print(f"videos: {len(found)} matched in {time.perf_counter() - t:.2f} s")
if not found:
    sys.exit(1)
sample = found[:: max(1, len(found) // sample_of)][:sample_of]
spent = {"of_video": 0.0, "footage_print": 0.0, "planned": 0.0}
for v in sample:
    for name, call in (("of_video", lambda: configured.of_video(doc, tools, v)), ("footage_print", lambda: footage_print(v)),
                       ("planned", lambda: configured.planned(doc, tools, configured.Each(v)))):
        t = time.perf_counter()
        call()
        spent[name] += time.perf_counter() - t
for name, s in spent.items():
    print(f"{name}: {1000 * s / len(sample):.1f} ms a video of {len(sample)}, {s / len(sample) * len(found):.0f} s over all {len(found)}")
