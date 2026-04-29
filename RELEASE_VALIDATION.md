# Release Validation

Generated at: 2026-04-29T15:39:50+08:00
Python: 3.12.13
Platform: Windows

## Summary

Status: PASS

## Commands

### GUI import check

- Status: PASS
- Return code: 0
- Runtime: 0.471 s
- Command: `python -c from railqt.app import main; print('GUI import OK')`

Stdout excerpt:

```text
GUI import OK
```

### Headless baseline

- Status: PASS
- Return code: 0
- Runtime: 0.775 s
- Command: `python -m experiments.run_experiment --config experiments/configs/E0_paper_baseline.json`

Stdout excerpt:

```text
{
  "status": "ok",
  "experiment_id": "E0_paper_baseline"
}
```

### Smoke suite

- Status: PASS
- Return code: 0
- Runtime: 1.857 s
- Command: `python -m experiments.run_suite --suite experiments/suites/paper_smoke_suite.json`

Stdout excerpt:

```text
{
  "suite_id": "paper_smoke_suite",
  "failures": 0,
  "output_dir": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_smoke_suite"
}
```

### Mechanism validation suite

- Status: PASS
- Return code: 0
- Runtime: 8.334 s
- Command: `python -m experiments.run_suite --suite experiments/suites/paper_mechanism_validation_suite.json`

Stdout excerpt:

```text
{
  "suite_id": "paper_mechanism_validation_suite",
  "failures": 0,
  "output_dir": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_mechanism_validation_suite"
}
```

### Medium-scale suite

- Status: PASS
- Return code: 0
- Runtime: 79.623 s
- Command: `python -m experiments.run_suite --suite experiments/suites/paper_medium_scale_suite.json`

Stdout excerpt:

```text
{
  "suite_id": "paper_medium_scale_suite",
  "failures": 0,
  "output_dir": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_medium_scale_suite"
}
```

### Passby ablation suite

- Status: PASS
- Return code: 0
- Runtime: 3.307 s
- Command: `python -m experiments.run_suite --suite experiments/suites/paper_passby_ablation_suite.json`

Stdout excerpt:

```text
{
  "suite_id": "paper_passby_ablation_suite",
  "failures": 0,
  "output_dir": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_passby_ablation_suite"
}
```

### Timeout grace boundary suite

- Status: PASS
- Return code: 0
- Runtime: 4.97 s
- Command: `python -m experiments.run_suite --suite experiments/suites/paper_timeout_grace_boundary_suite.json`

Stdout excerpt:

```text
{
  "suite_id": "paper_timeout_grace_boundary_suite",
  "failures": 0,
  "output_dir": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_timeout_grace_boundary_suite"
}
```

### Prediction suite

- Status: PASS
- Return code: 0
- Runtime: 37.266 s
- Command: `python -m experiments.run_suite --suite experiments/suites/paper_prediction_suite.json`

Stdout excerpt:

```text
{
  "suite_id": "paper_prediction_suite",
  "failures": 0,
  "output_dir": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_prediction_suite"
}
```

### Build paper tables

- Status: PASS
- Return code: 0
- Runtime: 0.118 s
- Command: `python -m experiments.tools.build_paper_tables --outputs experiments/outputs`

Stdout excerpt:

```text
{
  "output_dir": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables",
  "tables": [
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\table_baseline_disturbance.csv",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\table_passby_ablation.csv",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\table_restricted_approach.csv",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\table_prediction_eval.csv",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\table_mc_sensitivity.csv",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\table_medium_scale_results.csv",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\table_scale_sensitivity.csv",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\table_timeout_grace_boundary.csv"
  ],
  "missing_metrics": []
}
```

### Build paper figures

- Status: PASS
- Return code: 0
- Runtime: 0.23 s
- Command: `python -m experiments.tools.build_paper_figures --outputs experiments/outputs`

Stdout excerpt:

```text
{
  "figure_dir": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures",
  "figures": [
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures\\fig_baseline_disturbance_delay.png",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures\\fig_baseline_disturbance_delay.svg",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures\\fig_passby_ablation_delay.png",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures\\fig_passby_ablation_delay.svg",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures\\fig_restricted_approach_comparison.png",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures\\fig_restricted_approach_comparison.svg",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures\\fig_prediction_error.png",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures\\fig_prediction_error.svg",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures\\fig_mc_sensitivity.png",
    "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures\\fig_mc_sensitivity.svg"
  ],
  "summary_md": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\paper_results_summary.md",
  "package_index": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_result_package_index.json"
}
```

