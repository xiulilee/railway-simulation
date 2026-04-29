from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional
import csv
import json
import math
import statistics


DEFAULT_WINDOW_EVAL = {
    "enabled": True,
    "arrival_early_tolerance_s": 60,
    "arrival_late_tolerance_s": 120,
    "departure_early_tolerance_s": 30,
    "departure_late_tolerance_s": 120,
    "terminal_arrival_late_tolerance_s": 180,
    "timeout_near_station_km": 0.6,
    "timeout_near_station_s": 90,
}


def _read_csv(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def _read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return dict(json.load(f) or {})
    except Exception:
        return {}


def _to_float(value: Any) -> Optional[float]:
    try:
        if value is None or value == "":
            return None
        return float(value)
    except Exception:
        return None


def _pick_float(row: Dict[str, Any], *keys: str) -> Optional[float]:
    for key in keys:
        value = _to_float(row.get(key))
        if value is not None:
            return value
    return None


def _to_bool(value: Any) -> Optional[bool]:
    if isinstance(value, bool):
        return value
    if value is None or value == "":
        return None
    text = str(value).strip().lower()
    if text in {"true", "1", "yes", "y", "applied", "executed", "approved", "covered"}:
        return True
    if text in {"false", "0", "no", "n", "rejected", "skipped", "not_applied", "cancelled", "denied"}:
        return False
    return None


def _mean(values: Iterable[float]) -> Optional[float]:
    vals = [float(v) for v in values]
    return float(statistics.mean(vals)) if vals else None


def _rmse(values: Iterable[float]) -> Optional[float]:
    vals = [float(v) for v in values]
    if not vals:
        return None
    return math.sqrt(sum(v * v for v in vals) / len(vals))


def _rate(flags: Iterable[bool]) -> Optional[float]:
    vals = [bool(v) for v in flags]
    return (sum(1 for v in vals if v) / len(vals)) if vals else None


def _window_cfg(raw: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    out = dict(DEFAULT_WINDOW_EVAL)
    if isinstance(raw, dict):
        out.update({key: value for key, value in raw.items() if value is not None})
    return out


def _in_window(value: Optional[float], plan: Optional[float], early_s: float, late_s: float) -> Optional[bool]:
    if value is None or plan is None:
        return None
    return (float(plan) - float(early_s)) <= float(value) <= (float(plan) + float(late_s))


def _metric_rows(result_rows: List[Dict[str, Any]], station_events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if result_rows:
        return result_rows
    seen = set()
    out: List[Dict[str, Any]] = []
    for row in station_events:
        key = (
            str(row.get("train_no") or row.get("train_id") or ""),
            str(row.get("stop_idx") or ""),
            str(row.get("station_id") or row.get("station") or ""),
        )
        if key in seen:
            continue
        seen.add(key)
        out.append(row)
    return out


def _last_stop_indices(rows: List[Dict[str, Any]]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for row in rows:
        train = str(row.get("train_no") or row.get("train_id") or "").strip()
        if not train:
            continue
        try:
            stop_idx = int(float(row.get("stop_idx"))) if row.get("stop_idx") not in (None, "") else None
        except Exception:
            stop_idx = None
        if stop_idx is not None:
            out[train] = max(stop_idx, out.get(train, -1))
    return out


def _is_terminal_row(row: Dict[str, Any], last_stop_idx_by_train: Dict[str, int]) -> bool:
    train = str(row.get("train_no") or row.get("train_id") or "").strip()
    event_kind = str(row.get("event_kind") or "").strip().lower()
    if event_kind == "arr_terminal":
        return True
    if str(row.get("is_terminal_stop") or "").strip().lower() in {"true", "1", "yes", "y"}:
        return True
    try:
        stop_idx = int(float(row.get("stop_idx"))) if row.get("stop_idx") not in (None, "") else None
    except Exception:
        stop_idx = None
    return bool(train and stop_idx is not None and stop_idx == last_stop_idx_by_train.get(train))


def _count_restricted_approach_triggers(*row_groups: List[Dict[str, Any]]) -> Optional[int]:
    trigger_keys = {
        "restricted_approach_triggered",
        "restricted_approach_applied",
        "restricted_approach_active",
        "restricted_soft_approach_triggered",
        "soft_restricted_approach_triggered",
        "soft_restricted_approach_active",
    }
    text_keys = {"control_mode", "approach_mode", "restriction_mode", "event_kind", "status", "status_reason", "note"}
    saw_trigger_field = False
    count = 0
    for rows in row_groups:
        for row in rows:
            for key in trigger_keys:
                if key not in row:
                    continue
                saw_trigger_field = True
                parsed = _to_bool(row.get(key))
                if parsed is True:
                    count += 1
                elif parsed is None and "restricted" in str(row.get(key) or "").lower():
                    count += 1
            for key in text_keys:
                text = str(row.get(key) or "").strip().lower()
                if "restricted_approach" in text or "restricted approach" in text:
                    count += 1
    return count if saw_trigger_field or count > 0 else None


def _strategy_snapshot(run_dir: Path) -> Dict[str, Any]:
    cfg = _read_json(run_dir / "config_snapshot.json")
    st = dict(cfg.get("strategy", {}) or {})
    dispatch = dict(cfg.get("dispatch", {}) or {})
    passby_mode = str(dispatch.get("passby_mode") or st.get("passby_mode") or "").strip().lower()
    constrained = dispatch.get("constrained_eta_enabled", st.get("constrained_eta_enabled"))
    timeout_grace = dispatch.get("passby_timeout_grace_enabled", st.get("passby_timeout_grace_enabled"))
    restricted = dispatch.get("restricted_approach_enabled", st.get("restricted_approach_enabled"))
    return {
        "dispatch_passby_mode": passby_mode,
        "dispatch_passby_enabled": False if passby_mode == "disabled" else (True if passby_mode else None),
        "dispatch_constrained_eta_enabled": constrained,
        "dispatch_eta_mode": "constrained" if bool(constrained) else "raw",
        "dispatch_restricted_approach_enabled": restricted,
        "dispatch_timeout_grace_enabled": timeout_grace,
        "random_seed": cfg.get("random_seed", None),
    }


def aggregate_paper_metrics(
    run_dir: str | Path,
    delay_threshold_s: int = 300,
    window_eval: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    run_dir = Path(run_dir)
    reports_dir = run_dir / "reports"
    warnings: List[str] = []
    expected_not_applicable: List[str] = []
    win = _window_cfg(window_eval)
    window_enabled = bool(win.get("enabled", True))
    cfg = _read_json(run_dir / "config_snapshot.json")
    strategy_cfg = dict(cfg.get("strategy", {}) or {})
    dispatch_cfg = dict(cfg.get("dispatch", {}) or {})
    prediction_cfg = dict(cfg.get("prediction", {}) or {})
    prediction_enabled = bool(prediction_cfg.get("enabled", False))
    passby_mode = str(dispatch_cfg.get("passby_mode") or strategy_cfg.get("passby_mode") or "").strip().lower()
    passby_enabled = passby_mode not in {"", "disabled", "off", "none"}
    restricted_enabled = bool(
        dispatch_cfg.get(
            "restricted_approach_enabled",
            strategy_cfg.get("restricted_approach_enabled", False),
        )
    )

    station_events = _read_csv(reports_dir / "station_event_log.csv")
    result_rows = _read_csv(reports_dir / "results_summary.csv")
    passby_rows = _read_csv(reports_dir / "passby_decision_log.csv")
    speed_rows = _read_csv(reports_dir / "speed_log.csv")
    restricted_rows = _read_csv(reports_dir / "restricted_approach_log.csv")
    prediction_eval = _read_csv(reports_dir / "prediction_eval.csv") or _read_csv(run_dir / "prediction_eval.csv")
    prediction_quantiles = _read_csv(reports_dir / "prediction_quantiles.csv")
    prediction_summary = _read_json(run_dir / "prediction_eval_summary.json")

    if not station_events:
        warnings.append("station_event_log.csv is missing or empty; station-event metrics are unavailable.")
    if not result_rows:
        warnings.append("results_summary.csv is missing or empty; delay/window metrics may be unavailable.")

    rows = _metric_rows(result_rows, station_events)
    last_stop_idx_by_train = _last_stop_indices(rows)

    train_ids = set()
    completed_train_ids = set()
    signed_arrival_errors: List[float] = []
    signed_departure_errors: List[float] = []
    arr_delays: List[float] = []
    dep_delays: List[float] = []
    terminal_arrival_delays_by_train: Dict[str, float] = {}
    station_window_flags: List[bool] = []
    terminal_window_flags: List[bool] = []

    for row in rows:
        train = str(row.get("train_no") or row.get("train_id") or "").strip()
        if train:
            train_ids.add(train)
        arr_sim = _pick_float(row, "arr_sim_s", "actual_arrival_s")
        arr_plan = _pick_float(row, "arr_plan_s", "planned_arrival_s")
        dep_sim = _pick_float(row, "dep_sim_s", "actual_departure_s")
        dep_plan = _pick_float(row, "dep_plan_s", "planned_departure_s")

        arr_err = _pick_float(row, "e_arr_s", "arrival_error_s", "arrival_delay_s", "arr_delay_s")
        if arr_err is None and arr_sim is not None and arr_plan is not None:
            arr_err = arr_sim - arr_plan
        dep_err = _pick_float(row, "e_dep_s", "departure_error_s", "departure_delay_s", "dep_delay_s")
        if dep_err is None and dep_sim is not None and dep_plan is not None:
            dep_err = dep_sim - dep_plan

        if arr_err is not None:
            signed_arrival_errors.append(float(arr_err))
            arr_delays.append(max(0.0, float(arr_err)))
        if dep_err is not None:
            signed_departure_errors.append(float(dep_err))
            dep_delays.append(max(0.0, float(dep_err)))

        if window_enabled:
            arr_hit = _in_window(
                arr_sim,
                arr_plan,
                float(win.get("arrival_early_tolerance_s", 60) or 60),
                float(win.get("arrival_late_tolerance_s", 120) or 120),
            )
            dep_hit = _in_window(
                dep_sim,
                dep_plan,
                float(win.get("departure_early_tolerance_s", 30) or 30),
                float(win.get("departure_late_tolerance_s", 120) or 120),
            )
            if arr_hit is not None:
                station_window_flags.append(bool(arr_hit))
            if dep_hit is not None:
                station_window_flags.append(bool(dep_hit))

        if train and _is_terminal_row(row, last_stop_idx_by_train) and arr_sim is not None:
            completed_train_ids.add(train)
            if arr_err is not None:
                terminal_arrival_delays_by_train[train] = max(0.0, float(arr_err))
            if window_enabled:
                term_hit = _in_window(
                    arr_sim,
                    arr_plan,
                    float(win.get("arrival_early_tolerance_s", 60) or 60),
                    float(win.get("terminal_arrival_late_tolerance_s", 180) or 180),
                )
                if term_hit is not None:
                    terminal_window_flags.append(bool(term_hit))

    if rows and not signed_arrival_errors:
        warnings.append("No signed arrival error samples could be read or computed.")
    if rows and not signed_departure_errors:
        warnings.append("No signed departure error samples could be read or computed.")
    if train_ids and not completed_train_ids:
        warnings.append("No completed trains were identified; terminal arrival records or terminal flags are missing.")

    candidate_only = 0
    candidate_row_count = 0
    executed = 0
    rejected = 0
    unclassified = 0
    timeout_cancel_count = 0
    grace_hold_count = 0
    release_protected_count = 0
    cancel_near_station_count = 0
    decision_groups = set()
    benefits: List[float] = []
    sacrifices: List[float] = []
    yield_extra_waits: List[float] = []
    for row in passby_rows:
        candidate_row_count += 1
        group_id = str(row.get("decision_group_id") or "").strip()
        decision_groups.add(group_id or (
            str(row.get("decision_time_s") or ""),
            str(row.get("station_id") or row.get("station_idx") or ""),
            str(row.get("front_train") or ""),
            str(row.get("rear_train") or ""),
        ))
        applied = _to_bool(row.get("applied"))
        status = str(row.get("status") or "").strip().lower()
        status_reason = str(row.get("status_reason") or "").strip().lower()
        action = str(row.get("selected_action") or row.get("action") or "").strip().lower()
        selected = _to_bool(row.get("selected"))
        if selected is None:
            selected = action in {"pass_stop", "pass_skip"}

        is_executed = applied is True or status in {"executed", "applied", "approved"} or status_reason in {"executed", "applied", "approved"}
        is_candidate_only = status == "candidate" or status_reason == "candidate_only"
        is_rejected = (
            status in {"rejected", "skipped", "not_applied", "cancelled", "denied", "infeasible", "blocked"}
            or status_reason in {"rejected", "skipped", "not_applied", "cancelled", "denied", "infeasible", "blocked", "timeout"}
            or (applied is False and bool(selected) and not is_candidate_only)
        )
        if is_executed:
            executed += 1
        elif is_candidate_only:
            candidate_only += 1
        elif is_rejected:
            rejected += 1
        else:
            unclassified += 1

        if is_executed:
            for key in ("score_improve_vs_none", "score_improve_s", "benefit_s", "saved_wait_s"):
                v = _to_float(row.get(key))
                if v is not None:
                    benefits.append(v)
                    break
            for key in ("front_extra_hold_s", "front_sacrifice_s", "extra_hold_s", "front_extra_wait_s", "yield_extra_wait_s"):
                v = _to_float(row.get(key))
                if v is not None:
                    sacrifices.append(v)
                    break
        if selected:
            v = _pick_float(row, "yield_extra_wait_s", "front_extra_hold_s", "front_extra_wait_s")
            if v is not None:
                yield_extra_waits.append(float(v))
        if status == "cancelled" and status_reason == "timeout":
            timeout_cancel_count += 1
            dist = _pick_float(row, "rear_train_distance_to_station_at_timeout_km", "timeout_grace_dist_km")
            eta = _pick_float(row, "rear_train_eta_to_station_at_timeout_s", "timeout_grace_eta_s")
            if (dist is not None and dist <= float(win.get("timeout_near_station_km", 0.6) or 0.6)) or (
                eta is not None and eta <= float(win.get("timeout_near_station_s", 90) or 90)
            ):
                cancel_near_station_count += 1
        if _pick_float(row, "timeout_grace_time_s") is not None:
            grace_hold_count += 1
            if is_executed or str(row.get("release_reason") or "").strip().lower() == "rear_cleared":
                release_protected_count += 1
    if unclassified:
        warnings.append(
            f"{unclassified} passby decision rows could not be classified and were not counted as executed/candidate/rejected."
        )

    eta_errors: List[float] = []
    p50_errors: List[float] = []
    p90_errors: List[float] = []
    p90_hits = 0
    p90_total = 0
    prediction_count = 0
    mc_sample_counts: List[int] = []
    risk_hits = 0
    risk_total = 0
    eta_window_flags: List[bool] = []
    p50_window_flags: List[bool] = []
    p90_window_flags: List[bool] = []

    for row in prediction_eval:
        if _pick_float(row, "eta_error_s", "deterministic_eta_error_s") is not None:
            prediction_count += 1
            eta_errors.append(abs(float(_pick_float(row, "eta_error_s", "deterministic_eta_error_s") or 0.0)))
        plan_arr = _pick_float(row, "plan_arr_s", "planned_arrival_s")
        if window_enabled:
            eta_hit = _in_window(_pick_float(row, "pred_eta_s", "eta_s"), plan_arr, float(win["arrival_early_tolerance_s"]), float(win["arrival_late_tolerance_s"]))
            p50_hit = _in_window(_pick_float(row, "p50_eta_s"), plan_arr, float(win["arrival_early_tolerance_s"]), float(win["arrival_late_tolerance_s"]))
            p90_hit = _in_window(_pick_float(row, "p90_eta_s"), plan_arr, float(win["arrival_early_tolerance_s"]), float(win["arrival_late_tolerance_s"]))
            if eta_hit is not None:
                eta_window_flags.append(bool(eta_hit))
            if p50_hit is not None:
                p50_window_flags.append(bool(p50_hit))
            if p90_hit is not None:
                p90_window_flags.append(bool(p90_hit))
        v = _to_float(row.get("p50_error_s"))
        if v is not None:
            p50_errors.append(abs(v))
        v = _to_float(row.get("p90_error_s"))
        if v is not None:
            p90_errors.append(abs(v))
        sc = _pick_float(row, "mc_sample_count", "sample_count")
        if sc is not None and sc > 0:
            mc_sample_counts.append(int(sc))
        cov = _to_bool(row.get("p90_covered") or row.get("p90_coverage"))
        if cov is not None:
            p90_total += 1
            if cov:
                p90_hits += 1

    if prediction_quantiles:
        p50_errors = []
        p90_errors = []
        p90_hits = 0
        p90_total = 0
        mc_sample_counts = []
        risk_hits = 0
        risk_total = 0
        p50_window_flags = []
        p90_window_flags = []
        for row in prediction_quantiles:
            v = _to_float(row.get("p50_error_s"))
            if v is not None:
                p50_errors.append(abs(v))
            v = _to_float(row.get("p90_error_s"))
            if v is not None:
                p90_errors.append(abs(v))
            sc = _pick_float(row, "sample_count", "mc_sample_count")
            if sc is not None and sc > 0:
                mc_sample_counts.append(int(sc))
            cov = _to_bool(row.get("p90_covered") or row.get("p90_coverage"))
            if cov is not None:
                p90_total += 1
                if cov:
                    p90_hits += 1
            risk_actual = _to_bool(row.get("risk_actual"))
            risk_pred = _to_bool(row.get("risk_predicted"))
            if risk_actual is True:
                risk_total += 1
                if risk_pred is True:
                    risk_hits += 1
            if window_enabled:
                plan_arr = _pick_float(row, "plan_arr_s", "planned_arrival_s")
                p50_hit = _in_window(_pick_float(row, "p50_eta_s"), plan_arr, float(win["arrival_early_tolerance_s"]), float(win["arrival_late_tolerance_s"]))
                p90_hit = _in_window(_pick_float(row, "p90_eta_s"), plan_arr, float(win["arrival_early_tolerance_s"]), float(win["arrival_late_tolerance_s"]))
                if p50_hit is not None:
                    p50_window_flags.append(bool(p50_hit))
                if p90_hit is not None:
                    p90_window_flags.append(bool(p90_hit))

    speeds: List[float] = []
    low_speed_rows = 0
    hard_stop_rows = 0
    for row in speed_rows:
        v = _pick_float(row, "speed_kmh", "v_kmh")
        if v is None:
            continue
        speeds.append(float(v))
        if 0.0 < v < 5.0:
            low_speed_rows += 1
        if v <= 1e-6:
            hard_stop_rows += 1

    restricted_log_path = reports_dir / "restricted_approach_log.csv"
    restricted_count = len(restricted_rows) if restricted_log_path.exists() else _count_restricted_approach_triggers(station_events, result_rows, passby_rows, speed_rows)
    restricted_train_ids = {
        str(row.get("train_no") or row.get("train_id") or "").strip()
        for row in restricted_rows
        if str(row.get("train_no") or row.get("train_id") or "").strip()
    }

    terminal_delays = list(terminal_arrival_delays_by_train.values())
    on_time_terminal = [d for d in terminal_delays if d <= float(delay_threshold_s)]
    delayed_train_ids = {train for train, delay in terminal_arrival_delays_by_train.items() if delay > float(delay_threshold_s)}

    metrics: Dict[str, Any] = {
        "total_trains": len(train_ids) if train_ids else None,
        "completed_trains": len(completed_train_ids) if completed_train_ids else None,
        "average_signed_arrival_error_s": _mean(signed_arrival_errors),
        "max_signed_arrival_error_s": max(signed_arrival_errors) if signed_arrival_errors else None,
        "min_signed_arrival_error_s": min(signed_arrival_errors) if signed_arrival_errors else None,
        "average_signed_departure_error_s": _mean(signed_departure_errors),
        "max_signed_departure_error_s": max(signed_departure_errors) if signed_departure_errors else None,
        "min_signed_departure_error_s": min(signed_departure_errors) if signed_departure_errors else None,
        "average_arrival_delay_s": _mean(arr_delays),
        "max_arrival_delay_s": max(arr_delays) if arr_delays else None,
        "average_departure_delay_s": _mean(dep_delays),
        "max_departure_delay_s": max(dep_delays) if dep_delays else None,
        "total_arrival_delay_s": sum(arr_delays) if arr_delays else None,
        "total_departure_delay_s": sum(dep_delays) if dep_delays else None,
        "on_time_threshold_s": int(delay_threshold_s),
        "on_time_rate": (len(on_time_terminal) / len(terminal_delays)) if terminal_delays else None,
        "delayed_train_count": len(delayed_train_ids),
        "delayed_train_event_count": len([d for d in arr_delays if d > float(delay_threshold_s)]),
        "actual_window_hit_rate": _rate(station_window_flags) if window_enabled else None,
        "terminal_actual_window_hit_rate": _rate(terminal_window_flags) if window_enabled else None,
        "station_event_window_hit_rate": _rate(station_window_flags) if window_enabled else None,
        "eta_window_hit_rate": _rate(eta_window_flags) if window_enabled else None,
        "p50_window_hit_rate": _rate(p50_window_flags) if window_enabled else None,
        "p90_window_hit_rate": _rate(p90_window_flags) if window_enabled else None,
        "window_eval_enabled": bool(window_enabled),
        "window_eval_arrival_early_tolerance_s": int(win.get("arrival_early_tolerance_s", 60) or 60),
        "window_eval_arrival_late_tolerance_s": int(win.get("arrival_late_tolerance_s", 120) or 120),
        "window_eval_departure_early_tolerance_s": int(win.get("departure_early_tolerance_s", 30) or 30),
        "window_eval_departure_late_tolerance_s": int(win.get("departure_late_tolerance_s", 120) or 120),
        "window_eval_terminal_arrival_late_tolerance_s": int(win.get("terminal_arrival_late_tolerance_s", 180) or 180),
        "passby_decision_count": len(passby_rows),
        "passby_candidate_row_count": candidate_row_count,
        "passby_decision_group_count": len(decision_groups) if passby_rows else 0,
        "candidate_only_count": candidate_only,
        "executed_passby_count": executed,
        "approved_passby_count": executed,
        "rejected_passby_count": rejected,
        "unclassified_passby_count": unclassified,
        "passby_timeout_cancel_count": timeout_cancel_count,
        "passby_grace_hold_count": grace_hold_count,
        "passby_release_protected_count": release_protected_count,
        "passby_cancel_near_station_count": cancel_near_station_count,
        "average_yield_extra_wait_s": _mean(yield_extra_waits),
        "max_yield_extra_wait_s": max(yield_extra_waits) if yield_extra_waits else None,
        "average_passby_benefit_s": _mean(benefits),
        "average_front_train_extra_wait_s": _mean(sacrifices),
        "restricted_approach_trigger_count": restricted_count,
        "restricted_approach_train_count": len(restricted_train_ids) if restricted_log_path.exists() else None,
        "low_speed_row_count": low_speed_rows if speed_rows else None,
        "min_speed_kmh": min(speeds) if speeds else None,
        "average_speed_kmh": _mean(speeds),
        "hard_stop_row_count": hard_stop_rows if speed_rows else None,
        "eta_mae_s": _mean(eta_errors),
        "eta_rmse_s": _rmse(eta_errors),
        "prediction_count": prediction_count if prediction_eval else None,
        "p50_mae_s": _mean(p50_errors),
        "p90_mae_s": _mean(p90_errors),
        "p90_coverage": (p90_hits / p90_total) if p90_total else None,
        "mc_sample_count": max(mc_sample_counts) if mc_sample_counts else None,
        "risk_hit_rate": (risk_hits / risk_total) if risk_total else None,
        "prediction_method": prediction_summary.get("prediction_method") if prediction_enabled else "prediction_disabled",
        "uncertainty_model": prediction_summary.get("uncertainty_model") if prediction_enabled else "prediction_disabled",
        "whether_full_rollout": prediction_summary.get("whether_full_rollout") if prediction_enabled else None,
    }
    metrics.update(_strategy_snapshot(run_dir))

    null_reasons = {
        "total_trains": "No train_no/train_id values were identified.",
        "completed_trains": "No completed trains were identified.",
        "average_signed_arrival_error_s": "No signed arrival error samples are available.",
        "average_signed_departure_error_s": "No signed departure error samples are available.",
        "average_arrival_delay_s": "No arrival delay samples are available.",
        "average_departure_delay_s": "No departure delay samples are available.",
        "on_time_rate": "No terminal arrival delay samples are available.",
        "actual_window_hit_rate": "No actual station event samples are available for window evaluation.",
        "terminal_actual_window_hit_rate": "No terminal arrival samples are available for window evaluation.",
        "station_event_window_hit_rate": "No station event samples are available for window evaluation.",
        "eta_window_hit_rate": "Prediction is disabled or prediction_eval.csv has no plan_arr_s/pred_eta_s samples.",
        "p50_window_hit_rate": "Prediction quantile sampling is disabled or prediction_quantiles.csv has no plan_arr_s/p50_eta_s samples.",
        "p90_window_hit_rate": "Prediction quantile sampling is disabled or prediction_quantiles.csv has no plan_arr_s/p90_eta_s samples.",
        "average_yield_extra_wait_s": "Passby is disabled or no selected yield/front extra wait samples are available.",
        "average_passby_benefit_s": "Passby is disabled or no executed passby benefit samples are available.",
        "average_front_train_extra_wait_s": "Passby is disabled or no executed front-train extra wait samples are available.",
        "restricted_approach_trigger_count": "Restricted approach is disabled or no restricted approach log is available.",
        "restricted_approach_train_count": "Restricted approach is disabled or restricted_approach_log.csv is empty.",
        "low_speed_row_count": "speed_log.csv is missing or empty.",
        "average_speed_kmh": "speed_log.csv is missing or empty.",
        "eta_mae_s": "Prediction is disabled or prediction_eval.csv is empty.",
        "eta_rmse_s": "Prediction is disabled or prediction_eval.csv is empty.",
        "prediction_count": "Prediction is disabled or prediction_eval.csv is empty.",
        "p50_mae_s": "Quantile prediction is disabled or prediction_quantiles.csv has no p50_error_s samples.",
        "p90_mae_s": "Quantile prediction is disabled or prediction_quantiles.csv has no p90_error_s samples.",
        "p90_coverage": "Quantile prediction is disabled or prediction_quantiles.csv has no p90_covered samples.",
        "mc_sample_count": "Quantile prediction is disabled or prediction_quantiles.csv has no sample_count values.",
        "risk_hit_rate": "No positive actual delay-risk samples are available for risk-hit evaluation.",
        "prediction_method": "Prediction is disabled or prediction_eval_summary.json is missing.",
        "uncertainty_model": "Prediction is disabled or prediction_eval_summary.json is missing.",
        "whether_full_rollout": "Prediction is disabled or prediction_eval_summary.json is missing.",
    }
    expected_null_when_prediction_disabled = {
        "eta_window_hit_rate",
        "p50_window_hit_rate",
        "p90_window_hit_rate",
        "eta_mae_s",
        "eta_rmse_s",
        "prediction_count",
        "p50_mae_s",
        "p90_mae_s",
        "p90_coverage",
        "mc_sample_count",
        "risk_hit_rate",
        "whether_full_rollout",
    }
    expected_null_when_passby_disabled = {
        "average_yield_extra_wait_s",
        "average_passby_benefit_s",
        "average_front_train_extra_wait_s",
    }
    expected_null_when_restricted_disabled = {
        "restricted_approach_trigger_count",
        "restricted_approach_train_count",
    }
    unavailable_reasons: Dict[str, str] = {}
    for key, reason in null_reasons.items():
        if metrics.get(key) is None:
            unavailable_reasons[key] = reason
            if key in expected_null_when_prediction_disabled and not prediction_enabled:
                expected_not_applicable.append(key)
            elif key in expected_null_when_passby_disabled and not passby_enabled:
                expected_not_applicable.append(key)
            elif key in expected_null_when_restricted_disabled and not restricted_enabled:
                expected_not_applicable.append(key)
            elif key in {"low_speed_row_count", "average_speed_kmh", "risk_hit_rate"}:
                expected_not_applicable.append(key)
            else:
                msg = f"{key} unavailable: {reason}"
                if msg not in warnings:
                    warnings.append(msg)
    metrics["expected_not_applicable"] = sorted(set(expected_not_applicable))
    metrics["metric_unavailable_reasons"] = unavailable_reasons
    metrics["real_warnings"] = warnings
    metrics["warnings"] = warnings
    return metrics


def write_metrics(run_dir: str | Path, metrics: Dict[str, Any]) -> None:
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    with (run_dir / "paper_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)
    reports_dir = run_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    with (reports_dir / "paper_metrics.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = list(metrics.keys())
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerow(metrics)
