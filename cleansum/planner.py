"""The object QML talks to: holds the plan, applies edits, computes results."""

import copy
import json
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider

from . import APP, AUTHOR, __version__, advice, export, library, sound, state
from . import engine as N

LIGHT = {"bg": "#ffffff", "ink": "#1f1126", "mute": "#665a6d", "line": "#e3dce6", "soft": "#f5f1f7", "hot": "#c9301f", "plum": "#5b2a73",
         "stage": "#f6f1f8", "panel": "#ece2f1", "grid": "#d9cbe0", "wave": "#1f6fc4", "hotfill": "#ff5a4a", "onhot": "#1f0a08", "coloured": "#ffb3a9"}
DARK = {"bg": "#170c1c", "ink": "#f3ebf6", "mute": "#b3a4ba", "line": "#3b2a43", "soft": "#231429", "hot": "#ff6f60", "plum": "#c9a2e0",
        "stage": "#24102c", "panel": "#2e1738", "grid": "#46304f", "wave": "#7fc0ff", "hotfill": "#ff5a4a", "onhot": "#1f0a08", "coloured": "#ffb3a9"}
PAGES = ("choir", "wireless", "why")
SWEEP = (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 64, 128, 256)  # numbers of mics the choir page compares


def names(pairs):
    return [{"id": k, "name": n} for k, n in pairs]


# what the drop-down lists offer
LISTS = {
    "groups": names((k, t[0]) for k, t in N.GROUPS.items()),
    "modes": names(state.MODES.items()),
    "types": names((k, t["name"]) for k, t in N.TYPES.items()),
    "patterns": names((k, t[0]) for k, t in N.PATTERNS.items()),
    "perfTypes": names((k, N.TYPES[k]["name"].replace("Choir: p", "P")) for k in state.PERF_TYPES),
    "perfPatterns": names((k, N.PATTERNS[k][0]) for k in state.PERF_PATTERNS),
    "mounts": names((k, t[0]) for k, t in N.MOUNTS.items()),
    "poses": {k: names((q, N.POSES[q]) for q in t["poses"]) for k, t in N.TYPES.items()},
    "kinds": names([("", "All"), ("allchoir", "Choir mics"), *((k, n) for k, n in library.KINDS.items() if k not in library.CHOIR)]),
}


def r2(v):
    return round(float(v), 2)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


class Field(QQuickImageProvider):
    """Hands the current wave field to the ripple shader."""

    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.image = QImage(2, 2, QImage.Format.Format_RGB32)
        self.image.fill(0xFF808080)

    def requestImage(self, _id, size, _wanted):
        size.setWidth(self.image.width())
        size.setHeight(self.image.height())
        return self.image


def encode(re, im, pw):
    """Wave field to a picture. Height is relative to what the mics would give
    without phase, eased with distance, so flat water means cancelled."""
    n = np.clip(pw ** 0.2, 0.35, 1.5) / np.sqrt(np.maximum(pw, 1e-12))
    re, im = re * n, im * n
    fit = np.minimum(1, 2.2 / np.maximum(np.hypot(re, im), 1e-6))
    out = np.full((*re.shape, 4), 255, np.uint8)
    out[..., 2], out[..., 1], out[..., 0] = np.rint(re * fit * 57 + 128), np.rint(im * fit * 57 + 128), 128
    return QImage(out.tobytes(), re.shape[1], re.shape[0], re.shape[1] * 4, QImage.Format.Format_RGB32).copy()


def choir_map(job, nx):
    """One picture of the choir map. Runs outside the interface thread."""
    w, d, mode, room = job["w"], job["d"], job["mode"], job["room"]
    ny = max(4, round(nx * d / w))
    a, b = np.meshgrid((np.arange(nx) + 0.5) / nx * w, (np.arange(ny) + 0.5) / ny * d)
    if job["side"]:
        x, y, z = np.full(a.shape, job["at"]), a + job["y0"], job["top"] - b
    else:
        x, y = a - w / 2, d + job["y0"] - b
        c = job["c"]
        z = 1.5 + c["rise"] * np.clip(y / c["depth"], 0, c["rows"] - 1)
    mics = job["mics"]
    if mode == "wave":
        return encode(*N.wave((x, y, z), mics, room, job["f"]))
    pts = np.stack([x, y, z], -1).reshape(-1, 3)
    if mode == "comb":
        v = np.minimum(0.6, (N.ripple(pts, mics, room) - 1.6) / 4)
    elif mode == "level":
        v = (N.level(pts, mics, room) + 18) / 24
    elif mode == "tone":
        re, im, _ = N.wave((x, y, z), mics, room, job["f"])
        v = 1 + (N.db(re ** 2 + im ** 2) + 21) / 27
    else:
        each = np.array([N.level(pts, [m], {}) for m in mics])
        v = ((each > each.max(0) - 10).sum(0) - 1) / 5
    return np.asarray(v).reshape(ny, nx), "hotfill" if mode in ("comb", "over") else "plum"


