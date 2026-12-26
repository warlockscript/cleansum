"""Turns results into the figures, checks and sentences shown on screen."""

import math

import numpy as np

from . import engine as N
from .library import BY_ID, preamp
from .state import REF, perf


def f1(v):
    return f"{0.0 if abs(v) < 0.05 else v:.1f}"


def sg(v):
    return ("+" if v >= 0.05 else "") + f1(v)


def hz(f):
    return f"{round(f / 1000, 2):g} kHz" if f >= 1000 else f"{round(f)} Hz"


def plural(n, w):
    return f"{n} {w}{'' if n == 1 else 's'}"


def issue(sev, title, text, action="", button=""):
    return {"sev": sev, "title": title, "text": text, "action": action, "button": button}


def fig(value, label):
    return {"value": str(value), "label": label}


def name(m):
    b = BY_ID.get(m.get("model"))
    return f"{b['brand']} {b['model']}" if b else ""


def gains(mics):
    """What to set on the console, with the preamp offset for known models."""
    out = []
    for i, m in enumerate(mics):
        off = preamp(m["model"])
        note = name(m)
        if note and off is not None:
            note += f", preamp {sg(off)} dB vs an SM58"
        elif note:
            note += ", sensitivity not listed"
        out.append({"mic": f"Mic {i + 1}", "gain": f"{sg(m['gain'])} dB" if m["on"] else "Muted", "note": note})
    return out


def choir(s, singers, res, four):
    """four is the same choir with one mic per section, or per singer in a small group."""
    if not singers:
        n = res["open"]
        return {"head": plural(n, "open mic") + ", nobody singing yet" if n else "An empty stage", "figs": [],
                "sub": "Choose who is singing, then add mics." if not s["mics"] else "Choose who is singing to see how their voices are picked up.",
                "issues": [issue("Good", "Nothing to check yet", "The checks start once there are singers and mics.")]}
    base, n = four["open"], res["open"]
    each = "singer" if N.small(s["c"]) else "section"
    even, cost, total = four["spread"] - res["spread"], res["nom"] - four["nom"], len(singers)
    if not n:
        head = "No mics are open"
    elif n > base and cost > 0:
        one = "s" if n - base == 1 else ""
        head = f"{plural(n - base, 'extra mic')} cost{one} {f1(cost)} dB before feedback"
        if len(singers) > 1:
            head += f" and gain{one} {f1(even) + ' dB of' if even > 0.05 else 'no'} evenness"
    else:
        head = f"{plural(n, 'mic')}: {total - res['bad']} of {plural(total, 'voice')} stay{'s' if total == 1 else ''} clean"
    figs = [fig(n, f"open mics for {plural(base, each)}"), fig(res["bad"], f"voices coloured or hollow, of {total}"),
            fig(f1(res["spread"]) + " dB" if n else "n/a", "between loudest and quietest singer"),
            fig(f1(res["nom"]) + " dB" if n else "n/a", "feedback margin lost, compared with one mic")]
    return {"head": head, "figs": figs, "issues": choir_checks(s, singers, res, cost),
            "sub": "One voice needs one mic. Any other open mic hears it later, which colours it, and costs level before feedback." if total == 1 else
                   ("Compared with one close mic per singer, 30 cm from the mouth. " if each == "singer" else
                    "Compared with one mic per section for soprano, alto, tenor and bass. ")
                   + f"{res['bad']} of {total} voices are coloured here, against {four['bad']} with {base}."}


def nearest(m, singers):
    return min(math.dist(q["p"], N.pos(m)) for q in singers)


