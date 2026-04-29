from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional
import json

SCHEMA_VERSION = "RECS-v1"


class ConfigError(ValueError):
    """Raised when a research experiment configuration is invalid."""


def _as_dict(value: Any, name: str) -> Dict[str, Any]:
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ConfigError(f"{name} must be an object/dict")
    return dict(value)


def _as_list(value: Any, name: str) -> List[Any]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ConfigError(f"{name} must be a list")
    return list(value)


@dataclass
class StrategyConfig:
    passby_mode: str = "dynamic"  # disabled | fixed | dynamic
    restricted_approach_enabled: bool = True
    constrained_eta_enabled: bool = True
    passby_timeout_grace_enabled: bool = True
    monte_carlo_enabled: bool = False
    monte_carlo_samples: int = 0
    dispatcher_mode: str = "auto"  # auto | none | advisory

    @staticmethod
    def from_dict(obj: Dict[str, Any]) -> "StrategyConfig":
        obj = _as_dict(obj, "strategy")
        passby_mode = str(obj.get("passby_mode", "dynamic") or "dynamic").strip().lower()
        if passby_mode not in {"disabled", "fixed", "dynamic"}:
            raise ConfigError("strategy.passby_mode must be disabled, fixed, or dynamic")
        dispatcher_mode = str(obj.get("dispatcher_mode", "auto") or "auto").strip().lower()
        if dispatcher_mode not in {"auto", "none", "advisory"}:
            raise ConfigError("strategy.dispatcher_mode must be auto, none, or advisory")
        return StrategyConfig(
            passby_mode=passby_mode,
            restricted_approach_enabled=bool(obj.get("restricted_approach_enabled", True)),
            constrained_eta_enabled=bool(obj.get("constrained_eta_enabled", True)),
            passby_timeout_grace_enabled=bool(obj.get("passby_timeout_grace_enabled", True)),
            monte_carlo_enabled=bool(obj.get("monte_carlo_enabled", False)),
            monte_carlo_samples=int(obj.get("monte_carlo_samples", 0) or 0),
            dispatcher_mode=dispatcher_mode,
        )


@dataclass
class PredictionConfig:
    enabled: bool = False
    checkpoint_mode: str = "interval"  # interval | list
    checkpoint_interval_s: int = 300
    checkpoints_s: List[int] = field(default_factory=list)
    delay_threshold_s: int = 300

    @staticmethod
    def from_dict(obj: Dict[str, Any]) -> "PredictionConfig":
        obj = _as_dict(obj, "prediction")
        mode = str(obj.get("checkpoint_mode", "interval") or "interval").strip().lower()
        if mode not in {"interval", "list"}:
            raise ConfigError("prediction.checkpoint_mode must be interval or list")
        return PredictionConfig(
            enabled=bool(obj.get("enabled", False)),
            checkpoint_mode=mode,
            checkpoint_interval_s=int(obj.get("checkpoint_interval_s", 300) or 300),
            checkpoints_s=[int(x) for x in _as_list(obj.get("checkpoints_s", []), "prediction.checkpoints_s")],
            delay_threshold_s=int(obj.get("delay_threshold_s", 300) or 300),
        )


@dataclass
class OutputConfig:
    output_dir: str = "experiments/outputs/default"
    export_logs: bool = True
    export_figures: bool = False
    export_metrics: bool = True

    @staticmethod
    def from_dict(obj: Dict[str, Any], experiment_id: str) -> "OutputConfig":
        obj = _as_dict(obj, "output")
        return OutputConfig(
            output_dir=str(obj.get("output_dir") or f"experiments/outputs/{experiment_id}"),
            export_logs=bool(obj.get("export_logs", True)),
            export_figures=bool(obj.get("export_figures", False)),
            export_metrics=bool(obj.get("export_metrics", True)),
        )


