"""Coverage of the XPTO floor (2016 project) with a multi-wall path loss model.

L = 20 log10(f) - 28 + 10 n log10(d) + sum of wall losses on the direct path
f in MHz, d in metres. Usage: python src/coverage.py  (needs numpy)
"""
import csv, itertools, math
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parents[1] / "results"
PX = 23.6            # pixels per metre, from the 6.00 m arrow on the 2016 plan
X0, Y0 = 8, 8        # top left corner of the floor, in plan pixels
DZ = 1.5             # height between antenna and client, m (assumption)
FREQ = {"2.4": 2437.0, "5": 5500.0}
TARGET = -67.0       # dBm

# ---- plan (pixels of the 2016 drawing) -------------------------------------
def run(o, c, s, e, base, gaps=()):
    """Straight wall with openings: gaps = [(start, end, material), ...]"""
    out, p = [], s
    for a, b, m in gaps:
        if a > p: out.append((p, a, base))
        out.append((a, b, m)); p = b
    if e > p: out.append((p, e, base))
    return [((a, c, b, c) if o == "h" else (c, a, c, b)) + (m,) for a, b, m in out]

W, D = "window", "door"
WALLS = (
    run("h", 8, 8, 777, "outer", [(x, x + 38, W) for x in (31, 118, 204, 292, 379, 466, 553, 639, 726)]) +
    run("h", 530, 8, 777, "outer", [(x, x + 37, W) for x in (31, 119, 205, 292, 379, 466, 553, 642, 729)]) +
    run("v", 8, 8, 530, "outer") +
    run("v", 777, 8, 530, "outer", [(y, y + 40, W) for y in (32, 147, 260, 372, 471)]) +
    run("v", 94, 8, 160, "drywall", [(129, 154, D)]) +
    run("v", 94, 160, 286, "brick", [(171, 195, D), (254, 280, D)]) +
    run("v", 94, 286, 530, "drywall", [(294, 322, D), (487, 515, D)]) +
    run("h", 160, 8, 94, "brick") + run("h", 225, 8, 94, "brick") + run("h", 286, 8, 94, "brick") +
    run("h", 120, 94, 777, "drywall", [(98, 123, D), (238, 262, D), (323, 351, D), (498, 523, D), (536, 562, D), (745, 769, D)]) +
    run("v", 268, 8, 120, "drywall") + run("v", 355, 8, 120, "drywall") + run("v", 529, 8, 120, "drywall") +
    run("v", 180, 167, 335, "brick") + run("h", 167, 180, 261, "brick") + run("v", 261, 167, 182, "brick") +
    run("h", 182, 261, 580, "shaft") + run("h", 262, 261, 580, "shaft") +
    run("v", 261, 182, 262, "shaft") + run("v", 580, 182, 262, "shaft") +
    run("h", 264, 180, 220, "brick") +
    run("h", 335, 180, 777, "brick", [(274, 342, "outer_door"), (588, 614, D)]) +
    run("v", 580, 262, 335, "brick") +
    run("h", 182, 580, 718, "brick", [(590, 614, D), (673, 698, D)]) +
    run("v", 650, 182, 254, "brick") + run("v", 718, 182, 254, "brick") +
    run("h", 254, 580, 718, "brick") + run("h", 254, 718, 777, "drywall") +
    run("v", 628, 335, 530, "brick", [(402, 426, D), (442, 466, D)]) + run("h", 433, 628, 777, "brick")
)
ROOMS = {  # rectangles, painted in order
    "Circulation": [(94, 120, 777, 530)], "Hall": [(180, 335, 628, 530)], "Hall ": [(94, 335, 180, 530)],
    "Room 1": [(8, 8, 94, 160)], "Room 2": [(94, 8, 268, 120)], "Room 3": [(268, 8, 355, 120)],
    "Room 4": [(355, 8, 529, 120)], "Room 5": [(529, 8, 777, 120)], "Room 6": [(580, 254, 777, 335)],
    "Room 7": [(8, 286, 94, 530)],
    "Restrooms": [(8, 160, 94, 286), (580, 182, 718, 254), (628, 335, 777, 530)],
    "Stairs and lobby": [(180, 167, 261, 335), (261, 262, 580, 335)], "Shaft": [(261, 182, 580, 262)]}
OPER = ["Hall"] + [f"Room {i}" for i in range(1, 8)]

