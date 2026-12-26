"""Bugs found by the 0.1.2 audit, and the small groups and movable singers added with it."""

import copy
import json
import math
import os
import random
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QImage

from cleansum import engine as N
from cleansum import planner as P
from cleansum import state

W = 840.0  # map width in pixels


class Audit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def setUp(self):
        self.p, self.said = self.new(), []
        self.p.message.connect(self.said.append)

    def new(self, folder=None):
        p = P.Planner(folder)
        self.addCleanup(p.close)
        return p

    def at(self, point):
        k = W / self.p.extent()[0]
        return [v * k for v in self.p.to_map(point)]

    def pull(self, point, dx, dy, steps=5):
        """Drag what is at this point by metres on the map."""
        k, (x, y) = W / self.p.extent()[0], self.at(point)
        self.assertTrue(self.p.press("choir", x, y, W))
        for i in range(1, steps + 1):
            self.p.drag(x + dx * k * i / steps, y + dy * k * i / steps)
            self.p.refresh()
        self.p.drop()
        self.p.refresh()

    # ---- damaged files ----
    def test_damaged_plans_are_refused_or_repaired_never_a_crash(self):
        base = json.loads(json.dumps(state.default()))
        base["c"]["moved"] = {"1": [0.5, 0]}
        junk = [None, [], {}, "x", 1e400, -1, 10 ** 400, True, "²", "p²", [[]], {"a": 1}, float("nan")]

        def paths(o, at=()):
            for k, v in o.items() if isinstance(o, dict) else enumerate(o[:2]) if isinstance(o, list) else ():
                yield (*at, k)
                yield from paths(v, (*at, k))

        for path in list(paths(base)):
            for j in junk:
                d = copy.deepcopy(base)
                o = d
                for q in path[:-1]:
                    o = o[q]
                o[path[-1]] = j
                try:
                    s = state.clean(d)
                except ValueError:
                    continue
                self.assertEqual(state.clean(json.loads(json.dumps(s))), s)

    def test_the_app_starts_with_a_damaged_plan_or_no_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = json.loads(json.dumps(state.default()))
            d["mics"][0]["model"] = []
            for text in (json.dumps(d), "[" * 100000):
                Path(tmp, "plan.json").write_text(text)
                self.assertEqual(len(self.new(tmp).s["mics"]), 12)
            Path(tmp, "file").write_text("")
            self.assertTrue(self.new(str(Path(tmp, "file", "sub"))).s["mics"])

    def test_save_does_not_silently_replace_another_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            there = Path(tmp, "a.cleansum")
            there.write_text("mine")
            self.p.saveTo(QUrl.fromLocalFile(str(Path(tmp, "a"))))
            self.assertEqual(there.read_text(), "mine")
            self.assertIn("already exists", self.said[-1])
            self.p.saveTo(QUrl.fromLocalFile(str(there)))
            self.assertIn('"mics"', there.read_text())

    # ---- editing ----
    def test_values_no_slider_can_send(self):
        self.p.put("count.mics", math.inf)
        self.assertEqual(len(self.p.s["mics"]), 256)
        self.p.act("p4")
        self.p.put("mic.z", 9)
        self.assertEqual(self.p.mic()["z"], 4)
        q = self.p.singers[0]["p"]
        self.p.mic().update(x=q[0], y=q[1], z=q[2])
        self.p.refresh()  # a mic exactly at a mouth

    def test_dragging_up_in_the_side_view_follows_the_pointer(self):
        self.p.act("hang")
        self.p.act("side")
        self.p.refresh()
        z = self.p.mic()["z"]
        self.pull(N.pos(self.p.mic()), 0, -1.0, 10)
        self.assertAlmostEqual(self.p.mic()["z"], z + 1, delta=0.02)

    def test_clicks_do_not_use_up_undo(self):
        n = len(self.p.past)
        for i in (0, 3, 7):
            self.pull(N.pos(self.p.s["mics"][i]), 0, 0, 1)
            self.assertEqual(self.p.s["sel"], i)
        self.assertEqual(len(self.p.past), n)

    def test_undo_during_a_drag_takes_back_only_the_drag(self):
        self.p.act("p4")
        was, n = copy.deepcopy(self.p.s["mics"]), len(self.p.past)
        x, y = self.at(N.pos(was[0]))
        self.p.press("choir", x, y, W)
        self.p.drag(x + 100, y)
        self.p.undo()
        self.p.drag(x + 150, y)
        self.p.drop()
        self.assertEqual((self.p.s["mics"], len(self.p.past)), (was, n))

    def test_the_mouth_distance_reaches_the_selected_performer(self):
        self.p.setPage("wireless")
        self.p.act("w4")
        read = []
        for cm in (5, 20):
            self.p.put("w.reach", cm)
            self.p.refresh()
            read.append(self.p.r["pickRead"])
        self.assertNotEqual(*read)

    # ---- small groups ----
    def test_groups(self):
        self.p.put("c.group", "solo")
        for g in ("choir", "quartet", "trio", "duet", "solo"):
            n = N.GROUPS[g][1]
            self.p.put("c.group", g)
            self.p.refresh()
            n = n or 4
            self.assertEqual(len(self.p.s["mics"]), n)
            if g != "choir":
                self.assertEqual(len(self.p.singers), n)
                self.assertEqual(self.p.r["issues"][0]["sev"], "Good", self.p.r["issues"])
                self.assertEqual(state.clean(json.loads(json.dumps(self.p.s))), self.p.s)
            for mode in state.MODES:
                self.p.put("u.mode", mode)
                self.p.refresh()
            for act in ("add", "balance", "hang", "side", "side", "p12", "each"):
                self.p.act(act)
                self.p.refresh()

    def test_an_extra_mic_on_a_solo_is_flagged(self):
        self.p.put("c.group", "solo")
        self.p.act("add")
        self.p.refresh()
        self.assertTrue(self.p.r["head"].startswith("1 extra mic costs 3.0 dB"), self.p.r["head"])
        self.assertEqual(self.p.r["issues"][0]["title"], "2 mics for 1 singer")

    # ---- moving singers ----
    def test_a_singer_can_be_moved_undone_and_lined_up(self):
        self.p.put("c.group", "duet")
        self.p.refresh()
        a = self.p.singers[0]["p"]
        self.pull(a, -1, 0.5)
        b = self.p.singers[0]["p"]
        self.assertAlmostEqual(b[0], a[0] - 1, delta=0.02)
        self.assertAlmostEqual(b[1], a[1] - 0.5, delta=0.02)
        self.assertTrue(self.p.r["moved"])
        self.assertEqual(state.clean(json.loads(json.dumps(self.p.s))), self.p.s)
        self.p.nudge("choir", 0.1, 0)  # the arrow keys follow what was picked last
        self.p.refresh()
        self.assertAlmostEqual(self.p.singers[0]["p"][0], b[0] + 0.1, delta=0.011)
        self.p.undo()
        self.p.act("lineup")
        self.p.refresh()
        self.assertEqual(self.p.singers[0]["p"], a)
        self.p.undo()
        self.p.refresh()
        self.assertEqual(self.p.singers[0]["p"], b)

    def test_an_empty_click_clears_the_selection_and_deletes_nothing(self):
        n, mics = len(self.p.past), copy.deepcopy(self.p.s["mics"])
        self.assertFalse(self.p.press("choir", 5, 5, W))
        for mode in state.MODES:
            self.p.s["u"]["mode"] = mode
            self.p.refresh()
        self.p.commit()
        self.assertFalse(self.p.r["hasMic"])
        self.assertEqual((self.p.s["sel"], self.p.s["singer"], self.p.r["ears"], self.p.s["mics"]), (-1, -1, [], mics))
        self.assertEqual(state.clean(json.loads(json.dumps(self.p.s))), self.p.s)
        self.p.nudge("choir", 1, 0)
        self.p.act("del")
        self.assertEqual(self.p.s["mics"], mics)
        self.assertLessEqual(len(self.p.past), n + 1)  # only the change of view above
        self.p.put("count.mics", 14)
        self.p.act("add")
        self.assertEqual((len(self.p.s["mics"]), self.p.s["sel"]), (15, 14))
        self.p.setPage("wireless")
        self.assertFalse(self.p.press("wire", 1, 1, W))
        self.p.refresh()
        self.assertEqual((self.p.s["ws"], self.p.r["isPerf"], self.p.r["pickTitle"]), ("", False, "Nothing selected"))
        self.p.put("count.perfs", 22)
        self.assertEqual(state.clean(json.loads(json.dumps(self.p.s)))["ws"], "")
        self.p.act("wdel")
        self.assertEqual(len(self.p.s["perfs"]), 22)

    def test_a_shaky_click_does_not_move_a_singer(self):
        x, y = self.at(self.p.singers[20]["p"])
        self.p.press("choir", x, y, W)
        self.p.drag(x + 2, y + 2)
        self.p.drop()
        self.assertEqual((self.p.s["singer"], self.p.s["c"]["moved"]), (20, {}))

    def test_a_singer_who_steps_off_the_riser_stands_lower(self):
        c = {**state.default()["c"], "moved": {"24": [0, -1.6]}}
        self.assertEqual([N.choir(c)[i]["p"][2] for i in (24, 25)], [1.5, 2.0])

    def test_changing_the_rows_forgets_places_but_a_drag_back_does_not(self):
        self.pull(self.p.singers[35]["p"], 0.3, 0)
        self.p.put("c.rows", 2, True)
        self.assertEqual(self.p.s["c"]["moved"], {})
        self.p.put("c.rows", 3, True)
        self.assertIn("35", self.p.s["c"]["moved"])

    # ---- new, redo, files ----
    def test_new_is_empty_and_undo_brings_everything_back(self):
        was = copy.deepcopy(self.p.s)
        self.p.new()
        for page in ("choir", "wireless", "why"):
            self.p.setPage(page)
            for mode in state.MODES:
                self.p.s["u"]["mode"] = mode
                self.p.refresh()
        self.p.s["u"]["mode"] = "wave"
        s = self.p.s
        self.assertEqual((s["mics"], s["perfs"], s["wedges"], self.p.singers), ([], [], [], []))
        self.assertEqual(state.clean(json.loads(json.dumps(s))), s)
        self.p.setPage("choir")
        for act in ("add", "add", "balance", "hang", "side", "side", "each", "flat"):
            self.p.act(act)
            self.p.refresh()
        self.p.put("mic.type", "lav")
        self.p.put("c.group", "duet")
        self.p.refresh()
        self.assertEqual((len(self.p.singers), len(self.p.s["mics"]), self.p.s["c"]["spacing"]), (2, 2, 1.0))
        while self.p.past:
            self.p.undo()
        self.assertEqual({k: v for k, v in self.p.s.items() if k != "u"}, {k: v for k, v in was.items() if k != "u"})

    def test_redo(self):
        self.p.act("p4")
        self.p.act("p2")
        self.p.undo()
        self.p.undo()
        self.p.redo()
        self.assertEqual(len(self.p.s["mics"]), 4)
        self.p.redo()
        self.assertEqual((len(self.p.s["mics"]), self.p.future), (2, []))
        self.p.undo()
        self.p.act("p12")  # a new edit ends the redo line
        self.p.redo()
        self.assertEqual(len(self.p.s["mics"]), 12)

    def test_save_writes_to_the_open_file_until_new(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(self.p.save())
            path = Path(tmp, "show.cleansum")
            self.p.saveTo(QUrl.fromLocalFile(str(path)))
            self.p.act("p2")
            self.assertTrue(self.p.save())
            self.assertEqual(len(json.loads(path.read_text(encoding="utf-8"))["mics"]), 2)
            self.assertEqual(self.p.fileName, "show")
            self.p.new()
            self.assertFalse(self.p.save())

    def test_export(self):
        image = QImage(600, 300, QImage.Format.Format_RGB32)
        image.fill(0xFF2060A0)
        with tempfile.TemporaryDirectory() as tmp:
            for page in ("choir", "wireless"):
                self.p.setPage(page)
                self.p.export(image, QUrl.fromLocalFile(str(Path(tmp, page))), ".html")
                self.p.export(image, QUrl.fromLocalFile(str(Path(tmp, page))), ".pdf")
                text = Path(tmp, page + ".html").read_text(encoding="utf-8")
                self.assertIn("data:image/png;base64,", text)
                self.assertEqual(text.count("<tr><td>"), 12 + 4 if page == "choir" else 23 + 4)
                self.assertTrue(Path(tmp, page + ".pdf").read_bytes().startswith(b"%PDF"))
            self.p.export(image, QUrl.fromLocalFile(str(Path(tmp, "no", "x.pdf"))), ".pdf")
            self.assertIn("Could not export", self.said[-1])

    # ---- anything goes ----
    def test_random_use(self):
        rnd, p = random.Random(7), self.p
        acts = ("p12 p4 p2 each lineup p12r hang stand add del mute unflip flat balance side w20 w4 w20s w1 wadd wedge wdel pmute "
                "mutelow uncup auto").split()
        numbers = [(k, q, lim) for k, part in state.LIMITS.items() for q, lim in part.items() if k != "wedge"]
        picks = {"mic.type": N.TYPES, "mic.pattern": N.PATTERNS, "mic.mount": N.MOUNTS, "perf.type": state.PERF_TYPES,
                 "perf.pattern": state.PERF_PATTERNS, "u.mode": state.MODES, "c.group": N.GROUPS}
        for step in range(500):
            what = rnd.randrange(8)
            if what == 0:
                p.setPage(rnd.choice(("choir", "wireless", "why")))
            elif what == 1:
                k, q, (lo, hi) = rnd.choice(numbers)
                p.put(f"{k}.{q}", rnd.uniform(lo - 1, hi + 1), rnd.random() < 0.4)
            elif what == 2:
                path = rnd.choice(list(picks))
                p.put(path, rnd.choice(list(picks[path])))
            elif what == 3:
                p.press(rnd.choice(("choir", "wire")), rnd.uniform(0, W), rnd.uniform(0, W / 2), W)
            elif what == 4:
                p.drag(rnd.uniform(-50, W + 50), rnd.uniform(-50, W))
            elif what == 5:
                rnd.choice((p.drop, p.undo, p.redo, p.commit, p.new) if step % 9 == 0 else (p.drop, p.undo, p.redo, p.commit))()
            elif what == 6:
                p.put(rnd.choice(("count.mics", "count.perfs")), rnd.randint(1, 16))
            else:
                p.act(rnd.choice(acts))
            if step % 3 == 0:
                p.refresh()
            p._live = True  # no fine pictures queued behind this
        p.commit()
        self.assertEqual(state.clean(json.loads(json.dumps(p.s))), json.loads(json.dumps(p.s)))


if __name__ == "__main__":
    unittest.main()
