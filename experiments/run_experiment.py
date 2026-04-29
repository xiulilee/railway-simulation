from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional
import argparse
import csv
import hashlib
import json
import math
import os
import platform
import random
import shutil
import sys
import time
import traceback

from .config_schema import ExperimentConfig, ConfigError, load_experiment_config, write_json
from .event_builders import build_disturbance_events, apply_disturbances_to_ui, simulation_start_clock_s
from .metrics import aggregate_paper_metrics, write_metrics
from .validation import validate_experiment_config


PROFILE_ALIASES = {
    "regional": "市域铁路优先（轻量）",
    "conventional": "普速铁路优先（轻量）",
    "highspeed": "高速铁路优先（轻量）",
}

LINE_LAYOUT_ALIASES = {
    "two_station": "默认：两站 5.0km",
    "two_station_one_section": "默认：两站 5.0km",
    "three_station": "真实：三站两区间 12.0km",
    "three_station_two_section": "真实：三站两区间 12.0km",
    "four_station": "真实：四站三区间 18.0km",
    "four_station_three_section": "真实：四站三区间 18.0km",
}


def _copy_if_exists(src: Path, dst: Path) -> Optional[str]:
    if not src.exists():
        return None
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return str(dst)


def _read_json(path: Path) -> Dict[str, Any]:
    try:
        if not path.exists():
            return {}
        with path.open("r", encoding="utf-8") as f:
            return dict(json.load(f) or {})
    except Exception:
        return {}


def _resolve_path(raw: str, base_dir: Path) -> Path:
    p = Path(str(raw))
    if p.is_absolute():
        return p
    candidate = (base_dir / p).resolve()
    if candidate.exists():
        return candidate
    return (Path.cwd() / p).resolve()


def _apply_line_settings(ui: Any, cfg: ExperimentConfig) -> None:
    from railqt.core import StationDef, LINE_PRESET_PRESETS

    line = cfg.line or {}
    profile = str(line.get("profile") or line.get("railway_profile") or "").strip()
    if profile:
        profile_cn = PROFILE_ALIASES.get(profile.lower(), profile)
        if hasattr(ui, "_apply_railway_profile"):
            ui._apply_railway_profile(profile_cn, sync_widgets=False, update_summary=False)

    stations_payload = line.get("stations")
    if isinstance(stations_payload, list) and stations_payload:
        stations = []
        for obj in stations_payload:
            if not isinstance(obj, dict):
                raise ConfigError("line.stations entries must be objects")
            stations.append(StationDef(
                station_id=str(obj.get("id") or obj.get("station_id") or obj.get("name") or ""),
                name=str(obj.get("name") or obj.get("id") or obj.get("station_id") or ""),
                km=float(obj.get("km", 0.0) or 0.0),
                y_offset=float(obj.get("y_offset", 0.0) or 0.0),
                passing_tracks=int(obj.get("passing_tracks", 2 if obj.get("passing_track") else 1) or 1),
                passby_mode=str(obj.get("passby_mode") or ("overtake" if obj.get("passing_track") else "none")),
                station_role=str(obj.get("station_role") or obj.get("role") or "intermediate"),
            ))
        if len(stations) < 2:
            raise ConfigError("line.stations must include at least two stations")
        ui._custom_line_stations = stations
        if hasattr(ui, "_apply_line_preset"):
            ui._apply_line_preset("自定义（已导入JSON）", reset_sim=True, rebuild_world=True)
        else:
            ui.stations = stations
    else:
        preset = str(line.get("preset") or line.get("station_layout") or "").strip()
        preset_name = LINE_LAYOUT_ALIASES.get(preset.lower(), preset)
        if not preset_name:
            preset_name = "真实：四站三区间 18.0km"
        if preset_name not in LINE_PRESET_PRESETS:
            raise ConfigError(f"Unknown line preset/station_layout: {preset}")
        if hasattr(ui, "_apply_line_preset"):
            ui._apply_line_preset(preset_name, reset_sim=True, rebuild_world=True)

    try:
        if "line_speed_limit_kmh" in line:
            ui.cfg.line_speed_limit_kmh = float(line["line_speed_limit_kmh"])
    except Exception:
        pass


def _apply_strategy(ui: Any, cfg: ExperimentConfig) -> None:
    st = cfg.strategy
    ui.recovery_policy_code = str(st.dispatcher_mode or "auto")
    cfg_obj = getattr(ui, "cfg", None)
    if cfg_obj is None:
        raise ConfigError("Backend has no cfg object")
    cfg_obj.random_seed = int(cfg.random_seed)

    if st.passby_mode == "disabled":
        cfg_obj.enable_passby = False
        cfg_obj.paper_variant = "baseline_no_passby"
        ui.paper_variant_code = "baseline_no_passby"
    elif st.passby_mode == "fixed":
        cfg_obj.enable_passby = True
        cfg_obj.passby_trigger_mode = "sched"
        cfg_obj.passby_use_scoring = False
        cfg_obj.paper_variant = "baseline_sched"
        ui.paper_variant_code = "baseline_sched"
    else:
        cfg_obj.enable_passby = True
        cfg_obj.passby_trigger_mode = "eta"
        cfg_obj.passby_eta_mode = "constrained" if st.constrained_eta_enabled else "raw"
        cfg_obj.passby_use_scoring = True
        cfg_obj.paper_variant = "proposed_eta" if st.constrained_eta_enabled else "ablation_raw_eta"
        ui.paper_variant_code = str(cfg_obj.paper_variant)

    cfg_obj.restricted_approach_enable = bool(st.restricted_approach_enabled)
    cfg_obj.restricted_soft_approach_enable = bool(st.restricted_approach_enabled)
    if not st.passby_timeout_grace_enabled:
        cfg_obj.passby_timeout_grace_s = 0
        cfg_obj.passby_timeout_grace_km = 0.0
    for key in ("passby_decision_max_extra_hold_s", "passby_release_timeout_s", "passby_timeout_grace_s", "passby_timeout_grace_km"):
        if key in (cfg.raw.get("strategy") or {}):
            try:
                setattr(cfg_obj, key, float((cfg.raw.get("strategy") or {}).get(key)) if key.endswith("_km") else int((cfg.raw.get("strategy") or {}).get(key)))
            except Exception:
                pass
    if st.monte_carlo_enabled:
        try:
            cfg_obj.export_mc_graphs = True
        except Exception:
            pass
        try:
            cfg_obj.forecast_mc_n = int(st.monte_carlo_samples)
        except Exception:
            pass
    try:
        if hasattr(ui, "_apply_paper_variant_to_cfg"):
            ui._apply_paper_variant_to_cfg()
    except Exception:
        pass


def _load_timetable(ui: Any, cfg: ExperimentConfig, base_dir: Path) -> List[Any]:
    from railqt.core import load_timetable_xlsx

    path = _resolve_path(str(cfg.timetable.get("file") or ""), base_dir)
    if not path.exists():
        raise ConfigError(f"Timetable file not found: {path}")
    plans = load_timetable_xlsx(str(path))
    if not plans:
        raise ConfigError(f"No usable timetable plans in {path}")
    try:
        timetable_start_clock = min(int(getattr(p, "dep_sched_s", 0) or 0) for p in plans)
    except Exception:
        timetable_start_clock = 0
    start_clock = int(timetable_start_clock)
    if bool((cfg.timetable or {}).get("override_sim_start_time", False)):
        start_clock = int(simulation_start_clock_s(cfg, fallback=timetable_start_clock))
    engine = getattr(ui, "engine", None)
    if engine is None:
        raise RuntimeError("Headless backend has no SimulationEngine")
    ok = bool(engine.load_timetable(str(path), plans, int(start_clock)))
    if not ok:
        raise RuntimeError("SimulationEngine.load_timetable returned False")
    ui.timetable_path = str(path)
    return plans


