"""python3 run_all.py <inputs folder> [--out <folder>]
Rebuilds the SML scores, checks them against the paper and, when the BLS table is in the inputs, computes the correlations."""
import argparse
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sml  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("inputs")
ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "out"))
arg = ap.parse_args()
I = lambda *p: os.path.join(arg.inputs, *p)
RATINGS, PHYSICAL = I("package", "cf_report_DWAS_input.csv"), I("package", "cf_report_DWAS_physical_input.csv")
SCRIPT, ONET, OLD = I("package", "cfProcessor_AEAPnP.py"), I("onet", "db_22_1_text.zip"), I("onet", "db_21_3_text.zip")
missing = [p for p in (RATINGS, PHYSICAL, SCRIPT, ONET, OLD) if not os.path.exists(p)]
if missing:
    raise SystemExit("STOP: input missing: " + ", ".join(missing))
BLS = [p for p in (I("bls", "national_M2016_dl.xlsx"), I("bls", "all_data_M_2016.xlsx")) if os.path.exists(p)]
os.makedirs(arg.out, exist_ok=True)
T = pd.read_csv(os.path.join(HERE, "targets.tsv"), sep="\t", dtype=str)
FIG1 = sml.printed_thresholds(SCRIPT)


def build(onet=ONET, **kw):
    dwa, counts = sml.activity_scores(RATINGS, PHYSICAL, **kw)
    tasks = sml.task_scores(dwa, onet)
    occ = sml.occupation_scores(tasks, list(dwa.columns))
    return dwa, tasks, occ, counts


def rounds_to(value, printed, decimals):
    """True when value rounds to the printed digits; an exact half passes either way."""
    return abs(value - float(printed)) <= 0.5 * 10 ** -int(decimals) + 1e-9


def checks(dwa, tasks, occ):
    """Rows (check, name, ours, printed, ok) for everything that needs no BLS file."""
    ours = {}
    for name, x in (("occupations", occ.SML), ("tasks", tasks.SML), ("dwas", dwa.mean(axis=1))):
        ours.update({"%s_%s" % (name, k): v for k, v in sml.summary(x).items()})
    ours["economists"] = occ.SML[occ.Title == "Economists"].iloc[0]
    ours["mean_occupation_sml"], ours["mean_sdsml"] = occ.SML.mean(), occ.sdSML.mean()
    ours["ratio_percent"] = 100 * occ.sdSML.mean() / occ.SML.mean()
    ours.update(count_dwas=len(dwa), count_tasks=len(tasks), count_occupations=len(occ))
    rows = []
    order = occ.sort_values("SML")
    for side, five in (("low", order.head(5)), ("high", order.tail(5).iloc[::-1])):
        for i, (_, o) in enumerate(five.iterrows(), 1):
            ours[side + str(i)] = o
    for _, t in T.iterrows():
        if t.key not in ours:
            continue
        v = ours[t.key]
        if t.check == "B":
            name, score = t.printed.split("|")
            # occupations whose scores round to the same printed value may change places
            hit = occ[occ.Title == name]
            ok = len(hit) == 1 and rounds_to(hit.SML.iloc[0], score, t.decimals) and rounds_to(v.SML, score, t.decimals)
            rows.append((t.check, t.key, "%s %.4f" % (v.Title, v.SML), t.printed.replace("|", " "), ok, t.place))
        else:
            rows.append((t.check, t.key, "%.4f" % v if int(t.decimals) else "%d" % v, t.printed,
                         rounds_to(v, t.printed, t.decimals), t.place))
    for p in (90, 75, 50):
        v = np.percentile(tasks.SML, p)
        rows.append(("D", "task SML percentile %d" % p, "%.10f" % v, repr(FIG1[p]), abs(v - FIG1[p]) < 1e-9, "authors' script, Figure 1"))
    share = (tasks.SML > np.percentile(tasks.SML, 75)).groupby(tasks["O*NET-SOC Code"]).mean()
    rows.append(("E", "occupations with one or more SML tasks", "%.1f percent" % (100 * (share > 0).mean()), "most", (share > 0).mean() > .5, "text, p. 44"))
    rows.append(("E", "occupations with only SML tasks", "%.1f percent" % (100 * (share == 1).mean()), "few if any", (share == 1).mean() < .01, "text, p. 44"))
    return rows


