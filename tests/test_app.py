"""Starts the real window without a screen and uses it with mouse and keys."""

import os
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PySide6.QtCore import QPoint, Qt, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance, qmlRegisterType
from PySide6.QtTest import QTest

from cleansum import main as M
from cleansum import planner as P
from cleansum.plots import Plot


class App(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])
        cls.tmp = tempfile.TemporaryDirectory()
        cls.p = Plot.planner = P.Planner(cls.tmp.name)
        qmlRegisterSingletonInstance(P.Planner, "CleanSum", 1, 0, "Planner", cls.p)
        qmlRegisterType(Plot, "CleanSum", 1, 0, "Plot")
        cls.qml, cls.warnings, cls.messages = QQmlApplicationEngine(), [], []
        cls.qml.warnings.connect(lambda ws: cls.warnings.extend(w.toString() for w in ws))
        cls.p.message.connect(cls.messages.append)
        cls.qml.addImageProvider("field", cls.p.field)
        cls.qml.load(QUrl.fromLocalFile(str(M.HERE / "qml" / "Main.qml")))
        cls.w = cls.qml.rootObjects()[0]
        QTest.qWait(300)

    @classmethod
    def tearDownClass(cls):
        cls.p.close()
        del cls.qml
        cls.tmp.cleanup()

    def setUp(self):
        self.p.setPage("choir")
        self.p.act("p12")
        if self.p.s["u"]["view"] == "side":
            self.p.act("side")
        QTest.qWait(80)

    def tearDown(self):
        self.assertEqual(self.warnings, [])

    def map(self, kind):
        def walk(item):
            if item.property("kind") == kind and item.metaObject().className().startswith("StageMap"):
                return item
            return next((f for f in map(walk, item.childItems()) if f), None)

        return walk(self.w.contentItem())

    def spot(self, stage, x, y):
        return stage.mapToScene(QPoint(0, 0)).toPoint() + QPoint(round(x), round(y))

    def drag(self, kind, start, by):
        stage = self.map(kind)
        a = self.spot(stage, *start)
        left = Qt.MouseButton.LeftButton
        QTest.mousePress(self.w, left, Qt.KeyboardModifier.NoModifier, a)
        for i in range(1, 6):
            QTest.mouseMove(self.w, a + QPoint(by[0] * i // 5, by[1] * i // 5))
            QTest.qWait(20)
        QTest.mouseRelease(self.w, left, Qt.KeyboardModifier.NoModifier, a + QPoint(*by))
        QTest.qWait(60)
        return stage

    def test_dragging_a_mic_moves_it_to_scale_and_undo_restores_it(self):
        k = self.map("choir").width() / self.p.extent()[0]
        m = dict(self.p.s["mics"][2])
        x, y = self.p.to_map((m["x"], m["y"], m["z"]))
        self.drag("choir", (x * k, y * k), (0, round(k)))
        self.assertEqual(self.p.s["sel"], 2)
        self.assertAlmostEqual(self.p.s["mics"][2]["y"], m["y"] - 1, delta=0.05)
        self.p.undo()
        self.assertEqual(self.p.s["mics"][2]["y"], m["y"])

    def test_dragging_a_singer_with_the_mouse(self):
        self.p.put("c.group", "trio")
        QTest.qWait(80)
        k = self.map("choir").width() / self.p.extent()[0]
        a = self.p.singers[1]["p"]
        x, y = self.p.to_map(a)
        self.drag("choir", (x * k, y * k), (round(k / 4), -round(k)))
        self.assertAlmostEqual(self.p.singers[1]["p"][1], a[1] + 1, delta=0.05)
        self.p.put("c.group", "choir")

    def test_shortcuts(self):
        ctrl, shift = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier

        def press(key, how=ctrl):
            QTest.keyClick(self.w, key, how)
            QTest.qWait(60)

        press(Qt.Key.Key_N)
        self.assertEqual((self.p.s["mics"], self.p.s["perfs"]), ([], []))
        press(Qt.Key.Key_Z)
        self.assertEqual(len(self.p.s["mics"]), 12)
        press(Qt.Key.Key_Y)
        self.assertEqual(self.p.s["mics"], [])
        press(Qt.Key.Key_Z)
        press(Qt.Key.Key_Z, ctrl | shift)
        self.assertEqual(self.p.s["mics"], [])
        press(Qt.Key.Key_Z)
        path = Path(self.tmp.name) / "keys.cleansum"
        self.p.saveTo(QUrl.fromLocalFile(str(path)))
        self.assertEqual(self.w.title(), "keys - CleanSum")
        self.p.act("p2")
        press(Qt.Key.Key_S)
        self.assertEqual(path.read_text(encoding="utf-8").count('"mount"'), 2)
        for ending in (".html", ".pdf"):
            out = Path(self.tmp.name) / f"keys{ending}"
            self.w.exportRequested.emit(QUrl.fromLocalFile(str(out)), ending)
            QTest.qWait(500)
            self.assertGreater(out.stat().st_size, 5000)

    def test_side_view_drag_changes_height(self):
        self.p.act("p4")
        self.p.act("hang")
        self.p.act("side")
        QTest.qWait(80)
        k = self.map("choir").width() / self.p.extent()[0]
        m = dict(self.p.mic())
        x, y = self.p.to_map((m["x"], m["y"], m["z"]))
        self.drag("choir", (x * k, y * k), (0, round(k / 2)))
        self.assertAlmostEqual(self.p.mic()["z"], m["z"] - 0.5, delta=0.06)

    def test_page_moving_during_a_drag_does_not_move_the_mic(self):
        k = self.map("choir").width() / self.p.extent()[0]
        m = dict(self.p.s["mics"][2])
        x, y = self.p.to_map((m["x"], m["y"], m["z"]))
        a = self.spot(self.map("choir"), x * k, y * k)
        left = Qt.MouseButton.LeftButton
        QTest.mousePress(self.w, left, Qt.KeyboardModifier.NoModifier, a)
        QTest.mouseMove(self.w, a + QPoint(0, 20))
        self.w.setProperty("jump", 40)
        QTest.qWait(40)
        QTest.mouseMove(self.w, a + QPoint(0, round(k)))
        QTest.mouseRelease(self.w, left, Qt.KeyboardModifier.NoModifier, a + QPoint(0, round(k)))
        self.w.setProperty("jump", 0)
        QTest.qWait(40)
        self.assertAlmostEqual(self.p.s["mics"][2]["y"], m["y"] - 1, delta=0.05)

    def test_side_view_grabs_the_selected_mic_of_a_stack(self):
        self.p.act("p4")
        self.p.act("side")
        self.p.s["sel"] = 3
        QTest.qWait(120)
        k = self.map("choir").width() / self.p.extent()[0]
        m = self.p.mic()
        x, y = self.p.to_map((m["x"], m["y"], m["z"]))
        self.drag("choir", (x * k, y * k), (0, -20))
        self.assertEqual(self.p.s["sel"], 3)

    def test_dragging_a_performer(self):
        self.p.setPage("wireless")
        QTest.qWait(150)
        a = self.p.s["warea"]
        k = self.map("wire").width() / a["w"]
        q = dict(self.p.s["perfs"][0])
        self.drag("wire", ((q["x"] + a["w"] / 2) * k, (a["d"] - 1 - q["y"]) * k), (0, -round(k)))
        self.assertAlmostEqual(self.p.s["perfs"][0]["y"], q["y"] + 1, delta=0.05)
        self.p.undo()

    def test_arrow_keys_move_the_selected_mic(self):
        self.map("choir").forceActiveFocus()
        x = self.p.mic()["x"]
        QTest.keyClick(self.w, Qt.Key.Key_Right)
        QTest.qWait(30)
        self.assertAlmostEqual(self.p.mic()["x"], x + 0.1, delta=0.011)

    def test_edits_keep_values_in_range(self):
        for path, value, want in (("mic.gain", 99, 12), ("mic.z", -5, 0.1), ("c.across", 50, 8), ("area.w", 1, 4)):
            self.p.put(path, value, False)
            kind, key = path.split(".")
            self.assertEqual((self.p.mic() if kind == "mic" else self.p.s[kind])[key], want)
            self.p.undo()

    def test_real_model_sets_type_pattern_mount_and_gain_note(self):
        self.p.useMic("sennheiser-mkh-416", False)
        QTest.qWait(80)
        m = self.p.mic()
        self.assertEqual((m["type"], m["pattern"]), ("shotgun", "shotgun"))
        self.assertIn("MKH 416", self.p.r["gains"][self.p.s["sel"]]["note"])
        self.p.put("mic.pattern", "omni", False)
        self.assertEqual(m["model"], "")
        self.p.setPage("wireless")
        before = dict(self.p.performer())
        self.p.useMic("sennheiser-mkh-416", False)
        self.assertEqual(self.p.performer(), before)

    def test_a_mixed_set_of_mics_keeps_each_mics_own_model(self):
        self.p.act("p4")
        want = ["shure-sm81", "sennheiser-mkh-8050", "sennheiser-mkh-416", "neumann-km-183"]
        for i, model in enumerate(want):
            self.p.s["sel"] = i
            self.p.useMic(model, False)
        QTest.qWait(80)
        self.assertEqual([m["model"] for m in self.p.s["mics"]], want)
        self.assertEqual([m["pattern"] for m in self.p.s["mics"]], ["cardioid", "super", "shotgun", "omni"])
        self.assertEqual(len({g["note"] for g in self.p.r["gains"]}), 4)

    def test_every_model_type_pattern_and_view_draws(self):
        for t in P.LISTS["types"]:
            self.p.put("mic.type", t["id"], False)
        for q in P.LISTS["patterns"]:
            self.p.put("mic.pattern", q["id"], False)
        for m in P.LISTS["modes"]:
            self.p.put("u.mode", m["id"], False)
            QTest.qWait(50)
            self.assertFalse(self.w.grabWindow().isNull())
        self.p.put("u.mode", "wave", False)

    def test_everything_can_be_deleted_and_added_back(self):
        for _ in range(12):
            self.p.act("del")
        QTest.qWait(60)
        self.assertEqual(self.p.r["head"], "No mics are open")
        self.p.act("add")
        QTest.qWait(60)
        self.assertEqual(len(self.p.s["mics"]), 1)
        self.p.setPage("wireless")
        n = len(self.p.past)
        for _ in range(30):
            self.p.act("wdel")
        QTest.qWait(60)
        self.p.act("wadd")
        QTest.qWait(60)
        while len(self.p.past) > n:
            self.p.undo()
        self.assertEqual(len(self.p.s["perfs"]), 20)

    def test_save_open_and_autosave(self):
        path = Path(self.tmp.name) / "my choir"
        self.p.act("p4")
        self.p.saveTo(QUrl.fromLocalFile(str(path)))
        self.p.act("p12")
        self.p.openFrom(QUrl.fromLocalFile(str(path) + ".cleansum"))
        self.assertEqual(len(self.p.s["mics"]), 4)
        again = P.Planner(self.tmp.name)
        self.assertEqual(again.s["mics"], self.p.s["mics"])
        again.close()
        bad = Path(self.tmp.name) / "bad.cleansum"
        bad.write_text("{", encoding="utf-8")
        self.p.open(bad)
        self.assertIn("Could not open", self.messages[-1])
        self.assertEqual(len(self.p.s["mics"]), 4)

    def test_dragging_stays_quick(self):
        self.p._live = True
        worst = []
        for mode in ("wave", "comb"):
            self.p.s["u"]["mode"] = mode
            t = time.perf_counter()
            for _ in range(5):
                self.p.refresh()
            worst.append((time.perf_counter() - t) / 5)
        self.p.s["u"]["mode"] = "wave"
        self.p.commit()
        print("ms per drag step:", [round(v * 1000) for v in worst])
        self.assertLess(max(worst), 0.35)

    def test_number_of_mics(self):
        s = lambda: self.p.s  # noqa: E731
        self.p.useMic("shure-sm58")
        chosen = s()["sel"]
        self.p.put("count.mics", 5, True)
        self.p.put("count.mics", 12, True)  # back up in the same drag: nothing is lost
        self.assertEqual(s()["mics"][chosen]["model"], "shure-sm58")
        self.p.put("count.mics", 7)
        xs = [m["x"] for m in s()["mics"]]
        self.assertEqual(len(xs), 7)
        self.assertEqual(xs, sorted(xs))
        self.assertAlmostEqual(xs[0], -xs[-1])
        self.p.undo()
        self.assertEqual(len(s()["mics"]), 12)
        self.p.put("count.mics", 900)
        self.assertEqual(len(s()["mics"]), 256)
        self.p.put("count.mics", 0)
        self.assertEqual(len(s()["mics"]), 1)
        self.p.act("del")
        self.p.put("count.mics", 3)
        self.assertEqual(len(s()["mics"]), 3)

    def test_comparison_covers_every_number_of_mics(self):
        for n in (1, 7, 12, 16, 32, 60, 256):  # 7 and 60 have no bar of their own until they are chosen
            self.p.put("count.mics", n)
            QTest.qWait(30)
            sweep = self.p.calc["sweep"]
            self.assertEqual(list(sweep), sorted({*P.SWEEP, n}))
            self.assertEqual([r["open"] for r in sweep.values()], list(sweep))
            self.assertEqual(self.p.calc["res"]["open"], n)
        self.assertAlmostEqual(sweep[32]["nom"] - sweep[16]["nom"], 3.01, 2)  # twice the mics, 3 dB
        self.p.act("del")  # one fewer
        QTest.qWait(30)
        self.assertEqual(list(self.p.calc["sweep"]), sorted({*P.SWEEP, 255}))
        for m in self.p.s["mics"]:
            m["on"] = False
        self.p.refresh()
        self.assertEqual(list(self.p.calc["sweep"]), list(P.SWEEP))  # nothing open, nothing highlighted

    def test_number_of_wireless_mics(self):
        self.p.setPage("wireless")
        self.p.act("w4")
        first = [dict(q) for q in self.p.s["perfs"][:4]]
        for n in (30, 60, 256, 4):
            self.p.put("count.perfs", n)
            ps = self.p.s["perfs"]
            self.assertEqual(len(ps), n)
            self.assertEqual(ps[:4], first)
            self.assertEqual(len({(q["x"], q["y"]) for q in ps}), n)  # nobody on top of anybody
        QTest.qWait(80)
        self.assertEqual(self.p.v["count.perfs"], 4)


if __name__ == "__main__":
    unittest.main()
