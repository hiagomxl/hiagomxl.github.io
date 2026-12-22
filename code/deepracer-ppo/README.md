# DeepRacer with PPO: simulator and results

Code and derived tables of the article [AWS DeepRacer with PPO](https://hiagomxl.github.io/articles/brandao-2025-deepracer-ppo.html) (Brandão, Ribeiro, Lopes and Ventura).

- `deepracer_sim.c`: simplified simulator of the Oval Track and clipped PPO. The car follows first-order lags in speed and steering, fitted to our DeepRacer logs. It has no camera and no tire physics.
- `run_experiments.py`: runs the 18 variants of the article. `python3 run_experiments.py` (numpy and gcc; about 22 minutes on two cores for 30 seeds).
- `results/simulator_summary.csv`: mean lap time and 95% confidence interval by number of training steps. Only seeds that completed five out of five laps enter the mean.
- `results/deepracer_evaluations_during_training.csv` and `results/deepracer_commanded_speed.csv`: derived from the DeepRacer training logs. The raw logs are not published because they hold AWS account identifiers.

The track geometry is downloaded from [aws-deepracer-community/deepracer-race-data](https://github.com/aws-deepracer-community/deepracer-race-data).