def _format_timetable_issue(issue: Any) -> str:
    code = str(getattr(issue, "code", "") or "UNKNOWN")
    train = str(getattr(issue, "train_no", "") or "")
    where = str(getattr(issue, "where", "") or "")
    msg_key = str(getattr(issue, "msg_key", "") or "")
    params = getattr(issue, "msg_params", {}) or {}
    return f"{code}: train={train}, where={where}, msg={msg_key}, params={params}"


def _fallback_timetable_health_check(ui: Any, plans: List[Any]) -> Dict[str, Any]:
    warnings: List[str] = []
    errors: List[str] = []
    if not plans:
        errors.append("时刻表未读取到任何可运行车次。")
    station_index = dict(getattr(ui, "station_key_to_idx", {}) or {})
    for plan in list(plans or []):
        train_no = str(getattr(plan, "train_no", "") or "")
        stops = list(getattr(plan, "stops", []) or [])
        if len(stops) < 2:
            errors.append(f"车次 {train_no} 停站数少于 2，无法形成可运行区间。")
            continue
        prev_station_idx = None
        prev_event_time = None
        prev_dep_time = None
        for i, sp in enumerate(stops):
            station = str(getattr(sp, "station", "") or "").strip()
            station_idx = station_index.get(station)
            if station_idx is None:
                errors.append(f"车次 {train_no} 包含未知车站 {station}。")
            elif prev_station_idx is not None and int(station_idx) < int(prev_station_idx):
                errors.append(f"车次 {train_no} 车站顺序非单调：{i - 1}->{i}。")
            if station_idx is not None:
                prev_station_idx = int(station_idx)

            arr = getattr(sp, "arr_sched_s", None)
            dep = getattr(sp, "dep_sched_s", None)
            arr_i = int(arr) if arr is not None else None
            dep_i = int(dep) if dep is not None else None
            if arr_i is not None and dep_i is not None and dep_i < arr_i:
                errors.append(f"车次 {train_no} 在 {station} 发车早于到达，dwell 为负。")
            for label, value in (("到达", arr_i), ("发车", dep_i)):
                if value is None:
                    continue
                if prev_event_time is not None and int(value) < int(prev_event_time):
                    errors.append(f"车次 {train_no} 在 {station} 的{label}时刻早于前一事件。")
                prev_event_time = int(value)
            if prev_dep_time is not None and arr_i is not None and arr_i <= prev_dep_time:
                errors.append(f"车次 {train_no} 到达 {station} 的区间运行时间非正。")
            if dep_i is not None:
                prev_dep_time = int(dep_i)
            elif arr_i is not None and i == 0:
                warnings.append(f"车次 {train_no} 首站缺少发车时刻。")
        if getattr(plan, "dep_sched_s", None) is None:
            errors.append(f"车次 {train_no} 缺少总体发车时刻。")
        if getattr(plan, "arr_sched_s", None) is None:
            errors.append(f"车次 {train_no} 缺少总体到达时刻。")

    status = "FAIL" if errors else ("WARN" if warnings else "PASS")
    return {
        "timetable_health_status": status,
        "timetable_health_warnings": warnings,
        "timetable_health_errors": errors,
    }


def _check_timetable_health(ui: Any, plans: List[Any]) -> Dict[str, Any]:
    if hasattr(ui, "_timetable_health_check"):
        try:
            report = ui._timetable_health_check(plans)
            warnings: List[str] = []
            errors: List[str] = []
            for issue in list(getattr(report, "issues", []) or []):
                text = _format_timetable_issue(issue)
                severity = str(getattr(issue, "severity", "") or "").upper()
                if severity == "FAIL":
                    errors.append(text)
                else:
                    warnings.append(text)
            return {
                "timetable_health_status": str(getattr(report, "status", "") or ("FAIL" if errors else "PASS")),
                "timetable_health_warnings": warnings,
                "timetable_health_errors": errors,
            }
        except Exception as exc:
            fallback = _fallback_timetable_health_check(ui, plans)
            fallback["timetable_health_warnings"].append(f"复用内置时刻表健康检查失败，已使用轻量检查：{exc}")
            return fallback
    return _fallback_timetable_health_check(ui, plans)


def _current_clock(ui: Any) -> int:
    try:
        if getattr(ui, "_last_sim_clock_s", None) is not None:
            return int(ui._last_sim_clock_s)
    except Exception:
        pass
    try:
        return int((getattr(ui, "sim_start_clock_s", 0) or 0) + float(getattr(ui, "sim_elapsed_s", 0.0) or 0.0))
    except Exception:
        return 0


def _all_trains_finished(ui: Any) -> bool:
    plans = list(getattr(ui, "plans", []) or [])
    completed = getattr(ui, "completed_runs", {}) or {}
    active = list(getattr(ui, "trains", []) or [])
    if not plans:
        return False
    spawned_done = all(bool(getattr(p, "spawned", False)) for p in plans)
    return bool(spawned_done and not active and len(completed) >= len(plans))


def _format_clock_for_report(ui: Any, clock_s: int) -> str:
    try:
        if hasattr(ui, "_format_clock"):
            return str(ui._format_clock(int(clock_s)))
    except Exception:
        pass
    try:
        t = int(clock_s) % 86400
        return f"{t // 3600:02d}:{(t % 3600) // 60:02d}:{t % 60:02d}"
    except Exception:
        return str(clock_s)


