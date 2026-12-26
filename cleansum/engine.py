"""Acoustic engine. No Qt in here, so it can be tested and reused alone.

Metres: x across the stage, y towards the back of the choir (front-row mouths
at y = 0), z up from the floor. Mics and performers are plain dicts.
"""

import math

import numpy as np

C = 343.0  # speed of sound at 20 C, m/s
RAD = math.pi / 180

# First-order capsules: response = a + (1 - a) cos(theta)
PATTERNS = {
    "omni": ("Omni", 1.0),
    "sub": ("Subcardioid", 0.7),
    "cardioid": ("Cardioid", 0.5),
    "super": ("Supercardioid", 0.366),
    "hyper": ("Hypercardioid", 0.25),
    "fig8": ("Figure-8", 0.0),
    "shotgun": ("Shotgun", 0.366),
}
# Interference tubes, m. The slots cancel sound from the sides once the tube is
# long compared with the wavelength, so the pattern narrows as pitch rises.
TUBE = {"shotgun": 0.2}

# reach: usual distance from the mouth in cm. More reach needs more gain.
TYPES = {
    "wired": {"name": "Wired handheld, on a stand", "a": "cardioid", "reach": 5, "poses": ["mouth"]},
    "wireless": {"name": "Wireless handheld", "a": "cardioid", "reach": 5, "poses": ["mouth", "low", "cup"]},
    "headset": {"name": "Wireless headset", "a": "omni", "reach": 5, "poses": ["mouth"]},
    "lav": {"name": "Wireless lavalier", "a": "omni", "reach": 20, "poses": ["lav"]},
    "pencil": {"name": "Choir: pencil condenser", "a": "cardioid", "reach": 100, "poses": ["over"]},
    "large": {"name": "Choir: large diaphragm", "a": "cardioid", "reach": 100, "poses": ["over"]},
    "shotgun": {"name": "Choir: shotgun", "a": "shotgun", "reach": 100, "poses": ["over"]},
    "choir": {"name": "Choir: small hanging mic", "a": "cardioid", "reach": 100, "poses": ["over"]},
}
WORN = ("lav", "headset")  # these sit on one singer, not on a stand
POSES = {
    "mouth": "At the mouth",
    "low": "Lowered, pointing at the floor",
    "cup": "Grille cupped",
    "lav": "Clipped on the chest",
    "over": "1 m out, above head height",
}
PARTS = [("S", "Soprano"), ("A", "Alto"), ("T", "Tenor"), ("B", "Bass")]
GROUPS = {"choir": ("Choir", 0), "quartet": ("Quartet", 4), "trio": ("Trio", 3), "duet": ("Duet", 2), "solo": ("Solo", 1), "none": ("No singers", 0)}


def db(p):
    """Power to dB."""
    return 10 * np.log10(np.maximum(p, 1e-12))


def log_freqs(lo, hi, n):
    return lo * (hi / lo) ** (np.arange(n) / (n - 1))


BAND = log_freqs(200, 5000, 112)  # where a comb is audible on voices
LOOP = log_freqs(125, 6000, 260)

# Ripple limits in dB. 2.1 is the most a second mic at exactly 3:1 (9.5 dB
# down) can cause; 3.2 is roughly a second mic only 6 dB down.
CLEAN, HOLLOW = 2.1, 3.2
DEAD = 0.1  # coherent sum 10 dB or more under the sum without phase


def grade(r):
    return "clean" if r <= CLEAN else "coloured" if r <= HOLLOW else "hollow"


def axis(m):
    t, z = m["tilt"] * RAD, m["az"] * RAD
    return np.array([math.sin(z) * math.cos(t), math.cos(z) * math.cos(t), -math.sin(t)])


def tube(t, f):
    """Loss of a slotted tube at one frequency. t is length * (1 - cos)."""
    return np.sinc(np.asarray(t) * f / C)


def tube_wide(t):
    """The same loss averaged in power over the voice range."""
    return np.sqrt(np.mean([tube(t, f) ** 2 for f in (250, 500, 1000, 2000, 4000)], axis=0))


def response(pattern, cos, f=1000):
    """Pickup of a capsule at this angle, 1 on axis. Only shotguns depend on f."""
    a, cos = PATTERNS[pattern][1], np.asarray(cos, float)
    return (a + (1 - a) * cos) * tube(TUBE.get(pattern, 0) * (1 - cos), f)


