# Method Overview

The framework performs rolling timetable execution simulation from Excel timetable inputs. Trains progress through a station sequence, planned arrival/departure events are compared with simulated events, and disturbances can be injected through the headless configuration layer.

## Rolling Simulation Framework

The runtime advances the timetable execution state step by step and exports event-level logs for downstream analysis.

## Timetable Execution

Timetables use train number, station, planned arrival time, and planned departure time. Public paper scenarios use station names such as `A, S1, S2, B` and their 6/8/10-station extensions.

## Delay Propagation

TSR and dwell-extension events alter train movement or stop durations. The resulting deviations are exported as positive-delay and signed-error metrics.

## Constrained ETA

Constrained ETA estimates consider operational constraints used by pass-by decision logic. A raw ETA mode is also available for ablation.

## Pass-by Decision

Dynamic pass-by evaluation compares candidate actions and logs candidate, executed, rejected, timeout, and protected-release outcomes.

## Restricted Approach

Restricted approach logging records control-trigger evidence without changing the public API or requiring GUI operation.

## Punctuality Risk Prediction

Prediction evaluation supports deterministic ETA and lightweight ETA distribution sampling for P50/P90 risk indicators. It is not a full stochastic railway rollout engine.