### Validate outputs

- Status: PASS
- Return code: 0
- Runtime: 0.22 s
- Command: `python -m experiments.tools.validate_recs_v1_1 --outputs experiments/outputs`

Stdout excerpt:

```text
=0.7333333333333333"
    },
    {
      "status": "PASS",
      "check": "metric_not_null:station_event_window_hit_rate",
      "experiment_id": "E11_medium_passby_8st",
      "detail": "station_event_window_hit_rate=0.8238095238095238"
    },
    {
      "status": "PASS",
      "check": "prediction_metric_not_null:eta_window_hit_rate",
      "experiment_id": "E7_paper_mc_prediction_eval",
      "detail": "eta_window_hit_rate=0.6521739130434783"
    },
    {
      "status": "PASS",
      "check": "prediction_metric_not_null:p50_window_hit_rate",
      "experiment_id": "E7_paper_mc_prediction_eval",
      "detail": "p50_window_hit_rate=0.6521739130434783"
    },
    {
      "status": "PASS",
      "check": "prediction_metric_not_null:p90_window_hit_rate",
      "experiment_id": "E7_paper_mc_prediction_eval",
      "detail": "p90_window_hit_rate=0.6521739130434783"
    },
    {
      "status": "PASS",
      "check": "prediction_metric_not_null:p50_mae_s",
      "experiment_id": "E7_paper_mc_prediction_eval",
      "detail": "p50_mae_s=26.59904952173913"
    },
    {
      "status": "PASS",
      "check": "prediction_metric_not_null:p90_coverage",
      "experiment_id": "E7_paper_mc_prediction_eval",
      "detail": "p90_coverage=0.9565217391304348"
    },
    {
      "status": "PASS",
      "check": "prediction_summary_field:prediction_method",
      "experiment_id": "E7_paper_mc_prediction_eval",
      "detail": "prediction_method=quantile_eta_sampling"
    },
    {
      "status": "PASS",
      "check": "prediction_summary_field:mc_sample_count",
      "experiment_id": "E7_paper_mc_prediction_eval",
      "detail": "mc_sample_count=50"
    },
    {
      "status": "PASS",
      "check": "prediction_summary_field:uncertainty_model",
      "experiment_id": "E7_paper_mc_prediction_eval",
      "detail": "uncertainty_model=lightweight_configured_disturbance_eta_noise"
    },
    {
      "status": "PASS",
      "check": "prediction_summary_field:random_seed",
      "experiment_id": "E7_paper_mc_prediction_eval",
      "detail": "random_seed=20260428"
    },
    {
      "status": "PASS",
      "check": "prediction_summary_field:whether_full_rollout",
      "experiment_id": "E7_paper_mc_prediction_eval",
      "detail": "whether_full_rollout=False"
    },
    {
      "status": "PASS",
      "check": "no_constrained_eta_decides",
      "experiment_id": "E11_medium_no_constrained_eta_8st",
      "detail": "passby_decision_count=6"
    },
    {
      "status": "PASS",
      "check": "no_constrained_eta_not_no_passby",
      "experiment_id": "E11_medium_no_constrained_eta_8st",
      "detail": "core outputs differ from no_passby"
    },
    {
      "status": "PASS",
      "check": "timeout_grace_boundary_diff",
      "experiment_id": "E7_timeout_grace_boundary",
      "detail": "{\"passby_timeout_cancel_count\": [0, 3], \"passby_grace_hold_count\": [3, 0], \"passby_release_protected_count\": [3, 0], \"executed_passby_count\": [9, 6]}"
    },
    {
      "status": "PASS",
      "check": "paper_table_exists",
      "experiment_id": "table_medium_scale_results.csv",
      "detail": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\table_medium_scale_results.csv"
    },
    {
      "status": "PASS",
      "check": "paper_table_exists",
      "experiment_id": "table_scale_sensitivity.csv",
      "detail": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\table_scale_sensitivity.csv"
    },
    {
      "status": "PASS",
      "check": "paper_table_exists",
      "experiment_id": "table_timeout_grace_boundary.csv",
      "detail": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_tables\\table_timeout_grace_boundary.csv"
    },
    {
      "status": "PASS",
      "check": "paper_figures_dir_exists",
      "experiment_id": "",
      "detail": "<workspace>\\railway-timetable-execution-sim_v1.0\\experiments\\outputs\\paper_figures"
    }
  ]
}
```