def paths(pts, mics, room):
    """Every path from every point to every mic: arrays (image, point, mic).

    Image sources give the floor, the back wall, and both (second order).
    Returns r, travel distance, pressure part, gradient part, tube term.
    """
    pts = np.atleast_2d(np.asarray(pts, float))
    f, w = room.get("floor", 0), room.get("wall", 0)
    images = [(pts, 1.0)]
    if f:
        images.append((pts * [1, 1, -1], f))
    if w:
        back = pts.copy()
        back[:, 1] = 2 * room["wallY"] - back[:, 1]
        images.append((back, w))
        if f:
            images.append((back * [1, 1, -1], f * w))
    src = np.stack([i[0] for i in images])[:, :, None, :]
    amp = np.array([i[1] for i in images])[:, None, None]
    pos = np.array([[m["x"], m["y"], m["z"]] for m in mics], float)
    ax = np.array([axis(m) for m in mics])
    a = np.array([PATTERNS[m["pattern"]][1] for m in mics])
    g = np.array([m["pol"] * 10 ** (m["gain"] / 20) for m in mics])
    late = np.array([m.get("delay", 0) / 1000 * C for m in mics])
    d = src - pos
    r = np.maximum(0.03, np.sqrt((d * d).sum(-1)))
    cos = (d * ax).sum(-1) / r
    length = np.array([TUBE.get(m["pattern"], 0) for m in mics])
    return r, r + late, g * amp * a / r, g * amp * (1 - a) * cos / r, length * (1 - cos) if length.any() else None


def respond(ps, f):
    """Complex response (point, mic) at one frequency.

    The gradient part carries the near-field term 1 + c / (j 2 pi f r), which
    is the proximity effect.
    """
    r, d, p, g, t = ps
    k = 2 * math.pi * f / C
    h = np.exp(-1j * k * d) * (p + g - 1j * g / (k * r))
    return (h if t is None else h * tube(t, f)).sum(0)


def mix(pts, mics, room, freqs):
    """Coherent |sum|^2 and incoherent sum |each|^2, arrays (freq, point)."""
    ps = paths(pts, mics, room)
    co, pw = [], []
    for f in np.atleast_1d(freqs):
        h = respond(ps, f)
        co.append(np.abs(h.sum(1)) ** 2)
        pw.append((np.abs(h) ** 2).sum(1))
    return np.array(co), np.array(pw)


def wave(pts, mics, room, f):
    """The summed response (real, imaginary) and power sum of each, single precision.

    Same physics as respond(), with the points taken one mic at a time so that
    a full map stays quick.
    """
    x, y, z = (np.asarray(v, np.float32) for v in pts)
    k = 2 * math.pi * f / C
    images = [(y, z, 1.0)]
    if room.get("floor"):
        images.append((y, -z, room["floor"]))
    if room.get("wall"):
        back = 2 * room["wallY"] - y
        images += [(back, z, room["wall"])] + ([(back, -z, room["floor"] * room["wall"])] if room.get("floor") else [])
    re, im, pw = (np.zeros(x.shape, np.float32) for _ in range(3))
    for m in mics:
        a, u = PATTERNS[m["pattern"]][1], axis(m)
        g, late = m["pol"] * 10 ** (m["gain"] / 20), m.get("delay", 0) / 1000 * C
        mr, mi = np.zeros(x.shape, np.float32), np.zeros(x.shape, np.float32)
        for iy, iz, amp in images:
            dx, dy, dz = x - m["x"], iy - m["y"], iz - m["z"]
            r = np.maximum(0.03, np.sqrt(dx * dx + dy * dy + dz * dz))
            grad = g * amp * (1 - a) * (dx * u[0] + dy * u[1] + dz * u[2]) / (r * r)
            flat, near = g * amp * a / r + grad, grad / (k * r)
            if m["pattern"] in TUBE:
                loss = tube(TUBE[m["pattern"]] * (1 - (dx * u[0] + dy * u[1] + dz * u[2]) / r), f).astype(np.float32)
                flat, near = flat * loss, near * loss
            ph = np.asarray(k * (r + late), np.float32)
            c, s = np.cos(ph), np.sin(ph)
            mr += flat * c - near * s
            mi -= flat * s + near * c
        re += mr
        im += mi
        pw += mr * mr + mi * mi
    return re, im, pw


