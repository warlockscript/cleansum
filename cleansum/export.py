"""Export: a report with the map, the figures, the checks and every mic's settings, as PDF or as one HTML file."""

import base64
from html import escape

from PySide6.QtCore import QBuffer, QIODevice, QMarginsF, QUrl
from PySide6.QtGui import QPageSize, QPdfWriter, QTextDocument

from . import APP, AUTHOR, __version__, advice
from . import engine as N

ENDINGS = (".pdf", ".html", ".htm")
STYLE = """
body { font-family: "Segoe UI", system-ui, sans-serif; color: #1d1129; }
h1 { font-size: 20pt; } h2 { font-size: 13pt; }
.mute { color: #6b5f75; } th { color: #6b5f75; text-align: left; }
"""
SCREEN = """
body { max-width: 1000px; margin: 32px auto; padding: 0 20px; line-height: 1.45; }
img { width: 100%; height: auto; } table { border-collapse: collapse; width: 100%; font-size: 14px; }
td, th { padding: 7px 10px 7px 0; border-bottom: 1px solid #e3dbe6; vertical-align: top; } .wide { overflow-x: auto; }
@media print { body { margin: 0; max-width: none; } tr, img { break-inside: avoid; } }
"""


def place(v, less, more):
    return "0.00" if abs(v) < 0.005 else f"{abs(v):.2f} {less if v < 0 else more}"


def choir_rows(s):
    rows = [("Mic", "Model or type", "Pattern", "From centre, m", "From front row, m", "Height, m", "Tilt", "Gain")]
    for i, m in enumerate(s["mics"]):
        height = "worn" if m["type"] in N.WORN else f"{m['z']:.2f}, {'hanging' if m['mount'] == 'hang' else 'on a stand'}"
        gain = f"{advice.sg(m['gain'])} dB" + (", flipped" if m["pol"] < 0 else "") + (f", {m['delay']:g} ms" if m["delay"] else "")
        rows.append((i + 1, advice.name(m) or N.TYPES[m["type"]]["name"], N.PATTERNS[m["pattern"]][0], place(m["x"], "left", "right"),
                     place(m["y"], "in front", "behind"), height, f"{m['tilt']:g}°", gain if m["on"] else "Muted"))
    return rows


def stage_rows(s):
    rows = [("No.", "Model or type", "Pattern", "From centre, m", "From wedge line, m", "Held", "Extra gain")]
    for i, p in enumerate(s["perfs"]):
        rows.append((i + 1, advice.name(p) or N.TYPES[p["type"]]["name"], N.PATTERNS[p["pattern"]][0], place(p["x"], "left", "right"),
                     place(p["y"], "towards the audience", "upstage"), N.POSES[p["pose"]], f"{advice.sg(p['trim'])} dB" if p["on"] else "Muted"))
    for i, w in enumerate(s["wedges"]):
        rows.append((f"W{i + 1}", "Wedge", "", place(w["x"], "left", "right"), place(w["y"], "towards the audience", "upstage"), "", ""))
    return rows


def report(s, page, r, title, picture, for_pdf):
    """The report's HTML. Qt's text engine draws the PDF from it, so it keeps to plain tables."""
    rows = choir_rows(s) if page == "choir" else stage_rows(s)
    area = s["area" if page == "choir" else "warea"]
    cells = lambda tag, row: "".join(f"<{tag}>{escape(str(v))}</{tag}>" for v in row)  # noqa: E731
    table = '<table width="100%" cellspacing="0" cellpadding="3">' if for_pdf else "<table>"
    out = [f"<h1>{escape(r['head'])}</h1>", f"<p class='mute'>{escape(r['sub'])}</p>", picture,
           f"<p class='mute'>Area {area['w']:g} by {area['d']:g} m. Grid squares are 1 m.</p>"]
    if r["figs"]:
        out += ["<h2>Figures</h2>", table, *(f"<tr><td><b>{escape(f['value'])}</b></td><td>{escape(f['label'])}</td></tr>" for f in r["figs"]), "</table>"]
    if r["issues"]:
        out += ["<h2>Checks</h2>", *(f"<p><b>{escape(q['sev'])}: {escape(q['title'])}.</b> {escape(q['text'])}</p>" for q in r["issues"])]
    if len(rows) > 1:
        out += [f"<h2>{'Mics' if page == 'choir' else 'Mics and wedges'}</h2><div class='wide'>", table, f"<tr>{cells('th', rows[0])}</tr>",
                *(f"<tr>{cells('td', q)}</tr>" for q in rows[1:]), "</table></div>"]
    out.append(f"<p class='mute'>{APP} {__version__}, by {escape(AUTHOR)}. Calculated, not measured: confirm by ear.</p>")
    style = STYLE + ("body, td, th { font-size: 9pt; }" if for_pdf else SCREEN)
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{escape(title)}</title><style>{style}</style></head><body>{''.join(out)}</body></html>")


def write(path, image, s, page, r):
    """Raises OSError if the file cannot be written."""
    title = f"{APP}: {path.stem}"
    if path.suffix.lower() != ".pdf":
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(buf, "PNG")
        data = base64.b64encode(bytes(buf.data())).decode()
        path.write_text(report(s, page, r, title, f'<img alt="Map" src="data:image/png;base64,{data}">', False), encoding="utf-8")
        return
    with path.open("ab"):  # says why it cannot be written, for example while a reader has it open
        pass
    pdf = QPdfWriter(str(path))
    pdf.setTitle(title)
    pdf.setCreator(f"{APP} {__version__}")
    pdf.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    pdf.setPageMargins(QMarginsF(0, 0, 0, 0))  # Qt's text engine adds its own 2 cm
    doc = QTextDocument()
    doc.addResource(QTextDocument.ResourceType.ImageResource, QUrl("map"), image)
    doc.setHtml(report(s, page, r, title, '<p><img src="map" width="600"></p>', True))
    doc.print_(pdf)
