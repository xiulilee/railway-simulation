from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple
import argparse
import csv
import html
import json
import math
import os


ROOT = Path(__file__).resolve().parents[2]
OUTPUTS_DIR = ROOT / "experiments" / "outputs"
TABLE_DIR = OUTPUTS_DIR / "paper_tables"
FIGURE_DIR = OUTPUTS_DIR / "paper_figures"
PACKAGE_INDEX = OUTPUTS_DIR / "paper_result_package_index.json"


def _read_csv(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return [dict(row) for row in csv.DictReader(f)]


def _read_json(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8") as f:
        return dict(json.load(f) or {})


def _to_float(value: Any) -> Optional[float]:
    try:
        if value is None or str(value).strip() == "":
            return None
        return float(value)
    except Exception:
        return None


def _short_id(experiment_id: str) -> str:
    mapping = {
        "E0_paper_baseline": "E0",
        "E1_paper_tsr_medium": "E1 TSR",
        "E2_paper_dwell_medium": "E2 Dwell",
        "E4_paper_full_dynamic_passby": "Full",
        "E4_paper_no_passby": "No passby",
        "E4_paper_no_restricted_approach": "No RA",
        "E4_paper_no_constrained_eta": "No cETA",
        "E4_paper_no_timeout_grace": "No grace",
        "E5_paper_restricted_approach_on": "RA on",
        "E5_paper_restricted_approach_off": "RA off",
        "E7_paper_prediction_eval_smoke": "Det ETA",
        "E7_paper_mc_prediction_eval": "MC ETA",
        "E8_paper_mc_samples_20": "20",
        "E8_paper_mc_samples_50": "50",
        "E8_paper_mc_samples_100": "100",
        "E8_paper_mc_samples_200": "200",
    }
    return mapping.get(str(experiment_id), str(experiment_id).replace("_paper_", "\n"))


def _numeric(rows: List[Dict[str, Any]], field: str) -> List[float]:
    out: List[float] = []
    for row in rows:
        value = _to_float(row.get(field))
        out.append(float("nan") if value is None else value)
    return out


def _clean_values(values: List[float]) -> List[float]:
    return [float(v) for v in values if not (isinstance(v, float) and math.isnan(v))]


def _axis_max(values: Iterable[float], forced: Optional[Tuple[float, float]] = None) -> float:
    if forced is not None:
        return max(abs(float(forced[0])), abs(float(forced[1])), 1.0)
    clean = _clean_values(list(values))
    if not clean:
        return 1.0
    top = max(clean)
    if top <= 1.0:
        return 1.0
    return top * 1.18


def _scale_y(value: float, y_max: float, top: int, bottom: int) -> int:
    if isinstance(value, float) and math.isnan(value):
        return bottom
    return int(bottom - (max(0.0, float(value)) / max(1e-9, y_max)) * (bottom - top))


def _format_tick(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.2f}"


def _font(size: int):
    from PIL import ImageFont

    for name in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _save_chart_png(
    path: Path,
    title: str,
    labels: List[str],
    bar_series: List[Dict[str, Any]],
    line_series: List[Dict[str, Any]],
    left_label: str,
    right_label: str = "",
    right_range: Optional[Tuple[float, float]] = None,
    width: int = 1160,
    height: int = 680,
) -> None:
    from PIL import Image, ImageDraw

    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    title_font = _font(28)
    label_font = _font(18)
    small_font = _font(15)
    left, right, top, bottom = 92, 94, 96, 540
    plot_w = width - left - right
    plot_h = bottom - top
    left_values: List[float] = []
    right_values: List[float] = []
    for s in bar_series + line_series:
        vals = _clean_values(list(s.get("values", [])))
        if s.get("axis", "left") == "right":
            right_values.extend(vals)
        else:
            left_values.extend(vals)
    left_max = _axis_max(left_values)
    right_max = _axis_max(right_values, forced=right_range)
    draw.text((left, 30), title, fill="#222222", font=title_font)
    draw.line((left, bottom, width - right, bottom), fill="#555555", width=2)
    draw.line((left, top, left, bottom), fill="#555555", width=2)
    if right_label:
        draw.line((width - right, top, width - right, bottom), fill="#777777", width=1)
    for i in range(5):
        y = int(bottom - i * plot_h / 4)
        draw.line((left, y, width - right, y), fill="#e4e4e4", width=1)
        value = left_max * i / 4
        draw.text((18, y - 9), _format_tick(value), fill="#555555", font=small_font)
        if right_label:
            rv = right_max * i / 4
            draw.text((width - right + 10, y - 9), _format_tick(rv), fill="#555555", font=small_font)
    draw.text((left, height - 36), left_label, fill="#333333", font=label_font)
    if right_label:
        draw.text((width - right - 120, height - 36), right_label, fill="#333333", font=label_font)
    n = max(1, len(labels))
    step = plot_w / n
    bar_count = max(1, len(bar_series))
    group_bar_w = min(58, step * 0.62 / bar_count)
    for idx, label in enumerate(labels):
        cx = left + step * (idx + 0.5)
        draw.text((cx - 44, bottom + 14), label, fill="#333333", font=small_font)
        for si, series in enumerate(bar_series):
            values = series.get("values", [])
            if idx >= len(values):
                continue
            value = values[idx]
            if isinstance(value, float) and math.isnan(value):
                draw.text((cx - 14, bottom - 22), "N/A", fill="#777777", font=small_font)
                continue
            x0 = cx - (bar_count * group_bar_w) / 2 + si * group_bar_w + 3
            x1 = x0 + group_bar_w - 6
            y0 = _scale_y(float(value), left_max, top, bottom)
            draw.rectangle((x0, y0, x1, bottom), fill=series.get("color", "#4C78A8"))
    for series in line_series:
        values = series.get("values", [])
        axis_max = right_max if series.get("axis") == "right" else left_max
        pts: List[Tuple[int, int]] = []
        for idx, value in enumerate(values):
            if isinstance(value, float) and math.isnan(value):
                continue
            x = int(left + step * (idx + 0.5))
            y = _scale_y(float(value), axis_max, top, bottom)
            pts.append((x, y))
        if len(pts) >= 2:
            draw.line(pts, fill=series.get("color", "#54A24B"), width=4)
        for x, y in pts:
            color = series.get("color", "#54A24B")
            draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=color, outline="white", width=2)
    legend_x = left
    legend_y = 64
    for series in bar_series + line_series:
        color = series.get("color", "#333333")
        name = str(series.get("name", ""))
        draw.rectangle((legend_x, legend_y, legend_x + 18, legend_y + 12), fill=color)
        draw.text((legend_x + 24, legend_y - 3), name, fill="#333333", font=small_font)
        legend_x += max(140, len(name) * 9 + 42)
    img.save(path)


def _svg_text(x: float, y: float, text: str, size: int = 13, anchor: str = "start", color: str = "#333333") -> str:
    return f'<text x="{x:.1f}" y="{y:.1f}" font-family="Arial, DejaVu Sans, sans-serif" font-size="{size}" text-anchor="{anchor}" fill="{color}">{html.escape(str(text))}</text>'


def _save_chart_svg(
    path: Path,
    title: str,
    labels: List[str],
    bar_series: List[Dict[str, Any]],
    line_series: List[Dict[str, Any]],
    left_label: str,
    right_label: str = "",
    right_range: Optional[Tuple[float, float]] = None,
    width: int = 1160,
    height: int = 680,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    left, right, top, bottom = 92, 94, 96, 540
    plot_w = width - left - right
    plot_h = bottom - top
    left_values: List[float] = []
    right_values: List[float] = []
    for s in bar_series + line_series:
        vals = _clean_values(list(s.get("values", [])))
        if s.get("axis", "left") == "right":
            right_values.extend(vals)
        else:
            left_values.extend(vals)
    left_max = _axis_max(left_values)
    right_max = _axis_max(right_values, forced=right_range)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        _svg_text(left, 44, title, 26),
    ]
    for i in range(5):
        y = bottom - i * plot_h / 4
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" stroke="#e4e4e4"/>')
        parts.append(_svg_text(60, y + 5, _format_tick(left_max * i / 4), 13, "end", "#555555"))
        if right_label:
            parts.append(_svg_text(width - right + 10, y + 5, _format_tick(right_max * i / 4), 13, "start", "#555555"))
    parts.append(f'<line x1="{left}" y1="{bottom}" x2="{width-right}" y2="{bottom}" stroke="#555" stroke-width="2"/>')
    parts.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom}" stroke="#555" stroke-width="2"/>')
    if right_label:
        parts.append(f'<line x1="{width-right}" y1="{top}" x2="{width-right}" y2="{bottom}" stroke="#777"/>')
    n = max(1, len(labels))
    step = plot_w / n
    bar_count = max(1, len(bar_series))
    group_bar_w = min(58, step * 0.62 / bar_count)
    for idx, label in enumerate(labels):
        cx = left + step * (idx + 0.5)
        parts.append(_svg_text(cx, bottom + 30, label, 13, "middle"))
        for si, series in enumerate(bar_series):
            values = series.get("values", [])
            if idx >= len(values):
                continue
            value = values[idx]
            if isinstance(value, float) and math.isnan(value):
                parts.append(_svg_text(cx, bottom - 18, "N/A", 13, "middle", "#777777"))
                continue
            x0 = cx - (bar_count * group_bar_w) / 2 + si * group_bar_w + 3
            h = bottom - _scale_y(float(value), left_max, top, bottom)
            y0 = bottom - h
            parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{group_bar_w-6:.1f}" height="{h:.1f}" fill="{series.get("color", "#4C78A8")}"/>')
    for series in line_series:
        values = series.get("values", [])
        axis_max = right_max if series.get("axis") == "right" else left_max
        pts: List[Tuple[int, int]] = []
        for idx, value in enumerate(values):
            if isinstance(value, float) and math.isnan(value):
                continue
            x = int(left + step * (idx + 0.5))
            y = _scale_y(float(value), axis_max, top, bottom)
            pts.append((x, y))
        color = series.get("color", "#54A24B")
        if len(pts) >= 2:
            point_text = " ".join(f"{x},{y}" for x, y in pts)
            parts.append(f'<polyline points="{point_text}" fill="none" stroke="{color}" stroke-width="4"/>')
        for x, y in pts:
            parts.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{color}" stroke="white" stroke-width="2"/>')
    legend_x = left
    legend_y = 64
    for series in bar_series + line_series:
        color = series.get("color", "#333333")
        name = str(series.get("name", ""))
        parts.append(f'<rect x="{legend_x}" y="{legend_y}" width="18" height="12" fill="{color}"/>')
        parts.append(_svg_text(legend_x + 24, legend_y + 11, name, 13))
        legend_x += max(140, len(name) * 8 + 42)
    parts.append(_svg_text(left, height - 36, left_label, 15))
    if right_label:
        parts.append(_svg_text(width - right - 120, height - 36, right_label, 15))
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def _save_chart(
    stem: str,
    title: str,
    labels: List[str],
    bar_series: List[Dict[str, Any]],
    line_series: List[Dict[str, Any]],
    left_label: str,
    right_label: str = "",
    right_range: Optional[Tuple[float, float]] = None,
) -> List[str]:
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    png = FIGURE_DIR / f"{stem}.png"
    svg = FIGURE_DIR / f"{stem}.svg"
    _save_chart_png(png, title, labels, bar_series, line_series, left_label, right_label, right_range)
    _save_chart_svg(svg, title, labels, bar_series, line_series, left_label, right_label, right_range)
    return [str(png), str(svg)]


