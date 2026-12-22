# DeepRacer with PPO: simulator and results

Code and derived tables of the article [AWS DeepRacer with PPO](https://hiagomxl.github.io/articles/brandao-2025-deepracer-ppo.html) (Brandão, Ribeiro, Lopes and Ventura).

```
src/
  deepracer_sim.c        simplified simulator of the Oval Track and clipped PPO
  run_experiments.py     runs the 18 variants of the article
results/
  simulator_summary.csv                        mean lap time and 95% CI by training steps
  deepracer_evaluations_during_training.csv    derived from the DeepRacer training logs
  deepracer_commanded_speed.csv                derived from the DeepRacer training logs
```

To run: `python3 src/run_experiments.py` (numpy and gcc; about 22 minutes on two cores for 30 seeds). It overwrites `results/simulator_summary.csv` and creates a `build/` folder.

- In the simulator, the car follows first-order lags in speed and steering, fitted to our DeepRacer logs. It has no camera and no tire physics.
- In `simulator_summary.csv`, only seeds that completed five out of five laps enter the mean.
- The raw DeepRacer logs are not published because they hold AWS account identifiers.

The track geometry is downloaded from [aws-deepracer-community/deepracer-race-data](https://github.com/aws-deepracer-community/deepracer-race-data).
