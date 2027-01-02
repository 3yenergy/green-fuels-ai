"""Scores predictions on the questions of the final test whose measured values are published (answers_open.csv).

    python score.py                                              the four models of the report
    python score.py --predictions mine.csv --name "My model"     adds a model; columns: id, prediction (units as in questions.csv)
    python score.py --answers values.csv                         uses another file of measured values; columns: id, value

Rule, as fixed before the test was scored:
- Error: absolute difference. Viscosity and YSI are compared as log10.
- Overall: change of the mean error, geometric mean over the six properties with equal weight.
- Interval: 10,000 bootstrap draws over the molecules of the whole test; a molecule asked for several properties is drawn as one.
- The comparison of two models counts as a difference only if the interval excludes zero.
Needs numpy and pandas."""
import argparse
from pathlib import Path
import numpy as np, pandas as pd

PROPERTIES = ["density", "viscosity", "flash_point", "heating_value", "cetane_number", "ysi"]
LOG = ["viscosity", "ysi"]
MODELS = {"fuelcompass": "FuelCompass", "fuelcompass_plain": "FuelCompass without laws", "gpr": "GPR", "lg_transformer": "LG-Transformer"}
DRAWS = 10000


def load(folder, answers, extra=None, name=None):
    q = pd.read_csv(folder / "questions.csv")
    q = q[q.scored].reset_index(drop=True)
    p = pd.read_csv(folder / "predictions.csv").pivot(index="id", columns="model", values="prediction")
    models = dict(MODELS)
    if extra:
        mine = pd.read_csv(extra).set_index("id").prediction
        p["added"] = mine.reindex(p.index)
        models["added"] = name
    d = q.merge(p, left_on="id", right_index=True, how="left").merge(pd.read_csv(answers)[["id", "value"]], on="id", how="left")
    log = d.property.isin(LOG)
    open_ = d.value.notna()
    for c in [*models, "value"]:
        if c != "value" and d.loc[open_, c].isna().any():
            raise SystemExit(f"{models[c]}: no prediction for {', '.join(d.id[open_ & d[c].isna()].head(5))} ...")
        if (d.loc[log & open_, c] <= 0).any():
            raise SystemExit(f"{c}: viscosity and YSI must be positive")
        d[c] = d[c].astype(float)
        d[c] = np.where(log, np.log10(d[c].where(d[c] > 0)), d[c])
    for m in models:
        d["e_" + m] = (d[m] - d.value).abs()
    return q, d[open_].reset_index(drop=True), models


def weights(q):
    """one row per draw, one column per molecule of the whole test"""
    molecules = np.unique(q.inchikey14)
    n = len(molecules)
    return molecules, np.random.default_rng(1).multinomial(n, np.ones(n) / n, size=DRAWS).astype("float32")


def errors(d, molecules, w, models):
    """mean error of every property: value and bootstrap draws"""
    out = {}
    for p in PROPERTIES:
        r = d[d.property == p]
        if len(r) < 5:
            continue
        v = w[:, np.searchsorted(molecules, r.inchikey14.values)]
        n = v.sum(1)
        out[p] = {m: (r["e_" + m].mean(), (v @ r["e_" + m].values) / np.where(n > 0, n, np.nan)) for m in models}
    return out


def change(t, a, b, properties, level=95.0):
    """change of the mean error of a against b in per cent, with interval"""
    f = 100 * (np.exp(np.mean([np.log(t[p][a][0] / t[p][b][0]) for p in properties])) - 1)
    r = 100 * (np.exp(np.mean([np.log(t[p][a][1] / t[p][b][1]) for p in properties], 0)) - 1)
    low, high = np.nanpercentile(r, [(100 - level) / 2, (100 + level) / 2])
    return f, low, high


def show(c):
    if c[0] == c[1] == c[2] == 0:
        return "identical predictions"
    return f"{c[0]:+6.1f} % ({c[1]:+.1f} to {c[2]:+.1f}) " + ("better" if c[2] < 0 else "worse" if c[1] > 0 else "no clear difference")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--data", type=Path, default=Path(__file__).resolve().parent)
    a.add_argument("--answers", type=Path)
    a.add_argument("--predictions")
    a.add_argument("--name", default="added model")
    a = a.parse_args()
    q, d, models = load(a.data, a.answers or a.data / "answers_open.csv", a.predictions, a.name)
    molecules, w = weights(q)
    t = errors(d, molecules, w, models)
    props = [p for p in PROPERTIES if p in t]
    if not props:
        raise SystemExit("No property has five measured values.")
    print(f"{len(d)} of {len(q)} questions have a measured value in the answer file.\n")
    print("Mean absolute error (viscosity and YSI: log10)")
    print(f"{'':26s}" + "".join(f"{p:>15s}" for p in props))
    print(f"{'questions':26s}" + "".join(f"{(d.property == p).sum():15d}" for p in props))
    for m in models:
        print(f"{models[m]:26s}" + "".join(f"{t[p][m][0]:15.4g}" for p in props))
    pairs = [("fuelcompass", "gpr"), ("fuelcompass", "lg_transformer"), ("fuelcompass_plain", "gpr"), ("fuelcompass_plain", "lg_transformer"), ("fuelcompass", "fuelcompass_plain")]
    if "added" in models:
        pairs += [("added", m) for m in ("fuelcompass", "gpr", "lg_transformer")]
    for x, y in pairs:
        print(f"\nChange of the mean error, {models[x]} against {models[y]} (95 % intervals)")
        print(f"  {'all properties':18s}{show(change(t, x, y, props))}")
        for p in props:
            print(f"  {p:18s}{show(change(t, x, y, [p]))}")
        for label, s in (("ordinary", ~d.hard), ("hard", d.hard), ("new questions", d.new), ("used questions", ~d.new)):
            u = errors(d[s], molecules, w, models)
            if not u:
                continue
            print(f"  {label:18s}{show(change(u, x, y, list(u)))}  [{int(s.sum())} questions, {len(u)} properties]")


if __name__ == "__main__":
    main()
