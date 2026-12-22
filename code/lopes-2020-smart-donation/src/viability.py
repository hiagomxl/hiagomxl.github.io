"""Smart Donation (2020), revisited: survey intervals and financial model.

Usage: python src/viability.py   (standard library only)
Money in Brazilian reais (R$). Only grouped survey answers are used.
"""
import csv, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
REV1, COGS1, OPEX1, INVEST = 924795.19, 928993.19, 333010.0, 53000.0   # 2020 spreadsheet
DEPR = 1200.0
GROWTH = [2.8, 1.7, 1.0, 0.2]      # sales growth, years 2 to 5
OPEX_G = [0.30, 0.15, 0.07, 0.03]  # operating expenses
COGS_G = [0.11] * 4                # direct cost, as in the spreadsheet
SERVICE_TAX, INCOME_TAX = 0.05, 0.25
MEAL_PROMISED = 25.0               # value shown to the restaurant in the prototype
PAY_FEE = 0.04                     # payment processing, assumption
N = 55

def save(name, head, rows):
    OUT.mkdir(exist_ok=True)
    with open(OUT / name, "w", newline="") as f: w = csv.writer(f); w.writerow(head); w.writerows(rows)
    print("\n##", name); print(*head, sep="\t"); [print(*r, sep="\t") for r in rows]

def wilson(k, n, z=1.959964):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - h) / d, (c + h) / d

def series(x, g):
    out = [x]
    for k in g: out.append(out[-1] * (1 + k))
    return out

def flows(cogs_ratio=None):
    """yearly cash flow; cogs_ratio=None keeps the 2020 rule, else cost follows revenue"""
    R = series(REV1, GROWTH); O = series(OPEX1, OPEX_G)
    C = series(COGS1, COGS_G) if cogs_ratio is None else [r * cogs_ratio for r in R]
    F = [-INVEST]
    for r, c, o in zip(R, C, O):
        e = r * (1 - SERVICE_TAX) - c - o; F.append(e - max(e, 0) * INCOME_TAX + DEPR)
    return R, C, F

def npv(F, i): return sum(f / (1 + i) ** t for t, f in enumerate(F))

def irr(F):
    lo, hi = -0.9, 50.0
    if npv(F, lo) * npv(F, hi) > 0: return None
    for _ in range(200):
        m = (lo + hi) / 2
        if npv(F, lo) * npv(F, m) <= 0: hi = m
        else: lo = m
    return lo

def main():
    rows = []
    for r in csv.DictReader(open(ROOT / "data" / "survey_counts.csv")):
        k = int(r["count"]); a, b = wilson(k, N); rows.append([r["question"], r["answer"], k, round(100 * k / N, 1), round(100 * a, 1), round(100 * b, 1)])
    save("survey_intervals.csv", ["question", "answer", "n", "pct", "ci95_low", "ci95_high"], rows)
    plan = list(csv.DictReader(open(ROOT / "data" / "plan_2020.csv")))
    save("margins_2020.csv", ["item", "price", "unit_cost", "margin", "year1_revenue"],
         [[p["item"], p["price"], p["unit_cost"], round(float(p["price"]) - float(p["unit_cost"]), 2), round(float(p["price"]) * int(p["year1_units"]))] for p in plan])
    paid = sum(float(p["price"]) * int(p["year1_units"]) for p in plan[:4]); meals = int(plan[6]["year1_units"])
    save("year1_check.csv", ["quantity", "value"], [["paid by donors", round(paid)], ["meals forecast", meals], ["owed to restaurants at R$25", round(meals * MEAL_PROMISED)],
         ["share covered, pct", round(100 * paid / (meals * MEAL_PROMISED), 1)]])
    rows = []
    for name, ratio in (("2020 spreadsheet", None), ("cost follows sales", COGS1 / REV1)):
        R, C, F = flows(ratio); i = irr(F); acc = 0
        for t, f in enumerate(F):
            acc += f; rows.append([name, t, round(R[t - 1]) if t else 0, round(C[t - 1]) if t else 0, round(f), round(acc), "" if i is None else round(100 * i, 1)])
    save("cash_flow.csv", ["scenario", "year", "revenue", "direct_cost", "cash_flow", "accumulated", "irr_pct"], rows)
    rows = []
    for d in (0.0, 0.15):
        lo, hi = 0.0, 1.0
        for _ in range(100):
            m = (lo + hi) / 2
            if npv(flows(m)[2], d) > 0: lo = m
            else: hi = m
        rows.append([round(100 * d), round(100 * lo, 1)])
    save("max_direct_cost.csv", ["discount_rate_pct", "max_direct_cost_pct_of_sales"], rows)
    rows = []
    for meal, src in ((5.19, "Bom Prato, Santos, 2018"), (25.0, "2020 prototype"), (29.56, "commercial plate, ABBT 2019")):
        for fee in (0.05, 0.10, 0.15, 0.20, 0.30):
            net = fee * meal * (1 - SERVICE_TAX); q = OPEX1 / 12 / net
            rows.append([src, meal, round(100 * fee), round(meal * (1 + fee) / (1 - PAY_FEE), 2), round(net, 2), round(q), round(q * 12 / meals, 1),
                         round(q * 12 * meal * (1 + fee) / (1 - PAY_FEE) / 200)])
    save("break_even.csv", ["meal_source", "meal_value", "platform_fee_pct", "donor_pays", "net_per_meal", "meals_per_month", "times_2020_forecast", "donors_at_R$200_a_year"], rows)
    save("audit.csv", ["audit_rate_pct", "false_redemptions", "prob_at_least_one_audited_pct"],
         [[a, m, round(100 * (1 - (1 - a / 100) ** m), 1)] for a in (2, 5, 10) for m in (10, 30, 60)])

if __name__ == "__main__": main()