def choir_checks(s, singers, res, cost):
    out, base = [], len(N.parts(s["c"]))
    each = "singer" if N.small(s["c"]) else "section"
    pts = [{"m": m, "i": i + 1, "d": nearest(m, singers)} for i, m in enumerate(s["mics"]) if m["on"]]
    n = len(pts)
    if n > base:
        out.append(issue("Fix", f"{n} mics for {plural(base, each)}", "Each doubling of open mics costs 3 dB before feedback. "
                         + (f"Going back to one per {each} returns {f1(cost)} dB." if cost > 0 else "Turning them down hides that cost, but the overlap stays."),
                         "each", f"Use one per {each}"))
    close = []
    if n > 1:
        at = np.array([N.pos(p["m"]) for p in pts], float)
        gaps = np.sqrt(((at[:, None] - at) ** 2).sum(-1)).round(9)  # rounded, so equal gaps stay equal
        np.fill_diagonal(gaps, np.inf)
        for p, row in zip(pts, gaps):
            q = pts[int(row.argmin())]
            gap, need = float(row.min()), 3 * max(p["d"], q["d"])
            if gap < need:
                close.append((gap / need, gap, need, p["i"], q["i"]))
    if close:
        _, gap, need, i, j = min(close)
        wide = "" if n > base else " Stand farther apart, or bring each mic closer to its singer." if each == "singer" else " A wide choir rarely meets 3:1 in full. Moving the mics closer helps, but the back row gets quieter."
        out.append(issue("Fix" if n > base else "Watch", f"{len(close)} of {n} mics break the 3:1 rule",
                         f"Worst: mics {i} and {j} are {gap:.1f} m apart. At this distance from the singers they need {need:.1f} m.{wide}"))
    most = -1 if sum(p["m"]["pol"] for p in pts) < 0 else 1
    flipped = [str(p["i"]) for p in pts if p["m"]["pol"] != most]
    if flipped:
        out.append(issue("Fix", f"Polarity is flipped on mic {', '.join(flipped)}", "Once travel time is removed, it is still about 180° "
                         "from the others, so voices shared with a neighbour lose their low end.", "unflip", "Flip back"))
    near = next((p for p in pts if p["d"] < N.CLOSE - 0.01 and p["m"]["pattern"] != "omni"), None)
    if near:
        out.append(issue("Watch", f"Mic {near['i']} is {round(near['d'] * 100)} cm from a singer", "Proximity effect lifts 100 Hz by about "
                         f"{f1(N.proximity(near['m']['pattern'], near['d']))} dB. Back off, or use a low cut."))
    if n:
        sec = [float(np.mean([v for v, q in zip(res["lev"], singers) if q["s"] == i])) for i in range(base)]
        names = [q[1] for q in N.parts(s["c"])]
        hi, lo = sec.index(max(sec)), sec.index(min(sec))
        if sec[hi] - sec[lo] > 3:
            out.append(issue("Watch", f"{names[lo]} is {f1(sec[hi] - sec[lo])} dB under {names[hi].lower()}",
                             f"The {each}s are picked up unevenly before anyone touches a fader.", "balance", "Auto-balance"))
    front = -min(3, s["area"]["d"] / 2)
    side = max(abs(q["p"][0]) for q in singers)
    if side > s["area"]["w"] / 2 or max(q["p"][1] for q in singers) > s["area"]["d"] + front or min(q["p"][1] for q in singers) < front:
        out.append(issue("Watch", "Some singers stand outside the area",
                         f"They need about {2 * side + s['c']['spacing']:.1f} m of width. Enlarge the area or tighten the spacing."))
    lost = [str(p["i"]) for p in pts if abs(p["m"]["x"]) > s["area"]["w"] / 2 or not front <= p["m"]["y"] <= s["area"]["d"] + front]
    if lost:
        out.append(issue("Watch", f"Outside the map: mic {', '.join(lost)}", "Still open and still counted. Enlarge the area to see and move them."))
    return out or [issue("Good", "Nothing to flag", "Spacing, polarity, distance and balance are all within limits.")]


def voice(s, singers, res):
    if not singers:
        return ""
    if s["singer"] < 0:
        return "Click a singer on the map to see what the mix does to their voice."
    q = singers[s["singer"]]
    who = N.parts(s["c"])[q["s"]][1]
    if not N.small(s["c"]):
        who += f", row {q['row'] + 1}, number {q['i'] % s['c']['across'] + 1}"
    r = float(res["rip"][s["singer"]])
    out = f"{who}: {N.grade(r)}, {f1(r)} dB of ripple. "
    rank = sorted(((float(N.level(q["p"], [m], {})[0]), i) for i, m in enumerate(s["mics"]) if m["on"]), reverse=True)
    if len(rank) > 1:
        (_, i), (_, j) = rank[:2]
        p = N.pair(q["p"], s["mics"][i], s["mics"][j])
        out += f"Loudest in mic {i + 1}; mic {j + 1} hears it {f1(abs(p['dl']))} dB lower and {p['dt'] * 1000:.2f} ms apart"
        both = abs(p["dl"]) < 10 and 1e-4 <= p["dt"] <= 0.02
        out += f", so those two notch at {', '.join(hz(v) for v in p['notches'])}." if both else "."
    return out + (" Click another singer on the map to change this." if len(singers) > 1 else "")


