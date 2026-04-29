from __future__ import annotations
from . import qt_runtime as _prev
def _merge_module(namespace):
    globals().update({k: v for k, v in namespace.items() if k not in {'__name__', '__package__', '__loader__', '__spec__', '__file__', '__cached__'}})

_merge_module(_prev.__dict__)

if PYSIDE6_AVAILABLE:
    from PySide6.QtWidgets import (
        QDockWidget, QTabWidget, QLineEdit, QSpinBox, QCheckBox, QFormLayout,
        QTextEdit, QScrollArea
    )

    def _qt_runtime_default_advanced_capabilities(self) -> Dict[str, bool]:
        return {
            'export_kpi': False,
            'export_run_graph': False,
            'export_speed': False,
            'export_forecast': False,
            'prediction_refresh': False,
            'experiment_batch': False,
            'experiment_summary': False,
        }

    def _qt_runtime_default_prediction_summary(self, *, include_mc: bool = False, n_mc: int = 0) -> Dict[str, Any]:
        return {
            'ok': False,
            'message': f'{self.runtime_label()} does not expose prediction summary in Qt yet.',
            'overview_text': '—',
            'train_text': '—',
            'station_text': '—',
            'point_text': '—',
            'summary_rows': [],
            'station_rows': [],
            'point_rows': [],
        }

    def _qt_runtime_default_export_action(self, action_key: str, out_dir: str, *, include_mc: bool = False, n_mc: int = 0) -> Tuple[bool, str, List[str]]:
        return False, f'{self.runtime_label()} does not support {action_key} export in Qt yet.', []

    def _qt_runtime_default_experiment_suites(self) -> List[str]:
        return []

    def _qt_runtime_default_experiment_status(self) -> str:
        return f'{self.runtime_label()} does not expose experiment batch controls in Qt yet.'

    def _qt_runtime_default_start_experiment_batch(self, out_root: str, suite_name: str) -> Tuple[bool, str]:
        return False, f'{self.runtime_label()} does not support experiment batch in Qt yet.'

    def _qt_runtime_default_cancel_experiment_batch(self) -> Tuple[bool, str]:
        return False, f'{self.runtime_label()} does not support experiment batch in Qt yet.'

    def _qt_runtime_default_build_experiment_summary(self, selected_dir: str, output_dir: Optional[str] = None) -> Tuple[bool, str, List[str]]:
        return False, f'{self.runtime_label()} does not support experiment summary in Qt yet.', []

    def _qt_runtime_default_disturbance_train_options(self) -> List[str]:
        return []

    def _qt_runtime_default_apply_train_disturbance_qt(self, train_no: str, kind: str, value: float) -> Tuple[bool, str]:
        return False, f'{self.runtime_label()} does not support manual train disturbance in Qt yet.'

    def _qt_runtime_default_clear_train_disturbance_qt(self, train_no: str) -> Tuple[bool, str]:
        return False, f'{self.runtime_label()} does not support manual train disturbance in Qt yet.'

    QtRuntimeSessionBase.advanced_capabilities = _qt_runtime_default_advanced_capabilities
    QtRuntimeSessionBase.prediction_summary_payload = _qt_runtime_default_prediction_summary
    QtRuntimeSessionBase.export_action = _qt_runtime_default_export_action
    QtRuntimeSessionBase.experiment_suite_options = _qt_runtime_default_experiment_suites
    QtRuntimeSessionBase.experiment_status_text = _qt_runtime_default_experiment_status
    QtRuntimeSessionBase.start_experiment_batch_qt = _qt_runtime_default_start_experiment_batch
    QtRuntimeSessionBase.cancel_experiment_batch_qt = _qt_runtime_default_cancel_experiment_batch
    QtRuntimeSessionBase.build_experiment_summary_qt = _qt_runtime_default_build_experiment_summary
    QtRuntimeSessionBase.disturbance_train_options = _qt_runtime_default_disturbance_train_options
    QtRuntimeSessionBase.apply_train_disturbance_qt = _qt_runtime_default_apply_train_disturbance_qt
    QtRuntimeSessionBase.clear_train_disturbance_qt = _qt_runtime_default_clear_train_disturbance_qt

    def _qt_engine_runtime_disturbance_train_options(self) -> List[str]:
        ui = self.ui
        names = set()
        try:
            for p in getattr(ui, 'plans', []) or []:
                no = str(getattr(p, 'train_no', '') or '').strip()
                if no:
                    names.add(no)
        except Exception:
            pass
        try:
            for tr in getattr(ui, 'trains', []) or []:
                no = str(getattr(tr, 'train_no', '') or '').strip()
                if no:
                    names.add(no)
        except Exception:
            pass
        return sorted(names)

    def _qt_engine_runtime_clear_decision_recheck_state(self):
        ui = self.ui
        # A manual train disturbance changes constrained ETA; stale prompt/deny locks should not
        # suppress later valid decisions. Applied pass-by plans remain intact.
        try:
            locks = getattr(ui, '_passby_decision_locks', None)
            if isinstance(locks, dict):
                for k, v in list(locks.items()):
                    status = str((v or {}).get('status', '') or '') if isinstance(v, dict) else ''
                    if status in ('prompted', 'denied', 'failed'):
                        locks.pop(k, None)
        except Exception:
            pass
        try:
            ui._passby_last_prompt_clock_s = -10 ** 9
        except Exception:
            pass
        for attr in ('_prediction_cache_summary_rows', '_prediction_cache_station_rows', '_prediction_cache_point_rows', '_prediction_cache_overview', '_forecast_cache_rows', '_forecast_mc_cache_rows'):
            try:
                setattr(ui, attr, None)
            except Exception:
                pass

    def _qt_engine_runtime_apply_train_disturbance_qt(self, train_no: str, kind: str, value: float) -> Tuple[bool, str]:
        ui = self.ui
        no = str(train_no or '').strip()
        if not no:
            return False, 'No train selected.'
        tr_obj = None
        try:
            for tr in getattr(ui, 'trains', []) or []:
                if str(getattr(tr, 'train_no', '') or '') == no:
                    tr_obj = tr
                    break
        except Exception:
            tr_obj = None
        try:
            pend = getattr(ui, '_pending_disturb_by_train', None)
            if not isinstance(pend, dict):
                pend = {}
                ui._pending_disturb_by_train = pend
        except Exception:
            pend = {}
        kind_norm = str(kind or '').strip().lower()
        sim_clock = int(self._current_sim_clock() or 0)
        try:
            if kind_norm in ('speedcap', 'speed_cap', 'speed cap', '限速降级'):
                cap = float(value or 0.0)
                if cap <= 0:
                    return self.clear_train_disturbance_qt(no)
                if tr_obj is not None:
                    tr_obj.speed_cap_kmh = float(cap)
                pend.setdefault(no, {})['speed_cap_kmh'] = float(cap)
                msg = f'Train {no}: speed cap set to {cap:.0f} km/h.'
                rule_type = 'manual_speedcap'
                audit_value = cap
            elif kind_norm in ('extradwell', 'extra_dwell', 'extra dwell', '异常长停'):
                extra = int(round(float(value or 0.0)))
                if extra <= 0:
                    return self.clear_train_disturbance_qt(no)
                immediate = False
                if tr_obj is not None and str(getattr(tr_obj, 'state', '') or '') == 'DWELL':
                    tr_obj.dwell_end_clock_s = int(getattr(tr_obj, 'dwell_end_clock_s', sim_clock) or sim_clock) + int(extra)
                    tr_obj.dwell_extra_s = int(getattr(tr_obj, 'dwell_extra_s', 0) or 0) + int(extra)
                    try:
                        si = int(getattr(tr_obj, 'dwell_stop_i', -1) or -1)
                        if getattr(tr_obj, 'dwell_extra_by_stop_s', None) and 0 <= si < len(tr_obj.dwell_extra_by_stop_s):
                            tr_obj.dwell_extra_by_stop_s[si] = int(tr_obj.dwell_extra_by_stop_s[si] or 0) + int(extra)
                    except Exception:
                        pass
                    immediate = True
                else:
                    if tr_obj is not None:
                        tr_obj.extra_dwell_pending_s = int(extra)
                        tr_obj.extra_dwell_station_idx = -1
                    pend.setdefault(no, {})['extra_dwell_pending_s'] = int(extra)
                    pend.setdefault(no, {})['extra_dwell_station_idx'] = -1
                msg = f'Train {no}: extra dwell +{extra}s' + (' applied now.' if immediate else ' queued for next stop.')
                rule_type = 'manual_extra_dwell'
                audit_value = extra
            else:
                return False, f'Unsupported disturbance type: {kind}'
            try:
                if hasattr(ui, '_append_disturbance_audit_row'):
                    ui._append_disturbance_audit_row({
                        'sim_time_s': sim_clock, 'rule_id': f'manual_{no}_{sim_clock}',
                        'rule_type': rule_type, 'action': 'apply', 'train_no': no,
                        'value': audit_value, 'reason': 'Manual Qt train disturbance', 'note': msg,
                    })
            except Exception:
                pass
            try:
                if hasattr(ui, '_append_log_line'):
                    ui._append_log_line(msg)
            except Exception:
                pass
            self._clear_decision_recheck_state()
            return True, msg
        except Exception as exc:
            return False, f'Failed to apply disturbance: {exc}'

    def _qt_engine_runtime_clear_train_disturbance_qt(self, train_no: str) -> Tuple[bool, str]:
        ui = self.ui
        no = str(train_no or '').strip()
        if not no:
            return False, 'No train selected.'
        try:
            for tr in getattr(ui, 'trains', []) or []:
                if str(getattr(tr, 'train_no', '') or '') == no:
                    tr.speed_cap_kmh = None
                    tr.extra_dwell_pending_s = 0
                    tr.extra_dwell_station_idx = -1
        except Exception:
            pass
        try:
            pend = getattr(ui, '_pending_disturb_by_train', None)
            if isinstance(pend, dict):
                pend.pop(no, None)
        except Exception:
            pass
        sim_clock = int(self._current_sim_clock() or 0)
        msg = f'Train {no}: manual disturbance cleared.'
        try:
            if hasattr(ui, '_append_disturbance_audit_row'):
                ui._append_disturbance_audit_row({'sim_time_s': sim_clock, 'rule_id': f'manual_clear_{no}_{sim_clock}', 'rule_type': 'manual_clear', 'action': 'clear', 'train_no': no, 'reason': 'Manual Qt train disturbance', 'note': msg})
        except Exception:
            pass
        try:
            if hasattr(ui, '_append_log_line'):
                ui._append_log_line(msg)
        except Exception:
            pass
        self._clear_decision_recheck_state()
        return True, msg

    QtEngineRuntimeSession.disturbance_train_options = _qt_engine_runtime_disturbance_train_options
    QtEngineRuntimeSession._clear_decision_recheck_state = _qt_engine_runtime_clear_decision_recheck_state
    QtEngineRuntimeSession.apply_train_disturbance_qt = _qt_engine_runtime_apply_train_disturbance_qt
    QtEngineRuntimeSession.clear_train_disturbance_qt = _qt_engine_runtime_clear_train_disturbance_qt

    def _qt_engine_runtime_advanced_capabilities(self) -> Dict[str, bool]:
        return {
            'export_kpi': True,
            'export_run_graph': True,
            'export_speed': True,
            'export_forecast': True,
            'prediction_refresh': True,
            'experiment_batch': True,
            'experiment_summary': True,
        }

    def _qt_engine_runtime_prediction_summary(self, *, include_mc: bool = False, n_mc: int = 0) -> Dict[str, Any]:
        ui = self.ui
        if not bool(getattr(ui, 'timetable_loaded', False)):
            return {
                'ok': False,
                'message': '请先加载时刻表后再查看预测摘要。',
                'overview_text': 'No timetable loaded',
                'train_text': '—',
                'station_text': '—',
                'point_text': '—',
                'summary_rows': [],
                'station_rows': [],
                'point_rows': [],
            }
        if not bool(getattr(ui, 'has_started', False)):
            return {
                'ok': False,
                'message': '真实引擎尚未开始运行，预测摘要不可用。',
                'overview_text': 'Simulation not started',
                'train_text': '—',
                'station_text': '—',
                'point_text': '—',
                'summary_rows': [],
                'station_rows': [],
                'point_rows': [],
            }
        sim_clock_s = int(getattr(ui, '_last_sim_clock_s', 0) or self._current_sim_clock() or 0)
        if sim_clock_s <= 0:
            sim_clock_s = int(self._current_sim_clock() or 0)
        try:
            eng = getattr(ui, 'engine', None)
            if eng is not None:
                bundle = eng.build_prediction_bundle(sim_clock_s, n_mc=(int(n_mc) if include_mc else 0))
            else:
                bundle = ui.prediction_service.build_bundle(sim_clock_s, include_mc=bool(include_mc), n_mc=int(n_mc or 0))
        except Exception as exc:
            return {
                'ok': False,
                'message': f'构建预测摘要失败：{exc}',
                'overview_text': 'Prediction failed',
                'train_text': '—',
                'station_text': '—',
                'point_text': '—',
                'summary_rows': [],
                'station_rows': [],
                'point_rows': [],
            }
        summary_rows = list(bundle.get('summary_rows', []) or [])
        station_rows = list(bundle.get('key_station_rows', []) or [])
        point_rows = list(bundle.get('key_point_rows', []) or [])
        overview = dict(bundle.get('risk_overview', {}) or {})
        diagnostics = dict(bundle.get('diagnostics', {}) or {})
        top_train = summary_rows[0] if summary_rows else {}
        top_station = station_rows[0] if station_rows else {}
        top_point = point_rows[0] if point_rows else {}
        overview_text = (
            f"H(train/station/point)={int(overview.get('high_risk_train_count', 0) or 0)}/"
            f"{int(overview.get('high_risk_station_count', 0) or 0)}/"
            f"{int(overview.get('high_risk_point_count', 0) or 0)} · horizon="
            f"{int(overview.get('horizon_min', 0) or 0)}min"
        ) if overview else 'No risk overview'
        train_text = (
            f"{top_train.get('train_no', '')} · {top_train.get('risk_level', '')} · score={top_train.get('risk_score', '')}"
            if top_train else '—'
        )
        station_text = (
            f"{top_station.get('station_name', top_station.get('station_id', ''))} · {top_station.get('risk_level', '')} · score={top_station.get('risk_score', '')}"
            if top_station else '—'
        )
        point_text = (
            f"{top_point.get('point_id', '')} · {top_point.get('risk_level', '')} · score={top_point.get('risk_score', '')}"
            if top_point else '—'
        )
        ui._prediction_cache_summary_rows = summary_rows
        ui._prediction_cache_station_rows = station_rows
        ui._prediction_cache_point_rows = point_rows
        ui._prediction_cache_overview = overview
        return {
            'ok': True,
            'message': f'预测摘要已刷新：clock={sim_clock_s}s',
            'overview_text': overview_text,
            'train_text': train_text,
            'station_text': station_text,
            'point_text': point_text,
            'summary_rows': summary_rows,
            'station_rows': station_rows,
            'point_rows': point_rows,
            'overview': overview,
            'diagnostics': diagnostics,
            'bundle': bundle,
        }

    def _qt_engine_runtime_export_action(self, action_key: str, out_dir: str, *, include_mc: bool = False, n_mc: int = 0) -> Tuple[bool, str, List[str]]:
        ui = self.ui
        base_out_dir = str(out_dir or '').strip()
        if not base_out_dir:
            return False, '请先选择输出目录。', []

        def _resolve_export_target_dir(base_dir: str, action: str) -> str:
            target = str(base_dir or '').strip()
            if not target:
                return target
            try:
                if action in ('kpi', 'run_graph', 'forecast', 'speed'):
                    base_name = os.path.basename(os.path.normpath(target))
                    if not str(base_name).startswith('run_'):
                        parent = ui._normalize_run_parent_dir(target) if hasattr(ui, '_normalize_run_parent_dir') else target
                        rid = str(getattr(ui, 'run_id', '') or '')
                        if not rid and hasattr(ui, '_new_run_id'):
                            rid = str(ui._new_run_id())
                            ui.run_id = rid
                        target = os.path.join(parent, f'run_{rid or "qt"}')
                os.makedirs(target, exist_ok=True)
                if hasattr(ui, '_ensure_export_tree'):
                    ui._ensure_export_tree(target)
            except Exception:
                os.makedirs(target, exist_ok=True)
            return target

        out_dir = _resolve_export_target_dir(base_out_dir, str(action_key))
        paths: List[str] = []
        try:
            if action_key == 'kpi':
                csv_path, json_path = ui._export_kpi_reports(out_dir)
                paths.extend([csv_path, json_path])
                for extra in [
                    getattr(ui, '_last_manifest_path', ''),
                    getattr(ui, '_last_readable_report_path', ''),
                ]:
                    if extra:
                        paths.append(str(extra))
                msg = f'KPI 导出完成：{os.path.basename(out_dir)}'
            elif action_key == 'run_graph':
                rows = getattr(ui, '_last_results_rows', None) or []
                if not rows:
                    eng = getattr(ui, 'engine', None)
                    payload = eng.compute_kpi_payload() if eng is not None else ui._compute_kpi()
                    rows = payload.get('rows', []) or []
                    ui._last_results_rows = rows
                try:
                    stations_snapshot = copy.deepcopy(list(getattr(ui, 'stations', []) or []))
                except Exception:
                    stations_snapshot = list(getattr(ui, 'stations', []) or [])
                paths = list(ui._export_run_graph_files(out_dir=out_dir, rows=rows, stations_override=stations_snapshot) or [])
                msg = f'运行图导出完成：{len(paths)} files'
            elif action_key == 'speed':
                if not any(len(v) > 0 for v in getattr(ui, 'speed_log', {}).values()):
                    return False, '当前没有速度采样数据可导出。', []
                csv_path = os.path.join(out_dir, 'speed_curve.csv')
                with open(csv_path, 'w', newline='', encoding='utf-8-sig') as f:
                    w = csv.writer(f)
                    w.writerow([
                        'train_no', 't_rel_s', 'speed_kmh', 'v_limit_kmh',
                        'head_km', 'target_station', 'eoa_km',
                        'approach_soft_active', 'approach_soft_vcap_kmh', 'approach_soft_front_train',
                        'approach_hold_active', 'approach_hold_km',
                        'passby_role', 'track_slot'
                    ])
                    for train_no in sorted(ui.speed_log.keys()):
                        for it in ui.speed_log.get(train_no, []):
                            if it is None:
                                continue
                            row = list(it)
                            if len(row) < 3:
                                continue
                            while len(row) < 13:
                                row.append('')
                            t, v, vl = row[0], row[1], row[2]
                            w.writerow([
                                train_no,
                                float(t),
                                float(v),
                                '' if vl == '' else float(vl),
                                row[3], row[4], row[5],
                                row[6], row[7], row[8],
                                row[9], row[10], row[11], row[12],
                            ])
                paths = [csv_path]
                msg = f'速度曲线导出完成：{os.path.basename(csv_path)}'
            elif action_key == 'forecast':
                pred = self.prediction_summary_payload(include_mc=bool(include_mc), n_mc=int(n_mc or 0))
                if not bool(pred.get('ok', False)):
                    return False, str(pred.get('message', '预测导出失败。')), []
                bundle = pred.get('bundle', {}) or {}
                rows = list(bundle.get('rows', []) or [])
                meta = dict(bundle.get('meta', {}) or {})
                summary_rows = list(bundle.get('summary_rows', []) or [])
                station_rows = list(bundle.get('key_station_rows', []) or [])
                point_rows = list(bundle.get('key_point_rows', []) or [])
                snapshot = bundle.get('snapshot', None)
                overview = dict(bundle.get('risk_overview', {}) or {})
                diagnostics = dict(bundle.get('diagnostics', {}) or {})
                attribution_rows = list(bundle.get('attribution_rows', []) or [])
                mc_summary_rows = list(bundle.get('mc_summary_rows', []) or [])
                mc_diag = dict(bundle.get('mc_diagnostics', {}) or {})
                mc_rows = list(bundle.get('mc_rows', []) or [])
                mc_meta = dict(bundle.get('mc_meta', {}) or {})
                tree = ui._ensure_export_tree(out_dir)
                reports_dir = tree['reports']
                snapshots_dir = tree['snapshots']
                debug_dir = tree['debug']

                def _write_rows_csv(path: str, rows_in: List[dict], meta_in: Optional[dict] = None):
                    headers = list(rows_in[0].keys()) if rows_in else list((meta_in or {}).keys())
                    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                        w = csv.DictWriter(f, fieldnames=headers)
                        w.writeheader()
                        for rr in rows_in:
                            w.writerow(rr)

                pred_csv_path = os.path.join(reports_dir, 'prediction_minute.csv')
                pred_json_path = os.path.join(reports_dir, 'prediction_meta.json')
                overview_csv_path = os.path.join(reports_dir, 'prediction_risk_overview.csv')
                overview_json_path = os.path.join(reports_dir, 'prediction_risk_overview.json')
                summary_csv_path = os.path.join(reports_dir, 'prediction_summary.csv')
                station_csv_path = os.path.join(reports_dir, 'key_station_risk.csv')
                point_csv_path = os.path.join(reports_dir, 'key_point_risk.csv')
                attribution_csv_path = os.path.join(reports_dir, 'prediction_risk_attribution.csv')
                mc_summary_csv_path = os.path.join(reports_dir, 'prediction_mc_summary.csv')
                _write_rows_csv(pred_csv_path, rows, meta)
                with open(pred_json_path, 'w', encoding='utf-8') as f:
                    json.dump(meta, f, ensure_ascii=False, indent=2)
                _write_rows_csv(overview_csv_path, [overview] if overview else [], overview)
                safe_write_json(overview_json_path, overview)
                _write_rows_csv(summary_csv_path, summary_rows, {})
                _write_rows_csv(station_csv_path, station_rows, {})
                _write_rows_csv(point_csv_path, point_rows, {})
                _write_rows_csv(attribution_csv_path, attribution_rows, {})
                _write_rows_csv(mc_summary_csv_path, mc_summary_rows, {})
                readable_path = ''
                try:
                    readable_path = ui._write_prediction_readable_workbook(
                        out_dir,
                        snapshot=snapshot,
                        summary_rows=summary_rows,
                        station_rows=station_rows,
                        point_rows=point_rows,
                        overview=overview,
                        meta=meta,
                        diagnostics=diagnostics,
                        attribution_rows=attribution_rows,
                        mc_summary_rows=mc_summary_rows,
                        mc_diagnostics=mc_diag,
                    )
                except Exception:
                    readable_path = ''
                png_paths: List[str] = []
                try:
                    png_paths.extend(ui._save_forecast_png(rows, out_dir, prefix='prediction'))
                    png_paths.extend(ui._save_prediction_risk_figures(rows, summary_rows, station_rows, point_rows, out_dir, prefix='prediction'))
                    if mc_rows:
                        png_paths.extend(ui._save_prediction_mc_figures(rows, mc_rows, summary_rows, station_rows, out_dir, prefix='prediction'))
                except Exception:
                    pass
                mc_csv_path = None
                mc_json_path = None
                if mc_rows:
                    mc_csv_path = os.path.join(reports_dir, 'prediction_mc_minute.csv')
                    mc_json_path = os.path.join(reports_dir, 'prediction_mc_meta.json')
                    _write_rows_csv(mc_csv_path, mc_rows, mc_meta)
                    with open(mc_json_path, 'w', encoding='utf-8') as f:
                        json.dump(mc_meta, f, ensure_ascii=False, indent=2)
                try:
                    snap_dict = asdict(snapshot) if hasattr(snapshot, '__dataclass_fields__') else (snapshot or {})
                except Exception:
                    snap_dict = snapshot if isinstance(snapshot, dict) else {}
                safe_write_json(os.path.join(snapshots_dir, 'prediction_snapshot.json'), snap_dict)
                safe_write_json(os.path.join(debug_dir, 'prediction_diagnostics.json'), diagnostics)
                safe_write_json(os.path.join(debug_dir, 'prediction_mc_diagnostics.json'), mc_diag)
                paths = [pred_csv_path, pred_json_path, overview_csv_path, overview_json_path, summary_csv_path, station_csv_path, point_csv_path, attribution_csv_path, mc_summary_csv_path]
                if readable_path:
                    paths.append(readable_path)
                if mc_csv_path:
                    paths.extend([mc_csv_path, mc_json_path])
                paths.extend(png_paths)
                msg = f'预测导出完成：{len(paths)} files'
            else:
                return False, f'未知高级导出动作：{action_key}', []
        except Exception as exc:
            err_log = ''
            try:
                err_log = ui._write_export_error_log(out_dir or base_out_dir, f'qt_export_{action_key}', err=exc, tb_text=traceback.format_exc())
            except Exception:
                err_log = ''
            if err_log:
                return False, f'{action_key} 导出失败：{exc}｜错误日志：{err_log}', []
            return False, f'{action_key} 导出失败：{exc}', []
        self._advanced_last_output_dir = out_dir
        msg = (str(msg) + '\n输出目录：' + str(out_dir)) if out_dir else str(msg)
        return True, msg, [str(p) for p in paths if p]

    def _qt_engine_runtime_experiment_suites(self) -> List[str]:
        ui = self.ui
        mapping = dict(getattr(ui, '_experiment_suite_cn_to_disp', {}) or {})
        keys = list(mapping.keys()) or list(EXPERIMENT_SUITE_PRESETS.keys())
        return [str(mapping.get(k, k)) for k in keys]

    def _qt_engine_runtime_experiment_status(self) -> str:
        ui = self.ui
        state = getattr(ui, '_batch_experiment_state', None)
        mapping = dict(getattr(ui, '_experiment_suite_cn_to_disp', {}) or {})
        if isinstance(state, dict):
            total = len(list(state.get('cases', []) or []))
            current_idx = int(state.get('current_idx', -1) or -1)
            active = state.get('active_case') or {}
            case_name = str(active.get('case_name', '') or '')
            root_dir = str(state.get('root_dir', '') or '')
            status = str(state.get('status', 'running') or 'running')
            return f'status={status} · case {max(0, current_idx + 1)}/{max(1, total)} · {case_name or "pending"}\n{root_dir}'
        suite_cn = getattr(ui, '_current_experiment_suite_cn', '') or (list(EXPERIMENT_SUITE_PRESETS.keys())[0] if EXPERIMENT_SUITE_PRESETS else '')
        suite_disp = str(mapping.get(str(suite_cn), suite_cn))
        try:
            cases = len(ui._build_experiment_suite_cases(str(suite_cn)) or [])
        except Exception:
            cases = 0
        return f'suite={suite_disp} · cases={cases} · idle'

    def _qt_engine_runtime_start_experiment_batch(self, out_root: str, suite_name: str) -> Tuple[bool, str]:
        ui = self.ui
        if not bool(getattr(ui, 'timetable_loaded', False)):
            return False, '请先加载时刻表后再启动实验批次。'
        disp_to_cn = {str(v): str(k) for k, v in dict(getattr(ui, '_experiment_suite_cn_to_disp', {}) or {}).items()}
        suite_cn = disp_to_cn.get(str(suite_name), str(suite_name))
        try:
            if hasattr(ui, 'experiment_suite_var'):
                ui.experiment_suite_var.set(str(suite_cn))
        except Exception:
            pass
        try:
            ui._current_experiment_suite_cn = str(suite_cn)
        except Exception:
            pass
        if hasattr(ui, '_update_experiment_suite_summary'):
            try:
                ui._update_experiment_suite_summary()
            except Exception:
                pass
        starter = getattr(ui, 'start_experiment_batch_headless', None)
        if callable(starter):
            ok, msg = starter(str(out_root or ''), str(suite_cn))
            if not ok:
                return False, str(msg)
        else:
            return False, '当前后端不支持 Qt 原生实验批次启动。'
        state = getattr(ui, '_batch_experiment_state', None)
        if isinstance(state, dict):
            root_dir = str(state.get('root_dir', '') or out_root)
            self._advanced_last_output_dir = root_dir
            return True, f'实验批次已启动：{os.path.basename(root_dir)}'
        return False, '实验批次未启动。'

    def _qt_engine_runtime_cancel_experiment_batch(self) -> Tuple[bool, str]:
        ui = self.ui
        if not isinstance(getattr(ui, '_batch_experiment_state', None), dict):
            return False, '当前没有正在运行的实验批次。'
        try:
            ui._cancel_batch_experiment()
        except Exception as exc:
            return False, f'取消实验批次失败：{exc}'
        return True, '已请求取消当前实验批次。'

    def _qt_engine_runtime_build_experiment_summary(self, selected_dir: str, output_dir: Optional[str] = None) -> Tuple[bool, str, List[str]]:
        ui = self.ui
        selected_dir = str(selected_dir or '').strip()
        if not selected_dir:
            return False, '请先选择实验目录。', []
        if output_dir is None:
            try:
                selected_name = os.path.basename(os.path.normpath(selected_dir))
            except Exception:
                selected_name = ''
            output_dir = os.path.dirname(os.path.normpath(selected_dir)) if str(selected_name).startswith('run_') else selected_dir
        try:
            payload = ui._build_experiment_summary_payload(selected_dir, output_dir=output_dir, progress_cb=lambda _p, _m: None, is_cancelled=lambda: False)
        except Exception as exc:
            return False, f'构建实验汇总失败：{exc}', []
        paths = [str(p) for p in list((payload or {}).get('paths', []) or []) if p]
        diag = (payload or {}).get('diag', {}) or {}
        diag_text = ui._format_compare_diag(diag) if hasattr(ui, '_format_compare_diag') else ''
        self._advanced_last_output_dir = str(output_dir or selected_dir)
        return True, ('实验汇总已生成。' + (f'\n{diag_text}' if diag_text else '')), paths

    QtEngineRuntimeSession.advanced_capabilities = _qt_engine_runtime_advanced_capabilities
    QtEngineRuntimeSession.prediction_summary_payload = _qt_engine_runtime_prediction_summary
    QtEngineRuntimeSession.export_action = _qt_engine_runtime_export_action
    QtEngineRuntimeSession.experiment_suite_options = _qt_engine_runtime_experiment_suites
    QtEngineRuntimeSession.experiment_status_text = _qt_engine_runtime_experiment_status
    QtEngineRuntimeSession.start_experiment_batch_qt = _qt_engine_runtime_start_experiment_batch
    QtEngineRuntimeSession.cancel_experiment_batch_qt = _qt_engine_runtime_cancel_experiment_batch
    QtEngineRuntimeSession.build_experiment_summary_qt = _qt_engine_runtime_build_experiment_summary

    _qt_old_engine_tick_step4 = QtEngineRuntimeSession.tick
    def _qt_engine_tick_step4(self, dt_real: float):
        _qt_old_engine_tick_step4(self, dt_real)
        ui = self.ui
        try:
            if isinstance(getattr(ui, '_batch_experiment_state', None), dict):
                ui._batch_experiment_tick()
        except Exception:
            pass
        try:
            ui.root.update_idletasks()
            ui.root.update()
        except Exception:
            pass
    QtEngineRuntimeSession.tick = _qt_engine_tick_step4

    _qt_step4_old_controller_init = QtPrototypeController.__init__
    _qt_step4_old_switch_runtime = QtPrototypeController._switch_runtime
    _qt_step4_old_refresh_ui = QtPrototypeController.refresh_ui_from_runtime

    def _qt_controller_pick_directory(self, line_edit: QLineEdit, title: str):
        current = str(line_edit.text() or '').strip()
        base = current or os.getcwd()
        picked = QFileDialog.getExistingDirectory(self.window, title, base)
        if picked:
            line_edit.setText(str(picked))
            self.window.set_status(str(picked))

    def _qt_controller_toggle_mc_spin(self, checked: bool):
        self.window.spn_adv_mc.setEnabled(bool(checked))

    def _qt_controller_resolve_output_dir(self) -> str:
        path = str(self.window.ed_adv_export_dir.text() or '').strip()
        if path:
            return path
        base = ''
        try:
            loaded = str(self.runtime.loaded_timetable_path() or '')
            if loaded:
                base = os.path.dirname(loaded)
        except Exception:
            base = ''
        return base or os.getcwd()

    def _qt_controller_resolve_experiment_root(self) -> str:
        path = str(self.window.ed_adv_experiment_root.text() or '').strip()
        if path:
            return path
        loaded = str(self.runtime.loaded_timetable_path() or '')
        return (os.path.dirname(loaded) if loaded else os.getcwd())

    def _qt_controller_resolve_summary_dir(self) -> str:
        path = str(self.window.ed_adv_experiment_summary_dir.text() or '').strip()
        if path:
            return path
        return self._resolve_experiment_root()

    def _qt_controller_refresh_advanced_caps(self):
        caps = self.runtime.advanced_capabilities() if hasattr(self.runtime, 'advanced_capabilities') else {}
        self.window.btn_adv_export_kpi.setEnabled(bool(caps.get('export_kpi', False)))
        self.window.btn_adv_export_graph.setEnabled(bool(caps.get('export_run_graph', False)))
        self.window.btn_adv_export_speed.setEnabled(bool(caps.get('export_speed', False)))
        self.window.btn_adv_export_forecast.setEnabled(bool(caps.get('export_forecast', False)))
        self.window.btn_adv_refresh_prediction.setEnabled(bool(caps.get('prediction_refresh', False)))
        self.window.btn_adv_start_experiment.setEnabled(bool(caps.get('experiment_batch', False)))
        self.window.btn_adv_cancel_experiment.setEnabled(bool(caps.get('experiment_batch', False)))
        self.window.btn_adv_build_experiment_summary.setEnabled(bool(caps.get('experiment_summary', False)))
        combo = self.window.combo_adv_experiment_suite
        suites = [str(x) for x in (self.runtime.experiment_suite_options() or [])] if hasattr(self.runtime, 'experiment_suite_options') else []
        combo.setEnabled(bool(suites))
        try:
            popup_visible = bool(combo.view().isVisible())
        except Exception:
            popup_visible = False
        if not popup_visible:
            current = str(combo.currentText() or '')
            existing = [str(combo.itemText(i)) for i in range(combo.count())]
            if existing != suites:
                old_block = combo.blockSignals(True)
                try:
                    combo.clear()
                    combo.addItems(suites)
                    if current in suites:
                        combo.setCurrentText(current)
                    elif suites:
                        combo.setCurrentText(suites[0])
                finally:
                    combo.blockSignals(old_block)
            elif current not in suites and suites:
                old_block = combo.blockSignals(True)
                try:
                    combo.setCurrentText(suites[0])
                finally:
                    combo.blockSignals(old_block)
        self._refresh_experiment_panel()

    def _qt_controller_refresh_prediction_panel(self):
        caps = self.runtime.advanced_capabilities() if hasattr(self.runtime, 'advanced_capabilities') else {}
        if not bool(caps.get('prediction_refresh', False)):
            self.window.lbl_adv_prediction_overview.setText('Prediction summary not available in current runtime')
            self.window.lbl_adv_prediction_train.setText('—')
            self.window.lbl_adv_prediction_station.setText('—')
            self.window.lbl_adv_prediction_point.setText('—')
            self.window.txt_adv_prediction_diag.setPlainText('Switch to Engine native runtime to use prediction summary.')
            return
        if not hasattr(self, '_adv_prediction_cache'):
            self._adv_prediction_cache = {
                'overview_text': 'Press "Refresh prediction summary" to update.',
                'train_text': '—',
                'station_text': '—',
                'point_text': '—',
                'message': 'Ready',
            }
        cache = dict(getattr(self, '_adv_prediction_cache', {}) or {})
        self.window.lbl_adv_prediction_overview.setText(str(cache.get('overview_text', '—')))
        self.window.lbl_adv_prediction_train.setText(str(cache.get('train_text', '—')))
        self.window.lbl_adv_prediction_station.setText(str(cache.get('station_text', '—')))
        self.window.lbl_adv_prediction_point.setText(str(cache.get('point_text', '—')))
        diag_lines = [str(cache.get('message', 'Ready'))]
        diag = dict(cache.get('diagnostics', {}) or {})
        if diag:
            for k, v in list(diag.items())[:12]:
                diag_lines.append(f'{k}: {v}')
        self.window.txt_adv_prediction_diag.setPlainText('\n'.join(diag_lines))

    def _qt_controller_refresh_experiment_panel(self):
        text = self.runtime.experiment_status_text() if hasattr(self.runtime, 'experiment_status_text') else '—'
        self.window.lbl_adv_experiment_status.setText(str(text or '—'))

    def _qt_controller_run_export_action(self, action_key: str):
        out_dir = self._resolve_output_dir()
        self.window.ed_adv_export_dir.setText(out_dir)
        include_mc = bool(self.window.chk_adv_mc.isChecked())
        n_mc = int(self.window.spn_adv_mc.value() or 0)
        ok, msg, paths = self.runtime.export_action(str(action_key), out_dir, include_mc=include_mc, n_mc=n_mc) if hasattr(self.runtime, 'export_action') else (False, '当前运行时不支持高级导出。', [])
        self.window.lbl_adv_export_status.setText(str(msg or '—'))
        self.window.txt_adv_export_paths.setPlainText('\n'.join([str(p) for p in paths if p]))
        self._recent_message(msg)
        self.window.set_status(msg)

    def _qt_controller_refresh_prediction_action(self):
        include_mc = bool(self.window.chk_adv_mc.isChecked())
        n_mc = int(self.window.spn_adv_mc.value() or 0)
        payload = self.runtime.prediction_summary_payload(include_mc=include_mc, n_mc=n_mc) if hasattr(self.runtime, 'prediction_summary_payload') else {'ok': False, 'message': '当前运行时不支持预测摘要。'}
        self._adv_prediction_cache = dict(payload or {})
        self._refresh_prediction_panel()
        msg = str((payload or {}).get('message', '预测摘要已刷新'))
        self._recent_message(msg)
        self.window.set_status(msg)

    def _qt_controller_start_experiment_action(self):
        out_root = self._resolve_experiment_root()
        self.window.ed_adv_experiment_root.setText(out_root)
        suite = str(self.window.combo_adv_experiment_suite.currentText() or '')
        ok, msg = self.runtime.start_experiment_batch_qt(out_root, suite) if hasattr(self.runtime, 'start_experiment_batch_qt') else (False, '当前运行时不支持实验批次。')
        self._recent_message(msg)
        self.window.set_status(msg)
        self._refresh_experiment_panel()

    def _qt_controller_cancel_experiment_action(self):
        ok, msg = self.runtime.cancel_experiment_batch_qt() if hasattr(self.runtime, 'cancel_experiment_batch_qt') else (False, '当前运行时不支持实验批次。')
        self._recent_message(msg)
        self.window.set_status(msg)
        self._refresh_experiment_panel()

    def _qt_controller_build_experiment_summary_action(self):
        selected_dir = self._resolve_summary_dir()
        self.window.ed_adv_experiment_summary_dir.setText(selected_dir)
        ok, msg, paths = self.runtime.build_experiment_summary_qt(selected_dir) if hasattr(self.runtime, 'build_experiment_summary_qt') else (False, '当前运行时不支持实验汇总。', [])
        self.window.txt_adv_experiment_paths.setPlainText('\n'.join([str(p) for p in paths if p]))
        self._recent_message(msg)
        self.window.set_status(msg)
        self._refresh_experiment_panel()

    def _qt_controller_refresh_disturbance_train_options(self):
        combo = getattr(self.window, 'combo_adv_dist_train', None)
        if combo is None:
            return
        current = str(combo.currentText() or '')
        trains = list(self.runtime.disturbance_train_options() or []) if hasattr(self.runtime, 'disturbance_train_options') else []
        old_block = combo.blockSignals(True)
        try:
            combo.clear()
            combo.addItems([str(x) for x in trains])
            if current in trains:
                combo.setCurrentText(current)
            elif trains:
                combo.setCurrentText(trains[0])
        finally:
            combo.blockSignals(old_block)
        if hasattr(self.window, 'lbl_adv_dist_status') and not trains:
            self.window.lbl_adv_dist_status.setText('No train available. Load a timetable first.')

    def _qt_controller_apply_train_disturbance_action(self):
        self._refresh_disturbance_train_options()
        no = str(getattr(self.window, 'combo_adv_dist_train', None).currentText() or '') if hasattr(self.window, 'combo_adv_dist_train') else ''
        kind_disp = str(getattr(self.window, 'combo_adv_dist_type', None).currentText() or '') if hasattr(self.window, 'combo_adv_dist_type') else ''
        kind = 'extradwell' if ('dwell' in kind_disp.lower() or '长停' in kind_disp) else 'speedcap'
        val = float(getattr(self.window, 'spn_adv_dist_value', None).value() or 0) if hasattr(self.window, 'spn_adv_dist_value') else 0.0
        ok, msg = self.runtime.apply_train_disturbance_qt(no, kind, val) if hasattr(self.runtime, 'apply_train_disturbance_qt') else (False, 'Current runtime does not support train disturbance.')
        if hasattr(self.window, 'lbl_adv_dist_status'):
            self.window.lbl_adv_dist_status.setText(str(msg or '—'))
        self._recent_message(msg)
        self.window.set_status(msg)
        try:
            self._refresh_prediction_action()
        except Exception:
            pass

    def _qt_controller_clear_train_disturbance_action(self):
        self._refresh_disturbance_train_options()
        no = str(getattr(self.window, 'combo_adv_dist_train', None).currentText() or '') if hasattr(self.window, 'combo_adv_dist_train') else ''
        ok, msg = self.runtime.clear_train_disturbance_qt(no) if hasattr(self.runtime, 'clear_train_disturbance_qt') else (False, 'Current runtime does not support train disturbance.')
        if hasattr(self.window, 'lbl_adv_dist_status'):
            self.window.lbl_adv_dist_status.setText(str(msg or '—'))
        self._recent_message(msg)
        self.window.set_status(msg)
        try:
            self._refresh_prediction_action()
        except Exception:
            pass

    QtPrototypeController._pick_directory = _qt_controller_pick_directory
    QtPrototypeController._toggle_mc_spin = _qt_controller_toggle_mc_spin
    QtPrototypeController._resolve_output_dir = _qt_controller_resolve_output_dir
    QtPrototypeController._resolve_experiment_root = _qt_controller_resolve_experiment_root
    QtPrototypeController._resolve_summary_dir = _qt_controller_resolve_summary_dir
    QtPrototypeController._refresh_advanced_caps = _qt_controller_refresh_advanced_caps
    QtPrototypeController._refresh_prediction_panel = _qt_controller_refresh_prediction_panel
    QtPrototypeController._refresh_experiment_panel = _qt_controller_refresh_experiment_panel
    QtPrototypeController._run_export_action = _qt_controller_run_export_action
    QtPrototypeController._refresh_prediction_action = _qt_controller_refresh_prediction_action
    QtPrototypeController._start_experiment_action = _qt_controller_start_experiment_action
    QtPrototypeController._cancel_experiment_action = _qt_controller_cancel_experiment_action
    QtPrototypeController._build_experiment_summary_action = _qt_controller_build_experiment_summary_action
    QtPrototypeController._refresh_disturbance_train_options = _qt_controller_refresh_disturbance_train_options
    QtPrototypeController._apply_train_disturbance_action = _qt_controller_apply_train_disturbance_action
    QtPrototypeController._clear_train_disturbance_action = _qt_controller_clear_train_disturbance_action

