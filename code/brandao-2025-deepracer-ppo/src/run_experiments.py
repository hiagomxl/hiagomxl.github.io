"""Runs the simulator experiments of the article and writes results/simulator_summary.csv.

Needs numpy and gcc. Takes about 22 minutes on two cores.
The track geometry is downloaded from the AWS DeepRacer Community repository.
"""
import csv, os, subprocess, sys, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

# every path below is relative to the folder of the article, whatever the current directory is
os.chdir(Path(__file__).resolve().parents[1])

TRACK_URL = "https://raw.githubusercontent.com/aws-deepracer-community/deepracer-race-data/main/raw_data/tracks/npy/Oval_track.npy"
SEEDS = int(sys.argv[1]) if len(sys.argv) > 1 else 30
MAX_STEPS = 70_000
GRID = [5000, 10000, 15000, 20000, 30000, 40000, 50000, 60000, 70000]

# batch, epochs, learning rate, entropy, discount, episodes between updates
BASE = {
    "balanced": "64 10 0.0003 0.01 0.99 20",
    "aggressive": "128 5 0.0005 0.01 0.995 25",
    "conservative": "256 10 0.0002 0.005 0.999 40",
}
ONE_FACTOR = {
    "gamma0995": "64 10 0.0003 0.01 0.995 20",
    "gamma0999": "64 10 0.0003 0.01 0.999 20",
    "lr0005": "64 10 0.0005 0.01 0.99 20",
    "lr0002": "64 10 0.0002 0.01 0.99 20",
    "batch128": "128 10 0.0003 0.01 0.99 20",
    "batch256": "256 10 0.0003 0.01 0.99 20",
    "epochs5": "64 5 0.0003 0.01 0.99 20",
    "entropy0005": "64 10 0.0003 0.005 0.99 20",
    "episodes40": "64 10 0.0003 0.01 0.99 40",
}
# variant -> (hyperparameters, reward mode, value scale); reward mode 1 multiplies the reward by speed
JOBS = {}
for k, v in BASE.items():
    JOBS["default_" + k] = (v, 0, 1)
    JOBS["speed_reward_" + k] = (v, 1, 1)
    JOBS["value_scale_" + k] = (v, 0, 0.02)
for k, v in ONE_FACTOR.items():
    JOBS["one_factor_" + k] = (v, 0, 1)


def prepare():
    os.makedirs("build", exist_ok=True)
    os.makedirs("results", exist_ok=True)
    urllib.request.urlretrieve(TRACK_URL, "build/Oval_track.npy")
    center = np.load("build/Oval_track.npy")[:, :2]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(center, axis=0).T))]
    q = np.linspace(0, s[-1], 401)
    np.savetxt("build/track.txt", np.c_[np.interp(q, s, center[:, 0]), np.interp(q, s, center[:, 1])], fmt="%.6f")
    subprocess.run("gcc -O3 -march=native -ffast-math src/deepracer_sim.c -o build/sim -lm", shell=True, check=True)


def run(job):
    name, seed = job
    hyper, reward, scale = JOBS[name]
    out = subprocess.run(f"build/sim build/track.txt {hyper} 1000000 {MAX_STEPS} {reward} {scale} {seed} 1",
                         shell=True, capture_output=True, text=True, check=True).stdout
    # columns: seed iteration episodes steps completion speed laps eval_completion lap_time std_steer std_speed
    rows = [list(map(float, line.split())) for line in out.splitlines()]
    laps = []
    for g in GRID:
        r = next(r for r in rows if r[3] >= g)
        laps.append(r[8] if r[6] == 5 else np.nan)
    return name, laps


if __name__ == "__main__":
    prepare()
    found = defaultdict(list)
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        for name, laps in pool.map(run, [(n, s) for n in JOBS for s in range(SEEDS)]):
            found[name].append(laps)
    with open("results/simulator_summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variant", "training_steps", "mean_lap_time_s", "ci95_s", "seeds"])
        for name, laps in found.items():
            for g, v in zip(GRID, np.array(laps).T):
                v = v[~np.isnan(v)]
                w.writerow([name, g, round(v.mean(), 3), round(1.96 * v.std(ddof=1) / len(v) ** 0.5, 3), len(v)])
