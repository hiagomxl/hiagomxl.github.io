# Wireless network design for an office floor

Code for the article [Wireless Network Design for an Office Floor](https://hiagomxl.github.io/articles/lopes-2016-xpto-wifi-coverage.html).

A multi-wall path loss model of the floor designed in 2016: coverage by zone, every subset of the five access points, power limits, channels at 2.4 GHz, random variation of the signal and free positions. The floor is fictional and there are no on-site measurements.

```
pip install numpy
python src/coverage.py
```

It runs in a few seconds and writes the tables to `results/`.

| Path | Content |
| --- | --- |
| `src/coverage.py` | floor plan, wall losses, model and analyses |
| `results/coverage_by_zone.csv` | signal and area served, by zone, band and scenario |
| `results/ap_subsets.csv` | area served by each of the 31 combinations of access points |
| `results/best_positions.csv` | best positions found for 1 to 4 equal access points |
| `results/eirp_limits_5GHz.csv` | coverage with radiated power limits at 5 GHz |
| `results/channels_24GHz.csv` | best channel plans at 2.4 GHz |
| `results/channel_plans_24GHz.csv` | best and worst channel plans, and all access points on one channel |
| `results/random_variation.csv` | expected coverage with random signal variation |
| `results/ap_to_ap_24GHz.csv`, `results/areas.csv` | level between access points, floor areas |

The article also compares the model with the coverage maps of the 2016 planning program. That comparison is not in this script, because the maps are not published.
