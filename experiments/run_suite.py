from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional
import argparse
import csv
import json
import sys
import traceback

from .config_schema import write_json
from .run_experiment import run_experiment, _resolve_path


def _load_suite(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("suite file must be a JSON object")
    return data


def _flatten_metrics(metrics_path: Path) -> Dict[str, Any]:
    if not metrics_path.exists():
        return {}
    with metrics_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return dict(data or {})


PAPER_PASSBY_ABLATION_FIELDS = [
    "experiment_id",
    "completed_trains",
    "total_arrival_delay_s",
    "average_arrival_delay_s",
    "max_arrival_delay_s",
    "total_departure_delay_s",
    "average_departure_delay_s",
    "max_departure_delay_s",
    "executed_passby_count",
    "passby_decision_group_count",
    "average_passby_benefit_s",
    "average_front_train_extra_wait_s",
    "low_speed_row_count",
    "hard_stop_row_count",
    "average_speed_kmh",
    "restricted_approach_trigger_count",
    "warnings",
]


def _csv_value(value: Any) -> Any:
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def _write_paper_passby_ablation_summary(output_dir: Path, suite_id: str, rows: List[Dict[str, Any]]) -> None:
    if suite_id != "paper_passby_ablation_suite":
        return
    summary_rows = [
        {field: row.get(field) for field in PAPER_PASSBY_ABLATION_FIELDS}
        for row in rows
    ]
    write_json(output_dir / "paper_passby_ablation_summary.json", {
        "suite_id": suite_id,
        "rows": summary_rows,
    })
    with (output_dir / "paper_passby_ablation_summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=PAPER_PASSBY_ABLATION_FIELDS)
        writer.writeheader()
        for row in summary_rows:
            writer.writerow({key: _csv_value(value) for key, value in row.items()})


def run_suite(suite_path: str) -> Dict[str, Any]:
    sp = Path(suite_path).resolve()
    suite = _load_suite(sp)
    stop_on_failure = bool(suite.get("stop_on_failure", False))
    configs = list(suite.get("experiments", []) or [])
    if not configs:
        raise ValueError("suite.experiments is empty")
    suite_id = str(suite.get("suite_id") or sp.stem)
    output_dir = _resolve_path(str(suite.get("output_dir") or f"experiments/outputs/{suite_id}"), Path.cwd())
    output_dir.mkdir(parents=True, exist_ok=True)

    rows: List[Dict[str, Any]] = []
    failures: List[Dict[str, Any]] = []
    for item in configs:
        cfg_path = str(item.get("config") if isinstance(item, dict) else item)
        cp = _resolve_path(cfg_path, sp.parent)
        try:
            result = run_experiment(str(cp))
            exp_id = str(result.get("experiment_id") or cp.stem)
            exp_out = result.get("export_paths", {}).get("paper_metrics_json")
            metrics = _flatten_metrics(Path(exp_out)) if exp_out else {}
            rows.append({"experiment_id": exp_id, "status": result.get("status"), **metrics})
        except Exception as exc:
            tb = traceback.format_exc()
            failures.append({"config": str(cp), "error": str(exc), "traceback": tb})
            rows.append({"experiment_id": cp.stem, "status": "failed", "error": str(exc)})
            if stop_on_failure:
                break

    write_json(output_dir / "suite_summary.json", {"suite_id": suite_id, "rows": rows, "failures": failures})
    write_json(output_dir / "failed_runs.json", {"failures": failures})
    if rows:
        fields: List[str] = []
        for row in rows:
            for key in row.keys():
                if key not in fields:
                    fields.append(key)
        with (output_dir / "suite_summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
    _write_paper_passby_ablation_summary(output_dir, suite_id, rows)
    return {"suite_id": suite_id, "rows": rows, "failures": failures, "output_dir": str(output_dir)}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run a RECS-v1 experiment suite")
    parser.add_argument("--suite", required=True, help="Path to suite JSON")
    args = parser.parse_args(argv)
    try:
        result = run_suite(args.suite)
        print(json.dumps({"suite_id": result["suite_id"], "failures": len(result["failures"]), "output_dir": result["output_dir"]}, ensure_ascii=False, indent=2))
        return 0 if not result["failures"] else 1
    except Exception as exc:
        print(f"实验套件运行失败: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
