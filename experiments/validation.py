from __future__ import annotations

from typing import Any, Dict, List

from .config_schema import ExperimentConfig, ConfigError


def validate_experiment_config(cfg: ExperimentConfig) -> List[str]:
    warnings: List[str] = []
    if cfg.strategy.monte_carlo_enabled and cfg.strategy.monte_carlo_samples <= 0:
        warnings.append("monte_carlo_enabled is true but monte_carlo_samples <= 0; default code may ignore MC export.")
    if cfg.prediction.enabled and cfg.prediction.checkpoint_mode == "interval" and cfg.prediction.checkpoint_interval_s <= 0:
        raise ConfigError("prediction.checkpoint_interval_s must be positive")
    disturbances = cfg.disturbances or {}
    for key in ("tsr_events", "dwell_extension_events", "train_speed_restriction_events", "abnormal_dwell_events"):
        val = disturbances.get(key, [])
        if val is not None and not isinstance(val, list):
            raise ConfigError(f"disturbances.{key} must be a list")
    return warnings


def validate_runtime_outputs(paths: Dict[str, str]) -> List[str]:
    import os
    warnings: List[str] = []
    for name, path in sorted((paths or {}).items()):
        if path and not os.path.exists(path):
            warnings.append(f"Expected output not found: {name} -> {path}")
    return warnings
