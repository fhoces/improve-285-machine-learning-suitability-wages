"""Suitability for machine learning (SML): from the published answers of the raters to activities, tasks and occupations,
and the correlations with wages. Written from the paper, the readme and the script of openICPSR 114436."""
import io
import re
import zipfile

import numpy as np
import pandas as pd

ITEMS = ["q%d" % i for i in range(1, 15)] + ["qD"] + ["q%d" % i for i in range(19, 24)]  # twenty items
DATA_ITEMS = ["q15", "q16", "q17", "q18"]


def read_onet(path, name):
    """One table of an O*NET text release, read inside the zip file."""
    with zipfile.ZipFile(path) as z:
        member = [m for m in z.namelist() if m.endswith("/" + name + ".txt")]
        if len(member) != 1:
            raise SystemExit("STOP: %s.txt not found in %s" % (name, path))
        return pd.read_csv(io.BytesIO(z.read(member[0])), sep="\t", dtype={"Task ID": str})


def activity_scores(ratings_csv, physical_csv, reverse=True, centre="median", min_understand=3, use_qd=True):
    """Median answer of the raters for each activity (DWA); one row for each DWA. Also returns row counts."""
    a = pd.read_csv(ratings_csv, low_memory=False)
    b = pd.read_csv(physical_csv, low_memory=False)
    qa, qb = ["q%d" % i for i in range(1, 22)], ["q22", "q23"]
    counts = {"answers, questions 1 to 21": len(a), "answers, questions 22 and 23": len(b)}
    a, b = a[a.understand >= min_understand], b[b.understand >= min_understand]
    counts["kept: rater understood, questions 1 to 21"] = len(a)
    counts["kept: rater understood, questions 22 and 23"] = len(b)
    a = a[a[qa].var(axis=1) != 0]  # an undefined variance is not zero: the row stays, as in the authors' script
    counts["kept: answers not all the same, questions 1 to 21"] = len(a)
    s = a.groupby("dwa_id")[qa].agg(centre).join(b.groupby("dwa_id")[qb].agg(centre), how="inner")
    if reverse:
        s[qb] = 6.0 - s[qb]
    s["qD"] = s[DATA_ITEMS].max(axis=1)
    items = ITEMS if use_qd else [i for i in ITEMS if i != "qD"] + DATA_ITEMS
    counts["activities scored"] = len(s)
    counts["activity items without any answer"] = int(s[items].isna().sum().sum())
    return s[items], counts


def task_scores(dwa, onet_zip):
    """Mean over the activities of each task; only tasks with an importance rating in O*NET."""
    links = read_onet(onet_zip, "Tasks to DWAs")[["Task ID", "DWA ID"]]
    joined = links.merge(dwa, left_on="DWA ID", right_index=True, how="left")
    task = joined.groupby("Task ID")[list(dwa.columns)].mean().reset_index()
    ratings = read_onet(onet_zip, "Task Ratings")
    ratings = ratings[ratings["Scale ID"] == "IM"][["O*NET-SOC Code", "Task ID", "Data Value"]]
    out = ratings.merge(task, on="Task ID", how="inner", validate="one_to_one")
    out["SML"] = out[list(dwa.columns)].mean(axis=1)
    names = read_onet(onet_zip, "Occupation Data")[["O*NET-SOC Code", "Title"]]
    return out.merge(names, on="O*NET-SOC Code", how="left", validate="many_to_one")


