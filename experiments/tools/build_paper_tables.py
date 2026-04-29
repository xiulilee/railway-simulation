from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, List
import argparse
import csv
import json


ROOT = Path(__file__).resolve().parents[2]
OUTPUTS_DIR = ROOT / "experiments" / "outputs"
TABLE_DIR = OUTPUTS_DIR / "paper_tables"


def _read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return dict(data or {})


def _csv_value(value: Any) -> Any:
    if value is None:
        return "N/A"
    if isinstance(value, list) and not value:
        return ""
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def _metrics_row(experiment_id: str, fields: Iterable[str]) -> Dict[str, Any]:
    path = OUTPUTS_DIR / experiment_id / "paper_metrics.json"
    metrics = _read_json(path)
    row = {"experiment_id": experiment_id, "metrics_found": bool(metrics)}
    for field in fields:
        if field == "warnings":
            row[field] = metrics.get("real_warnings", metrics.get("warnings", ""))
        else:
            row[field] = metrics.get(field, "")
    if not metrics:
        row["warnings"] = f"缺少 {path}"
    if not metrics:
        row["warnings"] = f"missing {path.name}"
    return row


def _config_for_experiment(experiment_id: str) -> Dict[str, Any]:
    config_path = ROOT / "experiments" / "configs" / f"{experiment_id}.json"
    if config_path.exists():
        return _read_json(config_path)
    snapshot_path = OUTPUTS_DIR / experiment_id / "config_snapshot.json"
    return _read_json(snapshot_path)


def _run_info_for_experiment(experiment_id: str) -> Dict[str, Any]:
    summary = _read_json(OUTPUTS_DIR / experiment_id / "experiment_summary.json")
    return dict(summary.get("run_info", {}) or {})


def _metrics_with_metadata_row(experiment_id: str, fields: Iterable[str]) -> Dict[str, Any]:
    row = _metrics_row(experiment_id, fields)
    metrics = _read_json(OUTPUTS_DIR / experiment_id / "paper_metrics.json")
    cfg = _config_for_experiment(experiment_id)
    run_info = _run_info_for_experiment(experiment_id)
    line = dict(cfg.get("line", {}) or {})
    stations = list(line.get("stations", []) or [])
    station_count = len(stations) if stations else ""
    row.update({
        "station_count": station_count,
        "section_count": (station_count - 1) if isinstance(station_count, int) and station_count > 0 else "",
        "train_count": metrics.get("total_trains", ""),
        "simulation_runtime_s": run_info.get("simulation_runtime_s", ""),
        "export_runtime_s": run_info.get("export_runtime_s", ""),
    })
    return row


def _write_csv(path: Path, rows: List[Dict[str, Any]], fields: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _csv_value(row.get(key, "")) for key in fields})


