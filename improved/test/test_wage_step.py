"""python3 test_wage_step.py <inputs folder>
Tests the BLS step on a MADE-UP wage table (random numbers, no result of the study). It shows only that the step reads both
BLS layouts, drops the rows it should and computes the correlations as described. The expected values come from a second
computation that shares no code with code/sml.py. Ends with an error when a check fails."""
import math
import os
import random
import statistics
import subprocess
import sys
import tempfile

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
src = os.path.abspath(sys.argv[1])
tmp = tempfile.mkdtemp()


def run(layout, rows, header):
    d = os.path.join(tmp, layout)
    os.makedirs(os.path.join(d, "bls"))
    for s in ("package", "onet"):
        os.symlink(os.path.join(src, s), os.path.join(d, s))
    wb = openpyxl.Workbook()
    wb.active.append(header)
    for r in rows:
        wb.active.append(r)
    wb.save(os.path.join(d, "bls", layout))
    p = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "code", "run_all.py"), d, "--out", os.path.join(d, "out")],
                       capture_output=True, text=True)
    if p.returncode:
        raise SystemExit("FAILED: the run stopped\n" + p.stdout[-500:] + p.stderr[-1500:])
    got = [float(l.split()[2]) for l in p.stdout.splitlines() if l.startswith(("MAIN r_", "G    r_"))]
    return got, os.path.join(d, "out")


def pct(x):
    """Percentile of each score, average rank for ties, by counting."""
    return [100 * (sum(b < a for b in x) + (sum(b == a for b in x) + 1) / 2) / len(x) for a in x]


# occupation scores as our run wrote them (6 decimals), averaged at the 6-digit code
soc = {}
with open(os.path.join(ROOT, "out", "occupation_scores.tsv")) as f:
    head = f.readline().rstrip("\n").split("\t")
    for line in f:
        v = dict(zip(head, line.rstrip("\n").split("\t")))
        soc.setdefault(v["O*NET-SOC Code"][:7], []).append((float(v["SML"]), float(v["sdSML"]) ** 2))
soc = {k: (statistics.mean(a for a, _ in v), math.sqrt(statistics.mean(b for _, b in v))) for k, v in soc.items()}

rng = random.Random(1)
table = []  # code, employment, mean, median
for i, k in enumerate(sorted(soc)):
    med = rng.randrange(20000, 180000, 10000) if i % 3 else 50000  # many ties
    table.append([k, rng.randrange(500, 900000, 10), med + 3000, med])
table[4][3] = "#"
table[9][3] = "*"
table[14][1] = "**"
table.append(["99-9998", 10, 20000, 20000])  # a code without a score

nat = [["00-0000", "total", 1, 1, 1]] + [[r[0], "detailed", r[1], r[2], r[3]] for r in table] + [["11-1010", "broad", 5, 5, 5]]
alls = [[99, "U.S.", 0, "Cross-industry", r[0], r[1], r[2], r[3], r[4]] for r in nat]
alls += [[1, "Alabama", 0, "Cross-industry", r[0], r[1], 7, 7, 7] for r in nat] + [[99, "U.S.", 11, "Farms", r[0], r[1], 7, 7, 7] for r in nat]

keep = [r for r in table if r[0] in soc and not isinstance(r[3], str)]
bill = [r for r in keep if not isinstance(r[1], str)]
pw, pb = pct([math.log(r[3]) for r in keep]), pct([r[1] * r[2] for r in bill])
want = [statistics.correlation([soc[r[0]][s] for r in g], p) for s in (0, 1) for g, p in ((keep, pw), (bill, pb))]

a, out = run("national_M2016_dl.xlsx", nat, ["OCC_CODE", "OCC_GROUP", "TOT_EMP", "A_MEAN", "A_MEDIAN"])
b, _ = run("all_data_M_2016.xlsx", alls, ["area", "area_title", "naics", "naics_title", "occ code", "group", "tot_emp", "a_mean", "a_median"])
n = [int(l.split("\t")[1]) for l in open(os.path.join(out, "counts_wages.tsv"))]
print("expected ", ["%.4f" % x for x in want], "rows", len(keep), len(bill))
print("national ", a, "rows", n[-2:])
print("all data ", b)
ok = len(a) == len(b) == 4 and all(abs(x - y) < 1.1e-4 and abs(x - z) < 1.1e-4 for x, y, z in zip(want, a, b)) and n[-2:] == [len(keep), len(bill)]
print("passed" if ok else "FAILED")
sys.exit(0 if ok else 1)