class Planner(QObject):
    changed = Signal()
    themeChanged = Signal()
    heatChanged = Signal()
    fieldChanged = Signal()
    libraryChanged = Signal()
    playingChanged = Signal()
    message = Signal(str)
    _mapDone = Signal(int, object)
    _soundDone = Signal(object, str)

    def __init__(self, folder=None):
        super().__init__()
        self.folder, self.field, self.heat = Path(folder) if folder else None, Field(), None
        self._dark, self._playing, self._page, self._rev, self._job = False, True, "choir", 0, 0
        self.s, self.past, self.singers, self.calc, self._r, self._v = state.default(), [], [], {}, {}, {}
        self._sweep = {}  # evenly spread layouts already worked out, by number of mics
        self._sweep_key, self._drag, self._find, self._kind = None, None, "", ""
        self._live, self._held_top, self._grab = False, None, 0.0
        self.future, self._file = [], None  # for redo, and the file Save writes to
        self._keys, self._from, self._mixing = "mic", None, False  # what the arrow keys move, where a press began, sound being made
        self.pool, self.player = ThreadPoolExecutor(1), sound.Player()
        self.fine = QTimer(self, singleShot=True, interval=60)
        self.fine.timeout.connect(lambda: self._start_map(True))
        self.soon = QTimer(self, singleShot=True, interval=0)
        self.soon.timeout.connect(self.refresh)
        self._mapDone.connect(self._map_done)
        self._soundDone.connect(self._sound_done)
        self._restore()
        self.last = json.dumps(self.s)
        self.refresh()

    # ---- what QML reads ----
    v = Property("QVariant", lambda self: self._v, notify=changed)
    r = Property("QVariant", lambda self: self._r, notify=changed)
    canUndo = Property(bool, lambda self: bool(self.past), notify=changed)
    canRedo = Property(bool, lambda self: bool(self.future), notify=changed)
    fileName = Property(str, lambda self: self._file.stem if self._file else "", notify=changed)
    page = Property(str, lambda self: self._page, notify=changed)
    colours = Property("QVariant", lambda self: DARK if self._dark else LIGHT, notify=themeChanged)
    dark = Property(bool, lambda self: self._dark, notify=themeChanged)
    playing = Property(bool, lambda self: self._playing, notify=playingChanged)
    fieldSource = Property(str, lambda self: f"image://field/{self._rev}", notify=fieldChanged)
    fieldWidth = Property(int, lambda self: self.field.image.width(), notify=fieldChanged)
    brands = Property("QVariant", lambda self: library.groups(self._find, self._kind), notify=libraryChanged)
    lists = Property("QVariant", lambda self: LISTS, constant=True)
    about = Property("QVariant", lambda self: {"app": APP, "author": AUTHOR, "version": __version__, "mics": len(library.MICS),
                                               "checked": sum(m["checked"] for m in library.MICS)}, constant=True)

    def mic(self):
        return self.s["mics"][self.s["sel"]] if 0 <= self.s["sel"] < len(self.s["mics"]) else None

    def picked(self):
        """The selected performer or wedge."""
        if not self.s["ws"]:
            return None
        items = self.s["perfs" if self.s["ws"][0] == "p" else "wedges"]
        i = int(self.s["ws"][1:])
        return items[i] if i < len(items) else None

    def performer(self):
        return self.picked() if self.s["ws"][:1] == "p" else None

    def ready(self, kind):
        """Whether a chart has something to draw."""
        need = {"resp": "raw", "loop": "loop", "even": "evenX", "waves": "why", "phasor": "why", "comb": "why", "choir": "res"}
        if kind.startswith("sweep"):
            return "sweep" in self.calc
        if kind == "polar":
            return self.mic() is not None
        return kind != "" and (kind not in need or self.calc.get(need[kind]) is not None)

    # ---- geometry of the choir map ----
    def y0(self):
        return -min(3, self.s["area"]["d"] / 2)

    def top(self):
        if self._held_top:  # the map must not rescale under a mic being dragged
            return self._held_top
        return max(4, math.ceil(max((m["z"] for m in self.s["mics"]), default=0) + 0.5))

    def extent(self):
        a = self.s["area"]
        return (a["d"], self.top()) if self.s["u"]["view"] == "side" else (a["w"], a["d"])

    def to_map(self, p):
        """A point in the room to metres from the top left of the map."""
        a = self.s["area"]
        if self.s["u"]["view"] == "side":
            return p[1] - self.y0(), self.top() - p[2]
        return p[0] + a["w"] / 2, a["d"] + self.y0() - p[1]

    def room(self):
        back = max((q["p"][1] for q in N.choir(self.s["c"])), default=0)
        return {**self.s["room"], "wallY": max(self.y0() + self.s["area"]["d"], back + 0.4)}

    # ---- computing ----
    def refresh(self):
        s, m, p = self.s, self.mic(), self.performer()
        self.singers = N.choir(s["c"])
        s["singer"] = min(s["singer"], len(self.singers) - 1)
        v = {f"{k}.{q}": x for k in ("c", "room", "area", "warea", "u", "w", "y") for q, x in s[k].items()}
        v.update({f"mic.{q}": x for q, x in (m or {}).items()})
        v.update({f"perf.{q}": x for q, x in (p or {}).items()})
        v.update({"count.mics": len(s["mics"]), "count.perfs": len(s["perfs"])})
        v["u.lf"] = math.log(s["u"]["f"] / 100) / math.log(80)
        v["mic.flip"] = bool(m and m["pol"] < 0)
        self._v = v
        r = {"wavenumber": 2 * math.pi * s["u"]["f"] / N.C, "freq": advice.hz(s["u"]["f"])}
        getattr(self, "_do_" + self._page)(r, m, p)
        self._r = {**self._r, **r}  # the other pages keep their last values
        self.changed.emit()
        if self._page == "choir":
            self._start_map(False)

    def _do_choir(self, r, m, _p):
        s, room, c = self.s, self.room(), N.shape(self.s["c"])
        key = json.dumps([c, room])
        if key != self._sweep_key and not (self._drag and "sweep" in self.calc):  # caught up when a dragged singer is let go
            self._sweep_key = key
            self._sweep = {n: N.assess(N.spread(c, n), self.singers, room) for n in SWEEP}
        res = self.calc["res"] = N.assess(s["mics"], self.singers, room)
        if res["open"] and res["open"] not in self._sweep and not self._live:  # the plan's own number gets a bar, once a drag ends
            self._sweep[res["open"]] = N.assess(N.spread(c, res["open"]), self.singers, room)
        self.calc["sweep"] = {n: self._sweep[n] for n in sorted({*SWEEP, res["open"]}) if n in self._sweep}
        on = [q for q in s["mics"] if q["on"]]
        r.update(advice.choir(s, self.singers, res, N.assess(N.each(c), self.singers, room)))
        r["gains"], r["voice"], r["total"] = advice.gains(s["mics"]), advice.voice(s, self.singers, res), len(self.singers)
        who = self.singers[s["singer"]] if s["singer"] >= 0 else None
        self.calc["raw"] = None
        if on and who:
            f = N.log_freqs(100, 8000, 400)
            co, pw = N.mix(who["p"], on, room, f)
            self.calc["raw"], self.calc["heard"] = (f, N.db(co[:, 0] / pw[:, 0])), N.curves(who["p"], on, room)[:, 0]
        self.calc["evenX"] = None
        if self.singers:
            col, x = (np.array(v).reshape(c["rows"], -1).mean(0) for v in (res["lev"], [q["p"][0] for q in self.singers]))
            order = np.argsort(x)  # singers can be moved past each other
            self.calc["evenX"], self.calc["evenY"] = x[order], (col - col.mean())[order]
            self.calc["evenT"] = [(float(np.mean([q["p"][0] for q in self.singers if q["s"] == i])), n[1]) for i, n in enumerate(N.parts(c))]
        r.update(nobody=not self.singers, small=N.small(c) > 0, moved=bool(c["moved"]), base=len(N.parts(c)), each="One per singer" if N.small(c) else "One per section")
        w, d = self.extent()
        r.update(mapW=w, mapD=d, side=s["u"]["view"] == "side", wet=s["u"]["mode"] == "wave" and bool(on), area=f"{s['area']['w'] * s['area']['d']:g} m²")
        dead = 0
        if len(on) > 1 and self.singers:
            re, im, pw = N.wave(np.array([q["p"] for q in self.singers]).T, on, room, s["u"]["f"])
            dead = int(((re ** 2 + im ** 2) / np.maximum(pw, 1e-12) < N.DEAD).sum())
        mode, f = s["u"]["mode"], r["freq"]
        r["key"] = {"wave": "Pale: crests. Dark: troughs. Flat, still blue: the mics cancel there",
                    "comb": "Coral areas: voices there are coloured by several mics", "level": "Stronger plum: picked up louder",
                    "over": "Coral areas: more mics within 10 dB of each other", "tone": "Pale gaps: lobes and nulls at this frequency"}[mode] if on else ""
        r["note"] = (f"The mics' combined coverage at {f}, slowed about 400 times. Where coverage overlaps out of step the wave goes flat: "
                     f"destructive interference. {dead} of {len(self.singers)} singers stand in a dead spot at this frequency. Move the slider and the spots shift."
                     if mode == "wave" else f"Rings: {f} sound leaving the circled singer, slowed about 400 times. Each mic pulses as a crest "
                     "arrives; mics pulsing at different moments are out of step.")
        if not self.singers:
            r["note"] = "Choose who is singing at the top of the page." if on else ""
        elif not who and mode != "wave":
            r["note"] = "Click a singer on the map to see their sound reach each mic."
        r["hasMic"] = m is not None
        r["micTitle"] = f"Mic {s['sel'] + 1}" if m else "No mic selected"
        if m:
            near = advice.nearest(m, self.singers) if self.singers else 1.0
            r.update(micRead=f"{near:.2f} m to the nearest singer" if self.singers else "Drag it on the map", micModel=advice.name(m), caps=advice.capsule(m, near), topZ=N.highest(m),
                     patternTitle=f"{N.PATTERNS[m['pattern']][0]} pickup, mic {s['sel'] + 1}", stands=m["type"] in library.CHOIR or m["type"] == "wired")
        side, ears = r["side"], []
        for q in on if who else []:
            x, y = self.to_map(N.pos(q))
            ears.append(self._ear(x, y, [math.dist(who["p"], N.pos(q)) + q["delay"] / 1000 * N.C], q["gain"], r["wavenumber"]))
        if not who:
            r["sources"], r["ears"] = [], []
            return
        x, y = self.to_map(who["p"])
        gap = (who["p"][0] - m["x"] if side else who["p"][2] - m["z"]) if m else 0.0
        r["sources"], r["ears"] = [] if r["wet"] else [[x, y, gap]], [] if r["wet"] else ears

    @staticmethod
    def _ear(x, y, ds, gain, k):
        """A mic's pulse as cos and sin parts, so QML only needs one rotation a frame."""
        n = sum(1 / max(d, 0.05) for d in ds) or 1
        return {"x": x, "y": y, "c": sum(math.cos(k * d) / max(d, 0.05) for d in ds) / n,
                "s": sum(math.sin(k * d) / max(d, 0.05) for d in ds) / n, "grow": clamp(10 ** (gain / 40), 0.5, 1.5)}

    def _do_wireless(self, r, _m, p):
        s, a = self.s, self.s["warea"]
        texts, self.calc["loop"] = advice.wire(s)
        r.update(texts)
        r.update(mapW=a["w"], mapD=a["d"], area=f"{a['w'] * a['d']:g} m²", isPerf=p is not None, wet=False, wavenumber=2 * math.pi * 500 / N.C)
        q = self.picked()
        p = N.worked(p, s["w"]["reach"]) if p else None
        r["pickTitle"] = f"{'Performer' if p else 'Wedge'} {int(s['ws'][1:]) + 1}" if q else "Nothing selected"
        r["pickRead"] = "Drag it on the map" if q else "Click a performer or wedge on the map to select it."
        if p:
            r["pickModel"] = advice.name(p)
            if s["wedges"]:
                gain = N.db(N.power([p], s["wedges"]) / N.power([state.REF], s["wedges"]))
                r["pickRead"] = f"{advice.sg(float(gain))} dB into the wedges, compared with the soundcheck mic"
        self.heat = None
        if s["wedges"]:
            x, y = np.meshgrid((np.arange(120) + 0.5) / 120 * a["w"] - a["w"] / 2, a["d"] - 1 - (np.arange(80) + 0.5) / 80 * a["d"])
            wx, wy = (np.array([w[k] for w in s["wedges"]]) for k in "xy")
            _, amp = N.hop(p or state.REF, x[..., None], y[..., None], wx, wy)
            self.heat = ("wire", N.db((amp ** 2).sum(-1) / N.power([state.REF], s["wedges"])) / 18, "hotfill")
        r["sources"] = [[w["x"] + a["w"] / 2, a["d"] - 1 - w["y"], 1.2] for w in s["wedges"]]
        r["ears"] = []
        for q in s["perfs"]:
            if q["on"] and s["wedges"]:
                m = N.held(q)
                ds = [math.dist((w["x"], w["y"], N.WEDGE_Z), N.pos(m)) for w in s["wedges"]]
                r["ears"].append(self._ear(q["x"] + a["w"] / 2, a["d"] - 1 - q["y"], ds, q["trim"], r["wavenumber"]))

    def _do_why(self, r, _m, _p):
        self.calc["why"] = w = advice.why(self.s["y"])
        r.update(eq=w["eq"], whyText=w["text"])

    def _start_map(self, fine):
        on = [dict(m) for m in self.s["mics"] if m["on"]]
        self._job += 1
        if self._page != "choir":
            return
        if not on:
            self.heat = None
            self.heatChanged.emit()
            return
        w, d = self.extent()
        m, u = self.mic(), self.s["u"]
        job = {"w": w, "d": d, "mode": u["mode"], "f": u["f"], "side": u["view"] == "side", "room": self.room(), "c": dict(N.shape(self.s["c"])),
               "y0": self.y0(), "top": self.top(), "at": m["x"] if m else 0.0, "mics": on}
        size = {"wave": (150, 480), "tone": (90, 260), "comb": (22, 60)}.get(u["mode"], (60, 160))
        if fine:
            key = self._job

            def run():
                if key == self._job:  # skip pictures already out of date
                    self._mapDone.emit(key, choir_map(job, size[1]))

            self.pool.submit(run)
            return
        self._show(choir_map(job, round(size[0] * min(1, (64 / len(on)) ** 0.5)) if self._live else size[0]))  # coarser in a drag with many mics
        if not self._live:
            self.fine.start()

    @Slot(int, object)
    def _map_done(self, key, out):
        if key == self._job:
            self._show(out)

    def _show(self, out):
        if isinstance(out, QImage):
            self.heat, self.field.image = None, out
            self._rev += 1
            self.fieldChanged.emit()
        else:
            self.heat = ("choir", *out)
        self.heatChanged.emit()

    # ---- editing ----
    @Slot(str, "QVariant", bool)
    def put(self, path, value, live=False):
        """Set one value. live means a drag is still going, so no undo step yet."""
        kind, key = path.split(".")
        s = self.s
        if kind == "count":
            self._count(key, round(clamp(float(value), 1, state.MOST)))
            self._finish(live)
            return
        o = {"mic": self.mic(), "perf": self.performer()}.get(kind, s.get(kind))
        if o is None:
            return
        if path == "mic.flip":
            o["pol"] = -1 if value else 1
        elif path == "u.lf":
            o["f"] = round(100 * 80 ** clamp(float(value), 0, 1))
        elif path == "c.group":
            if value not in N.GROUPS or value == o["group"]:
                return
            if value == "none":  # the mics stay where they are
                o.update(group=value, moved={})
                s["singer"] = -1
                self._finish(live)
                return
            if (value == "choir") != (o["group"] == "choir") or o["group"] == "none":
                o["spacing"] = 0.65 if value == "choir" else 1.0  # 1 m keeps close mics at 3:1
            o.update(group=value, moved={})
            s["singer"] = 0
            self._mics(N.each(o))
        elif path == "mic.mount":
            N.mount(o, value, s["c"])
        elif path == "mic.type":
            self._set_type(o, value)
        elif path == "perf.type":
            o.update(type=value, pattern=N.TYPES[value]["a"], pose=N.TYPES[value]["poses"][0], model="")
        elif key == "pattern":
            o["pattern"] = value
            if o["model"] and value not in library.BY_ID[o["model"]]["patterns"]:
                o["model"] = ""
        elif key in state.LIMITS.get(kind, {}):
            lo, hi = state.LIMITS[kind][key]
            v = clamp(float(value), lo, hi)
            if path == "mic.z":
                v = min(v, N.highest(o))
            o[key] = int(round(v)) if (kind, key) in state.WHOLE else round(v, 3)
            if path == "u.shade":
                self._shade(v)
            elif path in ("c.across", "c.rows"):  # other people now, unless this drag came back to where it began
                was = json.loads(self.last)["c"]
                o["moved"] = was["moved"] if all(was[q] == o[q] for q in ("across", "rows")) else {}
        else:
            o[key] = value
        self._finish(live)

    def _finish(self, live):
        self._live = live
        self.soon.start()
        if not live:
            self.commit()

    def _count(self, key, n):
        """Set how many mics there are, always starting from the last committed plan.

        So dragging the slider down and back up in one go loses nothing.
        """
        s, was = self.s, json.loads(self.last)
        if n == len(was[key]):
            s.update({k: was[k] for k in (key, "sel", "ws")})
            return
        items = was[key][:n]
        if key == "mics":
            pick = was["mics"][was["sel"]] if was["mics"] else N.spread(s["c"], 1)[0]
            if pick["type"] in N.WORN:  # a worn mic belongs to one singer, so do not copy it
                pick = N.spread(s["c"], 1)[0]
            items += [{**pick, "on": True} for _ in range(n - len(items))]
            free = [m for m in items if m["type"] not in N.WORN]
            for m, even in zip(free, N.spread(s["c"], len(free)) if free else []):
                m.update(x=even["x"], y=pick["y"], z=min(pick["z"], N.highest(m)), tilt=pick["tilt"], az=0)
            s.update(mics=items, sel=min(was["sel"], n - 1))
            if s["u"]["shade"]:
                self._shade(s["u"]["shade"])
            return
        pick = was["perfs"][int(was["ws"][1:])] if was["perfs"] and was["ws"][:1] == "p" else state.perf()
        wide, deep = s["warea"]["w"], s["warea"]["d"]
        for gap in (1.0, 0.5, 0.25):  # free places, front rows first, tighter only when the stage is full
            for y in np.arange(1.5, deep - 1, 1.5 * gap):
                for x in sorted(np.arange(-wide / 2 + 0.5, wide / 2, gap), key=abs):
                    if len(items) < n and all(math.hypot(q["x"] - x, q["y"] - y) > 0.9 * gap for q in items):
                        items.append({**pick, "x": r2(float(x)), "y": r2(float(y)), "on": True})
        while len(items) < n:
            items.append({**pick, "x": 0.0, "y": 1.5, "on": True})
        s.update(perfs=items, ws=was["ws"] if was["ws"][:1] != "p" or int(was["ws"][1:]) < n else "p0")

    def _set_type(self, m, kind):
        m.update(type=kind, pattern=N.TYPES[kind]["a"], model="")
        if kind == "choir":
            N.mount(m, "hang", self.s["c"])
        if kind in N.WORN and N.choir(self.s["c"]):  # worn by the nearest singer
            x, y, z = min((q["p"] for q in N.choir(self.s["c"])), key=lambda p: math.dist(p, N.pos(m)))
            m.update({"x": r2(x), "y": r2(y - 0.1), "z": r2(z - 0.17), "tilt": -80} if kind == "lav"
                     else {"x": r2(x + 0.03), "y": r2(y - 0.04), "z": r2(z), "tilt": 0}, mount="stand")

    def _shade(self, v):
        half = max([abs(m["x"]) for m in self.s["mics"]] + [0.1])
        for m in self.s["mics"]:
            u = 0.5 + 0.5 * math.cos(math.pi * m["x"] / half)
            m["gain"] = round(v * (u - 1) if v >= 0 else v * u, 1) + 0.0

    def _edited(self):
        return any(v != self.s[k] for k, v in json.loads(self.last).items() if k not in ("sel", "singer", "ws"))

    @Slot()
    def commit(self):
        """End of an edit: one undo step, and save. Only picking something is no edit."""
        self._live = False
        now = json.dumps(self.s)
        if now != self.last:
            if self._edited():
                self.past, self.future = [*self.past[-79:], self.last], []
            self.last = now
            self._store()
        self.soon.start()

    @Slot()
    def undo(self):
        self._drag = self._held_top = None  # letting go afterwards must not put the change back
        self._live = False
        half = self._edited()  # in the middle of a drag, only that drag is taken back
        if half or self.past:
            if not half:
                self.future.append(json.dumps(self.s))
                self.last = self.past.pop()
            self.s = json.loads(self.last)
            self._store()
            self.soon.start()

    @Slot()
    def redo(self):
        if self._edited():  # a drag is still going
            return
        if self.future:
            self.past.append(self.last)
            self.last = self.future.pop()
            self.s = json.loads(self.last)
            self._store()
            self.soon.start()

    @Slot()
    def new(self):
        """An empty stage on both pages. Undo brings the old plan back."""
        self._drag = self._held_top = self._file = None
        self._keys = "mic"
        self.s = state.empty()
        self.commit()

    @Slot(str)
    def setPage(self, page):
        if page in PAGES and page != self._page:
            self._page = page
            self.refresh()

    def _mics(self, mics):
        self.s.update(mics=mics, sel=(len(mics) - 1) // 2)
        self.s["u"]["shade"] = 0.0

    def _perfs(self, perfs):
        self.s.update(perfs=perfs, ws="p0")

    @Slot(str)
    def act(self, name):
        s, c = self.s, self.s["c"]
        m, p = self.mic(), self.performer()
        self._drag = self._held_top = None
        if name in ("p12", "p4", "p2"):
            self._mics(N.spread(c, int(name[1:])))
        elif name == "each":
            self._mics(N.each(c))
        elif name == "lineup":
            c["moved"] = {}
        elif name == "p12r":
            self._mics([q for r in range(3) for q in N.spread(c, 4, y=r2(r * c["depth"] - 0.6), z=r2(2 + r * c["rise"]), tilt=35)])
        elif name == "hang" or name == "stand":
            for q in s["mics"]:
                if q["type"] in library.CHOIR or q["type"] == "wired":
                    N.mount(q, name, c)
        elif name == "add" and len(s["mics"]) < state.MOST:
            half, step = s["area"]["w"] / 2, 1 if s["mics"] else 0
            new = dict(m or (s["mics"] or [N.mic(z=2.2)])[-1])
            new.update(x=r2(clamp(new["x"] + step, -half, half)), on=True)
            s["mics"].append(new)
            s["sel"] = len(s["mics"]) - 1
        elif name == "del" and m:
            s["mics"].pop(s["sel"])
            s["sel"] = max(0, s["sel"] - 1)
        elif name == "mute" and m:
            m["on"] = not m["on"]
        elif name == "unflip":
            most = -1 if sum(q["pol"] for q in s["mics"] if q["on"]) < 0 else 1
            for q in s["mics"]:
                q["pol"] = most
        elif name == "flat":
            s["u"]["shade"] = 0.0
            for q in s["mics"]:
                q["gain"] = 0.0
        elif name == "balance":
            s["u"]["shade"] = 0.0
            N.balance(s["mics"], N.choir(c), self.room())
        elif name == "side":
            s["u"]["view"] = "top" if s["u"]["view"] == "side" else "side"
        elif name in ("w20", "w4"):
            self._perfs(state.crowd("low", name == "w20"))
        elif name == "w20s":
            self._perfs(state.crowd("mouth", True))
        elif name == "w1":
            self._perfs([state.perf(x=-1.0, type="wired")])
        elif name == "wadd" and len(s["perfs"]) < state.MOST:
            s["perfs"].append(state.perf(y=2.2))
            s["ws"] = f"p{len(s['perfs']) - 1}"
        elif name == "wedge":
            if len(s["wedges"]) >= 8:
                self.message.emit("Eight wedges is the most this planner handles.")
                return
            s["wedges"].append({"x": 1.5, "y": 0.0})
            s["ws"] = f"w{len(s['wedges']) - 1}"
        elif name == "wdel" and self.picked():
            s["perfs" if s["ws"][0] == "p" else "wedges"].pop(int(s["ws"][1:]))
            s["ws"] = "p0"
        elif name == "pmute" and p:
            p["on"] = not p["on"]
        elif name in ("mutelow", "uncup"):
            for q in s["perfs"]:
                if name == "mutelow" and q["pose"] == "low":
                    q["on"] = False
                elif name == "uncup" and q["pose"] == "cup":
                    q["pose"] = "mouth"
        elif name == "auto":
            s["w"]["automix"] = True
        self.commit()

    # ---- the mic library ----
    @Slot(str, str)
    def search(self, text, kind):
        self._find, self._kind = text, kind
        self.libraryChanged.emit()

    @Slot(str, bool)
    def useMic(self, model, everywhere=False):
        """Give the selected mic, or all of them, this model's type and pattern."""
        b = library.BY_ID.get(model)
        if not b:
            return
        kind = library.AS_TYPE[b["kind"]]
        if self._page == "wireless":
            if b["patterns"][0] in N.TUBE:
                self.message.emit("Shotguns are only used on the choir page.")
                return
            some = self.s["perfs"] if everywhere else [self.performer()]
            kind = "pencil" if kind in library.CHOIR else kind
        else:
            some = self.s["mics"] if everywhere else [self.mic()]
        if not some or some[0] is None:
            self.message.emit("Select a mic on the map first.")
            return
        for m in some:
            if self._page == "wireless":
                pose = m["pose"] if m["pose"] in N.TYPES[kind]["poses"] else N.TYPES[kind]["poses"][0]
                m.update(type=kind, pose=pose)
            elif m["type"] != kind:
                self._set_type(m, kind)
            m.update(pattern=b["patterns"][0], model=model)
        self.message.emit(f"{'All mics are' if everywhere else 'This mic is'} now {b['brand']} {b['model']}.")
        self.commit()

    # ---- pointer and keys on the maps ----
    def _spots(self, which, k):
        s = self.s
        if which == "choir":
            for i, q in enumerate(self.singers):
                yield (*(v * k for v in self.to_map(q["p"])), "singer", i)
            for i, m in enumerate(s["mics"]):
                yield (*(v * k for v in self.to_map(N.pos(m))), "mic", i)
        else:
            a = s["warea"]
            for t, items in (("w", s["wedges"]), ("p", s["perfs"])):
                for i, q in enumerate(items):
                    yield (q["x"] + a["w"] / 2) * k, (a["d"] - 1 - q["y"]) * k, t, i

    @Slot(str, float, float, float, result=bool)
    def press(self, which, x, y, width):
        """Pick up whatever is under the pointer. False lets the page scroll."""
        k = width / (self.extent()[0] if which == "choir" else self.s["warea"]["w"])
        held = ("mic", self.s["sel"]) if which == "choir" else (self.s["ws"][:1], int(self.s["ws"][1:] or 0))

        def far(q):  # where several overlap, the selected one wins, then mics over singers
            return math.hypot(q[0] - x, q[1] - y) - (6 if q[2:] == held else 0) + (0.1 if q[2] == "singer" else 0) - (0.05 if q[2:] == ("singer", self.s["singer"]) else 0)

        best = min(((far(q), q) for q in self._spots(which, k)), default=None, key=lambda q: q[0])
        if not best or best[0] > 24:
            self._unpick(which)
            return False
        px, py, kind, i = best[1]
        if kind == "singer":
            self.s["singer"] = i
        elif kind == "mic":
            self.s["sel"] = i
        else:
            self.s["ws"] = f"{kind}{i}"
        self._drag, self._from = (which, k, px - x, py - y), (x, y) if kind == "singer" else None
        self._keys = "singer" if kind == "singer" else "mic"
        self._held_top = self.top() if which == "choir" else None
        self.soon.start()
        return True

    def _unpick(self, which):
        """A click on an empty part of a map or the gain chart: nothing is selected, nothing is deleted."""
        self.s.update({"sel": -1, "singer": -1} if which == "choir" else {"ws": ""})
        self._drag, self._keys = None, "mic"
        self.commit()

    @Slot(float, float)
    def drag(self, x, y):
        if not self._drag:
            return
        if self._from and math.dist(self._from, (x, y)) < 4:
            return  # a click that shook a little only picks the singer
        self._from = None
        which, k, ox, oy = self._drag
        self._place(which, (x + ox) / k, (y + oy) / k)
        self._live = True
        self.soon.start()

    @Slot()
    def drop(self):
        self._drag = self._held_top = None
        self.commit()

    def _place(self, which, x, y):
        s = self.s
        if which == "wire":
            a, o = s["warea"], self.picked()
            if o:
                o.update(x=r2(clamp(x, 0, a["w"]) - a["w"] / 2), y=r2(a["d"] - 1 - clamp(y, 0, a["d"])))
            return
        a, m = s["area"], self.mic()
        if self._keys == "singer":
            self._place_singer(x, y)
        elif not m:
            return
        elif s["u"]["view"] == "side":
            m.update(y=r2(clamp(x, 0, a["d"]) + self.y0()), z=r2(clamp(self.top() - y, 0.1, N.highest(m))))
        else:
            m.update(x=r2(clamp(x, 0, a["w"]) - a["w"] / 2), y=r2(a["d"] + self.y0() - clamp(y, 0, a["d"])))

    def _place_singer(self, x, y):
        """From the side a singer only moves back and forth: the risers set the height."""
        s, a, i = self.s, self.s["area"], self.s["singer"]
        home, now = (N.choir(c)[i]["p"] for c in ({**s["c"], "moved": {}}, s["c"]))
        if s["u"]["view"] == "side":
            px, py = now[0], clamp(x, 0, a["d"]) + self.y0()
        else:
            px, py = clamp(x, 0, a["w"]) - a["w"] / 2, a["d"] + self.y0() - clamp(y, 0, a["d"])
        by = [r2(px - home[0]), r2(py - home[1])]
        s["c"]["moved"] = {k: v for k, v in {**s["c"]["moved"], str(i): by}.items() if any(v)}

    @Slot(str, float, float)
    def nudge(self, which, dx, dy):
        o = self.mic() if which == "choir" else self.picked()
        singer = which == "choir" and self._keys == "singer" and self.s["singer"] >= 0
        self._keys = "singer" if singer else "mic"
        if not o and not singer:
            return
        if singer:
            x, y = self.to_map(N.choir(self.s["c"])[self.s["singer"]]["p"])
        elif which == "choir":
            x, y = self.to_map(N.pos(o))
        else:
            x, y = o["x"] + self.s["warea"]["w"] / 2, self.s["warea"]["d"] - 1 - o["y"]
        self._place(which, x + dx, y - dy)
        self.commit()

    @Slot("QVariant", float, float, result=bool)
    def pressGain(self, plot, x, y):
        hit = min(((math.hypot(a - x, b - y), i, b - y) for a, b, i in plot.gain_points()), default=(99, 0, 0))
        if hit[0] > 24:
            self._unpick("choir")
            return False
        self.s["sel"], self._grab = hit[1:]
        self.soon.start()
        return True

    @Slot(float)
    def dragGain(self, y):
        self.put("mic.gain", round((12 - (y + self._grab - 20) / 6) * 2) / 2, True)

    @Slot(float)
    def nudgeGain(self, step):
        if self.mic():
            self.put("mic.gain", self.mic()["gain"] + step, False)

    # ---- sound ----
    @Slot(bool)
    def play(self, four=False):
        if self._mixing:
            return
        if not self.singers:
            self.message.emit("Choose who is singing first.")
            return
        s, singers, room = copy.deepcopy(self.s), list(self.singers), self.room()
        c = N.shape(s["c"])
        on = N.each(c) if four else [m for m in s["mics"] if m["on"]]
        if not on:
            self.message.emit("Open a mic first.")
            return
        if s["u"]["solo"] and s["singer"] < 0:
            self.message.emit("Click a singer on the map first.")
            return
        only = singers[s["singer"]] if s["u"]["solo"] else None
        self.message.emit("Mixing the voices…")
        label = f"one mic per {'singer' if N.small(c) else 'section'}" if four else "this layout"
        self._mixing = True

        def run():
            try:
                out = sound.render(on, singers, room, c["across"], c["rows"], only)
            except (ArithmeticError, ValueError, MemoryError):
                out = None
            self._soundDone.emit(out, label)

        self.pool.submit(run)

    @Slot(object, str)
    def _sound_done(self, samples, label):
        self._mixing = False
        try:
            if samples is None:
                raise RuntimeError
            ok = self.player.play(samples)
        except (OSError, RuntimeError):  # no sound device, or no room for the file
            self.message.emit("The sound could not be played. Check this computer's sound output.")
            return
        self.message.emit(f"Playing {label}. Synthesised voices, matched in loudness." if ok
                          else "No sound player was found. Install pipewire, pulseaudio-utils or alsa-utils.")

    # ---- look, files ----
    @Slot()
    def toggleTheme(self):
        self._dark = not self._dark
        self._settings()
        self.themeChanged.emit()
        self.changed.emit()

    @Slot()
    def togglePlaying(self):
        self._playing = not self._playing
        self.playingChanged.emit()

    def _write(self, path, text):
        """Write beside the target, then swap, so a crash never leaves half a file."""
        part = path.with_name(path.name + ".part")
        part.write_text(text, encoding="utf-8")
        part.replace(path)

    def _store(self):
        if self.folder:
            try:
                self._write(self.folder / "plan.json", self.last)
            except OSError as e:
                self.message.emit(f"Could not save your work: {e.strerror}")

    def _settings(self):
        if self.folder:
            try:
                self._write(self.folder / "settings.json", json.dumps({"dark": self._dark}))
            except OSError:
                pass  # only the theme choice is lost

    def _restore(self):
        if not self.folder:
            return
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
        except OSError:  # still usable, it just cannot remember
            self.folder = None
            return
        for name in ("settings", "plan"):
            try:
                d = json.loads((self.folder / f"{name}.json").read_text(encoding="utf-8"))
                if name == "plan":
                    self.s = state.clean(d)
                else:
                    self._dark = d.get("dark") is True
            except (OSError, ValueError, TypeError, AttributeError, RecursionError):
                pass  # first start, or a damaged file: use the defaults

    @Slot(QUrl)
    def saveTo(self, url):
        path = self._target(url, ".cleansum")
        if path:
            self._save(path)

    def _target(self, url, *endings):
        path = Path(url.toLocalFile())
        if path.suffix.lower() not in endings:
            path = path.with_name(path.name + endings[0])
            if path.exists():  # the dialog only asked about the name without the ending
                self.message.emit(f"Not saved: {path.name} already exists. Pick that file itself to replace it.")
                return None
        return path

    @Slot(result=bool)
    def save(self):
        """Write to the open file. False means there is none yet, so ask for a name."""
        if self._file:
            self._save(self._file)
        return self._file is not None

    def _save(self, path):
        try:
            self._write(path, json.dumps({"app": APP, "version": __version__, **self.s}, indent=1))
            self._file = path
            self.message.emit(f"Saved {path.name}")
            self.changed.emit()
        except OSError as e:
            self.message.emit(f"Could not save: {e.strerror}")

    @Slot(QUrl)
    def openFrom(self, url):
        self.open(Path(url.toLocalFile()))

    def open(self, path):
        try:
            self.s = state.clean(json.loads(Path(path).read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError, RecursionError) as e:
            self.message.emit(f"Could not open {Path(path).name}: {getattr(e, 'strerror', None) or 'it is not a CleanSum plan'}")
            return
        self._drag = self._held_top = None
        self._file = Path(path)
        self.message.emit(f"Opened {Path(path).name}")
        self.commit()

    @Slot("QVariant", QUrl, str)
    def export(self, image, url, ending):
        """Save a report as PDF or HTML, with the picture of the map the page hands over."""
        path = self._target(url, *([ending] + [e for e in export.ENDINGS if e != ending]))
        if not path:
            return
        try:
            export.write(path, image, self.s, self._page, self._r)
            self.message.emit(f"Exported {path.name}")
        except OSError as e:
            self.message.emit(f"Could not export: {e.strerror}")

    def close(self):
        self._job += 1
        self.fine.stop()
        self.soon.stop()
        self.pool.shutdown(wait=True, cancel_futures=True)
        self.player.close()
