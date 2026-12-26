"""python3 test/figure2.py <inputs folder> <PDF of the published paper> <out folder>
Written in the second check, after the main number was seen. It compares our 761 occupations with the dots of the printed Figure 2.
It explains the miss and does not change the main result. Needs PyMuPDF and scipy. The PDF is not in this repository."""
import os
import sys

import fitz
import numpy as np
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import sml  # noqa: E402

I, PDF, OUT = sys.argv[1:4]
dwa, _ = sml.activity_scores(os.path.join(I, "package", "cf_report_DWAS_input.csv"), os.path.join(I, "package", "cf_report_DWAS_physical_input.csv"))
occ = sml.occupation_scores(sml.task_scores(dwa, os.path.join(I, "onet", "db_22_1_text.zip")), list(dwa.columns))
j = sml.wage_correlations(occ, sml.read_wages(os.path.join(I, "bls", "national_M2016_dl.xlsx")))[2].reset_index(drop=True)

page = fitz.open(PDF)[3]  # p. 46
DPI, LEFT, TOP = 600, 264, 74
k = DPI / 72
pic = page.get_pixmap(dpi=DPI, clip=fitz.Rect(LEFT, TOP, 472, 359))
a = np.frombuffer(pic.samples, np.uint8).reshape(pic.h, pic.w, pic.n)[:, :, :3].astype(int)
red = (a[:, :, 0] - a[:, :, 1] > 90) & (a[:, :, 0] > 150)

# axes from the tick marks drawn in the PDF: scores 3.1 to 3.9, percentiles 0 to 100
marks = [d["rect"] for d in page.get_drawings() if LEFT < d["rect"].x0 < 472 and TOP < d["rect"].y0 < 359 and max(d["rect"].width, d["rect"].height) < 3]
ys = sorted(r.y0 for r in marks if r.width > r.height)
xs = sorted({round(r.x0, 1) for r in marks if r.height > r.width})
if len(ys) != 18 or len(xs) != 6:
    raise SystemExit("STOP: the tick marks of Figure 2 were not found on p. 46 of this PDF")
AXES = {"A": (ys[8], ys[0]), "B": (ys[17], ys[9])}


def px(p):
    return int(round((xs[0] + (xs[-1] - xs[0]) * p / 100 - LEFT) * k))


def py(s, panel):
    low, high = AXES[panel]
    return int(round((low - (low - high) * (s - 3.1) / 0.8 - TOP) * k))


R = 13  # radius of a printed dot in pixels, from its median area
g = np.mgrid[-R:R + 1, -R:R + 1]
DOT = (g ** 2).sum(0) <= R * R - 1


def draw(pct, score, panel):
    m = np.zeros_like(red)
    for p, s in zip(pct, score):
        y, x = py(s, panel), px(p)
        if min(y, x) >= R and y + R < m.shape[0] and x + R < m.shape[1]:
            m[y - R:y + R + 1, x - R:x + R + 1] |= DOT
    return m


small = ((g ** 2).sum(0) <= (R - 2) ** 2).astype(float)
cover = ndimage.correlate(red.astype(float), small / small.sum(), mode="constant")
rng, out, seen, row = np.random.default_rng(0), [], {}, {}
for panel, col in (("A", "wage_pct"), ("B", "bill_pct")):
    rows = slice(py(3.93, panel), py(3.10, panel))
    corr = lambda m: np.corrcoef(-np.nonzero(m)[0], np.nonzero(m)[1])[0, 1]
    printed, ours = red[rows], draw(j[col], j.SML, panel)[rows]
    size, area = [400, 450, 500, 550, 600, 650, 700, 761], []
    for n in size:
        area.append(np.mean([draw(j[col].values[i], j.SML.values[i], panel)[rows].sum() for i in (rng.choice(len(j), n, replace=False) for _ in range(4))]))
    out.append("Panel %s: red area %d pixels printed, %d with our 761 occupations; the printed area is that of about %d occupations" % (panel, printed.sum(), ours.sum(), round(np.interp(printed.sum(), area, size), -1)))
    out.append("Panel %s: correlation over the red pixels %.3f printed, %.3f ours (over our points themselves %.3f)" % (panel, corr(printed), corr(ours), np.corrcoef(j[col], j.SML)[0, 1]))
    hit, anywhere = [], []
    for p, s in zip(j[col], j.SML):  # a dot at the same score, within about 7 percentile points
        y, x = py(s, panel), px(p)
        box = cover[y - 2:y + 3, max(x - 7 * 12, 0):x + 7 * 12] if 2 <= y < cover.shape[0] - 2 else np.zeros((1, 1))
        hit.append(box.max() > 0.9)
        anywhere.append(cover[max(y - 2, 0):y + 3].max(initial=0) > 0.9)  # at any percentile
    seen[panel], row[panel] = np.array(hit), np.array(anywhere)
edge = (((j.SML > 3.1) & (j.SML < 3.27)) | (j.SML > 3.73)).to_numpy()  # inside the axes, where the dots do not overlap much
absent = edge & ~(seen["A"] & seen["B"])
out.append("Occupations with a score of 3.10 to 3.27 or above 3.73: %d of ours, %d of them without a dot at their score within 7 percentile points in one panel or both" % (edge.sum(), absent.sum()))
none = edge & ~(row["A"] & row["B"])
out.append("Of these, without a dot at their score at any percentile in one panel or both: %d (%s)" % (none.sum(), ", ".join(j.occ_code[none])))
out.append("Codes without a dot: " + ", ".join(j.occ_code[absent]))
text = "\n".join(out) + "\n"
open(os.path.join(OUT, "figure2.txt"), "w").write(text)
print(text)
