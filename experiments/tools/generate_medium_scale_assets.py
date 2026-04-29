from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple
import json

from openpyxl import Workbook


ROOT = Path(__file__).resolve().parents[2]
TIMETABLE_DIR = ROOT / "experiments" / "timetables"
CONFIG_DIR = ROOT / "experiments" / "configs"
SUITE_DIR = ROOT / "experiments" / "suites"
LINE_DIR = ROOT / "experiments" / "line_configs"

HEADER = ["\u8f66\u6b21", "\u8f66\u7ad9", "\u5230\u8fbe\u65f6\u95f4", "\u53d1\u8f66\u65f6\u95f4"]
BASE_SEED = 20260428


def _hms(seconds: int) -> str:
    seconds = int(seconds) % (24 * 3600)
    return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"


def _stations(count: int) -> List[str]:
    if count < 2:
        raise ValueError("station count must be at least 2")
    middle = [f"S{i}" for i in range(1, count - 1)]
    return ["A", *middle, "B"]


def _line_stations(count: int, passby_stations: Iterable[str]) -> List[Dict[str, Any]]:
    passby = set(passby_stations)
    names = _stations(count)
    rows: List[Dict[str, Any]] = []
    for i, name in enumerate(names):
        rows.append(
            {
                "id": name,
                "name": name,
                "km": float(i * 5),
                "y_offset": 0.0,
                "passing_tracks": 2 if name in passby else 1,
                "passby_mode": "overtake" if name in passby else "none",
                "station_role": "terminal" if i in {0, len(names) - 1} else "intermediate",
            }
        )
    return rows


LINE_4 = _line_stations(4, ["S1", "S2"])
LINE_6 = _line_stations(6, ["S2", "S3"])
LINE_8 = _line_stations(8, ["S2", "S4", "S5"])
LINE_10 = _line_stations(10, ["S2", "S4", "S6", "S8"])


def _write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")


def _train_rows(
    train_no: str,
    stations: Sequence[str],
    depart_s: int,
    segment_s: int,
    dwell_s: int,
) -> List[Tuple[str, str, str, str]]:
    rows: List[Tuple[str, str, str, str]] = []
    t = int(depart_s)
    for idx, station in enumerate(stations):
        if idx == 0:
            rows.append((train_no, station, "", _hms(t)))
            continue
        t += int(segment_s)
        arr = t
        if idx == len(stations) - 1:
            rows.append((train_no, station, _hms(arr), ""))
            continue
        dep = arr + int(dwell_s)
        rows.append((train_no, station, _hms(arr), _hms(dep)))
        t = dep
    return rows


def _train_kind(i: int, pattern: Sequence[str]) -> str:
    return pattern[i % len(pattern)]


def _kind_params(kind: str) -> Tuple[int, int]:
    params = {
        "L": (420, 90),
        "R": (330, 60),
        "E": (270, 30),
    }
    return params[kind]


def _make_timetable(
    path: Path,
    station_count: int,
    train_count: int,
    start_s: int,
    headway_s: int,
    pattern: Sequence[str],
) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "timetable"
    ws.append(HEADER)
    counters = {"L": 0, "R": 0, "E": 0}
    stations = _stations(station_count)
    for i in range(train_count):
        kind = _train_kind(i, pattern)
        counters[kind] += 1
        train_no = f"{kind}{counters[kind]:03d}"
        segment_s, dwell_s = _kind_params(kind)
        for row in _train_rows(train_no, stations, start_s + i * headway_s, segment_s, dwell_s):
            ws.append(row)
    for width, col in [(12, "A"), (12, "B"), (14, "C"), (14, "D")]:
        ws.column_dimensions[col].width = width
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


def _make_timeout_boundary_timetable(path: Path) -> None:
    _make_timetable(path, 8, 12, 9 * 3600, 240, ["L", "E", "R"])


def _strategy(
    *,
    passby_mode: str,
    restricted: bool = True,
    constrained_eta: bool = True,
    timeout_grace: bool = True,
) -> Dict[str, Any]:
    return {
        "passby_mode": passby_mode,
        "restricted_approach_enabled": restricted,
        "constrained_eta_enabled": constrained_eta,
        "passby_timeout_grace_enabled": timeout_grace,
        "monte_carlo_enabled": False,
        "monte_carlo_samples": 0,
        "dispatcher_mode": "auto",
    }


