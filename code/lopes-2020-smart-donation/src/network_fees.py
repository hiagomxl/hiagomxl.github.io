"""Network fees of 14 May 2020 in reais, against the price of one meal.
Fees: CoinMetrics and BitInfoCharts, as reported by NewsBTC (21 May 2020). Exchange rate: PTAX closing rate of 14 May 2020."""
import csv, os
PTAX = 5.9366; MEAL = 25.0; PRICE = 28.65; FEE = PRICE * .10; N = 27170
USD = {"bitcoin_mean": 5.10, "bitcoin_median": 2.88, "ethereum_mean": .55, "ethereum_median": .25}
def main(out="results"):
    rows = [("item", "usd", "brl", "share_of_meal", "share_of_platform_fee")]
    for k, u in USD.items(): b = u * PTAX; rows.append((k, u, round(b, 2), round(b / MEAL, 3), round(b / FEE, 3)))
    e = USD["ethereum_mean"] * PTAX
    for k, tx in (("one_tx_per_meal", N), ("four_tx_per_meal", 4 * N), ("one_root_per_day", 365)):
        rows.append((k + "_year_brl", "", round(tx * e, 2), round(tx * e / N, 3), ""))
    with open(os.path.join(out, "network_fees.csv"), "w", newline="") as f: csv.writer(f).writerows(rows)
    return rows
if __name__ == "__main__":
    for r in main(): print(*r)