dwa, tasks, occ, counts = build()
rows = checks(dwa, tasks, occ)
KNOWN = {"occupations_count", "tasks_count"}  # named in log/frozen.txt before the run
lines = ["CHECKS WITHOUT THE BLS TABLE (ours, printed, result, place)"]
for c, n, a, b, ok, place in rows:
    note = " (expected, see log/frozen.txt)" if n in KNOWN and not ok else ""
    lines.append("%s  %-40s %-45s %-45s %s%s  [%s]" % (c, n, a, b, "passed" if ok else "FAILED", note, place))
lines.append("Sum: %d passed of %d" % (sum(r[4] for r in rows), len(rows)))
lines.append("Second version of the within-occupation SD (spread of finished task scores): %.4f" % occ.sd_task_scores.mean())
lines.append("\nTESTS THAT MUST FAIL (number of checks lost against the run above)")
base = {r[1] for r in rows if r[4]}
variants = {"T1 questions 22, 23 not reversed": dict(reverse=False), "T2 mean in place of median": dict(centre="mean"),
            "T3 raters who did not understand kept": dict(min_understand=0), "T4 four data items in place of their maximum": dict(use_qd=False),
            "T5 O*NET 21.3": dict(onet=OLD)}
kept = {}
for name, kw in variants.items():
    d, t, o, _ = kept[name] = build(**kw)
    lost = sorted(base - {r[1] for r in checks(d, t, o) if r[4]})
    good = bool(lost) if "T5" not in name else "count_tasks" in lost
    lines.append("%-46s lost %2d, e.g. %s: %s" % (name, len(lost), ", ".join(lost[:3]), "fails as it must" if good else "PROBLEM: it still passes"))

pd.Series(counts).to_csv(os.path.join(arg.out, "counts.tsv"), sep="\t", header=False)
occ.drop(columns="var_items").sort_values("SML").round(6).to_csv(os.path.join(arg.out, "occupation_scores.tsv"), sep="\t")

lines.append("\nMAIN NUMBER: correlations with the wage and wage bill percentiles")
if not BLS:
    lines.append("NOT COMPUTED: the BLS table of May 2016 is not in the inputs (bls/national_M2016_dl.xlsx).")
else:
    wages = sml.read_wages(BLS[0])
    r, n, points = sml.wage_correlations(occ, wages)
    pd.Series(n).to_csv(os.path.join(arg.out, "counts_wages.tsv"), sep="\t", header=False)
    hit = {}
    for _, t in T[T.check.isin(["MAIN", "G"])].iterrows():
        hit[t.key] = rounds_to(r[t.key], t.printed, t.decimals)
        lines.append("%-4s %-18s %.4f   printed %s   %s  [%s]" % (t.check, t.key, r[t.key], t.printed, "passed" if hit[t.key] else "FAILED", t.place))
    lines.append("Main number: " + ("MATCH" if hit["r_sml_wage"] and hit["r_sml_wagebill"] else "MISS"))
    mixed = occ.copy()
    mixed[["SML", "var_items"]] = occ[["SML", "var_items"]].sample(frac=1, random_state=285).to_numpy()
    rs = sml.wage_correlations(mixed, wages)[0]
    rn = sml.wage_correlations(kept["T1 questions 22, 23 not reversed"][2], wages)[0]
    bad6 = rounds_to(rs["r_sml_wage"], "-0.14", 2)
    bad7 = rounds_to(rn["r_sml_wage"], "-0.14", 2) and rounds_to(rn["r_sml_wagebill"], "0.10", 2)
    lines.append("T6 SML shuffled over occupations: %.4f, %.4f: %s" % (rs["r_sml_wage"], rs["r_sml_wagebill"], "PROBLEM: it still passes" if bad6 else "fails as it must"))
    lines.append("T7 questions 22, 23 not reversed: %.4f, %.4f: %s" % (rn["r_sml_wage"], rn["r_sml_wagebill"], "PROBLEM: it still passes" if bad7 else "fails as it must"))
text = "\n".join(lines) + "\n"
open(os.path.join(arg.out, "checks.txt"), "w").write(text)
print(text)
