# Smart Donation, revisited

Code for the article [Smart Donation: Blockchain, Artificial Intelligence and Viability in a Meal Donation App](https://hiagomxl.github.io/articles/lopes-2020-smart-donation.html).

A 2020 business plan for donating meals, checked in numbers: survey, financial model, and four small experiments on the technologies the plan promised.

```
pip install numpy scipy        # only for allocation.py
python src/viability.py
python src/network_fees.py
python src/ledger.py
python src/voucher.py
python src/allocation.py
```

Run them from this folder. Together they take less than a minute and write the tables to `results/`.

| Script | What it does | Tables |
| --- | --- | --- |
| `src/viability.py` | survey intervals (Wilson), 2020 financial model with one rule changed, price of one meal, break-even volume, random audits | `survey_intervals`, `margins_2020`, `year1_check`, `cash_flow`, `max_direct_cost`, `break_even`, `audit` |
| `src/network_fees.py` | Bitcoin and Ethereum fees of May 14, 2020 in reais, against the price of a meal | `network_fees` |
| `src/ledger.py` | event log with a Merkle tree (as in RFC 6962), 3,000 alterations, inclusion proofs | `ledger` |
| `src/voucher.py` | same voucher presented by ten clients at once, code guessing, base rate of fraud alerts | `voucher` |
| `src/allocation.py` | who gets each meal, in 200 simulated cities: distance, equity, lottery, least served first | `allocation` |

## Data

- `data/survey_counts.csv`: answers of 55 people in May 2020, as counts only (questions and answers in Portuguese). The individual answers contain names and are not published.
- `data/plan_2020.csv`: prices, units and unit costs of the 2020 spreadsheet.

The experiments use synthetic data. They compare designs and do not predict results in a real city. These scripts are not a production system.