def _base_config(
    experiment_id: str,
    *,
    description: str,
    timetable_file: str,
    line_stations: List[Dict[str, Any]],
    strategy: Dict[str, Any],
    disturbances: Dict[str, Any] | None = None,
    max_steps: int = 260000,
) -> Dict[str, Any]:
    return {
        "schema_version": "RECS-v1",
        "experiment_id": experiment_id,
        "description": description,
        "random_seed": BASE_SEED,
        "line": {
            "profile": "regional",
            "line_speed_limit_kmh": 120,
            "stations": line_stations,
        },
        "timetable": {
            "file": timetable_file,
            "start_time": "09:00:00",
            "override_sim_start_time": False,
        },
        "strategy": strategy,
        "disturbances": disturbances or {
            "tsr_events": [],
            "dwell_extension_events": [],
            "train_speed_restriction_events": [],
            "abnormal_dwell_events": [],
        },
        "prediction": {
            "enabled": False,
            "checkpoint_mode": "interval",
            "checkpoint_interval_s": 300,
            "delay_threshold_s": 300,
        },
        "window_eval": {
            "enabled": True,
            "arrival_early_tolerance_s": 60,
            "arrival_late_tolerance_s": 120,
            "departure_early_tolerance_s": 30,
            "departure_late_tolerance_s": 120,
            "terminal_arrival_late_tolerance_s": 180,
        },
        "simulation": {
            "time_scale": 120,
            "dt_real_s": 0.1,
            "max_steps": max_steps,
        },
        "output": {
            "output_dir": f"experiments/outputs/{experiment_id}",
            "export_logs": True,
            "export_figures": False,
            "export_metrics": True,
        },
        "tags": ["paper", "medium_scale", "headless"],
    }


def _medium_disturbance() -> Dict[str, Any]:
    return {
        "tsr_events": [
            {
                "event_id": "medium_tsr_S2_S5",
                "mode": "relative_to_sim_start",
                "start_offset_s": 1800,
                "end_offset_s": 7200,
                "section_from_station": "S2",
                "section_to_station": "S5",
                "v_limit_kmh": 70,
                "reason": "medium-scale TSR propagation scenario",
            }
        ],
        "dwell_extension_events": [
            {
                "event_id": "medium_dwell_S3_wave_1",
                "mode": "relative_to_sim_start",
                "start_offset_s": 2100,
                "end_offset_s": 2700,
                "station": "S3",
                "extra_seconds": 180,
                "reason": "medium-scale dwell extension for disturbance propagation",
            }
        ],
        "train_speed_restriction_events": [],
        "abnormal_dwell_events": [],
    }


def _passby_disturbance() -> Dict[str, Any]:
    return {
        "tsr_events": [],
        "dwell_extension_events": [
            {
                "event_id": "medium_passby_dwell_S2_wave_1",
                "mode": "relative_to_sim_start",
                "start_offset_s": 840,
                "end_offset_s": 1140,
                "station": "S2",
                "extra_seconds": 300,
                "reason": "hold early slow train at S2 for express catch-up",
            },
            {
                "event_id": "medium_passby_dwell_S4_wave_2",
                "mode": "relative_to_sim_start",
                "start_offset_s": 2460,
                "end_offset_s": 2940,
                "station": "S4",
                "extra_seconds": 240,
                "reason": "create second medium-scale passby candidate around S4",
            },
            {
                "event_id": "medium_passby_dwell_S5_wave_3",
                "mode": "relative_to_sim_start",
                "start_offset_s": 4140,
                "end_offset_s": 4680,
                "station": "S5",
                "extra_seconds": 240,
                "reason": "create third medium-scale passby candidate around S5",
            },
        ],
        "train_speed_restriction_events": [],
        "abnormal_dwell_events": [],
    }


def _timeout_boundary_disturbance() -> Dict[str, Any]:
    return {
        "tsr_events": [],
        "dwell_extension_events": [
            {
                "event_id": "timeout_boundary_rear_E901_S2",
                "mode": "relative_to_sim_start",
                "start_offset_s": 1050,
                "end_offset_s": 1110,
                "station": "S2",
                "train_no": "E901",
                "extra_seconds": 130,
                "reason": "hold rear train at passby station after the passby plan is selected",
            },
            {
                "event_id": "timeout_boundary_rear_E902_S2",
                "mode": "relative_to_sim_start",
                "start_offset_s": 1830,
                "end_offset_s": 1890,
                "station": "S2",
                "train_no": "E902",
                "extra_seconds": 130,
                "reason": "second boundary candidate for timeout grace validation",
            },
        ],
        "train_speed_restriction_events": [],
        "abnormal_dwell_events": [],
    }


