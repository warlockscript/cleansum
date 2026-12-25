"""The microphone list: published specs with a link to where each came from."""

import json
import math
from pathlib import Path

from .engine import PATTERNS

MICS = json.loads((Path(__file__).parent / "mics.json").read_text(encoding="utf-8"))["mics"]
BY_ID = {m["id"]: m for m in MICS}
KINDS = {
    "handheld": "Handhelds",
    "head": "Wireless heads and capsules",
    "headset": "Headsets",
    "lavalier": "Lavaliers",
    "pencil": "Choir: pencil condensers",
    "large": "Choir: large-diaphragm condensers",
    "shotgun": "Choir: shotguns",
    "choir": "Choir: small hanging mics",
    "stand": "Instrument and broadcast mics",
}
CHOIR = ("pencil", "large", "shotgun", "choir")
# how each kind is used in the planner
AS_TYPE = {"handheld": "wired", "head": "wireless", "headset": "headset", "lavalier": "lav", "pencil": "pencil", "large": "large",
           "shotgun": "shotgun", "choir": "choir", "stand": "wired"}


def specs(m):
    """One readable line of figures. Anything the maker does not state is left out."""
    out = [" or ".join(PATTERNS[p][0] for p in m["patterns"])]
    if m["lo"] and m["hi"]:
        out.append(f"{m['lo']:g} Hz to {m['hi'] / 1000:g} kHz")
    if m["sens"]:
        out.append(f"{m['sens']:g} mV/Pa")
    if m["spl"]:
        out.append(f"max {m['spl']:g} dB SPL")
    return ", ".join(out)


def groups(text="", kind=""):
    """Brands with their matching mics, grouped by kind inside each brand."""
    words, brands = text.lower().split(), {}
    for m in MICS:
        hay = f"{m['brand']} {m['model']} {m['note']} {KINDS[m['kind']]} {specs(m)}".lower()
        if (not kind or m["kind"] == kind or kind == "allchoir" and m["kind"] in CHOIR) and all(w in hay for w in words):
            brands.setdefault(m["brand"], []).append(m)
    out = []
    for brand, ms in brands.items():
        rows = []
        for k, title in KINDS.items():
            part = [m for m in ms if m["kind"] == k]
            rows += [{"id": m["id"], "model": m["model"], "specs": specs(m), "note": m["note"], "source": m["source"],
                      "checked": m["checked"], "heading": title if i == 0 else ""} for i, m in enumerate(part)]
        out.append({"brand": brand, "count": len(ms), "rows": rows})
    return out


SM58 = BY_ID["shure-sm58"]["sens"]


def preamp(model):
    """Preamp change, in dB, that gives this model the same level as an SM58.

    Sensitivity differs from maker to maker even between mics with the same
    pattern, so the same fader needs a different preamp setting. None when the
    maker's figure is not in the list.
    """
    sens = BY_ID.get(model, {}).get("sens")
    return None if not sens else -20 * math.log10(sens / SM58)