def _plot_grouped_delay(rows: List[Dict[str, Any]]) -> List[str]:
    labels = [_short_id(str(r.get("experiment_id", ""))) for r in rows]
    return _save_chart(
        "fig_baseline_disturbance_delay",
        "Baseline and Disturbance Delay",
        labels,
        [
            {"name": "Total arrival delay (s)", "values": _numeric(rows, "total_arrival_delay_s"), "color": "#4C78A8"},
            {"name": "Max arrival delay (s)", "values": _numeric(rows, "max_arrival_delay_s"), "color": "#F58518"},
        ],
        [],
        "Seconds",
    )


def _plot_passby_ablation(rows: List[Dict[str, Any]]) -> List[str]:
    labels = [_short_id(str(r.get("experiment_id", ""))) for r in rows]
    return _save_chart(
        "fig_passby_ablation_delay",
        "Passby Ablation Delay",
        labels,
        [{"name": "Total arrival delay (s)", "values": _numeric(rows, "total_arrival_delay_s"), "color": "#4C78A8"}],
        [{"name": "Executed passby count", "values": _numeric(rows, "executed_passby_count"), "color": "#54A24B", "axis": "right"}],
        "Total arrival delay (s)",
        "Executed passby count",
    )


def _plot_restricted_approach(rows: List[Dict[str, Any]]) -> List[str]:
    labels = [_short_id(str(r.get("experiment_id", ""))) for r in rows]
    return _save_chart(
        "fig_restricted_approach_comparison",
        "Restricted Approach Comparison",
        labels,
        [{"name": "Restricted approach triggers", "values": _numeric(rows, "restricted_approach_trigger_count"), "color": "#72B7B2"}],
        [{"name": "Total arrival delay (s)", "values": _numeric(rows, "total_arrival_delay_s"), "color": "#E45756", "axis": "right"}],
        "Trigger count",
        "Total arrival delay (s)",
    )