def curves(pts, mics, room):
    """What the other mics do to each point, dB over BAND, (freq, point).

    Averaged over a third of an octave (about one critical band), because
    notches packed closer than that are not heard as separate holes.
    """
    n, half = len(BAND), 4
    co, pw = (np.vstack([np.zeros(v.shape[1]), np.cumsum(v, 0)]) for v in mix(pts, mics, room, BAND))
    a = np.maximum(0, np.arange(n) - half)
    b = np.minimum(n, np.arange(n) + half + 1)
    return db(np.maximum((co[b] - co[a]) / (pw[b] - pw[a]), 1e-4))


def ripple(pts, mics, room):
    """Standard deviation of that curve per point, in dB."""
    if len(mics) < 2:
        return np.zeros(len(np.atleast_2d(pts)))
    return curves(pts, mics, room).std(0)


def level(pts, mics, room):
    """Broadband pickup ignoring phase, dB re one on-axis mic at 1 m."""
    _, _, p, g, t = paths(pts, mics, room)
    h = p + g if t is None else (p + g) * tube_wide(t)
    return db((h * h).sum((0, 2)))


# ---- choir ---------------------------------------------------------------

def small(c):
    """How many singers a solo to quartet has; 0 for a choir."""
    return GROUPS[c.get("group", "choir")][1]


def shape(c):
    """The choir settings that apply: a small group is one row with no sections."""
    return {**c, "across": 1, "rows": 1, "gap": 0} if small(c) else c


def parts(c):
    """Short and full name of each section, or of each singer in a small group."""
    return [(str(i + 1), f"Singer {i + 1}") for i in range(small(c))] or PARTS


def width(c):
    c, n = shape(c), len(parts(c))
    return n * c["across"] * c["spacing"] + (n - 1) * c["gap"]


def choir(c):
    """Everyone singing. "moved" holds how far each one stands from the even grid."""
    if c.get("group") == "none":
        return []
    c, tags, moved = shape(c), parts(c), c.get("moved", {})
    out, n = [], len(tags) * c["across"]
    w = (n - 1) * c["spacing"] + (len(tags) - 1) * c["gap"]
    for row in range(c["rows"]):
        for i in range(n):
            s = i // c["across"]
            dx, dy = moved.get(str(len(out)), (0, 0))
            y = row * c["depth"] + dy
            step = min(c["rows"] - 1, max(0, round(y / c["depth"]))) if dy else row  # the riser they now stand on
            out.append({"s": s, "row": row, "i": i, "tag": tags[s][0],
                        "p": (i * c["spacing"] + s * c["gap"] - w / 2 + dx, y, 1.5 + step * c["rise"])})
    return out


def aim(c, y, z):
    """Tilt, in degrees, that points a mic at the middle of the choir's depth."""
    c = shape(c)
    back, bz = (c["rows"] - 1) * c["depth"] * 0.6, 1.5 + (c["rows"] - 1) * c["rise"] * 0.6
    return math.floor(math.atan2(z - bz, back - y) / RAD + 0.5)


# starting height in metres from the floor, and how far it can go
MOUNTS = {"stand": ("On a stand", 2.2, 4.0), "hang": ("Hanging from above", 3.0, 12.0)}


def highest(m):
    """How high this mic can be. A worn one is wherever its singer is."""
    return 12.0 if m["type"] in WORN else MOUNTS[m["mount"]][2]


def mount(m, how, c):
    """Put a mic on a stand or hang it, at a usual height, aimed at the choir."""
    c = shape(c)
    m["mount"], m["z"] = how, MOUNTS[how][1]
    m["tilt"] = max(-90, min(90, aim(c, m["y"], m["z"]))) if m["y"] < (c["rows"] - 1) * c["depth"] * 0.6 else 90


def mic(**o):
    return {"type": "pencil", "mount": "stand", "x": 0.0, "y": -1.0, "z": 2.2, "az": 0, "tilt": 25, "pattern": "cardioid",
            "gain": 0.0, "pol": 1, "delay": 0.0, "on": True, "model": "", **o}


CLOSE = 0.3  # m from a soloist's mouth to their own mic


def cm(v):
    """Round to a centimetre, halves away from zero so left and right mirror."""
    return math.copysign(math.floor(abs(v) * 100 + 0.5) / 100, v)


def spread(c, n, y=-1.0, z=2.2, tilt=None):
    """n mics spread evenly over the choir, all aimed at the same row."""
    w = width(c)
    if tilt is None:
        tilt = aim(c, y, z)
    return [mic(x=cm(-w / 2 + w * (i + 0.5) / n), y=y, z=z, tilt=tilt) for i in range(n)]


