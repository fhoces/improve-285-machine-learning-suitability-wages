"""python3 test/diagnostics.py <inputs folder> <out folder>
Written after the main number was seen. Other readings of the last step, to see whether one of them explains the miss. None of them replaces the main result."""
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import sml  # noqa: E402

I, OUT = sys.argv[1], sys.argv[2]
dwa, _ = sml.activity_scores(os.path.join(I, "package", "cf_report_DWAS_input.csv"), os.path.join(I, "package", "cf_report_DWAS_physical_input.csv"))
occ = sml.occupation_scores(sml.task_scores(dwa, os.path.join(I, "onet", "db_22_1_text.zip")), list(dwa.columns))
wages = sml.read_wages(os.path.join(I, "bls", "national_M2016_dl.xlsx"))
r, _, j = sml.wage_correlations(occ, wages)
KEYS = ["r_sml_wage", "r_sml_wagebill", "r_sdsml_wage", "r_sdsml_wagebill"]
rows = [("main result", len(j), *(r[k] for k in KEYS))]


def four(d, how="pearson", sd="sdSML"):
    return [d[a].corr(d[b], method=how) for a in ("SML", sd) for b in ("wage_pct", "bill_pct")]


rows.append(("rank correlation", len(j), *four(j, "spearman")))
x = j.assign(wage_pct=np.log(j.a_median), bill_pct=np.log(j.bill))
rows.append(("log wage and log wage bill in place of their percentiles", len(x), *four(x)))


def weighted(a, b, w):
    c = np.cov(np.vstack([a.astype(float), b.astype(float)]), aweights=w.astype(float))
    return c[0, 1] / np.sqrt(c[0, 0] * c[1, 1])


rows.append(("weighted by employment", len(j), *(weighted(j[a], j[b], j.tot_emp) for a in ("SML", "sdSML") for b in ("wage_pct", "bill_pct"))))
o = occ.assign(occ_code=occ.index.str.split(".").str[0])
o = o.merge(j[["occ_code", "wage_pct", "bill_pct"]], on="occ_code")
rows.append(("one point for each O*NET occupation (8 digits)", len(o), *four(o)))
s = occ.assign(occ_code=occ.index.str.split(".").str[0]).groupby("occ_code").sd_task_scores.mean().reset_index()
k = j.merge(s, on="occ_code")
rows.append(("spread of the finished task scores as sdSML", len(k), *four(k, sd="sd_task_scores")))
t = pd.DataFrame(rows, columns=["reading", "points", "SML, wage", "SML, wage bill", "sdSML, wage", "sdSML, wage bill"]).round(4)
t.to_csv(os.path.join(OUT, "diagnostics.tsv"), sep="\t", index=False)
print(t.to_string(index=False))
