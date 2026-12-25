"""Draws the app icon: two cardioid pickups overlapping, coral where they do.

Writes cleansum/icon.png, packaging/cleansum.svg, .ico and .icns, and the website icon.
Run it only when the drawing changes; the results are kept in the repository.
"""

import math
import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QPointF, QRectF
from PySide6.QtGui import QGuiApplication, QImage, QPainter, QPainterPath, QPolygonF
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent.parent


def lobe(cx, size, base):
    pts = []
    for d in range(0, 360, 3):
        a = math.radians(d)
        r = size * (1 + math.cos(a))
        pts.append(QPointF(cx + r * math.sin(a), base - r * 1.32 * math.cos(a)))
    path = QPainterPath()
    path.addPolygon(QPolygonF(pts))
    path.closeSubpath()
    return path


def data(path):
    return "M" + "L".join(f"{p.x():.1f} {p.y():.1f}" for polygon in path.toSubpathPolygons() for p in polygon) + "Z"


def svg(small=False):
    """small: fewer, heavier shapes, so 16 to 32 pixels stay readable."""
    gap, size, base, stroke = (66, 110, 398, 24) if small else (68, 100, 350, 11)
    a, b = lobe(256 - gap, size, base), lobe(256 + gap, size, base)
    line = f'fill="none" stroke="#fff" stroke-width="{stroke}" stroke-linejoin="round"'

    def fade(name, top, low):
        return (f'<linearGradient id="{name}" x1="0" y1="0" x2="0" y2="512" gradientUnits="userSpaceOnUse">'
                f'<stop offset="0" stop-color="{top}"/><stop offset="1" stop-color="{low}"/></linearGradient>')

    mics = "" if small else "".join(
        f'<path d="M{x - 17} {base + 30}L{x - 11} {base + 104}L{x + 11} {base + 104}L{x + 17} {base + 30}Z" fill="#fff"/>'
        f'<rect x="{x - 25}" y="{base - 26}" width="50" height="54" rx="25" fill="#fff" stroke="#3d1a50" stroke-width="7"/>' for x in (256 - gap, 256 + gap))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><defs>{fade("t", "#6d3a88", "#2a1038")}'
            f'{fade("w", "#7cc0ff", "#2b78cf")}{fade("c", "#ff7d6b", "#f04a3a")}</defs>'
            f'<rect x="8" y="8" width="496" height="496" rx="112" fill="url(#t)"/>'
            f'<path d="{data(a)}" fill="url(#w)"/><path d="{data(b)}" fill="url(#w)"/><path d="{data(a.intersected(b))}" fill="url(#c)"/>'
            f'<path d="{data(a)}" {line}/><path d="{data(b)}" {line}/>{mics}</svg>\n')


def png(renderer, size):
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(0)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    renderer.render(p, QRectF(0, 0, size, size))
    p.end()
    out = QByteArray()
    buf = QBuffer(out)
    buf.open(QBuffer.OpenModeFlag.WriteOnly)
    image.save(buf, "PNG")
    return out.data()


def main():
    app = QGuiApplication([])
    text = svg()
    (ROOT / "packaging" / "cleansum.svg").write_text(text, encoding="utf-8", newline="\n")
    (ROOT / "website" / "img" / "icon.svg").write_text(text, encoding="utf-8", newline="\n")
    draw, tiny = (QSvgRenderer(QByteArray(t.encode())) for t in (text, svg(small=True)))
    (ROOT / "cleansum" / "icon.png").write_bytes(png(draw, 256))
    sizes = (16, 20, 24, 32, 40, 48, 64, 128, 256)
    images = [png(tiny if s <= 32 else draw, s) for s in sizes]
    head, at = struct.pack("<3H", 0, 1, len(sizes)), 6 + 16 * len(sizes)
    for s, d in zip(sizes, images):
        head += struct.pack("<4B2H2I", s % 256, s % 256, 0, 0, 1, 32, len(d), at)
        at += len(d)
    (ROOT / "packaging" / "cleansum.ico").write_bytes(head + b"".join(images))
    parts = b"".join(k + struct.pack(">I", len(d) + 8) + d for k, d in ((k, png(draw, s)) for k, s in ((b"ic07", 128), (b"ic08", 256), (b"ic09", 512), (b"ic10", 1024))))
    (ROOT / "packaging" / "cleansum.icns").write_bytes(b"icns" + struct.pack(">I", len(parts) + 8) + parts)
    del app


main()