def each(c):
    """The usual starting point: a mic per section, or a close one per singer."""
    if not small(c):
        return spread(c, 4)
    return [mic(type="wired", x=cm(q["p"][0]), y=cm(q["p"][1] - CLOSE), z=1.5, tilt=0) for q in choir(c)]


def assess(mics, singers, room):
    """Everything the choir view reports about a layout."""
    on = [m for m in mics if m["on"]]
    pts = [s["p"] for s in singers]
    if not on:
        z = np.zeros(len(pts))
        return {"rip": z, "lev": z, "bad": 0, "spread": 0.0, "nom": 0.0, "open": 0}
    nom = float(db(sum(10 ** (m["gain"] / 10) for m in on)))
    if not pts:
        return {"rip": np.zeros(0), "lev": np.zeros(0), "bad": 0, "spread": 0.0, "nom": nom, "open": len(on)}
    rip, lev = ripple(pts, on, room), level(pts, on, room)
    return {"rip": rip, "lev": lev, "bad": int((rip > CLEAN).sum()), "spread": float(lev.max() - lev.min()),
            "nom": nom, "open": len(on)}


def pos(m):
    return (m["x"], m["y"], m["z"])


def pair(p, a, b):
    """Two mics hearing one voice: arrival gap, level gap, first notches."""
    (ra, da, pa, ga, ta), (rb, d_b, pb, gb, tb) = (
        [0.0 if v is None else float(v[0, 0, 0]) for v in paths(p, [m], {})] for m in (a, b))
    pa, ga = (v * float(tube_wide(ta)) for v in (pa, ga))
    pb, gb = (v * float(tube_wide(tb)) for v in (pb, gb))
    sa, sb, dt = pa + ga, pb + gb, abs(da - d_b) / C
    flipped = sa * sb < 0
    k = 2 * math.pi * log_freqs(100, 2000, 24) / C
    # phase gap from 100 Hz to 2 kHz once travel time is taken out
    ph = np.abs(np.arctan2(-ga / (k * ra), sa) - np.arctan2(-gb / (k * rb), sb))
    return {
        "dt": dt,
        "dl": 20 * math.log10(max(abs(sa), 1e-9) / max(abs(sb), 1e-9)),
        "notches": [(n + 1 if flipped else n + 0.5) / dt for n in range(3)] if dt > 1e-6 else [],
        "flipped": flipped,
        "phase": float(np.minimum(ph, 2 * math.pi - ph).mean() / RAD),
    }


def proximity(pattern, r, f=100):
    """Bass lift on axis, dB."""
    b, r = 1 - PATTERNS[pattern][1], max(r, 0.03)  # the same closest distance as paths()
    return float(db(1 + (b * C / (2 * math.pi * f * r)) ** 2))


def capsule(pattern):
    """Textbook figures for a capsule. Shotguns are worked out at 1 kHz."""
    if pattern in TUBE:
        th = np.linspace(0, math.pi, 3601)
        v = np.abs(response(pattern, np.cos(th)))
        q = 2 / float((((v[1:] ** 2 * np.sin(th[1:])) + (v[:-1] ** 2 * np.sin(th[:-1]))) / 2 * np.diff(th)).sum())
        low = int(np.argmax((v[1:-1] < v[:-2]) & (v[1:-1] <= v[2:]))) + 1
        return {"cover": 2 * math.degrees(th[np.argmax(v < 10 ** (-6 / 20))]), "null": math.degrees(th[low]),
                "rear": 20 * math.log10(max(v[-1], 1e-6)), "di": float(db(q)), "reach": math.sqrt(q)}
    a = PATTERNS[pattern][1]
    b = 1 - a

    def at(x):
        c = (x - a) / b if b else 2
        return math.acos(c) / RAD if -1 <= c <= 1 else None

    half, q = at(10 ** (-6 / 20)), 1 / (a * a + b * b / 3)
    return {"cover": 360.0 if half is None else 2 * half, "null": at(0) if a <= 0.5 else None,
            "rear": None if abs(a - b) < 1e-6 else 20 * math.log10(abs(a - b)),
            "di": float(db(q)), "reach": math.sqrt(q)}