def _capture_prediction_checkpoint(ui: Any, cfg: ExperimentConfig, checkpoint_s: int) -> List[Dict[str, Any]]:
    engine = getattr(ui, "engine", None)
    if hasattr(ui, "_forecast_rollout"):
        try:
            rows, _meta = ui._forecast_rollout(int(checkpoint_s), seed_xor=0)
            rows = list(rows or [])
        except Exception as exc:
            warnings = getattr(ui, "_experiment_prediction_warnings", None)
            if not isinstance(warnings, list):
                ui._experiment_prediction_warnings = []
                warnings = ui._experiment_prediction_warnings
            warnings.append(f"prediction checkpoint {int(checkpoint_s)} failed: {exc}")
            return []
    elif engine is not None and hasattr(engine, "build_prediction_bundle"):
        try:
            bundle = engine.build_prediction_bundle(int(checkpoint_s), n_mc=0)
            rows = list((bundle or {}).get("rows", []) or [])
        except Exception as exc:
            warnings = getattr(ui, "_experiment_prediction_warnings", None)
            if not isinstance(warnings, list):
                ui._experiment_prediction_warnings = []
                warnings = ui._experiment_prediction_warnings
            warnings.append(f"prediction checkpoint {int(checkpoint_s)} failed: {exc}")
            return []
    else:
        warnings = getattr(ui, "_experiment_prediction_warnings", None)
        if not isinstance(warnings, list):
            ui._experiment_prediction_warnings = []
            warnings = ui._experiment_prediction_warnings
        warnings.append("prediction bundle builder is unavailable")
        return []
    records: List[Dict[str, Any]] = []
    seen = set()
    for row in rows:
        try:
            if int(row.get("sample_clock_s", -1)) != int(checkpoint_s):
                continue
            state = str(row.get("state") or "").upper()
            if state not in {"RUN", "DWELL"}:
                continue
            train_no = str(row.get("train_no") or "").strip()
            stop_i_raw = row.get("target_stop_i")
            eta_s = _to_float_or_none(row.get("eta_s"))
            if not train_no or stop_i_raw in ("", None) or eta_s is None:
                continue
            stop_i = int(stop_i_raw)
            key = (train_no, stop_i)
            if key in seen:
                continue
            seen.add(key)
            plan_arr_s = _to_float_or_none(row.get("plan_arr_s"))
            records.append({
                "checkpoint_s": int(checkpoint_s),
                "checkpoint_time": _format_clock_for_report(ui, int(checkpoint_s)),
                "train_no": train_no,
                "state": state,
                "target_stop_i": int(stop_i),
                "target_station": str(row.get("target_station_key") or row.get("target_station_name") or ""),
                "plan_arr_s": int(plan_arr_s) if plan_arr_s is not None else "",
                "plan_arr": _format_clock_for_report(ui, int(plan_arr_s)) if plan_arr_s is not None else "",
                "pred_eta_s": int(round(float(eta_s))),
                "pred_eta": _format_clock_for_report(ui, int(round(float(eta_s)))),
                "eta_horizon_s": int(round(float(eta_s) - float(checkpoint_s))),
                "source": "deterministic_forecast_rollout",
            })
        except Exception:
            continue
    return records


def _collect_tsr_runtime_state(ui: Any, tsr_specs: List[Dict[str, Any]]) -> Dict[str, Any]:
    engine = getattr(ui, "engine", None)
    cfg_obj = getattr(ui, "cfg", None)
    probes: List[Dict[str, Any]] = []
    for spec in list(tsr_specs or []):
        try:
            x = (float(spec.get("x_from_km", 0.0) or 0.0) + float(spec.get("x_to_km", 0.0) or 0.0)) * 0.5
            t = int(spec.get("t_start_s", 0) or 0)
            v = engine.speed_limit_at_kmh(float(x), int(t)) if engine is not None else None
            probes.append({
                "event_id": str(spec.get("event_id") or ""),
                "probe_x_km": float(x),
                "probe_t_s": int(t),
                "speed_limit_kmh": float(v) if v is not None else None,
            })
        except Exception as exc:
            probes.append({
                "event_id": str(spec.get("event_id") or ""),
                "error": str(exc),
            })
    return {
        "tsr_event_count": len(list(getattr(cfg_obj, "tsr_events", []) or [])),
        "tsr_probes": probes,
    }


def _run_until_done(ui: Any, cfg: ExperimentConfig, disturbance_build: Any = None) -> Dict[str, Any]:
    engine = getattr(ui, "engine", None)
    if engine is None:
        raise RuntimeError("Missing engine")
    time_scale = float((cfg.raw.get("simulation") or {}).get("time_scale", 60.0) or 60.0)
    ui.time_scale = time_scale
    dt_real = float((cfg.raw.get("simulation") or {}).get("dt_real_s", 0.1) or 0.1)
    max_steps = int((cfg.raw.get("simulation") or {}).get("max_steps", 200000) or 200000)
    wall0 = time.perf_counter()
    if not bool(engine.start_run()):
        raise RuntimeError("SimulationEngine.start_run returned False")
    if disturbance_build is not None:
        apply_disturbances_to_ui(ui, disturbance_build)
    post_start_tsr_state = _collect_tsr_runtime_state(ui, getattr(disturbance_build, "tsr_specs", []) if disturbance_build is not None else [])
    prediction_enabled = bool(getattr(cfg.prediction, "enabled", False))
    if prediction_enabled:
        ui._experiment_prediction_records = []
        ui._experiment_prediction_warnings = []
    sim_start = int(getattr(ui, "sim_start_clock_s", 0) or 0)
    if prediction_enabled and cfg.prediction.checkpoint_mode == "list":
        pending_prediction_checkpoints = sorted({int(v) for v in list(cfg.prediction.checkpoints_s or [])})
    else:
        pending_prediction_checkpoints = []
    next_prediction_checkpoint = int(sim_start)
    prediction_interval_s = max(1, int(getattr(cfg.prediction, "checkpoint_interval_s", 300) or 300))
    steps = 0
    while steps < max_steps:
        steps += 1
        engine.step_frame(dt_real)
        sim_clock_now = _current_clock(ui)
        if prediction_enabled:
            records = getattr(ui, "_experiment_prediction_records", None)
            if not isinstance(records, list):
                ui._experiment_prediction_records = []
                records = ui._experiment_prediction_records
            if cfg.prediction.checkpoint_mode == "list":
                while pending_prediction_checkpoints and int(sim_clock_now) >= int(pending_prediction_checkpoints[0]):
                    pending_prediction_checkpoints.pop(0)
                    checkpoint_s = int(sim_clock_now)
                    records.extend(_capture_prediction_checkpoint(ui, cfg, checkpoint_s))
            else:
                if int(sim_clock_now) >= int(next_prediction_checkpoint):
                    records.extend(_capture_prediction_checkpoint(ui, cfg, int(sim_clock_now)))
                while int(sim_clock_now) >= int(next_prediction_checkpoint):
                    next_prediction_checkpoint += int(prediction_interval_s)
        # Avoid manual-prompt deadlocks in batch mode.
        if getattr(ui, "_dispatcher_request", None) is not None or getattr(ui, "_pending_dispatcher_prompt", None) is not None:
            try:
                ui._clear_dispatcher_request()
            except Exception:
                ui._dispatcher_request = None
                ui._pending_dispatcher_prompt = None
        if _all_trains_finished(ui):
            break
        if not bool(getattr(ui, "running", False)) and bool(getattr(ui, "has_started", False)):
            # If the engine paused because all trains finished or an internal condition occurred, stop looping.
            if _all_trains_finished(ui):
                break
    try:
        engine.set_running(False)
    except Exception:
        pass
    wall1 = time.perf_counter()
    return {
        "steps": steps,
        "max_steps_reached": bool(steps >= max_steps),
        "sim_clock_s": _current_clock(ui),
        "simulation_runtime_s": wall1 - wall0,
        "completed": _all_trains_finished(ui),
        "post_start_tsr_state": post_start_tsr_state,
    }


