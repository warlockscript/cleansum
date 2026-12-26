"""Release check: opens every page in both themes, saves pictures, reports QML warnings."""

import sys

from PySide6.QtCore import QObject, QTimer
from PySide6.QtGui import QGuiApplication

STEPS = [
    ("choir", lambda p, w: None),
    ("choir-gain", lambda p, w: (p.act("p4"), p.act("balance"), w.setProperty("jump", 900))),
    ("choir-lower", lambda p, w: w.setProperty("jump", 1900)),
    ("choir-end", lambda p, w: w.setProperty("jump", 99999)),
    ("side", lambda p, w: (w.setProperty("jump", 0), p.act("hang"), p.act("side"))),
    ("trio", lambda p, w: (p.act("side"), p.put("c.group", "trio", False))),
    ("solo-lower", lambda p, w: (p.put("c.group", "solo", False), w.setProperty("jump", 900))),
    ("nothing-picked", lambda p, w: (w.setProperty("jump", 0), p.put("c.group", "choir", False), p.press("choir", 5, 5, 840), p.put("u.mode", "level", False))),
    ("comb", lambda p, w: (p.put("c.group", "choir", False), w.setProperty("jump", 0), p.act("p12"), p.put("u.mode", "comb", False))),
    ("library", lambda p, w: (p.search("sennheiser", "allchoir"), w.setProperty("showLibrary", True))),
    ("about", lambda p, w: (w.setProperty("showLibrary", False), w.setProperty("showAbout", True))),
    ("wireless", lambda p, w: (w.setProperty("showAbout", False), p.setPage("wireless"))),
    ("wireless-lower", lambda p, w: w.setProperty("jump", 900)),
    ("new-wireless", lambda p, w: (w.setProperty("jump", 0), p.new())),
    ("new", lambda p, w: p.setPage("choir")),
    ("new-end", lambda p, w: w.setProperty("jump", 99999)),
    ("why-lower", lambda p, w: (p.setPage("why"), w.setProperty("jump", 700))),
    ("small", lambda p, w: (p.undo(), p.setPage("choir"), w.setProperty("jump", 0), w.setProperty("width", 760))),
    ("why", lambda p, w: (w.setProperty("width", 1240), p.setPage("why"))),
    ("dark-choir", lambda p, w: (p.setPage("choir"), p.toggleTheme(), p.put("u.mode", "wave", False), w.setProperty("jump", 0))),
    ("dark-wireless", lambda p, w: p.setPage("wireless")),
]
if sys.platform == "linux":  # drawn by Qt there; other systems open their own window
    STEPS.append(("open-dialog", lambda p, w: w.setProperty("showOpen", True)))


class Shots(QObject):
    def __init__(self, planner, window, folder, problems):
        super().__init__(planner)
        self.planner, self.window, self.folder, self.problems, self.i = planner, window, folder, problems, 0
        folder.mkdir(parents=True, exist_ok=True)

    def next(self):
        if self.i == len(STEPS):
            text = "\n".join(self.problems)
            (self.folder / "result.txt").write_text("OK\n" if not text else text + "\n", encoding="utf-8")
            if sys.stderr and text:
                print(text, file=sys.stderr)
            QGuiApplication.exit(1 if text else 0)
            return
        STEPS[self.i][1](self.planner, self.window)
        QTimer.singleShot(1100, self.grab)

    def grab(self):
        image = self.window.grabWindow()
        if not image.save(str(self.folder / f"{STEPS[self.i][0]}.png")):
            self.problems.append(f"no picture of {STEPS[self.i][0]}")
        self.i += 1
        self.next()
