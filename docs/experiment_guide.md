# Experiment Guide

1. Install dependencies.
2. Run the smoke suite.
3. Inspect `experiments/outputs/<suite_id>/failed_runs.json`.
4. Build paper tables.
5. Validate outputs.

Recommended first command:

```bash
python -m experiments.run_suite --suite experiments/suites/paper_smoke_suite.json
```