def build_assets() -> Dict[str, Any]:
    TIMETABLE_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    SUITE_DIR.mkdir(parents=True, exist_ok=True)
    LINE_DIR.mkdir(parents=True, exist_ok=True)

    for name, stations in [
        ("paper_line_6station.json", LINE_6),
        ("paper_line_8station.json", LINE_8),
        ("paper_line_10station.json", LINE_10),
    ]:
        _write_json(
            LINE_DIR / name,
            {
                "schema_version": "RECS-line-v1",
                "line_speed_limit_kmh": 120,
                "stations": stations,
            },
        )

    timetables = [
        ("paper_tt_8station_base.xlsx", 8, 24, 9 * 3600, 240, ["R"]),
        ("paper_tt_8station_mixed.xlsx", 8, 30, 9 * 3600, 240, ["L", "E", "R", "L", "R", "E"]),
        ("paper_tt_8station_disturbance.xlsx", 8, 30, 9 * 3600, 240, ["R", "L", "R", "E", "L", "R"]),
        ("paper_tt_8station_passby.xlsx", 8, 30, 9 * 3600, 240, ["L", "E", "R", "L", "E", "R"]),
        ("paper_tt_8station_dense.xlsx", 8, 36, 9 * 3600, 180, ["L", "R", "E", "R"]),
        ("paper_tt_scale_4st_12tr.xlsx", 4, 12, 9 * 3600, 240, ["R"]),
        ("paper_tt_scale_6st_24tr.xlsx", 6, 24, 9 * 3600, 240, ["R", "L", "R", "E"]),
        ("paper_tt_scale_8st_36tr.xlsx", 8, 36, 9 * 3600, 180, ["R", "L", "R", "E"]),
        ("paper_tt_scale_10st_48tr.xlsx", 10, 48, 9 * 3600, 180, ["R", "L", "R", "E"]),
    ]
    for filename, station_count, train_count, start_s, headway_s, pattern in timetables:
        _make_timetable(TIMETABLE_DIR / filename, station_count, train_count, start_s, headway_s, pattern)
    _make_timeout_boundary_timetable(TIMETABLE_DIR / "paper_tt_timeout_grace_boundary.xlsx")

    configs = [
        _base_config(
            "E9_medium_baseline_8st",
            description="Medium-scale 8-station baseline without disturbances.",
            timetable_file="experiments/timetables/paper_tt_8station_base.xlsx",
            line_stations=LINE_8,
            strategy=_strategy(passby_mode="disabled"),
        ),
        _base_config(
            "E10_medium_disturbance_8st",
            description="Medium-scale 8-station TSR and dwell disturbance propagation run.",
            timetable_file="experiments/timetables/paper_tt_8station_disturbance.xlsx",
            line_stations=LINE_8,
            strategy=_strategy(passby_mode="disabled"),
            disturbances=_medium_disturbance(),
        ),
        _base_config(
            "E11_medium_full_model_8st",
            description="Medium-scale 8-station full passby model run.",
            timetable_file="experiments/timetables/paper_tt_8station_passby.xlsx",
            line_stations=LINE_8,
            strategy=_strategy(passby_mode="dynamic"),
            disturbances=_passby_disturbance(),
        ),
        _base_config(
            "E11_medium_passby_8st",
            description="Medium-scale 8-station dynamic passby run.",
            timetable_file="experiments/timetables/paper_tt_8station_passby.xlsx",
            line_stations=LINE_8,
            strategy=_strategy(passby_mode="dynamic"),
            disturbances=_passby_disturbance(),
        ),
        _base_config(
            "E11_medium_no_passby_8st",
            description="Medium-scale 8-station ablation with passby disabled.",
            timetable_file="experiments/timetables/paper_tt_8station_passby.xlsx",
            line_stations=LINE_8,
            strategy=_strategy(passby_mode="disabled"),
            disturbances=_passby_disturbance(),
        ),
        _base_config(
            "E11_medium_no_constrained_eta_8st",
            description="Medium-scale 8-station ablation without constrained ETA.",
            timetable_file="experiments/timetables/paper_tt_8station_passby.xlsx",
            line_stations=LINE_8,
            strategy=_strategy(passby_mode="dynamic", constrained_eta=False),
            disturbances=_passby_disturbance(),
        ),
        _base_config(
            "E11_medium_no_restricted_approach_8st",
            description="Medium-scale 8-station ablation without restricted approach.",
            timetable_file="experiments/timetables/paper_tt_8station_passby.xlsx",
            line_stations=LINE_8,
            strategy=_strategy(passby_mode="dynamic", restricted=False),
            disturbances=_passby_disturbance(),
        ),
        _base_config(
            "E7_timeout_grace_boundary_on",
            description="Dedicated timeout-grace boundary scenario with grace enabled.",
            timetable_file="experiments/timetables/paper_tt_timeout_grace_boundary.xlsx",
            line_stations=LINE_8,
            strategy={
                **_strategy(passby_mode="dynamic", timeout_grace=True),
                "passby_decision_max_extra_hold_s": 90,
                "passby_release_timeout_s": 2,
                "passby_timeout_grace_s": 180,
                "passby_timeout_grace_km": 1.0,
            },
            disturbances=_passby_disturbance(),
        ),
        _base_config(
            "E7_timeout_grace_boundary_off",
            description="Dedicated timeout-grace boundary scenario with grace disabled.",
            timetable_file="experiments/timetables/paper_tt_timeout_grace_boundary.xlsx",
            line_stations=LINE_8,
            strategy={
                **_strategy(passby_mode="dynamic", timeout_grace=False),
                "passby_decision_max_extra_hold_s": 90,
                "passby_release_timeout_s": 2,
                "passby_timeout_grace_s": 0,
                "passby_timeout_grace_km": 0.0,
            },
            disturbances=_passby_disturbance(),
        ),
        _base_config(
            "E12_scale_4st_12tr",
            description="Scale sensitivity baseline: 4 stations and 12 trains.",
            timetable_file="experiments/timetables/paper_tt_scale_4st_12tr.xlsx",
            line_stations=LINE_4,
            strategy=_strategy(passby_mode="disabled"),
        ),
        _base_config(
            "E12_scale_6st_24tr",
            description="Scale sensitivity baseline: 6 stations and 24 trains.",
            timetable_file="experiments/timetables/paper_tt_scale_6st_24tr.xlsx",
            line_stations=LINE_6,
            strategy=_strategy(passby_mode="disabled"),
        ),
        _base_config(
            "E12_scale_8st_36tr",
            description="Scale sensitivity baseline: 8 stations and 36 trains.",
            timetable_file="experiments/timetables/paper_tt_scale_8st_36tr.xlsx",
            line_stations=LINE_8,
            strategy=_strategy(passby_mode="disabled"),
        ),
        _base_config(
            "E12_scale_10st_48tr",
            description="Scale sensitivity baseline: 10 stations and 48 trains.",
            timetable_file="experiments/timetables/paper_tt_scale_10st_48tr.xlsx",
            line_stations=LINE_10,
            strategy=_strategy(passby_mode="disabled"),
            max_steps=360000,
        ),
    ]
    for cfg in configs:
        _write_json(CONFIG_DIR / f"{cfg['experiment_id']}.json", cfg)

    suite = {
        "suite_id": "paper_medium_scale_suite",
        "description": "Medium-scale and scale sensitivity headless experiment suite.",
        "stop_on_failure": False,
        "output_dir": "experiments/outputs/paper_medium_scale_suite",
        "experiments": [
            {"config": "../configs/E9_medium_baseline_8st.json"},
            {"config": "../configs/E10_medium_disturbance_8st.json"},
            {"config": "../configs/E11_medium_full_model_8st.json"},
            {"config": "../configs/E11_medium_passby_8st.json"},
            {"config": "../configs/E11_medium_no_passby_8st.json"},
            {"config": "../configs/E11_medium_no_constrained_eta_8st.json"},
            {"config": "../configs/E11_medium_no_restricted_approach_8st.json"},
            {"config": "../configs/E12_scale_4st_12tr.json"},
            {"config": "../configs/E12_scale_6st_24tr.json"},
            {"config": "../configs/E12_scale_8st_36tr.json"},
            {"config": "../configs/E12_scale_10st_48tr.json"},
        ],
    }
    _write_json(SUITE_DIR / "paper_medium_scale_suite.json", suite)

    timeout_suite = {
        "suite_id": "paper_timeout_grace_boundary_suite",
        "description": "Dedicated timeout grace boundary on/off validation suite.",
        "stop_on_failure": False,
        "output_dir": "experiments/outputs/paper_timeout_grace_boundary_suite",
        "experiments": [
            {"config": "../configs/E7_timeout_grace_boundary_on.json"},
            {"config": "../configs/E7_timeout_grace_boundary_off.json"},
        ],
    }
    _write_json(SUITE_DIR / "paper_timeout_grace_boundary_suite.json", timeout_suite)

    return {
        "line_configs": [str(LINE_DIR / name) for name in ("paper_line_6station.json", "paper_line_8station.json", "paper_line_10station.json")],
        "timetables": [str(TIMETABLE_DIR / item[0]) for item in timetables] + [str(TIMETABLE_DIR / "paper_tt_timeout_grace_boundary.xlsx")],
        "configs": [str(CONFIG_DIR / f"{cfg['experiment_id']}.json") for cfg in configs],
        "suites": [str(SUITE_DIR / "paper_medium_scale_suite.json"), str(SUITE_DIR / "paper_timeout_grace_boundary_suite.json")],
    }


def main() -> int:
    result = build_assets()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
