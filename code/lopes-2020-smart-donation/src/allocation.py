"""Who gets each donated meal? Synthetic city, four rules. No learning: optimisation and fixed rules only.
Every city, need and location below is simulated; nothing here describes a real place."""
import csv, os
import numpy as np
from scipy.optimize import linear_sum_assignment
E, R, DAYS, MEALS, SIDE = 20, 40, 90, 74, 10.0
LAMBDAS = (0, .25, .5, 1, 2, 4, 8, 16)

def gini(x):
    x = np.sort(x); n = len(x); return float((2 * np.arange(1, n + 1) - n - 1) @ x / (n * x.sum()))
def city(rng):
    ent = rng.uniform(0, SIDE, (E, 2)); c = rng.random(R) < .6   # 60% of the restaurants downtown
    res = np.where(c[:, None], rng.normal(SIDE / 2, 1.2, (R, 2)), rng.uniform(0, SIDE, (R, 2))).clip(0, SIDE)
    w = rng.lognormal(0, .7, E); need = np.maximum(3, np.round(w / w.sum() * 3 * MEALS)).astype(int)
    return np.linalg.norm(ent[:, None] - res[None], axis=2), need
def run(rng_city, rng, rule, lam=0.0):
    D, need = city(rng_city); got = np.zeros(E); dist = 0.0; total = need * DAYS
    who = np.repeat(np.arange(E), need)
    for t in range(1, DAYS + 1):
        slots = rng.integers(0, R, MEALS)
        if rule == "lottery": pick = rng.choice(who, MEALS, replace=False)
        elif rule == "need_first":
            pick = np.empty(MEALS, int); today = np.zeros(E)
            for k in range(MEALS):
                cov = (got + today) / (need * t); cov[today >= need] = np.inf
                pick[k] = np.argmin(cov); today[pick[k]] += 1
        else:                                                   # km + lambda x (coverage relative to the mean)
            cov = got / (need * max(t - 1, 1)); rel = cov / cov.mean() if cov.sum() else np.zeros(E)
            r, c = linear_sum_assignment((D[who][:, slots] + lam * rel[who][:, None]).T); pick = who[c]
        got += np.bincount(pick, minlength=E); dist += D[pick, slots].sum()
    cov = got / total
    return dist / (DAYS * MEALS), gini(cov), cov.min() / cov.mean()
def main(out="results", runs=200, seed=2020):
    conf = [("lottery", 0.0), ("need_first", 0.0)] + [("weighted", l) for l in LAMBDAS]; rows = []
    for name, l in conf:
        v = np.array([run(np.random.default_rng([seed, i]), np.random.default_rng([seed, i, 1]), name, l) for i in range(runs)])
        m = v.mean(0); lo, hi = np.percentile(v, [5, 95], axis=0)
        rows.append([name, l] + [round(float(x), 4) for t in zip(m, lo, hi) for x in t])
    head = ["rule", "lambda"] + [f"{k}_{s}" for k in ("km", "gini", "worst_over_mean") for s in ("mean", "p5", "p95")]
    with open(os.path.join(out, "allocation.csv"), "w", newline="") as f: csv.writer(f).writerows([head] + rows)
    return [head] + rows
if __name__ == "__main__":
    for r in main(): print(*r)