def balance(mics, singers, room):
    """Even out the zones: each mic is judged on the singers nearest to it."""
    on = [m for m in mics if m["on"]]
    if not on or not singers:
        return
    pts = np.array([s["p"] for s in singers])
    near = np.linalg.norm(pts[:, None] - np.array([pos(m) for m in on]), axis=2).argmin(1)
    used = sorted(set(near.tolist()))
    for _ in range(40):
        lev = level(pts, on, room)
        z = {j: lev[near == j].mean() for j in used}
        avg = sum(z.values()) / len(z)
        for j in used:
            on[j]["gain"] = float(np.clip(on[j]["gain"] - 0.5 * (z[j] - avg), -18, 12))
    top = max(m["gain"] for m in on)
    for m in on:
        m["gain"] = max(-18.0, round(m["gain"] - top, 1)) + 0.0


# ---- wedge feedback loop -------------------------------------------------
# All wedges carry one mix and every open mic feeds it at equal gain, so loop
# gain is the sum over mics and wedges of the wedge-to-mic response.

FACE = 0.18  # -15 dB: what still gets in at a null, off the singer's face and hand
WEDGE_Z = 0.3


def held(p):
    """Where a performer's mic is. They face the audience (-y) unless turned."""
    t, pose = p.get("turn", 0), p["pose"]
    m = {"x": p["x"], "y": p["y"], "z": 1.5, "az": t, "tilt": -35, "pattern": p["pattern"]}
    if pose == "low":
        m.update(x=p["x"] + 0.25 * math.sin((180 + t) * RAD), y=p["y"] - 0.25 * math.cos(t * RAD), z=0.9, az=180 + t, tilt=40)
    elif pose == "lav":
        m.update(z=1.3, tilt=-80)
    elif pose == "over":
        m.update(z=2.2, tilt=25)
    elif pose == "cup":
        m["pattern"] = "omni"
    return m


def reach_of(p):
    return p.get("reach") or TYPES[p["type"]]["reach"]


def worked(p, reach):
    """The performer with the page's mouth-to-mic distance, which only handhelds follow."""
    return {**p, "reach": reach} if p["type"] in ("wired", "wireless") else p


def hop(p, x, y, wx, wy):
    """Distance and amplitude from wedges to one mic. x, y, wx, wy broadcast."""
    m = held(p)
    u, a = axis(m), PATTERNS[m["pattern"]][1]
    dx, dy = wx - (x + m["x"] - p["x"]), wy - (y + m["y"] - p["y"])
    dz = WEDGE_Z - m["z"]
    r = np.maximum(0.2, np.sqrt(dx * dx + dy * dy + dz * dz))
    cap = a + (1 - a) * (dx * u[0] + dy * u[1] + dz * u[2]) / r
    # the wedge fires upstage and up at 45 degrees; output falls off its axis
    out = np.maximum(0.2, ((1 - (dy + dz) * math.sqrt(0.5) / r) / 2) ** 1.5)
    # distance from the mouth is made up with gain
    g = 10 ** (p.get("trim", 0) / 20) * reach_of(p) / 5
    return r, g * out * np.hypot(cap, FACE) / r


def hops(performers, wedges):
    wx, wy = np.array([w["x"] for w in wedges], float), np.array([w["y"] for w in wedges], float)
    h = [hop(p, p["x"], p["y"], wx, wy) for p in performers]
    return np.array([v[0] for v in h]), np.array([v[1] for v in h])


def power(performers, wedges):
    if not performers or not wedges:
        return 0.0
    return float((hops(performers, wedges)[1] ** 2).sum())


def loop(on, wedges, ref, margin=10.0, reach=5, automix=False):
    """Loop gain with these mics open, after tuning with ref to -margin dB."""
    on = [worked(p, reach) for p in on]
    share = 1 / len(on) if automix else 1
    base = power([ref], wedges)

    def total(ps):
        r, amp = hops(ps, wedges)
        k = 2 * math.pi * LOOP[:, None] / C
        return np.abs((amp.ravel() * np.exp(-1j * k * r.ravel())).sum(1)) ** 2

    # tuning only cuts: peaks above the average come down, holes stay
    v = db(total(on) * share / np.maximum(total([ref]), base)) - margin
    i = np.arange(1, len(v) - 1)
    peaks = i[(v[i] >= v[i - 1]) & (v[i] > v[i + 1])]
    peaks = peaks[np.argsort(-v[peaks])]
    return {"avg": float(db(power(on, wedges) * share / base)) - margin, "v": v, "top": float(v.max()),
            "peaks": [float(LOOP[j]) for j in peaks], "parts": [power([p], wedges) for p in on]}