def capsule(m, distance):
    c = N.capsule(m["pattern"])
    rear = "null" if c["rear"] is None else f1(c["rear"]) + " dB"
    rows = [("Coverage angle, to -6 dB", f"{round(c['cover'])}°"), ("Deepest null", "none" if c["null"] is None else f"{round(c['null'])}° off axis"),
            ("Pickup from behind", rear), ("Rejects room sound by", f1(c["di"]) + " dB"), ("Reach, compared with omni", f"{c['reach']:.2f}×"),
            ("Bass lift at 100 Hz from 10 cm", f1(N.proximity(m["pattern"], 0.1)) + " dB"),
            ("Bass lift here", f1(N.proximity(m["pattern"], distance)) + " dB")]
    off = preamp(m["model"])
    if off is not None:
        rows.append(("Preamp for the same level as an SM58", sg(off) + " dB"))
    return [{"name": a, "value": b} for a, b in rows]


# ---- wireless and wedges -------------------------------------------------

LADDER = [("Wired, on its stand", {}), ("Wireless, same spot and gain", {}), ("Receiver 6 dB hotter", {"trim": 6}),
          ("Singer steps to 0.75 m", {"y": 0.75}), ("Singer turns away", {"turn": 180}), ("Supercardioid head", {"pattern": "super"}),
          ("Grille cupped", {"pose": "cup"}), ("Lowered, still open", {"pose": "low"}), ("Headset, omni", {"type": "headset", "pattern": "omni"}),
          ("Lavalier, omni", {"type": "lav", "pose": "lav", "pattern": "omni"})]
POSE = {"mouth": "at the mouth", "low": "lowered", "cup": "cupped", "lav": "on the chest", "over": "overhead"}


def bar(label, pct, hot, value):
    return {"label": label, "pct": max(0.0, min(1.0, pct / 100)), "hot": bool(hot), "value": value}


def idle(p):
    return p["pose"] in ("low", "cup")


def ladder(margin):
    base, w = perf(), [{"x": 0, "y": 0}]
    b0, out = N.power([base], w), []
    for label, change in LADDER:
        v = float(N.db(N.power([{**base, **change}], w) / b0))
        out.append(bar(label, v / 30 * 100, v > margin, sg(v) + " dB"))
    return out


def wire(s):
    """Everything on the wedge page. Returns the texts and the loop result."""
    o, wedges = s["w"], s["wedges"]
    on = [(i, p) for i, p in enumerate(s["perfs"]) if p["on"]]
    ps = [p for _, p in on]
    out = {"ladder": ladder(o["margin"]), "ladderNote": f"Coral bars use up more than the {f1(o['margin'])} dB margin set at soundcheck.",
           "sub": "", "figs": [], "issues": [], "share": []}
    if not ps or not wedges:
        if not s["perfs"] and not wedges:
            return {**out, "head": "An empty stage", "sub": "Add mics and wedges to see how close they are to feedback."}, None
        return {**out, "head": "No mics are open" if wedges else "No wedges on stage"}, None

    def run(q, **x):
        return N.loop(q, wedges, REF, **{"margin": o["margin"], "reach": o["reach"], "automix": o["automix"], **x})

    r = run(ps)
    ring, n = r["top"] >= 0, len(ps)
    mics = plural(n, "open mic")
    out["head"] = (f"{mics} {'pushes' if n == 1 else 'push'} the wedges {f1(r['top'])} dB past feedback" if ring
                   else f"{mics} {'leaves' if n == 1 else 'leave'} {f1(-r['top'])} dB before feedback")
    out["sub"] = f"The wedges were tuned with one wired cardioid, leaving {f1(o['margin'])} dB. " + (
        "The EQ is still there, but every other open mic adds a path it was never tuned for." if ring
        else "That still holds with the mics that are open now.")
    out["figs"] = [fig(n, f"open mics, {sum(not idle(p) for p in ps)} in use"),
                   fig(sg(r["avg"] + o["margin"]) + " dB", "average loop gain added since soundcheck"),
                   fig(sg(r["top"]) + " dB", "highest peak; above 0 can ring"),
                   fig(hz(r["peaks"][0] if r["peaks"] else 1000) if ring else "None", "most likely to ring first" if ring else "frequencies over the limit")]
    total = sum(r["parts"])
    share = sorted(((100 * v / total, i, p) for v, (i, p) in zip(r["parts"], on)), key=lambda q: -q[0])
    top = share[0][0]
    out["share"] = [bar(f"Mic {i + 1}, {POSE[p['pose']]}", v / top * 100, idle(p), f"{v:.0f}%") for v, i, p in share[:8]]
    if len(share) > 8:
        rest = sum(q[0] for q in share[8:])
        out["share"].append(bar(f"Other {len(share) - 8}", rest / top * 100, False, f"{rest:.0f}%"))
    out["issues"] = wire_checks(o, ps, wedges, r, run, ring)
    return out, {"now": r, "ref": N.loop([REF], wedges, REF, margin=o["margin"])}