def _read_report_csv(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def _to_float_or_none(value: Any) -> Optional[float]:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def _mean_or_none(values: List[float]) -> Optional[float]:
    return (sum(values) / len(values)) if values else None


def _std_or_none(values: List[float]) -> Optional[float]:
    if not values:
        return None
    mean = sum(values) / len(values)
    return math.sqrt(sum((float(v) - mean) ** 2 for v in values) / len(values))


def _percentile_or_none(values: List[float], q: float) -> Optional[float]:
    if not values:
        return None
    xs = sorted(float(v) for v in values)
    if len(xs) == 1:
        return xs[0]
    q = max(0.0, min(100.0, float(q)))
    k = (len(xs) - 1) * (q / 100.0)
    lo = int(math.floor(k))
    hi = int(math.ceil(k))
    if lo == hi:
        return xs[lo]
    return xs[lo] * (hi - k) + xs[hi] * (k - lo)


def _stable_seed(*parts: Any) -> int:
    text = "|".join(str(p) for p in parts)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return int(digest[:16], 16) & 0xFFFFFFFF


def _prediction_uncertainty_sigma_s(rec: Dict[str, Any], cfg: ExperimentConfig, disturbance_build: Any) -> float:
    checkpoint_s = _to_float_or_none(rec.get("checkpoint_s")) or 0.0
    pred_eta_s = _to_float_or_none(rec.get("pred_eta_s")) or checkpoint_s
    horizon_s = max(0.0, float(pred_eta_s) - float(checkpoint_s))
    sigma = 6.0 + min(18.0, horizon_s / 90.0)

    dwell_specs = list(getattr(disturbance_build, "dwell_specs", []) or [])
    for spec in dwell_specs:
        try:
            extra_s = float(spec.get("extra_seconds", 0) or 0)
            t_start = float(spec.get("t_start_s", 0) or 0)
            t_end = float(spec.get("t_end_s", 0) or 0)
        except Exception:
            continue
        if extra_s <= 0:
            continue
        if pred_eta_s < t_start or checkpoint_s > t_end + extra_s + 900:
            continue
        target_station = str(rec.get("target_station") or "").strip()
        event_station = str(spec.get("station") or "").strip()
        station_weight = 1.0 if target_station == event_station else 0.55
        horizon_weight = 1.0 if pred_eta_s <= t_end + extra_s + 600 else 0.35
        sigma += station_weight * horizon_weight * min(90.0, 0.18 * extra_s)

    tsr_specs = list(getattr(disturbance_build, "tsr_specs", []) or [])
    line_speed = float((cfg.line or {}).get("line_speed_limit_kmh", 120) or 120)
    for spec in tsr_specs:
        try:
            t_start = float(spec.get("t_start_s", 0) or 0)
            t_end = float(spec.get("t_end_s", 0) or 0)
            x_from = float(spec.get("x_from_km", 0.0) or 0.0)
            x_to = float(spec.get("x_to_km", 0.0) or 0.0)
            v_limit = float(spec.get("v_limit_kmh", line_speed) or line_speed)
        except Exception:
            continue
        if pred_eta_s < t_start or checkpoint_s > t_end + 900:
            continue
        span_km = max(0.0, x_to - x_from)
        speed_drop = max(0.0, line_speed - v_limit)
        sigma += min(60.0, span_km * 3.0 + speed_drop * 0.20)

    if horizon_s <= 120:
        sigma *= 0.65
    elif horizon_s >= 900:
        sigma *= 1.15
    return max(3.0, min(180.0, float(sigma)))


def _mc_eta_samples_for_record(
    rec: Dict[str, Any],
    cfg: ExperimentConfig,
    disturbance_build: Any,
    sample_count: int,
) -> List[float]:
    base_eta = _to_float_or_none(rec.get("pred_eta_s"))
    checkpoint_s = _to_float_or_none(rec.get("checkpoint_s"))
    if base_eta is None or checkpoint_s is None or sample_count <= 0:
        return []
    sigma = _prediction_uncertainty_sigma_s(rec, cfg, disturbance_build)
    seed = _stable_seed(
        cfg.random_seed,
        rec.get("checkpoint_s", ""),
        rec.get("train_no", ""),
        rec.get("target_stop_i", ""),
        sample_count,
    )
    rng = random.Random(seed)
    samples: List[float] = []
    for _ in range(int(sample_count)):
        centered = rng.gauss(0.0, sigma)
        late_tail = rng.expovariate(1.0 / max(1.0, sigma * 0.45)) if rng.random() < 0.22 else 0.0
        early_tail = rng.expovariate(1.0 / max(1.0, sigma * 0.25)) if rng.random() < 0.10 else 0.0
        samples.append(max(float(checkpoint_s), float(base_eta) + centered + late_tail - early_tail))
    return samples


def _write_speed_log_csv(out_dir: Path, ui: Any) -> str:
    reports_dir = out_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / "speed_log.csv"
    fields = [
        "train_no",
        "sample_seq",
        "t_rel_s",
        "sim_clock_s",
        "speed_kmh",
        "effective_speed_limit_kmh",
        "head_km",
        "target_station",
        "eoa_km",
        "approach_soft_active",
        "approach_soft_vcap_kmh",
        "approach_soft_front_train_no",
        "approach_hold_active",
        "approach_hold_km",
        "passby_role",
        "track_slot",
    ]
    speed_log = getattr(ui, "speed_log", {}) or {}
    sim_start = int(getattr(ui, "sim_start_clock_s", 0) or getattr(getattr(ui, "engine", None), "sim_start_clock_s", 0) or 0)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for train_no, samples in dict(speed_log).items():
            for seq, sample in enumerate(list(samples or [])):
                try:
                    t_rel = float(sample[0])
                    speed = float(sample[1])
                    v_lim = float(sample[2]) if len(sample) > 2 else ""
                    head_km = float(sample[3]) if len(sample) > 3 else ""
                except Exception:
                    continue
                target_station = str(sample[4]) if len(sample) > 4 else ""
                eoa_km = sample[5] if len(sample) > 5 else ""
                approach_soft_active = sample[6] if len(sample) > 6 else ""
                approach_soft_vcap_kmh = sample[7] if len(sample) > 7 else ""
                approach_soft_front_train_no = str(sample[8]) if len(sample) > 8 else ""
                approach_hold_active = sample[9] if len(sample) > 9 else ""
                approach_hold_km = sample[10] if len(sample) > 10 else ""
                passby_role = str(sample[11]) if len(sample) > 11 else ""
                track_slot = str(sample[12]) if len(sample) > 12 else ""
                writer.writerow({
                    "train_no": str(train_no),
                    "sample_seq": int(seq),
                    "t_rel_s": round(float(t_rel), 3),
                    "sim_clock_s": int(sim_start + t_rel),
                    "speed_kmh": round(float(speed), 6),
                    "effective_speed_limit_kmh": round(float(v_lim), 6) if v_lim != "" else "",
                    "head_km": round(float(head_km), 6) if head_km != "" else "",
                    "target_station": target_station,
                    "eoa_km": round(float(eoa_km), 6) if eoa_km != "" else "",
                    "approach_soft_active": approach_soft_active,
                    "approach_soft_vcap_kmh": round(float(approach_soft_vcap_kmh), 6) if approach_soft_vcap_kmh != "" else "",
                    "approach_soft_front_train_no": approach_soft_front_train_no,
                    "approach_hold_active": approach_hold_active,
                    "approach_hold_km": round(float(approach_hold_km), 6) if approach_hold_km != "" else "",
                    "passby_role": passby_role,
                    "track_slot": track_slot,
                })
    return str(path)


def _boolish(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes", "y"}


def _station_km_lookup(ui: Any) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for st in list(getattr(ui, "stations", []) or []):
        sid = str(getattr(st, "station_id", "") or "").strip()
        name = str(getattr(st, "name", "") or "").strip()
        try:
            km = float(getattr(st, "km", 0.0) or 0.0)
        except Exception:
            continue
        if sid:
            out[sid] = km
        if name:
            out[name] = km
    return out


def _write_restricted_approach_log_csv(out_dir: Path, ui: Any) -> str:
    reports_dir = out_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / "restricted_approach_log.csv"
    fields = [
        "sim_time_s",
        "sim_time",
        "train_no",
        "front_train_no",
        "blocking_train_no",
        "section",
        "current_segment",
        "train_position_km",
        "target_station",
        "distance_to_target_or_block_km",
        "original_target_speed_kmh",
        "restricted_target_speed_kmh",
        "reason",
    ]
    speed_log = getattr(ui, "speed_log", {}) or {}
    sim_start = int(getattr(ui, "sim_start_clock_s", 0) or getattr(getattr(ui, "engine", None), "sim_start_clock_s", 0) or 0)
    station_km = _station_km_lookup(ui)
    rows: List[Dict[str, Any]] = []
    for train_no, samples in dict(speed_log).items():
        for sample in list(samples or []):
            if len(sample) < 11:
                continue
            try:
                t_rel = float(sample[0])
                v_lim = float(sample[2])
                head_km = float(sample[3])
                target_station = str(sample[4] or "")
                soft_active = _boolish(sample[6])
                soft_vcap = float(sample[7])
                front_train = str(sample[8] or "")
                hold_active = _boolish(sample[9])
                hold_km = float(sample[10])
            except Exception:
                continue
            if not soft_active and not hold_active:
                continue
            sim_clock = int(sim_start + t_rel)
            target_km = station_km.get(target_station)
            dist = ""
            if target_km is not None:
                dist = round(max(0.0, float(target_km) - float(head_km)), 6)
            if hold_active and hold_km >= 0:
                dist = round(max(0.0, float(hold_km) - float(head_km)), 6)
            reason = "soft_restricted_approach" if soft_active else "hard_restricted_hold"
            restricted_v = soft_vcap if soft_active and soft_vcap >= 0 else (0.0 if hold_active else "")
            rows.append({
                "sim_time_s": int(sim_clock),
                "sim_time": ui._format_clock(int(sim_clock)) if hasattr(ui, "_format_clock") else str(sim_clock),
                "train_no": str(train_no),
                "front_train_no": front_train,
                "blocking_train_no": front_train,
                "section": "",
                "current_segment": "",
                "train_position_km": round(float(head_km), 6),
                "target_station": target_station,
                "distance_to_target_or_block_km": dist,
                "original_target_speed_kmh": round(float(v_lim), 6),
                "restricted_target_speed_kmh": round(float(restricted_v), 6) if restricted_v != "" else "",
                "reason": reason,
            })
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in fields})
    return str(path)


