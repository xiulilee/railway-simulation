from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
import argparse
import csv
import json
import platform
import sys


DEFAULT_OUTPUTS = Path(__file__).resolve().parents[2] / "experiments" / "outputs"


def _read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as f:
            return dict(json.load(f) or {})
    except Exception as exc:
        return {"_read_error": str(exc)}


def _add(rows: List[Dict[str, Any]], status: str, check: str, detail: str, experiment_id: str = "") -> None:
    rows.append({
        "status": status,
        "check": check,
        "experiment_id": experiment_id,
        "detail": detail,
    })


def _metric(outputs: Path, experiment_id: str) -> Dict[str, Any]:
    return _read_json(outputs / experiment_id / "paper_metrics.json")


def _suite_failures(outputs: Path, suite_id: str) -> List[Any]:
    data = _read_json(outputs / suite_id / "failed_runs.json")
    return list(data.get("failures", []) or [])


def validate(outputs: Path) -> Dict[str, Any]:
    outputs = Path(outputs).resolve()
    rows: List[Dict[str, Any]] = []

    required_suites = [
        "paper_mechanism_validation_suite",
        "paper_medium_scale_suite",
        "paper_passby_ablation_suite",
        "paper_timeout_grace_boundary_suite",
        "paper_prediction_suite",
    ]
    for suite_id in required_suites:
        failures_path = outputs / suite_id / "failed_runs.json"
        if not failures_path.exists():
            _add(rows, "FAIL", "suite_output_exists", f"missing {failures_path}", suite_id)
            continue
        failures = _suite_failures(outputs, suite_id)
        if failures:
            _add(rows, "FAIL", "suite_failures_empty", f"failures={len(failures)}", suite_id)
        else:
            _add(rows, "PASS", "suite_failures_empty", "failures=[]", suite_id)

    for exp_id in ["E0_paper_baseline", "E7_paper_mc_prediction_eval", "E11_medium_passby_8st"]:
        metrics = _metric(outputs, exp_id)
        if not metrics:
            _add(rows, "FAIL", "paper_metrics_exists", "missing paper_metrics.json", exp_id)
            continue
        for key in ["actual_window_hit_rate", "terminal_actual_window_hit_rate", "station_event_window_hit_rate"]:
            status = "PASS" if metrics.get(key) is not None else "FAIL"
            _add(rows, status, f"metric_not_null:{key}", f"{key}={metrics.get(key)}", exp_id)

    pred = _metric(outputs, "E7_paper_mc_prediction_eval")
    for key in ["eta_window_hit_rate", "p50_window_hit_rate", "p90_window_hit_rate", "p50_mae_s", "p90_coverage"]:
        status = "PASS" if pred.get(key) is not None else "FAIL"
        _add(rows, status, f"prediction_metric_not_null:{key}", f"{key}={pred.get(key)}", "E7_paper_mc_prediction_eval")
    pred_summary = _read_json(outputs / "E7_paper_mc_prediction_eval" / "prediction_eval_summary.json")
    for key in ["prediction_method", "mc_sample_count", "uncertainty_model", "random_seed", "whether_full_rollout"]:
        status = "PASS" if key in pred_summary and pred_summary.get(key) not in (None, "") else "FAIL"
        _add(rows, status, f"prediction_summary_field:{key}", f"{key}={pred_summary.get(key)}", "E7_paper_mc_prediction_eval")

    no_passby = _metric(outputs, "E11_medium_no_passby_8st")
    no_ceta = _metric(outputs, "E11_medium_no_constrained_eta_8st")
    if no_ceta.get("passby_decision_count") in (None, 0):
        _add(rows, "FAIL", "no_constrained_eta_decides", f"passby_decision_count={no_ceta.get('passby_decision_count')}", "E11_medium_no_constrained_eta_8st")
    else:
        _add(rows, "PASS", "no_constrained_eta_decides", f"passby_decision_count={no_ceta.get('passby_decision_count')}", "E11_medium_no_constrained_eta_8st")
    equivalence_keys = ["total_arrival_delay_s", "executed_passby_count", "passby_decision_count"]
    equal = all(no_passby.get(k) == no_ceta.get(k) for k in equivalence_keys)
    _add(
        rows,
        "FAIL" if equal else "PASS",
        "no_constrained_eta_not_no_passby",
        "core outputs are identical to no_passby" if equal else "core outputs differ from no_passby",
        "E11_medium_no_constrained_eta_8st",
    )

    grace_on = _metric(outputs, "E7_timeout_grace_boundary_on")
    grace_off = _metric(outputs, "E7_timeout_grace_boundary_off")
    diff_keys = ["passby_timeout_cancel_count", "passby_grace_hold_count", "passby_release_protected_count", "executed_passby_count"]
    has_diff = any(grace_on.get(k) != grace_off.get(k) for k in diff_keys)
    if has_diff:
        detail = {k: [grace_on.get(k), grace_off.get(k)] for k in diff_keys}
        _add(rows, "PASS", "timeout_grace_boundary_diff", json.dumps(detail, ensure_ascii=False), "E7_timeout_grace_boundary")
    else:
        _add(rows, "FAIL", "timeout_grace_boundary_diff", "on/off outputs do not differ on timeout/grace/protected/executed metrics", "E7_timeout_grace_boundary")

    table_dir = outputs / "paper_tables"
    for filename in ["table_medium_scale_results.csv", "table_scale_sensitivity.csv", "table_timeout_grace_boundary.csv"]:
        path = table_dir / filename
        _add(rows, "PASS" if path.exists() else "FAIL", "paper_table_exists", str(path), filename)

    figure_dir = outputs / "paper_figures"
    _add(rows, "PASS" if figure_dir.exists() else "WARN", "paper_figures_dir_exists", str(figure_dir))

    fail_count = sum(1 for row in rows if row["status"] == "FAIL")
    warn_count = sum(1 for row in rows if row["status"] == "WARN")
    overall = "FAIL" if fail_count else ("WARN" if warn_count else "PASS")

    report = {
        "overall_status": overall,
        "fail_count": fail_count,
        "warn_count": warn_count,
        "check_count": len(rows),
        "python": sys.version,
        "platform": platform.platform(),
        "outputs": str(outputs),
        "checks": rows,
    }
    report_dir = outputs / "paper_tables"
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "validate_recs_v1_1_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    with (report_dir / "validate_recs_v1_1_report.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["status", "check", "experiment_id", "detail"])
        writer.writeheader()
        writer.writerows(rows)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate RECS-v1.1 paper experiment outputs")
    parser.add_argument("--outputs", default=str(DEFAULT_OUTPUTS), help="Experiment outputs directory")
    args = parser.parse_args()
    report = validate(Path(args.outputs))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report.get("overall_status") == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