@dataclass
class WindowEvalConfig:
    enabled: bool = True
    arrival_early_tolerance_s: int = 60
    arrival_late_tolerance_s: int = 120
    departure_early_tolerance_s: int = 30
    departure_late_tolerance_s: int = 120
    terminal_arrival_late_tolerance_s: int = 180

    @staticmethod
    def from_dict(obj: Dict[str, Any]) -> "WindowEvalConfig":
        obj = _as_dict(obj, "window_eval")
        return WindowEvalConfig(
            enabled=bool(obj.get("enabled", True)),
            arrival_early_tolerance_s=int(obj.get("arrival_early_tolerance_s", 60) or 60),
            arrival_late_tolerance_s=int(obj.get("arrival_late_tolerance_s", 120) or 120),
            departure_early_tolerance_s=int(obj.get("departure_early_tolerance_s", 30) or 30),
            departure_late_tolerance_s=int(obj.get("departure_late_tolerance_s", 120) or 120),
            terminal_arrival_late_tolerance_s=int(obj.get("terminal_arrival_late_tolerance_s", 180) or 180),
        )

    def as_dict(self) -> Dict[str, Any]:
        return {
            "enabled": bool(self.enabled),
            "arrival_early_tolerance_s": int(self.arrival_early_tolerance_s),
            "arrival_late_tolerance_s": int(self.arrival_late_tolerance_s),
            "departure_early_tolerance_s": int(self.departure_early_tolerance_s),
            "departure_late_tolerance_s": int(self.departure_late_tolerance_s),
            "terminal_arrival_late_tolerance_s": int(self.terminal_arrival_late_tolerance_s),
        }


@dataclass
class ExperimentConfig:
    schema_version: str
    experiment_id: str
    description: str = ""
    random_seed: int = 0
    line: Dict[str, Any] = field(default_factory=dict)
    timetable: Dict[str, Any] = field(default_factory=dict)
    strategy: StrategyConfig = field(default_factory=StrategyConfig)
    disturbances: Dict[str, Any] = field(default_factory=dict)
    prediction: PredictionConfig = field(default_factory=PredictionConfig)
    window_eval: WindowEvalConfig = field(default_factory=WindowEvalConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    tags: List[str] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def from_dict(obj: Dict[str, Any]) -> "ExperimentConfig":
        if not isinstance(obj, dict):
            raise ConfigError("experiment config must be a JSON object")
        schema_version = str(obj.get("schema_version") or SCHEMA_VERSION)
        if schema_version != SCHEMA_VERSION:
            raise ConfigError(f"schema_version must be {SCHEMA_VERSION}")
        experiment_id = str(obj.get("experiment_id") or "").strip()
        if not experiment_id:
            raise ConfigError("experiment_id is required")
        timetable = _as_dict(obj.get("timetable"), "timetable")
        if not str(timetable.get("file") or "").strip():
            raise ConfigError("timetable.file is required")
        cfg = ExperimentConfig(
            schema_version=schema_version,
            experiment_id=experiment_id,
            description=str(obj.get("description") or ""),
            random_seed=int(obj.get("random_seed", 0) or 0),
            line=_as_dict(obj.get("line"), "line"),
            timetable=timetable,
            strategy=StrategyConfig.from_dict(_as_dict(obj.get("strategy"), "strategy")),
            disturbances=_as_dict(obj.get("disturbances"), "disturbances"),
            prediction=PredictionConfig.from_dict(_as_dict(obj.get("prediction"), "prediction")),
            window_eval=WindowEvalConfig.from_dict(_as_dict(obj.get("window_eval"), "window_eval")),
            output=OutputConfig.from_dict(_as_dict(obj.get("output"), "output"), experiment_id),
            tags=[str(x) for x in _as_list(obj.get("tags", []), "tags")],
            raw=dict(obj),
        )
        return cfg

    def to_snapshot(self) -> Dict[str, Any]:
        data = dict(self.raw)
        data["schema_version"] = self.schema_version
        data["experiment_id"] = self.experiment_id
        data["description"] = self.description
        data["random_seed"] = self.random_seed
        data.setdefault("line", self.line)
        data.setdefault("timetable", self.timetable)
        data.setdefault("strategy", self.strategy.__dict__)
        data.setdefault("disturbances", self.disturbances)
        data.setdefault("prediction", self.prediction.__dict__)
        data.setdefault("window_eval", self.window_eval.as_dict())
        data.setdefault("output", self.output.__dict__)
        data.setdefault("tags", self.tags)
        return data


def load_experiment_config(path: str | Path) -> ExperimentConfig:
    p = Path(path)
    with p.open("r", encoding="utf-8") as f:
        data = json.load(f)
    cfg = ExperimentConfig.from_dict(data)
    # Store absolute path for manifest use without changing the public schema.
    cfg.raw.setdefault("_config_path", str(p.resolve()))
    return cfg


def write_json(path: str | Path, payload: Dict[str, Any]) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