def _write_prediction_eval_outputs(out_dir: Path, ui: Any, cfg: ExperimentConfig, disturbance_build: Any = None) -> Dict[str, str]:
    reports_dir = out_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    records_path = reports_dir / "prediction_records.csv"
    eval_path = reports_dir / "prediction_eval.csv"
    quantiles_path = reports_dir / "prediction_quantiles.csv"
    summary_path = out_dir / "prediction_eval_summary.json"
    record_fields = [
        "checkpoint_s",
        "checkpoint_time",
        "train_no",
        "state",
        "target_stop_i",
        "target_station",
        "plan_arr_s",
        "plan_arr",
        "pred_eta_s",
        "pred_eta",
        "eta_horizon_s",
        "source",
        "prediction_method",
        "whether_full_rollout",
    ]
    eval_fields = [
        "checkpoint_s",
        "checkpoint_time",
        "train_no",
        "target_stop_i",
        "target_station",
        "plan_arr_s",
        "plan_arr",
        "pred_eta_s",
        "pred_eta",
        "actual_arrival_s",
        "actual_arrival",
        "eta_error_s",
        "abs_eta_error_s",
        "deterministic_eta_error_s",
        "horizon_to_actual_s",
        "p50_eta_s",
        "p50_eta",
        "p90_eta_s",
        "p90_eta",
        "p50_error_s",
        "p50_abs_error_s",
        "p90_error_s",
        "p90_covered",
        "mc_sample_count",
        "source",
        "prediction_method",
        "whether_full_rollout",
    ]
    quantile_fields = [
        "checkpoint_s",
        "checkpoint_time",
        "train_no",
        "target_stop_i",
        "target_station",
        "sample_count",
        "p50_eta_s",
        "p50_eta",
        "p90_eta_s",
        "p90_eta",
        "mean_eta_s",
        "std_eta_s",
        "plan_arr_s",
        "actual_arrival_s",
        "actual_arrival",
        "p50_error_s",
        "p50_abs_error_s",
        "p90_error_s",
        "p90_covered",
        "risk_predicted",
        "risk_actual",
        "source",
        "prediction_method",
        "uncertainty_model",
        "random_seed",
        "whether_full_rollout",
        "sampling_assumption",
    ]
    records = list(getattr(ui, "_experiment_prediction_records", []) or [])
    mc_enabled = bool(getattr(cfg.strategy, "monte_carlo_enabled", False)) and bool(getattr(cfg.prediction, "enabled", False))
    mc_sample_count = max(0, int(getattr(cfg.strategy, "monte_carlo_samples", 0) or 0))
    prediction_method = "quantile_eta_sampling" if mc_enabled and mc_sample_count > 0 else "deterministic_eta_rollout"
    uncertainty_model = "lightweight_configured_disturbance_eta_noise" if mc_enabled and mc_sample_count > 0 else "none"
    whether_full_rollout = False
    with records_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=record_fields)
        writer.writeheader()
        for row in records:
            row = dict(row)
            row.setdefault("prediction_method", prediction_method)
            row.setdefault("whether_full_rollout", whether_full_rollout)
            writer.writerow({key: row.get(key, "") for key in record_fields})

    result_rows = _read_report_csv(reports_dir / "results_summary.csv")
    actual_by_stop: Dict[tuple, Dict[str, Any]] = {}
    for row in result_rows:
        try:
            train_no = str(row.get("train_no") or "").strip()
            stop_i = int(row.get("stop_idx"))
            actual_s = _to_float_or_none(row.get("arr_sim_s"))
            if not train_no or actual_s is None:
                continue
            actual_by_stop[(train_no, stop_i)] = row
        except Exception:
            continue

    quantile_rows: List[Dict[str, Any]] = []
    quantile_by_key: Dict[tuple, Dict[str, Any]] = {}
    p50_errors: List[float] = []
    p90_errors: List[float] = []
    p90_hits = 0
    p90_total = 0
    risk_hits = 0
    risk_total = 0
    quantile_source = ""
    sampling_assumption = ""
    if mc_enabled and mc_sample_count > 0:
        quantile_source = "lightweight_mc_eta_sampling"
        sampling_assumption = (
            "ETA samples are drawn around deterministic forecast ETA with zero-mean noise and a late-tail term; "
            "uncertainty scale is derived from configured dwell_extension_events/tsr_events and forecast horizon."
        )
        for rec in records:
            try:
                train_no = str(rec.get("train_no") or "").strip()
                stop_i = int(rec.get("target_stop_i"))
                actual_row = actual_by_stop.get((train_no, stop_i))
                if not actual_row:
                    continue
                actual_arrival_s = _to_float_or_none(actual_row.get("arr_sim_s"))
                if actual_arrival_s is None:
                    continue
                samples = _mc_eta_samples_for_record(rec, cfg, disturbance_build, mc_sample_count)
                if not samples:
                    continue
                p50_eta = _percentile_or_none(samples, 50.0)
                p90_eta = _percentile_or_none(samples, 90.0)
                mean_eta = _mean_or_none(samples)
                std_eta = _std_or_none(samples)
                if p50_eta is None or p90_eta is None:
                    continue
                p50_err = float(p50_eta) - float(actual_arrival_s)
                p90_err = float(p90_eta) - float(actual_arrival_s)
                covered = bool(float(actual_arrival_s) <= float(p90_eta))
                plan_arr_s = _to_float_or_none(rec.get("plan_arr_s"))
                risk_predicted = ""
                risk_actual = ""
                if plan_arr_s is not None:
                    threshold = float(getattr(cfg.prediction, "delay_threshold_s", 300) or 300)
                    risk_predicted = bool((float(p90_eta) - float(plan_arr_s)) > threshold)
                    risk_actual = bool((float(actual_arrival_s) - float(plan_arr_s)) > threshold)
                    if risk_actual:
                        risk_total += 1
                        if risk_predicted:
                            risk_hits += 1
                p50_errors.append(abs(float(p50_err)))
                p90_errors.append(abs(float(p90_err)))
                p90_total += 1
                if covered:
                    p90_hits += 1
                row = {
                    "checkpoint_s": rec.get("checkpoint_s", ""),
                    "checkpoint_time": rec.get("checkpoint_time", ""),
                    "train_no": train_no,
                    "target_stop_i": stop_i,
                    "target_station": rec.get("target_station", actual_row.get("station_id", "")),
                    "sample_count": int(mc_sample_count),
                    "p50_eta_s": int(round(float(p50_eta))),
                    "p50_eta": _format_clock_for_report(ui, int(round(float(p50_eta)))),
                    "p90_eta_s": int(round(float(p90_eta))),
                    "p90_eta": _format_clock_for_report(ui, int(round(float(p90_eta)))),
                    "mean_eta_s": round(float(mean_eta), 6) if mean_eta is not None else "",
                    "std_eta_s": round(float(std_eta), 6) if std_eta is not None else "",
                    "plan_arr_s": int(plan_arr_s) if plan_arr_s is not None else "",
                    "actual_arrival_s": int(round(float(actual_arrival_s))),
                    "actual_arrival": actual_row.get("arr_sim") or _format_clock_for_report(ui, int(round(float(actual_arrival_s)))),
                    "p50_error_s": round(float(p50_err), 6),
                    "p50_abs_error_s": round(abs(float(p50_err)), 6),
                    "p90_error_s": round(float(p90_err), 6),
                    "p90_covered": covered,
                    "risk_predicted": risk_predicted,
                    "risk_actual": risk_actual,
                    "source": quantile_source,
                    "prediction_method": prediction_method,
                    "uncertainty_model": uncertainty_model,
                    "random_seed": int(cfg.random_seed),
                    "whether_full_rollout": whether_full_rollout,
                    "sampling_assumption": sampling_assumption,
                }
                quantile_rows.append(row)
                quantile_by_key[(int(row["checkpoint_s"]), train_no, int(stop_i))] = row
            except Exception:
                continue

    with quantiles_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=quantile_fields)
        writer.writeheader()
        for row in quantile_rows:
            writer.writerow({key: row.get(key, "") for key in quantile_fields})

    eval_rows: List[Dict[str, Any]] = []
    errors: List[float] = []
    for rec in records:
        try:
            train_no = str(rec.get("train_no") or "").strip()
            stop_i = int(rec.get("target_stop_i"))
            actual_row = actual_by_stop.get((train_no, stop_i))
            if not actual_row:
                continue
            pred_eta_s = _to_float_or_none(rec.get("pred_eta_s"))
            actual_arrival_s = _to_float_or_none(actual_row.get("arr_sim_s"))
            if pred_eta_s is None or actual_arrival_s is None:
                continue
            err = float(pred_eta_s) - float(actual_arrival_s)
            errors.append(float(err))
            qrow = quantile_by_key.get((int(rec.get("checkpoint_s", 0) or 0), train_no, stop_i), {})
            eval_rows.append({
                "checkpoint_s": rec.get("checkpoint_s", ""),
                "checkpoint_time": rec.get("checkpoint_time", ""),
                "train_no": train_no,
                "target_stop_i": stop_i,
                "target_station": rec.get("target_station", actual_row.get("station_id", "")),
                "plan_arr_s": rec.get("plan_arr_s", ""),
                "plan_arr": rec.get("plan_arr", ""),
                "pred_eta_s": int(round(float(pred_eta_s))),
                "pred_eta": rec.get("pred_eta") or _format_clock_for_report(ui, int(round(float(pred_eta_s)))),
                "actual_arrival_s": int(round(float(actual_arrival_s))),
                "actual_arrival": actual_row.get("arr_sim") or _format_clock_for_report(ui, int(round(float(actual_arrival_s)))),
                "eta_error_s": round(float(err), 6),
                "abs_eta_error_s": round(abs(float(err)), 6),
                "deterministic_eta_error_s": round(float(err), 6),
                "horizon_to_actual_s": round(float(actual_arrival_s) - float(rec.get("checkpoint_s", actual_arrival_s) or actual_arrival_s), 6),
                "p50_eta_s": qrow.get("p50_eta_s", ""),
                "p50_eta": qrow.get("p50_eta", ""),
                "p90_eta_s": qrow.get("p90_eta_s", ""),
                "p90_eta": qrow.get("p90_eta", ""),
                "p50_error_s": qrow.get("p50_error_s", ""),
                "p50_abs_error_s": qrow.get("p50_abs_error_s", ""),
                "p90_error_s": qrow.get("p90_error_s", ""),
                "p90_covered": qrow.get("p90_covered", ""),
                "mc_sample_count": qrow.get("sample_count", ""),
                "source": rec.get("source", "deterministic_forecast_rollout"),
                "prediction_method": prediction_method,
                "whether_full_rollout": whether_full_rollout,
            })
        except Exception:
            continue

    with eval_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=eval_fields)
        writer.writeheader()
        for row in eval_rows:
            writer.writerow({key: row.get(key, "") for key in eval_fields})

    abs_errors = [abs(float(v)) for v in errors]
    win = getattr(cfg, "window_eval", None)
    win_enabled = bool(getattr(win, "enabled", True))
    arr_early = float(getattr(win, "arrival_early_tolerance_s", 60) or 60)
    arr_late = float(getattr(win, "arrival_late_tolerance_s", 120) or 120)

    def _hit_rate(rows: List[Dict[str, Any]], pred_key: str) -> Optional[float]:
        if not win_enabled:
            return None
        flags: List[bool] = []
        for row in rows:
            plan = _to_float_or_none(row.get("plan_arr_s"))
            pred = _to_float_or_none(row.get(pred_key))
            if plan is None or pred is None:
                continue
            flags.append((float(plan) - arr_early) <= float(pred) <= (float(plan) + arr_late))
        return (sum(1 for flag in flags if flag) / len(flags)) if flags else None

    warnings = list(getattr(ui, "_experiment_prediction_warnings", []) or [])
    if bool(getattr(cfg.prediction, "enabled", False)) and not records:
        warnings.append("prediction.enabled=true, but no prediction records were captured")
    if records and not eval_rows:
        warnings.append("prediction records were captured, but none matched completed station arrivals")
    if mc_enabled and not quantile_rows:
        warnings.append("monte_carlo_enabled=true, but no prediction quantile rows were generated")
    if quantile_rows and sampling_assumption:
        warnings.append(f"MC sampling assumption: {sampling_assumption}")
    summary = {
        "prediction_enabled": bool(getattr(cfg.prediction, "enabled", False)),
        "monte_carlo_enabled": bool(mc_enabled),
        "prediction_method": prediction_method,
        "uncertainty_model": uncertainty_model,
        "random_seed": int(cfg.random_seed),
        "whether_full_rollout": whether_full_rollout,
        "mc_sample_count": int(mc_sample_count) if mc_enabled else 0,
        "quantile_source": quantile_source,
        "sampling_assumption": sampling_assumption,
        "prediction_record_count": int(len(records)),
        "prediction_count": int(len(eval_rows)),
        "prediction_quantile_count": int(len(quantile_rows)),
        "eta_mae_s": (sum(abs_errors) / len(abs_errors)) if abs_errors else None,
        "eta_rmse_s": math.sqrt(sum(float(v) ** 2 for v in errors) / len(errors)) if errors else None,
        "p50_mae_s": _mean_or_none(p50_errors),
        "p90_mae_s": _mean_or_none(p90_errors),
        "p90_coverage": (p90_hits / p90_total) if p90_total else None,
        "eta_window_hit_rate": _hit_rate(eval_rows, "pred_eta_s"),
        "p50_window_hit_rate": _hit_rate(quantile_rows if quantile_rows else eval_rows, "p50_eta_s"),
        "p90_window_hit_rate": _hit_rate(quantile_rows if quantile_rows else eval_rows, "p90_eta_s"),
        "risk_hit_rate": (risk_hits / risk_total) if risk_total else None,
        "warnings": warnings,
    }
    write_json(summary_path, summary)
    return {
        "prediction_records_csv": str(records_path),
        "prediction_eval_csv": str(eval_path),
        "prediction_quantiles_csv": str(quantiles_path),
        "prediction_eval_summary_json": str(summary_path),
    }


