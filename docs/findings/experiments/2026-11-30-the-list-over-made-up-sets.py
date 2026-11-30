r"""The list of configured videos and regions, setlist.SetList, drawn over made-up sets and written
as pictures, no window shown and no file of footage read: 5,400 videos three folders deep with
16 regions a video, and again with 40; one video in fifty cannot be walked, a region node has
`serve clip` on so a walk writes clips first of the videos not yet walked, the first days are
held, and the last hive's videos are not yet read. A picture of a folder of videos and one of
the folder above it, for each.

    .venv\Scripts\python -X utf8 docs\findings\experiments\2026-11-30-the-list-over-made-up-sets.py <folder for the pictures>
"""
import os
import random
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, REPO)
from PySide6.QtWidgets import QApplication

from sieve_player import theme
from sieve_player.configured import Each, Stated
from sieve_player.setlist import SetList


class MadeUp:
    """What a stating.Stating keeps, made up: nothing is left to step."""

    def __init__(self, regions):
        rng = random.Random(7)
        self.videos, self.listed, self.eaches, self.stated = [], 1, {}, {}
        root = os.path.join(os.sep, "BeeAnnex")
        for h, hive in enumerate("BC"):
            for d in range(15):
                for half in ("AM", "PM"):
                    for i in range(90):
                        minute = i * 8 + (720 if half == "PM" else 0)
                        day = f"202501{d + 1:02d}"
                        video = os.path.join(root, hive, f"2025-01 week {d // 5 + 1}", day + half, f"{hive}-{day}-{minute // 60:02d}{minute % 60:02d}09-7.mp4")
                        self.videos.append(video)
                        if h == 1 and d >= 5:
                            continue
                        if rng.random() < 0.02:
                            self.eaches[video] = [Each(video, (), f"comb geometry: {os.path.basename(video)[:-4]}-geometry.json matched nothing")]
                            continue
                        self.eaches[video] = [Each(video, (("region", "choice", f"frame-{k + 1:02d}"),)) for k in range(regions)]
                        done = h == 0 and (d < 6 or (d == 6 and (half == "AM" or i < 35)))
                        for k, each in enumerate(self.eaches[video]):
                            part = h == 0 and d == 6 and half == "PM" and i == 35 and k < 3
                            self.stated[each] = Stated(each, 9000 if done else 3600 * (3 - k) if part else 0, 9000, "",
                                                       "" if done else "a walk writes region's file first", (), () if done else ("region",))

    def step(self):
        return None

    def want(self, videos):
        pass

    def look_again(self):
        pass

    def moved(self, video):
        pass


def main(folder):
    app = QApplication.instance() or QApplication([])
    theme.install_font(app)
    app.setStyleSheet(theme.sheet())
    os.makedirs(folder, exist_ok=True)
    for regions in (16, 40):
        made = MadeUp(regions)
        d = SetList()
        d.of(made)
        d.show()
        week = d.set.top.folders[0].folders[1]
        day = week.folders[3]
        shown = made.eaches[day.videos[35].path][1]
        d.show_shown(shown.video, lambda each: each == shown)
        for name, at in (("videos", day), ("folders", week)):
            d._into(at)
            if at is day:
                d.table.setCurrentIndex(d.videos.index(35, 2))
                d.table.scrollTo(d.videos.index(30, 0), d.table.ScrollHint.PositionAtTop)
            app.processEvents()
            d.grab().save(os.path.join(folder, f"the-list-{regions}-regions-{name}.png"))
        d.close()


if __name__ == "__main__":
    main(sys.argv[1])
