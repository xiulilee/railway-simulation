# Lightweight Railway Timetable Execution Simulator

## Version

v1.0

## Project Overview

This project is a lightweight rolling simulation framework for railway timetable execution. It supports timetable loading, disturbance injection, constrained-ETA-based pass-by decision evaluation, restricted approach control logging, punctuality-risk metrics, and reproducible headless experiment suites.

The simulator is intended for offline analysis, academic experiments, and teaching demonstrations.

## Features

- Qt-based GUI for timetable execution simulation
- Headless experiment runner
- Timetable loading from Excel
- Disturbance injection
- Pass-by decision evaluation
- Restricted approach control
- ETA / P50 / P90 risk indicators
- Window-hit-rate metrics
- Paper-style experiment suites
- Reproducible outputs

## Installation

Python 3.10+ is recommended.

```bash
pip install -r requirements.txt
```

GUI use requires PySide6. Headless experiments do not require manual GUI operation, but the package dependency list includes PySide6 because the project shares runtime modules. Paper figure generation requires matplotlib or the included lightweight figure backend dependencies.

## Quick Start: GUI

```bash
python run.py
```

## Quick Start: Headless Experiment

```bash
python -m experiments.run_experiment --config experiments/configs/E0_paper_baseline.json
```

## Run Experiment Suites

```bash
python -m experiments.run_suite --suite experiments/suites/paper_smoke_suite.json
```

## Build Paper Tables

```bash
python -m experiments.tools.build_paper_tables --outputs experiments/outputs
```

## Validate Outputs

```bash
python -m experiments.tools.validate_recs_v1_1 --outputs experiments/outputs
```

## Repository Structure

- `run.py`: main GUI entry point.
- `railqt/`: Qt GUI and simulation runtime modules.
- `experiments/`: headless experiment runner, configs, timetables, suites, metrics, and tools.
- `docs/`: method notes, metric definitions, reproduction guide, and limitations.
- `examples/`: small example configs and timetables.
- `paper_artifacts_sample/`: selected lightweight sample outputs for inspection.
- `smoke_tests/`: quick validation commands.

## Metrics

The experiment layer reports average arrival/departure delay, total positive delay, on-time rate, actual window-hit rates, terminal window-hit rates, station-event window-hit rates, ETA/P50/P90 window-hit rates, P90 coverage, pass-by counts, restricted approach trigger counts, and prediction errors.

`p90_coverage` and `p90_window_hit_rate` are intentionally different. `p90_coverage` checks whether the P90 risk boundary covers the actual result. `p90_window_hit_rate` checks whether the conservative P90 ETA itself remains inside the planned execution window.

## Known Limitations

- This is not a full signalling or interlocking simulator.
- This is not a microscopic train control model.
- Probability outputs are lightweight ETA distribution sampling, not field-calibrated stochastic railway operation prediction.
- Strategy evaluation results depend on timetable, line configuration, disturbance setting, and evaluation windows.
- The tool is intended for offline analysis, academic experiments, and teaching demonstrations.

## Citation

See `CITATION.cff`.

## License

See `LICENSE`.