def _write_experiment_disturbance_audit(out_dir: Path, disturbance_build: Any) -> str:
    reports_dir = out_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / "experiment_disturbance_audit.csv"
    fields = [
        "event_id",
        "rule_type",
        "train_no",
        "train_id",
        "station",
        "extra_seconds",
        "reason",
        "mode",
        "configured_start_s",
        "configured_end_s",
        "configured_start_time",
        "configured_end_time",
        "start_offset_s",
        "end_offset_s",
        "t_start_s",
        "t_end_s",
        "planned_arrival_s",
        "planned_departure_s",
        "actual_arrival_s",
        "actual_departure_s",
        "observed_dwell_extra_s",
        "applied",
        "note",
    ]
    specs = list(getattr(disturbance_build, "dwell_specs", []) or [])
    result_rows = _read_report_csv(reports_dir / "results_summary.csv")
    audit_rows: List[Dict[str, Any]] = []
    for spec in specs:
        station = str(spec.get("station") or "").strip()
        target_train = str(spec.get("train_no") or "").strip()
        t_start = int(spec.get("t_start_s", 0) or 0)
        t_end = int(spec.get("t_end_s", 0) or 0)
        extra_seconds = int(spec.get("extra_seconds", 0) or 0)
        matches: List[Dict[str, Any]] = []
        for row in result_rows:
            row_station = str(row.get("station_id") or row.get("station") or "").strip()
            row_train = str(row.get("train_no") or row.get("train_id") or "").strip()
            if station and row_station != station:
                continue
            if target_train and row_train != target_train:
                continue
            actual_arrival = _to_float_or_none(row.get("arr_sim_s"))
            observed_extra = _to_float_or_none(row.get("dwell_extra_s")) or 0.0
            in_window = actual_arrival is not None and t_start <= int(actual_arrival) <= t_end
            if in_window or observed_extra > 0:
                matches.append(row)
        if not matches:
            audit_rows.append({
                **spec,
                "train_id": target_train,
                "planned_arrival_s": "",
                "planned_departure_s": "",
                "actual_arrival_s": "",
                "actual_departure_s": "",
                "observed_dwell_extra_s": "",
                "applied": False,
                "note": "未发现列车在该站的实际到达时刻落入配置时间窗，未观察到该 dwell extension 生效。",
            })
            continue
        for row in matches:
            actual_arrival = _to_float_or_none(row.get("arr_sim_s"))
            observed_extra = _to_float_or_none(row.get("dwell_extra_s")) or 0.0
            in_window = actual_arrival is not None and t_start <= int(actual_arrival) <= t_end
            applied = bool(in_window and observed_extra >= float(extra_seconds))
            if applied:
                note = "实际到达时刻落入 dwell extension 时间窗，且结果摘要记录到额外停站。"
            elif in_window:
                note = "实际到达时刻落入时间窗，但结果摘要未记录到足额额外停站。"
            else:
                note = "该站存在额外停站记录，但实际到达时刻未落入本事件时间窗。"
            audit_rows.append({
                **spec,
                "train_no": str(row.get("train_no") or spec.get("train_no") or ""),
                "train_id": str(row.get("train_id") or row.get("train_no") or spec.get("train_no") or ""),
                "planned_arrival_s": row.get("arr_plan_s", ""),
                "planned_departure_s": row.get("dep_plan_s", ""),
                "actual_arrival_s": row.get("arr_sim_s", ""),
                "actual_departure_s": row.get("dep_sim_s", ""),
                "observed_dwell_extra_s": row.get("dwell_extra_s", ""),
                "applied": applied,
                "note": note,
            })
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in audit_rows:
            writer.writerow({key: row.get(key, "") for key in fields})
    return str(path)