# power (dBm) and gain (dBi) shown in the 2016 figure and in the report
AP = {1: (362, 420, "FAP-223B", {"2.4": (17, 3), "5": (17, 4)}),
      2: (161, 68, "FAP-221B", {"2.4": (17, 3), "5": (17, 4)}),
      3: (543, 62, "FAP-221B", {"2.4": (17, 3), "5": (17, 4)}),
      4: (666, 301, "FAP-S321C", {"2.4": (18, 3.5), "5": (25, 6)}),
      5: (51, 400, "FAP-S321C", {"2.4": (18, 3.5), "5": (25, 6)})}

R16 = dict(window=1, drywall=3, shaft=30, brick=9, outer=4, door=2, outer_door=4)
SCEN = {  # exponent, wall losses per band (dB)
    "report": (2.0, {"2.4": R16, "5": R16}),
    "middle": (2.5, {"2.4": dict(window=2.5, drywall=3.5, shaft=30, brick=12, outer=12, door=3.5, outer_door=4),
                      "5": dict(window=7, drywall=4, shaft=30, brick=20, outer=20, door=6.5, outer_door=6.5)}),
    "severe": (3.0, {"2.4": dict(window=3, drywall=4, shaft=30, brick=18, outer=18, door=4, outer_door=4),
                      "5": dict(window=8, drywall=5, shaft=30, brick=30, outer=30, door=7, outer_door=7)})}

def m(v): return np.asarray(v, float) / PX
def grid(step):
    """cell centres in metres and the zone of each one"""
    xs = np.arange(X0 / PX + step / 2, 777 / PX, step); ys = np.arange(Y0 / PX + step / 2, 530 / PX, step)
    X, Y = np.meshgrid(xs, ys); Z = np.full(X.shape, "", object)
    for k, rs in ROOMS.items():
        for a, b, c, d in rs: Z[(X > a / PX) & (X < c / PX) & (Y > b / PX) & (Y < d / PX)] = k.strip()
    return X, Y, Z

SEG = m([w[:4] for w in WALLS]); MAT = [w[4] for w in WALLS]
KINDS = list(R16)
def crossings(ax, ay, X, Y):
    """number of walls of each kind on the straight line from AP to each cell"""
    x, y = X.ravel()[:, None], Y.ravel()[:, None]
    x1, y1, x2, y2 = SEG.T
    ax, ay = ax + 1e-6, ay + 1.7e-6
    d = lambda px, py, qx, qy, rx, ry: (qx - px) * (ry - py) - (qy - py) * (rx - px)
    s1 = d(ax, ay, x, y, x1, y1) >= 0; s2 = d(ax, ay, x, y, x2, y2) >= 0
    s3 = d(x1, y1, x2, y2, ax, ay) >= 0; s4 = d(x1, y1, x2, y2, x, y) >= 0
    hit = (s1 != s2) & (s3 != s4)
    return np.stack([hit[:, [i for i, k in enumerate(MAT) if k == q]].sum(1) for q in KINDS], 1)

def rx(ax, ay, X, Y, eirp, band, n, loss, cr=None):
    cr = crossings(ax, ay, X, Y) if cr is None else cr
    d = np.sqrt((X.ravel() - ax) ** 2 + (Y.ravel() - ay) ** 2 + DZ ** 2)
    pl = 20 * math.log10(FREQ[band]) - 28 + 10 * n * np.log10(d) + cr @ np.array([loss[q] for q in KINDS], float)
    return eirp - pl

def field(scen, band, step, aps=AP, cap=None):
    X, Y, Z = grid(step); n, L = SCEN[scen]; out = {}
    for k, (px, py, _, pw) in aps.items():
        e = sum(pw[band]) if cap is None else min(sum(pw[band]), cap)
        out[k] = rx(px / PX, py / PX, X, Y, e, band, n, L[band])
    return X, Y, Z, np.stack([out[k] for k in aps])

def save(name, head, rows):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, "w", newline="") as f: w = csv.writer(f); w.writerow(head); w.writerows(rows)
    print("\n##", name); print(*head, sep="\t")
    for r in rows: print(*r, sep="\t")

