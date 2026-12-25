"""Shotguns, mounting, saved plans and the mic list."""

import json
import unittest

import numpy as np

from cleansum import engine as N
from cleansum import library as L
from cleansum import state


class Shotgun(unittest.TestCase):
    def test_full_pickup_on_axis_and_narrower_with_pitch(self):
        side = [abs(float(N.response("shotgun", 0.0, f))) for f in (250, 1000, 2000)]
        self.assertAlmostEqual(float(N.response("shotgun", 1.0, 4000)), 1.0)
        self.assertEqual(side, sorted(side, reverse=True))

    def test_narrower_than_the_same_capsule_without_a_tube(self):
        self.assertLess(N.capsule("shotgun")["cover"], N.capsule("super")["cover"])
        self.assertGreater(N.capsule("shotgun")["di"], N.capsule("super")["di"])

    def test_map_and_mix_agree(self):
        mics = [N.mic(pattern="shotgun"), N.mic(x=1.0, pattern="cardioid", delay=2)]
        pts = np.random.default_rng(1).uniform([-3, 0, 1], [3, 3, 2], (40, 3))
        re, im, _ = N.wave(pts.T, mics, {"floor": 0.3}, 1500)
        self.assertLess(np.abs(N.respond(N.paths(pts, mics, {"floor": 0.3}), 1500).sum(1) - re - 1j * im).max(), 1e-4)


class Mounting(unittest.TestCase):
    def test_height_follows_the_mount_and_aims_at_the_choir(self):
        c = state.default()["c"]
        m = N.mic(y=-1.0)
        N.mount(m, "hang", c)
        high = m["tilt"]
        self.assertEqual((m["mount"], m["z"]), ("hang", 3.0))
        N.mount(m, "stand", c)
        self.assertEqual(m["z"], 2.2)
        self.assertGreater(high, m["tilt"])

    def test_saved_plan_keeps_mount_and_limits_height(self):
        d = state.default()
        d["mics"][0].update(mount="hang", z=9.0)
        d["mics"][1].update(mount="stand", z=9.0)
        out = state.clean(json.loads(json.dumps(d)))
        self.assertEqual([m["z"] for m in out["mics"][:2]], [9.0, 4.0])

    def test_damaged_plans_are_refused(self):
        for bad in (None, [], {}, {"mics": 1, "perfs": []}, {**state.default(), "mics": [3]}):
            with self.assertRaises(ValueError):
                state.clean(bad)


class Library(unittest.TestCase):
    def test_every_entry_is_usable(self):
        self.assertEqual(len(L.BY_ID), len(L.MICS))
        for m in L.MICS:
            with self.subTest(m["id"]):
                self.assertTrue(m["patterns"] and all(p in N.PATTERNS for p in m["patterns"]))
                self.assertIn(L.AS_TYPE[m["kind"]], N.TYPES)
                self.assertTrue(m["source"].startswith("https://"))

    def test_search_and_choir_filter(self):
        self.assertEqual({r["model"] for g in L.groups("sm58") for r in g["rows"] if g["brand"] == "Shure"} & {"SM58"}, {"SM58"})
        kinds = {L.BY_ID[r["id"]]["kind"] for g in L.groups("", "allchoir") for r in g["rows"]}
        self.assertEqual(kinds, set(L.CHOIR))

    def test_sensitivity_becomes_a_preamp_difference(self):
        self.assertEqual(L.preamp("shure-sm58"), 0)
        self.assertAlmostEqual(L.preamp("shure-beta-58a"), -4.2, delta=0.2)
        self.assertIsNone(L.preamp("no-such-mic"))


if __name__ == "__main__":
    unittest.main()