def _plot_prediction_error(rows: List[Dict[str, Any]]) -> List[str]:
    labels = [_short_id(str(r.get("experiment_id", ""))) for r in rows]
    return _save_chart(
        "fig_prediction_error",
        "Prediction Error and Coverage",
        labels,
        [
            {"name": "ETA MAE (s)", "values": _numeric(rows, "eta_mae_s"), "color": "#4C78A8"},
            {"name": "P50 MAE (s)", "values": _numeric(rows, "p50_mae_s"), "color": "#F58518"},
        ],
        [{"name": "P90 coverage", "values": _numeric(rows, "p90_coverage"), "color": "#54A24B", "axis": "right"}],
        "Error (s)",
        "Coverage",
        (0.0, 1.0),
    )


def _plot_mc_sensitivity(rows: List[Dict[str, Any]]) -> List[str]:
    labels = [_short_id(str(r.get("experiment_id", ""))) for r in rows]
    return _save_chart(
        "fig_mc_sensitivity",
        "Monte Carlo Sample Sensitivity",
        labels,
        [],
        [
            {"name": "P50 MAE (s)", "values": _numeric(rows, "p50_mae_s"), "color": "#F58518"},
            {"name": "P90 coverage", "values": _numeric(rows, "p90_coverage"), "color": "#54A24B", "axis": "right"},
        ],
        "P50 MAE (s)",
        "Coverage",
        (0.0, 1.0),
    )