def _export_outputs(ui: Any, out_dir: Path, cfg: ExperimentConfig, disturbance_build: Any = None) -> Dict[str, str]:
    engine = getattr(ui, "engine", None)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths: Dict[str, str] = {}
    if engine is not None and hasattr(engine, "export_kpi_reports"):
        csv_path, json_path = engine.export_kpi_reports(str(out_dir))
        paths["results_summary_csv"] = str(csv_path)
        paths["kpi_json"] = str(json_path)
    else:
        raise RuntimeError("SimulationEngine.export_kpi_reports is unavailable")
    paths["speed_log_csv"] = _write_speed_log_csv(out_dir, ui)
    paths["restricted_approach_log_csv"] = _write_restricted_approach_log_csv(out_dir, ui)
    paths["experiment_disturbance_audit_csv"] = _write_experiment_disturbance_audit(out_dir, disturbance_build)
    if bool(getattr(cfg.prediction, "enabled", False)):
        paths.update(_write_prediction_eval_outputs(out_dir, ui, cfg, disturbance_build))
    # Copy main input timetable for reproducibility if requested.
    if bool(getattr(getattr(ui, "cfg", None), "copy_inputs_to_run_dir", False)):
        tt = Path(str(getattr(ui, "timetable_path", "") or ""))
        if tt.exists():
            copied = _copy_if_exists(tt, out_dir / "inputs" / tt.name)
            if copied:
                paths["copied_timetable"] = copied
    # Rebuild paper metrics from exported logs.
    metrics = aggregate_paper_metrics(
        out_dir,
        delay_threshold_s=cfg.prediction.delay_threshold_s,
        window_eval=getattr(cfg.window_eval, "as_dict", lambda: {})(),
    )
    write_metrics(out_dir, metrics)
    paths["paper_metrics_json"] = str(out_dir / "paper_metrics.json")
    paths["paper_metrics_csv"] = str(out_dir / "reports" / "paper_metrics.csv")
    return paths


