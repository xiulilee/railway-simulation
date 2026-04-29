# -*- coding: utf-8 -*-
"""Lightweight mainline railway simulation with simplified CTCS2-style ATP and ATO.

The package is organized as a research and dispatch-simulation prototype.
It keeps the runtime model lightweight while supporting reproducible exports,
scenario definitions, pass-by decisions, disturbance injection, and Qt-based
visual operation.
"""

from __future__ import annotations

import math
import os
import time
import csv
import copy
import json
import random
import hashlib
import sys
import re
import platform
import shutil
import threading
import queue
import traceback
import numpy as np
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime, time as dtime
from typing import Dict, List, Optional, Tuple, Any

try:
    from PySide6.QtWidgets import QApplication, QMessageBox
    PYSIDE6_AVAILABLE = True
    PYSIDE6_IMPORT_ERROR = None
except Exception as _qt_exc:
    PYSIDE6_AVAILABLE = False
    PYSIDE6_IMPORT_ERROR = _qt_exc


class _LazyImportProxy:
    def __init__(self, loader):
        self._loader = loader
        self._obj = None

    def _get_obj(self):
        if self._obj is None:
            self._obj = self._loader()
        return self._obj

    def __getattr__(self, name):
        return getattr(self._get_obj(), name)

    def __call__(self, *args, **kwargs):
        return self._get_obj()(*args, **kwargs)

    def __repr__(self):
        state = 'loaded' if self._obj is not None else 'pending'
        return f"<LazyImportProxy {state}>"

def _lazy_load_matplotlib_pyplot():
    import matplotlib
    try:
        matplotlib.use('Agg', force=True)
    except Exception:
        pass
    import matplotlib.pyplot as _plt
    return _plt

def _lazy_load_font_manager():
    from matplotlib import font_manager as _font_manager
    return _font_manager

def _lazy_load_font_properties():
    from matplotlib.font_manager import FontProperties as _FontProperties
    return _FontProperties

def _lazy_load_func_formatter():
    from matplotlib.ticker import FuncFormatter as _FuncFormatter
    return _FuncFormatter

def _lazy_load_openpyxl():
    import openpyxl as _openpyxl
    return _openpyxl

def _lazy_load_openpyxl_workbook():
    from openpyxl import Workbook as _Workbook
    return _Workbook

def _lazy_load_openpyxl_alignment():
    from openpyxl.styles import Alignment as _Alignment
    return _Alignment

def _lazy_load_openpyxl_font():
    from openpyxl.styles import Font as _OpenpyxlFont
    return _OpenpyxlFont

def _lazy_load_openpyxl_pattern_fill():
    from openpyxl.styles import PatternFill as _PatternFill
    return _PatternFill

def _lazy_load_openpyxl_get_column_letter():
    from openpyxl.utils import get_column_letter as _get_column_letter
    return _get_column_letter

plt = _LazyImportProxy(_lazy_load_matplotlib_pyplot)
font_manager = _LazyImportProxy(_lazy_load_font_manager)
FontProperties = _LazyImportProxy(_lazy_load_font_properties)
FuncFormatter = _LazyImportProxy(_lazy_load_func_formatter)
openpyxl = _LazyImportProxy(_lazy_load_openpyxl)
Workbook = _LazyImportProxy(_lazy_load_openpyxl_workbook)
Alignment = _LazyImportProxy(_lazy_load_openpyxl_alignment)
Font = _LazyImportProxy(_lazy_load_openpyxl_font)
PatternFill = _LazyImportProxy(_lazy_load_openpyxl_pattern_fill)
get_column_letter = _LazyImportProxy(_lazy_load_openpyxl_get_column_letter)

APP_VERSION = "v1.0"
APP_FILE_STEM = "v1.0"

UI_THEME: Dict[str, str] = {
    "root_bg": "#e9eef4",
    "toolbar_bg": "#e9eef4",
    "status_fg": "#334155",
    "canvas_bg": "#f8fafc",
    "panel_outer_bg": "#d7e0ea",
    "panel_page_bg": "#ffffff",
    "panel_frame_bg": "#ffffff",
    "notebook_bg": "#d7e0ea",
    "tab_bg": "#e6edf5",
    "tab_active_bg": "#eef3f8",
    "tab_selected_bg": "#ffffff",
    "border": "#b8c4d1",
    "text_fg": "#334155",
    "text_fg_strong": "#0f172a",
}

# ----------------------------- i18n (UI language) -----------------------------

I18N: Dict[str, Dict[str, str]] = {
    "en": {
        # App / window
        "app_title": "Lightweight Railway Timetable Execution Simulator v1.0",
        "ui_language": "Language",

        # Top controls
        "btn_load_timetable": "Load timetable (.xlsx)",
        "btn_start": "Start",
        "btn_pause": "Pause",
        "btn_resume": "Resume",
        "btn_reset": "Reset",

        "label_plot_train": "Plot train",
        "btn_plot_speed": "Plot speed",
        "btn_export_csv": "Export CSV",
        "btn_export_kpi": "Export KPI/report",
        "btn_view_kpi": "View KPI",
"btn_export_run_graph": "Export run graph (all trains)",
"btn_build_experiment_summary": "Build strategy comparison",
"btn_advanced_show": "Advanced ▼",
"btn_advanced_hide": "Advanced ▲",
"group_scenario": "Scenario",
"group_recovery": "Recovery & forecast",
"group_reports": "Reports",
"group_disturbance": "Disturbance",
        "tab_scenario": "Scenario",
        "tab_recovery": "Recovery & forecast",
        "tab_reports": "Reports",
        "tab_disturbance": "Disturbance & dispatch",
"msg_export_kpi_paths": "Exported:\n{csv}\n{json}",
"msg_export_kpi_paths_with_graph": "Exported:\n{csv}\n{json}\n\nRun graphs:\n{graphs}",
"msg_export_run_graph": "Run graphs exported:\n{graphs}",
"msg_experiment_summary_paths": "Generated:\n{files}",
"group_experiment_batch": "Experiment batch",
"label_experiment_suite": "Experiment suite",
"btn_run_experiment_batch": "Run experiment batch",
"experiment_batch_summary": "Suite={suite} | Cases={cases} | Status={status}",
"experiment_batch_status_idle": "Idle",
"experiment_batch_status_running": "Running",
"experiment_batch_status_done": "Done",
"experiment_batch_status_cancelled": "Cancelled",
"experiment_batch_status_failed": "Failed",
"dlg_pick_experiment_dir": "Select experiment output root",
"title_experiment_progress": "Experiment batch progress",
"err_experiment_in_progress": "An experiment batch is already running",
"err_export_in_progress_batch": "Finish the current export job before starting an experiment batch",
"msg_experiment_batch_done": "Experiment batch finished.\nRoot:\n{root}\n\nFiles:\n{files}",
"msg_experiment_batch_cancelled": "Experiment batch cancelled.\nRoot:\n{root}",
"msg_experiment_batch_failed": "Experiment batch failed: {err}",
"progress_experiment_prepare": "Preparing experiment batch",
"progress_experiment_run": "Running case {idx}/{total}: {case}",
"progress_experiment_export": "Exporting case {idx}/{total}: {case}",
"progress_experiment_finalize": "Finalizing experiment batch",
"err_run_graph_failed": "Run graph export failed",
"title_run_graph_actual": "Run graph (actual)",
"title_run_graph_overlay": "Run graph (plan vs actual)",
"xlabel_time": "Time",
"ylabel_distance": "Distance (km)",

        "chk_forecast": "Rolling forecast",
        "btn_export_forecast": "Export forecast",
        "chk_export_mc": "Export Monte Carlo interval (P50/P90)",
        "label_mc_samples": "Monte Carlo samples",
        "label_time_scale": "Time scale",
        "label_seed": "Seed",

        # Options
        "label_speed_profile": "Speed profile",
        "label_tsr": "TSR",
        "label_dwell": "Dwell extension",
        "label_line_preset": "Line preset",
        "label_railway_profile": "Railway profile",
        "btn_import_line_json": "Import line JSON",

        # Status line
        "status_not_loaded": "Timetable not loaded",
        "status_loaded": "Loaded: {base} ({n} trains, {shifted} shifted by headway)",

        # Restriction summary
        "summary_line_with_len": "{name} ({st_n} st, {len_km:.2f} km)",
        "summary_line_no_len": "{name} ({st_n} st)",
        "summary_template": "Selected: Profile={profile} | Line={line_part} | Speed={sp} | TSR={tsr} | Dwell={dwell}",

        # Canvas time
        "time_not_loaded": "Time: --:--:-- (timetable not loaded)",
        "time_value": "Time: {clock}",

        # HUD
        "hud_train": "Train",
        "hud_speed": "Speed",
        "hud_speed_limit": "Speed limit",
        "hud_atp_limit": "ATP limit",
        "hud_tsr_none": "TSR: --",
        "hud_tsr_active": "TSR: {v:.0f} km/h ({reason})",
        "hud_pos": "Pos",
        "hud_next_station": "Next",
        "hud_cur_station": "Current",
        "hud_plan_arr": "Sched arr",
        "hud_plan_dep": "Sched dep",
        "hud_eta_arr": "ETA",
        "hud_dwell_left": "Dwell left",
        "hud_status": "Status",
        "status_on_time": "On time",
        "status_hold": "Holding",
        "status_dwell": "Dwelling",
        "status_late": "Late+{d}",
        "status_late_dep": "Late dep+{d}",
        "hud_ato_target": "ATO cmd",
        "hud_ato_need": "Need speed",
        "hud_ato_teff": "Effective time left",
        "hud_ato_late_used": "Late time used",
        "hud_state": "State",

        # Dialog titles / messages
        "dlg_pick_timetable": "Select timetable",
        "dlg_pick_line_json": "Select line config (.json)",
        "dlg_pick_export_dir": "Select export directory",

        "err_import_failed": "Import failed",
        "err_import_line_json": "Failed to import line JSON: {err}",
        "warn_no_line_import": "Line not imported",
        "warn_no_line_import_msg": "Click \"Import line JSON\" first to load a custom line configuration.",

        "err_timetable_parse": "Timetable parse failed",
        "err_timetable_empty": "Timetable parsed but no valid trains were found (check train IDs and times).",

        "msg_hint": "Info",
        "msg_no_speed_data": "No speed data to plot yet. Start the simulation and let it run for a while.\nTip: in non-follow view, pick a train in the \"Plot train\" dropdown; or click a train to enter follow view.",
        "msg_samples_insufficient": "{train_no} has insufficient speed samples (<2).",
        "msg_samples_insufficient_valid": "{train_no} has insufficient speed samples (valid <2).",
        "err_plot_failed": "Plot failed",
        "msg_saved": "Saved",
        "msg_saved_png": "Speed plot saved: {path}",

        "msg_no_speed_samples": "No speed samples available.",
        "err_export_failed": "Export failed",
        "msg_exported": "Exported",
        "msg_exported_csv": "Speed CSV exported:\n{path}",

        "warn_kpi_empty": "KPI is empty",
        "warn_kpi_empty_msg": "results_summary.csv only has a header: no arrival/departure records were collected. kpi_debug.json has been generated in the export folder.",

        "msg_export_done": "Export complete",
        "err_calc_failed": "Computation failed",
        "msg_kpi_summary": "KPI summary",
        "err_forecast_failed": "Forecast failed",
"chk_export_async": "Background export (UI stays responsive)",
"title_export_progress": "Exporting...",
"btn_cancel": "Cancel",
"msg_export_cancelled": "Export cancelled.",
"err_export_in_progress": "Export in progress",
"err_export_in_progress_msg": "An export task is running. Please wait.",
        "progress_compute_kpi": "Compute KPI / rows",
        "progress_write_results_csv": "Write results_summary.csv",
        "progress_write_kpi_json": "Write kpi.json",
        "progress_export_run_graphs": "Export run graphs",
        "progress_export_delay_heatmaps": "Export delay heatmaps",
        "progress_copy_inputs": "Copy inputs",
        "progress_write_run_manifest": "Write run manifest",
        "progress_scan_runs": "Scan run folders",
        "progress_build_compare": "Build strategy comparison tables",
        "progress_done": "Done",
    
        # Timetable check
        "tt_check_title": "Timetable Check",
        "tt_check_summary_pass": "PASS",
        "tt_check_summary_warn": "WARNING",
        "tt_check_summary_fail": "FAIL",
        "tt_check_summary_counts": "Issues: {n_fail} fail, {n_warn} warn (total {n_total}).",
        "tt_check_pass_brief": "No obvious issues found. You can run the simulation.",
        "tt_check_warn_brief": "Potential issues found. Review before running.",
        "tt_check_fail_brief": "Critical issues found. The timetable may be infeasible.",
        "tt_check_cols_sev": "Severity",
        "tt_check_cols_train": "Train",
        "tt_check_cols_where": "Where",
        "tt_check_cols_msg": "Message",
        "tt_check_btn_continue": "Continue loading",
        "tt_check_btn_cancel": "Cancel",
        "tt_check_btn_export": "Export report (CSV)",
        "dlg_save_tt_report": "Save timetable check report",
        "msg_tt_report_saved": "Report saved: {path}",

        # Timetable check issue templates
        "tt_sev_fail": "FAIL",
        "tt_sev_warn": "WARN",
        "tt_sev_info": "INFO",
        "tt_issue_unknown_station": "Unknown station '{station}' in timetable. Please ensure it matches station ID/name in the selected line preset.",
        "tt_issue_missing_dep": "Missing departure time at origin station {station}.",
        "tt_issue_missing_arr": "Missing arrival time at terminal station {station}.",
        "tt_issue_dep_before_arr": "Departure earlier than arrival at {station} (arr={arr}, dep={dep}).",
        "tt_issue_duplicate_stop": "Duplicate consecutive stop '{station}'.",
        "tt_issue_stop_order": "Stations are not monotonically increasing for single-direction line: {a} -> {b}.",
        "tt_issue_headway_short": "Headway too short at {station}: {train1} dep {t1}, {train2} dep {t2} (Δ={delta_s}s < {min_s}s).",
        "tt_issue_dwell_short": "Dwell too short at {station}: {dwell_s}s < {min_s}s.",
        "tt_issue_run_nonpositive": "Non-positive running time for {from_station}→{to_station}: scheduled {sched_s}s.",
        "tt_issue_run_too_short": "Running time too short for {from_station}→{to_station} ({dist_km} km): scheduled {sched_s}s < theoretical {min_s}s (vmax={vmax} km/h).",
        "tt_issue_avg_speed_high": "Implied average speed too high for {from_station}→{to_station}: {vavg} km/h > vmax {vmax} km/h.",

        # Dispatcher (advisory recovery)
        "label_recovery_policy": "Recovery policy",
        "policy_auto": "Auto recover",
        "policy_advisory": "Dispatcher decision",
        "policy_none": "No recover",
        "dlg_dispatch_title": "Dispatcher decision",
        # Pass-by (overtake) advisory dialog
        "dlg_passby_title": "Pass-by decision",
        "passby_msg": "A pass-by opportunity is detected at {station}.\nFront: {front}  Rear: {rear}\nSched downstream ({down}): front {front_arr} / rear {rear_arr} (rear earlier by {lead})\nRecommendation: {rec}\n\nAllow pass-by? (front holds in LOOP, rear uses MAIN)",
        "passby_msg_eta": "A pass-by opportunity is detected at {station}.\nFront: {front}  Rear: {rear}\nETA@{station}: front arr {front_eta_arr}, dep {front_eta_dep} | rear arr {rear_eta_arr}\nPredicted wait (no pass-by): {wait}  Estimated saving: {saving}\nRecommendation: {rec}\n\nAllow pass-by? (front holds in LOOP, rear passes via MAIN)",
        "btn_passby_allow": "Allow pass-by",
        "btn_passby_deny": "No pass-by",
        "rec_passby_yes": "PASS-BY recommended",
        "rec_passby_no": "No clear benefit",
        "dispatch_msg": "Train {train_no} is predicted to be late to {station} by {late}.\nNow: {now}  Sched arr: {sched}\nETA: {eta}\nLimits: line {v_line:.0f} km/h, ATP {v_atp:.0f} km/h\nRecommendation: {rec}\n\nChoose an action for the next leg:",
        "btn_dispatch_recover": "Recover (increase effort)",
        "btn_dispatch_normal": "Keep normal",
        "btn_dispatch_keep_paused": "Keep paused",
        "rec_constrained": "Speed is constrained by ATP/MA; recovery effect may be limited.",
        "rec_can_recover": "Recovery can reduce lateness if allowed by ATP/MA.",
        "msg_dispatch_set": "Dispatcher decision applied: {train_no} -> {choice}",
        "msg_passby_set": "Pass-by decision applied: {front_no}/{rear_no} -> {choice}",
        "dispatch_panel_idle": "No pending decision request. When a dispatcher or pass-by decision is triggered, the request will appear here.",
        "gb_dispatcher_prompt": "Decision center",
        # Disturbance injection (train-specific)
        "label_disturbance": "Disturbance",
        "dist_train": "Train",
        "dist_type": "Type",
        "dist_type_speedcap": "Speed cap (km/h)",
        "dist_type_extradwell": "Extra dwell (s)",
        "btn_dist_apply": "Apply",
        "btn_dist_clear": "Clear",
        "msg_dist_applied": "Disturbance set: {train_no} -> {desc}",
        "msg_dist_cleared": "Disturbance cleared: {train_no}",
        "hud_train_cap": "Train cap",
},
    "zh": {
        # App / window
        "app_title": "轻量化主线铁路列车仿真（CTCS2+ATO）v0.2.3.3",
        "ui_language": "语言",

        # Top controls
        "btn_load_timetable": "选择时刻表（.xlsx）",
        "btn_start": "开始",
        "btn_pause": "暂停",
        "btn_resume": "继续",
        "btn_reset": "重置",

        "label_plot_train": "绘图车次",
        "btn_plot_speed": "绘制速度曲线",
        "btn_export_csv": "导出CSV",
        "btn_export_kpi": "导出KPI/报表",
        "btn_view_kpi": "查看KPI摘要",
"btn_export_run_graph": "导出时空图（全列车）",
"btn_build_experiment_summary": "生成策略对比表",
"btn_advanced_show": "高级 ▼",
"btn_advanced_hide": "高级 ▲",
"group_scenario": "方案配置",
"group_recovery": "恢复策略与预测",
"group_reports": "报表导出",
"group_disturbance": "扰动与调度",
"msg_export_kpi_paths": "已导出：\n{csv}\n{json}",
"msg_export_kpi_paths_with_graph": "已导出：\n{csv}\n{json}\n\n时空图：\n{graphs}",
"msg_export_run_graph": "时空图已导出：\n{graphs}",
"msg_experiment_summary_paths": "已生成：\n{files}",
"group_experiment_batch": "实验批量运行",
"label_experiment_suite": "实验套件",
"btn_run_experiment_batch": "运行实验批次",
"experiment_batch_summary": "套件={suite} | 用例={cases} | 状态={status}",
"experiment_batch_status_idle": "空闲",
"experiment_batch_status_running": "运行中",
"experiment_batch_status_done": "已完成",
"experiment_batch_status_cancelled": "已取消",
"experiment_batch_status_failed": "失败",
"dlg_pick_experiment_dir": "选择实验输出根目录",
"title_experiment_progress": "实验批量运行进度",
"err_experiment_in_progress": "已有实验批次正在运行",
"err_export_in_progress_batch": "请先等待当前导出任务结束，再启动实验批次",
"msg_experiment_batch_done": "实验批次已完成。\n根目录：\n{root}\n\n生成文件：\n{files}",
"msg_experiment_batch_cancelled": "实验批次已取消。\n根目录：\n{root}",
"msg_experiment_batch_failed": "实验批次失败：{err}",
"progress_experiment_prepare": "正在准备实验批次",
"progress_experiment_run": "正在运行用例 {idx}/{total}: {case}",
"progress_experiment_export": "正在导出用例 {idx}/{total}: {case}",
"progress_experiment_finalize": "正在收尾实验批次",
"err_run_graph_failed": "时空图导出失败",
"title_run_graph_actual": "列车运行图（实际）",
"title_run_graph_overlay": "列车运行图（计划 vs 实际）",
"xlabel_time": "时间",
"ylabel_distance": "里程（km）",

        "tab_scenario": "方案配置",
        "tab_recovery": "恢复策略与预测",
        "tab_reports": "报表导出",
        "tab_disturbance": "扰动与调度",

        "chk_forecast": "滚动预测",
        "btn_export_forecast": "导出预测",
        "chk_export_mc": "导出蒙特卡洛区间（P50/P90）",
        "label_mc_samples": "蒙特卡洛样本数",
        "label_time_scale": "倍速",
        "label_seed": "随机种子",

        # Options
        "label_speed_profile": "分段限速方案",
        "label_tsr": "TSR方案",
        "label_dwell": "停站延长方案",
        "label_line_preset": "线路方案",
        "label_railway_profile": "铁路类型",
        "btn_import_line_json": "导入线路JSON",

        # Status line
        "status_not_loaded": "未加载时刻表",
        "status_loaded": "已加载：{base}（{n}列车，{shifted}列因安全间隔被顺延）",

        # Restriction summary
        "summary_line_with_len": "{name}（{st_n}站, {len_km:.2f}km）",
        "summary_line_no_len": "{name}（{st_n}站）",
        "summary_template": "当前选择：铁路类型={profile} | 线路={line_part} | 限速={sp} | TSR={tsr} | 停站延长={dwell}",

        # Canvas time
        "time_not_loaded": "时间：--:--:--（未加载时刻表）",
        "time_value": "时间：{clock}",

        # HUD
        "hud_train": "车次",
        "hud_speed": "速度",
        "hud_speed_limit": "限速",
        "hud_atp_limit": "ATP限速",
        "hud_tsr_none": "TSR：--",
        "hud_tsr_active": "TSR：{v:.0f} km/h（{reason}）",
        "hud_pos": "位置",
        "hud_next_station": "下一站",
        "hud_cur_station": "当前站",
        "hud_plan_arr": "计划到达",
        "hud_plan_dep": "计划发车",
        "hud_eta_arr": "预计到达",
        "hud_dwell_left": "停站剩余",
        "hud_status": "状态",
        "status_on_time": "正点",
        "status_hold": "等点",
        "status_dwell": "停站中",
        "status_late": "晚点+{d}",
        "status_late_dep": "晚点发车+{d}",
        "hud_ato_target": "ATO目标",
        "hud_ato_need": "需求速度",
        "hud_ato_teff": "有效剩余时间",
        "hud_ato_late_used": "参与追点的晚点量",
        "hud_state": "状态",

        # Dialog titles / messages
        "dlg_pick_timetable": "选择时刻表文件",
        "dlg_pick_line_json": "选择线路配置（.json）",
        "dlg_pick_export_dir": "选择导出目录",

        "err_import_failed": "导入失败",
        "err_import_line_json": "无法导入线路JSON：{err}",
        "warn_no_line_import": "未导入线路",
        "warn_no_line_import_msg": "请先点击“导入线路JSON”加载自定义线路配置。",

        "err_timetable_parse": "时刻表解析失败",
        "err_timetable_empty": "时刻表解析成功但未得到任何可用列车（请检查车次/到发时间是否完整）。",

        "msg_hint": "提示",
        "msg_no_speed_data": "暂无可绘制的速度数据。请先开始仿真并运行一段时间。\n提示：非追踪视角可在“绘图车次”下拉列表中选择车次；或点击列车进入追踪视角后再绘图。",
        "msg_samples_insufficient": "{train_no} 速度采样点不足（<2）。",
        "msg_samples_insufficient_valid": "{train_no} 速度采样点不足（有效点<2）。",
        "err_plot_failed": "绘图失败",
        "msg_saved": "已保存",
        "msg_saved_png": "速度曲线已保存：{path}",

        "msg_no_speed_samples": "暂无速度曲线采样数据。",
        "err_export_failed": "导出失败",
        "msg_exported": "已导出",
        "msg_exported_csv": "速度曲线CSV已导出：\n{path}",

        "warn_kpi_empty": "KPI 数据为空",
        "warn_kpi_empty_msg": "results_summary.csv 仅包含表头：未收集到可导出的到发记录。已在导出目录生成 kpi_debug.json 便于定位。",

        "msg_export_done": "导出完成",
        "err_calc_failed": "计算失败",
        "msg_kpi_summary": "KPI摘要",
        "err_forecast_failed": "预测失败",
"chk_export_async": "后台导出（界面不阻塞）",
"title_export_progress": "正在导出…",
"btn_cancel": "取消",
"msg_export_cancelled": "已取消导出。",
"err_export_in_progress": "导出进行中",
"err_export_in_progress_msg": "已有导出任务正在运行，请稍候。",
        "progress_compute_kpi": "计算 KPI 与报表数据",
        "progress_write_results_csv": "写入 results_summary.csv",
        "progress_write_kpi_json": "写入 kpi.json",
        "progress_export_run_graphs": "导出时空图",
        "progress_export_delay_heatmaps": "导出晚点热力图",
        "progress_copy_inputs": "复制输入文件",
        "progress_write_run_manifest": "写入 run_manifest",
        "progress_scan_runs": "扫描 run 文件夹",
        "progress_build_compare": "生成策略对比表",
        "progress_done": "完成",
    
        # 时刻表体检
        "tt_check_title": "时刻表体检",
        "tt_check_summary_pass": "通过",
        "tt_check_summary_warn": "警告",
        "tt_check_summary_fail": "不通过",
        "tt_check_summary_counts": "问题统计：严重 {n_fail} 条，警告 {n_warn} 条（共 {n_total} 条）。",
        "tt_check_pass_brief": "未发现明显不合理项，可直接运行。",
        "tt_check_warn_brief": "发现潜在不合理项，建议查看后再运行。",
        "tt_check_fail_brief": "发现关键不合理项，时刻表可能不可行。",
        "tt_check_cols_sev": "级别",
        "tt_check_cols_train": "车次",
        "tt_check_cols_where": "位置",
        "tt_check_cols_msg": "说明",
        "tt_check_btn_continue": "继续加载",
        "tt_check_btn_cancel": "取消",
        "tt_check_btn_export": "导出报告（CSV）",
        "dlg_save_tt_report": "保存时刻表体检报告",
        "msg_tt_report_saved": "已保存报告：{path}",

        # 体检问题模板
        "tt_sev_fail": "严重",
        "tt_sev_warn": "警告",
        "tt_sev_info": "提示",
        "tt_issue_unknown_station": "时刻表中的车站“{station}”无法映射到当前线路预设站点（station_id/站名）。请检查是否匹配。",
        "tt_issue_missing_dep": "起点站 {station} 缺少发车时间。",
        "tt_issue_missing_arr": "终点站 {station} 缺少到达时间。",
        "tt_issue_dep_before_arr": "{station} 站到发时间矛盾：发车早于到达（arr={arr}, dep={dep}）。",
        "tt_issue_duplicate_stop": "连续重复站点“{station}”。",
        "tt_issue_stop_order": "车站顺序不符合单方向线路要求：{a} -> {b}（索引递减）。",
        "tt_issue_headway_short": "{station} 站相邻列车发车间隔过小：{train1} {t1} 与 {train2} {t2}，间隔 {delta_s}s < {min_s}s。",
        "tt_issue_dwell_short": "{station} 站停站时间过短：{dwell_s}s < {min_s}s。",
        "tt_issue_run_nonpositive": "{from_station}→{to_station} 区间运行时间非正：计划 {sched_s}s。",
        "tt_issue_run_too_short": "{from_station}→{to_station}（{dist_km} km）运行时间过短：计划 {sched_s}s < 理论最短 {min_s}s（vmax={vmax} km/h）。",
        "tt_issue_avg_speed_high": "{from_station}→{to_station} 区间隐含平均速度过高：{vavg} km/h > 限速 {vmax} km/h。",

        # 调度员决策（晚点处理）
        "label_recovery_policy": "晚点处置模式",
        "policy_auto": "自动追点",
        "policy_advisory": "调度员决策",
        "policy_none": "不追点",
        "dlg_dispatch_title": "调度员决策",
        # 越行决策弹窗
        "dlg_passby_title": "越行决策",
        "passby_msg": "在 {station} 站检测到越行机会。\n前车：{front}  后车：{rear}\n下游站（{down}）计划到达：前车 {front_arr} / 后车 {rear_arr}（后车提前 {lead}）\n建议：{rec}\n\n是否允许越行？（前车进入会让线等待，后车走正线通过）",
        "passby_msg_eta": "在 {station} 站检测到越行机会（基于实时ETA）。\n前车：{front}  后车：{rear}\n{station}站ETA：前车到 {front_eta_arr}、预计开车 {front_eta_dep}；后车到 {rear_eta_arr}\n不越行预计等待：{wait}  预计收益：{saving}\n建议：{rec}\n\n是否允许越行？（前车进入会让线等待，后车走正线通过）",
        "btn_passby_allow": "允许越行",
        "btn_passby_allow_stop": "允许越行（仍停站）",
        "btn_passby_allow_skip": "允许越行（不停站通过）",
        "btn_passby_deny": "不越行",
        "rec_passby_yes": "建议越行",
        "rec_passby_no": "收益不明显",
        "dispatch_msg": "列车 {train_no} 预计到 {station} 将晚点 {late}。\n当前: {now}  计划到达: {sched}\n预计到达: {eta}\n限速: 线路 {v_line:.0f} km/h, ATP {v_atp:.0f} km/h\n建议: {rec}\n\n请选择该区间的处置策略：",
        "btn_dispatch_recover": "追点（加大力度）",
        "btn_dispatch_normal": "正常运行（不追点）",
        "btn_dispatch_keep_paused": "保持暂停",
        "rec_constrained": "速度受 ATP/MA 约束，追点效果可能有限。",
        "rec_can_recover": "若 ATP/MA 允许，追点可减少晚点。",
        "msg_dispatch_set": "已应用调度决策：{train_no} -> {choice}",
        "gb_dispatcher_prompt": "决策中心",
        "dispatch_panel_idle": "当前没有待处理的决策请求。触发调度员决策或越行决策后，请在此处选择处置动作。",
        # 扰动注入（列车级）
        "label_disturbance": "扰动注入",
        "dist_train": "车次",
        "dist_type": "类型",
        "dist_type_speedcap": "限速降级（km/h）",
        "dist_type_extradwell": "异常长停（秒）",
        "btn_dist_apply": "应用",
        "btn_dist_clear": "清除",
        "msg_dist_applied": "已设置扰动：{train_no} -> {desc}",
        "msg_dist_cleared": "已清除扰动：{train_no}",
        "hud_train_cap": "列车限速",
}
}

# ----------------------------- Paper-ready UI extensions -----------------------------
I18N.get("en", {}).update({
    "label_paper_variant": "Paper variant",
    "variant_proposed_eta": "Proposed: ETA pass-by",
    "variant_baseline_no_passby": "Baseline: no pass-by",
    "variant_baseline_sched": "Baseline: sched pass-by",
    "variant_ablation_eta_no_score": "Ablation: ETA no scoring",
    "variant_ablation_single_rear": "Ablation: ETA single rear",
    "chk_export_svg": "Export SVG",
    "chk_export_pdf": "Export PDF",
    "chk_copy_inputs": "Copy inputs to run folder",
    "title_delay_heatmap_arr": "Delay heatmap (arrival)",
    "title_delay_heatmap_dep": "Delay heatmap (departure)",
    # Override: show all artifacts, not only run graphs
    "msg_export_kpi_paths_with_graph": "Exported:\n{csv}\n{json}\n\nArtifacts:\n{graphs}",
})

I18N.get("en", {}).update({
    "group_scenario_base": "Line & profile",
    "group_scenario_limits": "Restrictions & dwell",
    "group_scenario_summary": "Current selection",
    "group_recovery_strategy": "Strategy",
    "group_recovery_forecast": "Forecast export",
    "group_reports_plot": "Plot & raw export",
    "group_reports_export": "Run bundle export",
    "group_reports_options": "Output options",
    "group_disturbance_control": "Disturbance control",
    "msg_pan_hint": "Pan: middle/right drag (or Shift+left-drag)",
    "readable_report_file": "Readable report workbook",
    "sheet_summary": "Summary",
    "sheet_station_events": "Station events",
    "sheet_passby": "Pass-by decisions",
    "sheet_kpi": "KPI overview",
    "sheet_performance": "Performance",
    "sheet_manifest": "Scenario",
    "col_metric": "Metric",
    "col_value": "Value",
})

I18N.get("zh", {}).update({
    "group_scenario_base": "线路与类型",
    "group_scenario_limits": "限速、TSR 与停站",
    "group_scenario_summary": "当前配置摘要",
    "group_recovery_strategy": "恢复策略",
    "group_recovery_forecast": "预测导出",
    "group_reports_plot": "曲线与原始导出",
    "group_reports_export": "运行报表导出",
    "group_reports_options": "导出选项",
    "group_disturbance_control": "扰动控制",
    "msg_pan_hint": "画布平移：中键/右键拖动（或 Shift+左键）",
    "readable_report_file": "阅读版报表工作簿",
    "sheet_prediction_summary": "预测摘要",
    "sheet_station_risk": "关键站风险",
    "sheet_point_risk": "关键点风险",
    "prediction_station_label": "最高风险站",
    "prediction_point_label": "最高风险点",
    "prediction_summary_idle": "预测摘要：--",
    "prediction_summary_none": "无",
    "prediction_level_low": "低",
    "prediction_level_medium": "中",
    "prediction_level_high": "高",
    "sheet_summary": "总表",
    "sheet_station_events": "站点事件",
    "sheet_passby": "越行决策",
    "sheet_kpi": "KPI 概览",
    "sheet_performance": "性能",
    "sheet_manifest": "场景信息",
    "col_metric": "指标",
    "col_value": "数值",
})

I18N.get("zh", {}).update({
    "label_paper_variant": "论文实验方案",
    "variant_proposed_eta": "方案：ETA 动态越行",
    "variant_baseline_no_passby": "基线：不允许越行",
    "variant_baseline_sched": "基线：按计划推断越行",
    "variant_ablation_eta_no_score": "消融：ETA 但不评分",
    "variant_ablation_single_rear": "消融：ETA 单后车",
    "chk_export_svg": "导出 SVG 矢量图",
    "chk_export_pdf": "导出 PDF 矢量图",
    "chk_copy_inputs": "复制输入文件到运行目录",
    "title_delay_heatmap_arr": "晚点传播热力图（到达误差）",
    "title_delay_heatmap_dep": "晚点传播热力图（发车误差）",
    # 覆盖：导出提示里列出所有产物，而不仅是运行图
    "msg_export_kpi_paths_with_graph": "已导出：\n{csv}\n{json}\n\n产物：\n{graphs}",
})

I18N.get("en", {}).update({
    "sheet_prediction_summary": "Prediction summary",
    "sheet_station_risk": "Key-station risk",
    "sheet_point_risk": "Key-point risk",
    "sheet_risk_overview": "Risk overview",
    "sheet_prediction_attribution": "Risk attribution",
    "sheet_prediction_mc_summary": "MC quantiles",
    "prediction_station_label": "Highest-risk station",
    "prediction_point_label": "Highest-risk point",
    "prediction_train_label": "Highest-risk train",
    "prediction_overview_label": "Risk overview",
    "prediction_summary_none": "None",
    "prediction_overview_none": "--",
    "prediction_level_low": "Low",
    "prediction_level_medium": "Medium",
    "prediction_level_high": "High",
    "prediction_overview_fmt": "H(st/pt/tr)={h_st}/{h_pt}/{h_tr}  M={m_st}/{m_pt}/{m_tr}  horizon={horizon} min",
    "title_prediction_station_risk": "Prediction risk by key station",
    "title_prediction_point_risk": "Prediction risk by key point",
    "title_prediction_risk_timeline": "Prediction risk timeline",
    "title_prediction_risk_heatmap": "Prediction station risk heatmap",
})

I18N.get("zh", {}).update({
    "sheet_risk_overview": "风险概览",
    "prediction_train_label": "最高风险列车",
    "prediction_overview_label": "风险概览",
    "prediction_overview_none": "--",
    "prediction_overview_fmt": "高风险(站/点/车)={h_st}/{h_pt}/{h_tr}  中风险={m_st}/{m_pt}/{m_tr}  时域={horizon}分钟",
    "title_prediction_station_risk": "关键站预测风险图",
    "title_prediction_point_risk": "关键点预测风险图",
    "title_prediction_risk_timeline": "预测风险时间线",
    "title_prediction_risk_heatmap": "关键站风险热力图",
})
# Preset display names (CN key -> EN display). Any missing key will fall back to CN.
I18N.get("en", {}).update({
    "app_title": "Lightweight Railway Timetable Execution Simulator v1.0",
    "group_scenario_template": "Scenario templates",
    "label_scenario_template": "Template",
    "btn_apply_template": "Apply template",
    "btn_export_scenario_def": "Save scenario JSON",
    "btn_import_scenario_def": "Load scenario JSON",
    "dlg_save_scenario_definition": "Save scenario definition",
    "dlg_load_scenario_definition": "Load scenario definition",
    "msg_scenario_saved": "Scenario definition saved:\n{path}",
    "msg_scenario_loaded": "Scenario definition loaded:\n{path}",
    "err_scenario_export_failed": "Failed to save scenario definition",
    "err_scenario_import_failed": "Failed to load scenario definition: {err}",
    "scenario_toggle_on": "On",
    "scenario_toggle_off": "Off",
    "scenario_definition_summary": "Template={template} | Dist={script} | Recovery={policy} | Forecast={forecast} | Variant={variant} | MC={mc} | Seed={seed}",
})

I18N.get("zh", {}).update({
    "app_title": "轻量化主线铁路列车仿真（CTCS2+ATO）v0.2.3.3",
    "group_scenario_template": "场景模板",
    "label_scenario_template": "模板",
    "btn_apply_template": "应用模板",
    "btn_export_scenario_def": "保存场景JSON",
    "btn_import_scenario_def": "加载场景JSON",
    "dlg_save_scenario_definition": "保存场景定义",
    "dlg_load_scenario_definition": "加载场景定义",
    "msg_scenario_saved": "场景定义已保存：\n{path}",
    "msg_scenario_loaded": "场景定义已加载：\n{path}",
    "err_scenario_export_failed": "保存场景定义失败",
    "err_scenario_import_failed": "加载场景定义失败：{err}",
    "scenario_toggle_on": "开启",
    "scenario_toggle_off": "关闭",
    "scenario_definition_summary": "模板={template} | 扰动={script} | 恢复={policy} | 预测={forecast} | 变体={variant} | MC={mc} | 种子={seed}",
})

I18N.get("en", {}).update({
    "group_disturbance_script": "Disturbance script",
    "label_disturbance_script": "Script",
    "btn_apply_disturbance_script": "Apply script",
    "btn_export_disturbance_script": "Save script JSON",
    "btn_import_disturbance_script": "Load script JSON",
    "dlg_save_disturbance_script": "Save disturbance script",
    "dlg_load_disturbance_script": "Load disturbance script",
    "msg_disturbance_script_saved": "Disturbance script saved:\n{path}",
    "msg_disturbance_script_loaded": "Disturbance script loaded:\n{path}",
    "err_disturbance_script_export_failed": "Failed to save disturbance script",
    "err_disturbance_script_import_failed": "Failed to load disturbance script: {err}",
    "disturbance_script_summary": "Script={script} | Rules={rules} | TSR={tsr} | Dwell={dwell}",
})

I18N.get("zh", {}).update({
    "group_disturbance_script": "扰动脚本",
    "label_disturbance_script": "脚本",
    "btn_apply_disturbance_script": "应用脚本",
    "btn_export_disturbance_script": "保存脚本JSON",
    "btn_import_disturbance_script": "加载脚本JSON",
    "dlg_save_disturbance_script": "保存扰动脚本",
    "dlg_load_disturbance_script": "加载扰动脚本",
    "msg_disturbance_script_saved": "扰动脚本已保存：\n{path}",
    "msg_disturbance_script_loaded": "扰动脚本已加载：\n{path}",
    "err_disturbance_script_export_failed": "保存扰动脚本失败",
    "err_disturbance_script_import_failed": "加载扰动脚本失败：{err}",
    "disturbance_script_summary": "脚本={script} | 规则={rules} | TSR={tsr} | 停站={dwell}",
})

PRESET_DISPLAY: Dict[str, Dict[str, Dict[str, str]]] = {
    "profile": {
        "市域铁路优先（轻量）": {"en": "Regional railway first (lite)", "zh": "市域铁路优先（轻量）"},
        "普速铁路优先（轻量）": {"en": "Conventional railway first (lite)", "zh": "普速铁路优先（轻量）"},
        "高速铁路优先（轻量）": {"en": "High-speed railway first (lite)", "zh": "高速铁路优先（轻量）"},
    },
    "speed_profile": {
        "默认（全线使用线路限速）": {"en": "Default (line speed limit)", "zh": "默认（全线使用线路限速）"},
        "示例：出站/进站限速": {"en": "Example: depart/arrive limits", "zh": "示例：出站/进站限速"},
    },
    "tsr": {
        "无TSR": {"en": "No TSR", "zh": "无TSR"},
        "主线场景：区间维修限速（07:03-07:25, 2.0-3.0km, 60）": {"en": "Mainline: maintenance TSR (07:03-07:25, 2.0-3.0km, 60)", "zh": "主线场景：区间维修限速（07:03-07:25, 2.0-3.0km, 60）"},
        "主线场景：雨天叠加临时限速（07:03-07:22）": {"en": "Mainline: rain + temporary TSR (07:03-07:22)", "zh": "主线场景：雨天叠加临时限速（07:03-07:22）"},
        "主线场景：能力下降+咽喉保守限速（07:05-07:18）": {"en": "Mainline: capacity drop + throat speed cap (07:05-07:18)", "zh": "主线场景：能力下降+咽喉保守限速（07:05-07:18）"},
    },
    "dwell": {
        "无停站延长": {"en": "No dwell extension", "zh": "无停站延长"},
        "主线场景：关键会让站咽喉冲突（+90秒）": {"en": "Mainline: throat conflict at key passing station (+90s)", "zh": "主线场景：关键会让站咽喉冲突（+90秒）"},
        "主线场景：关键中间站接续失配（+180秒）": {"en": "Mainline: missed connection at key intermediate station (+180s)", "zh": "主线场景：关键中间站接续失配（+180秒）"},
        "次要扰动：随机0-30秒": {"en": "Secondary: random 0-30s", "zh": "次要扰动：随机0-30秒"},
    },
    "line": {
        "默认：两站 5.0km": {"en": "Default: 2 stations, 5.0 km", "zh": "默认：两站 5.0km"},
        "真实：三站两区间 12.0km": {"en": "Real: 3 stations / 12.0 km", "zh": "真实：三站两区间 12.0km"},
        "真实：四站三区间 18.0km": {"en": "Real: 4 stations / 18.0 km", "zh": "真实：四站三区间 18.0km"},
        "自定义（已导入JSON）": {"en": "Custom (JSON imported)", "zh": "自定义（已导入JSON）"},
    },
    "scenario_template": {
        "1. 基线场景": {"en": "1. Baseline scenario", "zh": "1. 基线场景"},
        "2. 市域铁路基础场景": {"en": "2. Regional base scenario", "zh": "2. 市域铁路基础场景"},
        "3. 普速铁路越行场景": {"en": "3. Conventional overtaking scenario", "zh": "3. 普速铁路越行场景"},
        "4. 高速铁路风险场景": {"en": "4. High-speed risk scenario", "zh": "4. 高速铁路风险场景"},
    },
    "disturbance_script": {
        "0. 无扰动脚本": {"en": "0. No disturbance script", "zh": "0. 无扰动脚本"},
        "1. 区间TSR脚本（双窗口）": {"en": "1. Corridor TSR script (dual windows)", "zh": "1. 区间TSR脚本（双窗口）"},
        "2. 会让站停站冲突脚本": {"en": "2. Passing-station dwell conflict script", "zh": "2. 会让站停站冲突脚本"},
        "3. 混合扰动脚本（TSR+接续）": {"en": "3. Mixed disturbance script (TSR + connection)", "zh": "3. 混合扰动脚本（TSR+接续）"},
    },
    "experiment_suite": {
        "1. 策略对比实验": {"en": "1. Strategy comparison suite", "zh": "1. 策略对比实验"},
        "2. 扰动敏感性实验": {"en": "2. Disturbance sensitivity suite", "zh": "2. 扰动敏感性实验"},
        "3. 多Seed稳健性实验": {"en": "3. Multi-seed robustness suite", "zh": "3. 多Seed稳健性实验"},
    }
}

REPORT_FIELD_LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "run_id": "Run ID",
        "train_no": "Train",
        "stop_idx": "Stop index",
        "station_id": "Station ID",
        "station_name": "Station name",
        "arr_plan_s": "Sched arr (s)",
        "arr_plan": "Sched arr",
        "arr_sim_s": "Actual arr (s)",
        "arr_sim": "Actual arr",
        "e_arr_s": "Arr error (s)",
        "dep_plan_s": "Sched dep (s)",
        "dep_plan": "Sched dep",
        "dep_sim_s": "Actual dep (s)",
        "dep_sim": "Actual dep",
        "e_dep_s": "Dep error (s)",
        "dwell_plan_s": "Sched dwell (s)",
        "dwell_sim_s": "Actual dwell (s)",
        "dwell_err_s": "Dwell error (s)",
        "dwell_extra_s": "Extra dwell (s)",
        "sec_plan_s": "Sched section (s)",
        "sec_sim_s": "Actual section (s)",
        "sec_err_s": "Section error (s)",
        "event_semantics": "Event semantics",
        "movement_semantics": "Movement semantics",
        "passby_role": "Pass-by role",
        "passby_skip_stop": "Pass-by skip stop",
        "station_track_role": "Station track role",
        "semantics_source": "Semantics source",
        "has_real_dwell": "Has real dwell",
        "risk_score": "Risk score",
        "risk_level": "Risk level",
        "train_count": "Train count",
        "conflict_count": "Conflict count",
        "top_risk_source": "Top risk source",
        "uncertainty_spread_s": "Uncertainty spread (s)",
        "uncertainty_level": "Uncertainty level",
        "delay_component_s": "Delay component",
        "conflict_component_s": "Conflict component",
        "recovery_component_s": "Recovery component",
        "propagation_component_s": "Propagation component",
        "uncertainty_component_s": "Uncertainty component",
        "dwell_component_s": "Dwell component",
        "object_type": "Object type",
        "object_id": "Object ID",
        "object_name": "Object name",
        "top_component_value": "Top component value",
        "second_component_value": "Second component value",
        "quantile_band_s": "Quantile band (s)",
        "mc_enabled": "MC enabled",
        "mc_sample_count": "MC sample count",
        "point_id": "Point ID",
        "point_type": "Point type",
        "related_trains": "Related trains",
        "predicted_time_window": "Predicted time window",
        "explanation": "Explanation",
        "current_lateness_s": "Current lateness (s)",
        "horizon_end_lateness_s": "Horizon-end lateness (s)",
        "max_lateness_s": "Max lateness (s)",
        "p50_lateness_s": "P50 lateness (s)",
        "p90_lateness_s": "P90 lateness (s)",
        "reset_clock_s": "Reset clock (s)",
        "reset_clock": "Reset clock",
        "railway_profile": "Railway profile",
        "is_origin_stop": "Origin stop",
        "is_terminal_stop": "Terminal stop",
        "event_kind": "Event kind",
        "sim_time_s": "Sim time (s)",
        "sim_time": "Sim time",
        "station_event_seq": "Station event seq",
        "prev_event_kind": "Prev event kind",
        "prev_train_no": "Prev train",
        "delta_from_prev_s": "Gap from prev (s)",
        "decision_time_s": "Decision time (s)",
        "decision_time": "Decision time",
        "station_idx": "Station index",
        "front_train": "Front train",
        "rear_train": "Rear train",
        "candidate_action": "Candidate action",
        "best_action": "Best action",
        "selected_action": "Selected action",
        "applied": "Applied",
        "score_improve_vs_none": "Score improve vs none",
        "total_score": "Total score",
        "term_cost": "Terminal cost",
        "priority_cost": "Priority cost",
        "tp_cost": "Timing-point cost",
        "front_sacrifice_cost": "Front sacrifice cost",
        "headway_cost": "Headway cost",
        "control_cost": "Control cost",
        "front_term_late_s": "Front terminal late (s)",
        "rear_term_late_s": "Rear terminal late (s)",
        "front_down_late_s": "Front downstream late (s)",
        "rear_down_late_s": "Rear downstream late (s)",
        "front_extra_hold_s": "Front extra hold (s)",
        "planned_headway_terminal_s": "Planned terminal headway (s)",
        "pred_headway_terminal_s": "Pred terminal headway (s)",
        "infeasible": "Infeasible",
    },
    "zh": {
        "run_id": "运行编号",
        "train_no": "车次",
        "stop_idx": "停站序号",
        "station_id": "站点ID",
        "station_name": "站名",
        "arr_plan_s": "计划到达秒",
        "arr_plan": "计划到达",
        "arr_sim_s": "实际到达秒",
        "arr_sim": "实际到达",
        "e_arr_s": "到达误差（秒）",
        "dep_plan_s": "计划发车秒",
        "dep_plan": "计划发车",
        "dep_sim_s": "实际发车秒",
        "dep_sim": "实际发车",
        "e_dep_s": "发车误差（秒）",
        "dwell_plan_s": "计划停站（秒）",
        "dwell_sim_s": "实际停站（秒）",
        "dwell_err_s": "停站误差（秒）",
        "dwell_extra_s": "额外停站（秒）",
        "sec_plan_s": "计划区间（秒）",
        "sec_sim_s": "实际区间（秒）",
        "sec_err_s": "区间误差（秒）",
        "event_semantics": "事件语义",
        "movement_semantics": "运行语义",
        "passby_role": "越行角色",
        "passby_skip_stop": "越行是否通过",
        "station_track_role": "站内股道角色",
        "semantics_source": "语义来源",
        "has_real_dwell": "是否真实停站",
        "risk_score": "风险分数",
        "risk_level": "风险等级",
        "train_count": "列车数",
        "conflict_count": "冲突计数",
        "top_risk_source": "主导风险源",
        "uncertainty_spread_s": "不确定性带宽（秒）",
        "uncertainty_level": "不确定性等级",
        "delay_component_s": "延误分量",
        "conflict_component_s": "冲突分量",
        "recovery_component_s": "恢复压力分量",
        "propagation_component_s": "传播分量",
        "uncertainty_component_s": "不确定性分量",
        "dwell_component_s": "停站分量",
        "object_type": "对象类型",
        "object_id": "对象ID",
        "object_name": "对象名称",
        "top_component_value": "首要分量值",
        "second_component_value": "次要分量值",
        "quantile_band_s": "分位带宽（秒）",
        "mc_enabled": "是否启用MC",
        "mc_sample_count": "MC样本数",
        "point_id": "关键点ID",
        "point_type": "关键点类型",
        "related_trains": "关联列车",
        "predicted_time_window": "预测时间窗",
        "explanation": "说明",
        "current_lateness_s": "当前晚点（秒）",
        "horizon_end_lateness_s": "时域末晚点（秒）",
        "max_lateness_s": "最大晚点（秒）",
        "p50_lateness_s": "P50晚点（秒）",
        "p90_lateness_s": "P90晚点（秒）",
        "reset_clock_s": "重置时刻（秒）",
        "reset_clock": "重置时刻",
        "railway_profile": "铁路类型",
        "is_origin_stop": "是否始发站",
        "is_terminal_stop": "是否终到站",
        "event_kind": "事件类型",
        "sim_time_s": "事件时刻秒",
        "sim_time": "事件时刻",
        "station_event_seq": "站内事件序号",
        "prev_event_kind": "前一事件类型",
        "prev_train_no": "前一列车",
        "delta_from_prev_s": "与前一事件间隔（秒）",
        "decision_time_s": "决策时刻秒",
        "decision_time": "决策时刻",
        "station_idx": "站序",
        "front_train": "前车",
        "rear_train": "后车",
        "candidate_action": "候选动作",
        "best_action": "最优动作",
        "selected_action": "选中动作",
        "applied": "是否执行",
        "score_improve_vs_none": "相对不越行收益",
        "total_score": "总评分",
        "term_cost": "终点代价",
        "priority_cost": "优先级代价",
        "tp_cost": "时点代价",
        "front_sacrifice_cost": "前车牺牲代价",
        "headway_cost": "间隔代价",
        "control_cost": "控制代价",
        "front_term_late_s": "前车终点晚点（秒）",
        "rear_term_late_s": "后车终点晚点（秒）",
        "front_down_late_s": "前车下游晚点（秒）",
        "rear_down_late_s": "后车下游晚点（秒）",
        "front_extra_hold_s": "前车额外等待（秒）",
        "planned_headway_terminal_s": "计划终点间隔（秒）",
        "pred_headway_terminal_s": "预测终点间隔（秒）",
        "infeasible": "是否不可行",
    },
}

REPORT_FIELD_LABELS.get("en", {}).update({
    "station_index": "Station index",
    "km": "KM",
    "passing_tracks": "Passing tracks",
    "passby_mode": "Pass-by mode",
    "avg_lateness_s": "Avg lateness (s)",
    "delay_risk_s": "Delay risk (s)",
    "conflict_risk_score": "Conflict risk score",
    "recovery_failure_risk": "Recovery-failure risk",
    "propagation_risk_score": "Propagation risk score",
    "impacted_trains": "Impacted trains",
    "eta_window_start": "ETA window start",
    "eta_window_end": "ETA window end",
    "line_km": "Line km",
    "point_order": "Point order",
    "risk_type": "Risk type",
    "horizon_min": "Horizon (min)",
    "high_risk_station_count": "High-risk stations",
    "medium_risk_station_count": "Medium-risk stations",
    "high_risk_point_count": "High-risk points",
    "medium_risk_point_count": "Medium-risk points",
    "high_risk_train_count": "High-risk trains",
    "medium_risk_train_count": "Medium-risk trains",
    "top_train_no": "Top-risk train",
    "top_train_risk_score": "Top-train risk score",
    "top_station_id": "Top-risk station ID",
    "top_station_name": "Top-risk station",
    "top_station_risk_score": "Top-station risk score",
    "top_point_id": "Top-risk point",
    "top_point_risk_score": "Top-point risk score",
    "active_trains": "Active trains",
    "pending_trains": "Pending trains",
})

REPORT_FIELD_LABELS.get("zh", {}).update({
    "station_index": "站序索引",
    "km": "公里标",
    "passing_tracks": "越行股道数",
    "passby_mode": "越行模式",
    "avg_lateness_s": "平均晚点（秒）",
    "delay_risk_s": "晚点风险（秒）",
    "conflict_risk_score": "冲突风险分数",
    "recovery_failure_risk": "恢复失败风险",
    "propagation_risk_score": "传播风险分数",
    "impacted_trains": "受影响列车",
    "eta_window_start": "预测窗开始",
    "eta_window_end": "预测窗结束",
    "line_km": "线路公里标",
    "point_order": "关键点顺序",
    "risk_type": "风险类型",
    "horizon_min": "预测时域（分钟）",
    "high_risk_station_count": "高风险站数",
    "medium_risk_station_count": "中风险站数",
    "high_risk_point_count": "高风险点数",
    "medium_risk_point_count": "中风险点数",
    "high_risk_train_count": "高风险车次数",
    "medium_risk_train_count": "中风险车次数",
    "top_train_no": "最高风险列车",
    "top_train_risk_score": "最高列车风险分数",
    "top_station_id": "最高风险站ID",
    "top_station_name": "最高风险站",
    "top_station_risk_score": "最高站风险分数",
    "top_point_id": "最高风险点",
    "top_point_risk_score": "最高点风险分数",
    "active_trains": "在线列车数",
    "pending_trains": "待发列车数",
})

# ----------------------------- 工具函数 -----------------------------

def pick_cn_font_mpl(prefer: Optional[str] = None) -> Optional[str]:
    """Pick and register a CJK-capable font family for matplotlib exports.

    Qt can render Chinese with its own font fallback, but matplotlib/PDF/SVG export
    needs an explicit CJK font.  This helper first tries common family names, then
    registers common font files on Windows/macOS/Linux.  SVG text is converted to
    paths in ensure_mpl_style(), so paper/export viewers will not show square boxes
    when the viewer machine lacks the same font.
    """
    candidates = []
    if prefer:
        candidates.append(str(prefer))
    candidates += [
        "Microsoft YaHei", "微软雅黑", "Microsoft JhengHei",
        "SimHei", "黑体", "SimSun", "宋体",
        "PingFang SC", "Heiti SC", "STHeiti",
        "Noto Sans CJK SC", "Noto Sans CJK JP", "Noto Sans SC",
        "Source Han Sans SC", "Source Han Serif SC", "思源黑体",
        "WenQuanYi Micro Hei", "WenQuanYi Zen Hei",
        "Arial Unicode MS",
    ]
    for name in candidates:
        try:
            font_manager.findfont(FontProperties(family=name), fallback_to_default=False)
            return name
        except Exception:
            continue

    font_paths = [
        # Windows
        r"C:/Windows/Fonts/msyh.ttc", r"C:/Windows/Fonts/msyh.ttf",
        r"C:/Windows/Fonts/simhei.ttf", r"C:/Windows/Fonts/simsun.ttc",
        r"C:/Windows/Fonts/msyhbd.ttc",
        # macOS
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
        # Linux / common conda images
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/adobe-source-han-sans/SourceHanSansSC-Regular.otf",
    ]
    for fp in font_paths:
        try:
            if os.path.exists(fp):
                font_manager.fontManager.addfont(fp)
                name = FontProperties(fname=fp).get_name()
                if name:
                    return str(name)
        except Exception:
            continue
    return None

def ensure_mpl_style(prefer_cn_font: Optional[str] = None):
    """One-time matplotlib rcParams setup: CJK font + export-safe vector text."""
    try:
        if bool(_MPL_STYLE_STATE.get("configured", False)):
            return
    except Exception:
        pass

    font_name = pick_cn_font_mpl(prefer_cn_font)
    try:
        if font_name:
            plt.rcParams["font.family"] = "sans-serif"
            plt.rcParams["font.sans-serif"] = [font_name, "DejaVu Sans", "Arial Unicode MS", "Arial"]
        else:
            plt.rcParams["font.family"] = "sans-serif"
            plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]
        plt.rcParams["axes.unicode_minus"] = False
        # Embed TrueType fonts in vector outputs.
        plt.rcParams["pdf.fonttype"] = 42
        plt.rcParams["ps.fonttype"] = 42
        # Convert SVG text to paths to avoid square-box Chinese on machines without the font.
        plt.rcParams["svg.fonttype"] = "path"
    except Exception:
        pass

    try:
        _MPL_STYLE_STATE["configured"] = True
        _MPL_STYLE_STATE["font_name"] = font_name
    except Exception:
        pass

class ExportCancelled(Exception):
    pass

def km_post(km: float) -> str:
    m = int(round(km * 1000.0))
    k = m // 1000
    r = m % 1000
    return f"K{k}+{r:03d}"

def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x

def _excel_time_to_seconds(v) -> Optional[int]:
    if v is None or v == "":
        return None

    if isinstance(v, datetime):
        t = v.time()
        return t.hour * 3600 + t.minute * 60 + t.second
    if isinstance(v, dtime):
        return v.hour * 3600 + v.minute * 60 + v.second

    if isinstance(v, (int, float)):
        if 0 <= float(v) < 1.0:
            total = float(v) * 24.0 * 3600.0
            return int(round(total))
        if float(v) >= 1.0:
            frac = float(v) - math.floor(float(v))
            if 0 <= frac < 1.0:
                return int(round(frac * 24.0 * 3600.0))
        return None

    if isinstance(v, str):
        s = v.strip()
        if not s:
            return None
        parts = s.split(":")
        if len(parts) not in (2, 3):
            return None
        try:
            hh = int(parts[0])
            mm = int(parts[1])
            ss = int(parts[2]) if len(parts) == 3 else 0
            if hh < 0 or hh > 47 or mm < 0 or mm > 59 or ss < 0 or ss > 59:
                return None
            return hh * 3600 + mm * 60 + ss
        except ValueError:
            return None

    return None

# ----------------------------- 时刻表解析 -----------------------------

@dataclass(frozen=True)
class StopPlan:
    """时刻表中的单站到发计划（单位：仿真时钟秒）。"""
    station: str
    arr_sched_s: Optional[int]
    dep_sched_s: Optional[int]

@dataclass
class TrainPlan:
    """一列车的多站计划。dep_sched_s/arr_sched_s 为首发/终到的汇总值，便于排序与显示。"""
    train_no: str
    stops: List[StopPlan]
    dep_sched_s: int
    arr_sched_s: int
    dep_actual_s: int = 0
    spawned: bool = False

# ----------------------------- Timetable health check (pre-validation) -----------------------------

@dataclass
class TimetableIssue:
    severity: str  # "FAIL" | "WARN" | "INFO"
    code: str
    train_no: str
    where: str
    msg_key: str
    msg_params: Dict[str, object] = field(default_factory=dict)

@dataclass
class TimetableCheckReport:
    status: str  # "PASS" | "WARN" | "FAIL"
    issues: List[TimetableIssue]

    @property
    def n_fail(self) -> int:
        return sum(1 for it in self.issues if str(it.severity).upper() == "FAIL")

    @property
    def n_warn(self) -> int:
        return sum(1 for it in self.issues if str(it.severity).upper() == "WARN")

    @property
    def n_total(self) -> int:
        return len(self.issues)

@dataclass
class StationDef:
    """线路车站定义：用于未来扩展多站多区间。

    km 为线路绝对里程（km），建议单调递增。

    y_offset 为**渲染层**的纵向偏移（世界坐标像素），用于把车站/轨道画成非水平折线。
    - 仿真内核仍以 km 为 1D 位置，不引入几何曲线长度参与动力学；
    - 因此该字段不会影响仿真结果，仅影响显示。

    passing_tracks / passby_mode / station_role 用于主线铁路化表达：
    - passing_tracks：股道数近似（0=自动，首终站强制 1，中间站默认 2）；
    - passby_mode：auto | none | meet | overtake，区分“有会让能力”与“可组织越行”；
    - station_role：auto | terminal | intermediate | junction，当前主要服务于显示与规则收束。
    """
    station_id: str
    name: str
    km: float
    y_offset: float = 0.0
    passing_tracks: int = 0  # 0=auto: intermediate stations default 2; endpoints forced 1
    passby_mode: str = "auto"
    station_role: str = "auto"

@dataclass(frozen=True)
class RailwayProfilePreset:
    code: str
    line_speed_limit_kmh: float
    min_dispatch_headway_s: int
    dwell_base_s: int
    forecast_horizon_min: int
    forecast_reset_period_s: int
    passby_hold_max_s: int
    passby_approach_km: float
    passby_eta_min_saving_s: int
    catchup_alpha: float
    catchup_late_threshold_s: int
    speed_restriction_lookahead_km: float
    passby_score_priority_E: float
    passby_score_priority_S: float
    passby_score_priority_L: float

RAILWAY_PROFILE_PRESETS: Dict[str, RailwayProfilePreset] = {
    "市域铁路优先（轻量）": RailwayProfilePreset(
        code="regional",
        line_speed_limit_kmh=140.0,
        min_dispatch_headway_s=180,
        dwell_base_s=30,
        forecast_horizon_min=25,
        forecast_reset_period_s=60,
        passby_hold_max_s=180,
        passby_approach_km=1.8,
        passby_eta_min_saving_s=60,
        catchup_alpha=0.70,
        catchup_late_threshold_s=10,
        speed_restriction_lookahead_km=2.0,
        passby_score_priority_E=3.0,
        passby_score_priority_S=2.0,
        passby_score_priority_L=1.0,
    ),
    "普速铁路优先（轻量）": RailwayProfilePreset(
        code="conventional",
        line_speed_limit_kmh=120.0,
        min_dispatch_headway_s=420,
        dwell_base_s=45,
        forecast_horizon_min=45,
        forecast_reset_period_s=90,
        passby_hold_max_s=420,
        passby_approach_km=2.8,
        passby_eta_min_saving_s=120,
        catchup_alpha=0.55,
        catchup_late_threshold_s=20,
        speed_restriction_lookahead_km=3.2,
        passby_score_priority_E=4.0,
        passby_score_priority_S=2.5,
        passby_score_priority_L=1.0,
    ),
    "高速铁路优先（轻量）": RailwayProfilePreset(
        code="highspeed",
        line_speed_limit_kmh=300.0,
        min_dispatch_headway_s=240,
        dwell_base_s=90,
        forecast_horizon_min=45,
        forecast_reset_period_s=60,
        passby_hold_max_s=240,
        passby_approach_km=4.0,
        passby_eta_min_saving_s=90,
        catchup_alpha=0.40,
        catchup_late_threshold_s=15,
        speed_restriction_lookahead_km=4.0,
        passby_score_priority_E=4.5,
        passby_score_priority_S=2.5,
        passby_score_priority_L=1.0,
    ),
}

# ----------------------------- Track geometry projection -----------------------------

class TrackGeometry(ABC):
    """Map one-dimensional railway mileage to two-dimensional world coordinates.

    More complex infrastructure representations, such as edge-plus-offset graphs or
    multi-track station layouts, can be supported by replacing this adapter without
    changing the simulation kernel.
    """

    @abstractmethod
    def project_km(self, km: float) -> Tuple[float, float]:
        raise NotImplementedError

    @abstractmethod
    def station_xy(self, st: StationDef) -> Tuple[float, float]:
        raise NotImplementedError

    @abstractmethod
    def polyline_points(self) -> List[Tuple[float, float]]:
        raise NotImplementedError

class TrackGeometryKMPolyline(TrackGeometry):
    """把 1D 里程 km 映射到 2D 世界坐标 (x,y) 的轻量投影器。

    设计目标：
    - 仍以 km 为仿真内核坐标（轻量、可控）；
    - 仅在渲染时，将 km 参数化到由车站点连成的折线（polyline）上；
    - 未来扩展到复杂路网时，可替换为 edge+s 的投影实现，而不影响仿真内核与 UI 其它逻辑。
    """

    def __init__(self, stations: List[StationDef], km_to_world_x_fn, base_y: float):
        self.base_y = float(base_y)
        # stations 需按 km 单调排序
        self.stations = list(stations)
        self.kms = [float(s.km) for s in self.stations]
        self.pts = [(float(km_to_world_x_fn(s.km)), float(base_y) + float(getattr(s, "y_offset", 0.0) or 0.0)) for s in
                    self.stations]

    def project_km(self, km: float) -> Tuple[float, float]:
        if not self.stations:
            return (0.0, self.base_y)

        k = float(km)
        if k <= self.kms[0]:
            return self.pts[0]
        if k >= self.kms[-1]:
            return self.pts[-1]

        # 二分查找所属区间 [i, i+1]
        import bisect
        i = bisect.bisect_right(self.kms, k) - 1
        i = int(clamp(i, 0, len(self.kms) - 2))

        k0, k1 = self.kms[i], self.kms[i + 1]
        (x0, y0), (x1, y1) = self.pts[i], self.pts[i + 1]
        if abs(k1 - k0) < 1e-9:
            return (x0, y0)
        t = clamp((k - k0) / (k1 - k0), 0.0, 1.0)
        return (x0 + t * (x1 - x0), y0 + t * (y1 - y0))

    def station_xy(self, st: StationDef) -> Tuple[float, float]:
        return self.project_km(float(st.km))

    def polyline_points(self) -> List[Tuple[float, float]]:
        return list(self.pts)

@dataclass
class CameraState:
    view_scale: float = 1.0
    off_x: float = 0.0
    off_y: float = 0.0

@dataclass
class WorldItemState:
    kind: str
    data: Dict[str, Any]
    style: Dict[str, Any] = field(default_factory=dict)
    tags: Tuple[str, ...] = ("world",)

@dataclass
class TrainRenderState:
    canvas_id: int
    head_world_xy: Tuple[float, float]
    tail_world_xy: Tuple[float, float]
    visual_state: str = ""
    track_slot: str = "MAIN"
    is_follow_target: bool = False

@dataclass
class HudState:
    text: str = ""
    visible: bool = False
    anchor_train_canvas_id: Optional[int] = None

@dataclass
class HitResult:
    kind: str = "none"
    canvas_id: Optional[int] = None
    ref: Any = None

@dataclass
class SceneSnapshot:
    world_items: List[WorldItemState] = field(default_factory=list)
    train_items: List[TrainRenderState] = field(default_factory=list)
    time_text: str = ""
    hud: Optional[HudState] = None
    hud_visible: bool = False

class RendererAdapter(ABC):
    """Renderer adapter interface.

    The UI builds CameraState and SceneSnapshot objects, while concrete renderers own
    the static world layer, train layer, time label, HUD, and hit testing. Additional
    renderers can be added without changing simulation logic.
    """

    @abstractmethod
    def clear_world(self):
        raise NotImplementedError

    @abstractmethod
    def build_world(self, scene: SceneSnapshot, camera: CameraState):
        raise NotImplementedError

    @abstractmethod
    def render_world(self, camera: CameraState):
        raise NotImplementedError

    @abstractmethod
    def render_scene(self, scene: SceneSnapshot, camera: CameraState, is_follow_view: bool = False):
        raise NotImplementedError

    @abstractmethod
    def world_to_screen_xy(self, camera: CameraState, xw: float, yw: float) -> Tuple[float, float]:
        raise NotImplementedError

    @abstractmethod
    def set_time_text(self, text: str):
        raise NotImplementedError

    @abstractmethod
    def set_hud_visible(self, visible: bool):
        raise NotImplementedError

    @abstractmethod
    def set_hud_state(self, hud: Optional[HudState], visible: bool = True):
        raise NotImplementedError

    @abstractmethod
    def place_hud_avoid_item(self, canvas_id: Optional[int]):
        raise NotImplementedError

    @abstractmethod
    def create_train_item(self) -> int:
        raise NotImplementedError

    @abstractmethod
    def render_train(self, state: TrainRenderState, camera: CameraState, is_follow_view: bool = False):
        raise NotImplementedError

    @abstractmethod
    def hit_test_train(self, x: float, y: float, train_item_to_ref: Dict[int, Any]) -> HitResult:
        raise NotImplementedError

# Tk / Panorama legacy classes moved out of core.py in v0.6.4.0.
# 保留在 railqt.legacy_panorama 中，以便继续推进 Qt-only 去 Tk 化。

# ----------------------------- 线路预设（UI 可选） -----------------------------
# 说明：
# - 线路预设用于在 UI 中快速选择“两站/多站”线路配置。
# - 当前版本仍以“起点站→终点站”运行（中间站仅作为标记显示），后续引入停站状态机后可升级为逐站停靠。
LINE_PRESET_PRESETS: Dict[str, List[StationDef]] = {
    "默认：两站 5.0km": [
        StationDef(station_id="A", name="A站（左）", km=0.0, passing_tracks=1, passby_mode="none", station_role="terminal"),
        StationDef(station_id="B", name="B站（右）", km=5.0, passing_tracks=1, passby_mode="none", station_role="terminal"),
    ],
    "真实：三站两区间 12.0km": [
        StationDef(station_id="A", name="A站（左）", km=0.0, y_offset=0.0, passing_tracks=1, passby_mode="none", station_role="terminal"),
        StationDef(station_id="M", name="M站（中）", km=6.0, y_offset=-40.0, passing_tracks=2, passby_mode="overtake", station_role="intermediate"),
        StationDef(station_id="B", name="B站（右）", km=12.0, y_offset=10.0, passing_tracks=1, passby_mode="none", station_role="terminal"),
    ],
    "真实：四站三区间 18.0km": [
        StationDef(station_id="A", name="A站（左）", km=0.0, y_offset=0.0, passing_tracks=1, passby_mode="none", station_role="terminal"),
        StationDef(station_id="S1", name="S1站", km=6.0, y_offset=-30.0, passing_tracks=2, passby_mode="overtake", station_role="intermediate"),
        StationDef(station_id="S2", name="S2站", km=12.0, y_offset=30.0, passing_tracks=2, passby_mode="overtake", station_role="intermediate"),
        StationDef(station_id="B", name="B站（右）", km=18.0, y_offset=0.0, passing_tracks=1, passby_mode="none", station_role="terminal"),
    ],
    "自定义（已导入JSON）": [],  # 占位：通过 UI“导入线路JSON”加载
}

# Backward-compat alias (older code expects LINE_PRESETS)
LINE_PRESETS = LINE_PRESET_PRESETS

QT_DEFAULT_LINE_PRESET = (
    "默认：两站 5.0km" if "默认：两站 5.0km" in LINE_PRESET_PRESETS
    else (list(LINE_PRESET_PRESETS.keys())[0] if LINE_PRESET_PRESETS else "")
)

def qt_default_line_preset() -> str:
    return str(QT_DEFAULT_LINE_PRESET or (list(LINE_PRESET_PRESETS.keys())[0] if LINE_PRESET_PRESETS else ""))

@dataclass(frozen=True)
class ScenarioTemplatePreset:
    template_key: str
    railway_profile: str
    line_preset: str
    speed_profile_preset: str
    tsr_scenario: str
    dwell_scenario: str
    recovery_policy: str
    forecast_enabled: bool
    export_mc: bool = False
    export_mc_n: int = 0
    paper_variant: str = "proposed_eta"
    notes: str = ""
    tags: List[str] = field(default_factory=list)
    disturbance_script: str = "0. 无扰动脚本"

SCENARIO_TEMPLATE_PRESETS: Dict[str, ScenarioTemplatePreset] = {
    "1. 基线场景": ScenarioTemplatePreset(
        template_key="1. 基线场景",
        railway_profile="市域铁路优先（轻量）",
        line_preset="默认：两站 5.0km",
        speed_profile_preset="默认（全线使用线路限速）",
        tsr_scenario="无TSR",
        dwell_scenario="无停站延长",
        recovery_policy="auto",
        forecast_enabled=False,
        export_mc=False,
        export_mc_n=0,
        paper_variant="proposed_eta",
        notes="最小两站基线场景，适合检查基础动力学、KPI 与导出链路。",
        tags=["baseline", "lite", "two_station"],
    ),
    "2. 市域铁路基础场景": ScenarioTemplatePreset(
        template_key="2. 市域铁路基础场景",
        railway_profile="市域铁路优先（轻量）",
        line_preset="真实：三站两区间 12.0km",
        speed_profile_preset="示例：出站/进站限速",
        tsr_scenario="无TSR",
        dwell_scenario="无停站延长",
        recovery_policy="auto",
        forecast_enabled=True,
        export_mc=False,
        export_mc_n=0,
        paper_variant="proposed_eta",
        notes="用于三站两区间主线化基础实验，默认开启滚动预测。",
        tags=["regional", "prediction", "base"],
    ),
    "3. 普速铁路越行场景": ScenarioTemplatePreset(
        template_key="3. 普速铁路越行场景",
        railway_profile="普速铁路优先（轻量）",
        line_preset="真实：四站三区间 18.0km",
        speed_profile_preset="示例：出站/进站限速",
        tsr_scenario="主线场景：能力下降+咽喉保守限速（07:05-07:18）",
        dwell_scenario="主线场景：关键会让站咽喉冲突（+90秒）",
        recovery_policy="advisory",
        forecast_enabled=True,
        export_mc=True,
        export_mc_n=60,
        paper_variant="proposed_eta",
        notes="用于检验会让/越行与调度员决策链路的标准化场景。",
        tags=["conventional", "passby", "dispatcher"],
    ),
    "4. 高速铁路风险场景": ScenarioTemplatePreset(
        template_key="4. 高速铁路风险场景",
        railway_profile="高速铁路优先（轻量）",
        line_preset="真实：四站三区间 18.0km",
        speed_profile_preset="默认（全线使用线路限速）",
        tsr_scenario="主线场景：雨天叠加临时限速（07:03-07:22）",
        dwell_scenario="无停站延长",
        recovery_policy="auto",
        forecast_enabled=True,
        export_mc=True,
        export_mc_n=100,
        paper_variant="proposed_eta",
        notes="用于高铁口径下的风险输出、MC 区间与论文图件实验。",
        tags=["highspeed", "risk", "mc"],
    ),
}

@dataclass(frozen=True)
class DisturbanceScriptRule:
    rule_id: str
    rule_type: str  # tsr | dwell
    t_start_s: int
    t_end_s: int
    x_from_km: float = 0.0
    x_to_km: float = 0.0
    station_key: str = ""
    value: float = 0.0
    reason: str = ""
    note: str = ""
    enabled: bool = True

    def is_time_active(self, sim_clock_s: int) -> bool:
        return bool(self.enabled) and int(self.t_start_s) <= int(sim_clock_s) <= int(self.t_end_s)

    def covers_km(self, x_km: float) -> bool:
        return float(self.x_from_km) <= float(x_km) < float(self.x_to_km)

    def matches_station(self, station_key: str) -> bool:
        return str(self.station_key).strip() == str(station_key).strip()

    def to_payload(self) -> dict:
        return {
            "rule_id": str(self.rule_id),
            "rule_type": str(self.rule_type),
            "t_start_s": int(self.t_start_s),
            "t_end_s": int(self.t_end_s),
            "x_from_km": float(self.x_from_km),
            "x_to_km": float(self.x_to_km),
            "station_key": str(self.station_key),
            "value": float(self.value),
            "reason": str(self.reason),
            "note": str(self.note),
            "enabled": bool(self.enabled),
        }

    @staticmethod
    def from_payload(obj: Any) -> Optional["DisturbanceScriptRule"]:
        if not isinstance(obj, dict):
            return None
        rule_type = str(obj.get("rule_type") or obj.get("type") or "").strip().lower()
        if rule_type not in ("tsr", "dwell"):
            return None
        try:
            return DisturbanceScriptRule(
                rule_id=str(obj.get("rule_id") or f"rule_{random.randint(1000,9999)}"),
                rule_type=rule_type,
                t_start_s=int(obj.get("t_start_s", 0) or 0),
                t_end_s=int(obj.get("t_end_s", 0) or 0),
                x_from_km=float(obj.get("x_from_km", 0.0) or 0.0),
                x_to_km=float(obj.get("x_to_km", 0.0) or 0.0),
                station_key=str(obj.get("station_key", "") or ""),
                value=float(obj.get("value", 0.0) or 0.0),
                reason=str(obj.get("reason", "") or ""),
                note=str(obj.get("note", "") or ""),
                enabled=bool(obj.get("enabled", True)),
            )
        except Exception:
            return None

@dataclass(frozen=True)
class DisturbanceScriptPreset:
    script_key: str
    rules: List[DisturbanceScriptRule] = field(default_factory=list)
    notes: str = ""
    tags: List[str] = field(default_factory=list)
    min_station_count: int = 2
    requires_intermediate_station: bool = False
    requires_passing_station: bool = False
    min_line_length_km: float = 0.0

DISTURBANCE_SCRIPT_PRESETS: Dict[str, DisturbanceScriptPreset] = {
    "0. 无扰动脚本": DisturbanceScriptPreset(
        script_key="0. 无扰动脚本",
        rules=[],
        notes="不叠加额外扰动脚本；仅保留既有 TSR/停站预设与手工扰动注入。",
        tags=["baseline", "none"],
    ),
    "1. 区间TSR脚本（双窗口）": DisturbanceScriptPreset(
        script_key="1. 区间TSR脚本（双窗口）",
        rules=[
            DisturbanceScriptRule("p32_tsr_1", "tsr", 25440, 26160, 2.2, 3.4, value=65.0, reason="脚本TSR：区间维修窗口A"),
            DisturbanceScriptRule("p32_tsr_2", "tsr", 25920, 26520, 4.6, 5.8, value=45.0, reason="脚本TSR：区间维修窗口B"),
        ],
        notes="用于验证时间窗+空间窗形式的区间脚本扰动，以及扰动审计输出。",
        tags=["tsr", "window", "audit"],
        min_station_count=2,
        min_line_length_km=5.8,
    ),
    "2. 会让站停站冲突脚本": DisturbanceScriptPreset(
        script_key="2. 会让站停站冲突脚本",
        rules=[
            DisturbanceScriptRule("p32_dwell_1", "dwell", 28800, 30000, station_key="__PRIMARY_PASSING_STATION__", value=120.0, reason="脚本停站：关键会让站咽喉冲突"),
        ],
        notes="用于验证基于车站+时间窗的停站延长脚本。",
        tags=["dwell", "passing_station", "audit"],
        min_station_count=3,
        requires_intermediate_station=True,
        requires_passing_station=True,
    ),
    "3. 混合扰动脚本（TSR+接续）": DisturbanceScriptPreset(
        script_key="3. 混合扰动脚本（TSR+接续）",
        rules=[
            DisturbanceScriptRule("p32_mix_tsr", "tsr", 25560, 26340, 5.6, 6.6, value=35.0, reason="脚本TSR：咽喉保守放行"),
            DisturbanceScriptRule("p32_mix_dwell", "dwell", 28800, 30300, station_key="__PRIMARY_INTERMEDIATE_STATION__", value=180.0, reason="脚本停站：关键中间站接续失配"),
        ],
        notes="用于验证混合型脚本扰动在同一场景下的叠加与审计输出。",
        tags=["mixed", "tsr", "dwell"],
        min_station_count=3,
        requires_intermediate_station=True,
        min_line_length_km=6.6,
    ),
}

@dataclass(frozen=True)
class ExperimentSuitePreset:
    suite_key: str
    scenario_template: str
    disturbance_scripts: List[str] = field(default_factory=list)
    paper_variants: List[str] = field(default_factory=list)
    recovery_policies: List[str] = field(default_factory=list)
    seed_offsets: List[int] = field(default_factory=lambda: [0])
    forecast_enabled: Optional[bool] = None
    export_mc: Optional[bool] = None
    export_mc_n: Optional[int] = None
    notes: str = ""
    tags: List[str] = field(default_factory=list)

EXPERIMENT_SUITE_PRESETS: Dict[str, ExperimentSuitePreset] = {
    "1. 策略对比实验": ExperimentSuitePreset(
        suite_key="1. 策略对比实验",
        scenario_template="3. 普速铁路越行场景",
        disturbance_scripts=["0. 无扰动脚本"],
        paper_variants=["proposed_eta", "baseline_no_passby", "baseline_sched", "ablation_eta_no_score", "ablation_single_rear"],
        recovery_policies=["auto"],
        seed_offsets=[0],
        notes="围绕同一越行场景对 proposed / baseline / ablation 进行标准化策略对比。",
        tags=["strategy", "compare", "paper"],
    ),
    "2. 扰动敏感性实验": ExperimentSuitePreset(
        suite_key="2. 扰动敏感性实验",
        scenario_template="3. 普速铁路越行场景",
        disturbance_scripts=["0. 无扰动脚本", "1. 区间TSR脚本（双窗口）", "2. 会让站停站冲突脚本", "3. 混合扰动脚本（TSR+接续）"],
        paper_variants=["proposed_eta"],
        recovery_policies=["auto", "none"],
        seed_offsets=[0],
        notes="用于检验在不同扰动脚本与恢复口径下的主线铁路实验敏感性。",
        tags=["disturbance", "sensitivity", "batch"],
    ),
    "3. 多Seed稳健性实验": ExperimentSuitePreset(
        suite_key="3. 多Seed稳健性实验",
        scenario_template="2. 市域铁路基础场景",
        disturbance_scripts=["0. 无扰动脚本", "1. 区间TSR脚本（双窗口）"],
        paper_variants=["proposed_eta"],
        recovery_policies=["auto"],
        seed_offsets=[0, 1, 2],
        forecast_enabled=True,
        export_mc=False,
        export_mc_n=0,
        notes="固定场景下做多 seed 轻量重复实验，用于稳健性与离散扰动口径检查。",
        tags=["seed", "robustness", "lite"],
    ),
}

PRESET_CN_ALIASES: Dict[str, Dict[str, str]] = {
    "scenario_template": {
        "默认场景": "1. 基线场景",
        "default scenario": "1. 基线场景",
        "市域铁路基础场景": "2. 市域铁路基础场景",
        "regional base scenario": "2. 市域铁路基础场景",
        "普速铁路越行场景": "3. 普速铁路越行场景",
        "conventional overtaking scenario": "3. 普速铁路越行场景",
        "高速铁路风险场景": "4. 高速铁路风险场景",
        "high-speed risk scenario": "4. 高速铁路风险场景",
    },
    "disturbance_script": {
        "无扰动脚本": "0. 无扰动脚本",
        "no disturbance script": "0. 无扰动脚本",
        "区间TSR脚本（双窗口）": "1. 区间TSR脚本（双窗口）",
        "corridor TSR script (dual windows)": "1. 区间TSR脚本（双窗口）",
        "会让站停站冲突脚本": "2. 会让站停站冲突脚本",
        "passing-station dwell conflict script": "2. 会让站停站冲突脚本",
        "混合扰动脚本（TSR+接续）": "3. 混合扰动脚本（TSR+接续）",
        "mixed disturbance script (TSR + connection)": "3. 混合扰动脚本（TSR+接续）",
    },
    "experiment_suite": {
        "策略对比实验": "1. 策略对比实验",
        "strategy comparison suite": "1. 策略对比实验",
        "扰动敏感性实验": "2. 扰动敏感性实验",
        "disturbance sensitivity suite": "2. 扰动敏感性实验",
        "多Seed稳健性实验": "3. 多Seed稳健性实验",
        "multi-seed robustness suite": "3. 多Seed稳健性实验",
    },
}

def load_timetable_xlsx(path: str) -> List[TrainPlan]:
    """
    读取 Excel 时刻表，支持“多站逐行”格式：
    列：车次 | 车站 | 到达时间 | 发车时间
    - 同一车次可出现多行，表示依次经过/停靠的车站
    - 起点站可只填发车；终点站可只填到达；中间站建议到发均填
    - 时间支持：Excel time/datetime、"HH:MM"、"HH:MM:SS"、以及 Excel 小数（天的小数）
    返回：按首站发车时间排序的 TrainPlan 列表
    """
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb.active

    def _to_sec(v) -> Optional[int]:
        if v is None or v == "":
            return None
        if isinstance(v, datetime):
            tt = v.time()
            return int(tt.hour) * 3600 + int(tt.minute) * 60 + int(tt.second)
        if isinstance(v, dtime):
            return int(v.hour) * 3600 + int(v.minute) * 60 + int(v.second)
        if isinstance(v, (int, float)):
            # Excel time is typically "days as float"; keep only fractional part
            x = float(v)
            frac = x - math.floor(x)
            if frac < 0:
                frac = 0.0
            sec = int(round(frac * 24 * 3600))
            sec = int(sec % (24 * 3600))
            return sec
        if isinstance(v, str):
            s = v.strip()
            if not s:
                return None
            # 允许 "2026-01-01 08:00:00" 这种形式
            for fmt in ("%H:%M:%S", "%H:%M", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S", "%Y-%m-%d %H:%M",
                        "%Y/%m/%d %H:%M"):
                try:
                    dt = datetime.strptime(s, fmt)
                    return int(dt.hour) * 3600 + int(dt.minute) * 60 + int(dt.second)
                except Exception:
                    pass
            return None
        return None

    # 1) 识别表头行与列映射
    header_row = None
    header_map: Dict[str, int] = {}
    wanted = {
        "车次": ["车次", "车次号", "车次（含字母）"],
        "车站": ["车站", "站名"],
        "到达": ["到达时间", "到达", "到达时刻"],
        "发车": ["发车时间", "发车", "开车时间", "开车"],
    }
    for r in range(1, min(ws.max_row, 60) + 1):
        row_vals = [ws.cell(r, c).value for c in range(1, min(ws.max_column, 40) + 1)]
        if not any(row_vals):
            continue
        norm = [str(v).strip() if v is not None else "" for v in row_vals]
        tmp = {}
        for key, aliases in wanted.items():
            for i, t in enumerate(norm, start=1):
                if t in aliases:
                    tmp[key] = i
                    break
        if len(tmp) >= 2 and ("车次" in tmp) and ("车站" in tmp):
            header_row = r
            header_map = tmp
            break

    if header_row is None:
        raise ValueError("未能识别表头。需要至少包含：车次、车站（到达/发车可任选其一）。")

    col_train = header_map.get("车次")
    col_station = header_map.get("车站")
    col_arr = header_map.get("到达")
    col_dep = header_map.get("发车")

    # 2) 按车次聚合多站行
    by_train: Dict[str, List[Tuple[str, Optional[int], Optional[int]]]] = {}
    for r in range(header_row + 1, ws.max_row + 1):
        train_no = ws.cell(r, col_train).value if col_train else None
        station = ws.cell(r, col_station).value if col_station else None
        if train_no is None or station is None:
            continue
        train_no = str(train_no).strip()
        station = str(station).strip()
        if not train_no or not station:
            continue

        arr_v = ws.cell(r, col_arr).value if col_arr else None
        dep_v = ws.cell(r, col_dep).value if col_dep else None
        arr_s = _to_sec(arr_v)
        dep_s = _to_sec(dep_v)

        if arr_s is None and dep_s is None:
            continue

        by_train.setdefault(train_no, []).append((station, arr_s, dep_s))

    plans: List[TrainPlan] = []

    # 3) 将“日内秒”展开为“单调递增的绝对秒”（支持跨日回绕）
    for train_no, rows in by_train.items():
        if not rows:
            continue

        stops: List[StopPlan] = []
        day_offset = 0
        prev_abs: Optional[int] = None

        for station, arr_s, dep_s in rows:
            arr_abs = None
            dep_abs = None

            if arr_s is not None:
                arr_abs = int(arr_s) + day_offset * 24 * 3600
                if prev_abs is not None and arr_abs < prev_abs:
                    while arr_abs < prev_abs:
                        day_offset += 1
                        arr_abs = int(arr_s) + day_offset * 24 * 3600
                prev_abs = arr_abs

            if dep_s is not None:
                dep_abs = int(dep_s) + day_offset * 24 * 3600
                if prev_abs is not None and dep_abs < prev_abs:
                    while dep_abs < prev_abs:
                        day_offset += 1
                        dep_abs = int(dep_s) + day_offset * 24 * 3600
                prev_abs = dep_abs

            stops.append(StopPlan(station=station, arr_sched_s=arr_abs, dep_sched_s=dep_abs))

        dep_candidates = [s.dep_sched_s for s in stops if s.dep_sched_s is not None]
        arr_candidates = [s.arr_sched_s for s in stops if s.arr_sched_s is not None]
        if not dep_candidates or not arr_candidates:
            # 需要至少一个发车与一个到达，才能跑完整段
            continue

        dep_sched = int(dep_candidates[0])
        arr_sched = int(arr_candidates[-1])
        if arr_sched < dep_sched:
            arr_sched = dep_sched

        plans.append(TrainPlan(train_no=train_no, stops=stops, dep_sched_s=dep_sched, arr_sched_s=arr_sched))

    plans.sort(key=lambda p: p.dep_sched_s)
    return plans

def _collect_plan_station_keys(plans: List[TrainPlan]) -> List[str]:
    keys: List[str] = []
    seen: set = set()
    for plan in list(plans or []):
        for sp in list(getattr(plan, "stops", []) or []):
            key = str(getattr(sp, "station", "") or "").strip()
            if not key or key in seen:
                continue
            seen.add(key)
            keys.append(key)
    return keys

def _line_preset_station_keys(preset_name: str) -> set:
    out: set = set()
    for st in list(LINE_PRESET_PRESETS.get(str(preset_name)) or []):
        sid = str(getattr(st, "station_id", "") or "").strip()
        sname = str(getattr(st, "name", "") or "").strip()
        if sid:
            out.add(sid)
        if sname:
            out.add(sname)
    return out

def infer_line_preset_from_plans(plans: List[TrainPlan], *, prefer_current: Optional[str] = None) -> Optional[str]:
    station_keys = _collect_plan_station_keys(plans)
    if not station_keys:
        return None

    matches: List[Tuple[int, int, str]] = []
    for preset_name, stations in LINE_PRESET_PRESETS.items():
        if str(preset_name) == "自定义（已导入JSON）":
            continue
        preset_keys = _line_preset_station_keys(str(preset_name))
        if preset_keys and all(key in preset_keys for key in station_keys):
            matches.append((len(stations), len(preset_keys), str(preset_name)))

    if not matches:
        return None

    matches.sort(key=lambda x: (x[0], x[1], x[2]))
    if prefer_current:
        for _, _, preset_name in matches:
            if str(preset_name) == str(prefer_current):
                return str(preset_name)
    return str(matches[0][2])

def summarize_timetable_report(report: Optional[Any], *, max_items: int = 3) -> str:
    if report is None:
        return ""
    try:
        issues = list(getattr(report, "issues", []) or [])
    except Exception:
        issues = []
    if not issues:
        return ""

    parts: List[str] = []
    for it in issues[:max_items]:
        sev = str(getattr(it, "severity", "") or "").upper()
        code = str(getattr(it, "code", "") or "")
        train_no = str(getattr(it, "train_no", "") or "")
        where = str(getattr(it, "where", "") or "")
        snippet = code
        if train_no:
            snippet += f"[{train_no}]"
        if where:
            snippet += f"@{where}"
        if sev:
            snippet = f"{sev}:{snippet}"
        parts.append(snippet)
    extra = max(0, len(issues) - len(parts))
    summary = "; ".join(parts)
    if extra > 0:
        summary += f"; 另有{extra}项"
    return summary

def unknown_station_keys_from_report(report: Optional[Any]) -> List[str]:
    out: List[str] = []
    seen: set = set()
    if report is None:
        return out
    try:
        issues = list(getattr(report, "issues", []) or [])
    except Exception:
        issues = []
    for it in issues:
        if str(getattr(it, "code", "") or "") != "UNKNOWN_STATION":
            continue
        where = str(getattr(it, "where", "") or "").strip()
        if where and where not in seen:
            seen.add(where)
            out.append(where)
    return out

TIMETABLE_NONFATAL_FAIL_CODES = {"RUN_TOO_SHORT"}
TIMETABLE_AUTOFIXABLE_CODES = {"HEADWAY_SHORT", "DWELL_SHORT", "RUN_TOO_SHORT"}
TIMETABLE_CANCELLED_SENTINEL = "__TIMETABLE_LOAD_CANCELLED__"

def timetable_issue_is_fatal(issue: Optional[Any]) -> bool:
    if issue is None:
        return False
    sev = str(getattr(issue, "severity", "") or "").upper()
    code = str(getattr(issue, "code", "") or "")
    if sev != "FAIL":
        return False
    return code not in TIMETABLE_NONFATAL_FAIL_CODES

def timetable_report_has_fatal_issues(report: Optional[Any]) -> bool:
    if report is None:
        return False
    try:
        issues = list(getattr(report, "issues", []) or [])
    except Exception:
        issues = []
    return any(timetable_issue_is_fatal(it) for it in issues)

def timetable_report_has_autofixable_issues(report: Optional[Any]) -> bool:
    if report is None:
        return False
    try:
        issues = list(getattr(report, "issues", []) or [])
    except Exception:
        issues = []
    return any(str(getattr(it, "code", "") or "") in TIMETABLE_AUTOFIXABLE_CODES for it in issues)

def timetable_report_issue_counts(report: Optional[Any]) -> Dict[str, int]:
    out = {"fatal": 0, "nonfatal_fail": 0, "warn": 0, "autofixable": 0}
    if report is None:
        return out
    try:
        issues = list(getattr(report, "issues", []) or [])
    except Exception:
        issues = []
    for it in issues:
        sev = str(getattr(it, "severity", "") or "").upper()
        code = str(getattr(it, "code", "") or "")
        if timetable_issue_is_fatal(it):
            out["fatal"] += 1
        elif sev == "FAIL":
            out["nonfatal_fail"] += 1
        elif sev == "WARN":
            out["warn"] += 1
        if code in TIMETABLE_AUTOFIXABLE_CODES:
            out["autofixable"] += 1
    return out

def format_timetable_report_details(report: Optional[Any], *, max_items: Optional[int] = None) -> str:
    if report is None:
        return ""
    try:
        issues = list(getattr(report, "issues", []) or [])
    except Exception:
        issues = []
    if max_items is not None:
        issues = issues[:max(0, int(max_items))]
    lines: List[str] = []
    for it in issues:
        sev = str(getattr(it, "severity", "") or "").upper()
        code = str(getattr(it, "code", "") or "")
        train_no = str(getattr(it, "train_no", "") or "")
        where = str(getattr(it, "where", "") or "")
        line = sev or "ISSUE"
        if code:
            line += f":{code}"
        if train_no:
            line += f" [{train_no}]"
        if where:
            line += f" @ {where}"
        lines.append(line)
    return "\n".join(lines)

def _clone_stopplan(sp: StopPlan, *, arr_sched_s: Optional[int] = None, dep_sched_s: Optional[int] = None) -> StopPlan:
    return StopPlan(
        station=str(getattr(sp, "station", "") or ""),
        arr_sched_s=getattr(sp, "arr_sched_s", None) if arr_sched_s is None else int(arr_sched_s),
        dep_sched_s=getattr(sp, "dep_sched_s", None) if dep_sched_s is None else int(dep_sched_s),
    )

def clone_train_plans(plans: List[TrainPlan]) -> List[TrainPlan]:
    out: List[TrainPlan] = []
    for p in list(plans or []):
        stops = [
            StopPlan(
                station=str(getattr(sp, "station", "") or ""),
                arr_sched_s=(None if getattr(sp, "arr_sched_s", None) is None else int(getattr(sp, "arr_sched_s", 0))),
                dep_sched_s=(None if getattr(sp, "dep_sched_s", None) is None else int(getattr(sp, "dep_sched_s", 0))),
            )
            for sp in list(getattr(p, "stops", []) or [])
        ]
        out.append(
            TrainPlan(
                train_no=str(getattr(p, "train_no", "") or ""),
                stops=stops,
                dep_sched_s=int(getattr(p, "dep_sched_s", 0) or 0),
                arr_sched_s=int(getattr(p, "arr_sched_s", 0) or 0),
                dep_actual_s=int(getattr(p, "dep_actual_s", 0) or 0),
                spawned=bool(getattr(p, "spawned", False)),
            )
        )
    return out

def _update_train_plan_summary(plan: TrainPlan):
    stops = list(getattr(plan, "stops", []) or [])
    if not stops:
        return
    first = stops[0]
    last = stops[-1]
    dep0 = getattr(first, "dep_sched_s", None)
    arr0 = getattr(first, "arr_sched_s", None)
    arrn = getattr(last, "arr_sched_s", None)
    depn = getattr(last, "dep_sched_s", None)
    plan.dep_sched_s = int(dep0 if dep0 is not None else (arr0 if arr0 is not None else 0))
    plan.arr_sched_s = int(arrn if arrn is not None else (depn if depn is not None else plan.dep_sched_s))

def _shift_plan_from_index(stops: List[StopPlan], idx: int, delta_s: int, *, shift_arr_of_idx: bool = True, shift_dep_of_idx: bool = True) -> List[StopPlan]:
    delta_s = int(delta_s or 0)
    if delta_s <= 0:
        return list(stops)
    out = list(stops)
    for j in range(max(0, int(idx)), len(out)):
        sp = out[j]
        arr = getattr(sp, "arr_sched_s", None)
        dep = getattr(sp, "dep_sched_s", None)
        if arr is not None and (j > idx or shift_arr_of_idx):
            arr = int(arr) + delta_s
        if dep is not None and (j > idx or shift_dep_of_idx):
            dep = int(dep) + delta_s
        out[j] = StopPlan(station=str(getattr(sp, "station", "") or ""), arr_sched_s=arr, dep_sched_s=dep)
    return out

def _shift_entire_plan(plan: TrainPlan, delta_s: int):
    plan.stops = _shift_plan_from_index(list(getattr(plan, "stops", []) or []), 0, int(delta_s or 0), shift_arr_of_idx=True, shift_dep_of_idx=True)
    _update_train_plan_summary(plan)

def autofix_timetable_plans(
    plans: List[TrainPlan],
    *,
    station_key_to_idx: Dict[str, int],
    stations: List[Any],
    min_headway_s: int = 180,
    min_dwell_s: int = 20,
    run_margin_s: int = 10,
    vmax_kmh: float = 120.0,
    a_accel_ms2: float = 0.8,
    a_brake_ms2: float = 0.6,
    brake_delay_s: float = 0.0,
) -> Tuple[List[TrainPlan], List[str]]:
    fixed = clone_train_plans(plans)
    notes: List[str] = []

    # 1) dwell / run-time fixes within each train
    for plan in fixed:
        stops = list(getattr(plan, "stops", []) or [])
        if len(stops) < 1:
            continue

        # dwell short -> extend departure and shift downstream times
        for i, sp in enumerate(list(stops)):
            arr = getattr(sp, "arr_sched_s", None)
            dep = getattr(sp, "dep_sched_s", None)
            if arr is None or dep is None:
                continue
            dwell = int(dep) - int(arr)
            if dwell < int(min_dwell_s):
                delta = int(min_dwell_s) - int(dwell)
                stops = _shift_plan_from_index(stops, i, delta, shift_arr_of_idx=False, shift_dep_of_idx=True)
                notes.append(f"DWELL_SHORT[{plan.train_no}]@{getattr(sp, 'station', '')} +{delta}s")

        # run too short -> shift downstream arrival/departure together
        for i in range(len(stops) - 1):
            s0 = stops[i]
            s1 = stops[i + 1]
            dep0 = getattr(s0, "dep_sched_s", None)
            arr1 = getattr(s1, "arr_sched_s", None)
            if dep0 is None or arr1 is None:
                continue
            from_key = str(getattr(s0, "station", "") or "").strip()
            to_key = str(getattr(s1, "station", "") or "").strip()
            idx0 = station_key_to_idx.get(from_key)
            idx1 = station_key_to_idx.get(to_key)
            if idx0 is None or idx1 is None:
                continue
            try:
                km0 = float(getattr(stations[int(idx0)], "km", 0.0) or 0.0)
                km1 = float(getattr(stations[int(idx1)], "km", 0.0) or 0.0)
            except Exception:
                continue
            dist_m = abs(km1 - km0) * 1000.0
            t_min = theoretical_min_run_time_s(
                dist_m=dist_m,
                vmax_kmh=vmax_kmh,
                a_accel_ms2=a_accel_ms2,
                a_brake_ms2=a_brake_ms2,
                brake_delay_s=brake_delay_s,
            )
            required = int(math.ceil(float(t_min) + float(run_margin_s)))
            t_run = int(arr1) - int(dep0)
            if t_run < required:
                delta = int(required) - int(t_run)
                stops = _shift_plan_from_index(stops, i + 1, delta, shift_arr_of_idx=True, shift_dep_of_idx=True)
                notes.append(f"RUN_TOO_SHORT[{plan.train_no}]@{from_key}->{to_key} +{delta}s")

        plan.stops = list(stops)
        _update_train_plan_summary(plan)

    # 2) origin headway fixes (minimum forward shift on later train)
    by_origin: Dict[str, List[TrainPlan]] = {}
    for plan in fixed:
        stops = list(getattr(plan, "stops", []) or [])
        if not stops:
            continue
        origin = str(getattr(stops[0], "station", "") or "").strip()
        by_origin.setdefault(origin, []).append(plan)

    for origin, plist in by_origin.items():
        plist.sort(key=lambda p: int(getattr(p, "dep_sched_s", 0) or 0))
        prev_dep: Optional[int] = None
        prev_train = ""
        for plan in plist:
            dep = int(getattr(plan, "dep_sched_s", 0) or 0)
            if prev_dep is not None and dep - prev_dep < int(min_headway_s):
                delta = int(min_headway_s) - (dep - prev_dep)
                _shift_entire_plan(plan, delta)
                dep = int(getattr(plan, "dep_sched_s", 0) or 0)
                notes.append(f"HEADWAY_SHORT[{prev_train},{plan.train_no}]@{origin} +{delta}s")
            prev_dep = dep
            prev_train = str(getattr(plan, "train_no", "") or "")

    fixed.sort(key=lambda p: (int(getattr(p, "dep_sched_s", 0) or 0), str(getattr(p, "train_no", "") or "")))
    return fixed, notes

def qt_timetable_dialog_texts(lang: str) -> Dict[str, str]:
    if str(lang) == 'zh':
        return {
            'title': '时刻表体检',
            'fatal_main': '发现致命结构问题，必须先修正后才能加载。',
            'fatal_info': '这类问题通常包括未知站名、站序错误、时间逆序、缺少关键到发时刻等。',
            'nonfatal_main': '发现时刻表问题。对于运行性过紧问题，你可以原样继续加载，或选择自动修复后加载。',
            'nonfatal_info': '自动修复只处理机械性问题：发车间隔过短、停站时间过短、区间运行时间过短。',
            'counts': 'FAIL={n_fail}  WARN={n_warn}  致命={fatal}  可自动修复={autofixable}',
            'btn_continue': '继续加载',
            'btn_autofix': '自动修复后加载',
            'btn_cancel': '取消',
            'cancelled': '已取消加载时刻表。',
            'loaded_warn': '已加载 {base} · {n} trains · WARN={n_warn}',
            'loaded_fixed': '已加载 {base} · {n} trains · 自动修复 {n_fix} 项',
            'loaded_fixed_warn': '已加载 {base} · {n} trains · 自动修复 {n_fix} 项 · WARN={n_warn}',
            'read_failed': '读取时刻表失败：{exc}',
            'no_usable_plans': '时刻表中未读取到可用列车计划。',
            'auto_line_matched': ' · 已自动匹配线路：{line}',
            'line_station_mismatch': '时刻表检查失败：FAIL={n_fail} WARN={n_warn}。当前线路与时刻表站点不匹配（未知站：{unknowns}）。建议先切换到“{matched_line}”后再加载。',
            'fatal_need_fix': '时刻表检查失败：FAIL={n_fail} WARN={n_warn}。请先修正致命结构问题。{example}',
            'autofix_failed': '自动修复失败：{exc}',
            'fatal_after_autofix': '自动修复后仍存在致命结构问题：FAIL={n_fail} WARN={n_warn}。{example}',
            'backend_unavailable': '后端 SimulationEngine 不可用。',
            'loaded_ok': '已加载 {base} · {n} trains{extra}',
            'load_failed': '加载时刻表失败。',
            'warning_title': '加载时刻表',
            'file_dialog_title': '选择时刻表 Excel',
        }
    return {
        'title': 'Timetable check',
        'fatal_main': 'Fatal structural timetable issues were found and must be fixed before loading.',
        'fatal_info': 'These usually include unknown stations, stop-order errors, reverse time order, or missing key arrival/departure times.',
        'nonfatal_main': 'Timetable issues were found. For tight-operability issues, you can continue loading as-is or choose auto-fix before loading.',
        'nonfatal_info': 'Auto-fix only handles mechanical issues: short origin headway, short dwell, and short segment runtime.',
        'counts': 'FAIL={n_fail}  WARN={n_warn}  Fatal={fatal}  Auto-fixable={autofixable}',
        'btn_continue': 'Continue loading',
        'btn_autofix': 'Auto-fix and load',
        'btn_cancel': 'Cancel',
        'cancelled': 'Timetable loading cancelled.',
        'loaded_warn': 'Loaded {base} · {n} trains · WARN={n_warn}',
        'loaded_fixed': 'Loaded {base} · {n} trains · auto-fixed {n_fix} items',
        'loaded_fixed_warn': 'Loaded {base} · {n} trains · auto-fixed {n_fix} items · WARN={n_warn}',
        'read_failed': 'Failed to read timetable: {exc}',
        'no_usable_plans': 'No usable train plans were read from the timetable.',
        'auto_line_matched': ' · auto-matched line: {line}',
        'line_station_mismatch': 'Timetable check failed: FAIL={n_fail} WARN={n_warn}. Current line does not match timetable stations (unknown stations: {unknowns}). Switch to "{matched_line}" and try again.',
        'fatal_need_fix': 'Timetable check failed: FAIL={n_fail} WARN={n_warn}. Please fix fatal structural issues first.{example}',
        'autofix_failed': 'Auto-fix failed: {exc}',
        'fatal_after_autofix': 'Fatal structural issues remain after auto-fix: FAIL={n_fail} WARN={n_warn}.{example}',
        'backend_unavailable': 'SimulationEngine backend is unavailable.',
        'loaded_ok': 'Loaded {base} · {n} trains{extra}',
        'load_failed': 'Failed to load timetable.',
        'warning_title': 'Load timetable',
        'file_dialog_title': 'Choose timetable Excel file',
    }

QT_TIMETABLE_ISSUE_LABELS = {
    'en': {
        'ISSUE': 'ISSUE',
        'FAIL': 'FAIL',
        'WARN': 'WARN',
        'UNKNOWN_STATION': 'Unknown station',
        'STATION_ORDER': 'Invalid station order',
        'TIME_NONINCREASING': 'Non-increasing time order',
        'MISSING_TIME': 'Missing required time',
        'HEADWAY_SHORT': 'Origin headway too short',
        'DWELL_SHORT': 'Dwell time too short',
        'RUN_TOO_SHORT': 'Segment runtime too short',
        'UNKNOWN': 'Unknown issue',
    },
    'zh': {
        'ISSUE': '问题',
        'FAIL': '失败',
        'WARN': '警告',
        'UNKNOWN_STATION': '未知站名',
        'STATION_ORDER': '站序错误',
        'TIME_NONINCREASING': '时间未递增',
        'MISSING_TIME': '缺少关键时刻',
        'HEADWAY_SHORT': '始发间隔过短',
        'DWELL_SHORT': '停站时间过短',
        'RUN_TOO_SHORT': '区间运行时间过短',
        'UNKNOWN': '未知问题',
    },
}

def qt_language_code_from_context(parent: Optional[Any] = None) -> str:
    if parent is not None:
        try:
            code = getattr(parent, 'qt_lang_code', None)
            if code in ('zh', 'en'):
                return str(code)
        except Exception:
            pass
        try:
            win = parent.window() if hasattr(parent, 'window') else None
            code = getattr(win, 'qt_lang_code', None)
            if code in ('zh', 'en'):
                return str(code)
        except Exception:
            pass
    if not PYSIDE6_AVAILABLE:
        return 'en'
    try:
        app = QApplication.instance()
        win = app.activeWindow() if app is not None else None
        code = getattr(win, 'qt_lang_code', 'en') if win is not None else 'en'
        return 'zh' if str(code) == 'zh' else 'en'
    except Exception:
        return 'en'

def qt_active_language_code() -> str:
    return qt_language_code_from_context(None)

def qt_localize_timetable_detail_text(report: Optional[Any], lang: str, *, max_items: Optional[int] = None) -> str:
    if report is None:
        return ''
    try:
        issues = list(getattr(report, 'issues', []) or [])
    except Exception:
        issues = []
    if max_items is not None:
        issues = issues[:max(0, int(max_items))]
    tx = QT_TIMETABLE_ISSUE_LABELS['zh' if str(lang) == 'zh' else 'en']
    lines: List[str] = []
    for it in issues:
        sev_raw = str(getattr(it, 'severity', '') or '').upper() or 'ISSUE'
        code_raw = str(getattr(it, 'code', '') or '')
        train_no = str(getattr(it, 'train_no', '') or '')
        where = str(getattr(it, 'where', '') or '')
        sev = tx.get(sev_raw, sev_raw)
        code_label = tx.get(code_raw, code_raw or tx.get('UNKNOWN', 'Unknown'))
        if str(lang) == 'zh':
            line = f'{sev}：{code_label}'
            if code_raw and code_label != code_raw:
                line += f' ({code_raw})'
            if train_no:
                line += f' [{train_no}]'
            if where:
                line += f' @ {where}'
        else:
            line = sev
            if code_label:
                line += f': {code_label}'
            if code_raw and code_label != code_raw:
                line += f' ({code_raw})'
            if train_no:
                line += f' [{train_no}]'
            if where:
                line += f' @ {where}'
        lines.append(line)
    return "\n".join(lines)

def qt_prompt_timetable_load_decision(report: Optional[Any], *, parent: Optional[Any] = None, detail_text: str = '', lang: Optional[str] = None) -> str:
    lang = 'zh' if str(lang or qt_language_code_from_context(parent)) == 'zh' else 'en'
    tx = qt_timetable_dialog_texts(lang)
    counts = timetable_report_issue_counts(report)
    box = QMessageBox(parent)
    box.setWindowTitle(tx['title'])
    fatal = counts['fatal'] > 0
    box.setIcon(QMessageBox.Critical if fatal else QMessageBox.Warning)
    box.setText(tx['fatal_main'] if fatal else tx['nonfatal_main'])
    info = (tx['fatal_info'] if fatal else tx['nonfatal_info']) + "\n" + tx['counts'].format(
        n_fail=int(getattr(report, 'n_fail', 0) or 0),
        n_warn=int(getattr(report, 'n_warn', 0) or 0),
        fatal=counts['fatal'],
        autofixable=counts['autofixable'],
    )
    box.setInformativeText(info)
    localized_detail = detail_text or qt_localize_timetable_detail_text(report, lang)
    if localized_detail:
        box.setDetailedText(localized_detail)
    if fatal:
        box.addButton(tx['btn_cancel'], QMessageBox.RejectRole)
        box.exec()
        return 'cancel'
    continue_btn = box.addButton(tx['btn_continue'], QMessageBox.AcceptRole)
    autofix_btn = None
    if counts['autofixable'] > 0:
        autofix_btn = box.addButton(tx['btn_autofix'], QMessageBox.ActionRole)
    box.addButton(tx['btn_cancel'], QMessageBox.RejectRole)
    box.setDefaultButton(continue_btn)
    box.exec()
    clicked = box.clickedButton()
    if clicked is autofix_btn:
        return 'autofix'
    if clicked is continue_btn:
        return 'continue'
    return 'cancel'

# ----------------------------- 控制/监督参数 -----------------------------

@dataclass
class SignallingConfig:
    # 主线铁路轻量默认口径：具体值由“铁路类型”配置覆盖
    min_dispatch_headway_s: int = 180

    # Timetable check thresholds (pre-validation)
    tt_check_min_dwell_s: int = 20
    tt_check_run_margin_s: int = 10  # allow small slack above theoretical minimum (s)
    tt_check_avg_speed_warn_ratio: float = 1.05  # warn if v_avg > ratio * vmax

    # Dispatcher-in-the-loop (Advisory) prompt thresholds
    dispatcher_prompt_threshold_s: int = 60
    dispatcher_prompt_cooldown_s: int = 120
    # CTCS2 风格离散授权：虚拟分区 + 授权刷新周期
    # Pass-by (overtake) at intermediate stations with passing tracks
    enable_passby: bool = True
    passby_hold_max_s: int = 300
    passby_clearance_km: float = 0.05
    passby_approach_km: float = 1.5  # km: decision window before station
    passby_commit_km: float = 0.0  # km: optional hard commit point; <=0 means derive lightweight default from approach window
    restricted_approach_enable: bool = True
    restricted_hold_margin_km: float = 0.20  # station-outside hold point when MAIN is occupied and no pass-by is approved
    restricted_soft_approach_enable: bool = True
    restricted_soft_trigger_km: float = 0.0  # <=0 means derive a lightweight early-slowdown window
    restricted_soft_buffer_s: int = 5  # small release buffer when pacing behind an occupied MAIN
    restricted_soft_risk_buffer_s: int = 120  # early-warning tolerance: start conservative pacing before hard conflict
    passby_prompt_cooldown_s: int = 120
    passby_sched_lead_s: int = 60
    # Pass-by trigger mode: 'eta' (default) uses real-time ETA prediction; 'sched' uses timetable downstream comparison.
    passby_trigger_mode: str = "eta"  # eta | sched
    # Paper experiment variant label (for manifest / reproducibility)
    paper_variant: str = "proposed_eta"  # proposed_eta | baseline_no_passby | baseline_sched

    # UI scheduling
    ui_fps: int = 30

    # Paper-oriented exports
    export_svg_graphs: bool = True
    export_pdf_graphs: bool = True
    copy_inputs_to_run_dir: bool = False

    passby_eta_min_saving_s: int = 60
    passby_eta_route_set_margin_s: int = 20
    passby_eta_need_front_first_margin_s: int = 10
    passby_eta_rear_horizon_km: float = 1.5  # rear must be within this distance to the station to avoid too-early prompts

    passby_use_scoring: bool = True
    passby_score_min_improve: float = 20.0
    passby_score_front_sacrifice_max_s: int = 240
    passby_score_tp_miss_penalty: float = 120.0
    passby_score_headway_weight: float = 0.20
    passby_score_front_sacrifice_weight: float = 0.90
    passby_score_control_penalty_stop: float = 10.0
    passby_score_control_penalty_skip: float = 25.0
    passby_score_priority_E: float = 3.0
    passby_score_priority_S: float = 2.0
    passby_score_priority_L: float = 1.0
    # Dispatcher-grade pass-by filters. A pass-by is not proposed when the rear
    # train would arrive too late, when it would not actually wait without
    # pass-by, or when the front train would need excessive extra holding.
    passby_decision_max_extra_hold_s: int = 90
    passby_decision_min_saved_wait_s: int = 20
    passby_decision_rear_late_tolerance_s: int = 30
    # After the extra-hold deadline, keep the yield train in LOOP briefly if
    # the rear train is already very close to the station. This avoids cancelling
    # a valid pass-by seconds before the rear clears the station.
    passby_timeout_grace_s: int = 30
    passby_timeout_grace_km: float = 0.20
    passby_multi_rear_depth: int = 3
    passby_chain_release_grace_s: int = 20
    passby_chain_priority_bonus: float = 40.0

    virtual_block_len_m: int = 300
    authority_update_period_s: float = 1.5

    # Line parameters.
    line_speed_limit_kmh: float = 120.0

    # Train length and moving-authority safety margin.
    train_length_m: float = 200.0
    safety_margin_m: float = 150.0

    # Braking capability and ATP delay assumptions.
    a_service_ms2: float = 0.6
    a_emergency_ms2: float = 0.8
    t_brake_delay_emergency_s: float = 2.0

    # ATO 控制（轻量参数）
    ato_kp: float = 0.25
    ato_deadband_kmh: float = 0.5
    ato_coast_band_kmh: float = 2.0
    coast_decel_kmhps: float = 0.3

    # 轻量化“阻力/平滑”与终停 creep 参数（用于减少锯齿与低速卡滞）
    rolling_resistance_kmhps: float = 0.05  # 小阻力等效减速度（km/h/s），用于在低速/贴目标时让速度自然衰减
    ato_cmd_tau_s: float = 2.0  # ATO 目标速度一阶滤波时间常数（s），0 表示不滤波
    ato_jerk_kmhps2: float = 2.0  # ATO 加速度变化率上限（km/h/s^2），用于抑制“牵引/惰行/制动”频繁切换

    creep_dist_m: float = 15.0  # 距离目标点小于该值进入 creep-to-stop 末端控制（m）
    creep_a_ms2: float = 0.30  # creep 末端控制采用的等效舒适减速度（m/s^2），越小越“柔”
    creep_vmax_kmh: float = 12.0  # creep 区域最大目标速度（km/h），避免末端过快
    creep_hold_decel_kmhps: float = 0.30  # creep 区域内，当 dv 很小仍施加的最小减速度（km/h/s）

    stop_margin_km: float = 0.02
    stop_speed_epsilon_kmh: float = 0.05

    # 牵引能力（轻量设定）
    a_accel_ms2: float = 0.8

    # 轻量“按表追点”参数
    # late_gain：当明显晚点/时间紧时，允许把巡航目标推向更接近限速（仍不超过限速，仍受ATP裁剪）
    late_gain: float = 0.08
    # min_cruise_kmh：避免为了“等点”把巡航目标降得过低导致跑不动（可按需调整或置0）
    min_cruise_kmh: float = 10.0

    # catchup_late_threshold_s：当预测/ETA 晚点超过该阈值时，ATO 会更积极追点（仍不超过限速，仍受ATP裁剪）
    catchup_late_threshold_s: int = 10
    # catchup_max_boost：追点最大加成（乘性增益上限），避免过猛
    catchup_max_boost: float = 0.50
    # catchup_use_forecast：优先使用滚动预测输出的 lateness 作为追点信号（没有预测则退化为 ETA 缓存）
    catchup_use_forecast: bool = True

    # catchup_alpha：有效时间法系数（0~1）。值越大，晚点越多时越积极追点。
    catchup_alpha: float = 0.70
    # catchup_tmin_s：有效时间最小值，避免极端情况下除零/过猛冲刺
    catchup_tmin_s: int = 10
    # catchup_deadband_kmh：追点模式下临时死区（更小→更灵敏），None 表示不覆盖
    catchup_deadband_kmh: float = 0.20
    # catchup_min_dv_kmh：追点模式下最小“目标-当前”速度差，避免被死区吃掉（km/h）
    catchup_min_dv_kmh: float = 0.80
    # ato_vneed_buffer_kmh：追点模式下对 v_need 的小幅正偏置（km/h），用于提升控制可解释性
    ato_vneed_buffer_kmh: float = 0.30

    forecast_eval_enabled: bool = True
    # 导出时的蒙特卡洛样本数（用于 P50/P90 曲线与图表）；0 表示不启用 MC 导出
    forecast_mc_samples_export: int = 50
    # 运行过程中（每次 reset）是否做 MC（会增加计算量）；0 表示仅做确定性预测
    forecast_mc_samples_live: int = 0
    # 线路分段限速（可选）：若为空，则全线使用 line_speed_limit_kmh
    # - 以里程区间 [x_from_km, x_to_km) 表示
    speed_profile: List["SpeedSegment"] = field(default_factory=list)

    # 临时限速 TSR（可选）：按仿真时钟秒生效
    # - 用于故障/环境/维修扰动：在 [t_start_s, t_end_s] ∩ [x_from_km, x_to_km) 内限速降至 v_limit_kmh
    tsr_events: List["TSREvent"] = field(default_factory=list)

    # 限速下降前瞻距离（km）：用于在进入更低限速段前提前制动，避免“到点才硬裁剪”造成短距离超速
    speed_restriction_lookahead_km: float = 2.0

    # 停站基础时间（无计划发车时刻时的最小停站；秒）
    dwell_base_s: int = 25
    # 停站延长事件（L0）：在时间窗与站点匹配时，额外增加停站时间
    dwell_events: List["DwellEvent"] = field(default_factory=list)
    # 停站随机延长上限（L1）：每次停站额外增加 uniform(0, dwell_rand_max_s)
    dwell_rand_max_s: int = 0
    # dwell_uncertainty_mode:
    #   - "deterministic": 不启用统计不确定性（仅 L0 事件 + 可选 legacy uniform）
    #   - "global": 全线共用一组 extra_s 分布
    #   - "station_timeband": 按 (station_id × timeband) 使用 extra_s 分布
    dwell_uncertainty_mode: str = "deterministic"
    # timeband 划分：AM(7-9), PM(17-19), OFF(其他)
    dwell_timeband_am_start_h: int = 7
    dwell_timeband_am_end_h: int = 9
    dwell_timeband_pm_start_h: int = 17
    dwell_timeband_pm_end_h: int = 19

    # 混合分布：P(extra=0)=zero_prob；extra>0 使用 lognormal(mu_ln, sigma_ln)，并做上限截断
    dwell_extra_zero_prob_global: float = 0.70
    dwell_extra_mu_ln_global: float = 3.0  # ln(seconds)，约对应 mean ~ 20s
    dwell_extra_sigma_ln_global: float = 0.60
    dwell_extra_cap_s: int = 240

    # station_timeband 参数表：
    #   cfg.dwell_extra_params_by_station_timeband[station_id][timeband] = {
    #       "zero_prob": float, "mu_ln": float, "sigma_ln": float, "cap_s": int(optional)
    #   }
    dwell_extra_params_by_station_timeband: Dict[str, Dict[str, Dict[str, float]]] = field(default_factory=dict)

    kpi_accel_limit_ms2: float = 1.00
    kpi_jerk_limit_ms3: float = 0.75

    # 随机种子（用于停站随机延长等；用于复现实验）
    random_seed: int = 42

    # KPI：正点阈值（秒）
    kpi_on_time_threshold_s: int = 60
    # 说明：
    # - 默认把“下一目标站到达”作为 timing point（与多站 route_i 对齐），以时刻表到达时刻为中心定义时间窗；
    # - ATO 外环在满足 ATP/限速约束前提下，把目标速度约束在“可落窗”的允许速度区间内；
    # - 不引入全局优化/MPC，保持轻量化；当时间窗不可行时自动退化为“尽量跑满”。
    tp_time_window_enable: bool = True
    # 允许早到裕度（秒）：到站时间不得早于 (arr_sched - early_margin)
    tp_early_margin_s: int = 0
    # 允许晚到裕度（秒）：到站时间不得晚于 (arr_sched + late_margin)
    # 默认与 KPI 正点阈值一致（60s）
    tp_late_margin_s: int = 60
    # 目标到达时刻选择：若启用，则优先使用滚动预测的 lateness 分位数来设定落窗目标（减少追点抖动）
    tp_use_forecast_target: bool = True
    # 使用哪个分位数作为目标（"p50" / "p90"）；若不可用则回退到确定性 lateness
    tp_forecast_quantile: str = "p50"
    # 未启用预测或预测不可用时，在 [L,U] 内选择目标位置（0->L, 0.5->中点, 1->U）
    tp_default_target_ratio: float = 0.0

    # State Reset 间隔（秒）；每到间隔用当前“观测状态”重置并向前推演
    forecast_reset_period_s: int = 60
    # 推演时域（分钟）
    forecast_horizon_min: int = 20
    # 输出采样周期（秒；例如每分钟一行）
    forecast_sample_period_s: int = 60
    # 推演积分步长（秒；内部仍会进行 substep 以避免越界）
    forecast_dt_s: float = 1.0

# ----------------------------- Speed limits and TSR rules -----------------------------

@dataclass(frozen=True)
class SpeedSegment:
    """分段永久限速区间：[x_from_km, x_to_km)"""
    x_from_km: float
    x_to_km: float
    v_limit_kmh: float
    name: str = ""

    def contains(self, x_km: float) -> bool:
        return self.x_from_km <= x_km < self.x_to_km

@dataclass(frozen=True)
class TSREvent:
    """Temporary speed restriction active inside a time and location window."""
    t_start_s: int
    t_end_s: int
    x_from_km: float
    x_to_km: float
    v_limit_kmh: float
    reason: str = "TSR"

    def is_active(self, sim_clock_s: int) -> bool:
        return self.t_start_s <= sim_clock_s <= self.t_end_s

    def covers(self, x_km: float) -> bool:
        return self.x_from_km <= x_km < self.x_to_km

# ----------------------------- 限速/TSR 预设（UI 可选） -----------------------------

def _hms_to_s(h: int, m: int, s: int = 0) -> int:
    """将时分秒转换为“仿真时钟秒”（自 00:00:00 起的秒数）。"""
    return int(h) * 3600 + int(m) * 60 + int(s)

# 说明：
# - 预设仅用于 UI 下拉选择，便于试验；你可以在此处新增/修改方案。
# - “默认（全线使用线路限速）”对应 speed_profile = []，即回退到 cfg.line_speed_limit_kmh。
SPEED_PROFILE_PRESETS: Dict[str, List[SpeedSegment]] = {
    "默认（全线使用线路限速）": [],
    "示例：出站/进站限速": [
        SpeedSegment(0.0, 0.6, 50.0, "A站出站限速"),
        SpeedSegment(0.6, 3.8, 120.0, "区间"),
        SpeedSegment(3.8, 5.0, 60.0, "B站进站限速"),
    ],
}

# Backward-compat alias (older code expects SPEED_PRESETS)
SPEED_PRESETS = SPEED_PROFILE_PRESETS

TSR_SCENARIO_PRESETS: Dict[str, List[TSREvent]] = {
    "无TSR": [],
    "主线场景：区间维修限速（07:03-07:25, 2.0-3.0km, 60）": [
        TSREvent(_hms_to_s(7, 3), _hms_to_s(7, 25), 2.0, 3.0, 60.0, "区间维修限速"),
    ],
    "主线场景：雨天叠加临时限速（07:03-07:22）": [
        TSREvent(_hms_to_s(7, 3), _hms_to_s(7, 20), 2.0, 3.0, 70.0, "雨天限速"),
        TSREvent(_hms_to_s(7, 8), 26520, 4.0, 4.8, 45.0, "维修封锁限速"),
    ],
    "主线场景：能力下降+咽喉保守限速（07:05-07:18）": [
        TSREvent(_hms_to_s(7, 5), _hms_to_s(7, 18), 5.4, 6.4, 35.0, "咽喉保守放行"),
    ],
}

# Backward-compat alias (older UI code expects TSR_PRESETS)
TSR_PRESETS = TSR_SCENARIO_PRESETS

@dataclass(frozen=True)
class DwellEvent:
    """停站延长事件：在时间窗内到达指定车站时，增加 extra_s 秒停站。"""
    t_start_s: int
    t_end_s: int
    station_key: str
    extra_s: int
    reason: str = ""

    def active(self, sim_clock_s: int, station_key: str) -> bool:
        if sim_clock_s < self.t_start_s or sim_clock_s > self.t_end_s:
            return False
        return str(self.station_key).strip() == str(station_key).strip()

@dataclass(frozen=True)
class DwellScenario:
    events: List[DwellEvent] = field(default_factory=list)
    rand_max_s: int = 0

DWELL_KEY_PRIMARY_PASSING = "__PRIMARY_PASSING_STATION__"
DWELL_KEY_PRIMARY_INTERMEDIATE = "__PRIMARY_INTERMEDIATE_STATION__"

DWELL_SCENARIO_PRESETS: Dict[str, DwellScenario] = {
    "无停站延长": DwellScenario(events=[], rand_max_s=0),
    "主线场景：关键会让站咽喉冲突（+90秒）": DwellScenario(
        events=[DwellEvent(28800, 30000, DWELL_KEY_PRIMARY_PASSING, 90, "站场咽喉冲突")],
        rand_max_s=0
    ),
    "主线场景：关键中间站接续失配（+180秒）": DwellScenario(
        events=[DwellEvent(28800, 30000, DWELL_KEY_PRIMARY_INTERMEDIATE, 180, "接续失配")],
        rand_max_s=0
    ),
    "次要扰动：随机0-30秒": DwellScenario(events=[], rand_max_s=30),
}

# Backward-compat alias (older UI code expects DWELL_PRESETS)
DWELL_PRESETS = DWELL_SCENARIO_PRESETS

@dataclass
class PredictionSnapshot:
    reset_clock_s: int
    reset_clock: str
    railway_profile: str
    horizon_min: int
    reset_period_s: int
    line_name: str
    line_length_km: float
    active_trains: int
    pending_trains: int
    recovery_policy: str
    paper_variant: str
    key_stations: List[dict] = field(default_factory=list)
    live_trains: List[dict] = field(default_factory=list)
    active_tsr: List[dict] = field(default_factory=list)
    dwell_events: List[dict] = field(default_factory=list)

class PredictionService:
    """Lightweight prediction wrapper built on top of the forecast rollout."""

    def __init__(self, owner: Any):
        self.owner = owner

    def _station_sort_key(self, station_key: str) -> int:
        try:
            idx = self.owner.station_key_to_idx.get(str(station_key), None)
            return int(idx) if idx is not None else 10**9
        except Exception:
            return 10**9

    def _risk_level(self, value_s: float) -> str:
        v = float(max(0.0, value_s))
        if v >= 180.0:
            return self.owner.tr("prediction_level_high")
        if v >= 60.0:
            return self.owner.tr("prediction_level_medium")
        return self.owner.tr("prediction_level_low")

    def _key_station_records(self) -> List[dict]:
        out: List[dict] = []
        for i, st in enumerate(getattr(self.owner, "stations", []) or []):
            try:
                role = str(getattr(st, "station_role", "") or "")
                passing_tracks = int(getattr(st, "passing_tracks", 1) or 1)
                passby_mode = str(getattr(st, "passby_mode", "none") or "none")
                is_key = (role == "terminal") or (passing_tracks >= 2) or (passby_mode != "none")
                if not is_key:
                    continue
                out.append({
                    "station_id": str(getattr(st, "station_id", "") or ""),
                    "station_name": str(getattr(st, "name", "") or ""),
                    "station_role": role,
                    "km": round(float(getattr(st, "km", 0.0) or 0.0), 6),
                    "passing_tracks": passing_tracks,
                    "passby_mode": passby_mode,
                    "station_index": int(i),
                })
            except Exception:
                continue
        if not out:
            sts = list(getattr(self.owner, "stations", []) or [])
            if sts:
                first = sts[0]
                last = sts[-1]
                for i, st in ((0, first), (len(sts) - 1, last)):
                    out.append({
                        "station_id": str(getattr(st, "station_id", "") or ""),
                        "station_name": str(getattr(st, "name", "") or ""),
                        "station_role": str(getattr(st, "station_role", "") or ""),
                        "km": round(float(getattr(st, "km", 0.0) or 0.0), 6),
                        "passing_tracks": int(getattr(st, "passing_tracks", 1) or 1),
                        "passby_mode": str(getattr(st, "passby_mode", "none") or "none"),
                        "station_index": int(i),
                    })
        out.sort(key=lambda r: self._station_sort_key(r.get("station_id", "")))
        return out

    def build_snapshot(self, reset_clock_s: int) -> PredictionSnapshot:
        owner = self.owner
        key_stations = self._key_station_records()
        live_trains: List[dict] = []
        for tr in getattr(owner, "trains", []) or []:
            try:
                if str(getattr(tr, "state", "") or "") == "REMOVED":
                    continue
                live_trains.append({
                    "train_no": str(getattr(tr, "train_no", "") or ""),
                    "state": str(getattr(tr, "state", "") or ""),
                    "head_km": round(float(getattr(tr, "head_km", 0.0) or 0.0), 6),
                    "speed_kmh": round(float(getattr(tr, "speed_kmh", 0.0) or 0.0), 3),
                    "route_i": int(getattr(tr, "route_i", 0) or 0),
                })
            except Exception:
                continue
        active_tsr: List[dict] = []
        for i, ev in enumerate(getattr(owner.cfg, "tsr_events", []) or []):
            try:
                if bool(ev.is_active(int(reset_clock_s))):
                    active_tsr.append({
                        "tsr_id": int(i),
                        "reason": str(getattr(ev, "reason", "TSR") or "TSR"),
                        "x_from_km": round(float(getattr(ev, "x_from_km", 0.0) or 0.0), 6),
                        "x_to_km": round(float(getattr(ev, "x_to_km", 0.0) or 0.0), 6),
                        "v_limit_kmh": round(float(getattr(ev, "v_limit_kmh", 0.0) or 0.0), 3),
                    })
            except Exception:
                continue
        for rule in getattr(owner, "_active_script_tsr_rules", lambda *_args, **_kwargs: [])(int(reset_clock_s)):
            try:
                active_tsr.append({
                    "tsr_id": str(getattr(rule, "rule_id", "") or ""),
                    "reason": str(getattr(rule, "reason", "ScriptTSR") or "ScriptTSR"),
                    "x_from_km": round(float(getattr(rule, "x_from_km", 0.0) or 0.0), 6),
                    "x_to_km": round(float(getattr(rule, "x_to_km", 0.0) or 0.0), 6),
                    "v_limit_kmh": round(float(getattr(rule, "value", 0.0) or 0.0), 3),
                })
            except Exception:
                continue
        dwell_events: List[dict] = []
        for ev in getattr(owner.cfg, "dwell_events", []) or []:
            try:
                dwell_events.append({
                    "station_key": str(getattr(ev, "station_key", "") or ""),
                    "extra_s": int(getattr(ev, "extra_s", 0) or 0),
                    "reason": str(getattr(ev, "reason", "") or ""),
                    "t_start_s": int(getattr(ev, "t_start_s", 0) or 0),
                    "t_end_s": int(getattr(ev, "t_end_s", 0) or 0),
                })
            except Exception:
                continue
        for rule in getattr(owner, "_disturbance_script_rules", []) or []:
            try:
                if str(getattr(rule, "rule_type", "") or "").lower() == "dwell":
                    dwell_events.append({
                        "station_key": str(getattr(rule, "station_key", "") or ""),
                        "extra_s": int(round(float(getattr(rule, "value", 0.0) or 0.0))),
                        "reason": str(getattr(rule, "reason", "") or ""),
                        "t_start_s": int(getattr(rule, "t_start_s", 0) or 0),
                        "t_end_s": int(getattr(rule, "t_end_s", 0) or 0),
                    })
            except Exception:
                continue
        try:
            profile = str(getattr(owner.railway_profile_var, 'get', lambda: 'metro')())
        except Exception:
            profile = 'metro'
        line_name = ''
        try:
            line_name = str(getattr(owner.line_preset_var, 'get', lambda: '')())
        except Exception:
            line_name = ''
        try:
            line_length = float(getattr(owner, 'line_end_km', 0.0) or 0.0) - float(getattr(owner, 'line_start_km', 0.0) or 0.0)
        except Exception:
            line_length = 0.0
        pending = 0
        try:
            for p in getattr(owner, 'plans', []) or []:
                if not bool(getattr(p, 'spawned', False)) and int(getattr(p, 'dep_sched_s', 0) or 0) > int(reset_clock_s):
                    pending += 1
        except Exception:
            pending = 0
        return PredictionSnapshot(
            reset_clock_s=int(reset_clock_s),
            reset_clock=owner._format_clock(int(reset_clock_s)),
            railway_profile=profile,
            horizon_min=int(getattr(owner.cfg, 'forecast_horizon_min', 20) or 20),
            reset_period_s=int(getattr(owner.cfg, 'forecast_reset_period_s', 60) or 60),
            line_name=line_name,
            line_length_km=round(float(line_length), 6),
            active_trains=int(len(live_trains)),
            pending_trains=int(pending),
            recovery_policy=str(getattr(owner, 'recovery_policy_code', '') or ''),
            paper_variant=str(getattr(owner, 'paper_variant_code', '') or ''),
            key_stations=key_stations,
            live_trains=live_trains,
            active_tsr=active_tsr,
            dwell_events=dwell_events,
        )

    def _group_rows_by_train(self, rows: List[dict]) -> Dict[str, List[dict]]:
        out: Dict[str, List[dict]] = {}
        for r in rows or []:
            out.setdefault(str(r.get('train_no', '') or ''), []).append(r)
        for vals in out.values():
            vals.sort(key=lambda x: int(x.get('sample_clock_s', 0) or 0))
        return out

    def _mc_lookup(self, mc_rows: List[dict]) -> Dict[Tuple[str, int], dict]:
        out: Dict[Tuple[str, int], dict] = {}
        for r in mc_rows or []:
            try:
                out[(str(r.get('train_no', '') or ''), int(r.get('sample_clock_s', 0) or 0))] = r
            except Exception:
                continue
        return out

    def _uncertainty_level(self, spread_s: float) -> str:
        v = float(max(0.0, spread_s or 0.0))
        if v >= 90.0:
            return self.owner.tr("prediction_level_high")
        if v >= 30.0:
            return self.owner.tr("prediction_level_medium")
        return self.owner.tr("prediction_level_low")

    def _source_from_components(self, comp_map: Dict[str, float], nominal_key: str = 'nominal') -> str:
        items = []
        for k, v in (comp_map or {}).items():
            try:
                vv = float(v or 0.0)
            except Exception:
                vv = 0.0
            items.append((k, vv))
        if not items:
            return nominal_key
        items.sort(key=lambda kv: (-kv[1], kv[0]))
        return items[0][0] if items[0][1] > 0.0 else nominal_key

    def _component_ranks(self, comp_map: Dict[str, float]) -> Tuple[float, float]:
        vals = []
        for _k, v in (comp_map or {}).items():
            try:
                vals.append(float(v or 0.0))
            except Exception:
                continue
        vals.sort(reverse=True)
        top = vals[0] if vals else 0.0
        sec = vals[1] if len(vals) >= 2 else 0.0
        return round(top, 2), round(sec, 2)

    def _count_top_sources(self, rows_in: List[dict]) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for r in rows_in or []:
            k = str(r.get('top_risk_source', '') or 'nominal')
            out[k] = int(out.get(k, 0)) + 1
        return out

    def build_attribution_rows(self, snapshot: PredictionSnapshot, summary_rows: List[dict], station_rows: List[dict], point_rows: List[dict]) -> List[dict]:
        out: List[dict] = []

        def _append_row(object_type: str, object_id: str, object_name: str, row: dict):
            comp_map = {
                'delay_propagation': float(row.get('delay_component_s', 0.0) or 0.0),
                'conflict': float(row.get('conflict_component_s', 0.0) or 0.0),
                'recovery_pressure': float(row.get('recovery_component_s', 0.0) or 0.0),
                'propagation': float(row.get('propagation_component_s', 0.0) or 0.0),
                'uncertainty': float(row.get('uncertainty_component_s', 0.0) or 0.0),
                'dwell_pressure': float(row.get('dwell_component_s', 0.0) or 0.0),
            }
            top_v, sec_v = self._component_ranks(comp_map)
            out.append({
                'object_type': object_type,
                'object_id': object_id,
                'object_name': object_name,
                'risk_score': row.get('risk_score', ''),
                'risk_level': row.get('risk_level', ''),
                'top_risk_source': row.get('top_risk_source', ''),
                'delay_component_s': round(float(row.get('delay_component_s', 0.0) or 0.0), 2),
                'conflict_component_s': round(float(row.get('conflict_component_s', 0.0) or 0.0), 2),
                'recovery_component_s': round(float(row.get('recovery_component_s', 0.0) or 0.0), 2),
                'propagation_component_s': round(float(row.get('propagation_component_s', 0.0) or 0.0), 2),
                'uncertainty_component_s': round(float(row.get('uncertainty_component_s', 0.0) or 0.0), 2),
                'dwell_component_s': round(float(row.get('dwell_component_s', 0.0) or 0.0), 2),
                'uncertainty_spread_s': round(float(row.get('uncertainty_spread_s', 0.0) or 0.0), 2),
                'uncertainty_level': row.get('uncertainty_level', ''),
                'top_component_value': top_v,
                'second_component_value': sec_v,
                'reset_clock_s': int(snapshot.reset_clock_s),
                'reset_clock': snapshot.reset_clock,
                'railway_profile': snapshot.railway_profile,
            })

        for r in summary_rows or []:
            _append_row('train', str(r.get('train_no', '') or ''), str(r.get('train_no', '') or ''), r)
        for r in station_rows or []:
            _append_row('station', str(r.get('station_id', '') or ''), str(r.get('station_name', '') or r.get('station_id', '')), r)
        for r in point_rows or []:
            _append_row('point', str(r.get('point_id', '') or ''), str(r.get('point_id', '') or ''), r)
        out.sort(key=lambda r: (-float(r.get('risk_score', 0.0) or 0.0), str(r.get('object_type', '')), str(r.get('object_id', ''))))
        return out

    def build_mc_summary_rows(self, summary_rows: List[dict], station_rows: List[dict], point_rows: List[dict], *, n_mc: int = 0, enabled: bool = False) -> List[dict]:
        out: List[dict] = []
        for r in summary_rows or []:
            out.append({
                'object_type': 'train',
                'object_id': r.get('train_no', ''),
                'object_name': r.get('train_no', ''),
                'p50_lateness_s': r.get('p50_lateness_s', ''),
                'p90_lateness_s': r.get('p90_lateness_s', ''),
                'quantile_band_s': r.get('uncertainty_spread_s', ''),
                'uncertainty_level': r.get('uncertainty_level', ''),
                'risk_score': r.get('risk_score', ''),
                'top_risk_source': r.get('top_risk_source', ''),
                'mc_enabled': bool(enabled),
                'mc_sample_count': int(n_mc or 0),
            })
        for r in station_rows or []:
            out.append({
                'object_type': 'station',
                'object_id': r.get('station_id', ''),
                'object_name': r.get('station_name', ''),
                'p50_lateness_s': r.get('p50_lateness_s', ''),
                'p90_lateness_s': r.get('p90_lateness_s', ''),
                'quantile_band_s': r.get('uncertainty_spread_s', ''),
                'uncertainty_level': r.get('uncertainty_level', ''),
                'risk_score': r.get('risk_score', ''),
                'top_risk_source': r.get('top_risk_source', ''),
                'mc_enabled': bool(enabled),
                'mc_sample_count': int(n_mc or 0),
            })
        for r in point_rows or []:
            out.append({
                'object_type': 'point',
                'object_id': r.get('point_id', ''),
                'object_name': r.get('point_id', ''),
                'p50_lateness_s': r.get('p50_lateness_s', ''),
                'p90_lateness_s': r.get('p90_lateness_s', ''),
                'quantile_band_s': r.get('uncertainty_spread_s', ''),
                'uncertainty_level': r.get('uncertainty_level', ''),
                'risk_score': r.get('risk_score', ''),
                'top_risk_source': r.get('top_risk_source', ''),
                'mc_enabled': bool(enabled),
                'mc_sample_count': int(n_mc or 0),
            })
        out.sort(key=lambda r: (-float(r.get('risk_score', 0.0) or 0.0), str(r.get('object_type', '')), str(r.get('object_id', ''))))
        return out

    def build_train_summary_rows(self, rows: List[dict], mc_rows: Optional[List[dict]] = None) -> List[dict]:
        by_train = self._group_rows_by_train(rows)
        mc_map = self._mc_lookup(mc_rows or [])
        out: List[dict] = []
        profile = ''
        try:
            profile = str(getattr(self.owner.railway_profile_var, 'get', lambda: '')())
        except Exception:
            profile = ''
        for no, items in by_train.items():
            if not no or not items:
                continue
            first = items[0]
            target_station_key = ''
            target_station_name = ''
            for r in items:
                if str(r.get('target_station_key', '') or ''):
                    target_station_key = str(r.get('target_station_key', '') or '')
                    target_station_name = str(r.get('target_station_name', '') or '')
                    break
            late_vals = [float(r.get('lateness_s')) for r in items if r.get('lateness_s', '') not in ('', None)]
            current_late = late_vals[0] if late_vals else None
            horizon_late = late_vals[-1] if late_vals else None
            max_late = max(late_vals) if late_vals else None
            mc_first = mc_map.get((no, int(first.get('sample_clock_s', 0) or 0)), {})
            p50 = mc_first.get('p50_lateness_s', '') if mc_first else ''
            p90 = mc_first.get('p90_lateness_s', '') if mc_first else ''
            try:
                spread = float(p90) - float(p50) if p50 not in ('', None) and p90 not in ('', None) else 0.0
            except Exception:
                spread = 0.0
            delay_component = max(
                float(max_late or 0.0),
                float(horizon_late or 0.0) * 0.85 if horizon_late is not None else 0.0,
                float(current_late or 0.0) * 0.70 if current_late is not None else 0.0,
            )
            recovery_component = 0.0
            if horizon_late is not None and current_late is not None:
                recovery_component += max(0.0, float(horizon_late) - float(current_late)) * 0.40
            elif horizon_late is not None:
                recovery_component += max(0.0, float(horizon_late)) * 0.20
            uncertainty_component = max(0.0, spread) * 0.80
            dwell_component = 0.0
            state = str(first.get('state', '') or '')
            if state == 'DWELL':
                dwell_component = 20.0 + max(0.0, float(current_late or 0.0)) * 0.10
            comp_map = {
                'delay_propagation': delay_component,
                'recovery_pressure': recovery_component,
                'uncertainty': uncertainty_component,
                'dwell_pressure': dwell_component,
            }
            risk_score = delay_component + 0.45 * recovery_component + 0.60 * uncertainty_component + 0.35 * dwell_component
            out.append({
                'train_no': no,
                'target_station_key': target_station_key,
                'target_station_name': target_station_name,
                'reset_clock_s': first.get('reset_clock_s', ''),
                'reset_clock': first.get('reset_clock', ''),
                'current_lateness_s': int(current_late) if current_late is not None else '',
                'horizon_end_lateness_s': int(horizon_late) if horizon_late is not None else '',
                'max_lateness_s': int(max_late) if max_late is not None else '',
                'p50_lateness_s': int(p50) if p50 not in ('', None) else '',
                'p90_lateness_s': int(p90) if p90 not in ('', None) else '',
                'uncertainty_spread_s': round(float(spread), 2),
                'uncertainty_level': self._uncertainty_level(spread),
                'quantile_band_s': round(float(spread), 2),
                'delay_component_s': round(float(delay_component), 2),
                'conflict_component_s': 0.0,
                'recovery_component_s': round(float(recovery_component), 2),
                'propagation_component_s': 0.0,
                'uncertainty_component_s': round(float(uncertainty_component), 2),
                'dwell_component_s': round(float(dwell_component), 2),
                'risk_score': round(float(risk_score), 2),
                'risk_level': self._risk_level(float(risk_score or 0.0)),
                'top_risk_source': self._source_from_components(comp_map),
                'state': state,
                'railway_profile': profile,
            })
        out.sort(key=lambda r: (-float(r.get('risk_score', 0.0) or 0.0), self._station_sort_key(r.get('target_station_key', '')), str(r.get('train_no', ''))))
        return out

    def build_key_station_rows(self, snapshot: PredictionSnapshot, rows: List[dict], mc_rows: Optional[List[dict]] = None) -> List[dict]:
        reset_clock_s = int(snapshot.reset_clock_s)
        base_rows = [r for r in (rows or []) if int(r.get('sample_clock_s', 0) or 0) == reset_clock_s]
        mc_map = self._mc_lookup(mc_rows or [])
        by_station: Dict[str, List[dict]] = {}
        for r in base_rows:
            sid = str(r.get('target_station_key', '') or '')
            if sid:
                by_station.setdefault(sid, []).append(r)
        key_info = {str(r.get('station_id', '') or ''): r for r in snapshot.key_stations}
        out: List[dict] = []
        for sid, info in key_info.items():
            items = by_station.get(sid, [])
            late_vals = [float(r.get('lateness_s')) for r in items if r.get('lateness_s', '') not in ('', None)]
            p50_vals, p90_vals, eta_vals, trains = [], [], [], []
            for r in items:
                trains.append(str(r.get('train_no', '') or ''))
                if r.get('eta_s', '') not in ('', None):
                    eta_vals.append(int(r.get('eta_s')))
                mc = mc_map.get((str(r.get('train_no', '') or ''), reset_clock_s), {})
                if mc.get('p50_lateness_s', '') not in ('', None):
                    p50_vals.append(float(mc.get('p50_lateness_s')))
                if mc.get('p90_lateness_s', '') not in ('', None):
                    p90_vals.append(float(mc.get('p90_lateness_s')))
            conflict_count = 0
            if len(sorted(eta_vals)) >= 2:
                eta_vals_sorted = sorted(eta_vals)
                for a, b in zip(eta_vals_sorted[:-1], eta_vals_sorted[1:]):
                    if abs(int(b) - int(a)) <= 300:
                        conflict_count += 1
            det_p90 = self.owner._percentile(late_vals, 90.0)
            det_p50 = self.owner._percentile(late_vals, 50.0)
            delay_risk = 0.0
            if p90_vals:
                delay_risk = max(delay_risk, float(max(p90_vals)))
            if det_p90 is not None:
                delay_risk = max(delay_risk, float(det_p90))
            if late_vals:
                delay_risk = max(delay_risk, float(max(late_vals)))
            train_count = int(len(set(trains)))
            conflict_risk = 45.0 * float(conflict_count)
            avg_late = float(sum(late_vals) / len(late_vals)) if late_vals else 0.0
            propagation_risk = min(240.0, max(0.0, avg_late) * 0.35 + max(0, train_count - 1) * 20.0)
            if str(info.get('passby_mode', '') or '') != 'none':
                propagation_risk += 20.0
            recovery_failure_risk = 0.0
            if delay_risk >= 180.0:
                recovery_failure_risk += 70.0
            elif delay_risk >= 60.0:
                recovery_failure_risk += 35.0
            if conflict_count > 0 and str(info.get('passby_mode', '') or '') != 'none':
                recovery_failure_risk += 20.0
            p50_station = self.owner._percentile(p50_vals, 50.0) if p50_vals else det_p50
            p90_station = self.owner._percentile(p90_vals, 90.0) if p90_vals else det_p90
            try:
                spread = float(p90_station or 0.0) - float(p50_station or 0.0)
            except Exception:
                spread = 0.0
            uncertainty_component = max(0.0, spread) * 0.80
            risk_scalar = float(delay_risk) + float(conflict_risk) + 0.4 * float(propagation_risk) + 0.4 * float(recovery_failure_risk) + 0.7 * float(uncertainty_component)
            comp_map = {
                'delay_propagation': float(delay_risk),
                'conflict': float(conflict_risk),
                'recovery_pressure': float(recovery_failure_risk),
                'propagation': float(propagation_risk),
                'uncertainty': float(uncertainty_component),
            }
            eta_window_start = self.owner._format_clock(min(eta_vals)) if eta_vals else ''
            eta_window_end = self.owner._format_clock(max(eta_vals)) if eta_vals else ''
            out.append({
                'station_id': sid,
                'station_name': str(info.get('station_name', '') or ''),
                'station_role': str(info.get('station_role', '') or ''),
                'station_index': int(info.get('station_index', 0) or 0),
                'km': round(float(info.get('km', 0.0) or 0.0), 6),
                'passing_tracks': int(info.get('passing_tracks', 1) or 1),
                'passby_mode': str(info.get('passby_mode', '') or ''),
                'train_count': train_count,
                'conflict_count': int(conflict_count),
                'impacted_trains': ', '.join(sorted(set(trains))),
                'eta_window_start': eta_window_start,
                'eta_window_end': eta_window_end,
                'avg_lateness_s': int(round(avg_late)) if late_vals else '',
                'delay_risk_s': round(float(delay_risk), 2),
                'conflict_risk_score': round(float(conflict_risk), 2),
                'recovery_failure_risk': round(float(recovery_failure_risk), 2),
                'propagation_risk_score': round(float(propagation_risk), 2),
                'delay_component_s': round(float(delay_risk), 2),
                'conflict_component_s': round(float(conflict_risk), 2),
                'recovery_component_s': round(float(recovery_failure_risk), 2),
                'propagation_component_s': round(float(propagation_risk), 2),
                'uncertainty_component_s': round(float(uncertainty_component), 2),
                'dwell_component_s': 0.0,
                'p50_lateness_s': int(p50_station) if p50_station is not None else '',
                'p90_lateness_s': int(p90_station) if p90_station is not None else '',
                'uncertainty_spread_s': round(float(spread), 2),
                'uncertainty_level': self._uncertainty_level(spread),
                'quantile_band_s': round(float(spread), 2),
                'max_lateness_s': int(max(late_vals)) if late_vals else '',
                'risk_score': round(float(risk_scalar), 2),
                'risk_level': self._risk_level(risk_scalar),
                'top_risk_source': self._source_from_components(comp_map),
                'reset_clock_s': reset_clock_s,
                'reset_clock': snapshot.reset_clock,
                'railway_profile': snapshot.railway_profile,
            })
        out.sort(key=lambda r: (-float(r.get('risk_score', 0.0) or 0.0), self._station_sort_key(r.get('station_id', ''))))
        return out

    def build_key_point_rows(self, snapshot: PredictionSnapshot, rows: List[dict], mc_rows: Optional[List[dict]] = None) -> List[dict]:
        reset_clock_s = int(snapshot.reset_clock_s)
        station_rows = self.build_key_station_rows(snapshot, rows, mc_rows)
        out: List[dict] = []
        base_rows = [r for r in (rows or []) if int(r.get('sample_clock_s', 0) or 0) == reset_clock_s]
        by_station: Dict[str, List[dict]] = {}
        for r in base_rows:
            sid = str(r.get('target_station_key', '') or '')
            if sid:
                by_station.setdefault(sid, []).append(r)
        station_lookup = {str(r.get('station_id', '') or ''): r for r in station_rows}
        for sid, sr in station_lookup.items():
            related = sorted({str(r.get('train_no', '') or '') for r in by_station.get(sid, []) if str(r.get('train_no', '') or '')})
            point_order = int(sr.get('station_index', 0) or 0)
            point_type = 'station_throat' if str(sr.get('station_role', '') or '') != 'terminal' else 'terminal_approach'
            if int(sr.get('conflict_count', 0) or 0) > 0:
                risk_type = 'conflict'
                explanation = 'multiple trains target the same key station in a short window'
            elif float(sr.get('recovery_failure_risk', 0.0) or 0.0) > 0.0:
                risk_type = 'recovery'
                explanation = 'predicted lateness remains high and recovery pressure is visible'
            elif float(sr.get('uncertainty_spread_s', 0.0) or 0.0) >= 60.0:
                risk_type = 'uncertainty'
                explanation = 'quantile band is wide around this key station'
            elif float(sr.get('risk_score', 0.0) or 0.0) >= 60.0:
                risk_type = 'delay'
                explanation = 'predicted lateness remains high at this key station'
            else:
                risk_type = 'nominal'
                explanation = 'no significant short-term risk'
            out.append({
                'point_id': f'{sid}_approach',
                'point_order': point_order,
                'point_type': point_type,
                'station_id': sid,
                'station_name': sr.get('station_name', ''),
                'line_km': sr.get('km', ''),
                'related_trains': ', '.join(related),
                'predicted_time_window': f"{sr.get('eta_window_start', '')} ~ {sr.get('eta_window_end', '')}" if sr.get('eta_window_start', '') else '',
                'risk_score': sr.get('risk_score', ''),
                'risk_level': sr.get('risk_level', ''),
                'top_risk_source': sr.get('top_risk_source', ''),
                'delay_component_s': sr.get('delay_component_s', 0.0),
                'conflict_component_s': sr.get('conflict_component_s', 0.0),
                'recovery_component_s': sr.get('recovery_component_s', 0.0),
                'propagation_component_s': sr.get('propagation_component_s', 0.0),
                'uncertainty_component_s': sr.get('uncertainty_component_s', 0.0),
                'dwell_component_s': 0.0,
                'uncertainty_spread_s': sr.get('uncertainty_spread_s', 0.0),
                'uncertainty_level': sr.get('uncertainty_level', ''),
                'p50_lateness_s': sr.get('p50_lateness_s', ''),
                'p90_lateness_s': sr.get('p90_lateness_s', ''),
                'risk_type': risk_type,
                'explanation': explanation,
                'reset_clock_s': reset_clock_s,
                'reset_clock': snapshot.reset_clock,
                'railway_profile': snapshot.railway_profile,
            })
        for ev in snapshot.active_tsr:
            score = max(40.0, min(180.0, float(ev.get('v_limit_kmh', 0.0) or 0.0)))
            x_from = float(ev.get('x_from_km', 0.0) or 0.0)
            x_to = float(ev.get('x_to_km', 0.0) or 0.0)
            out.append({
                'point_id': f"TSR_{int(ev.get('tsr_id', 0))}",
                'point_order': 10**6 + int(ev.get('tsr_id', 0) or 0),
                'point_type': 'tsr_segment',
                'station_id': '',
                'station_name': '',
                'line_km': round((x_from + x_to) * 0.5, 6),
                'related_trains': '',
                'predicted_time_window': snapshot.reset_clock,
                'risk_score': round(score, 2),
                'risk_level': self._risk_level(score),
                'top_risk_source': 'tsr',
                'delay_component_s': round(score, 2),
                'conflict_component_s': 0.0,
                'recovery_component_s': 0.0,
                'propagation_component_s': 0.0,
                'uncertainty_component_s': 0.0,
                'dwell_component_s': 0.0,
                'uncertainty_spread_s': 0.0,
                'uncertainty_level': self._uncertainty_level(0.0),
                'p50_lateness_s': '',
                'p90_lateness_s': '',
                'risk_type': 'restriction',
                'explanation': f"active TSR {ev.get('reason', 'TSR')} {x_from}-{x_to}km",
                'reset_clock_s': reset_clock_s,
                'reset_clock': snapshot.reset_clock,
                'railway_profile': snapshot.railway_profile,
            })
        out.sort(key=lambda r: (-float(r.get('risk_score', 0.0) or 0.0), int(r.get('point_order', 0) or 0)))
        return out

    def build_risk_overview(self, snapshot: PredictionSnapshot, summary_rows: List[dict], station_rows: List[dict], point_rows: List[dict]) -> Dict[str, Any]:
        def _count(rows_in: List[dict], low: float, high: Optional[float] = None) -> int:
            total = 0
            for r in rows_in or []:
                try:
                    score = float(r.get('risk_score', 0.0) or 0.0)
                except Exception:
                    score = 0.0
                if high is None:
                    if score >= low:
                        total += 1
                else:
                    if low <= score < high:
                        total += 1
            return int(total)

        def _top_unc(rows_in: List[dict]) -> Tuple[str, float]:
            top_id = ''
            top_v = -1.0
            for r in rows_in or []:
                try:
                    v = float(r.get('uncertainty_spread_s', 0.0) or 0.0)
                except Exception:
                    v = 0.0
                if v > top_v:
                    top_v = v
                    top_id = str(r.get('train_no', '') or r.get('station_id', '') or r.get('point_id', '') or '')
            return top_id, round(max(0.0, top_v), 2)

        top_train = (summary_rows or [{}])[0] if summary_rows else {}
        top_station = (station_rows or [{}])[0] if station_rows else {}
        top_point = (point_rows or [{}])[0] if point_rows else {}
        unc_train_id, unc_train_v = _top_unc(summary_rows)
        unc_station_id, unc_station_v = _top_unc(station_rows)
        return {
            'reset_clock_s': int(snapshot.reset_clock_s),
            'reset_clock': snapshot.reset_clock,
            'railway_profile': snapshot.railway_profile,
            'horizon_min': int(snapshot.horizon_min),
            'active_trains': int(snapshot.active_trains),
            'pending_trains': int(snapshot.pending_trains),
            'high_risk_train_count': _count(summary_rows, 180.0),
            'medium_risk_train_count': _count(summary_rows, 60.0, 180.0),
            'high_risk_station_count': _count(station_rows, 180.0),
            'medium_risk_station_count': _count(station_rows, 60.0, 180.0),
            'high_risk_point_count': _count(point_rows, 180.0),
            'medium_risk_point_count': _count(point_rows, 60.0, 180.0),
            'top_train_no': str(top_train.get('train_no', '') or ''),
            'top_train_risk_score': round(float(top_train.get('risk_score', 0.0) or 0.0), 2),
            'top_station_id': str(top_station.get('station_id', '') or ''),
            'top_station_name': str(top_station.get('station_name', '') or ''),
            'top_station_risk_score': round(float(top_station.get('risk_score', 0.0) or 0.0), 2),
            'top_point_id': str(top_point.get('point_id', '') or ''),
            'top_point_risk_score': round(float(top_point.get('risk_score', 0.0) or 0.0), 2),
            'top_train_source': str(top_train.get('top_risk_source', '') or ''),
            'top_station_source': str(top_station.get('top_risk_source', '') or ''),
            'top_point_source': str(top_point.get('top_risk_source', '') or ''),
            'top_uncertainty_train': unc_train_id,
            'top_uncertainty_train_band_s': unc_train_v,
            'top_uncertainty_station': unc_station_id,
            'top_uncertainty_station_band_s': unc_station_v,
            'train_source_counts': self._count_top_sources(summary_rows),
            'station_source_counts': self._count_top_sources(station_rows),
            'point_source_counts': self._count_top_sources(point_rows),
        }

    def build_bundle(self, reset_clock_s: int, *, include_mc: bool = False, n_mc: int = 0) -> Dict[str, Any]:
        snapshot = self.build_snapshot(int(reset_clock_s))
        rows, meta = self.owner._forecast_rollout(int(reset_clock_s), seed_xor=0)
        mc_rows: List[dict] = []
        mc_meta: Dict[str, Any] = {}
        if include_mc and int(n_mc or 0) > 0:
            mc_rows, mc_meta = self.owner._forecast_rollout_mc(int(reset_clock_s), int(n_mc))
        summary_rows = self.build_train_summary_rows(rows, mc_rows)
        station_rows = self.build_key_station_rows(snapshot, rows, mc_rows)
        point_rows = self.build_key_point_rows(snapshot, rows, mc_rows)
        overview = self.build_risk_overview(snapshot, summary_rows, station_rows, point_rows)
        attribution_rows = self.build_attribution_rows(snapshot, summary_rows, station_rows, point_rows)
        mc_summary_rows = self.build_mc_summary_rows(summary_rows, station_rows, point_rows, n_mc=int(n_mc or 0), enabled=bool(include_mc and int(n_mc or 0) > 0))
        summary_cov = sum(1 for r in summary_rows if r.get('p90_lateness_s', '') not in ('', None))
        station_cov = sum(1 for r in station_rows if r.get('p90_lateness_s', '') not in ('', None))
        point_cov = sum(1 for r in point_rows if r.get('p90_lateness_s', '') not in ('', None))
        diag = {
            'reset_clock_s': int(reset_clock_s),
            'n_rows': int(len(rows)),
            'n_mc_rows': int(len(mc_rows)),
            'n_summary_rows': int(len(summary_rows)),
            'n_key_station_rows': int(len(station_rows)),
            'n_key_point_rows': int(len(point_rows)),
            'n_attribution_rows': int(len(attribution_rows)),
            'n_mc_summary_rows': int(len(mc_summary_rows)),
            'active_trains': int(snapshot.active_trains),
            'pending_trains': int(snapshot.pending_trains),
            'high_risk_station_count': int(overview.get('high_risk_station_count', 0) or 0),
            'high_risk_point_count': int(overview.get('high_risk_point_count', 0) or 0),
            'high_risk_train_count': int(overview.get('high_risk_train_count', 0) or 0),
            'mc_enabled': bool(include_mc and int(n_mc or 0) > 0),
            'mc_sample_count': int(n_mc or 0),
            'summary_mc_coverage_ratio': round(float(summary_cov) / float(max(1, len(summary_rows))), 4),
            'station_mc_coverage_ratio': round(float(station_cov) / float(max(1, len(station_rows))), 4),
            'point_mc_coverage_ratio': round(float(point_cov) / float(max(1, len(point_rows))), 4),
            'top_train_no': str(overview.get('top_train_no', '') or ''),
            'top_station_id': str(overview.get('top_station_id', '') or ''),
            'top_point_id': str(overview.get('top_point_id', '') or ''),
            'train_source_counts': dict(overview.get('train_source_counts', {}) or {}),
            'station_source_counts': dict(overview.get('station_source_counts', {}) or {}),
            'point_source_counts': dict(overview.get('point_source_counts', {}) or {}),
        }
        mc_diag = {
            'mc_enabled': bool(include_mc and int(n_mc or 0) > 0),
            'mc_sample_count': int(n_mc or 0),
            'mc_meta': dict(mc_meta or {}),
            'max_train_quantile_band_s': max([float(r.get('quantile_band_s', 0.0) or 0.0) for r in summary_rows] or [0.0]),
            'max_station_quantile_band_s': max([float(r.get('quantile_band_s', 0.0) or 0.0) for r in station_rows] or [0.0]),
            'top_uncertainty_train': overview.get('top_uncertainty_train', ''),
            'top_uncertainty_station': overview.get('top_uncertainty_station', ''),
        }
        return {
            'snapshot': snapshot,
            'rows': rows,
            'meta': meta,
            'mc_rows': mc_rows,
            'mc_meta': mc_meta,
            'summary_rows': summary_rows,
            'key_station_rows': station_rows,
            'key_point_rows': point_rows,
            'risk_overview': overview,
            'attribution_rows': attribution_rows,
            'mc_summary_rows': mc_summary_rows,
            'diagnostics': diag,
            'mc_diagnostics': mc_diag,
        }

    # ----------------------------- 列车对象 -----------------------------

@dataclass(frozen=True)
class StopPoint:
    station_key: str
    station_idx: int
    arr_sched_s: Optional[int] = None
    dep_sched_s: Optional[int] = None

@dataclass
class Train:
    train_no: str
    canvas_id: int

    head_km: float = 0.0
    speed_kmh: float = 0.0

    length_m: float = 200.0
    state: str = "RUN"  # RUN | DWELL | REMOVED | PENDING(预测用)

    # 计划到达时刻（用于按表追点；多站情况下表示“下一目标站”的计划到达）
    arr_sched_s: int = 0

    # 多站停靠点（与 route_station_indices 一一对应）
    stop_points: List[StopPoint] = field(default_factory=list)

    actual_arr_s: List[Optional[int]] = field(default_factory=list)  # 到达仿真时刻（秒）
    actual_dep_s: List[Optional[int]] = field(default_factory=list)  # 发车仿真时刻（秒）
    dwell_extra_by_stop_s: List[int] = field(default_factory=list)  # 每站停站额外延长（秒）
    stop_event_semantics_by_stop: List[str] = field(default_factory=list)
    movement_semantics_by_stop: List[str] = field(default_factory=list)
    passby_role_by_stop: List[str] = field(default_factory=list)
    passby_skip_stop_by_stop: List[bool] = field(default_factory=list)
    track_role_by_stop: List[str] = field(default_factory=list)
    semantics_source_by_stop: List[str] = field(default_factory=list)
    smoothness: Dict[str, float] = field(default_factory=dict)

    # Route represented as station indices.
    route_station_indices: List[int] = field(default_factory=list)
    route_i: int = 1  # 指向 route_station_indices 中的“下一目标站”

    # Cached dwell state.
    dwell_end_clock_s: int = 0
    dwell_stop_i: int = -1
    dwell_extra_s: int = 0

    # ===== Station pass-by / overtaking state =====
    track_slot: str = "MAIN"   # "MAIN" | "LOOP"
    dwell_station_idx: int = -1

    passby_role: Optional[str] = None  # "yield" | "pass"
    passby_station_idx: int = -1
    passby_partner: Optional[str] = None
    passby_hold_active: bool = False
    passby_released: bool = False
    passby_release_deadline_s: int = -1
    passby_skip_stop: bool = False  # if True, pass train will skip the station dwell (pass-through)
    pending_main_release: bool = False
    pending_main_release_time_s: int = -1

    # ===== Non-pass-by restricted approach (hold before occupied MAIN) =====
    approach_hold_active: bool = False
    approach_hold_station_idx: int = -1
    approach_hold_km: float = -1.0
    approach_soft_active: bool = False
    approach_soft_station_idx: int = -1
    approach_soft_hold_km: float = -1.0
    approach_soft_vcap_kmh: float = -1.0
    approach_soft_front_train_no: str = ""
    approach_soft_front_head_km: float = -1.0

    # ===== Disturbance injection (per-train) =====
    speed_cap_kmh: Optional[float] = None  # if set, caps this train's line speed (km/h)
    extra_dwell_pending_s: int = 0  # one-shot extra dwell seconds (applied when entering DWELL)
    extra_dwell_station_idx: int = -1  # target station idx for extra dwell; -1 means next DWELL
    _smooth_last_speed_kmh: Optional[float] = None
    _smooth_last_accel_kmhps: float = 0.0
    smooth_samples_n: int = 0
    smooth_max_abs_accel_ms2: float = 0.0
    smooth_max_abs_jerk_ms3: float = 0.0
    smooth_accel_exceed_n: int = 0
    smooth_jerk_exceed_n: int = 0

    _cached_eoa_km: float = 0.0

    # ===== ETA 显示缓存（仅用于追踪视角）=====
    _eta_pred_s: Optional[int] = None  # 预计到达（仿真时钟秒）
    _eta_last_calc_sim_s: int = -10 ** 9  # 上次计算 ETA 的仿真时钟秒

    forecast_reset_clock_s: Optional[int] = None
    forecast_lateness_s: Optional[int] = None  # 确定性滚动预测在 reset 时刻的 lateness
    forecast_lateness_p50_s: Optional[int] = None  # MC P50（若启用）
    forecast_lateness_p90_s: Optional[int] = None  # MC P90（若启用）

    # ===== Dispatcher-in-the-loop (Advisory) =====
    dispatch_choice: Optional[str] = None  # "recover" | "normal"
    dispatch_choice_stop_i: int = -1  # decision applies to this route_i (next stop index)
    dispatch_prompted_stop_i: int = -1  # already prompted for this route_i
    dispatch_last_prompt_clock_s: int = -10 ** 9

@dataclass
class TrainRunRecord:
    """Serializable train run snapshot used by reports and KPI exports.

    The snapshot is independent of canvas objects and carries stop, through, terminal,
    pass-by, track, and smoothness semantics for downstream auditing.
    """
    train_no: str
    stop_points: List[StopPoint]
    actual_arr_s: List[Optional[int]]
    actual_dep_s: List[Optional[int]]
    dwell_extra_by_stop_s: List[int]
    stop_event_semantics_by_stop: List[str] = field(default_factory=list)
    movement_semantics_by_stop: List[str] = field(default_factory=list)
    passby_role_by_stop: List[str] = field(default_factory=list)
    passby_skip_stop_by_stop: List[bool] = field(default_factory=list)
    track_role_by_stop: List[str] = field(default_factory=list)
    semantics_source_by_stop: List[str] = field(default_factory=list)
    smoothness: Dict[str, float] = field(default_factory=dict)

@dataclass
class SimulationConfig:
    """Unified configuration view for the simulation core.

    The wrapper keeps business semantics stable while separating engine state from UI
    controls and export configuration.
    """
    signalling: SignallingConfig
    stations: List[StationDef] = field(default_factory=list)
    railway_profile_key: str = ""
    paper_variant_code: str = ""
    recovery_policy_code: str = ""
    timetable_path: Optional[str] = None
    line_name: str = ""
    line_length_km: float = 0.0
    time_scale: float = 1.0
    log_period_s: float = 1.0
    run_id: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class SimulationState:
    """Runtime state container published by the simulation engine."""
    run_id: str = ""
    running: bool = False
    has_started: bool = False
    timetable_loaded: bool = False
    sim_elapsed_s: float = 0.0
    sim_start_clock_s: Optional[int] = None
    last_sim_clock_s: Optional[int] = None
    authority_accum_s: float = 0.0
    forecast_accum_s: float = 0.0
    log_accum_s: float = 0.0
    has_log_cached: bool = False
    last_dt_s: float = 0.0
    plans: List[TrainPlan] = field(default_factory=list)
    trains: List["Train"] = field(default_factory=list)
    completed_runs: Dict[str, TrainRunRecord] = field(default_factory=dict)
    speed_log: Dict[str, List[Tuple[float, float, float]]] = field(default_factory=dict)
    disturbance_audit_log: List[dict] = field(default_factory=list)
    passby_decision_log: List[dict] = field(default_factory=list)
    perf_run: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def active_train_count(self) -> int:
        return len(self.trains or [])

class SimulationEngine:
    """Runtime facade that owns simulation control and publishes state snapshots.

    Heavy railway business logic is still shared with the UI owner for compatibility,
    while repeated runtime operations and configuration snapshots are centralized here.
    """

    _STATE_PROXY_ATTRS = {
        "run_id", "running", "has_started", "timetable_loaded", "sim_elapsed_s",
        "sim_start_clock_s", "last_sim_clock_s", "authority_accum_s", "forecast_accum_s",
        "log_accum_s", "has_log_cached", "last_dt_s",
        "plans", "trains", "completed_runs", "speed_log", "disturbance_audit_log",
        "passby_decision_log", "perf_run", "metadata",
    }

    def __init__(self, owner: "PanoramaUI"):
        self.owner = owner
        self.config = SimulationConfig(signalling=owner.cfg)
        self.state = SimulationState(
            plans=getattr(owner, "plans", []),
            trains=getattr(owner, "trains", []),
            completed_runs=getattr(owner, "completed_runs", {}),
            speed_log=getattr(owner, "speed_log", {}),
            disturbance_audit_log=getattr(owner, "disturbance_audit_log", []),
            passby_decision_log=getattr(owner, "passby_decision_log", []),
            perf_run=getattr(owner, "_perf_run", {}),
            log_accum_s=float(getattr(owner, "_log_accum_s", 0.0) or 0.0),
            has_log_cached=bool(getattr(owner, "_has_log_cached", False)),
            last_dt_s=float(getattr(owner, "_last_dt_s", 0.0) or 0.0),
        )
        self.prediction_service: Optional[PredictionService] = None
        self._bind_runtime_references()
        self._bind_prediction_service()
        self.publish_snapshots()

    def __getattr__(self, name: str):
        if name in self._STATE_PROXY_ATTRS:
            return getattr(self.state, name)
        return getattr(self.owner, name)

    def _bind_runtime_references(self):
        ui = self.owner
        ui.plans = self.state.plans
        ui.trains = self.state.trains
        ui.completed_runs = self.state.completed_runs
        ui.speed_log = self.state.speed_log
        ui.disturbance_audit_log = self.state.disturbance_audit_log
        ui.passby_decision_log = self.state.passby_decision_log
        ui._perf_run = self.state.perf_run
        ui._log_accum_s = self.state.log_accum_s
        ui._has_log_cached = self.state.has_log_cached
        ui._last_dt_s = self.state.last_dt_s

    def _bind_prediction_service(self):
        self.prediction_service = PredictionService(self)
        self.owner.prediction_service = self.prediction_service

    @property
    def plans(self) -> List[TrainPlan]:
        return self.state.plans

    @plans.setter
    def plans(self, value: List[TrainPlan]):
        self.state.plans = list(value or [])
        self.owner.plans = self.state.plans

    @property
    def trains(self) -> List["Train"]:
        return self.state.trains

    @trains.setter
    def trains(self, value: List["Train"]):
        self.state.trains = list(value or [])
        self.owner.trains = self.state.trains

    @property
    def completed_runs(self) -> Dict[str, TrainRunRecord]:
        return self.state.completed_runs

    @completed_runs.setter
    def completed_runs(self, value: Dict[str, TrainRunRecord]):
        self.state.completed_runs = dict(value or {})
        self.owner.completed_runs = self.state.completed_runs

    @property
    def speed_log(self) -> Dict[str, List[Tuple[float, float, float]]]:
        return self.state.speed_log

    @speed_log.setter
    def speed_log(self, value: Dict[str, List[Tuple[float, float, float]]]):
        self.state.speed_log = dict(value or {})
        self.owner.speed_log = self.state.speed_log

    @property
    def disturbance_audit_log(self) -> List[dict]:
        return self.state.disturbance_audit_log

    @disturbance_audit_log.setter
    def disturbance_audit_log(self, value: List[dict]):
        self.state.disturbance_audit_log = list(value or [])
        self.owner.disturbance_audit_log = self.state.disturbance_audit_log

    @property
    def passby_decision_log(self) -> List[dict]:
        return self.state.passby_decision_log

    @passby_decision_log.setter
    def passby_decision_log(self, value: List[dict]):
        self.state.passby_decision_log = list(value or [])
        self.owner.passby_decision_log = self.state.passby_decision_log

    @property
    def perf_run(self) -> Dict[str, Any]:
        return self.state.perf_run

    @perf_run.setter
    def perf_run(self, value: Dict[str, Any]):
        self.state.perf_run = dict(value or {})
        self.owner._perf_run = self.state.perf_run

    @property
    def run_id(self) -> str:
        return self.state.run_id

    @run_id.setter
    def run_id(self, value: str):
        self.state.run_id = str(value or "")
        self.owner.run_id = self.state.run_id

    @property
    def running(self) -> bool:
        return self.state.running

    @running.setter
    def running(self, value: bool):
        self.state.running = bool(value)
        self.owner.running = self.state.running

    @property
    def has_started(self) -> bool:
        return self.state.has_started

    @has_started.setter
    def has_started(self, value: bool):
        self.state.has_started = bool(value)
        self.owner.has_started = self.state.has_started

    @property
    def timetable_loaded(self) -> bool:
        return self.state.timetable_loaded

    @timetable_loaded.setter
    def timetable_loaded(self, value: bool):
        self.state.timetable_loaded = bool(value)
        self.owner.timetable_loaded = self.state.timetable_loaded

    @property
    def sim_elapsed_s(self) -> float:
        return float(self.state.sim_elapsed_s or 0.0)

    @sim_elapsed_s.setter
    def sim_elapsed_s(self, value: float):
        self.state.sim_elapsed_s = float(value or 0.0)
        self.owner.sim_elapsed_s = self.state.sim_elapsed_s

    @property
    def sim_start_clock_s(self) -> Optional[int]:
        return self.state.sim_start_clock_s

    @sim_start_clock_s.setter
    def sim_start_clock_s(self, value: Optional[int]):
        self.state.sim_start_clock_s = None if value is None else int(value)
        self.owner.sim_start_clock_s = self.state.sim_start_clock_s

    @property
    def last_sim_clock_s(self) -> Optional[int]:
        return self.state.last_sim_clock_s

    @last_sim_clock_s.setter
    def last_sim_clock_s(self, value: Optional[int]):
        self.state.last_sim_clock_s = None if value is None else int(value)
        self.owner._last_sim_clock_s = self.state.last_sim_clock_s

    @property
    def authority_accum_s(self) -> float:
        return float(self.state.authority_accum_s or 0.0)

    @authority_accum_s.setter
    def authority_accum_s(self, value: float):
        self.state.authority_accum_s = float(value or 0.0)
        self.owner._authority_accum_s = self.state.authority_accum_s

    @property
    def forecast_accum_s(self) -> float:
        return float(self.state.forecast_accum_s or 0.0)

    @forecast_accum_s.setter
    def forecast_accum_s(self, value: float):
        self.state.forecast_accum_s = float(value or 0.0)
        self.owner._forecast_accum_s = self.state.forecast_accum_s

    @property
    def log_accum_s(self) -> float:
        return float(self.state.log_accum_s or 0.0)

    @log_accum_s.setter
    def log_accum_s(self, value: float):
        self.state.log_accum_s = float(value or 0.0)
        self.owner._log_accum_s = self.state.log_accum_s

    @property
    def has_log_cached(self) -> bool:
        return bool(self.state.has_log_cached)

    @has_log_cached.setter
    def has_log_cached(self, value: bool):
        self.state.has_log_cached = bool(value)
        self.owner._has_log_cached = self.state.has_log_cached

    @property
    def last_dt_s(self) -> float:
        return float(self.state.last_dt_s or 0.0)

    @last_dt_s.setter
    def last_dt_s(self, value: float):
        self.state.last_dt_s = float(value or 0.0)
        self.owner._last_dt_s = self.state.last_dt_s

    def update_disturbance_script_runtime(self, sim_clock_s: int):
        return self._update_disturbance_script_runtime(int(sim_clock_s))

    def update_dwell_trains(self, sim_clock_s: int):
        return self._update_dwell_trains(int(sim_clock_s))

    def compute_eoa_km_for_train(self, idx_in_sorted: int, sorted_trains: List["Train"]) -> float:
        return float(self._compute_eoa_km_for_train(int(idx_in_sorted), sorted_trains))

    def compute_atp_vmax_kmh(self, train: "Train", eoa_km: float, sim_clock_s: int) -> float:
        return float(self._atp_vmax_kmh(train, float(eoa_km), int(sim_clock_s)))

    def compute_ato_vcmd_kmh(self, train: "Train", sim_clock_s: int) -> float:
        return float(self._ato_vcmd_kmh(train, int(sim_clock_s)))

    def compute_accel_kmhps(self, train: "Train", v_cmd_kmh: float, v_atp_max_kmh: float) -> float:
        return float(self._calc_accel_kmhps(train, float(v_cmd_kmh), float(v_atp_max_kmh)))

    def integrate_train(self, train: "Train", dt: float, accel_kmhps: float, sim_clock_s: int):
        self.last_dt_s = float(dt or 0.0)
        return self._integrate_train(train, float(dt), float(accel_kmhps), int(sim_clock_s))

    def update_passby_releases(self, sim_clock_s: int):
        return self._update_passby_releases(int(sim_clock_s))

    def maybe_handle_passby(self, sorted_trains: List["Train"], sim_clock_s: int) -> bool:
        mode = str(getattr(self.owner.cfg, "passby_trigger_mode", "eta") or "eta").strip().lower()
        if mode == "sched":
            return bool(self.owner._maybe_prompt_passby_schedfirst(sorted_trains, int(sim_clock_s)))
        return bool(self.owner._maybe_handle_passby_eta(sorted_trains, int(sim_clock_s)))

    def dispatcher_precheck(self, sorted_trains: List["Train"], sim_clock_s: int) -> bool:
        return bool(self.owner._dispatcher_precheck(sorted_trains, int(sim_clock_s)))

    def speed_limit_at_kmh(self, pos_km: float, sim_clock_s: int) -> float:
        return float(self._speed_limit_at_kmh(float(pos_km), int(sim_clock_s)))

    def _update_disturbance_script_runtime(self, sim_clock_s: int):
        for rule in list(getattr(self, "_disturbance_script_rules", []) or []):
            try:
                if str(getattr(rule, "rule_type", "") or "").lower() != "tsr":
                    continue
                active = bool(rule.is_time_active(int(sim_clock_s)))
                prev = self._disturbance_rule_state.get(str(rule.rule_id), None)
                if prev is None:
                    self._disturbance_rule_state[str(rule.rule_id)] = active
                    if active:
                        self._append_disturbance_audit_row({
                            "sim_time_s": int(sim_clock_s), "rule_id": str(rule.rule_id), "rule_type": "tsr", "action": "activate",
                            "x_from_km": round(float(rule.x_from_km), 6), "x_to_km": round(float(rule.x_to_km), 6), "value": round(float(rule.value), 3),
                            "reason": str(rule.reason), "note": str(rule.note),
                        })
                    continue
                if bool(prev) != active:
                    self._disturbance_rule_state[str(rule.rule_id)] = active
                    self._append_disturbance_audit_row({
                        "sim_time_s": int(sim_clock_s), "rule_id": str(rule.rule_id), "rule_type": "tsr", "action": "activate" if active else "clear",
                        "x_from_km": round(float(rule.x_from_km), 6), "x_to_km": round(float(rule.x_to_km), 6), "value": round(float(rule.value), 3),
                        "reason": str(rule.reason), "note": str(rule.note),
                    })
            except Exception:
                continue
    def _update_dwell_trains(self, sim_clock_s: int):
        try:
            self._process_pending_main_releases(int(sim_clock_s))
        except Exception:
            pass
        for tr in self.trains:
            if tr.state == "DWELL":
                if sim_clock_s >= int(tr.dwell_end_clock_s):
                    if self._can_depart_from_dwell(tr, sim_clock_s):
                        self._depart_from_dwell(tr, sim_clock_s)
    def _integrate_train(self, train: Train, dt: float, accel_kmhps: float, sim_clock_s: int):
        if train.state != "RUN":
            return

        max_step = 0.05
        n = max(1, int(math.ceil(dt / max_step)))
        h = dt / n

        for _ in range(n):
            v0_kmh = float(train.speed_kmh)
            train.speed_kmh = max(0.0, train.speed_kmh + accel_kmhps * h)
            v1_kmh = float(train.speed_kmh)
            a_kmhps = (v1_kmh - v0_kmh) / float(h) if h > 0 else 0.0
            a_ms2 = a_kmhps * (1000.0 / 3600.0)

            if train._smooth_last_speed_kmh is None:
                jerk_ms3 = 0.0
            else:
                jerk_kmhps2 = (a_kmhps - float(train._smooth_last_accel_kmhps)) / float(h) if h > 0 else 0.0
                jerk_ms3 = jerk_kmhps2 * (1000.0 / 3600.0)

            train.smooth_samples_n += 1
            train.smooth_max_abs_accel_ms2 = max(train.smooth_max_abs_accel_ms2, abs(a_ms2))
            train.smooth_max_abs_jerk_ms3 = max(train.smooth_max_abs_jerk_ms3, abs(jerk_ms3))

            a_lim = float(getattr(self.cfg, "kpi_accel_limit_ms2", 1.0) or 1.0)
            j_lim = float(getattr(self.cfg, "kpi_jerk_limit_ms3", 0.75) or 0.75)
            if abs(a_ms2) > a_lim:
                train.smooth_accel_exceed_n += 1
            if abs(jerk_ms3) > j_lim:
                train.smooth_jerk_exceed_n += 1

            train._smooth_last_speed_kmh = v1_kmh
            train._smooth_last_accel_kmhps = a_kmhps
            train.head_km += (train.speed_kmh / 3600.0) * h

            # Pass-by: pass-through checkpoint (no dwell). If this train is planned to pass through the current route_i station,
            # record a virtual arrival/dep when crossing the station km, then advance route_i.
            try:
                if str(getattr(train, "passby_role", "")) == "pass":
                    pb_idx = int(getattr(train, "passby_station_idx", -1))
                    if pb_idx >= 0 and getattr(train, "route_station_indices", None) and 0 <= int(train.route_i) < len(train.route_station_indices):
                        cur_station_idx = int(train.route_station_indices[int(train.route_i)])
                        if cur_station_idx == pb_idx:
                            station_km = float(self.stations[int(pb_idx)].km)
                            if float(train.head_km) >= station_km:
                                try:
                                    si = int(train.route_i)
                                    if train.actual_arr_s and 0 <= si < len(train.actual_arr_s) and train.actual_arr_s[si] is None:
                                        train.actual_arr_s[si] = int(sim_clock_s)
                                        self._p0_on_actual_arrival(train, int(si), int(sim_clock_s))
                                    if train.actual_dep_s and 0 <= si < len(train.actual_dep_s) and train.actual_dep_s[si] is None:
                                        train.actual_dep_s[si] = int(sim_clock_s)
                                    _record_stop_semantics(
                                        train,
                                        si,
                                        event_semantics="through",
                                        movement_semantics="through_pass",
                                        passby_role="pass",
                                        passby_skip_stop=True,
                                        track_role="MAIN",
                                        source="runtime_pass_through_crossing",
                                    )
                                except Exception:
                                    pass

                                # Advance to downstream stop without stopping
                                train.route_i += 1
                                if train.route_i >= len(train.route_station_indices):
                                    train.state = "REMOVED"
                                else:
                                    if train.stop_points and 0 <= train.route_i < len(train.stop_points):
                                        nxt = train.stop_points[train.route_i]
                                        if nxt.arr_sched_s is not None:
                                            train.arr_sched_s = int(nxt.arr_sched_s)
                                        elif nxt.dep_sched_s is not None:
                                            train.arr_sched_s = int(nxt.dep_sched_s)
                                    try:
                                        train._cached_eoa_km = float(self._train_target_km(train))
                                    except Exception:
                                        pass
            except Exception:
                pass

            if train.state == "REMOVED":
                break

            stop_km = self._train_target_km(train)

            # 终到/到站判据：越界或“贴边慢速”
            arrived = False
            if train.head_km >= stop_km:
                train.head_km = stop_km
                arrived = True
            else:
                dist_to_stop = stop_km - train.head_km
                if dist_to_stop <= self.cfg.stop_margin_km and train.speed_kmh <= self.cfg.stop_speed_epsilon_kmh:
                    train.head_km = min(train.head_km, stop_km)
                    arrived = True

            if arrived:
                try:
                    si = int(train.route_i)
                    if train.actual_arr_s and 0 <= si < len(train.actual_arr_s) and train.actual_arr_s[si] is None:
                        train.actual_arr_s[si] = int(sim_clock_s)
                        self._p0_on_actual_arrival(train, int(si), int(sim_clock_s))
                except Exception:
                    pass

                # Pass-by: if this train is (still) planned to pass through this station, skip DWELL and advance immediately.
                try:
                    if str(getattr(train, "passby_role", "")) == "pass":
                        pb_idx = int(getattr(train, "passby_station_idx", -1))
                        if pb_idx >= 0 and getattr(train, "route_station_indices", None) and 0 <= int(train.route_i) < len(train.route_station_indices):
                            cur_station_idx = int(train.route_station_indices[int(train.route_i)])
                            if cur_station_idx == pb_idx:
                                # record actual departure time (virtual)
                                try:
                                    si = int(train.route_i)
                                    if train.actual_dep_s and 0 <= si < len(train.actual_dep_s) and train.actual_dep_s[si] is None:
                                        train.actual_dep_s[si] = int(sim_clock_s)
                                    _record_stop_semantics(
                                        train,
                                        si,
                                        event_semantics="through",
                                        movement_semantics="through_pass",
                                        passby_role="pass",
                                        passby_skip_stop=True,
                                        track_role="MAIN",
                                        source="runtime_pass_through_arrive",
                                    )
                                except Exception:
                                    pass

                                train.route_i += 1
                                if train.route_i >= len(train.route_station_indices):
                                    train.state = "REMOVED"
                                else:
                                    train.state = "RUN"
                                    if train.stop_points and 0 <= train.route_i < len(train.stop_points):
                                        nxt = train.stop_points[train.route_i]
                                        if nxt.arr_sched_s is not None:
                                            train.arr_sched_s = int(nxt.arr_sched_s)
                                        elif nxt.dep_sched_s is not None:
                                            train.arr_sched_s = int(nxt.dep_sched_s)
                                    try:
                                        train._cached_eoa_km = float(self._train_target_km(train))
                                    except Exception:
                                        pass
                                break
                except Exception:
                    pass

                train.speed_kmh = 0.0
                is_terminal = bool(train.route_station_indices) and (
                            train.route_i >= (len(train.route_station_indices) - 1))
                if is_terminal:
                    try:
                        _record_stop_semantics(
                            train,
                            int(train.route_i),
                            event_semantics="terminal",
                            movement_semantics="arr_terminal",
                            passby_role="none",
                            passby_skip_stop=False,
                            track_role="MAIN",
                            source="runtime_terminal_arrival",
                        )
                    except Exception:
                        pass
                    train.state = "REMOVED"
                else:
                    self._start_dwell(train, int(sim_clock_s))
                break
    def _update_passby_releases(self, sim_clock_s: int):
        if not getattr(self, "passby_active", None):
            return
        tmap = {t.train_no: t for t in getattr(self, "trains", []) or []}
        to_del = []
        for key, st in list(self.passby_active.items()):
            try:
                sidx = int(st.get("station_idx", -1))
                front = tmap.get(str(st.get("front", "")))
                rear = tmap.get(str(st.get("rear", "")))
                if front is None or rear is None or sidx < 0:
                    to_del.append(key)
                    continue
                station_km = float(getattr(self.stations[sidx], "km", 0.0))
                # Release only makes sense if front is dwelling in LOOP at this station
                if not (str(getattr(front, "state", "")) == "DWELL" and str(getattr(front, "track_slot", "MAIN")) == "LOOP" and int(getattr(front, "dwell_station_idx", -1)) == int(sidx)):
                    continue
                if float(getattr(rear, "head_km", 0.0)) >= station_km + float(getattr(self.cfg, "passby_clearance_km", 0.05) or 0.05):
                    st["released"] = True
                    # clear rear plan once it has passed
                    try:
                        if int(getattr(rear, "passby_station_idx", -1)) == sidx:
                            rear.passby_role = None
                            rear.passby_skip_stop = False
                            rear.passby_station_idx = -1
                            rear.passby_partner = None
                    except Exception:
                        pass
                    try:
                        self._mark_passby_decision_executed(st.get("decision_log_id"), int(sim_clock_s))
                    except Exception:
                        pass
                    try:
                        if self._is_chainable_yield_front(front, int(sidx)):
                            front.passby_hold_active = True
                            front.passby_released = False
                            front.pending_main_release = False
                            front.pending_main_release_time_s = -1
                            front.passby_partner = None
                            self._mark_passby_chain_pending(front, int(sidx), int(sim_clock_s))
                        else:
                            self._schedule_yield_front_release(front, int(sidx), int(sim_clock_s))
                    except Exception:
                        self._schedule_yield_front_release(front, int(sidx), int(sim_clock_s))
                    to_del.append(key)
            except Exception:
                to_del.append(key)
        for k in to_del:
            self.passby_active.pop(k, None)
    def _stash_completed_run(self, t: Train):
        """Persist a train run snapshot before removing it from the active list."""
        if not getattr(t, "stop_points", None):
            return
        rec = TrainRunRecord(
            train_no=str(t.train_no),
            stop_points=list(t.stop_points),
            actual_arr_s=list(getattr(t, "actual_arr_s", []) or []),
            actual_dep_s=list(getattr(t, "actual_dep_s", []) or []),
            dwell_extra_by_stop_s=list(getattr(t, "dwell_extra_by_stop_s", []) or []),
            stop_event_semantics_by_stop=list(getattr(t, "stop_event_semantics_by_stop", []) or []),
            movement_semantics_by_stop=list(getattr(t, "movement_semantics_by_stop", []) or []),
            passby_role_by_stop=list(getattr(t, "passby_role_by_stop", []) or []),
            passby_skip_stop_by_stop=list(getattr(t, "passby_skip_stop_by_stop", []) or []),
            track_role_by_stop=list(getattr(t, "track_role_by_stop", []) or []),
            semantics_source_by_stop=list(getattr(t, "semantics_source_by_stop", []) or []),
            smoothness=_smoothness_dict_from_train(t, self.cfg),
        )
        self.completed_runs[rec.train_no] = rec

    def _derive_passby_commit_km(self) -> float:
        try:
            cfg_commit = float(getattr(self.cfg, "passby_commit_km", 0.0) or 0.0)
        except Exception:
            cfg_commit = 0.0
        if cfg_commit > 1e-6:
            return float(max(0.02, cfg_commit))
        try:
            approach = float(getattr(self.cfg, "passby_approach_km", 1.5) or 1.5)
        except Exception:
            approach = 1.5
        return float(max(0.12, min(0.35, approach * 0.33)))

    def _derive_restricted_hold_margin_km(self) -> float:
        try:
            cfg_margin = float(getattr(self.cfg, "restricted_hold_margin_km", 0.0) or 0.0)
        except Exception:
            cfg_margin = 0.0
        if cfg_margin > 1e-6:
            return float(max(0.03, cfg_margin))
        try:
            clearance = float(getattr(self.cfg, "passby_clearance_km", 0.05) or 0.05)
        except Exception:
            clearance = 0.05
        return float(max(0.06, min(0.15, clearance * 1.6)))

    def _clear_restricted_hold_for_train(self, train: Train):
        try:
            train.approach_hold_active = False
            train.approach_hold_station_idx = -1
            train.approach_hold_km = -1.0
        except Exception:
            pass

    def _clear_restricted_soft_for_train(self, train: Train):
        try:
            train.approach_soft_active = False
            train.approach_soft_station_idx = -1
            train.approach_soft_hold_km = -1.0
            train.approach_soft_vcap_kmh = -1.0
            train.approach_soft_front_train_no = ""
            train.approach_soft_front_head_km = -1.0
        except Exception:
            pass

    def _derive_restricted_soft_trigger_km(self) -> float:
        try:
            cfg_trigger = float(getattr(self.cfg, "restricted_soft_trigger_km", 0.0) or 0.0)
        except Exception:
            cfg_trigger = 0.0
        if cfg_trigger > 1e-6:
            return float(max(0.40, cfg_trigger))
        try:
            approach = float(getattr(self.cfg, "passby_approach_km", 1.5) or 1.5)
        except Exception:
            approach = 1.5
        # Soft restricted approach is an early-warning layer, not the
        # hard station-throat hold.  Use a longer but still bounded window so the
        # rear train starts giving up aggressive catch-up before the hard EOA clamp.
        return float(max(3.0, min(8.0, approach * 3.5 + 0.5)))

    def _scheduled_stop_dwell_s_at(self, train: Train, station_idx: int) -> int:
        try:
            if getattr(train, "stop_points", None) and getattr(train, "route_station_indices", None):
                for i, si in enumerate(getattr(train, "route_station_indices", []) or []):
                    if int(si) != int(station_idx):
                        continue
                    if i < 0 or i >= len(getattr(train, "stop_points", []) or []):
                        continue
                    sp = train.stop_points[i]
                    arr = getattr(sp, "arr_sched_s", None)
                    dep = getattr(sp, "dep_sched_s", None)
                    if arr is not None and dep is not None:
                        return int(max(0, int(dep) - int(arr)))
                    return 0
        except Exception:
            pass
        return 0

    def _estimate_target_arrival_eta_s(self, train: Train, station_idx: int, sim_clock_s: int) -> Optional[int]:
        state = str(getattr(train, "state", "") or "")
        if state == "DWELL" and int(getattr(train, "dwell_station_idx", -1)) == int(station_idx):
            return int(sim_clock_s)
        try:
            if int(self._train_target_station_idx(train)) != int(station_idx):
                return None
        except Exception:
            return None
        try:
            eta = getattr(train, "_eta_pred_s", None)
            eta_clock = int(getattr(train, "_eta_last_calc_sim_s", -10 ** 9) or (-10 ** 9))
            if eta is not None and eta_clock >= int(sim_clock_s) - 5:
                return int(eta)
        except Exception:
            pass
        try:
            arr_sched = int(getattr(train, "arr_sched_s", 0) or 0)
            if arr_sched > int(sim_clock_s):
                return int(arr_sched)
        except Exception:
            pass
        try:
            station_km = float(self.stations[int(station_idx)].km)
            dist_km = max(0.0, station_km - float(getattr(train, "head_km", 0.0) or 0.0))
            v_line = float(self._speed_limit_at_kmh(float(getattr(train, "head_km", 0.0) or 0.0), int(sim_clock_s)))
            v_ref = max(25.0, min(max(10.0, float(getattr(train, "speed_kmh", 0.0) or 0.0)), max(25.0, v_line)))
            return int(int(sim_clock_s) + math.ceil((dist_km * 3600.0) / max(1e-6, v_ref)))
        except Exception:
            return None

    def _scheduled_arrival_s_at(self, train: Train, station_idx: int) -> Optional[int]:
        try:
            if getattr(train, "stop_points", None) and getattr(train, "route_station_indices", None):
                for i, si in enumerate(getattr(train, "route_station_indices", []) or []):
                    if int(si) != int(station_idx):
                        continue
                    if i < 0 or i >= len(getattr(train, "stop_points", []) or []):
                        continue
                    arr = getattr(train.stop_points[i], "arr_sched_s", None)
                    if arr is not None:
                        return int(arr)
        except Exception:
            pass
        return None

    def _estimate_free_run_arrival_eta_s(self, train: Train, station_idx: int, sim_clock_s: int) -> Optional[int]:
        try:
            station_km = float(self.stations[int(station_idx)].km)
            dist_km = max(0.0, station_km - float(getattr(train, "head_km", 0.0) or 0.0))
            if dist_km <= 1e-6:
                return int(sim_clock_s)
            v_line = float(self._speed_limit_at_kmh(float(getattr(train, "head_km", 0.0) or 0.0), int(sim_clock_s)))
            v_now = float(getattr(train, "speed_kmh", 0.0) or 0.0)
            # Free-run ETA is intentionally optimistic: it estimates how soon the train
            # would reach the station if it kept trying to recover/track the timetable,
            # before restricted approach is imposed.
            v_ref = max(25.0, min(max(v_now, v_line * 0.80), max(25.0, v_line)))
            return int(int(sim_clock_s) + math.ceil((dist_km * 3600.0) / max(1e-6, v_ref)))
        except Exception:
            return None

    def _estimate_main_release_eta_s(self, front: Train, station_idx: int, sim_clock_s: int) -> Optional[int]:
        state = str(getattr(front, "state", "") or "")
        if state == "DWELL" and int(getattr(front, "dwell_station_idx", -1)) == int(station_idx):
            try:
                return int(max(int(sim_clock_s), int(getattr(front, "dwell_end_clock_s", sim_clock_s) or sim_clock_s)))
            except Exception:
                return int(sim_clock_s)
        arr_eta = self._estimate_target_arrival_eta_s(front, int(station_idx), int(sim_clock_s))
        if arr_eta is None:
            return None
        dwell_s = 0
        try:
            is_pass_skip = (
                str(getattr(front, "passby_role", "") or "") == "pass"
                and bool(getattr(front, "passby_skip_stop", False))
                and int(getattr(front, "passby_station_idx", -1)) == int(station_idx)
            )
            if not is_pass_skip:
                dwell_s = int(self._scheduled_stop_dwell_s_at(front, int(station_idx)))
        except Exception:
            dwell_s = 0
        try:
            extra_station_idx = int(getattr(front, "extra_dwell_station_idx", -1) or -1)
            if extra_station_idx in (-1, int(station_idx)):
                dwell_s += int(max(0, int(getattr(front, "extra_dwell_pending_s", 0) or 0)))
        except Exception:
            pass
        return int(arr_eta + max(0, int(dwell_s)))

    def _compute_restricted_soft_cap_for_train(self, train: Train, sim_clock_s: int) -> Optional[Tuple[float, float, int]]:
        if not bool(getattr(self.cfg, "restricted_soft_approach_enable", True)):
            return None
        if str(getattr(train, "state", "") or "") != "RUN":
            return None
        try:
            st_idx = int(self._train_target_station_idx(train))
        except Exception:
            return None
        try:
            if (
                str(getattr(train, "passby_role", "") or "") == "yield"
                and int(getattr(train, "passby_station_idx", -1)) == int(st_idx)
            ):
                return None
        except Exception:
            pass
        # A train that has been approved as the yielding front for this station is not a blocked rear.
        # It should proceed normally into the LOOP and stop there according to the station/loop braking curve,
        # instead of being paced by the non-pass-by restricted-approach layer.
        try:
            if (
                str(getattr(train, "passby_role", "") or "") == "yield"
                and int(getattr(train, "passby_station_idx", -1)) == int(st_idx)
            ):
                return None
        except Exception:
            pass
        if st_idx < 0 or st_idx >= len(self.stations):
            return None
        try:
            if (
                str(getattr(train, "passby_role", "") or "") == "pass"
                and bool(getattr(train, "passby_skip_stop", False))
                and int(getattr(train, "passby_station_idx", -1)) == int(st_idx)
            ):
                return None
        except Exception:
            pass

        active = [t for t in (getattr(self, "trains", []) or []) if str(getattr(t, "state", "") or "") in ("RUN", "DWELL")]
        if len(active) < 2:
            return None
        # IMPORTANT: kilometre increases in the running direction. The runtime
        # authority list is sorted by head_km in descending order; keep the same
        # convention here so idx-1 is the true front train. The previous
        # ascending sort made a rear train look like the front after an overtake,
        # which incorrectly triggered soft restricted approach for the already-leading
        # express train.
        active_sorted = sorted(active, key=lambda x: float(getattr(x, "head_km", 0.0) or 0.0), reverse=True)
        try:
            idx = active_sorted.index(train)
        except ValueError:
            return None
        if idx <= 0:
            return None
        front = active_sorted[idx - 1]
        try:
            if float(getattr(front, "head_km", 0.0) or 0.0) <= float(getattr(train, "head_km", 0.0) or 0.0) + 1e-6:
                return None
        except Exception:
            return None

        front_state = str(getattr(front, "state", "") or "")
        if front_state not in ("RUN", "DWELL"):
            return None
        station_km = float(self.stations[st_idx].km)
        front_dwell_here = bool(front_state == "DWELL" and int(getattr(front, "dwell_station_idx", -1)) == int(st_idx))
        front_same_target = False
        if front_state == "RUN":
            try:
                front_same_target = int(self._train_target_station_idx(front)) == int(st_idx)
            except Exception:
                front_same_target = False
        if not (front_dwell_here or front_same_target):
            return None

        front_track = str(getattr(front, "track_slot", "MAIN") or "MAIN")
        if front_dwell_here and front_track == "LOOP":
            return None
        if (
            str(getattr(front, "passby_role", "") or "") == "yield"
            and int(getattr(front, "passby_station_idx", -1)) == int(st_idx)
            and front_track == "LOOP"
        ):
            return None

        dist_to_station_km = float(station_km - float(getattr(train, "head_km", 0.0) or 0.0))
        if dist_to_station_km <= 1e-6:
            return None
        trigger_km = self._derive_restricted_soft_trigger_km()
        if dist_to_station_km > trigger_km:
            return None

        front_release_eta = self._estimate_main_release_eta_s(front, int(st_idx), int(sim_clock_s))
        if front_release_eta is None:
            return None
        rear_sched_arr = self._scheduled_arrival_s_at(train, int(st_idx))
        rear_eta = self._estimate_target_arrival_eta_s(train, int(st_idx), int(sim_clock_s))
        rear_free_eta = self._estimate_free_run_arrival_eta_s(train, int(st_idx), int(sim_clock_s))
        eta_candidates = [v for v in (rear_sched_arr, rear_eta, rear_free_eta) if v is not None]
        if not eta_candidates:
            return None
        earliest_rear_eta = int(min(eta_candidates))
        try:
            buffer_s = int(getattr(self.cfg, "restricted_soft_buffer_s", 5) or 5)
        except Exception:
            buffer_s = 5
        try:
            risk_buffer_s = int(getattr(self.cfg, "restricted_soft_risk_buffer_s", 120) or 120)
        except Exception:
            risk_buffer_s = 120
        # Soft layer is risk-based: if the rear is likely to reach the occupied
        # station close to the front release time, start conservative pacing now.
        # The hard hold remains responsible for final stop protection.
        if int(earliest_rear_eta) > int(front_release_eta) + int(buffer_s) + int(risk_buffer_s):
            return None

        hold_margin_km = self._derive_restricted_hold_margin_km()
        hold_km = float(max(float(self.line_start_km), station_km - hold_margin_km))
        dist_to_hold_km = max(0.0, float(hold_km) - float(getattr(train, "head_km", 0.0) or 0.0))
        if dist_to_hold_km <= 1e-6:
            return None

        v_line = float(self._speed_limit_at_kmh(float(getattr(train, "head_km", 0.0) or 0.0), int(sim_clock_s)))
        dt_allow_s = max(10.0, float(int(front_release_eta) + int(buffer_s) + int(risk_buffer_s) - int(sim_clock_s)))
        v_time_kmh = (dist_to_hold_km * 3600.0) / dt_allow_s
        a_soft = max(0.12, float(getattr(self.cfg, "a_service_ms2", 0.7) or 0.7) * 0.45)
        v_brake_kmh = math.sqrt(2.0 * a_soft * max(0.0, dist_to_hold_km * 1000.0)) * 3.6

        # Lightweight pacing cap: far away = slightly conservative; close in = visibly slow.
        if dist_to_hold_km > 3.0:
            shape_cap = max(38.0, min(55.0, v_line * 0.88))
        elif dist_to_hold_km > 1.5:
            shape_cap = max(28.0, min(42.0, v_line * 0.72))
        elif dist_to_hold_km > 0.7:
            shape_cap = max(18.0, min(30.0, v_line * 0.55))
        else:
            shape_cap = max(10.0, min(20.0, v_line * 0.40))
        soft_cap_kmh = min(v_line, shape_cap, max(10.0, v_time_kmh * 1.10), v_brake_kmh)
        try:
            train.approach_soft_front_train_no = str(getattr(front, "train_no", "") or "")
            train.approach_soft_front_head_km = float(getattr(front, "head_km", -1.0) or -1.0)
        except Exception:
            pass
        return (float(max(8.0, soft_cap_kmh)), float(hold_km), int(st_idx))

    def _compute_restricted_hold_for_train(self, idx_in_sorted: int, sorted_trains: List[Train]) -> Optional[Tuple[float, int]]:
        if not bool(getattr(self.cfg, "restricted_approach_enable", True)):
            return None
        if idx_in_sorted <= 0 or idx_in_sorted >= len(sorted_trains):
            return None
        train = sorted_trains[idx_in_sorted]
        if str(getattr(train, "state", "") or "") != "RUN":
            return None
        try:
            st_idx = int(self._train_target_station_idx(train))
        except Exception:
            return None
        if st_idx < 0 or st_idx >= len(self.stations):
            return None
        if str(getattr(train, "passby_role", "") or "") == "pass" and int(getattr(train, "passby_station_idx", -1)) == st_idx:
            return None

        front = sorted_trains[idx_in_sorted - 1]
        front_state = str(getattr(front, "state", "") or "")
        if front_state not in ("RUN", "DWELL"):
            return None

        station_km = float(self.stations[st_idx].km)
        front_dwell_here = bool(front_state == "DWELL" and int(getattr(front, "dwell_station_idx", -1)) == st_idx)
        front_same_target = False
        if front_state == "RUN":
            try:
                front_same_target = int(self._train_target_station_idx(front)) == st_idx
            except Exception:
                front_same_target = False
        if not (front_dwell_here or front_same_target):
            return None

        front_track = str(getattr(front, "track_slot", "MAIN") or "MAIN")
        if front_dwell_here and front_track == "LOOP":
            return None
        if str(getattr(front, "passby_role", "") or "") == "yield" and int(getattr(front, "passby_station_idx", -1)) == st_idx and front_track == "LOOP":
            return None

        if front_state == "RUN":
            dist_front_to_station = float(station_km - float(getattr(front, "head_km", 0.0) or 0.0))
            if dist_front_to_station < -1e-6:
                return None
            commit_km = self._derive_passby_commit_km()
            if dist_front_to_station > commit_km:
                return None

        hold_margin_km = self._derive_restricted_hold_margin_km()
        hold_km = float(max(float(self.line_start_km), station_km - hold_margin_km))
        if hold_km >= station_km - 1e-6:
            hold_km = float(max(float(self.line_start_km), station_km - 0.03))
        return (hold_km, st_idx)

    def _compute_eoa_km_for_train(self, idx_in_sorted: int, sorted_trains: List[Train]) -> float:
        """
        EOA = min(终点, 前车尾部-安全余量)，并做CTCS2风格的虚拟分区离散。
        补充：若本站未批准越行且前车已提交/占用 MAIN，则后车的控制目标提前收束到站外 hold 点，
        避免“直到站口才被 ATP 硬拦停”。
        关键修复：若EOA就是终点/hold点，则保持精确，不做向下取整。
        """
        train = sorted_trains[idx_in_sorted]
        self._clear_restricted_hold_for_train(train)

        stop_km = self._train_target_km(train)
        safety_km = self.cfg.safety_margin_m / 1000.0

        eoa = stop_km
        if idx_in_sorted > 0:
            front = sorted_trains[idx_in_sorted - 1]
            # Pass-by: if front train is dwelling in LOOP track, it does not constrain MAIN.
            if not (str(getattr(front, 'state', '')) == 'DWELL' and str(getattr(front, 'track_slot', 'MAIN')) == 'LOOP'):
                front_tail_km = front.head_km - (front.length_m / 1000.0)
                eoa = min(eoa, front_tail_km - safety_km)

        hold_info = self._compute_restricted_hold_for_train(int(idx_in_sorted), sorted_trains)
        hold_km = None
        if hold_info is not None:
            hold_km, hold_station_idx = hold_info
            try:
                train.approach_hold_active = True
                train.approach_hold_station_idx = int(hold_station_idx)
                train.approach_hold_km = float(hold_km)
            except Exception:
                pass
            eoa = min(eoa, float(hold_km))

        eoa = min(eoa, stop_km)

        # 终点授权 / 受限接近 hold 点：保持精确
        if abs(eoa - stop_km) < 1e-9:
            return stop_km
        if hold_km is not None and abs(eoa - float(hold_km)) < 1e-9:
            return float(hold_km)

        blk_km = max(1.0, float(self.cfg.virtual_block_len_m)) / 1000.0
        return math.floor(eoa / blk_km) * blk_km
    def _speed_limit_at_kmh(self, x_km: float, sim_clock_s: int) -> float:
        """当前位置有效限速（km/h）= min(全局上限, 分段限速, 生效TSR)。"""
        v = float(self.cfg.line_speed_limit_kmh)

        # 分段永久限速
        for seg in self.cfg.speed_profile:
            if seg.contains(x_km):
                v = min(v, float(seg.v_limit_kmh))

        # Temporary speed restrictions.
        for ev in self.cfg.tsr_events:
            if ev.is_active(sim_clock_s) and ev.covers(x_km):
                v = min(v, float(ev.v_limit_kmh))

        # Disturbance-script TSR rules.
        for rule in self._active_script_tsr_rules(int(sim_clock_s)):
            try:
                if rule.covers_km(float(x_km)):
                    v = min(v, float(rule.value))
            except Exception:
                continue

        return max(0.0, v)
    def _tsr_active_here(self, x_km: float, sim_clock_s: int) -> Optional[TSREvent]:
        """返回当前位置正在生效的 TSR（若多条重叠，取最严格的那条）。"""
        best: Optional[TSREvent] = None
        for ev in self.cfg.tsr_events:
            if ev.is_active(sim_clock_s) and ev.covers(x_km):
                if best is None or float(ev.v_limit_kmh) < float(best.v_limit_kmh):
                    best = ev
        for rule in self._active_script_tsr_rules(int(sim_clock_s)):
            try:
                if rule.covers_km(float(x_km)):
                    ev2 = TSREvent(int(rule.t_start_s), int(rule.t_end_s), float(rule.x_from_km), float(rule.x_to_km), float(rule.value), str(rule.reason or "ScriptTSR"))
                    if best is None or float(ev2.v_limit_kmh) < float(best.v_limit_kmh):
                        best = ev2
            except Exception:
                continue
        return best
    def _get_speed_limit_table(self, sim_clock_s: int) -> Tuple[List[float], List[float]]:
        """构建（并缓存）线路在当前时刻的分段限速表：breakpoints 与每段限速。"""
        if self._speed_limit_cache_clock_s == sim_clock_s and self._speed_limit_cache_table is not None:
            return self._speed_limit_cache_table

        bps = {float(self.line_start_km), float(self.line_end_km)}

        # 永久分段
        for seg in self.cfg.speed_profile:
            bps.add(max(float(self.line_start_km), min(float(self.line_end_km), float(seg.x_from_km))))
            bps.add(max(float(self.line_start_km), min(float(self.line_end_km), float(seg.x_to_km))))

        # 生效 TSR
        for ev in self.cfg.tsr_events:
            if ev.is_active(sim_clock_s):
                bps.add(max(float(self.line_start_km), min(float(self.line_end_km), float(ev.x_from_km))))
                bps.add(max(float(self.line_start_km), min(float(self.line_end_km), float(ev.x_to_km))))
        for rule in self._active_script_tsr_rules(int(sim_clock_s)):
            try:
                bps.add(max(float(self.line_start_km), min(float(self.line_end_km), float(rule.x_from_km))))
                bps.add(max(float(self.line_start_km), min(float(self.line_end_km), float(rule.x_to_km))))
            except Exception:
                continue

        bp_sorted = sorted(bps)
        limits: List[float] = []
        for i in range(len(bp_sorted) - 1):
            x1, x2 = bp_sorted[i], bp_sorted[i + 1]
            mid = (x1 + x2) * 0.5
            limits.append(self._speed_limit_at_kmh(mid, sim_clock_s))

        self._speed_limit_cache_clock_s = sim_clock_s
        self._speed_limit_cache_table = (bp_sorted, limits)
        return self._speed_limit_cache_table
    @staticmethod
    def _v_allow_to_target_ms(dist_m: float, v_target_ms: float, a_brake_ms2: float, brake_delay_s: float) -> float:
        """在距离 dist_m 内（含制动延迟 brake_delay_s），允许的最大初速度 v0（m/s），以保证到达目标点时速度<=v_target_ms。
        使用不等式：v0*td + (v0^2 - vt^2)/(2a) <= dist，解得 v0 <= -a*td + sqrt((a*td)^2 + vt^2 + 2*a*dist)。
        """
        dist_m = max(0.0, float(dist_m))
        a = max(1e-6, float(a_brake_ms2))
        td = max(0.0, float(brake_delay_s))
        vt = max(0.0, float(v_target_ms))
        v0 = -a * td + math.sqrt((a * td) ** 2 + vt ** 2 + 2.0 * a * dist_m)
        # 若无需制动（v0 < vt）则允许保持到 vt
        return max(vt, v0)

    def _speed_limit_supervision_kmh(self, train: Train, sim_clock_s: int) -> float:
        """速度监督限速（km/h）：
        - 当前位置限速为硬上限；
        - 对“即将进入更低限速段”的情况，在前瞻距离内构造紧急制动监督曲线（避免进入低限速段短距离超速）。
        """
        x = float(train.head_km)
        v_perm = self._speed_limit_at_kmh(x, sim_clock_s)

        lookahead_km = max(0.0, float(self.cfg.speed_restriction_lookahead_km))
        if lookahead_km <= 1e-6:
            v = float(v_perm)
            try:
                cap = getattr(train, "speed_cap_kmh", None)
                if cap is not None and float(cap) > 0:
                    v = min(v, float(cap))
            except Exception:
                pass
            return float(max(0.0, v))

        bps, limits = self._get_speed_limit_table(sim_clock_s)

        # 定位当前所在区间
        cur_i = 0
        for i in range(len(bps) - 1):
            if bps[i] <= x < bps[i + 1]:
                cur_i = i
                break
        else:
            cur_i = max(0, min(len(limits) - 1, cur_i))

        a = float(self.cfg.a_emergency_ms2)
        td = float(self.cfg.t_brake_delay_emergency_s)

        # 在前瞻范围内扫描“限速下降”边界，构造监督曲线
        for j in range(cur_i + 1, len(limits)):
            x_boundary = float(bps[j])
            if x_boundary - x > lookahead_km:
                break
            # 只有当新段限速更低时才构成约束
            if limits[j] < limits[j - 1] - 1e-6:
                dist_m = (x_boundary - x) * 1000.0
                vt_ms = float(limits[j]) / 3.6
                v_allow_kmh = self._v_allow_to_target_ms(dist_m, vt_ms, a, td) * 3.6
                v_perm = min(v_perm, v_allow_kmh)

        v = float(v_perm)
        try:
            cap = getattr(train, "speed_cap_kmh", None)
            if cap is not None and float(cap) > 0:
                v = min(v, float(cap))
        except Exception:
            pass
        return float(max(0.0, v))
    def _atp_vmax_kmh(self, train: Train, eoa_km: float, sim_clock_s: int) -> float:
        v_line = self._speed_limit_supervision_kmh(train, sim_clock_s)
        dist_to_eoa_km = eoa_km - train.head_km
        if dist_to_eoa_km <= 0:
            return 0.0

        dist_m = max(0.0, dist_to_eoa_km * 1000.0)

        v_ms = train.speed_kmh / 3.6
        dist_eff = max(0.0, dist_m - v_ms * self.cfg.t_brake_delay_emergency_s)

        v_allow_ms = math.sqrt(2.0 * self.cfg.a_emergency_ms2 * dist_eff)
        v_allow_kmh = v_allow_ms * 3.6

        return min(v_line, v_allow_kmh)
    def _ato_vcmd_kmh(self, train: Train, sim_clock_s: int) -> float:
        """ATO 目标速度 = min(巡航目标, 到站服务制动曲线)

        轻量但更“像 ATO”的实现要点：
        - 外环：用“有效时间法”把（预测/ETA）晚点信号直接映射为更紧的可用时间，从而提升 v_need；
        - 形态：在“略高于目标”场景优先惰行而非比例制动（由 _calc_accel_kmhps 的 coast band 实现）；
        - 追点：晚点显著时临时减小 deadband + 设置最小 dv，避免目标速度被死区吃掉；
        - 安全：最终仍会在 _calc_accel_kmhps 中被 v_atp_max 裁剪。
        """
        # 到目标点剩余距离：默认是下一目标站；若本站不越行且前方 MAIN 已提交/占用，则改为站外 hold 点。
        stop_km = self._train_target_km(train)
        control_stop_km = float(stop_km)
        hold_active = False
        soft_active = False
        soft_cap_kmh = None
        soft_hold_km = -1.0
        self._clear_restricted_soft_for_train(train)
        try:
            hold_active = bool(getattr(train, "approach_hold_active", False)) and int(getattr(train, "approach_hold_station_idx", -1)) == int(self._train_target_station_idx(train))
            hold_km = float(getattr(train, "approach_hold_km", -1.0) or -1.0)
            if hold_active and hold_km > 0.0:
                control_stop_km = float(min(control_stop_km, hold_km))
        except Exception:
            hold_active = False
            control_stop_km = float(stop_km)
        if not hold_active:
            try:
                soft_info = self._compute_restricted_soft_cap_for_train(train, int(sim_clock_s))
                if soft_info is not None:
                    soft_cap_kmh, soft_hold_km, soft_station_idx = soft_info
                    soft_active = True
                    train.approach_soft_active = True
                    train.approach_soft_station_idx = int(soft_station_idx)
                    train.approach_soft_hold_km = float(soft_hold_km)
                    train.approach_soft_vcap_kmh = float(soft_cap_kmh)
            except Exception:
                soft_active = False
                soft_cap_kmh = None
                soft_hold_km = -1.0
        dist_to_stop_km = control_stop_km - train.head_km
        dist_to_stop_m = max(0.0, dist_to_stop_km * 1000.0)

        # Dispatcher effort mode: recover/normal
        effort = self._dispatcher_effort_for_train(train)
        # Approved yielding fronts are not "blocked" trains. Keep them efficient until the normal
        # station/LOOP stopping curve takes over; otherwise advisory mode may make them crawl too early.
        try:
            target_idx_for_passby = int(self._train_target_station_idx(train))
            if (
                str(getattr(train, "passby_role", "") or "") == "yield"
                and int(getattr(train, "passby_station_idx", -1)) == int(target_idx_for_passby)
            ):
                effort = "recover"
        except Exception:
            pass
        if hold_active or soft_active:
            effort = "normal"

        # 到终点剩余计划时间（可能为负：已晚点）
        t_left_s = int(train.arr_sched_s) - int(sim_clock_s)

        # 当前线路限速（含分段限速/TSR）
        v_line = float(self._speed_limit_at_kmh(train.head_km, sim_clock_s))

        # 追点信号：优先使用滚动预测 lateness（P50），没有则退化为 ETA
        lateness_sig = None
        try:
            if bool(getattr(self.cfg, "catchup_use_forecast", True)):
                lateness_sig = getattr(train, "forecast_lateness_p50_s", None)
                if lateness_sig is None:
                    lateness_sig = getattr(train, "forecast_lateness_s", None)
            if lateness_sig is None and getattr(train, "_eta_pred_s", None) is not None:
                lateness_sig = int(train._eta_pred_s) - int(train.arr_sched_s)
        except Exception:
            lateness_sig = None

        late_used_s = int(max(0, int(lateness_sig) if lateness_sig is not None else 0))
        if effort != "recover" or hold_active:
            late_used_s = 0
        # 默认 timing point = “下一目标站到达”：
        #   L = arr_sched_s - early_margin
        #   U = arr_sched_s + late_margin
        # 目标到达时刻：
        #   - 若启用预测：t_target = arr_sched + clamp(lateness_q, -early_margin, late_margin)
        #   - 否则：在 [L,U] 内按 ratio 选择（默认 ratio=0 表示目标落在 L）
        # 允许速度区间（km/h）：
        #   - 不晚到：v >= dist / (U - now)
        #   - 不早到：v <= dist / (L - now)
        # 若区间不可行或 U<=now，则退化为“尽量跑满”（仍会被 ATP 裁剪）。
        use_tw = bool(getattr(self.cfg, "tp_time_window_enable", True))

        tp_early = int(getattr(self.cfg, "tp_early_margin_s", 0) or 0)
        tp_late = int(getattr(self.cfg, "tp_late_margin_s", int(getattr(self.cfg, "kpi_on_time_threshold_s", 60) or 60)) or 0)

        tp_L_s = int(train.arr_sched_s) - int(tp_early)
        tp_U_s = int(train.arr_sched_s) + int(tp_late)

        # 默认目标：按表到达（或在窗内按 ratio）
        t_target_s = int(train.arr_sched_s)

        # Dispatcher normal mode: target the latest acceptable time (U) to avoid active recovery.
        if use_tw and effort != "recover":
            t_target_s = int(tp_U_s)
        
        # 预测目标（优先）
        try:
            if use_tw and (effort == "recover") and bool(getattr(self.cfg, "tp_use_forecast_target", True)):
                q = str(getattr(self.cfg, "tp_forecast_quantile", "p50") or "p50").lower().strip()
                late_q = None
                if q == "p90":
                    late_q = getattr(train, "forecast_lateness_p90_s", None)
                else:
                    late_q = getattr(train, "forecast_lateness_p50_s", None)
                if late_q is None:
                    late_q = getattr(train, "forecast_lateness_s", None)
                if late_q is not None:
                    late_q_i = int(late_q)
                    late_q_i = int(clamp(late_q_i, -int(tp_early), int(tp_late)))
                    t_target_s = int(train.arr_sched_s) + late_q_i
        except Exception:
            pass

        # 若预测不可用：在 [L,U] 内选目标
        try:
            if use_tw and (effort == "recover"):
                has_fc = (getattr(train, "forecast_lateness_s", None) is not None) or                  (getattr(train, "forecast_lateness_p50_s", None) is not None) or                  (getattr(train, "forecast_lateness_p90_s", None) is not None)
                if not has_fc:
                    ratio = float(getattr(self.cfg, "tp_default_target_ratio", 0.0) or 0.0)
                    ratio = float(clamp(ratio, 0.0, 1.0))
                    t_target_s = int(round(float(tp_L_s) + ratio * float(tp_U_s - tp_L_s)))
        except Exception:
            pass

        # 计算 v_need 以及允许速度区间（v_lower, v_upper）
        v_lower = 0.0
        v_upper = float(v_line)

        if use_tw:
            if int(tp_U_s) <= int(sim_clock_s):
                # 已超过时间窗：尽量跑满
                t_eff_s = int(getattr(self.cfg, "catchup_tmin_s", 10) or 10)
                v_need_kmh = float(v_line)
            else:
                # 目标速度：试图命中 t_target_s
                t_to_target = float(max(1.0, float(int(t_target_s) - int(sim_clock_s))))
                v_need_kmh = float((max(0.0, dist_to_stop_km) * 3600.0) / t_to_target)
                v_need_kmh = float(clamp(v_need_kmh, 0.0, v_line))

                # 不晚到：min speed
                try:
                    dtU = float(int(tp_U_s) - int(sim_clock_s))
                    if dtU > 1e-6:
                        v_lower = float((max(0.0, dist_to_stop_km) * 3600.0) / dtU)
                    else:
                        v_lower = float(v_line)
                except Exception:
                    v_lower = 0.0

                # 不早到：max speed（若 L<=now 则不受约束）
                try:
                    dtL = float(int(tp_L_s) - int(sim_clock_s))
                    if dtL > 1e-6:
                        v_upper = float((max(0.0, dist_to_stop_km) * 3600.0) / dtL)
                    else:
                        v_upper = float(v_line)
                except Exception:
                    v_upper = float(v_line)

                v_lower = float(clamp(v_lower, 0.0, v_line))
                v_upper = float(clamp(v_upper, 0.0, v_line))

                # 若窗口不可行，退化为跑满
                if v_lower > v_upper + 1e-6:
                    v_need_kmh = float(v_line)
                else:
                    # 晚点明显时：给 v_need 一个小正偏置，提升可解释性并减少死区影响
                    th = int(getattr(self.cfg, "catchup_late_threshold_s", 10) or 10)
                    if late_used_s > th:
                        v_need_kmh = float(min(v_line, v_need_kmh + float(getattr(self.cfg, "ato_vneed_buffer_kmh", 0.30) or 0.30)))
                    # 把目标速度裁剪到可落窗区间内
                    v_need_kmh = float(clamp(v_need_kmh, v_lower, v_upper))

                t_eff_s = int(max(1, int(t_target_s) - int(sim_clock_s)))

            # 调试/HUD 缓存：time-window 与目标
            try:
                train._tp_L_s = int(tp_L_s)
                train._tp_U_s = int(tp_U_s)
                train._tp_target_s = int(t_target_s)
                train._tp_v_lower_kmh = float(v_lower)
                train._tp_v_upper_kmh = float(v_upper)
            except Exception:
                pass

        else:
            # -------- 外环：有效时间法（Time Control，旧实现保留为回退） --------
            if t_left_s <= 0:
                # 已经到点或超过计划到达：尽量跑满（仍受 ATP 裁剪）
                t_eff_s = int(getattr(self.cfg, "catchup_tmin_s", 10) or 10)
                v_need_kmh = float(v_line)
            else:
                # Dispatcher normal mode: allow lateness margin instead of active recovery
                if effort != "recover":
                    try:
                        tp_late = int(getattr(self.cfg, "tp_late_margin_s", int(getattr(self.cfg, "kpi_on_time_threshold_s", 60) or 60)) or 0)
                        t_left_s = int(train.arr_sched_s) + int(tp_late) - int(sim_clock_s)
                    except Exception:
                        pass

                alpha = float(getattr(self.cfg, "catchup_alpha", 0.70) or 0.70)
                t_min = int(getattr(self.cfg, "catchup_tmin_s", 10) or 10)
                t_eff_s = int(max(t_min, float(t_left_s) - alpha * float(late_used_s)))

                # 按表所需平均速度（km/h）
                v_need_kmh = (max(0.0, dist_to_stop_km) * 3600.0) / max(1e-6, float(t_eff_s))
                v_need_kmh = float(clamp(v_need_kmh, 0.0, v_line))
                v_need_kmh = float(max(float(self.cfg.min_cruise_kmh), v_need_kmh))

                # 晚点明显时：给 v_need 一个小正偏置，提升可解释性并减少死区影响
                th = int(getattr(self.cfg, "catchup_late_threshold_s", 10) or 10)
                if late_used_s > th:
                    v_need_kmh = float(
                        min(v_line, v_need_kmh + float(getattr(self.cfg, "ato_vneed_buffer_kmh", 0.30) or 0.30)))

        # -------- 形态：尽量“惰行而非刹车” --------
        v_cruise = float(v_need_kmh)
        # 若并不晚点（或没有晚点信号），且 v_need 明显低于当前速度，则把目标抬到“当前-惰行带”附近，
        # 让内环以 coast_decel 温和降速，而不是比例制动。
        if late_used_s <= 0:
            try:
                coast_band = float(self.cfg.ato_coast_band_kmh)
                if v_cruise < float(train.speed_kmh) - coast_band:
                    v_cruise = float(max(float(self.cfg.min_cruise_kmh), float(train.speed_kmh) - coast_band))
            except Exception:
                pass

        # -------- 追点：临时更灵敏 + 最小 dv --------
        train._ato_deadband_override = None
        th = int(getattr(self.cfg, "catchup_late_threshold_s", 10) or 10)
        if late_used_s > th:
            try:
                train._ato_deadband_override = float(getattr(self.cfg, "catchup_deadband_kmh", 0.20) or 0.20)
            except Exception:
                train._ato_deadband_override = None

            try:
                min_dv = float(getattr(self.cfg, "catchup_min_dv_kmh", 0.80) or 0.80)
                v_cruise = float(min(v_line, max(v_cruise, float(train.speed_kmh) + min_dv)))
            except Exception:
                pass

        # -------- 到站服务制动曲线（舒适制动上限） --------

        # 说明：这里使用 dist_to_stop_m（不再减去 stop_margin）生成连续的“可停车速度上限”曲线，
        # 避免在 stop_margin 边界处目标速度突降到 0 造成低速卡滞/锯齿。
        dist_eff = max(0.0, dist_to_stop_m)
        v_stop_ms = math.sqrt(2.0 * float(self.cfg.a_service_ms2) * dist_eff) if dist_eff > 0 else 0.0
        v_stop_kmh = float(v_stop_ms * 3.6)

        v_cmd = float(min(v_cruise, v_stop_kmh))
        if soft_active and soft_cap_kmh is not None:
            v_cmd = float(min(v_cmd, float(soft_cap_kmh)))

        # -------- 末端 creep-to-stop（柔性贴站控制） --------
        # 在最后一小段距离内，进一步用更“柔”的停车曲线约束目标速度，确保速度平滑收敛到 0，
        # 同时避免 deadband 把低速刹停吃掉导致长时间爬行。
        creep_dist = float(getattr(self.cfg, "creep_dist_m", 15.0) or 15.0)
        train._ato_creep_active = False
        if dist_to_stop_m <= creep_dist:
            train._ato_creep_active = True
            a_creep = float(getattr(self.cfg, "creep_a_ms2", 0.30) or 0.30)
            v_creep_ms = math.sqrt(2.0 * a_creep * max(0.0, dist_to_stop_m)) if dist_to_stop_m > 0 else 0.0
            v_creep_kmh = float(v_creep_ms * 3.6)
            v_creep_kmh = float(min(float(getattr(self.cfg, "creep_vmax_kmh", 12.0) or 12.0), v_creep_kmh))
            v_cmd = float(min(v_cmd, v_creep_kmh))

        # -------- 目标速度一阶滤波（抑制锯齿） --------
        try:
            tau = float(getattr(self.cfg, "ato_cmd_tau_s", 2.0) or 0.0)
            if tau > 1e-6:
                dt = float(getattr(self, "_last_dt_s", 0.1) or 0.1)
                gamma = float(dt / (tau + dt))
                prev = float(getattr(train, "_ato_vcmd_filt_kmh", v_cmd))
                v_cmd_f = float(prev + gamma * (v_cmd - prev))
                train._ato_vcmd_filt_kmh = float(v_cmd_f)
                v_cmd = float(v_cmd_f)
            else:
                train._ato_vcmd_filt_kmh = float(v_cmd)
        except Exception:
            train._ato_vcmd_filt_kmh = float(v_cmd)
        # HUD/调试：缓存关键中间量，便于解释“为何不加速/为何在惰行”
        try:
            train._ato_control_stop_km = float(control_stop_km)
            train._ato_hold_active = bool(hold_active)
            train._ato_soft_active = bool(soft_active)
            train._ato_soft_vcap_kmh = float(soft_cap_kmh) if soft_cap_kmh is not None else None
            train._ato_soft_hold_km = float(soft_hold_km) if soft_hold_km > 0.0 else None
        except Exception:
            pass
        train._ato_v_need_kmh = float(v_need_kmh)
        train._ato_t_eff_s = int(t_eff_s)
        train._ato_late_used_s = int(late_used_s)
        train._ato_v_cmd_kmh = float(v_cmd)

        return v_cmd
    def _estimate_eta_for_train(self, train: Train, sim_clock_s: int) -> Optional[int]:
        """
        轻量 ETA 预测：仅用于 HUD 显示。
        - 使用当前缓存的 EOA（train._cached_eoa_km）作为前向预测的授权端点
        - 采用较粗预测步长 dt_pred，并内部做 substep 防止 overshoot
        - 只要能在合理步数内到站/移除，返回“预计到达的仿真时钟秒”
        """
        if train.state != "RUN":
            return None

        # 已经在终点附近则直接给当前时间
        if (
                self._train_target_km(
                    train) - train.head_km) <= self.cfg.stop_margin_km and train.speed_kmh <= self.cfg.stop_speed_epsilon_kmh:
            return sim_clock_s

        # 预测步长（越小越精确但越耗；这里每秒才算一次，取 0.5s 平衡）
        dt_pred = 0.5
        max_pred_s = 20 * 60  # 最多预测 20 分钟，避免极端情况下死循环
        max_steps = int(max_pred_s / dt_pred)

        # 拷贝状态做前向仿真（不影响真实列车）
        pos_km = float(train.head_km)
        spd_kmh = float(train.speed_kmh)
        stop_km = float(self._train_target_km(train))

        # 固定使用当前缓存 EOA（避免预测中又牵涉到前车未来位置）
        eoa_km = float(train._cached_eoa_km)

        t = 0.0
        for _ in range(max_steps):
            pred_clock = sim_clock_s + int(round(t))

            # 用同一套 ATO/ATP 计算“预测步”的加速度
            # Build a lightweight train-like state for helper functions.
            tmp = Train(train_no=train.train_no, canvas_id=-1, head_km=pos_km, speed_kmh=spd_kmh,
                        length_m=train.length_m, state="RUN", arr_sched_s=train.arr_sched_s,
                        stop_points=train.stop_points, route_station_indices=train.route_station_indices,
                        route_i=train.route_i,
                        _cached_eoa_km=eoa_km)

            v_atp = self._atp_vmax_kmh(tmp, eoa_km, pred_clock)
            v_cmd = self._ato_vcmd_kmh(tmp, pred_clock)
            a_kmhps = self._calc_accel_kmhps(tmp, v_cmd, v_atp)

            # 预测积分（内部 substep）
            h = 0.05
            n = max(1, int(math.ceil(dt_pred / h)))
            hh = dt_pred / n
            for _j in range(n):
                spd_kmh = max(0.0, spd_kmh + a_kmhps * hh)
                pos_km += (spd_kmh / 3600.0) * hh

                # 到站判据（与真实一致）
                if pos_km >= stop_km:
                    return sim_clock_s + int(round(t))
                dist_left = stop_km - pos_km
                if dist_left <= self.cfg.stop_margin_km and spd_kmh <= self.cfg.stop_speed_epsilon_kmh:
                    return sim_clock_s + int(round(t))

            t += dt_pred

        return None
    def _calc_accel_kmhps(self, train: Train, v_cmd_kmh: float, v_atp_max_kmh: float) -> float:
        """ATO 速度跟踪内环（轻量、 通过 jerk/creep 降低锯齿与低速卡滞）:
        - deadband：小误差不动作（对 dv>0 生效），避免抖动
        - 低速/贴站：对 dv<0 的小误差施加小阻力/惰行减速度，避免速度冻结导致“爬行很久才到站”
        - coast band：略高于目标时优先惰行（小负加速度），而非直接比例制动
        - 牵引/制动：比例控制并限幅（牵引能力/服务制动能力）
        - jerk limit：限制加速度变化率，抑制锯齿速度曲线
        """
        v_target = min(v_cmd_kmh, v_atp_max_kmh)

        # 明显超速（ATP 允许速度之上）→ 紧急制动（不做 jerk 限制）
        if train.speed_kmh > v_atp_max_kmh + 1.0:
            return -self.cfg.a_emergency_ms2 * 3.6

        dv = v_target - train.speed_kmh

        deadband = getattr(train, "_ato_deadband_override", None)
        if deadband is None:
            deadband = self.cfg.ato_deadband_kmh
        deadband = float(deadband)

        coast_band = float(self.cfg.ato_coast_band_kmh)
        creep_active = bool(getattr(train, "_ato_creep_active", False))

        # -------- 计算原始加速度指令（km/h/s） --------
        if abs(dv) <= deadband:
            if dv < 0.0:
                # dv<0 且很小：仍施加小减速度（阻力/末端 creep），避免速度冻结
                decel = float(getattr(self.cfg, "creep_hold_decel_kmhps", 0.30) or 0.30) if creep_active else float(
                    getattr(self.cfg, "rolling_resistance_kmhps", 0.05) or 0.05)
                a_raw = -abs(decel)
            else:
                a_raw = 0.0
        elif dv < 0.0 and abs(dv) <= coast_band:
            a_raw = -float(self.cfg.coast_decel_kmhps)
        else:
            a_raw = float(self.cfg.ato_kp) * float(dv)
            a_up = float(self.cfg.a_accel_ms2) * 3.6
            a_down = -float(self.cfg.a_service_ms2) * 3.6
            a_raw = float(clamp(a_raw, a_down, a_up))

        # -------- jerk 限制（抑制锯齿） --------
        try:
            dt = float(getattr(self, "_last_dt_s", 0.1) or 0.1)
            jerk = float(getattr(self.cfg, "ato_jerk_kmhps2", 2.0) or 0.0)
            if jerk > 1e-6 and dt > 1e-6:
                last = float(getattr(train, "_ato_last_a_kmhps", 0.0) or 0.0)
                max_da = float(jerk * dt)
                a_smooth = float(clamp(a_raw, last - max_da, last + max_da))
                train._ato_last_a_kmhps = float(a_smooth)
                return float(a_smooth)
        except Exception:
            pass

        train._ato_last_a_kmhps = float(a_raw)
        return float(a_raw)
    def refresh_config_snapshot(self) -> SimulationConfig:
        ui = self.owner
        line_name = ""
        try:
            if hasattr(ui, "line_name_var"):
                line_name = str(ui.line_name_var.get()).strip()
        except Exception:
            line_name = ""
        if not line_name:
            line_name = str(getattr(ui, "railway_profile_key", "") or "")
        self.config = SimulationConfig(
            signalling=ui.cfg,
            stations=list(getattr(ui, "stations", []) or []),
            railway_profile_key=str(getattr(ui, "railway_profile_key", "") or ""),
            paper_variant_code=str(getattr(ui, "paper_variant_code", "") or ""),
            recovery_policy_code=str(getattr(ui, "recovery_policy_code", "") or ""),
            timetable_path=getattr(ui, "timetable_path", None),
            line_name=line_name,
            line_length_km=float(getattr(ui, "line_len_km", 0.0) or 0.0),
            time_scale=float(getattr(ui, "time_scale", 1.0) or 1.0),
            log_period_s=float(getattr(ui, "log_period_s", 1.0) or 1.0),
            run_id=str(getattr(ui, "run_id", "") or ""),
            metadata={
                "station_count": len(getattr(ui, "stations", []) or []),
                "custom_line_json_path": getattr(ui, "_custom_line_json_path", None),
                "scenario_template": str(getattr(ui, "_current_scenario_template_cn", "") or ""),
                "disturbance_script": str(getattr(ui, "_current_disturbance_script_cn", "") or ""),
            },
        )
        ui.simulation_config = self.config
        return self.config

    def refresh_state_snapshot(self) -> SimulationState:
        ui = self.owner
        self.state.run_id = str(getattr(ui, "run_id", self.state.run_id) or "")
        self.state.running = bool(getattr(ui, "running", self.state.running))
        self.state.has_started = bool(getattr(ui, "has_started", self.state.has_started))
        self.state.timetable_loaded = bool(getattr(ui, "timetable_loaded", self.state.timetable_loaded))
        self.state.sim_elapsed_s = float(getattr(ui, "sim_elapsed_s", self.state.sim_elapsed_s) or 0.0)
        self.state.sim_start_clock_s = getattr(ui, "sim_start_clock_s", self.state.sim_start_clock_s)
        self.state.last_sim_clock_s = getattr(ui, "_last_sim_clock_s", self.state.last_sim_clock_s)
        self.state.authority_accum_s = float(getattr(ui, "_authority_accum_s", self.state.authority_accum_s) or 0.0)
        self.state.forecast_accum_s = float(getattr(ui, "_forecast_accum_s", self.state.forecast_accum_s) or 0.0)
        self.state.log_accum_s = float(getattr(ui, "_log_accum_s", self.state.log_accum_s) or 0.0)
        self.state.has_log_cached = bool(getattr(ui, "_has_log_cached", self.state.has_log_cached))
        self.state.last_dt_s = float(getattr(ui, "_last_dt_s", self.state.last_dt_s) or 0.0)
        self.state.plans = getattr(ui, "plans", self.state.plans)
        self.state.trains = getattr(ui, "trains", self.state.trains)
        self.state.completed_runs = getattr(ui, "completed_runs", self.state.completed_runs)
        self.state.speed_log = getattr(ui, "speed_log", self.state.speed_log)
        self.state.disturbance_audit_log = getattr(ui, "disturbance_audit_log", self.state.disturbance_audit_log)
        self.state.passby_decision_log = getattr(ui, "passby_decision_log", self.state.passby_decision_log)
        self.state.perf_run = getattr(ui, "_perf_run", self.state.perf_run)
        self.state.metadata = {
            "follow_view": bool(getattr(ui, "is_follow_view", False)),
            "active_train_numbers": [str(getattr(t, "train_no", "") or "") for t in (self.state.trains or [])],
            "passby_chain_pending_count": len(getattr(ui, "_passby_chain_pending", {}) or {}),
            "disturbance_rule_state_count": len(getattr(ui, "_disturbance_rule_state", {}) or {}),
            "forecast_cache_rows": len(getattr(ui, "_forecast_cache_rows", []) or []),
            "prediction_summary_rows": len(getattr(ui, "_prediction_cache_summary_rows", []) or []),
        }
        self._bind_runtime_references()
        ui.simulation_state = self.state
        return self.state

    def publish_snapshots(self):
        self.refresh_config_snapshot()
        self.refresh_state_snapshot()

    def get_preset_info(self) -> Dict[str, Any]:
        ui = self.owner
        return {
            "railway_profile": str(ui.railway_profile_var.get()) if hasattr(ui, "railway_profile_var") else getattr(ui, "railway_profile_key", ""),
            "line_preset": str(ui.line_preset_var.get()) if hasattr(ui, "line_preset_var") else "",
            "speed_profile_preset": str(ui.speed_profile_var.get()) if hasattr(ui, "speed_profile_var") else "",
            "tsr_scenario": str(ui.tsr_scenario_var.get()) if hasattr(ui, "tsr_scenario_var") else "",
            "dwell_scenario": str(ui.dwell_scenario_var.get()) if hasattr(ui, "dwell_scenario_var") else "",
        }

    def gather_run_records(self) -> List[TrainRunRecord]:
        ui = self.owner
        recs: List[TrainRunRecord] = []
        recs.extend((self.completed_runs or {}).values())
        for t in list(self.trains or []):
            if not getattr(t, "stop_points", None):
                continue
            recs.append(
                TrainRunRecord(
                    train_no=str(getattr(t, "train_no", "") or ""),
                    stop_points=list(getattr(t, "stop_points", []) or []),
                    actual_arr_s=list(getattr(t, "actual_arr_s", []) or []),
                    actual_dep_s=list(getattr(t, "actual_dep_s", []) or []),
                    dwell_extra_by_stop_s=list(getattr(t, "dwell_extra_by_stop_s", []) or []),
                    stop_event_semantics_by_stop=list(getattr(t, "stop_event_semantics_by_stop", []) or []),
                    movement_semantics_by_stop=list(getattr(t, "movement_semantics_by_stop", []) or []),
                    passby_role_by_stop=list(getattr(t, "passby_role_by_stop", []) or []),
                    passby_skip_stop_by_stop=list(getattr(t, "passby_skip_stop_by_stop", []) or []),
                    track_role_by_stop=list(getattr(t, "track_role_by_stop", []) or []),
                    semantics_source_by_stop=list(getattr(t, "semantics_source_by_stop", []) or []),
                )
            )
        uniq: Dict[str, TrainRunRecord] = {}
        for r in recs:
            uniq[r.train_no] = r
        return list(uniq.values())

    def build_results_rows(self) -> List[dict]:
        ui = self.owner
        return build_results_rows(
            recs=self.gather_run_records(),
            stations=list(getattr(ui, "stations", []) or []),
            run_id=str(self.state.run_id or getattr(ui, "run_id", "") or ""),
            format_clock=ui._format_clock,
        )

    def compute_kpi_payload(self) -> dict:
        ui = self.owner
        rows = self.build_results_rows()
        report = compute_kpi_report(
            rows=rows,
            cfg=ui.cfg,
            run_id=str(self.state.run_id or getattr(ui, "run_id", "") or ""),
            timetable_path=str(getattr(ui, "timetable_path", "") or ""),
            preset_info=self.get_preset_info(),
        )
        report["kpi"]["kpi"]["smoothness"] = aggregate_smoothness_from_records(self.gather_run_records())
        return report

    def build_run_export_snapshot(self, *, export_async: bool, export_svg: bool, export_pdf: bool, copy_inputs: bool) -> dict:
        ui = self.owner
        scenario_override = ui._build_current_scenario_context(
            export_async=bool(export_async),
            export_svg=bool(export_svg),
            export_pdf=bool(export_pdf),
            copy_inputs=bool(copy_inputs),
        )
        try:
            recs_snapshot = self.gather_run_records()
        except Exception:
            recs_snapshot = []
        try:
            stations_snapshot = copy.deepcopy(list(getattr(ui, "stations", []) or []))
        except Exception:
            stations_snapshot = list(getattr(ui, "stations", []) or [])
        try:
            cfg_snapshot = copy.deepcopy(ui.cfg)
        except Exception:
            cfg_snapshot = ui.cfg
        try:
            perf_snapshot = dict(ui._get_perf_summary())
        except Exception:
            perf_snapshot = {}
        try:
            decision_rows_snapshot = copy.deepcopy(list(getattr(ui, "passby_decision_log", []) or []))
        except Exception:
            decision_rows_snapshot = list(getattr(ui, "passby_decision_log", []) or [])
        try:
            disturbance_audit_snapshot = copy.deepcopy(list(getattr(ui, "disturbance_audit_log", []) or []))
        except Exception:
            disturbance_audit_snapshot = list(getattr(ui, "disturbance_audit_log", []) or [])
        try:
            disturbance_script_snapshot = copy.deepcopy(ui._current_disturbance_script_definition())
        except Exception:
            disturbance_script_snapshot = ui._current_disturbance_script_definition()
        return {
            "scenario_override": scenario_override,
            "preset_info": self.get_preset_info(),
            "recs_snapshot": recs_snapshot,
            "stations_snapshot": stations_snapshot,
            "cfg_snapshot": cfg_snapshot,
            "perf_snapshot": perf_snapshot,
            "timetable_path_snapshot": str(getattr(ui, "timetable_path", "") or ""),
            "decision_rows_snapshot": decision_rows_snapshot,
            "disturbance_audit_snapshot": disturbance_audit_snapshot,
            "disturbance_script_snapshot": disturbance_script_snapshot,
        }

    def export_kpi_reports(self, out_dir: str) -> Tuple[str, str]:
        ui = self.owner
        payload = self.compute_kpi_payload()
        rows = payload["rows"]
        ui._last_results_rows = rows
        kpi = payload["kpi"]
        ui._kpi_cache = kpi

        tree = ui._ensure_export_tree(out_dir)
        reports_dir = tree["reports"]
        debug_dir = tree["debug"]

        csv_path = os.path.join(reports_dir, "results_summary.csv")
        json_path = os.path.join(out_dir, "kpi.json")
        station_event_csv_path = os.path.join(reports_dir, "station_event_log.csv")
        passby_decision_csv_path = os.path.join(reports_dir, "passby_decision_log.csv")

        if rows:
            fields = list(rows[0].keys())
        else:
            fields = [
                "run_id", "train_no", "stop_idx", "station_id", "station_name",
                "arr_plan_s", "arr_plan", "arr_sim_s", "arr_sim", "e_arr_s",
                "dep_plan_s", "dep_plan", "dep_sim_s", "dep_sim", "e_dep_s",
                "dwell_plan_s", "dwell_sim_s", "dwell_err_s", "dwell_extra_s",
                "sec_plan_s", "sec_sim_s", "sec_err_s",
                "event_semantics", "movement_semantics", "passby_role", "passby_skip_stop",
                "station_track_role", "semantics_source", "has_real_dwell",
                "is_origin_stop", "is_terminal_stop",
            ]
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in rows:
                w.writerow(r)

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(kpi, f, ensure_ascii=False, indent=2)

        if not rows:
            try:
                dbg = {
                    "run_id": str(getattr(ui, "run_id", "") or ""),
                    "n_records": len(self.gather_run_records()),
                }
                safe_write_json(os.path.join(debug_dir, "kpi_debug.json"), dbg)
            except Exception:
                pass

        ui._last_station_event_log_path = ""
        ui._last_passby_decision_log_path = ""
        ui._last_disturbance_audit_csv_path = ""
        station_events: List[dict] = []
        decision_rows = list(getattr(ui, "passby_decision_log", []) or [])
        try:
            station_events = build_station_event_log(rows=rows, format_clock=ui._format_clock)
            event_fields = list(station_events[0].keys()) if station_events else [
                "run_id", "train_no", "stop_idx", "station_id", "station_name",
                "event_kind", "sim_time_s", "sim_time", "event_semantics", "movement_semantics",
                "passby_role", "passby_skip_stop", "station_track_role", "semantics_source",
                "has_real_dwell", "arr_plan_s", "dep_plan_s", "arr_sim_s", "dep_sim_s", "dwell_sim_s",
                "e_arr_s", "e_dep_s", "arr_delay_s", "dep_delay_s",
                "station_event_seq", "prev_event_kind", "prev_train_no", "delta_from_prev_s",
            ]
            with open(station_event_csv_path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=event_fields)
                w.writeheader()
                for ev in station_events:
                    w.writerow(ev)
            ui._last_station_event_log_path = station_event_csv_path
        except Exception:
            ui._last_station_event_log_path = ""

        try:
            dec_fields = list(decision_rows[0].keys()) if decision_rows else [
                "run_id", "decision_time_s", "decision_time", "station_idx", "station_id", "station_name",
                "front_train", "rear_train", "candidate_action", "best_action", "selected_action", "applied",
                "score_improve_vs_none", "total_score", "term_cost", "priority_cost", "tp_cost",
                "front_sacrifice_cost", "headway_cost", "control_cost", "front_term_late_s", "rear_term_late_s",
                "front_down_late_s", "rear_down_late_s", "front_extra_hold_s", "yield_extra_wait_s",
                "eta_mode", "timeout_grace_time_s", "timeout_grace_time", "timeout_grace_dist_km",
                "timeout_grace_eta_s", "rear_train_distance_to_station_at_timeout_km",
                "rear_train_eta_to_station_at_timeout_s",
                "planned_headway_terminal_s", "pred_headway_terminal_s", "infeasible",
            ]
            with open(passby_decision_csv_path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=dec_fields)
                w.writeheader()
                for ev in decision_rows:
                    w.writerow(ev)
            ui._last_passby_decision_log_path = passby_decision_csv_path
        except Exception:
            ui._last_passby_decision_log_path = ""

        try:
            ui._last_disturbance_audit_csv_path, _dist_script_snapshot_path = ui._write_disturbance_audit_files(out_dir=out_dir)
        except Exception:
            ui._last_disturbance_audit_csv_path = ""
            _dist_script_snapshot_path = ""
        try:
            ui._last_run_graph_paths = ui._export_run_graph_files(out_dir=out_dir, rows=rows)
        except Exception:
            ui._last_run_graph_paths = []
        try:
            ui._last_heatmap_paths = ui._export_delay_heatmap_files(out_dir=out_dir, rows=rows)
        except Exception:
            ui._last_heatmap_paths = []
        try:
            ui._last_copied_inputs = ui._maybe_copy_inputs(out_dir=out_dir)
        except Exception:
            ui._last_copied_inputs = []

        perf = ui._get_perf_summary()
        scenario = ui._build_current_scenario_context()
        readable_path = ""
        try:
            readable_path = ui._write_localized_readable_workbook(
                out_dir,
                rows=rows,
                station_events=station_events,
                decision_rows=decision_rows,
                kpi=kpi,
                perf=perf,
                scenario=scenario,
            )
        except Exception as e:
            try:
                ui._write_export_error_log(out_dir, "export_readable_report_sync", err=e, tb_text=traceback.format_exc())
            except Exception:
                pass
            readable_path = ""
        ui._last_readable_report_path = readable_path

        ui._last_manifest_path = ""
        try:
            extra = []
            extra.extend(list(getattr(ui, "_last_run_graph_paths", []) or []))
            extra.extend(list(getattr(ui, "_last_heatmap_paths", []) or []))
            if getattr(ui, "_last_station_event_log_path", ""):
                extra.append(str(getattr(ui, "_last_station_event_log_path", "")))
            if getattr(ui, "_last_passby_decision_log_path", ""):
                extra.append(str(getattr(ui, "_last_passby_decision_log_path", "")))
            if getattr(ui, "_last_disturbance_audit_csv_path", ""):
                extra.append(str(getattr(ui, "_last_disturbance_audit_csv_path", "")))
            if str(locals().get("_dist_script_snapshot_path", "") or ""):
                extra.append(str(locals().get("_dist_script_snapshot_path", "") or ""))
            extra.extend(list(getattr(ui, "_last_copied_inputs", []) or []))
            if readable_path:
                extra.append(readable_path)
            ui._last_manifest_path = ui._export_manifest_and_metrics(
                out_dir=out_dir,
                csv_path=csv_path,
                json_path=json_path,
                kpi=kpi,
                extra_artifacts=extra,
                perf_override=perf,
            )
        except Exception as e:
            ui._last_manifest_path = ""
            try:
                ui._write_export_error_log(out_dir, "export_manifest_sync", err=e, tb_text=traceback.format_exc())
            except Exception:
                pass

        self.refresh_state_snapshot()
        return csv_path, json_path

    def set_running(self, running: bool):
        running = bool(running)
        self.__dict__.pop("running", None)
        try:
            self.state.running = running
        except Exception:
            pass
        try:
            self.owner.running = running
        except Exception:
            pass
        self.refresh_state_snapshot()

    def _build_perf_run_template(self, *, started: bool) -> Dict[str, Any]:
        return {
            "wall_start": time.perf_counter() if started else None,
            "wall_end": None,
            "frames": 0,
            "steps_running": 0,
            "dt_real_sum_s": 0.0,
            "dt_sim_sum_s": 0.0,
        }

    def _reset_plan_spawn_flags(self):
        for p in getattr(self.owner, "plans", []) or []:
            try:
                p.spawned = False
            except Exception:
                pass

    def _reset_runtime_buffers(self, *, clear_completed_runs: bool, clear_audit_logs: bool = True, rebuild_services: bool = False):
        ui = self.owner
        self.sim_elapsed_s = 0.0
        self.authority_accum_s = 0.0
        self.forecast_accum_s = 0.0
        self.log_accum_s = 0.0
        self.has_log_cached = False
        self.last_sim_clock_s = None
        self._speed_limit_cache_clock_s = None
        self._speed_limit_cache_table = None
        ui._last_sim_clock_s = None
        ui._speed_limit_cache_clock_s = None
        ui._speed_limit_cache_table = None

        try:
            self.speed_log.clear()
        except Exception:
            self.speed_log = {}

        if clear_completed_runs:
            try:
                self.completed_runs.clear()
            except Exception:
                self.completed_runs = {}
            ui._kpi_cache = None

        if clear_audit_logs:
            self.passby_decision_log = []
            ui._last_passby_decision_log_path = ""
            ui._passby_chain_pending = {}
            ui._passby_decision_locks = {}
            ui._passby_decision_seq = 0
            ui._passby_decision_log_index = {}
            self.disturbance_audit_log = []
            ui._disturbance_rule_state = {}
            ui._last_disturbance_audit_csv_path = ""

        if rebuild_services:
            ui.rng = random.Random(int(getattr(ui.cfg, "random_seed", 0) or 0))
            self._bind_prediction_service()

        self.clear_all_trains()
        try:
            ui.exit_follow_view()
        except Exception:
            pass

    def clear_all_trains(self):
        ui = self.owner
        for t in list(self.trains or []):
            try:
                ui.canvas.delete(t.canvas_id)
            except Exception:
                pass
        self.trains.clear()
        try:
            ui._init_station_slots()
        except Exception:
            pass
        ui._train_item_to_ref.clear()
        self.refresh_state_snapshot()

    def start_run(self) -> bool:
        ui = self.owner
        if not getattr(ui, "timetable_loaded", False):
            return False
        try:
            if hasattr(ui, "seed_var"):
                ui.cfg.random_seed = int(str(ui.seed_var.get()).strip())
        except Exception:
            pass
        ui.rng = random.Random(int(getattr(ui.cfg, "random_seed", 0) or 0))
        self._bind_prediction_service()
        ui._kpi_cache = None
        ui._apply_restriction_presets()
        try:
            ui._apply_paper_variant_to_cfg()
        except Exception:
            pass
        self.has_started = True
        try:
            ui._perf_run = self._build_perf_run_template(started=True)
        except Exception:
            pass
        self.refresh_config_snapshot()
        self.set_running(True)
        self.refresh_state_snapshot()
        return True

    def pause_toggle(self) -> bool:
        ui = self.owner
        if not getattr(ui, "timetable_loaded", False) or not getattr(ui, "has_started", False):
            return bool(getattr(ui, "running", False))
        self.set_running(not bool(getattr(ui, "running", False)))
        return bool(getattr(ui, "running", False))

    def reset_runtime(self) -> bool:
        ui = self.owner
        if not getattr(ui, "timetable_loaded", False):
            return False
        self._reset_plan_spawn_flags()
        try:
            ui._perf_run = self._build_perf_run_template(started=False)
        except Exception:
            pass
        self._reset_runtime_buffers(clear_completed_runs=False, clear_audit_logs=True, rebuild_services=False)
        self.has_started = False
        self.set_running(False)
        ui._update_plot_train_choices(keep_current=True)
        self.run_id = ui._new_run_id()
        self.publish_snapshots()
        return True

    def reset_for_line_change(self):
        ui = self.owner
        self._reset_plan_spawn_flags()
        self._reset_runtime_buffers(clear_completed_runs=False, clear_audit_logs=True, rebuild_services=False)
        self.has_started = False
        self.set_running(False)
        self.publish_snapshots()

    def load_timetable(self, path: str, plans: List[TrainPlan], start_clock: int) -> bool:
        ui = self.owner
        prev_actual = -10 ** 9
        for p in plans:
            p.dep_actual_s = max(p.dep_sched_s, prev_actual + ui.cfg.min_dispatch_headway_s)
            prev_actual = p.dep_actual_s
            p.spawned = False

        self.plans = plans
        ui._update_plot_train_choices(keep_current=False)
        ui._update_disturbance_train_choices(keep_current=False)
        self.sim_start_clock_s = int(start_clock)
        self.timetable_loaded = True
        ui.timetable_path = path
        self.run_id = ui._new_run_id()
        try:
            ui._perf_run = self._build_perf_run_template(started=False)
        except Exception:
            pass
        self._reset_runtime_buffers(clear_completed_runs=True, clear_audit_logs=True, rebuild_services=True)
        self.has_started = False
        self.set_running(False)
        self.publish_snapshots()
        return True

    def _build_train_stop_points(self, plan: TrainPlan) -> List[StopPoint]:
        ui = self.owner
        stop_points: List[StopPoint] = []
        for sp in getattr(plan, "stops", []) or []:
            key = str(getattr(sp, "station", "") or "").strip()
            idx = getattr(ui, "station_key_to_idx", {}).get(key)
            if idx is None:
                continue
            station_id = str(ui.stations[int(idx)].station_id).strip()
            stop_points.append(
                StopPoint(
                    station_key=station_id,
                    station_idx=int(idx),
                    arr_sched_s=getattr(sp, "arr_sched_s", None),
                    dep_sched_s=getattr(sp, "dep_sched_s", None),
                )
            )

        if len(stop_points) < 2:
            stop_points = [
                StopPoint(
                    station_key=str(ui.stations[0].station_id),
                    station_idx=0,
                    arr_sched_s=None,
                    dep_sched_s=plan.dep_sched_s,
                ),
                StopPoint(
                    station_key=str(ui.stations[-1].station_id),
                    station_idx=len(ui.stations) - 1,
                    arr_sched_s=plan.arr_sched_s,
                    dep_sched_s=None,
                ),
            ]
        return stop_points

    def _create_runtime_train(self, plan: TrainPlan, sim_clock_s: int) -> Tuple[int, Train]:
        ui = self.owner
        item = ui.create_train_shape()
        stop_points = self._build_train_stop_points(plan)
        route_station_indices = [int(x.station_idx) for x in stop_points]
        route_i = 1 if len(route_station_indices) >= 2 else 0

        head_km = float(ui.stations[int(route_station_indices[0])].km)
        nxt_arr = None
        if 0 <= route_i < len(stop_points):
            nxt_arr = stop_points[route_i].arr_sched_s or stop_points[route_i].dep_sched_s
        if nxt_arr is None:
            nxt_arr = plan.arr_sched_s

        train = Train(
            train_no=plan.train_no,
            canvas_id=item,
            head_km=head_km,
            speed_kmh=0.0,
            length_m=ui.cfg.train_length_m,
            state="RUN",
            arr_sched_s=int(nxt_arr),
            stop_points=stop_points,
            route_station_indices=route_station_indices,
            route_i=int(route_i),
        )

        try:
            pend = getattr(ui, "_pending_disturb_by_train", {}).get(str(getattr(train, "train_no", "")), None)
            if isinstance(pend, dict):
                if pend.get("speed_cap_kmh", None) is not None:
                    train.speed_cap_kmh = float(pend.get("speed_cap_kmh"))
                if int(pend.get("extra_dwell_pending_s", 0) or 0) > 0:
                    train.extra_dwell_pending_s = int(pend.get("extra_dwell_pending_s", 0) or 0)
                    train.extra_dwell_station_idx = int(pend.get("extra_dwell_station_idx", -1) or -1)
                    pend["extra_dwell_pending_s"] = 0
                    pend["extra_dwell_station_idx"] = -1
        except Exception:
            pass

        nstops = len(stop_points)
        train.actual_arr_s = [None] * nstops
        train.actual_dep_s = [None] * nstops
        train.dwell_extra_by_stop_s = [0] * nstops
        _ensure_stop_semantic_buffers(train, nstops)
        if nstops > 0:
            train.actual_dep_s[0] = int(sim_clock_s)
            _record_stop_semantics(
                train,
                0,
                event_semantics="origin",
                movement_semantics="dep_origin",
                passby_role="none",
                passby_skip_stop=False,
                track_role="MAIN",
                source="runtime_origin",
            )

        train._cached_eoa_km = float(ui._train_target_km(train))
        return item, train

    def spawn_due_trains(self, sim_clock_s: int) -> bool:
        ui = self.owner
        spawned_any = False
        for p in getattr(ui, "plans", []) or []:
            if getattr(p, "spawned", False):
                continue
            if int(sim_clock_s) < int(getattr(p, "dep_actual_s", 0) or 0):
                continue
            item, train = self._create_runtime_train(p, int(sim_clock_s))
            ui.trains.append(train)
            ui._train_item_to_ref[item] = train
            p.spawned = True
            ui.render_train(train)
            spawned_any = True
        return spawned_any

    def remove_finished_trains(self) -> int:
        ui = self.owner
        kept: List[Train] = []
        removed = 0
        for t in list(self.trains or []):
            if getattr(t, "state", "") == "REMOVED":
                try:
                    self._stash_completed_run(t)
                except Exception:
                    pass
                try:
                    ui.canvas.delete(t.canvas_id)
                except Exception:
                    pass
                ui._train_item_to_ref.pop(getattr(t, "canvas_id", None), None)
                if getattr(ui, "follow_train", None) is t:
                    try:
                        ui.exit_follow_view()
                    except Exception:
                        pass
                removed += 1
            else:
                kept.append(t)
        self.trains = kept
        return removed

    def log_speed_samples(self, sim_clock_s: int):
        ui = self.owner
        t_rel = float(self.sim_elapsed_s or 0.0)
        for tr in self.trains or []:
            v_lim = self.speed_limit_at_kmh(tr.head_km, int(sim_clock_s))
            try:
                target_idx = int(self._train_target_station_idx(tr))
            except Exception:
                target_idx = -1
            target_station = ""
            try:
                if 0 <= target_idx < len(self.stations):
                    target_station = str(getattr(self.stations[target_idx], "station_id", "") or "")
            except Exception:
                target_station = ""
            self.speed_log.setdefault(tr.train_no, []).append((
                t_rel,
                float(tr.speed_kmh),
                float(v_lim),
                float(getattr(tr, "head_km", 0.0) or 0.0),
                target_station,
                float(getattr(tr, "_cached_eoa_km", 0.0) or 0.0),
                bool(getattr(tr, "approach_soft_active", False)),
                float(getattr(tr, "approach_soft_vcap_kmh", -1.0) or -1.0),
                str(getattr(tr, "approach_soft_front_train_no", "") or ""),
                bool(getattr(tr, "approach_hold_active", False)),
                float(getattr(tr, "approach_hold_km", -1.0) or -1.0),
                str(getattr(tr, "passby_role", "") or ""),
                str(getattr(tr, "track_slot", "") or ""),
            ))
        self.log_accum_s = 0.0
        if not self.has_log_cached:
            has_log = any(len(v) > 1 for v in (self.speed_log or {}).values())
            if has_log:
                self.has_log_cached = True
                ui._refresh_buttons()

    def clear_prediction_caches(self):
        ui = self.owner
        ui._forecast_cache_rows = None
        ui._forecast_cache_meta = None
        ui._forecast_cache_reset_clock_s = None
        ui._prediction_cache_summary_rows = None
        ui._prediction_cache_station_rows = None
        ui._prediction_cache_point_rows = None
        ui._prediction_cache_snapshot = None
        ui._prediction_cache_overview = None
        ui._forecast_mc_cache_rows = None
        ui._forecast_mc_cache_meta = None
        ui._forecast_mc_cache_reset_clock_s = None

    def build_prediction_bundle(self, sim_clock_s: int, n_mc: int = 0) -> dict:
        n_mc = max(0, int(n_mc or 0))
        svc = self.prediction_service or getattr(self.owner, "prediction_service", None)
        if svc is None:
            self._bind_prediction_service()
            svc = self.prediction_service
        return svc.build_bundle(int(sim_clock_s), include_mc=(n_mc > 0), n_mc=n_mc)

    def update_forecast_cache(self, sim_clock_s: int):
        ui = self.owner
        n_live = 0
        try:
            n_live = int(getattr(ui.cfg, "forecast_mc_samples_live", 0) or 0)
        except Exception:
            n_live = 0
        bundle = self.build_prediction_bundle(int(sim_clock_s), n_mc=n_live)
        rows = list(bundle.get("rows", []) or [])
        meta = dict(bundle.get("meta", {}) or {})
        ui._forecast_cache_rows = rows
        ui._forecast_cache_meta = meta
        ui._forecast_cache_reset_clock_s = int(sim_clock_s)
        ui._prediction_cache_summary_rows = list(bundle.get("summary_rows", []) or [])
        ui._prediction_cache_station_rows = list(bundle.get("key_station_rows", []) or [])
        ui._prediction_cache_point_rows = list(bundle.get("key_point_rows", []) or [])
        ui._prediction_cache_overview = dict(bundle.get("risk_overview", {}) or {})
        snap = bundle.get("snapshot", None)
        try:
            ui._prediction_cache_snapshot = asdict(snap) if hasattr(snap, '__dataclass_fields__') else snap
        except Exception:
            ui._prediction_cache_snapshot = snap
        ui._refresh_prediction_summary_labels()

        ui._p0_update_last_pred(int(sim_clock_s), rows)

        try:
            if rows:
                for r in rows:
                    if int(r.get("sample_clock_s", -1)) != int(sim_clock_s):
                        continue
                    no = str(r.get("train_no", ""))
                    late = r.get("lateness_s", "")
                    if no == "":
                        continue
                    for t in getattr(ui, "trains", []) or []:
                        if str(getattr(t, "train_no", "")) == no:
                            t.forecast_reset_clock_s = int(sim_clock_s)
                            if late != "" and late is not None:
                                try:
                                    t.forecast_lateness_s = int(late)
                                except Exception:
                                    t.forecast_lateness_s = None
                            break
        except Exception:
            pass

        mc_rows = list(bundle.get("mc_rows", []) or [])
        mc_meta = dict(bundle.get("mc_meta", {}) or {})
        if mc_rows:
            ui._forecast_mc_cache_rows = mc_rows
            ui._forecast_mc_cache_meta = mc_meta
            ui._forecast_mc_cache_reset_clock_s = int(sim_clock_s)
            try:
                for r in mc_rows:
                    if int(r.get("sample_clock_s", -1)) != int(sim_clock_s):
                        continue
                    no = str(r.get("train_no", ""))
                    p50 = r.get("p50_lateness_s", "")
                    p90 = r.get("p90_lateness_s", "")
                    if no == "":
                        continue
                    for t in getattr(ui, "trains", []) or []:
                        if str(getattr(t, "train_no", "")) == no:
                            if p50 != "" and p50 is not None:
                                try:
                                    t.forecast_lateness_p50_s = int(p50)
                                except Exception:
                                    t.forecast_lateness_p50_s = None
                            if p90 != "" and p90 is not None:
                                try:
                                    t.forecast_lateness_p90_s = int(p90)
                                except Exception:
                                    t.forecast_lateness_p90_s = None
                            break
            except Exception:
                pass
        else:
            ui._forecast_mc_cache_rows = None
            ui._forecast_mc_cache_meta = None
            ui._forecast_mc_cache_reset_clock_s = None

    def _increment_perf_counters(self, dt_real: float, dt_sim: float):
        try:
            if isinstance(self.perf_run, dict):
                self.perf_run["frames"] = int(self.perf_run.get("frames", 0) or 0) + 1
                if self.running:
                    self.perf_run["steps_running"] = int(self.perf_run.get("steps_running", 0) or 0) + 1
                    self.perf_run["dt_real_sum_s"] = float(self.perf_run.get("dt_real_sum_s", 0.0) or 0.0) + float(dt_real)
                    self.perf_run["dt_sim_sum_s"] = float(self.perf_run.get("dt_sim_sum_s", 0.0) or 0.0) + float(dt_sim)
        except Exception:
            pass

    def _advance_clock(self, dt_sim: float) -> Optional[int]:
        ui = self.owner
        if self.sim_start_clock_s is None:
            try:
                ui._set_time_label_text(ui.tr("time_not_loaded"))
            except Exception:
                pass
            return None
        if self.running:
            self.sim_elapsed_s = self.sim_elapsed_s + float(dt_sim)
        sim_clock_s = int((self.sim_start_clock_s or 0) + self.sim_elapsed_s)
        self.last_sim_clock_s = sim_clock_s
        try:
            ui._set_time_label_text(ui.tr("time_value", clock=ui._format_clock(sim_clock_s)))
        except Exception:
            pass
        return sim_clock_s

    def _update_runtime_inputs(self, sim_clock_s: int):
        self.spawn_due_trains(sim_clock_s)
        try:
            self.update_disturbance_script_runtime(sim_clock_s)
        except Exception:
            pass
        try:
            self.update_dwell_trains(sim_clock_s)
        except Exception:
            pass

    def _refresh_authorities(self, dt_sim: float) -> List["Train"]:
        ui = self.owner
        self.authority_accum_s = self.authority_accum_s + float(dt_sim)
        period = float(getattr(ui.cfg, "authority_update_period_s", 0.0) or 0.0)
        authority_refresh = self.authority_accum_s >= period if period > 0 else True
        if authority_refresh:
            self.authority_accum_s = 0.0
        sorted_trains = sorted(self.trains, key=lambda t: t.head_km, reverse=True)
        if authority_refresh:
            for i, tr in enumerate(sorted_trains):
                tr._cached_eoa_km = self.compute_eoa_km_for_train(i, sorted_trains)
        return sorted_trains

    def _handle_runtime_prompts(self, sorted_trains: List["Train"], sim_clock_s: int) -> bool:
        if isinstance(getattr(self.owner, "_dispatcher_request", None), dict):
            return True
        try:
            self.update_passby_releases(sim_clock_s)
        except Exception:
            pass
        prompted = False
        try:
            prompted = self.maybe_handle_passby(sorted_trains, sim_clock_s)
        except Exception as exc:
            try:
                self.owner._append_log_line(f"[PASS-BY][ERROR] {type(exc).__name__}: {exc}")
            except Exception:
                pass
            prompted = False
        if not prompted:
            try:
                prompted = self.dispatcher_precheck(sorted_trains, sim_clock_s)
            except Exception as exc:
                try:
                    self.owner._append_log_line(f"[DISPATCH][ERROR] {type(exc).__name__}: {exc}")
                except Exception:
                    pass
                prompted = False
        return prompted

    def _advance_runtime_trains(self, sorted_trains: List["Train"], sim_clock_s: int, dt_sim: float, prompted: bool):
        if prompted:
            return
        self.last_dt_s = float(dt_sim)
        for tr in sorted_trains:
            if getattr(tr, "state", "") != "RUN":
                continue
            eoa = getattr(tr, "_cached_eoa_km", None)
            v_atp = self.compute_atp_vmax_kmh(tr, eoa, sim_clock_s)
            v_cmd = self.compute_ato_vcmd_kmh(tr, sim_clock_s)
            a_kmhps = self.compute_accel_kmhps(tr, v_cmd, v_atp)
            self.integrate_train(tr, dt_sim, a_kmhps, sim_clock_s)

    def _mark_perf_completion_if_idle(self):
        if not isinstance(self.perf_run, dict) or self.perf_run.get("wall_end", None) is not None:
            return
        try:
            all_spawned = all(bool(getattr(p, "spawned", False)) for p in (self.plans or []))
            if all_spawned and len(self.trains or []) == 0 and self.has_started:
                self.perf_run["wall_end"] = time.perf_counter()
        except Exception:
            pass

    def _flush_speed_log_if_due(self, sim_clock_s: int, dt_sim: float):
        ui = self.owner
        self.log_accum_s = self.log_accum_s + float(dt_sim)
        if self.log_accum_s >= float(getattr(ui, "log_period_s", 1.0) or 1.0):
            self.log_speed_samples(sim_clock_s)

    def _refresh_live_forecast_if_due(self, dt_sim: float):
        ui = self.owner
        try:
            if (self.sim_start_clock_s is None) or (not self.running):
                return
            if not (hasattr(ui, "forecast_enabled_var") and bool(ui.forecast_enabled_var.get())):
                return
            self.forecast_accum_s = self.forecast_accum_s + float(dt_sim)
            period = float(getattr(ui.cfg, "forecast_reset_period_s", 60) or 60)
            if self.forecast_accum_s >= period:
                self.forecast_accum_s = 0.0
                self.update_forecast_cache(int(self.last_sim_clock_s or 0))
        except Exception:
            pass

    def step_frame(self, dt_real: float) -> int:
        ui = self.owner
        try:
            dt_real = float(dt_real)
        except Exception:
            dt_real = 0.0
        if dt_real < 0:
            dt_real = 0.0
        dt_real = min(dt_real, 0.1)

        dt_sim = dt_real * float(getattr(ui, "time_scale", 1.0) or 1.0)
        self._increment_perf_counters(dt_real, dt_sim)

        sim_clock_s = self._advance_clock(dt_sim)
        if sim_clock_s is not None and self.running:
            self._update_runtime_inputs(sim_clock_s)
            sorted_trains = self._refresh_authorities(dt_sim)
            prompted = self._handle_runtime_prompts(sorted_trains, sim_clock_s)
            self._advance_runtime_trains(sorted_trains, sim_clock_s, dt_sim, prompted)
            self.remove_finished_trains()
            self._mark_perf_completion_if_idle()
            self._flush_speed_log_if_due(sim_clock_s, dt_sim)

        self._refresh_live_forecast_if_due(dt_sim)
        self.refresh_state_snapshot()
        try:
            fps = int(getattr(ui.cfg, "ui_fps", 30) or 30)
            delay_ms = int(1000 / max(1, fps))
        except Exception:
            delay_ms = 33
        return delay_ms

def _ensure_stop_semantic_buffers(obj, nstops: int):
    """确保列车/快照对象具备与 stop_points 对齐的语义缓冲区。"""
    spec = [
        ("stop_event_semantics_by_stop", ""),
        ("movement_semantics_by_stop", ""),
        ("passby_role_by_stop", ""),
        ("passby_skip_stop_by_stop", False),
        ("track_role_by_stop", ""),
        ("semantics_source_by_stop", ""),
    ]
    for attr, default in spec:
        cur = list(getattr(obj, attr, []) or [])
        if len(cur) < int(nstops):
            cur.extend([default] * (int(nstops) - len(cur)))
        setattr(obj, attr, cur)

def _record_stop_semantics(obj, stop_i: int,
                           event_semantics: Optional[str] = None,
                           movement_semantics: Optional[str] = None,
                           passby_role: Optional[str] = None,
                           passby_skip_stop: Optional[bool] = None,
                           track_role: Optional[str] = None,
                           source: Optional[str] = None):
    if stop_i is None or int(stop_i) < 0:
        return
    nstops = len(getattr(obj, "stop_points", []) or [])
    if int(stop_i) >= int(nstops):
        return
    _ensure_stop_semantic_buffers(obj, int(nstops))
    idx = int(stop_i)
    if event_semantics is not None and str(event_semantics) != "":
        obj.stop_event_semantics_by_stop[idx] = str(event_semantics)
    if movement_semantics is not None and str(movement_semantics) != "":
        obj.movement_semantics_by_stop[idx] = str(movement_semantics)
    if passby_role is not None and str(passby_role) != "":
        obj.passby_role_by_stop[idx] = str(passby_role)
    if passby_skip_stop is not None:
        obj.passby_skip_stop_by_stop[idx] = bool(passby_skip_stop)
    if track_role is not None and str(track_role) != "":
        obj.track_role_by_stop[idx] = str(track_role)
    if source is not None and str(source) != "":
        obj.semantics_source_by_stop[idx] = str(source)

# ----------------------------- 主 UI -----------------------------
















def make_json_safe(obj: Any) -> Any:
    if obj is None or isinstance(obj, (str, bool, int, float)):
        return obj
    if isinstance(obj, dict):
        safe = {}
        for k, v in obj.items():
            try:
                key = str(k)
            except Exception:
                key = repr(k)
            safe[key] = make_json_safe(v)
        return safe
    if isinstance(obj, (list, tuple, set)):
        return [make_json_safe(v) for v in obj]
    try:
        import numpy as _np  # type: ignore
        if isinstance(obj, (_np.integer, _np.floating)):
            return obj.item()
        if isinstance(obj, _np.ndarray):
            return obj.tolist()
        if isinstance(obj, _np.bool_):
            return bool(obj)
    except Exception:
        pass
    if hasattr(obj, "isoformat"):
        try:
            return obj.isoformat()
        except Exception:
            pass
    if hasattr(obj, "__dict__"):
        try:
            return make_json_safe(vars(obj))
        except Exception:
            pass
    return repr(obj)

def _canonical_json_bytes(obj: Any) -> bytes:
    try:
        return json.dumps(make_json_safe(obj), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    except Exception:
        return b"{}"

def sha256_json_obj(obj: Any) -> str:
    return hashlib.sha256(_canonical_json_bytes(obj)).hexdigest()

def get_process_peak_memory_mb() -> Optional[float]:
    try:
        import resource  # type: ignore
        rss = float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        if sys.platform == "darwin":
            return rss / (1024.0 * 1024.0)
        return rss / 1024.0
    except Exception:
        pass
    try:
        import psutil  # type: ignore
        proc = psutil.Process(os.getpid())
        return float(proc.memory_info().rss) / (1024.0 * 1024.0)
    except Exception:
        return None

def current_source_sha256() -> Optional[str]:
    try:
        return sha256_file(__file__)
    except Exception:
        return None

def sha256_file(path: str) -> Optional[str]:
    """Compute SHA-256 for a file. Return None if not readable."""
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return None

def safe_write_json(path: str, obj: Any) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    safe_obj = make_json_safe(obj)
    payload = json.dumps(safe_obj, ensure_ascii=False, indent=2)
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(payload)
    os.replace(tmp_path, path)

def utc_now_iso() -> str:
    try:
        return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    except Exception:
        return ""

def _timeband_of_clock_s(sim_clock_s: int, cfg: "SignallingConfig") -> str:
    """按中国通勤常用划分：7-9、17-19、其他。"""
    s = int(sim_clock_s) % 86400
    h = s // 3600
    am0 = int(getattr(cfg, "dwell_timeband_am_start_h", 7) or 7)
    am1 = int(getattr(cfg, "dwell_timeband_am_end_h", 9) or 9)
    pm0 = int(getattr(cfg, "dwell_timeband_pm_start_h", 17) or 17)
    pm1 = int(getattr(cfg, "dwell_timeband_pm_end_h", 19) or 19)
    if am0 <= h < am1:
        return "AM_PEAK"
    if pm0 <= h < pm1:
        return "PM_PEAK"
    return "OFFPEAK"

def sample_dwell_extra_p0(rng: random.Random, sim_clock_s: int, station_id: str, cfg: "SignallingConfig") -> int:
    """Sample non-negative extra dwell time using a mixed and truncated model."""
    mode = str(getattr(cfg, "dwell_uncertainty_mode", "deterministic") or "deterministic").strip().lower()
    tb = _timeband_of_clock_s(sim_clock_s, cfg)

    params = None
    if mode == "station_timeband":
        st = getattr(cfg, "dwell_extra_params_by_station_timeband", {}) or {}
        params = (st.get(str(station_id), {}) or {}).get(tb, None)

    if not params:
        params = {
            "zero_prob": float(getattr(cfg, "dwell_extra_zero_prob_global", 0.7) or 0.7),
            "mu_ln": float(getattr(cfg, "dwell_extra_mu_ln_global", 3.0) or 3.0),
            "sigma_ln": float(getattr(cfg, "dwell_extra_sigma_ln_global", 0.6) or 0.6),
            "cap_s": int(getattr(cfg, "dwell_extra_cap_s", 240) or 240),
        }

    zero_prob = float(params.get("zero_prob", 0.7) or 0.7)
    mu_ln = float(params.get("mu_ln", 3.0) or 3.0)
    sigma_ln = max(1e-6, float(params.get("sigma_ln", 0.6) or 0.6))
    cap_s = int(params.get("cap_s", int(getattr(cfg, "dwell_extra_cap_s", 240) or 240)) or 240)

    if rng.random() < zero_prob:
        return 0
    x = rng.lognormvariate(mu_ln, sigma_ln)
    x = float(x) if x is not None else 0.0
    x = max(0.0, x)
    x = min(float(cap_s), x)
    return int(round(x))

def _smoothness_dict_from_train(t: "Train", cfg: "SignallingConfig") -> Dict[str, float]:
    n = int(getattr(t, "smooth_samples_n", 0) or 0)
    a_ex = int(getattr(t, "smooth_accel_exceed_n", 0) or 0)
    j_ex = int(getattr(t, "smooth_jerk_exceed_n", 0) or 0)
    a_lim = float(getattr(cfg, "kpi_accel_limit_ms2", 1.0) or 1.0)
    j_lim = float(getattr(cfg, "kpi_jerk_limit_ms3", 0.75) or 0.75)
    return {
        "samples_n": n,
        "max_abs_accel_ms2": float(getattr(t, "smooth_max_abs_accel_ms2", 0.0) or 0.0),
        "max_abs_jerk_ms3": float(getattr(t, "smooth_max_abs_jerk_ms3", 0.0) or 0.0),
        "accel_limit_ms2": a_lim,
        "jerk_limit_ms3": j_lim,
        "accel_exceed_rate": (float(a_ex) / float(n)) if n > 0 else None,
        "jerk_exceed_rate": (float(j_ex) / float(n)) if n > 0 else None,
    }

def _pad_list(xs, n: int, default):
    out = list(xs or [])
    if len(out) < int(n):
        out.extend([default] * (int(n) - len(out)))
    return out

def _infer_row_semantics(stop_idx: int, nstops: int, arr_s: Optional[int], dep_s: Optional[int], dwell_sim: Optional[int]) -> dict:
    is_origin = int(stop_idx) == 0
    is_terminal = int(stop_idx) == max(0, int(nstops) - 1)
    has_arr = arr_s is not None
    has_dep = dep_s is not None
    dwell_val = int(dwell_sim) if dwell_sim is not None else None
    has_real_dwell = (dwell_val is not None and dwell_val > 0)
    inferred_through = (not is_origin and not is_terminal and has_arr and has_dep and int(arr_s) == int(dep_s))

    if is_origin and has_dep and not has_arr:
        event_semantics = "origin"
        movement_semantics = "dep_origin"
    elif is_terminal and has_arr and not has_dep:
        event_semantics = "terminal"
        movement_semantics = "arr_terminal"
    elif inferred_through:
        event_semantics = "through"
        movement_semantics = "through_pass"
    elif has_arr and has_dep:
        event_semantics = "stop"
        movement_semantics = "stop_departure" if has_real_dwell or (not is_origin and not is_terminal) else "none"
    elif has_arr:
        event_semantics = "terminal" if is_terminal else "arrival_only"
        movement_semantics = "arr_terminal" if is_terminal else "none"
    elif has_dep:
        event_semantics = "origin" if is_origin else "departure_only"
        movement_semantics = "dep_origin" if is_origin else "departure_only"
    else:
        event_semantics = "unobserved"
        movement_semantics = "none"

    return {
        "event_semantics": event_semantics,
        "movement_semantics": movement_semantics,
        "passby_role": "pass" if inferred_through else "none",
        "passby_skip_stop": bool(inferred_through),
        "track_role": "MAIN" if inferred_through or is_origin or is_terminal else "UNKNOWN",
        "semantics_source": "inferred_from_arr_dep",
        "has_real_dwell": bool(has_real_dwell),
        "is_origin_stop": bool(is_origin),
        "is_terminal_stop": bool(is_terminal),
    }

def build_results_rows(recs: List["TrainRunRecord"], stations: List["StationDef"], run_id: str, format_clock) -> List[dict]:
    rows: List[dict] = []
    for rec in sorted(recs, key=lambda r: r.train_no):
        nstops = len(rec.stop_points)
        arr_sim = _pad_list(rec.actual_arr_s, nstops, None)
        dep_sim = _pad_list(rec.actual_dep_s, nstops, None)
        extra = _pad_list(rec.dwell_extra_by_stop_s, nstops, 0)
        sem_by_stop = _pad_list(getattr(rec, "stop_event_semantics_by_stop", []), nstops, "")
        mov_by_stop = _pad_list(getattr(rec, "movement_semantics_by_stop", []), nstops, "")
        role_by_stop = _pad_list(getattr(rec, "passby_role_by_stop", []), nstops, "")
        skip_by_stop = _pad_list(getattr(rec, "passby_skip_stop_by_stop", []), nstops, False)
        track_by_stop = _pad_list(getattr(rec, "track_role_by_stop", []), nstops, "")
        src_by_stop = _pad_list(getattr(rec, "semantics_source_by_stop", []), nstops, "")

        for i, sp in enumerate(rec.stop_points):
            station_idx = int(sp.station_idx)
            station_id = str(sp.station_key)
            try:
                station_name = str(stations[station_idx].name)
            except Exception:
                station_name = station_id

            arr_plan = sp.arr_sched_s
            dep_plan = sp.dep_sched_s
            arr_s = arr_sim[i] if i < len(arr_sim) else None
            dep_s = dep_sim[i] if i < len(dep_sim) else None

            e_arr = (int(arr_s) - int(arr_plan)) if (arr_plan is not None and arr_s is not None) else None
            e_dep = (int(dep_s) - int(dep_plan)) if (dep_plan is not None and dep_s is not None) else None

            dwell_plan = (int(dep_plan) - int(arr_plan)) if (arr_plan is not None and dep_plan is not None) else None
            dwell_sim = (int(dep_s) - int(arr_s)) if (arr_s is not None and dep_s is not None) else None
            dwell_err = (int(dwell_sim) - int(dwell_plan)) if (dwell_plan is not None and dwell_sim is not None) else None

            sec_plan = None
            sec_sim = None
            sec_err = None
            if i >= 1:
                prev_dep_plan = rec.stop_points[i - 1].dep_sched_s
                prev_dep_sim = dep_sim[i - 1] if (i - 1) < len(dep_sim) else None
                if prev_dep_plan is not None and arr_plan is not None:
                    sec_plan = int(arr_plan) - int(prev_dep_plan)
                if prev_dep_sim is not None and arr_s is not None:
                    sec_sim = int(arr_s) - int(prev_dep_sim)
                if sec_plan is not None and sec_sim is not None:
                    sec_err = int(sec_sim) - int(sec_plan)

            inferred = _infer_row_semantics(i, nstops, arr_s, dep_s, dwell_sim)
            event_semantics = str(sem_by_stop[i] or inferred["event_semantics"])
            movement_semantics = str(mov_by_stop[i] or inferred["movement_semantics"])
            passby_role = str(role_by_stop[i] or inferred["passby_role"])
            passby_skip_stop = bool(skip_by_stop[i]) if i < len(skip_by_stop) else bool(inferred["passby_skip_stop"])
            if not passby_skip_stop and movement_semantics == "through_pass":
                passby_skip_stop = True
            track_role = str(track_by_stop[i] or inferred["track_role"])
            semantics_source = str(src_by_stop[i] or inferred["semantics_source"])
            has_real_dwell = bool(inferred["has_real_dwell"])
            is_origin_stop = bool(inferred["is_origin_stop"])
            is_terminal_stop = bool(inferred["is_terminal_stop"])

            rows.append({
                "run_id": run_id,
                "train_no": rec.train_no,
                "stop_idx": i,
                "station_id": station_id,
                "station_name": station_name,
                "arr_plan_s": int(arr_plan) if arr_plan is not None else "",
                "arr_plan": format_clock(arr_plan),
                "arr_sim_s": int(arr_s) if arr_s is not None else "",
                "arr_sim": format_clock(arr_s),
                "e_arr_s": int(e_arr) if e_arr is not None else "",
                "dep_plan_s": int(dep_plan) if dep_plan is not None else "",
                "dep_plan": format_clock(dep_plan),
                "dep_sim_s": int(dep_s) if dep_s is not None else "",
                "dep_sim": format_clock(dep_s),
                "e_dep_s": int(e_dep) if e_dep is not None else "",
                "dwell_plan_s": int(dwell_plan) if dwell_plan is not None else "",
                "dwell_sim_s": int(dwell_sim) if dwell_sim is not None else "",
                "dwell_err_s": int(dwell_err) if dwell_err is not None else "",
                "dwell_extra_s": int(extra[i]) if i < len(extra) else 0,
                "sec_plan_s": int(sec_plan) if sec_plan is not None else "",
                "sec_sim_s": int(sec_sim) if sec_sim is not None else "",
                "sec_err_s": int(sec_err) if sec_err is not None else "",
                "event_semantics": event_semantics,
                "movement_semantics": movement_semantics,
                "passby_role": passby_role,
                "passby_skip_stop": bool(passby_skip_stop),
                "station_track_role": track_role,
                "semantics_source": semantics_source,
                "has_real_dwell": bool(has_real_dwell),
                "is_origin_stop": bool(is_origin_stop),
                "is_terminal_stop": bool(is_terminal_stop),
            })
    return rows

def _percentile_sorted(vals_sorted: List[float], q: float) -> Optional[float]:
    if not vals_sorted:
        return None
    n = len(vals_sorted)
    idx = int((n - 1) * float(q))
    idx = max(0, min(n - 1, idx))
    return float(vals_sorted[idx])

def stats_from_errors(errs: List[int], on_time_threshold_s: int) -> dict:
    if not errs:
        return {"n": 0, "mae": None, "rmse": None, "p50_abs": None, "p90_abs": None, "max_late": None, "on_time_rate": None}
    n = len(errs)
    abs_err = sorted([abs(int(x)) for x in errs])
    sq = [float(x) * float(x) for x in errs]
    mae = float(sum(abs_err)) / float(n)
    rmse = math.sqrt(float(sum(sq)) / float(n))
    p50 = abs_err[int((n - 1) * 0.50)]
    p90 = abs_err[int((n - 1) * 0.90)]
    max_late = int(max([0] + [int(x) for x in errs]))
    on_time = sum(1 for x in errs if abs(int(x)) <= int(on_time_threshold_s))
    on_time_rate = float(on_time) / float(n)
    return {"n": n, "mae": mae, "rmse": rmse, "p50_abs": int(p50), "p90_abs": int(p90), "max_late": max_late, "on_time_rate": on_time_rate}

def late_risk_stats(errs: List[int]) -> dict:
    """基于“仅晚点部分(>=0)”的尾部风险统计。

    - late_rate: 晚点概率（err>0）
    - p50_late/p90_late: 晚点分位（把早到视作0）
    - cvar90_late: 最差10%晚点的均值（CVaR@90）
    - tail_spread_late: p90-p50（尾部分散度）
    """
    if not errs:
        return {"n": 0, "late_rate": None, "p50_late": None, "p90_late": None,
                "tail_spread_late": None, "cvar90_late": None, "max_late": None}

    late = [max(0, int(e)) for e in errs]
    n = len(late)
    late_sorted = sorted([float(x) for x in late])

    p50 = _percentile_sorted(late_sorted, 0.50)
    p90 = _percentile_sorted(late_sorted, 0.90)

    k = max(1, int(math.ceil(0.10 * n)))
    tail = late_sorted[-k:] if k <= n else late_sorted
    cvar = (sum(tail) / float(len(tail))) if tail else None

    late_rate = float(sum(1 for x in late if x > 0)) / float(n)

    p50_i = int(round(p50)) if p50 is not None else None
    p90_i = int(round(p90)) if p90 is not None else None
    tail_spread = int(max(0, (p90_i or 0) - (p50_i or 0))) if (p50_i is not None and p90_i is not None) else None

    return {"n": n, "late_rate": late_rate, "p50_late": p50_i, "p90_late": p90_i,
            "tail_spread_late": tail_spread,
            "cvar90_late": float(cvar) if cvar is not None else None,
            "max_late": int(max(late)) if late else 0}

def headway_stats(times_s: List[int]) -> dict:
    xs = sorted([int(x) for x in times_s if x is not None])
    if len(xs) < 2:
        return {"n": len(xs), "n_headway": 0, "mean": None, "std": None, "p50": None, "p90": None, "min": None, "max": None}
    hw = [xs[i] - xs[i - 1] for i in range(1, len(xs))]
    hw_sorted = sorted([float(x) for x in hw])
    n = len(hw_sorted)
    mean = sum(hw_sorted) / float(n)
    var = sum((x - mean) ** 2 for x in hw_sorted) / float(n) if n > 0 else 0.0
    std = math.sqrt(var)
    return {"n": len(xs), "n_headway": n, "mean": float(mean), "std": float(std),
            "p50": int(round(_percentile_sorted(hw_sorted, 0.50) or 0)),
            "p90": int(round(_percentile_sorted(hw_sorted, 0.90) or 0)),
            "min": int(round(hw_sorted[0])), "max": int(round(hw_sorted[-1]))}

def aggregate_smoothness_from_records(recs: List["TrainRunRecord"]) -> dict:
    per_train = {str(r.train_no): dict(getattr(r, "smoothness", {}) or {}) for r in recs}
    accel_rates = []
    jerk_rates = []
    max_a = 0.0
    max_j = 0.0
    for v in per_train.values():
        if v.get("accel_exceed_rate") is not None:
            accel_rates.append(float(v["accel_exceed_rate"]))
        if v.get("jerk_exceed_rate") is not None:
            jerk_rates.append(float(v["jerk_exceed_rate"]))
        max_a = max(max_a, float(v.get("max_abs_accel_ms2") or 0.0))
        max_j = max(max_j, float(v.get("max_abs_jerk_ms3") or 0.0))
    return {"per_train": per_train, "aggregate": {
        "mean_accel_exceed_rate": (sum(accel_rates) / len(accel_rates)) if accel_rates else None,
        "mean_jerk_exceed_rate": (sum(jerk_rates) / len(jerk_rates)) if jerk_rates else None,
        "max_abs_accel_ms2": max_a,
        "max_abs_jerk_ms3": max_j,
    }}

def calibrate_dwell_extra_params_from_rows(rows: List[dict], cfg: "SignallingConfig", min_pos_samples: int = 8) -> Dict[str, Dict[str, Dict[str, float]]]:
    buckets: Dict[str, Dict[str, List[int]]] = {}
    for r in rows:
        try:
            st = str(r.get("station_id") or "")
            if not st:
                continue
            arr_plan_s = r.get("arr_plan_s")
            t_ref = int(arr_plan_s) if arr_plan_s != "" and arr_plan_s is not None else 0
            tb = _timeband_of_clock_s(t_ref, cfg)
            err = r.get("dwell_err_s")
            if err == "" or err is None:
                continue
            x = max(0, int(err))
            buckets.setdefault(st, {}).setdefault(tb, []).append(x)
        except Exception:
            continue

    out: Dict[str, Dict[str, Dict[str, float]]] = {}
    for st, tb_map in buckets.items():
        out.setdefault(st, {})
        for tb, xs in tb_map.items():
            if not xs:
                continue
            n = len(xs)
            zeros = sum(1 for v in xs if int(v) <= 0)
            pos = [float(v) for v in xs if float(v) > 0.0]
            zero_prob = float(zeros) / float(n) if n > 0 else 1.0
            if len(pos) < min_pos_samples:
                out[st][tb] = {"zero_prob": zero_prob,
                               "mu_ln": float(getattr(cfg, "dwell_extra_mu_ln_global", 3.0) or 3.0),
                               "sigma_ln": float(getattr(cfg, "dwell_extra_sigma_ln_global", 0.6) or 0.6),
                               "cap_s": float(getattr(cfg, "dwell_extra_cap_s", 240) or 240)}
                continue
            ln = [math.log(max(1e-6, v)) for v in pos]
            mu = sum(ln) / float(len(ln))
            var = sum((x - mu) ** 2 for x in ln) / float(len(ln))
            sigma = math.sqrt(max(1e-6, var))
            out[st][tb] = {"zero_prob": float(zero_prob), "mu_ln": float(mu), "sigma_ln": float(sigma),
                           "cap_s": float(getattr(cfg, "dwell_extra_cap_s", 240) or 240)}
    return out

def signed_error_stats(errs: List[int]) -> dict:
    """对有符号误差(sim-plan, 秒)做统计，保留早到/晚点方向信息。"""
    if not errs:
        return {"n": 0, "mean": None, "std": None, "p50": None, "p90": None,
                "max_late": None, "max_early": None, "late_rate": None, "early_rate": None}

    xs = [int(e) for e in errs]
    n = len(xs)
    mean = sum(xs) / float(n)
    var = sum((float(x) - mean) ** 2 for x in xs) / float(n) if n > 0 else 0.0
    std = math.sqrt(var)

    xs_sorted = sorted([float(x) for x in xs])
    p50 = _percentile_sorted(xs_sorted, 0.50)
    p90 = _percentile_sorted(xs_sorted, 0.90)

    late_rate = float(sum(1 for x in xs if x > 0)) / float(n)
    early_rate = float(sum(1 for x in xs if x < 0)) / float(n)

    max_late = max([0] + [int(x) for x in xs])
    max_early = min([0] + [int(x) for x in xs])  # 负数，越小越早

    return {"n": n,
            "mean": float(mean),
            "std": float(std),
            "p50": int(round(p50)) if p50 is not None else None,
            "p90": int(round(p90)) if p90 is not None else None,
            "max_late": int(max_late),
            "max_early": int(max_early),
            "late_rate": late_rate,
            "early_rate": early_rate}

def build_station_event_log(rows: List[dict], format_clock) -> List[dict]:
    def _to_int(v):
        if v == "" or v is None:
            return None
        try:
            return int(v)
        except Exception:
            try:
                return int(float(v))
            except Exception:
                return None

    def _event_priority(kind: str) -> int:
        order = {
            "arr_stop": 0,
            "arr_terminal": 0,
            "arr_partial": 0,
            "pass_through": 1,
            "dep_stop": 2,
            "dep_origin": 2,
            "dep_partial": 2,
        }
        return int(order.get(str(kind), 9))

    events: List[dict] = []
    for r in rows:
        common = {
            "run_id": str(r.get("run_id") or ""),
            "train_no": str(r.get("train_no") or ""),
            "stop_idx": r.get("stop_idx", ""),
            "station_id": str(r.get("station_id") or ""),
            "station_name": str(r.get("station_name") or ""),
            "event_semantics": str(r.get("event_semantics") or ""),
            "movement_semantics": str(r.get("movement_semantics") or ""),
            "passby_role": str(r.get("passby_role") or ""),
            "passby_skip_stop": bool(r.get("passby_skip_stop", False)),
            "station_track_role": str(r.get("station_track_role") or ""),
            "semantics_source": str(r.get("semantics_source") or ""),
            "has_real_dwell": bool(r.get("has_real_dwell", False)),
            "arr_plan_s": r.get("arr_plan_s", ""),
            "dep_plan_s": r.get("dep_plan_s", ""),
            "arr_sim_s": r.get("arr_sim_s", ""),
            "dep_sim_s": r.get("dep_sim_s", ""),
            "dwell_sim_s": r.get("dwell_sim_s", ""),
            "e_arr_s": r.get("e_arr_s", ""),
            "e_dep_s": r.get("e_dep_s", ""),
            "arr_delay_s": r.get("arrival_delay_s", r.get("e_arr_s", "")),
            "dep_delay_s": r.get("departure_delay_s", r.get("e_dep_s", "")),
        }
        arr_s = _to_int(r.get("arr_sim_s"))
        dep_s = _to_int(r.get("dep_sim_s"))
        ev_sem = common["event_semantics"]
        mov_sem = common["movement_semantics"]

        if mov_sem == "through_pass":
            t = dep_s if dep_s is not None else arr_s
            if t is not None:
                events.append({
                    **common,
                    "event_kind": "pass_through",
                    "sim_time_s": int(t),
                    "sim_time": format_clock(int(t)),
                })
            continue

        if arr_s is not None and ev_sem != "origin":
            kind = "arr_terminal" if ev_sem == "terminal" else ("arr_stop" if ev_sem == "stop" else "arr_partial")
            events.append({
                **common,
                "event_kind": kind,
                "sim_time_s": int(arr_s),
                "sim_time": format_clock(int(arr_s)),
            })

        if dep_s is not None:
            kind = None
            if mov_sem == "dep_origin" or ev_sem == "origin":
                kind = "dep_origin"
            elif mov_sem == "stop_departure":
                kind = "dep_stop"
            elif ev_sem not in ("terminal", "through"):
                kind = "dep_partial"
            if kind:
                events.append({
                    **common,
                    "event_kind": kind,
                    "sim_time_s": int(dep_s),
                    "sim_time": format_clock(int(dep_s)),
                })

    events = sorted(events, key=lambda x: (
        str(x.get("station_id") or ""),
        int(x.get("sim_time_s") or 0),
        _event_priority(str(x.get("event_kind") or "")),
        str(x.get("train_no") or ""),
    ))

    prev_by_station: Dict[str, dict] = {}
    seq_by_station: Dict[str, int] = {}
    for ev in events:
        st = str(ev.get("station_id") or "")
        seq_by_station[st] = int(seq_by_station.get(st, 0)) + 1
        ev["station_event_seq"] = int(seq_by_station[st])
        prev = prev_by_station.get(st)
        if prev is None:
            ev["prev_event_kind"] = ""
            ev["prev_train_no"] = ""
            ev["delta_from_prev_s"] = ""
        else:
            ev["prev_event_kind"] = str(prev.get("event_kind") or "")
            ev["prev_train_no"] = str(prev.get("train_no") or "")
            ev["delta_from_prev_s"] = int(ev["sim_time_s"]) - int(prev.get("sim_time_s") or 0)
        prev_by_station[st] = ev
    return events

def compute_kpi_report(rows: List[dict], cfg: "SignallingConfig", run_id: str, timetable_path: str,
                      preset_info: Optional[dict] = None) -> dict:
    """Build structured KPI output from result rows for kpi.json.

    Metrics cover timetable consistency, lateness-tail risk, station-event headways,
    section performance, and separated stop / through / mixed event semantics.
    """
    preset_info = preset_info or {}
    thr = int(getattr(cfg, "kpi_on_time_threshold_s", 60) or 60)
    tp_early = int(getattr(cfg, "tp_early_margin_s", 0) or 0)
    tp_late = int(getattr(cfg, "tp_late_margin_s", thr) or thr)

    tp_overall = {"n": 0, "hit": 0, "early_violation": 0, "late_violation": 0}

    arr_errs: List[int] = []
    dep_errs: List[int] = []
    dwell_errs: List[int] = []
    sec_errs: List[int] = []
    origin_dep_times: List[int] = []
    final_arr_times: List[int] = []

    station_bucket: Dict[str, dict] = {}
    section_bucket: Dict[str, dict] = {}

    def _to_int(v):
        if v == "" or v is None:
            return None
        try:
            return int(v)
        except Exception:
            try:
                return int(float(v))
            except Exception:
                return None

    def _to_bool(v) -> bool:
        if isinstance(v, bool):
            return v
        if v in (None, ""):
            return False
        return str(v).strip().lower() in ("1", "true", "yes", "y")

    last_stop_idx_by_train: Dict[str, int] = {}
    for r in rows:
        tn = str(r.get("train_no") or "")
        si = _to_int(r.get("stop_idx"))
        if tn and si is not None:
            last_stop_idx_by_train[tn] = max(si, last_stop_idx_by_train.get(tn, -1))

    for r in rows:
        tn = str(r.get("train_no") or "")
        st = str(r.get("station_id") or "")
        st_name = str(r.get("station_name") or st)
        si = _to_int(r.get("stop_idx"))

        e_arr = _to_int(r.get("e_arr_s"))
        e_dep = _to_int(r.get("e_dep_s"))
        e_dwell = _to_int(r.get("dwell_err_s"))
        e_sec = _to_int(r.get("sec_err_s"))

        arr_sim_s = _to_int(r.get("arr_sim_s"))
        dep_sim_s = _to_int(r.get("dep_sim_s"))

        movement_semantics = str(r.get("movement_semantics") or "")
        event_semantics = str(r.get("event_semantics") or "")
        has_real_dwell = _to_bool(r.get("has_real_dwell"))
        is_origin_stop = _to_bool(r.get("is_origin_stop"))

        if e_arr is not None:
            arr_errs.append(int(e_arr))
        if e_dep is not None:
            dep_errs.append(int(e_dep))
        if e_dwell is not None:
            dwell_errs.append(int(e_dwell))
        if e_sec is not None:
            sec_errs.append(int(e_sec))

        if si == 0 and dep_sim_s is not None:
            origin_dep_times.append(int(dep_sim_s))
        if tn and si is not None and si == last_stop_idx_by_train.get(tn, -999) and arr_sim_s is not None:
            final_arr_times.append(int(arr_sim_s))

        if st:
            b = station_bucket.setdefault(st, {
                "station_id": st,
                "station_name": st_name,
                "arr_errs": [],
                "dep_errs": [],
                "dwell_errs": [],
                "arr_times": [],
                "dep_times_mixed": [],
                "dep_times_stop": [],
                "through_times": [],
                "origin_dep_times": [],
                "event_counts": {
                    "arrival": 0,
                    "stop_departure": 0,
                    "through_pass": 0,
                    "origin_departure": 0,
                },
                "tp": {"n": 0, "hit": 0, "early_violation": 0, "late_violation": 0},
            })
            if e_arr is not None:
                b["arr_errs"].append(int(e_arr))
                tp_overall["n"] += 1
                if isinstance(b.get("tp"), dict):
                    b["tp"]["n"] = int(b["tp"].get("n", 0) or 0) + 1
                if int(e_arr) < -int(tp_early):
                    tp_overall["early_violation"] += 1
                    if isinstance(b.get("tp"), dict):
                        b["tp"]["early_violation"] = int(b["tp"].get("early_violation", 0) or 0) + 1
                elif int(e_arr) > int(tp_late):
                    tp_overall["late_violation"] += 1
                    if isinstance(b.get("tp"), dict):
                        b["tp"]["late_violation"] = int(b["tp"].get("late_violation", 0) or 0) + 1
                else:
                    tp_overall["hit"] += 1
                    if isinstance(b.get("tp"), dict):
                        b["tp"]["hit"] = int(b["tp"].get("hit", 0) or 0) + 1
            if e_dep is not None:
                b["dep_errs"].append(int(e_dep))
            if e_dwell is not None:
                b["dwell_errs"].append(int(e_dwell))
            if arr_sim_s is not None:
                b["arr_times"].append(int(arr_sim_s))
                b["event_counts"]["arrival"] = int(b["event_counts"].get("arrival", 0) or 0) + (0 if event_semantics == "origin" else 1)
            if dep_sim_s is not None and movement_semantics in ("stop_departure", "through_pass", "dep_origin"):
                b["dep_times_mixed"].append(int(dep_sim_s))
            if dep_sim_s is not None and movement_semantics == "stop_departure":
                b["dep_times_stop"].append(int(dep_sim_s))
                b["event_counts"]["stop_departure"] = int(b["event_counts"].get("stop_departure", 0) or 0) + 1
            if dep_sim_s is not None and movement_semantics == "through_pass":
                b["through_times"].append(int(dep_sim_s))
                b["event_counts"]["through_pass"] = int(b["event_counts"].get("through_pass", 0) or 0) + 1
            if dep_sim_s is not None and (movement_semantics == "dep_origin" or is_origin_stop):
                b["origin_dep_times"].append(int(dep_sim_s))
                b["event_counts"]["origin_departure"] = int(b["event_counts"].get("origin_departure", 0) or 0) + 1
            if has_real_dwell and movement_semantics == "none" and dep_sim_s is not None:
                b["dep_times_stop"].append(int(dep_sim_s))

        if si is not None and si > 0:
            sec_key = f"{si-1}->{si}"
            sb = section_bucket.setdefault(sec_key, {
                "section_id": sec_key,
                "from_stop_idx": si - 1,
                "to_stop_idx": si,
                "sec_errs": [],
            })
            if e_sec is not None:
                sb["sec_errs"].append(int(e_sec))

    by_station = {}
    for st, b in station_bucket.items():
        mixed_hw = headway_stats(b.get("dep_times_mixed") or [])
        by_station[st] = {
            "station_id": st,
            "station_name": b.get("station_name") or st,
            "arrival": stats_from_errors(b.get("arr_errs") or [], thr),
            "arrival_signed": signed_error_stats(b.get("arr_errs") or []),
            "arrival_late_risk": late_risk_stats(b.get("arr_errs") or []),
            "departure": stats_from_errors(b.get("dep_errs") or [], thr),
            "departure_signed": signed_error_stats(b.get("dep_errs") or []),
            "departure_late_risk": late_risk_stats(b.get("dep_errs") or []),
            "dwell": stats_from_errors(b.get("dwell_errs") or [], thr),
            "headway_arrival": headway_stats(b.get("arr_times") or []),
            "headway_stop_departure": headway_stats(b.get("dep_times_stop") or []),
            "headway_through": headway_stats(b.get("through_times") or []),
            "headway_station_events_mixed": mixed_hw,
            "headway_departure": mixed_hw,
            "headway_origin_departure": headway_stats(b.get("origin_dep_times") or []),
            "station_event_counts": dict(b.get("event_counts") or {}),
            "tp_window": {
                "early_margin_s": int(tp_early),
                "late_margin_s": int(tp_late),
                "n": int((b.get("tp") or {}).get("n", 0) or 0),
                "hit": int((b.get("tp") or {}).get("hit", 0) or 0),
                "early_violation": int((b.get("tp") or {}).get("early_violation", 0) or 0),
                "late_violation": int((b.get("tp") or {}).get("late_violation", 0) or 0),
                "hit_rate": (float((b.get("tp") or {}).get("hit", 0) or 0) / float(max(1, int((b.get("tp") or {}).get("n", 0) or 0))))
            },
        }

    by_section = {}
    for sec_id, b in section_bucket.items():
        errs = b.get("sec_errs") or []
        by_section[sec_id] = {
            "section_id": sec_id,
            "from_stop_idx": int(b.get("from_stop_idx") or 0),
            "to_stop_idx": int(b.get("to_stop_idx") or 0),
            "section": stats_from_errors(errs, thr),
            "section_signed": signed_error_stats(errs),
            "section_late_risk": late_risk_stats(errs),
        }

    kpi = {
        "meta": {
            "run_id": run_id,
            "timetable_path": timetable_path,
            "preset_info": preset_info,
            "headway_semantics": {
                "headway_arrival": "station arrival event spacing",
                "headway_stop_departure": "only real stop departures (dep_sim_s > arr_sim_s or runtime-tagged stop departure)",
                "headway_through": "only pass-through / skip-stop station crossing events",
                "headway_station_events_mixed": "mixed station leaving events: stop_departure + through_pass + dep_origin",
                "headway_departure": "deprecated alias of headway_station_events_mixed for backward compatibility",
            },
            "cfg": {
                "kpi_on_time_threshold_s": thr,
                "tp_time_window_enable": bool(getattr(cfg, "tp_time_window_enable", True)),
                "tp_early_margin_s": int(getattr(cfg, "tp_early_margin_s", 0) or 0),
                "tp_late_margin_s": int(getattr(cfg, "tp_late_margin_s", thr) or thr),
                "tp_use_forecast_target": bool(getattr(cfg, "tp_use_forecast_target", True)),
                "tp_forecast_quantile": str(getattr(cfg, "tp_forecast_quantile", "p50") or "p50"),
                "tp_default_target_ratio": float(getattr(cfg, "tp_default_target_ratio", 0.0) or 0.0),
                "kpi_ato_deadband_kmh": float(getattr(cfg, "kpi_ato_deadband_kmh", 0.0) or 0.0),
                "kpi_coast_decel_kmhps": float(getattr(cfg, "kpi_coast_decel_kmhps", 0.0) or 0.0),
                "kpi_ato_kp": float(getattr(cfg, "kpi_ato_kp", 0.0) or 0.0),
                "kpi_stop_margin_km": float(getattr(cfg, "kpi_stop_margin_km", 0.0) or 0.0),
                "kpi_target_filter_tau_s": float(getattr(cfg, "kpi_target_filter_tau_s", 0.0) or 0.0),
                "kpi_jerk_limit_ms3": float(getattr(cfg, "kpi_jerk_limit_ms3", 0.0) or 0.0),
                "min_cruise_kmh": float(getattr(cfg, "min_cruise_kmh", 0.0) or 0.0),
            },
            "events": {
                "tsr_events_n": len(getattr(cfg, "tsr_events", []) or []),
                "dwell_events_n": len(getattr(cfg, "dwell_events", []) or []),
            },
        },
        "kpi": {
            "arrival": stats_from_errors(arr_errs, thr),
            "departure": stats_from_errors(dep_errs, thr),
            "dwell": stats_from_errors(dwell_errs, thr),
            "section": stats_from_errors(sec_errs, thr),
            "arrival_signed": signed_error_stats(arr_errs),
            "departure_signed": signed_error_stats(dep_errs),
            "section_signed": signed_error_stats(sec_errs),
            "arrival_late_risk": late_risk_stats(arr_errs),
            "departure_late_risk": late_risk_stats(dep_errs),
            "section_late_risk": late_risk_stats(sec_errs),
            "interval_origin_departure": headway_stats(origin_dep_times),
            "interval_final_arrival": headway_stats(final_arr_times),
            "timing_points": {
                "arrival_window": {"early_margin_s": int(tp_early), "late_margin_s": int(tp_late)},
                "overall": {
                    "n": int(tp_overall.get("n", 0) or 0),
                    "hit": int(tp_overall.get("hit", 0) or 0),
                    "early_violation": int(tp_overall.get("early_violation", 0) or 0),
                    "late_violation": int(tp_overall.get("late_violation", 0) or 0),
                    "hit_rate": (float(tp_overall.get("hit", 0) or 0) / float(max(1, int(tp_overall.get("n", 0) or 0))))
                }
            },
            "by_station": by_station,
            "by_section": by_section,
        },
        "counts": {
            "n_rows": len(rows),
            "n_stations": len(by_station),
            "n_sections": len(by_section),
            "n_arr_samples": len(arr_errs),
            "n_dep_samples": len(dep_errs),
            "n_dwell_samples": len(dwell_errs),
            "n_section_samples": len(sec_errs),
        },
    }
    return {"rows": rows, "kpi": kpi}

def _qt_demo_world_items(stations: List[StationDef], geometry: TrackGeometry, font_name: str = "Microsoft YaHei") -> List[WorldItemState]:
    items: List[WorldItemState] = []
    pts = list(geometry.polyline_points() or [])
    if len(pts) >= 2:
        items.append(WorldItemState(
            kind="polyline",
            data={"points": pts},
            style={"fill": "#475569", "width": 10, "capstyle": "round", "joinstyle": "round"},
        ))
        items.append(WorldItemState(
            kind="polyline",
            data={"points": pts},
            style={"fill": "#cbd5e1", "width": 4, "capstyle": "round", "joinstyle": "round"},
        ))

    for st in list(stations or []):
        x, y = geometry.station_xy(st)
        role = str(getattr(st, "station_role", "auto") or "auto")
        is_terminal = role == "terminal" or st is stations[0] or st is stations[-1]
        passing_tracks = int(getattr(st, "passing_tracks", 0) or (1 if is_terminal else 2))
        passby_mode = str(getattr(st, "passby_mode", "auto") or "auto")
        if passby_mode == "auto":
            passby_mode = "none" if passing_tracks <= 1 else "overtake"

        platform_w = 72 if is_terminal else 60
        platform_h = 10
        platform_y = y + 22
        if passing_tracks >= 2:
            items.append(WorldItemState(
                kind="line",
                data={"x1": x - platform_w * 0.52, "y1": y + 16, "x2": x + platform_w * 0.52, "y2": y + 16},
                style={"width": 6, "fill": "#94a3b8", "capstyle": "round"},
            ))

        if passing_tracks >= 2 and passby_mode == "overtake":
            platform_fill = "#a7f3d0"
        elif passing_tracks >= 2:
            platform_fill = "#c7d2fe"
        else:
            platform_fill = "#93c5fd"

        items.extend([
            WorldItemState(kind="rect", data={"x": x, "y": platform_y, "w": platform_w, "h": platform_h}, style={"fill": platform_fill, "outline": ""}),
            WorldItemState(kind="oval", data={"x": x, "y": y, "w": 32, "h": 32}, style={"fill": "#ffffff", "outline": "#c7d2fe", "width": 2}),
            WorldItemState(kind="oval", data={"x": x, "y": y, "w": 18, "h": 18}, style={"fill": "#2563eb" if is_terminal else "#1d4ed8", "outline": "#eff6ff", "width": 2}),
            WorldItemState(kind="text", data={"x": x, "y": y - 34, "text": str(getattr(st, "name", "")), "anchor": "center"}, style={"font": (font_name, 11, "bold"), "fill": "#1e40af"}),
            WorldItemState(kind="text", data={"x": x, "y": y + 42, "text": f"K{float(getattr(st, 'km', 0.0)):.1f}", "anchor": "center"}, style={"font": (font_name, 9), "fill": "#64748b"}),
        ])
    return items
