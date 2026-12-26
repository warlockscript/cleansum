"""Everything drawn with QPainter: the stage maps and the charts."""

import math

import numpy as np
from PySide6.QtCore import Property, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QImage, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtQuick import QQuickPaintedItem

from . import engine as N
from .advice import f1, hz, plural
from .state import REF

FAMILY = ""


def font(px, bold=False):
    f = QFont(FAMILY) if FAMILY else QFont()
    f.setPixelSize(max(1, round(px)))
    f.setBold(bold)
    return f


def heat_image(v, low, high):
    """0..1 array to a picture between two colours."""
    a, b = (np.array([c.red(), c.green(), c.blue()], float) for c in (low, high))
    rgb = a + (b - a) * np.clip(v, 0, 1)[..., None]
    out = np.full((*v.shape, 4), 255, np.uint8)
    out[..., 0], out[..., 1], out[..., 2] = rgb[..., 2], rgb[..., 1], rgb[..., 0]
    return QImage(out.tobytes(), v.shape[1], v.shape[0], v.shape[1] * 4, QImage.Format.Format_RGB32).copy()


class Plot(QQuickPaintedItem):
    planner = None  # set once at start-up
    kindChanged = Signal()
    tipChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._kind, self._tip, self._tip_x, self._spots = "", "", 0.0, None
        self.setAntialiasing(True)
        self.setAcceptHoverEvents(True)
        self.planner.changed.connect(self._refresh)
        self.planner.heatChanged.connect(self._refresh)
        self.visibleChanged.connect(self.update)

    def _refresh(self):
        if self.isVisible():
            self.update()

    def get_kind(self):
        return self._kind

    def set_kind(self, v):
        if v != self._kind:
            self._kind = v
            self.kindChanged.emit()
            self.update()

    kind = Property(str, get_kind, set_kind, notify=kindChanged)
    tip = Property(str, lambda self: self._tip, notify=tipChanged)
    tipX = Property(float, lambda self: self._tip_x, notify=tipChanged)

    def _set_tip(self, x, text):
        if (x, text) != (self._tip_x, self._tip):
            self._tip_x, self._tip = x, text
            self.tipChanged.emit()

    def hoverMoveEvent(self, e):
        if self._spots:
            self._set_tip(*self._spots(e.position().x()))

    def hoverLeaveEvent(self, e):
        self._set_tip(0.0, "")

    # ---- helpers ----
    def c(self, name, alpha=1.0):
        q = QColor(self.planner.colours[name])
        q.setAlphaF(alpha)
        return q

    def text(self, p, x, y, s, colour="mute", px=13, bold=False, align="left"):
        p.setFont(font(px, bold))
        p.setPen(self.c(colour) if isinstance(colour, str) else colour)
        w = 600
        left = {"left": x, "mid": x - w / 2, "right": x - w}[align]
        flag = {"left": Qt.AlignmentFlag.AlignLeft, "mid": Qt.AlignmentFlag.AlignHCenter, "right": Qt.AlignmentFlag.AlignRight}[align]
        p.drawText(QRectF(left, y - 20, w, 40), flag | Qt.AlignmentFlag.AlignVCenter, s)

    def line(self, p, x1, y1, x2, y2, colour, width=1.0):
        p.setPen(QPen(colour, width))
        p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    def curve(self, p, pts, colour, width=2.0, dash=False):
        pen = QPen(colour, width)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        if dash:
            pen.setDashPattern([4, 3])
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolyline(QPolygonF([QPointF(x, y) for x, y in pts]))

    def paint(self, p):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._spots = None
        if self.width() < 40 or self.height() < 20 or not self.planner.ready(self._kind):
            return
        if self._kind.startswith("sweep"):
            self.bars(p, int(self._kind[5:]))
        else:
            getattr(self, "draw_" + self._kind)(p)

    # ---- charts ----
    def lines(self, p, series, x, y, xt, yt, fx, log=False, limit=None):
        w, h, left, right, top, base = self.width(), self.height(), 40, 14, 26 if len(series) > 1 or limit is not None else 12, 26
        span = w - left - right

        def px(v):
            return left + span * (math.log(v / x[0]) / math.log(x[1] / x[0]) if log else (v - x[0]) / (x[1] - x[0]))

        def py(v):
            return top + (h - top - base) * (y[1] - max(y[0], min(y[1], v))) / (y[1] - y[0])

        for v in yt:
            self.line(p, left, py(v), w - right, py(v), self.c("line"))
            self.text(p, left - 7, py(v), str(v), align="right")
        for v, s in xt:
            edge = "right" if px(v) > w - 40 else "mid"
            self.text(p, w - 2 if edge == "right" else px(v), h - 10, s, align=edge)
        if limit is not None:
            self.line(p, left, py(limit[0]), w - right, py(limit[0]), self.c("hot"), 2)
            self.text(p, w - right, py(limit[0]) - 11, limit[1], "ink", align="right")
        for s in series:
            self.curve(p, [(px(a), py(b)) for a, b in zip(s["x"], s["y"])], self.c(s["colour"]), s.get("width", 2), s.get("dash", False))
        if len(series) > 1:
            for i, s in enumerate(reversed(series)):
                at = left + i * min(230, span / 2)
                self.curve(p, [(at, 10), (at + 20, 10)], self.c(s["colour"]), 2, s.get("dash", False))
                self.text(p, at + 27, 10, s["name"])
        main = series[-1]
        xs = np.array([px(v) for v in main["x"]])

        def spots(at):
            i = int(np.abs(xs - at).argmin())
            return float(xs[i]), f"{fx(main['x'][i])}: {f1(main['y'][i])} dB"

        self._spots = spots

    def bars(self, p, which):
        data = self.planner.calc["sweep"]
        counts, vals = list(data), [d[("bad", "spread", "nom")[which]] for d in data.values()]
        fmt = str if which == 0 else f1
        now, n, h = self.planner.calc["res"]["open"], len(vals), self.height()
        base = len(N.parts(self.planner.s["c"]))
        w, top = self.width() / n, max(*vals, 0.1)
        for i, v in enumerate(vals):
            hot = counts[i] == now
            strong = hot or counts[i] == base
            y = min(24 + (h - 46) * (1 - v / top), h - 23)
            path = QPainterPath()
            path.addRoundedRect(QRectF(i * w + 1, y, w - 3, h - 18 - y), 4, 4)
            p.save()
            p.setClipRect(QRectF(0, 0, self.width(), h - 22))
            p.fillPath(path, self.c("hotfill" if hot else "plum", 1 if strong else 0.45))
            p.restore()
            if strong:
                self.text(p, i * w + w / 2, y - 10, fmt(v), "ink", align="mid")
        shown = []  # where bars are narrow, a label gives way to the plan's own, then to the one on its right
        for i in sorted(range(n), key=lambda i: (counts[i] != now, -i)):
            hot, s = counts[i] == now, str(counts[i])
            half = QFontMetricsF(font(13, hot)).horizontalAdvance(s) / 2
            x = min(i * w + w / 2, self.width() - half)
            if all(abs(x - q) >= half + r + 3 for q, r in shown):
                shown.append((x, half))
                self.text(p, x, h - 9, s, "ink" if hot else "mute", bold=hot, align="mid")
        self._spots = lambda x: ((i := max(0, min(n - 1, int(x / w)))) * w + w / 2, f"{plural(counts[i], 'mic')}: {fmt(vals[i])}")

    def draw_resp(self, p):
        c = self.planner.calc
        self.lines(p, [{"name": "Raw mix", "x": c["raw"][0], "y": c["raw"][1], "colour": "grid"},
                       {"name": "As heard (1/3 octave)", "x": N.BAND, "y": c["heard"], "colour": "hotfill", "width": 2.5}],
                   (100, 8000), (-24, 12), [(100, "100 Hz"), (500, "500"), (1000, "1 kHz"), (2000, "2"), (4000, "4"), (8000, "8 kHz")],
                   (-24, -12, 0, 12), hz, log=True)

    def draw_loop(self, p):
        r = self.planner.calc["loop"]
        self.lines(p, [{"name": "Soundcheck mic", "x": N.LOOP, "y": r["ref"]["v"], "colour": "plum", "dash": True},
                       {"name": "All open mics", "x": N.LOOP, "y": r["now"]["v"], "colour": "hotfill"}],
                   (125, 6000), (-30, 24), [(125, "125 Hz"), (500, "500"), (1000, "1 kHz"), (2000, "2"), (4000, "4")],
                   (-30, -20, -10, 0, 10, 20), hz, log=True, limit=(0, "Feedback"))

    def draw_even(self, p):
        c, half = self.planner.calc, self.planner.s["area"]["w"] / 2
        self.lines(p, [{"x": c["evenX"], "y": c["evenY"], "colour": "plum"}], (-half, half), (-9, 9), c["evenT"], (-6, 0, 6), lambda v: f1(v) + " m")

    def draw_comb(self, p):
        w = self.planner.calc["why"]
        f = np.arange(0, 4001, 5.0)
        v = N.db(1 + w["a"] ** 2 + 2 * w["a"] * np.cos(2 * math.pi * f * w["dt"]))
        self.lines(p, [{"x": f, "y": v, "colour": "hotfill"}], (0, 4000), (-30, 9), [(q, hz(q)) for q in (0, 1000, 2000, 3000, 4000)], (-30, -20, -10, 0, 6), hz)

    def draw_polar(self, p):
        m, x, y = self.planner.mic(), self.width() / 2, self.height() / 2
        big = min(x, y) - 26
        p.setBrush(Qt.BrushStyle.NoBrush)
        for v in (0, -6, -12, -18, -24):
            r = big * (1 + v / 30)
            p.setPen(QPen(self.c("line"), 1))
            p.drawEllipse(QPointF(x, y), r, r)
            if v:
                self.text(p, x + 4, y - r + 9, str(v), px=11)
        for t in range(0, 180, 30):
            a, b = math.sin(math.radians(t)) * big, math.cos(math.radians(t)) * big
            self.line(p, x - a, y + b, x + a, y - b, self.c("line"))
        th = np.linspace(0, 2 * math.pi, 361)
        v = np.abs(N.response(m["pattern"], np.cos(th), self.planner.s["u"]["f"]))
        r = big * np.clip(1 + 20 * np.log10(np.maximum(v, 1e-4)) / 30, 0, 1)
        shape = QPolygonF([QPointF(x + q * math.sin(t), y - q * math.cos(t)) for q, t in zip(r, th)])
        p.setPen(QPen(self.c("plum"), 2.5))
        p.setBrush(self.c("plum", 0.2))
        p.drawPolygon(shape)
        self.text(p, x, y - big - 12, "Front", align="mid")
        self.text(p, x, y + big + 12, "180°", align="mid")
        self.text(p, x + big + 8, y, "90°")
        self.text(p, x - big - 8, y, "90°", align="right")

    def draw_waves(self, p):
        w, q = self.width(), self.planner.calc["why"]
        t = np.linspace(0, 6 * math.pi, 240)
        x = t / t[-1] * w
        one, two = np.sin(t), q["a"] * np.sin(t - q["ph"])
        for y, name, v, colour, wide in ((52, "Mic 1", one, "plum", 2), (138, "Mic 2", two, "plum", 2), (250, "Sum in the console", one + two, "hotfill", 3)):
            self.line(p, 0, y, w, y, self.c("line"))
            self.text(p, 0, y - (62 if wide == 3 else 38), name)
            self.curve(p, zip(x, y - 24 * v), self.c(colour), wide)

    def draw_phasor(self, p):
        q, k = self.planner.calc["why"], min(self.width() / 330, self.height() / 260)
        p.scale(k, k)
        x1, y1 = 220, 140
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(self.c("line"), 1))
        p.drawEllipse(QPointF(x1, y1), 90, 90)
        x2, y2 = x1 + 90 * q["a"] * math.cos(q["ph"]), y1 + 90 * q["a"] * math.sin(q["ph"])
        for a, b, c, d, colour, w in ((130, y1, x1, y1, "plum", 3), (x1, y1, x2, y2, "plum", 3), (130, y1, x2, y2, "hotfill", 5)):
            self.line(p, a, b, c, d, self.c(colour), w)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(self.c(colour))
            p.drawEllipse(QPointF(c, d), w + 2, w + 2)
        self.text(p, 160, y1 - 12, "Mic 1", align="mid")

    # ---- gain shading ----
    @staticmethod
    def gain_y(g):
        return 20 + (12 - g) / 30 * 180

    def gain_points(self):
        s, half = self.planner.s, self.planner.s["area"]["w"] / 2
        return sorted((40 + (self.width() - 56) * max(0, min(1, (m["x"] + half) / (2 * half))), self.gain_y(m["gain"]), i)
                      for i, m in enumerate(s["mics"]) if m["on"])

    def draw_gain(self, p):
        w = self.width()
        for v in (12, 6, 0, -6, -12, -18):
            y = self.gain_y(v)
            self.line(p, 40, y, w - 16, y, self.c("line"), 1 if v else 2)
            self.text(p, 33, y, str(v), align="right")
        pts = self.gain_points()
        if not pts:
            return
        path = QPainterPath(QPointF(pts[0][0], pts[0][1]))
        for (ax, ay, _), (bx, by, _) in zip(pts, pts[1:]):
            mid = (ax + bx) / 2
            path.cubicTo(mid, ay, mid, by, bx, by)
        fill = QPainterPath(path)
        fill.lineTo(pts[-1][0], 200)
        fill.lineTo(pts[0][0], 200)
        p.fillPath(fill, self.c("plum", 0.18))
        p.setPen(QPen(self.c("plum"), 3))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        for x, y, i in pts:
            on = i == self.planner.s["sel"]
            p.setPen(QPen(self.c("bg"), 2))
            p.setBrush(self.c("hotfill" if on else "plum"))
            p.drawEllipse(QPointF(x, y), 12, 12)
            self.text(p, x, y, str(i + 1), "onhot" if on else "bg", 12, True, "mid")
        self.text(p, 40, 218, "Left")
        self.text(p, w - 16, 218, "Right", align="right")

    # ---- maps, true to scale ----
    def ground(self, p, w, d, wet=False):
        k = self.width() / w
        full = QRectF(0, 0, self.width(), self.height())
        heat = self.planner.heat
        if not wet:
            p.fillRect(full, self.c("stage"))
            if heat is not None and heat[0] == self._kind:
                p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                p.drawImage(full, heat_image(heat[1], self.c("stage"), self.c(heat[2])))
        grid = QColor(255, 255, 255, 60) if wet else self.c("grid")
        for i in range(int(w) + 1):
            self.line(p, i * k, 0, i * k, d * k, grid)
        for j in range(int(d) + 1):
            self.line(p, 0, (d - j) * k, w * k, (d - j) * k, grid)
        ink = QColor("white") if wet else self.c("ink")
        p.fillRect(QRectF(8, d * k - 11, k, 3), ink)
        self.text(p, 8, d * k - 21, "1 m", ink, 13, True)
        return k

    def lobe(self, p, x, y, m, side, reach, strong, colour):
        """Size follows gain; +6 dB reaches a given level twice as far away."""
        reach *= 10 ** (m.get("gain", m.get("trim", 0)) / 20)
        u, t = N.axis(m), np.linspace(0, 2 * math.pi, 91)
        cos = u[1] * np.cos(t) + u[2] * np.sin(t) if side else u[0] * np.cos(t) + u[1] * np.sin(t)
        v = np.abs(N.response(m["pattern"], cos, self.planner.s["u"]["f"])) * reach
        fill, edge = QColor(colour), QColor(colour)
        fill.setAlphaF(0.22 if strong else 0.08)
        edge.setAlphaF(1 if strong else 0.5)
        p.setBrush(fill)
        p.setPen(QPen(edge, 2 if strong else 1))
        p.drawPolygon(QPolygonF([QPointF(x + q * math.cos(a), y - q * math.sin(a)) for q, a in zip(v, t)]))

    def draw_choir(self, p):
        pl, s = self.planner, self.planner.s
        w, d = pl.extent()
        wet, side = s["u"]["mode"] == "wave" and any(m["on"] for m in s["mics"]), s["u"]["view"] == "side"
        k, white = self.ground(p, w, d, wet), QColor("white")
        r = max(5, min(15, k * 0.2))
        for i, q in enumerate(pl.singers):
            x, y = (v * k for v in pl.to_map(q["p"]))
            g = N.grade(pl.calc["res"]["rip"][i])
            if g == "hollow":
                p.setPen(QPen(self.c("hot"), 3))
                p.setBrush(self.c("bg"))
                p.drawEllipse(QPointF(x, y), r - 1.5, r - 1.5)
            else:
                p.setPen(QPen(self.c("bg"), 1.5))
                p.setBrush(self.c("ink" if g == "clean" else "coloured"))
                p.drawEllipse(QPointF(x, y), r, r)
            if r > 6:
                self.text(p, x, y, q["tag"], {"clean": "bg", "hollow": "ink", "coloured": "onhot"}[g], r * 1.1, True, "mid")
            if i == s["singer"]:
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(white if wet else self.c("ink"), 2))
                p.drawEllipse(QPointF(x, y), r + 4, r + 4)
        for i, m in enumerate(s["mics"]):
            x, y = (v * k for v in pl.to_map(N.pos(m)))
            on = i == s["sel"]
            if side:  # what holds the mic up
                hang = m["mount"] == "hang"
                pen = QPen(white if wet else self.c("ink"), 2 if on else 1)
                p.setPen(pen)
                p.drawLine(QPointF(x, y), QPointF(x, 0 if hang else d * k))
                if not hang:
                    p.drawLine(QPointF(x - 9, d * k - 2), QPointF(x + 9, d * k - 2))
            if m["on"]:
                self.lobe(p, x, y, m, side, k * (1 if on else 0.6), on, white if wet else self.c("plum"))
            z = 13 if on else 10
            p.setPen(QPen(self.c("bg"), 2))
            p.setBrush(self.c(("hotfill" if on else "plum") if m["on"] else "stage"))
            p.drawRoundedRect(QRectF(x - z, y - z, 2 * z, 2 * z), 4, 4)
            self.text(p, x, y, str(i + 1), ("onhot" if on else "bg") if m["on"] else "mute", 12, True, "mid")

    def draw_wire(self, p):
        s = self.planner.s
        a = s["warea"]
        k = self.ground(p, a["w"], a["d"])

        def at(x, y):
            return (x + a["w"] / 2) * k, (a["d"] - 1 - y) * k

        x, y = at(REF["x"], REF["y"])
        self.text(p, x, y, "+", "ink", 26, True, "mid")
        for i, w in enumerate(s["wedges"]):
            x, y = at(w["x"], w["y"])
            p.setPen(QPen(self.c("bg"), 2))
            p.setBrush(self.c("hotfill" if s["ws"] == f"w{i}" else "ink"))
            p.drawPolygon(QPolygonF([QPointF(x - 17, y - 9), QPointF(x + 17, y - 9), QPointF(x + 12, y + 10), QPointF(x - 12, y + 10)]))
        for i, q in enumerate(s["perfs"]):
            x, y = at(q["x"], q["y"])
            on, m = s["ws"] == f"p{i}", {**N.held(q), "trim": q["trim"]}
            mx, my = at(m["x"], m["y"])
            if q["on"] and (on or len(s["perfs"]) < 9):
                self.lobe(p, mx, my, m, False, k * 0.8, on, self.c("plum"))
            p.setPen(QPen(self.c("bg" if q["on"] else "mute"), 2))
            p.setBrush(self.c(("hotfill" if on else "ink") if q["on"] else "stage"))
            z = 13 if on else 11
            p.drawEllipse(QPointF(x, y), z, z)
            self.text(p, x, y, str(i + 1), ("onhot" if on else "bg") if q["on"] else "mute", 12, True, "mid")
            if q["on"] and q["pose"] == "low":
                self.line(p, x, y + 13, mx, my + 8, self.c("ink"), 3)