def _write_markdown(path: Path, rows: List[Dict[str, Any]], fields: List[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["| " + " | ".join(fields) + " |", "| " + " | ".join(["---"] * len(fields)) + " |"]
    for row in rows:
        vals = [str(_csv_value(row.get(key, ""))).replace("|", "\\|") for key in fields]
        lines.append("| " + " | ".join(vals) + " |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


BASE_FIELDS = [
    "completed_trains",
    "total_arrival_delay_s",
    "average_arrival_delay_s",
    "max_arrival_delay_s",
    "total_departure_delay_s",
    "average_departure_delay_s",
    "max_departure_delay_s",
    "delayed_train_count",
    "on_time_rate",
    "actual_window_hit_rate",
    "terminal_actual_window_hit_rate",
    "station_event_window_hit_rate",
    "low_speed_row_count",
    "hard_stop_row_count",
    "average_speed_kmh",
    "warnings",
]

PASSBY_FIELDS = [
    "completed_trains",
    "total_arrival_delay_s",
    "average_arrival_delay_s",
    "max_arrival_delay_s",
    "total_departure_delay_s",
    "average_departure_delay_s",
    "max_departure_delay_s",
    "executed_passby_count",
    "passby_decision_count",
    "passby_decision_group_count",
    "passby_timeout_cancel_count",
    "passby_grace_hold_count",
    "passby_release_protected_count",
    "average_passby_benefit_s",
    "average_front_train_extra_wait_s",
    "restricted_approach_trigger_count",
    "low_speed_row_count",
    "hard_stop_row_count",
    "average_speed_kmh",
    "warnings",
]

RESTRICTED_FIELDS = [
    "completed_trains",
    "total_arrival_delay_s",
    "average_arrival_delay_s",
    "max_arrival_delay_s",
    "restricted_approach_trigger_count",
    "restricted_approach_train_count",
    "low_speed_row_count",
    "hard_stop_row_count",
    "average_speed_kmh",
    "warnings",
]

PREDICTION_FIELDS = [
    "completed_trains",
    "prediction_count",
    "eta_mae_s",
    "eta_rmse_s",
    "p50_mae_s",
    "p90_mae_s",
    "p90_coverage",
    "eta_window_hit_rate",
    "p50_window_hit_rate",
    "p90_window_hit_rate",
    "prediction_method",
    "uncertainty_model",
    "whether_full_rollout",
    "mc_sample_count",
    "risk_hit_rate",
    "warnings",
]

MC_SENSITIVITY_FIELDS = [
    "prediction_count",
    "p50_mae_s",
    "p90_mae_s",
    "p90_coverage",
    "p50_window_hit_rate",
    "p90_window_hit_rate",
    "prediction_method",
    "uncertainty_model",
    "whether_full_rollout",
    "mc_sample_count",
    "risk_hit_rate",
    "eta_mae_s",
    "eta_rmse_s",
    "warnings",
]

MEDIUM_SCALE_FIELDS = [
    "station_count",
    "section_count",
    "train_count",
    "completed_trains",
    "total_arrival_delay_s",
    "average_arrival_delay_s",
    "max_arrival_delay_s",
    "total_departure_delay_s",
    "executed_passby_count",
    "passby_decision_count",
    "restricted_approach_trigger_count",
    "eta_mae_s",
    "p50_mae_s",
    "p90_coverage",
    "actual_window_hit_rate",
    "terminal_actual_window_hit_rate",
    "station_event_window_hit_rate",
    "eta_window_hit_rate",
    "p50_window_hit_rate",
    "p90_window_hit_rate",
    "simulation_runtime_s",
    "export_runtime_s",
    "warnings",
]

SCALE_SENSITIVITY_FIELDS = [
    "station_count",
    "train_count",
    "completed_trains",
    "simulation_runtime_s",
    "export_runtime_s",
    "total_arrival_delay_s",
    "average_arrival_delay_s",
    "actual_window_hit_rate",
    "terminal_actual_window_hit_rate",
    "warnings",
]

TIMEOUT_GRACE_FIELDS = [
    "completed_trains",
    "total_arrival_delay_s",
    "average_arrival_delay_s",
    "executed_passby_count",
    "passby_decision_count",
    "passby_timeout_cancel_count",
    "passby_grace_hold_count",
    "passby_release_protected_count",
    "passby_cancel_near_station_count",
    "average_yield_extra_wait_s",
    "max_yield_extra_wait_s",
    "warnings",
]


TABLE_SPECS = [
    (
        "table_baseline_disturbance.csv",
        ["E0_paper_baseline", "E1_paper_tsr_medium", "E2_paper_dwell_medium"],
        BASE_FIELDS,
    ),
    (
        "table_passby_ablation.csv",
        [
            "E4_paper_full_dynamic_passby",
            "E4_paper_no_passby",
            "E4_paper_no_restricted_approach",
            "E4_paper_no_timeout_grace",
        ],
        PASSBY_FIELDS,
    ),
    (
        "table_restricted_approach.csv",
        ["E5_paper_restricted_approach_on", "E5_paper_restricted_approach_off"],
        RESTRICTED_FIELDS,
    ),
    (
        "table_prediction_eval.csv",
        ["E7_paper_prediction_eval_smoke", "E7_paper_mc_prediction_eval"],
        PREDICTION_FIELDS,
    ),
    (
        "table_mc_sensitivity.csv",
        [
            "E8_paper_mc_samples_20",
            "E8_paper_mc_samples_50",
            "E8_paper_mc_samples_100",
            "E8_paper_mc_samples_200",
        ],
        MC_SENSITIVITY_FIELDS,
    ),
    (
        "table_medium_scale_results.csv",
        [
            "E9_medium_baseline_8st",
            "E10_medium_disturbance_8st",
            "E11_medium_passby_8st",
            "E11_medium_no_passby_8st",
            "E11_medium_no_constrained_eta_8st",
            "E12_scale_4st_12tr",
            "E12_scale_6st_24tr",
            "E12_scale_8st_36tr",
            "E12_scale_10st_48tr",
        ],
        MEDIUM_SCALE_FIELDS,
    ),
    (
        "table_scale_sensitivity.csv",
        [
            "E12_scale_4st_12tr",
            "E12_scale_6st_24tr",
            "E12_scale_8st_36tr",
            "E12_scale_10st_48tr",
        ],
        SCALE_SENSITIVITY_FIELDS,
    ),
    (
        "table_timeout_grace_boundary.csv",
        [
            "E7_timeout_grace_boundary_on",
            "E7_timeout_grace_boundary_off",
        ],
        TIMEOUT_GRACE_FIELDS,
    ),
]


def build_tables(outputs_dir: str | Path | None = None) -> Dict[str, Any]:
    global OUTPUTS_DIR, TABLE_DIR
    if outputs_dir is not None:
        OUTPUTS_DIR = Path(outputs_dir).resolve()
        TABLE_DIR = OUTPUTS_DIR / "paper_tables"
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    outputs: List[str] = []
    missing: List[str] = []
    for filename, experiment_ids, fields in TABLE_SPECS:
        if filename in {"table_medium_scale_results.csv", "table_scale_sensitivity.csv"}:
            rows = [_metrics_with_metadata_row(exp_id, fields) for exp_id in experiment_ids]
        else:
            rows = [_metrics_row(exp_id, fields) for exp_id in experiment_ids]
        for row in rows:
            if not row.get("metrics_found"):
                missing.append(str(row.get("experiment_id")))
        csv_fields = ["experiment_id", "metrics_found", *fields]
        path = TABLE_DIR / filename
        _write_csv(path, rows, csv_fields)
        _write_markdown(path.with_suffix(".md"), rows, csv_fields)
        outputs.append(str(path))
    summary = {
        "output_dir": str(TABLE_DIR),
        "tables": outputs,
        "missing_metrics": missing,
    }
    with (TABLE_DIR / "paper_tables_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Build paper-ready RECS-v1 result tables")
    parser.add_argument("--outputs", default=str(OUTPUTS_DIR), help="Experiment outputs directory")
    args = parser.parse_args()
    summary = build_tables(args.outputs)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if not summary.get("missing_metrics") else 1


if __name__ == "__main__":
    raise SystemExit(main())