def occupation_scores(tasks, items):
    """Importance-weighted mean and spread of the task scores in each O*NET-SOC occupation."""
    code = tasks["O*NET-SOC Code"]
    w = tasks["Data Value"] / tasks.groupby(code)["Data Value"].transform("sum")
    mean = tasks[items].mul(w, axis=0).groupby(code).sum()
    dev = (tasks[items] - mean.loc[code].to_numpy()) ** 2
    var = dev.mul(w, axis=0).groupby(code).sum()
    out = pd.DataFrame({"Title": tasks.groupby(code)["Title"].first(), "SML": mean.mean(axis=1),
                        "var_items": var.mean(axis=1)})
    out["sdSML"] = np.sqrt(out.var_items)
    task_mean = (tasks.SML * w).groupby(code).sum()  # second version: spread of the finished task scores (readme's words)
    out["sd_task_scores"] = np.sqrt(((tasks.SML - task_mean.loc[code].to_numpy()) ** 2 * w).groupby(code).sum())
    out["n_tasks"] = tasks.groupby(code).size()
    return out


def summary(x):
    return {"mean": x.mean(), "sd": x.std(ddof=1), "min": x.min(), "p25": np.percentile(x, 25),
            "p75": np.percentile(x, 75), "max": x.max(), "count": len(x)}


def printed_thresholds(script):
    """The three percentile values that the authors' script writes into its column names for Figure 1."""
    text = open(script, encoding="utf-8").read()
    found = dict((int(p), float(v)) for p, v in re.findall(r"perc(\d\d)\['mSML_thresholdProp([\d.]+)'\]", text))
    if sorted(found) != [50, 75, 90]:
        raise SystemExit("STOP: the three thresholds were not found in the authors' script")
    return found


def read_wages(path):
    """BLS table of May 2016: national_M2016_dl.xlsx, or all_data_M_2016.xlsx. Keeps the national detailed occupations."""
    t = pd.read_excel(path, dtype=object)
    t.columns = [str(c).strip().lower().replace(" ", "_") for c in t.columns]
    if "group" in t.columns and "occ_group" not in t.columns:
        t = t.rename(columns={"group": "occ_group"})
    need = ["occ_code", "occ_group", "tot_emp", "a_mean", "a_median"]
    if [c for c in need if c not in t.columns]:
        raise SystemExit("STOP: columns missing in the BLS file: %s" % [c for c in need if c not in t.columns])
    t = t[t.occ_group.astype(str).str.strip().str.lower() == "detailed"]
    if "naics_title" in t.columns:
        t = t[t.naics_title.astype(str).str.strip().str.lower() == "cross-industry"]
    if "area_title" in t.columns:
        t = t[t.area_title.astype(str).str.strip().isin(["U.S.", "National"])]
    t = t[need].copy()
    t["occ_code"] = t.occ_code.astype(str).str.strip()
    for c in ["tot_emp", "a_mean", "a_median"]:
        t[c] = pd.to_numeric(t[c].astype(str).str.replace(",", ""), errors="coerce")
    if t.occ_code.duplicated().any() or len(t) == 0:
        raise SystemExit("STOP: the BLS file does not give one national row for each detailed occupation")
    return t


def wage_correlations(occ, wages):
    """Join at the 6-digit code; Pearson correlations with the two percentiles."""
    soc = occ.groupby(occ.index.str.split(".").str[0])[["SML", "var_items"]].mean()
    soc["sdSML"] = np.sqrt(soc.var_items)
    j = wages.merge(soc, left_on="occ_code", right_index=True, how="inner")
    counts = {"6-digit occupations with SML": len(soc), "BLS detailed occupations": len(wages), "joined": len(j)}
    j = j[j.a_median.notna()].copy()
    counts["joined, annual median wage a number"] = len(j)
    j["wage_pct"] = np.log(j.a_median).rank(pct=True) * 100
    j["bill"] = j.tot_emp * j.a_mean
    counts["of these, wage bill a number"] = int(j.bill.notna().sum())
    j["bill_pct"] = j.bill.rank(pct=True) * 100
    r = {"r_sml_wage": j.SML.corr(j.wage_pct), "r_sml_wagebill": j.SML.corr(j.bill_pct),
         "r_sdsml_wage": j.sdSML.corr(j.wage_pct), "r_sdsml_wagebill": j.sdSML.corr(j.bill_pct)}
    return r, counts, j
