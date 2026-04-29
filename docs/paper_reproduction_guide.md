# Paper Reproduction Guide

Run the following commands from the repository root:

```bash
python -m experiments.run_suite --suite experiments/suites/paper_smoke_suite.json
python -m experiments.run_suite --suite experiments/suites/paper_medium_scale_suite.json
python -m experiments.run_suite --suite experiments/suites/paper_passby_ablation_suite.json
python -m experiments.run_suite --suite experiments/suites/paper_timeout_grace_boundary_suite.json
python -m experiments.run_suite --suite experiments/suites/paper_prediction_suite.json
python -m experiments.tools.build_paper_tables --outputs experiments/outputs
python -m experiments.tools.validate_recs_v1_1 --outputs experiments/outputs
```

Use `paper_artifacts_sample/` as a small reference for expected output structure. Full outputs are intentionally ignored by git.
