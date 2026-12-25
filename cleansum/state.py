"""The plan being edited: defaults, presets, and reading saved files safely."""

import copy
import math

from . import engine as N
from .library import BY_ID

REF = {"x": -1.0, "y": 1.5, "type": "wired", "pose": "mouth", "pattern": "cardioid", "on": True}
MODES = {"wave": "Cancellation waves", "comb": "Colouration", "level": "Pickup", "over": "Overlap", "tone": "One frequency"}

# what a performer near the wedges can use
PERF_TYPES = ("wired", "wireless", "headset", "lav", "pencil")
PERF_PATTERNS = tuple(k for k in N.PATTERNS if k not in N.TUBE)

# allowed range of every number the user can set
LIMITS = {
    "mic": {"x": (-12, 12), "y": (-6, 14), "z": (0.1, 12), "az": (-180, 180), "tilt": (-90, 90), "gain": (-18, 12), "delay": (0, 20)},
    "perf": {"x": (-12, 12), "y": (-1, 16), "trim": (-12, 12), "turn": (-180, 180)},
    "wedge": {"x": (-12, 12), "y": (-1, 16)},
    "c": {"across": (1, 8), "rows": (1, 6), "spacing": (0.4, 1.2), "gap": (0, 2), "depth": (0.4, 1.5), "rise": (0, 0.6)},
    "room": {"floor": (0, 1), "wall": (0, 1)},
    "area": {"w": (4, 24), "d": (3, 14)},
    "warea": {"w": (4, 24), "d": (3, 16)},
    "w": {"margin": (3, 20), "reach": (2, 30)},
    "y": {"dx": (0, 300), "dl": (0, 24), "f": (50, 4000)},
    "u": {"f": (100, 8000), "shade": (-12, 12)},
}
WHOLE = {("c", "across"), ("c", "rows"), ("u", "f")}


def perf(**o):
    return {"x": 0.0, "y": 1.5, "type": "wireless", "pose": "mouth", "pattern": "cardioid", "trim": 0.0, "turn": 0,
            "on": True, "model": "", **o}


def crowd(pose, on):
    return [perf(x=float(x)) for x in (-1, 1, -3, 3)] + [
        perf(x=-3.5 + i % 8, y=3.0 if i < 8 else 4.5, pose=pose, on=on) for i in range(16)]


def default():
    c = {"across": 3, "rows": 3, "spacing": 0.65, "gap": 0.4, "depth": 0.8, "rise": 0.25}
    return {
        "c": c, "room": {"floor": 0.3, "wall": 0.0}, "area": {"w": 12.0, "d": 6.0}, "mics": N.spread(c, 12), "sel": 5, "singer": 4,
        "u": {"mode": "wave", "view": "top", "f": 500, "solo": False, "shade": 0.0},
        "perfs": crowd("low", True), "wedges": [{"x": float(x), "y": 0.0} for x in (-3, 0, 3)], "ws": "p4",
        "warea": {"w": 12.0, "d": 8.0}, "w": {"margin": 10.0, "reach": 5, "automix": False},
        "y": {"dx": 34, "dl": 0.0, "f": 500, "flip": False},
    }


def _numbers(kind, src, dst):
    for k, (lo, hi) in LIMITS[kind].items():
        v = src.get(k, dst.get(k))
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(f"{kind}.{k} is not a number")
        v = min(hi, max(lo, v))
        dst[k] = int(v) if (kind, k) in WHOLE else v


def _choice(src, key, allowed, fallback):
    return src.get(key) if src.get(key) in allowed else fallback


def _items(value, most):
    if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
        raise ValueError("a list of mics or wedges is damaged")
    return value[:most]


def clean(d):
    """Build a complete, in-range plan from loaded data. Raises ValueError if it is not one."""
    if not isinstance(d, dict) or not isinstance(d.get("mics"), list) or not isinstance(d.get("perfs"), list):
        raise ValueError("this is not a CleanSum plan")
    s = default()
    for k in ("c", "room", "area", "warea", "w", "y", "u"):
        part = d.get(k, {})
        if not isinstance(part, dict):
            raise ValueError(f"{k} is damaged")
        _numbers(k, part, s[k])
    s["u"]["mode"] = _choice(d.get("u", {}), "mode", MODES, "wave")
    s["u"]["view"] = _choice(d.get("u", {}), "view", ("top", "side"), "top")
    s["u"]["solo"] = d.get("u", {}).get("solo") is True
    s["w"]["automix"] = d.get("w", {}).get("automix") is True
    s["y"]["flip"] = d.get("y", {}).get("flip") is True
    s["mics"] = []
    for m in _items(d["mics"], 64):
        o = N.mic(model=_choice(m, "model", BY_ID, ""), type=_choice(m, "type", N.TYPES, "choir"),
                  pattern=_choice(m, "pattern", N.PATTERNS, "cardioid"), pol=-1 if m.get("pol") == -1 else 1, on=m.get("on") is not False)
        _numbers("mic", m, o)
        o["mount"] = _choice(m, "mount", N.MOUNTS, "stand")
        o["z"] = min(o["z"], N.MOUNTS[o["mount"]][2])
        s["mics"].append(o)
    s["perfs"] = []
    for p in _items(d["perfs"], 64):
        t = _choice(p, "type", PERF_TYPES, "wireless")
        o = perf(type=t, model=_choice(p, "model", BY_ID, ""), pattern=_choice(p, "pattern", PERF_PATTERNS, "cardioid"),
                 pose=_choice(p, "pose", N.TYPES[t]["poses"], N.TYPES[t]["poses"][0]), on=p.get("on") is not False)
        _numbers("perf", p, o)
        s["perfs"].append(o)
    s["wedges"] = []
    for w in _items(d.get("wedges", []), 8):
        o = {}
        _numbers("wedge", w, o)
        s["wedges"].append(o)
    whole = lambda v, n: v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v < n else 0  # noqa: E731
    s["sel"] = whole(d.get("sel"), len(s["mics"]))
    s["singer"] = whole(d.get("singer"), 4 * s["c"]["across"] * s["c"]["rows"])
    ws = str(d.get("ws", "p0"))
    ok = ws[:1] in "pw" and ws[1:].isdigit() and int(ws[1:]) < len(s["perfs" if ws[0] == "p" else "wedges"]) if ws else False
    s["ws"] = ws if ok else "p0"
    return copy.deepcopy(s)