def _fmt(value: Any, digits: int = 2) -> str:
    v = _to_float(value)
    if v is None:
        return "N/A"
    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    return f"{v:.{digits}f}"


def _row_by_id(rows: List[Dict[str, Any]], experiment_id: str) -> Dict[str, Any]:
    for row in rows:
        if str(row.get("experiment_id", "")) == experiment_id:
            return row
    return {}


def _build_summary_md(tables: Dict[str, List[Dict[str, Any]]], figures: List[str]) -> str:
    base = tables.get("baseline", [])
    passby = tables.get("passby", [])
    restricted = tables.get("restricted", [])
    prediction = tables.get("prediction", [])
    mc = tables.get("mc", [])
    timeout = tables.get("timeout", [])

    e0 = _row_by_id(base, "E0_paper_baseline")
    e1 = _row_by_id(base, "E1_paper_tsr_medium")
    e2 = _row_by_id(base, "E2_paper_dwell_medium")
    full = _row_by_id(passby, "E4_paper_full_dynamic_passby")
    no_passby = _row_by_id(passby, "E4_paper_no_passby")
    no_ceta = _row_by_id(passby, "E4_paper_no_constrained_eta")
    no_grace = _row_by_id(passby, "E4_paper_no_timeout_grace")
    ra_on = _row_by_id(restricted, "E5_paper_restricted_approach_on")
    ra_off = _row_by_id(restricted, "E5_paper_restricted_approach_off")
    det = _row_by_id(prediction, "E7_paper_prediction_eval_smoke")
    mc50 = _row_by_id(prediction, "E7_paper_mc_prediction_eval")
    grace_on = _row_by_id(timeout, "E7_timeout_grace_boundary_on")
    grace_off = _row_by_id(timeout, "E7_timeout_grace_boundary_off")

    lines = [
        "# Paper Results Summary",
        "",
        f"Generated at: {datetime.now().astimezone().isoformat(timespec='seconds')}",
        "",
        "## Baseline / Disturbance",
        "",
        f"- E0 baseline total arrival delay is {_fmt(e0.get('total_arrival_delay_s'))} s.",
        f"- E1 TSR total arrival delay is {_fmt(e1.get('total_arrival_delay_s'))} s, with max arrival delay {_fmt(e1.get('max_arrival_delay_s'))} s.",
        f"- E2 dwell extension total arrival delay is {_fmt(e2.get('total_arrival_delay_s'))} s; its main visible effect is departure delay rather than positive arrival delay in this frozen table.",
        "",
        "## Passby Ablation",
        "",
        f"- Full dynamic passby total arrival delay is {_fmt(full.get('total_arrival_delay_s'))} s with {_fmt(full.get('executed_passby_count'))} executed passby moves.",
        f"- No-passby total arrival delay is {_fmt(no_passby.get('total_arrival_delay_s'))} s.",
        f"- No constrained ETA uses raw ETA while keeping passby enabled: total arrival delay {_fmt(no_ceta.get('total_arrival_delay_s'))} s and {_fmt(no_ceta.get('executed_passby_count'))} executed passby moves.",
        f"- No timeout grace in the E4 ablation table has total arrival delay {_fmt(no_grace.get('total_arrival_delay_s'))} s; dedicated boundary evidence is summarized separately.",
        "",
        "## Restricted Approach",
        "",
        f"- Restricted approach on: {_fmt(ra_on.get('restricted_approach_trigger_count'))} trigger rows across the run, total arrival delay {_fmt(ra_on.get('total_arrival_delay_s'))} s.",
        f"- Restricted approach off: {_fmt(ra_off.get('restricted_approach_trigger_count'))} trigger rows, total arrival delay {_fmt(ra_off.get('total_arrival_delay_s'))} s.",
        "- This result supports trigger/audit visibility and control constraint evidence. It should not be presented as proof that restricted approach significantly reduces delay in the current scenario.",
        "",
        "## Prediction Evaluation",
        "",
        f"- Deterministic ETA evaluation: prediction_count = {_fmt(det.get('prediction_count'))}, ETA MAE = {_fmt(det.get('eta_mae_s'))} s, ETA RMSE = {_fmt(det.get('eta_rmse_s'))} s.",
        f"- MC quantile evaluation: prediction_count = {_fmt(mc50.get('prediction_count'))}, P50 MAE = {_fmt(mc50.get('p50_mae_s'))} s, P90 coverage = {_fmt(mc50.get('p90_coverage'), 4)}, sample count = {_fmt(mc50.get('mc_sample_count'))}.",
        "",
        "## MC Sensitivity",
        "",
    ]
    for row in mc:
        lines.append(
            f"- Samples {_fmt(row.get('mc_sample_count'))}: P50 MAE = {_fmt(row.get('p50_mae_s'))} s, P90 coverage = {_fmt(row.get('p90_coverage'), 4)}."
        )
    lines.extend([
        "",
        "## Timeout Grace Boundary",
        "",
        f"- Boundary on: timeout cancels = {_fmt(grace_on.get('passby_timeout_cancel_count'))}, grace holds = {_fmt(grace_on.get('passby_grace_hold_count'))}, protected releases = {_fmt(grace_on.get('passby_release_protected_count'))}.",
        f"- Boundary off: timeout cancels = {_fmt(grace_off.get('passby_timeout_cancel_count'))}, grace holds = {_fmt(grace_off.get('passby_grace_hold_count'))}, protected releases = {_fmt(grace_off.get('passby_release_protected_count'))}.",
        "",
        "## Required Cautions",
        "",
        "- Timeout grace is best supported by the dedicated boundary scenario; broad E4/E6 scenarios may remain insensitive.",
        "- Restricted approach currently demonstrates trigger logging and control constraints, not a significant delay-reduction claim.",
        "- MC/P50/P90 uses lightweight ETA sampling around deterministic forecasts. It is not a full state-copy Monte Carlo simulation and is not calibrated against external real-world data.",
        "",
        "## Generated Figures",
        "",
    ])
    for path in figures:
        lines.append(f"- `{Path(path).name}`")
    lines.append("")
    return "\n".join(lines)


