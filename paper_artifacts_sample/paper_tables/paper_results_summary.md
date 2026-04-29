# Paper Results Summary

Generated at: 2026-04-29T15:39:49+08:00

## Baseline / Disturbance

- E0 baseline total arrival delay is 0 s.
- E1 TSR total arrival delay is 60 s, with max arrival delay 30 s.
- E2 dwell extension total arrival delay is 0 s; its main visible effect is departure delay rather than positive arrival delay in this frozen table.

## Passby Ablation

- Full dynamic passby total arrival delay is 438 s with 3 executed passby moves.
- No-passby total arrival delay is 1686 s.
- No constrained ETA uses raw ETA while keeping passby enabled: total arrival delay N/A s and N/A executed passby moves.
- No timeout grace in the E4 ablation table has total arrival delay 438 s; dedicated boundary evidence is summarized separately.

## Restricted Approach

- Restricted approach on: 273 trigger rows across the run, total arrival delay 1902 s.
- Restricted approach off: 0 trigger rows, total arrival delay 1890 s.
- This result supports trigger/audit visibility and control constraint evidence. It should not be presented as proof that restricted approach significantly reduces delay in the current scenario.

## Prediction Evaluation

- Deterministic ETA evaluation: prediction_count = 23, ETA MAE = 26.78 s, ETA RMSE = 32.95 s.
- MC quantile evaluation: prediction_count = 23, P50 MAE = 26.60 s, P90 coverage = 0.9565, sample count = 50.

## MC Sensitivity

- Samples 20: P50 MAE = 27.76 s, P90 coverage = 0.9565.
- Samples 50: P50 MAE = 26.60 s, P90 coverage = 0.9565.
- Samples 100: P50 MAE = 27.73 s, P90 coverage = 0.9565.
- Samples 200: P50 MAE = 28.19 s, P90 coverage = 0.9565.

## Timeout Grace Boundary

- Boundary on: timeout cancels = 0, grace holds = 3, protected releases = 3.
- Boundary off: timeout cancels = 3, grace holds = 0, protected releases = 0.

## Required Cautions

- Timeout grace is best supported by the dedicated boundary scenario; broad E4/E6 scenarios may remain insensitive.
- Restricted approach currently demonstrates trigger logging and control constraints, not a significant delay-reduction claim.
- MC/P50/P90 uses lightweight ETA sampling around deterministic forecasts. It is not a full state-copy Monte Carlo simulation and is not calibrated against external real-world data.

## Generated Figures

- `fig_baseline_disturbance_delay.png`
- `fig_baseline_disturbance_delay.svg`
- `fig_passby_ablation_delay.png`
- `fig_passby_ablation_delay.svg`
- `fig_restricted_approach_comparison.png`
- `fig_restricted_approach_comparison.svg`
- `fig_prediction_error.png`
- `fig_prediction_error.svg`
- `fig_mc_sensitivity.png`
- `fig_mc_sensitivity.svg`
