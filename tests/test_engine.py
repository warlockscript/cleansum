"""python -m unittest discover -s tests   Textbook results, then a frozen reference run."""

import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cleansum import engine as N  # noqa: E402

CHOIR = {"across": 3, "rows": 3, "spacing": 0.65, "gap": 0.4, "depth": 0.8, "rise": 0.25}
P = (0, 1, 0)


def flat(**o):
    return N.mic(**{"x": 0, "y": 0, "z": 0, "tilt": 0, **o})


def person(x=0.0, **o):
    return {"x": x, "y": 1.5, "type": "wireless", "pose": "mouth", "pattern": "cardioid", **o}


class Textbook(unittest.TestCase):
    def near(self, a, b, tol=0.01):
        self.assertAlmostEqual(float(a), b, delta=tol)

    def test_distance_and_angle(self):
        lev = N.level([(0, 1, 0), (0, 2, 0), (1, 0, 0)], [flat()], {})
        self.near(lev[0] - lev[1], 6.02)
        self.near(lev[2] - lev[0], -6.02)

    def test_capsules(self):
        for name, null in (("cardioid", 180), ("super", 125.3), ("hyper", 109.5), ("fig8", 90)):
            self.near(N.capsule(name)["null"], null, 0.1)
        self.near(N.capsule("hyper")["di"], 6.02)

    def test_proximity(self):
        self.near(N.proximity("omni", 0.05), 0)
        self.near(N.proximity("fig8", 343 / (200 * math.pi)), 3.01)
        h = N.respond(N.paths((0, 0.1, 0), [flat()], {}), 100)[0, 0]
        self.near(20 * math.log10(abs(h) * 0.1), N.proximity("cardioid", 0.1))

    def test_one_millisecond_notches(self):
        a, b = flat(pattern="omni"), flat(pattern="omni", delay=1)
        for got, want in zip(N.pair(P, a, b)["notches"], (500, 1500, 2500)):
            self.near(got, want)
        co, _ = N.mix(P, [a, b], {}, [500, 1000])
        self.assertLess(co[0, 0], 1e-20)
        self.near(N.db(co[1, 0]), 6.02)

    def test_polarity(self):
        self.near(N.pair(P, flat(pattern="omni"), flat(pattern="omni", pol=-1))["phase"], 180)

    def test_three_to_one_grades_clean(self):
        for d in np.arange(0.05, 20, 0.1):
            mics = [flat(pattern="omni"), flat(pattern="omni", delay=d, gain=-9.54)]
            self.assertLessEqual(N.ripple(P, mics, {})[0], N.CLEAN + 0.1)

    def test_feedback_loop(self):
        w, one = [{"x": 0, "y": 0}], person()
        self.near(N.loop([one], w, one)["avg"], -10)
        self.near(N.loop([one], w, one)["top"], -10)
        self.near(N.loop([one, one], w, one)["avg"], -6.99)
        self.near(N.loop([one, one], w, one, automix=True)["avg"], -10)
        self.near(N.loop([one], w, one, reach=10)["avg"], -3.98)
        # wired and wireless differ by nothing at the same place and gain
        self.near(N.loop([person(type="wired")], w, one)["avg"], -10)

    def test_balance_never_makes_it_worse(self):
        s, m = N.choir(CHOIR), N.spread(CHOIR, 4)
        before = N.assess(m, s, {})["spread"]
        N.balance(m, s, {})
        self.assertLessEqual(N.assess(m, s, {})["spread"], before + 0.01)


class Reference(unittest.TestCase):
    """Same numbers as the original web prototype."""

    def test_matches(self):
        ref = json.loads((Path(__file__).parent / "reference.json").read_text())
        s, room = N.choir(CHOIR), {"floor": 0.3, "wall": 0.4, "wallY": 3}
        m = N.spread(CHOIR, 5)
        m[1]["gain"], m[2]["pol"], m[3]["delay"], m[4]["pattern"], m[0]["az"] = -4, -1, 1.5, "hyper", 20
        a = N.assess(m, s, room)
        np.testing.assert_allclose(a["rip"], ref["rip"], atol=1e-6)
        np.testing.assert_allclose(a["lev"], ref["lev"], atol=1e-6)
        self.assertAlmostEqual(a["nom"], ref["nom"], places=6)
        p = N.pair(s[4]["p"], m[1], m[2])
        for k in ("dt", "dl", "phase"):
            self.assertAlmostEqual(p[k], ref["pair"][k], places=6)
        b = N.spread(CHOIR, 4)
        N.balance(b, s, {"floor": 0.3})
        np.testing.assert_allclose([x["gain"] for x in b], ref["bal"], atol=0.11)
        ps = [person(-1, type="wired"), person(2, y=3, pose="low", pattern="super", turn=30, trim=3),
              person(0, y=2, type="lav", pose="lav", pattern="omni"), person(1, y=2, pose="cup"),
              person(3, y=2, type="choir", pose="over")]
        r = N.loop(ps, [{"x": x, "y": 0} for x in (-3, 0, 3)], ps[0], margin=9, reach=8)
        np.testing.assert_allclose(r["v"], ref["v"], atol=1e-6)
        self.assertAlmostEqual(r["avg"], ref["avg"], places=6)
        np.testing.assert_allclose(r["peaks"][:3], ref["pk"], atol=1e-6)
        for n, want in zip((1, 2, 4, 8, 12), ref["sweep"]):
            q = N.assess(N.spread(CHOIR, n), s, {"floor": 0.3})
            np.testing.assert_allclose([q["bad"], q["spread"], q["nom"]], want, atol=1e-6)


if __name__ == "__main__":
    unittest.main()
