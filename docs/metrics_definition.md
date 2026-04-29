# Metrics Definition

## Delay Metrics

- `average_arrival_delay_s`: mean positive arrival delay.
- `total_arrival_delay_s`: sum of positive arrival delays.
- `max_arrival_delay_s`: maximum positive arrival delay.
- Signed error metrics keep early arrivals/departures as negative values.

## On-Time Rate

`on_time_rate` is based on terminal positive arrival delay and the configured on-time threshold.

## Window-Hit-Rate Metrics

- `actual_window_hit_rate`: actual arrival/departure events inside planned execution windows.
- `terminal_actual_window_hit_rate`: terminal arrival events inside their allowed windows.
- `station_event_window_hit_rate`: all key station arrival/departure events inside their windows.
- `eta_window_hit_rate`: deterministic ETA inside the planned arrival window.
- `p50_window_hit_rate`: P50 ETA inside the planned arrival window.
- `p90_window_hit_rate`: P90 ETA inside the planned arrival window.

## Prediction Metrics

- `eta_mae_s`: deterministic ETA mean absolute error.
- `p50_mae_s`: P50 mean absolute error.
- `p90_mae_s`: P90 mean absolute error.
- `p90_coverage`: whether the actual outcome is covered by the P90 risk boundary.
- `risk_hit_rate`: hit rate for actual delay-risk samples when such samples exist.

## Pass-by Metrics

- `passby_decision_count`: number of pass-by log rows.
- `passby_decision_group_count`: grouped decision count.
- `executed_passby_count`: executed/applied pass-by count.
- `passby_timeout_cancel_count`: pass-by cancellations caused by timeout.
- `passby_grace_hold_count`: timeout grace hold rows.
- `passby_release_protected_count`: protected releases under timeout grace.