def _config_paths_from_tables(tables: Dict[str, List[Dict[str, Any]]]) -> List[str]:
    ids: List[str] = [
        "E0_paper_baseline",
        "E1_paper_tsr_medium",
        "E2_paper_dwell_medium",
        "E3_paper_passby_dynamic",
        "E4_paper_full_dynamic_passby",
        "E4_paper_no_passby",
        "E4_paper_no_restricted_approach",
        "E4_paper_no_constrained_eta",
        "E4_paper_no_timeout_grace",
        "E5_paper_restricted_approach_on",
        "E5_paper_restricted_approach_off",
        "E6_paper_timeout_grace_on",
        "E6_paper_timeout_grace_off",
        "E7_timeout_grace_boundary_on",
        "E7_timeout_grace_boundary_off",
        "E7_paper_prediction_eval_smoke",
        "E7_paper_mc_prediction_eval",
        "E8_paper_mc_samples_20",
        "E8_paper_mc_samples_50",
        "E8_paper_mc_samples_100",
        "E8_paper_mc_samples_200",
    ]
    for rows in tables.values():
        for row in rows:
            exp_id = str(row.get("experiment_id", "")).strip()
            if exp_id and exp_id not in ids:
                ids.append(exp_id)
    paths: List[str] = []
    for exp_id in ids:
        path = ROOT / "experiments" / "configs" / f"{exp_id}.json"
        if path.exists():
            paths.append(str(path))
    return paths


