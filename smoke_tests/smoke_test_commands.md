# Smoke Test Commands

```bash
python -c "from railqt.app import main; print('GUI import OK')"
python -m experiments.run_experiment --config experiments/configs/E0_paper_baseline.json
python -m experiments.run_suite --suite experiments/suites/paper_smoke_suite.json
python -m experiments.tools.validate_recs_v1_1 --outputs experiments/outputs
```