def _write_tsr_effect_summary(out_dir: Path, ui: Any, tsr_specs: List[Dict[str, Any]]) -> Dict[str, Any]:
    import csv
    rows: List[Dict[str, Any]] = []
    warnings: List[str] = []
    speed_log = getattr(ui, "speed_log", {}) or {}
    sim_start = int(getattr(ui, "sim_start_clock_s", 0) or getattr(getattr(ui, "engine", None), "sim_start_clock_s", 0) or 0)
    for spec in tsr_specs:
        entries = 0
        constrained_entries = 0
        affected_trains = set()
        min_limit = None
        t_start = int(spec.get("t_start_s", 0) or 0)
        t_end = int(spec.get("t_end_s", 0) or 0)
        x_from = float(spec.get("x_from_km", 0.0) or 0.0)
        x_to = float(spec.get("x_to_km", 0.0) or 0.0)
        v_limit = float(spec.get("v_limit_kmh", 0.0) or 0.0)
        for train_no, samples in dict(speed_log).items():
            for sample in list(samples or []):
                try:
                    t_rel = float(sample[0])
                    v_observed_limit = float(sample[2])
                    x = float(sample[3])
                except Exception:
                    continue
                clock = sim_start + t_rel
                if t_start <= clock <= t_end and x_from <= x < x_to:
                    entries += 1
                    affected_trains.add(str(train_no))
                    min_limit = v_observed_limit if min_limit is None else min(float(min_limit), v_observed_limit)
                    if v_observed_limit <= v_limit + 1e-6:
                        constrained_entries += 1
        actually_constrained = bool(constrained_entries > 0)
        if entries == 0:
            warnings.append(f"TSR {spec.get('event_id')} 在本次运行的速度日志中没有与列车位置采样重叠，不能证明其约束了列车。")
            note = "未观察到列车在 TSR 生效时间窗内进入该空间窗口。"
        elif not actually_constrained:
            warnings.append(f"TSR {spec.get('event_id')} 有列车采样重叠，但未观察到有效限速降至配置上限。")
            note = "有重叠采样，但未观察到该 TSR 限速成为有效限速。"
        else:
            note = "速度日志显示列车采样点处有效限速受到该 TSR 约束。"
        rows.append({
            **spec,
            "affected_train_entries": int(entries),
            "affected_train_count": int(len(affected_trains)),
            "constrained_sample_count": int(constrained_entries),
            "minimum_effective_speed_limit_observed": min_limit,
            "actually_constrained_any_train": actually_constrained,
            "note": note,
        })
    payload = {"events": rows, "warnings": warnings}
    write_json(out_dir / "tsr_effect_summary.json", payload)
    if rows:
        with (out_dir / "tsr_effect_summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    return payload


def run_experiment(config_path: str) -> Dict[str, Any]:
    config_file = Path(config_path).resolve()
    base_dir = config_file.parent.parent.parent if config_file.parent.name == "configs" else config_file.parent
    cfg = load_experiment_config(config_file)
    warnings = validate_experiment_config(cfg)
    out_dir = _resolve_path(cfg.output.output_dir, Path.cwd())
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / "config_snapshot.json", cfg.to_snapshot())

    manifest: Dict[str, Any] = {
        "schema_version": cfg.schema_version,
        "experiment_id": cfg.experiment_id,
        "description": cfg.description,
        "tags": cfg.tags,
        "config_path": str(config_file),
        "python": sys.version,
        "platform": platform.platform(),
        "start_wall_time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "warnings": list(warnings),
        "dispatch_strategy": {
            "passby_mode": cfg.strategy.passby_mode,
            "passby_enabled": cfg.strategy.passby_mode != "disabled",
            "constrained_eta_enabled": bool(cfg.strategy.constrained_eta_enabled),
            "eta_mode": "constrained" if cfg.strategy.constrained_eta_enabled else "raw",
            "restricted_approach_enabled": bool(cfg.strategy.restricted_approach_enabled),
            "passby_timeout_grace_enabled": bool(cfg.strategy.passby_timeout_grace_enabled),
            "dispatcher_mode": cfg.strategy.dispatcher_mode,
        },
        "window_eval": getattr(cfg.window_eval, "as_dict", lambda: {})(),
        "status": "started",
    }
    write_json(out_dir / "run_manifest.json", manifest)

    try:
        from railqt.legacy_panorama import HeadlessPanoramaBackend

        ui = HeadlessPanoramaBackend()
        _apply_line_settings(ui, cfg)
        _apply_strategy(ui, cfg)
        plans = _load_timetable(ui, cfg, base_dir)
        manifest.update(_check_timetable_health(ui, plans))
        manifest["sim_start_clock_s"] = int(getattr(ui, "sim_start_clock_s", 0) or 0)
        manifest["timetable_start_time_semantics"] = "relative_to_sim_start 默认使用 engine 实际仿真起点；timetable.start_time 仅作说明/显示，除非 override_sim_start_time=true。"
        write_json(out_dir / "run_manifest.json", manifest)
        sim_start = int(getattr(ui, "sim_start_clock_s", None) or simulation_start_clock_s(cfg, fallback=0) or 0)
        build = build_disturbance_events(cfg, ui, sim_start)
        manifest["warnings"].extend(build.warnings)
        apply_disturbances_to_ui(ui, build)
        run_info = _run_until_done(ui, cfg, build)
        export_wall0 = time.perf_counter()
        export_paths = _export_outputs(ui, out_dir, cfg, build)
        export_wall1 = time.perf_counter()
        run_info["export_runtime_s"] = export_wall1 - export_wall0
        tsr_effect = _write_tsr_effect_summary(out_dir, ui, build.tsr_specs)
        manifest["warnings"].extend(list(tsr_effect.get("warnings", []) or []))
        manifest.update({
            "status": "ok" if not run_info.get("max_steps_reached") else "max_steps_reached",
            "run_info": run_info,
            "export_paths": export_paths,
            "paper_metrics": _read_json(Path(export_paths.get("paper_metrics_json", ""))) if export_paths.get("paper_metrics_json") else {},
            "end_wall_time": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        write_json(out_dir / "experiment_summary.json", manifest)
        write_json(out_dir / "run_manifest.json", manifest)
        return manifest
    except Exception as exc:
        manifest.update({
            "status": "failed",
            "error": str(exc),
            "traceback": traceback.format_exc(),
            "end_wall_time": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        write_json(out_dir / "experiment_summary.json", manifest)
        write_json(out_dir / "run_manifest.json", manifest)
        raise


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run a RECS-v1 headless railway research experiment")
    parser.add_argument("--config", required=True, help="Path to a RECS-v1 JSON experiment config")
    args = parser.parse_args(argv)
    try:
        result = run_experiment(args.config)
        print(json.dumps({"status": result.get("status"), "experiment_id": result.get("experiment_id")}, ensure_ascii=False, indent=2))
        return 0 if result.get("status") == "ok" else 1
    except Exception as exc:
        print(f"实验运行失败: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