def _timetable_paths_from_configs(config_paths: Iterable[str]) -> List[str]:
    out: List[str] = []
    for raw in config_paths:
        cfg = _read_json(Path(raw))
        tt = str((cfg.get("timetable") or {}).get("file") or "").strip()
        if not tt:
            continue
        path = str((ROOT / tt).resolve()) if not Path(tt).is_absolute() else tt
        if path not in out:
            out.append(path)
    return out


def _key_metrics(tables: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
    passby = tables.get("passby", [])
    prediction = tables.get("prediction", [])
    restricted = tables.get("restricted", [])
    full = _row_by_id(passby, "E4_paper_full_dynamic_passby")
    no_passby = _row_by_id(passby, "E4_paper_no_passby")
    mc50 = _row_by_id(prediction, "E7_paper_mc_prediction_eval")
    det = _row_by_id(prediction, "E7_paper_prediction_eval_smoke")
    ra_on = _row_by_id(restricted, "E5_paper_restricted_approach_on")
    return {
        "full_dynamic_passby_total_arrival_delay_s": _to_float(full.get("total_arrival_delay_s")),
        "no_passby_total_arrival_delay_s": _to_float(no_passby.get("total_arrival_delay_s")),
        "full_dynamic_executed_passby_count": _to_float(full.get("executed_passby_count")),
        "restricted_approach_on_trigger_count": _to_float(ra_on.get("restricted_approach_trigger_count")),
        "deterministic_eta_mae_s": _to_float(det.get("eta_mae_s")),
        "mc_p50_mae_s": _to_float(mc50.get("p50_mae_s")),
        "mc_p90_coverage": _to_float(mc50.get("p90_coverage")),
        "mc_sample_count": _to_float(mc50.get("mc_sample_count")),
        "sampling_assumption": "Lightweight ETA sampling around deterministic forecast using configured dwell/TSR uncertainty scale; not full state-copy MC.",
    }


def build_figures(outputs_dir: str | Path | None = None) -> Dict[str, Any]:
    global OUTPUTS_DIR, TABLE_DIR, FIGURE_DIR, PACKAGE_INDEX
    if outputs_dir is not None:
        OUTPUTS_DIR = Path(outputs_dir).resolve()
        TABLE_DIR = OUTPUTS_DIR / "paper_tables"
        FIGURE_DIR = OUTPUTS_DIR / "paper_figures"
        PACKAGE_INDEX = OUTPUTS_DIR / "paper_result_package_index.json"
    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    tables = {
        "baseline": _read_csv(TABLE_DIR / "table_baseline_disturbance.csv"),
        "passby": _read_csv(TABLE_DIR / "table_passby_ablation.csv"),
        "restricted": _read_csv(TABLE_DIR / "table_restricted_approach.csv"),
        "prediction": _read_csv(TABLE_DIR / "table_prediction_eval.csv"),
        "mc": _read_csv(TABLE_DIR / "table_mc_sensitivity.csv"),
        "medium": _read_csv(TABLE_DIR / "table_medium_scale_results.csv"),
        "scale": _read_csv(TABLE_DIR / "table_scale_sensitivity.csv"),
        "timeout": _read_csv(TABLE_DIR / "table_timeout_grace_boundary.csv"),
    }

    figure_paths: List[str] = []
    figure_paths.extend(_plot_grouped_delay(tables["baseline"]))
    figure_paths.extend(_plot_passby_ablation(tables["passby"]))
    figure_paths.extend(_plot_restricted_approach(tables["restricted"]))
    figure_paths.extend(_plot_prediction_error(tables["prediction"]))
    figure_paths.extend(_plot_mc_sensitivity(tables["mc"]))

    summary_md = _build_summary_md(tables, figure_paths)
    summary_path = TABLE_DIR / "paper_results_summary.md"
    summary_path.write_text(summary_md, encoding="utf-8")

    table_paths = [str(TABLE_DIR / name) for name in (
        "table_baseline_disturbance.csv",
        "table_passby_ablation.csv",
        "table_restricted_approach.csv",
        "table_prediction_eval.csv",
        "table_mc_sensitivity.csv",
        "table_medium_scale_results.csv",
        "table_scale_sensitivity.csv",
        "table_timeout_grace_boundary.csv",
    )]
    config_paths = _config_paths_from_tables(tables)
    index = {
        "package_id": "v1.0_paper_result_package",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "workspace": str(ROOT),
        "code_version_identifier": {
            "declared_task_version": "v1.0",
            "workspace_folder": ROOT.name,
            "git_revision": os.environ.get("GIT_COMMIT", "unavailable"),
        },
        "configs": config_paths,
        "timetables": _timetable_paths_from_configs(config_paths),
        "paper_tables": table_paths + [str(summary_path)],
        "paper_figures": figure_paths,
        "key_metrics": _key_metrics(tables),
        "warnings": [
            "Timeout grace evidence should use the dedicated boundary scenario; broad ablation scenarios may be insensitive.",
            "Restricted approach demonstrates trigger/audit and control constraints, not significant delay reduction.",
            "MC/P50/P90 is lightweight ETA sampling, not full state-copy Monte Carlo or externally calibrated prediction.",
        ],
    }
    PACKAGE_INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "figure_dir": str(FIGURE_DIR),
        "figures": figure_paths,
        "summary_md": str(summary_path),
        "package_index": str(PACKAGE_INDEX),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build paper-ready RECS-v1 figures")
    parser.add_argument("--outputs", default=str(OUTPUTS_DIR), help="Experiment outputs directory")
    args = parser.parse_args()
    result = build_figures(args.outputs)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
