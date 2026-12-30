"""Independent nested leave-one-out check for the provided 60 transitions.

The outer pitcher does not participate in choosing the ridge penalty.
Weights in every training fold are renormalized as in the TSX.
"""
from collections import Counter
from pathlib import Path
import csv
import numpy as np

PENALTIES = np.array([0.5, 1., 2.5, 5., 10., 15., 30.])


def fip(r, constant):
    k, bb, hbp, hr, bf_ip = np.moveaxis(r, -1, 0)
    return constant + bf_ip * (13 * hr + 3 * (bb + hbp) - 2 * k) / 100


def evaluate(csv_path):
    with csv_path.open(encoding="utf-8", newline="") as fp:
        rows = list(csv.DictReader(fp))
    if len({r["name"] for r in rows}) != len(rows):
        raise ValueError("This check assumes one transition per pitcher.")
    def col(name):
        return np.array([float(r[name]) for r in rows])
    def rates(role):
        return np.column_stack([col(role + "_" + k) for k in
                                ("k_pct", "bb_pct", "hbp_pct", "hr_bf_pct", "bf_ip")])
    s, r = rates("starter"), rates("reliever")
    constants = col("c_fip")
    fs, fr = fip(s, constants), fip(r, constants)
    u = np.log(col("starter_pitches_app") / col("reliever_pitches_app"))
    x = np.column_stack([u, u*(s[:,0]-24), u*(s[:,1]-9.5), u*(s[:,3]-2.8)])
    y = (r-s)[:,[0,1,3,4]]
    wt = 2/(1/col("starter_tbf") + 1/col("reliever_tbf"))
    idx = np.arange(len(rows))

    def predict(train, test, penalties):
        w = wt[train] / wt[train].mean()
        xtw = x[train].T * w
        a = (xtw @ x[train])[None] + penalties[:,None,None] * np.diag([0., 1., 1., 1.])
        b = np.linalg.solve(a, np.broadcast_to(xtw @ y[train], a.shape))
        proj = np.tile(s[test], (len(penalties), 1))
        cols = [0,1,3,4]
        proj[:,cols] = np.clip(proj[:,cols] + x[test] @ b, [5,1,0,3.6], [60,25,10,5.])
        return fip(proj, constants[test])

    errors, selected = [], []
    for test in idx:
        train = idx[idx != test]
        grid_errors = np.stack([predict(train[train != j], j, PENALTIES)-fr[j] for j in train])
        best = np.argmin(np.mean(grid_errors**2, axis=0))
        selected.append(float(PENALTIES[best]))
        ridge, ols = predict(train, test, np.array([PENALTIES[best], 0.]))
        mean = fs[test] + np.average((fr-fs)[train], weights=wt[train])
        errors.append(np.array([fs[test], mean, ols, ridge])-fr[test])
    print(f"{len(rows)} pitchers, {(col('reliever_velo') > col('starter_velo')).sum()} velocity increases, {(fr < fs).sum()} FIP improvements")
    print("Penalty selected in each outer training set", dict(Counter(selected)))
    print("Outer test RMSE for unchanged, mean shift, OLS and nested ridge")
    print(np.round(np.sqrt(np.mean(np.square(errors), axis=0)), 5))


if __name__ == "__main__":
    evaluate(Path(__file__).with_name("starter_to_reliever_cohort_60.csv"))
