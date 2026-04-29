# Experiments

The `experiments/` package provides the headless reproduction layer for v1.0.

## Run a Single Experiment

```bash
python -m experiments.run_experiment --config experiments/configs/E0_paper_baseline.json
```

## Run a Suite

```bash
python -m experiments.run_suite --suite experiments/suites/paper_smoke_suite.json
```

## Output Folder Structure

Each experiment writes to `experiments/outputs/<experiment_id>/` and typically contains:

- `config_snapshot.json`
- `run_manifest.json`
- `experiment_summary.json`
- `paper_metrics.json`
- `reports/paper_metrics.csv`
- `reports/results_summary.csv`
- `reports/station_event_log.csv`
- optional logs such as `passby_decision_log.csv`, `restricted_approach_log.csv`, and prediction files

Suite outputs are written to `experiments/outputs/<suite_id>/` and include `suite_summary.csv`, `suite_summary.json`, and `failed_runs.json`.

## Config File Meaning

Experiment configs define timetable input, line configuration, strategy switches, disturbances, prediction settings, simulation settings, and output directory. Paths are relative to the repository root.

## Suite List

- `paper_smoke_suite.json`: quick baseline/TSR/dwell/pass-by smoke suite.
- `paper_mechanism_validation_suite.json`: restricted approach, timeout grace, and deterministic prediction smoke checks.
- `paper_medium_scale_suite.json`: 8-station medium-scale and 4/6/8/10-station scale cases.
- `paper_passby_ablation_suite.json`: pass-by strategy ablation cases.
- `paper_timeout_grace_boundary_suite.json`: dedicated timeout grace boundary scenario.
- `paper_prediction_suite.json`: deterministic ETA, P50/P90, and sample-count sensitivity.
- `sensitivity_suite.json`: compact public scale sensitivity suite.

## Build Paper Tables

```bash
python -m experiments.tools.build_paper_tables --outputs experiments/outputs
```

## Validate Outputs

```bash
python -m experiments.tools.validate_recs_v1_1 --outputs experiments/outputs
```

Smoke tests are useful for checking that the installation works. Paper-style suites are useful for reproducing the experiment tables and selected figures.