def wire_checks(o, ps, wedges, r, run, ring):
    out = []

    def back(q, **x):
        return f1(r["avg"] - run(q, **x)["avg"])

    low, cup = [p for p in ps if p["pose"] == "low"], [p for p in ps if p["pose"] == "cup"]
    if low and len(low) < len(ps):
        out.append(issue("Fix", f"Mute the {len(low)} lowered {'mic' if len(low) == 1 else 'mics'}", "They point at the floor and the wedges. "
                         f"Muting them returns {back([p for p in ps if p['pose'] != 'low'])} dB on average.", "mutelow", "Mute them"))
    if cup:
        fixed = [{**p, "pose": "mouth"} if p["pose"] == "cup" else p for p in ps]
        out.append(issue("Fix", f"{plural(len(cup), 'mic')} cupped", "A hand over the grille blocks the rear ports, so a cardioid acts like an omni. "
                         f"Holding the body returns {back(fixed)} dB.", "uncup", "Uncup"))
    if not o["automix"] and len(ps) > 2:
        out.append(issue("Try", "Use an automixer", f"Sharing gain across {len(ps)} mics returns {back(ps, automix=True)} dB, "
                         "but idle mics must not be the loudest.", "auto", "Turn on"))
    if o["reach"] > 5 and any(p["type"] in ("wired", "wireless") for p in ps):
        out.append(issue("Fix", f"Handhelds are {o['reach']:g} cm from the mouth", f"Back at 5 cm you need less gain, which returns {back(ps, reach=5)} dB."))
    if len(ps) > 1:
        out.append(issue("Try", "Feed each wedge only the voices it needs", f"With one mix in {plural(len(wedges), 'wedge')}, every open mic can ring "
                         "all of them. In-ear monitors remove the loop."))
    where = f". Start around {', '.join(hz(v) for v in r['peaks'][:3])}." if ring else "."
    out.append(issue("Check", "Ring out with the real mics", "Tune with every mic that will be open, in the performers' hands, "
                     f"walking their real positions{where}"))
    return out


# ---- why it cancels ------------------------------------------------------

def why(y):
    a = 10 ** (-y["dl"] / 20) * (-1 if y["flip"] else 1)
    dt = y["dx"] / 100 / N.C
    ph = 2 * math.pi * y["f"] * dt
    p = 1 + a * a + 2 * a * math.cos(ph)
    lv, deg = float(N.db(p)), round(math.degrees(ph))
    past = f" ({deg % 360}° past full turns)" if deg >= 360 else ""
    text = f"{y['dx']:g} cm extra is {dt * 1000:.2f} ms. At {hz(y['f'])} that turns the second signal {deg}°{past}{', plus the polarity flip' if y['flip'] else ''}. "
    text += "The two mostly cancel. " if lv < -3 else "The two mostly reinforce. " if lv > 3 else "The two partly add. "
    if dt:
        text += f"Dips fall at {', '.join(hz((n + (1 if y['flip'] else 0.5)) / dt) for n in range(3))}, and keep repeating."
    else:
        text += "With no delay, a flip cancels every frequency." if y["flip"] else "With no delay, nothing cancels."
    result = "silence" if p < 1e-6 else sg(lv) + " dB"
    return {"eq": f"|1 {'−' if a < 0 else '+'} {abs(a):.2f}·e<sup>−j2πfΔt</sup>| = {result}", "text": text, "a": a, "dt": dt, "ph": ph}