def main(step=0.25):
    X, Y, Z = grid(step); z = Z.ravel(); oper = np.isin(z, OPER)
    zones = OPER + ["Circulation", "Restrooms", "Stairs and lobby"]
    save("areas.csv", ["zone", "area_m2"], [[k, round((z == k).sum() * step ** 2, 1)] for k in zones + ["Shaft"]])
    F = {(s, b): field(s, b, step)[3] for s in SCEN for b in FREQ}
    # 1 coverage by zone
    rows = []
    for (s, b), P in F.items():
        best = P.max(0); who = P.argmax(0) + 1
        for k in zones + ["Operational"]:
            q = oper if k == "Operational" else z == k
            sh = np.bincount(who[q], minlength=6)[1:] / q.sum()
            rows.append([s, b, k, round(100 * (best[q] >= TARGET).mean(), 1), round(np.median(best[q]), 1),
                         round(np.percentile(best[q], 5), 1), round(best[q].min(), 1), int(sh.argmax() + 1), round(100 * sh.max())])
    save("coverage_by_zone.csv", ["scenario", "band_GHz", "zone", "pct_area_ge_-67", "median_dBm", "p5_dBm", "min_dBm", "main_AP", "main_AP_pct"], rows)
    # 2 every subset of the five APs
    rows = []
    for r in range(1, 6):
        for c in itertools.combinations(range(5), r):
            v = [100 * (F[s, b][list(c)].max(0)[oper] >= TARGET).mean() for s in SCEN for b in FREQ]
            rows.append([r, "+".join(str(i + 1) for i in c)] + [round(x, 1) for x in v])
    save("ap_subsets.csv", ["n_APs", "APs"] + [f"{s}_{b}" for s in SCEN for b in FREQ], rows)
    # 3 legal e.i.r.p. limits in 5 GHz
    rows = []
    for s in SCEN:
        for cap in (None, 30, 23):
            P = field(s, "5", step, cap=cap)[3].max(0)
            rows.append([s, "as designed" if cap is None else cap, round(100 * (P[oper] >= TARGET).mean(), 1)] +
                        [round(100 * (P[z == k] >= TARGET).mean(), 1) for k in ("Room 6", "Room 7")])
    save("eirp_limits_5GHz.csv", ["scenario", "eirp_limit_dBm", "operational_pct", "room6_pct", "room7_pct"], rows)
    # 4 three channels in 2.4 GHz, all APs transmitting
    rows = []; noise = -174 + 10 * math.log10(20e6) + 7
    lin = lambda p: 10 ** (p / 10)
    for s in SCEN:
        P = F[s, "2.4"][:, oper]
        for on in ((0, 1, 2, 3, 4),) + tuple(itertools.combinations(range(5), 3)):
            bestv = None
            for ch in itertools.product((1, 6, 11), repeat=len(on)):
                if ch[0] != 1: continue
                Q = P[list(on)]; i = Q.argmax(0); sig = Q.max(0); C = np.array(ch)
                inter = (lin(Q) * (C[:, None] == C[i])).sum(0) - lin(sig)
                sinr = sig - 10 * np.log10(np.maximum(inter, 0) + lin(noise))
                ok = 100 * ((sinr >= 25) & (sig >= TARGET)).mean()
                if bestv is None or ok > bestv[0]: bestv = (ok, ch, 100 * (sig >= TARGET).mean(), 100 * (sinr >= 25).mean())
            rows.append([s, "+".join(str(k + 1) for k in on), "-".join(map(str, bestv[1])), round(bestv[2], 1), round(bestv[3], 1), round(bestv[0], 1)])
    save("channels_24GHz.csv", ["scenario", "active_24GHz_radios", "best_channels", "pct_ge_-67", "pct_SINR_ge_25", "pct_both"], rows)

def channel_range(step=0.25):
    """share of the operational area with SINR >= 25 dB over all channel plans, five APs"""
    _, _, Z = grid(step); oper = np.isin(Z.ravel(), OPER); lin = lambda p: 10 ** (p / 10)
    noise = lin(-174 + 10 * math.log10(20e6) + 7); rows = []
    for s in SCEN:
        P = field(s, "2.4", step)[3][:, oper]; i, sig = P.argmax(0), P.max(0); v = {}
        for ch in itertools.product((1, 6, 11), repeat=5):
            if ch[0] != 1: continue
            C = np.array(ch); inter = (lin(P) * (C[:, None] == C[i])).sum(0) - lin(sig)
            v[ch] = 100 * (sig - 10 * np.log10(np.maximum(inter, 0) + noise) >= 25).mean()
        three = {k: x for k, x in v.items() if len(set(k)) == 3}
        lo, hi = min(three, key=three.get), max(three, key=three.get)
        rows.append([s, round(three[hi], 1), "-".join(map(str, hi)), round(three[lo], 1), "-".join(map(str, lo)), round(v[(1,) * 5], 1)])
    save("channel_plans_24GHz.csv", ["scenario", "best_pct", "best_plan", "worst_pct", "worst_plan", "all_same_channel_pct"], rows)

