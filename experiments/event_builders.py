from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Tuple

from .config_schema import ConfigError, ExperimentConfig


@dataclass
class BuildResult:
    tsr_events: List[Any]
    dwell_events: List[Any]
    warnings: List[str]
    tsr_specs: List[Dict[str, Any]]
    dwell_specs: List[Dict[str, Any]]


def _clock_hms_to_s(text: str) -> int:
    parts = str(text).strip().split(":")
    if len(parts) != 3:
        raise ConfigError(f"Invalid HH:MM:SS time: {text}")
    h, m, s = [int(x) for x in parts]
    return h * 3600 + m * 60 + s


def simulation_start_clock_s(cfg: ExperimentConfig, fallback: int = 0) -> int:
    tt = cfg.timetable or {}
    if not bool(tt.get("override_sim_start_time", False)):
        return int(fallback or 0)
    if "start_clock_s" in tt:
        return int(tt.get("start_clock_s") or 0)
    if "start_time" in tt and str(tt.get("start_time") or "").strip():
        return _clock_hms_to_s(str(tt.get("start_time")))
    return int(fallback or 0)


def _station_lookup(stations: Iterable[Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for st in list(stations or []):
        sid = str(getattr(st, "station_id", "") or "").strip()
        name = str(getattr(st, "name", "") or "").strip()
        if sid:
            out[sid] = st
        if name:
            out[name] = st
    return out


def _event_time_window(obj: Dict[str, Any], sim_start_s: int) -> Tuple[int, int]:
    mode = str(obj.get("mode") or "absolute_clock").strip().lower()
    if mode == "relative_to_sim_start":
        start = int(sim_start_s) + int(obj.get("start_offset_s", 0) or 0)
        end = int(sim_start_s) + int(obj.get("end_offset_s", 0) or 0)
    elif mode == "absolute_clock":
        if "t_start_s" in obj or "t_end_s" in obj:
            start = int(obj.get("t_start_s", 0) or 0)
            end = int(obj.get("t_end_s", 0) or 0)
        else:
            start = _clock_hms_to_s(str(obj.get("start_time")))
            end = _clock_hms_to_s(str(obj.get("end_time")))
    else:
        raise ConfigError("event.mode must be absolute_clock or relative_to_sim_start")
    if end <= start:
        raise ConfigError(f"Invalid event time window: {start} -> {end}")
    return start, end


def _km_window(obj: Dict[str, Any], stations: Iterable[Any]) -> Tuple[float, float]:
    if "x_from_km" in obj or "x_to_km" in obj:
        x1 = float(obj.get("x_from_km", 0.0) or 0.0)
        x2 = float(obj.get("x_to_km", 0.0) or 0.0)
    else:
        lookup = _station_lookup(stations)
        a = str(obj.get("section_from_station") or "").strip()
        b = str(obj.get("section_to_station") or "").strip()
        if a not in lookup or b not in lookup:
            raise ConfigError(f"Unknown TSR section station: {a!r} -> {b!r}")
        km_a = float(getattr(lookup[a], "km", 0.0) or 0.0)
        km_b = float(getattr(lookup[b], "km", 0.0) or 0.0)
        lo, hi = min(km_a, km_b), max(km_a, km_b)
        span = hi - lo
        from_ratio = float(obj.get("from_ratio", 0.0) or 0.0)
        to_ratio = float(obj.get("to_ratio", 1.0) or 1.0)
        if not (0.0 <= from_ratio < to_ratio <= 1.0):
            raise ConfigError("from_ratio/to_ratio must satisfy 0 <= from_ratio < to_ratio <= 1")
        x1 = lo + span * from_ratio
        x2 = lo + span * to_ratio
    if x2 <= x1:
        raise ConfigError(f"Invalid km window: {x1} -> {x2}")
    return x1, x2


def _line_range(stations: Iterable[Any]) -> Tuple[float, float]:
    kms = [float(getattr(st, "km", 0.0) or 0.0) for st in list(stations or [])]
    if not kms:
        return 0.0, 0.0
    return min(kms), max(kms)


def build_disturbance_events(cfg: ExperimentConfig, ui: Any, sim_start_s: int) -> BuildResult:
    """Build internal TSREvent and DwellEvent objects from RECS-v1 config."""
    from railqt.core import TSREvent, DwellEvent

    disturbances = cfg.disturbances or {}
    stations = list(getattr(ui, "stations", []) or [])
    line_min, line_max = _line_range(stations)
    warnings: List[str] = []
    tsr_events: List[Any] = []
    dwell_events: List[Any] = []
    tsr_specs: List[Dict[str, Any]] = []
    dwell_specs: List[Dict[str, Any]] = []

    for obj in list(disturbances.get("tsr_events", []) or []):
        if not isinstance(obj, dict):
            raise ConfigError("disturbances.tsr_events entries must be objects")
        t_start, t_end = _event_time_window(obj, sim_start_s)
        x1, x2 = _km_window(obj, stations)
        if x1 < line_min or x2 > line_max:
            raise ConfigError(f"TSR km window {x1}-{x2} outside line range {line_min}-{line_max}")
        v_limit = float(obj.get("v_limit_kmh", obj.get("value", 0.0)) or 0.0)
        if v_limit <= 0:
            raise ConfigError("TSR v_limit_kmh must be positive")
        event_id = str(obj.get("event_id") or obj.get("rule_id") or f"tsr_{len(tsr_events)+1}")
        reason = str(obj.get("reason") or event_id)
        tsr_events.append(TSREvent(t_start, t_end, x1, x2, v_limit, reason))
        tsr_specs.append({
            "event_id": event_id,
            "t_start_s": t_start,
            "t_end_s": t_end,
            "x_from_km": x1,
            "x_to_km": x2,
            "v_limit_kmh": v_limit,
            "reason": reason,
        })
        try:
            baseline = float(getattr(ui.cfg, "line_speed_limit_kmh", 0.0) or 0.0)
            if baseline and v_limit >= baseline:
                warnings.append(f"TSR {event_id} limit {v_limit} km/h is not below line_speed_limit {baseline} km/h; it may have no effect.")
        except Exception:
            pass

    for obj in list(disturbances.get("dwell_extension_events", []) or []):
        if not isinstance(obj, dict):
            raise ConfigError("disturbances.dwell_extension_events entries must be objects")
        t_start, t_end = _event_time_window(obj, sim_start_s)
        station = str(obj.get("station") or obj.get("station_key") or "").strip()
        if not station:
            raise ConfigError("dwell_extension_events.station is required")
        extra_s = int(obj.get("extra_seconds", obj.get("extra_s", 0)) or 0)
        if extra_s <= 0:
            raise ConfigError("dwell_extension_events.extra_seconds must be positive")
        event_id = str(obj.get("event_id") or obj.get("rule_id") or f"dwell_{len(dwell_events)+1}")
        reason = str(obj.get("reason") or obj.get("event_id") or "dwell_extension")
        dwell_events.append(DwellEvent(t_start, t_end, station, extra_s, reason))
        dwell_specs.append({
            "event_id": event_id,
            "rule_type": "dwell_extension",
            "station": station,
            "train_no": str(obj.get("train_no") or obj.get("train_id") or ""),
            "extra_seconds": int(extra_s),
            "reason": reason,
            "mode": str(obj.get("mode") or "absolute_clock"),
            "start_offset_s": obj.get("start_offset_s", ""),
            "end_offset_s": obj.get("end_offset_s", ""),
            "configured_start_s": obj.get("t_start_s", ""),
            "configured_end_s": obj.get("t_end_s", ""),
            "configured_start_time": obj.get("start_time", ""),
            "configured_end_time": obj.get("end_time", ""),
            "t_start_s": int(t_start),
            "t_end_s": int(t_end),
        })

    return BuildResult(tsr_events=tsr_events, dwell_events=dwell_events, warnings=warnings, tsr_specs=tsr_specs, dwell_specs=dwell_specs)


def apply_disturbances_to_ui(ui: Any, build: BuildResult) -> None:
    cfg = getattr(ui, "cfg", None)
    if cfg is None:
        raise ConfigError("Backend has no cfg object")
    if build.tsr_events:
        cfg.tsr_events = list(build.tsr_events)
    if build.dwell_events:
        cfg.dwell_events = list(build.dwell_events)
    # Invalidate speed-limit cache after TSR changes.
    for target in (ui, getattr(ui, "engine", None)):
        if target is None:
            continue
        for attr in ("_speed_limit_cache_clock_s", "_speed_limit_cache_table"):
            try:
                setattr(target, attr, None)
            except Exception:
                pass