def extra(step=0.5):
    # 5 random variation of the signal (log-normal, sigma from the literature)
    X, Y, Z = grid(0.25); oper = np.isin(Z.ravel(), OPER)
    phi = np.vectorize(lambda t: 0.5 * (1 + math.erf(t / math.sqrt(2))))
    sets = {"1+2+3+4+5": range(5), "2+3+4+5": (1, 2, 3, 4), "1+2+3+4": (0, 1, 2, 3), "1+2+4": (0, 1, 3)}
    rows = []
    for s in SCEN:
        for b in FREQ:
            P = field(s, b, 0.25)[3][:, oper]
            for k, c in sets.items():
                rows.append([s, b, k] + [round(100 * phi((P[list(c)].max(0) - TARGET) / sg).mean(), 1) for sg in (6, 12)])
    save("random_variation.csv", ["scenario", "band_GHz", "APs", "pct_expected_sigma6", "pct_expected_sigma12"], rows)
    # 6 what each AP hears from the others in 2.4 GHz (carrier sense near -82 dBm)
    rows = []
    for s in SCEN:
        n, L = SCEN[s]
        for i, j in itertools.combinations(AP, 2):
            a, c = AP[i], AP[j]; cr = crossings(a[0] / PX, a[1] / PX, m([c[0]]), m([c[1]]))
            d = math.hypot(a[0] - c[0], a[1] - c[1]) / PX
            p = sum(a[3]["2.4"]) + c[3]["2.4"][1] - (20 * math.log10(FREQ["2.4"]) - 28 + 10 * n * math.log10(d) + float((cr @ np.array([L["2.4"][q] for q in KINDS], float))[0]))
            rows.append([s, f"{i}-{j}", round(d, 1), round(p, 1)])
    save("ap_to_ap_24GHz.csv", ["scenario", "pair", "distance_m", "level_dBm"], rows)
    # 7 best positions for k equal APs (FAP-221B), greedy start plus swaps
    X, Y, Z = grid(step); oper = np.isin(Z.ravel(), OPER)
    cand = np.flatnonzero(np.isin(Z.ravel(), OPER) & ((np.indices(X.shape)[0] % 2 == 0) & (np.indices(X.shape)[1] % 2 == 0)).ravel())
    cx, cy = X.ravel()[cand], Y.ravel()[cand]
    CR = [crossings(a, b, X, Y)[oper] for a, b in zip(cx, cy)]
    pw = AP[2][3]; rows = []
    for s in SCEN:
        n, L = SCEN[s]; M = {}
        for b in FREQ:
            M[b] = np.stack([rx(a, c, X.ravel()[oper], Y.ravel()[oper], sum(pw[b]), b, n, L[b], cr) for a, c, cr in zip(cx, cy, CR)])
        A, B = M["2.4"] >= TARGET, M["5"] >= TARGET; ok = A & B
        for k in (1, 2, 3, 4):
            best = None; rng = np.random.default_rng(k)
            for t in range(20):
                S = list(rng.choice(len(cand), k, replace=False)); cur = ok[S].any(0).mean(); moved = True
                while moved:
                    moved = False
                    for q in range(k):
                        rest = ok[[S[r] for r in range(k) if r != q]].any(0) if k > 1 else np.zeros(ok.shape[1], bool)
                        v = (ok | rest).mean(1); j = v.argmax()
                        if v[j] > cur + 1e-9: S[q], cur, moved = int(j), v[j], True
                if best is None or cur > best[0]: best = (cur, list(S))
                if cur == 1: break
            S = best[1]
            rows.append([s, k, round(100 * best[0], 1)] + ["; ".join(f"{cx[i]:.1f},{cy[i]:.1f} ({Z.ravel()[cand[i]]})" for i in S)])
    save("best_positions.csv", ["scenario", "n_APs", "pct_both_bands", "positions_m"], rows)

if __name__ == "__main__":
    main()
    channel_range()
    extra()
