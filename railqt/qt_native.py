from __future__ import annotations
from . import qt_i18n as _prev
def _merge_module(namespace):
    globals().update({k: v for k, v in namespace.items() if k not in {'__name__', '__package__', '__loader__', '__spec__', '__file__', '__cached__'}})

_merge_module(_prev.__dict__)

from .legacy_panorama import _HeadlessRoot, HeadlessPanoramaBackend

if PYSIDE6_AVAILABLE:
    def _qt_slim_combo_popup_visible(combo) -> bool:
        try:
            view = combo.view() if combo is not None and hasattr(combo, 'view') else None
            return bool(view is not None and view.isVisible())
        except Exception:
            return False

    def _qt_slim_sync_toolbar_combo(window, combo, raw_values, current_raw, disp_func, ignore_attr: str, map_prefix: str):
        if combo is None:
            return
        try:
            raw_values = [str(v) for v in (raw_values or []) if str(v).strip()]
        except Exception:
            raw_values = []
        if _qt_slim_combo_popup_visible(combo):
            return
        lang = getattr(window, 'qt_lang_code', 'en')
        target_items = [(str(disp_func(raw, lang)), str(raw)) for raw in raw_values]
        existing_items = []
        try:
            for i in range(combo.count()):
                data = combo.itemData(i)
                existing_items.append((str(combo.itemText(i) or ''), str(data if data not in (None, '') else combo.itemText(i) or '')))
        except Exception:
            existing_items = []
        current_raw = str(current_raw or '')
        target_index = -1
        if raw_values:
            if current_raw not in raw_values:
                current_raw = raw_values[0]
            for i, raw in enumerate(raw_values):
                if raw == current_raw:
                    target_index = i
                    break
        try:
            setattr(window, f'{map_prefix}_disp_to_raw', {disp: raw for disp, raw in target_items})
            setattr(window, f'{map_prefix}_raw_to_disp', {raw: disp for disp, raw in target_items})
        except Exception:
            pass
        needs_rebuild = existing_items != target_items
        old_block = combo.blockSignals(True)
        old_ignore = bool(getattr(window, ignore_attr, False))
        setattr(window, ignore_attr, True)
        try:
            if needs_rebuild:
                combo.clear()
                for disp, raw in target_items:
                    combo.addItem(disp, raw)
            try:
                combo.setEnabled(bool(target_items))
            except Exception:
                pass
            if target_index >= 0 and combo.currentIndex() != target_index:
                combo.setCurrentIndex(target_index)
        finally:
            setattr(window, ignore_attr, old_ignore)
            combo.blockSignals(old_block)

    def _qt_slim_apply_runtime_combo(self):
        combo = getattr(self, 'runtime_combo', None)
        raw_values = ['Engine native', 'Timetable replay', 'Prototype']
        current_raw = ''
        try:
            controller = getattr(self, 'controller', None)
            runtime = getattr(controller, 'runtime', None)
            if runtime is not None and hasattr(runtime, 'runtime_label'):
                current_raw = _qt_step7_runtime_mode_raw(runtime.runtime_label())
        except Exception:
            current_raw = ''
        if not current_raw and combo is not None:
            try:
                data = combo.currentData()
                current_raw = _qt_step7_runtime_mode_raw(data if data not in (None, '') else combo.currentText())
            except Exception:
                current_raw = ''
        _qt_slim_sync_toolbar_combo(self, combo, raw_values, current_raw, _qt_step7_runtime_mode_disp, '_qt_ignore_runtime_index_change', '_qt_runtime')

    def _qt_slim_apply_line_combo(self):
        combo = getattr(self, 'line_combo', None)
        raw_values = list(LINE_PRESET_PRESETS.keys())
        current_raw = ''
        try:
            controller = getattr(self, 'controller', None)
            runtime = getattr(controller, 'runtime', None)
            if runtime is not None and hasattr(runtime, 'current_line_preset'):
                current_raw = str(runtime.current_line_preset() or '')
        except Exception:
            current_raw = ''
        if not current_raw and combo is not None:
            try:
                data = combo.currentData()
                current_raw = str(data if data not in (None, '') else combo.currentText() or '')
                current_raw = getattr(self, '_qt_line_disp_to_raw', {}).get(current_raw, current_raw)
            except Exception:
                current_raw = ''
        _qt_slim_sync_toolbar_combo(self, combo, raw_values, current_raw, _qt_step7_line_disp, '_qt_ignore_line_index_change', '_qt_line')

    def _qt_slim_on_runtime_index_changed(self, index: int):
        try:
            if bool(getattr(self, '_qt_ignore_runtime_index_change', False)):
                return
            index = int(index)
        except Exception:
            return
        if index < 0:
            return
        raw = ''
        try:
            raw = str(self.runtime_combo.itemData(index) or '')
        except Exception:
            raw = ''
        if not raw:
            try:
                raw = _qt_step7_runtime_mode_raw(str(self.runtime_combo.itemText(index) or ''))
            except Exception:
                raw = ''
        if not raw:
            return
        current_raw = ''
        try:
            current_raw = _qt_step7_runtime_mode_raw(self.controller.runtime.runtime_label())
        except Exception:
            current_raw = ''
        if raw and raw != current_raw:
            self.controller.on_runtime_mode_changed(raw)

    def _qt_slim_on_line_index_changed(self, index: int):
        try:
            if bool(getattr(self, '_qt_ignore_line_index_change', False)):
                return
            index = int(index)
        except Exception:
            return
        if index < 0:
            return
        raw = ''
        try:
            raw = str(self.line_combo.itemData(index) or '')
        except Exception:
            raw = ''
        if not raw:
            try:
                txt = str(self.line_combo.itemText(index) or '')
            except Exception:
                txt = ''
            raw = getattr(self, '_qt_line_disp_to_raw', {}).get(txt, txt)
        if not raw:
            return
        current_raw = ''
        try:
            current_raw = str(self.controller.runtime.current_line_preset() or '')
        except Exception:
            current_raw = ''
        if raw and raw != current_raw:
            self.controller.on_line_preset_changed(raw)

if PYSIDE6_AVAILABLE:
    _qt_step12_old_controller_init = QtPrototypeController.__init__
    _qt_step12_old_tick = QtPrototypeController.tick
    _qt_step12_old_on_line_changed = QtPrototypeController.on_line_preset_changed

    def _qt_step12_render_full(self):
        scene = _qt_step12_safe_scene(self)
        try:
            self.renderer.render_scene(scene, self.camera, is_follow_view=self.follow_mode)
        except Exception as exc:
            try:
                self._qt_last_render_error = str(exc)
                self.window.set_status(f'渲染失败，已退回相机重绘：{exc}')
            except Exception:
                pass
            try:
                self.renderer.render_world(self.camera)
            except Exception:
                try:
                    self.window.world_view.update()
                except Exception:
                    pass

    def _qt_step12_render_camera_only(self):
        try:
            self.renderer.render_world(self.camera)
        except Exception:
            try:
                self.window.world_view.update()
            except Exception:
                pass

    def _qt_step12_tick(self):
        if bool(getattr(self, '_qt_line_switch_in_progress', False)):
            return
        return _qt_step12_old_tick(self)

    def _qt_step12_pan_camera(self, dx: float, dy: float):
        self.follow_mode = False
        self.camera.off_x += float(dx)
        self.camera.off_y += float(dy)
        _qt_step12_render_camera_only(self)

    def _qt_step12_zoom_at(self, sx: float, sy: float, delta_y: float):
        old = float(self.camera.view_scale)
        factor = 1.08 if float(delta_y) > 0.0 else 1.0 / 1.08
        new = float(clamp(old * factor, 0.2, 5.0))
        if abs(new - old) < 1e-9:
            return
        wx = (float(sx) - self.camera.off_x) / old
        wy = (float(sy) - self.camera.off_y) / old
        self.camera.view_scale = new
        self.camera.off_x = float(sx) - wx * new
        self.camera.off_y = float(sy) - wy * new
        self.follow_mode = False
        _qt_step12_render_camera_only(self)

    def _qt_step12_refit_world(self):
        self.follow_mode = False
        self.follow_train_id = None
        self.fit_camera_to_world()
        _qt_step12_render_camera_only(self)
        try:
            self.window.set_status('已重新适配画布范围')
        except Exception:
            pass

    def _qt_step12_set_global_view(self):
        self.follow_mode = False
        self.follow_train_id = None
        self.fit_camera_to_world()
        _qt_step12_render_camera_only(self)
        try:
            self.window.set_status('已切换为全局视角')
        except Exception:
            pass

    def _qt_step12_on_view_resized(self):
        if self.follow_mode and self.follow_train_id is not None:
            self._apply_follow_camera()
            self.render()
            return
        self.fit_camera_to_world()
        _qt_step12_render_camera_only(self)

    def _qt_step12_on_line_changed(self, preset_name: str):
        timer = getattr(self, 'timer', None)
        was_active = bool(timer.isActive()) if timer is not None else False
        if timer is not None and was_active:
            try:
                timer.stop()
            except Exception:
                pass
        self._qt_line_switch_in_progress = True
        try:
            result = _qt_step12_old_on_line_changed(self, preset_name)
            try:
                self._qt_scene_cache = _qt_step12_safe_scene(self)
            except Exception:
                pass
            try:
                _qt_step12_render_full(self)
            except Exception:
                pass
            return result
        finally:
            self._qt_line_switch_in_progress = False
            if timer is not None and was_active:
                try:
                    timer.start(33)
                except Exception:
                    pass
    QtPrototypeController.tick = _qt_step12_tick
    QtPrototypeController.render = _qt_step12_render_full
    QtPrototypeController.pan_camera = _qt_step12_pan_camera
    QtPrototypeController.zoom_at = _qt_step12_zoom_at
    QtPrototypeController.refit_world = _qt_step12_refit_world
    QtPrototypeController.set_global_view = _qt_step12_set_global_view
    QtPrototypeController.on_view_resized = _qt_step12_on_view_resized
    QtPrototypeController.on_line_preset_changed = _qt_step12_on_line_changed


def _qt_final_lang(window) -> str:
    return 'zh' if str(getattr(window, 'qt_lang_code', 'en')) == 'zh' else 'en'

def _qt_final_train_state_text(value: str, lang: str = 'en') -> str:
    raw = str(value or '').strip()
    zh_map = {
        'RUN': '运行', 'DWELL': '停站', 'HOLD': '待避', 'HOLDING': '待避', 'DONE': '完成',
        'READY': '就绪', 'BRAKE': '制动', 'COAST': '惰行', 'ACCEL': '牵引', 'STOP': '停车',
        'MAIN': '正线', 'LOOP': '侧线',
    }
    if lang == 'zh':
        return zh_map.get(raw, raw)
    en_map = {v: k for k, v in zh_map.items()}
    return en_map.get(raw, raw)

def _qt_final_schedule_status_text(value: str, lang: str = 'en') -> str:
    raw = str(value or '').strip()
    zh_map = {
        'Planned': '计划', 'Running': '运行中', 'Dwelling': '停站中', 'Passed': '已通过', 'Arrived': '已到达',
    }
    if lang == 'zh':
        return zh_map.get(raw, raw)
    en_map = {v: k for k, v in zh_map.items()}
    return en_map.get(raw, raw)

if PYSIDE6_AVAILABLE:

    _qt_step14_old_refresh_event_table = QtPrototypeController._refresh_event_table
    _qt_step14_old_refresh_log_table = QtPrototypeController._refresh_log_table

    def _qt_step14_rows_signature(rows):
        sig = []
        for row in list(rows or []):
            if isinstance(row, dict):
                parts = []
                for k in sorted(row.keys()):
                    v = row.get(k)
                    if isinstance(v, float):
                        v = round(v, 3)
                    parts.append((str(k), v))
                sig.append(tuple(parts))
            elif isinstance(row, (list, tuple)):
                vals = []
                for v in row:
                    if isinstance(v, float):
                        v = round(v, 3)
                    vals.append(v)
                sig.append(tuple(vals))
            else:
                sig.append(row)
        return tuple(sig)

    def _qt_step14_controller_init(self, window: "QtSkeletonWindow", initial_qt_timetable: Optional[str] = None):
        self.window = window
        self.runtime: QtRuntimeSessionBase
        self.renderer = QtPainterRenderer(window.world_view, font_name="Microsoft YaHei")
        window.world_view.renderer = self.renderer
        window.world_view.controller = self
        self.camera = CameraState(view_scale=1.0, off_x=0.0, off_y=0.0)
        self.follow_mode = False
        self.follow_train_id = None
        self.selected_train_id = None
        self._last_perf = time.perf_counter()
        self._suspend_table_signal = False
        self._suspend_timeline_signal = False
        self._adv_prediction_cache = {}
        self._table_cache = {
            'train': None,
            'train_select': None,
            'schedule': None,
            'events': None,
            'log': None,
            'event_summary': None,
        }
        self._next_event_refresh_at = 0.0
        self._next_log_refresh_at = 0.0
        self.timer = QTimer(window)
        self.timer.timeout.connect(self.tick)
        self._switch_runtime(self.window.runtime_combo.currentText() or "Engine native", announce=False)
        if initial_qt_timetable:
            self.load_timetable(str(initial_qt_timetable), announce=False)

        def _qt_safe_connect(signal, slot):
            try:
                signal.connect(slot)
            except Exception:
                pass

        _qt_safe_connect(self.window.btn_adv_browse_export_dir.clicked, lambda: self._pick_directory(self.window.ed_adv_export_dir, self.window.tr_qt('dlg_pick_export_dir') if hasattr(self.window, 'tr_qt') else '选择高级导出目录'))
        _qt_safe_connect(self.window.btn_adv_browse_experiment_root.clicked, lambda: self._pick_directory(self.window.ed_adv_experiment_root, self.window.tr_qt('dlg_pick_experiment_dir') if hasattr(self.window, 'tr_qt') else '选择实验批次根目录'))
        _qt_safe_connect(self.window.btn_adv_browse_experiment_summary.clicked, lambda: self._pick_directory(self.window.ed_adv_experiment_summary_dir, self.window.tr_qt('dlg_pick_experiment_dir') if hasattr(self.window, 'tr_qt') else '选择实验汇总源目录'))
        _qt_safe_connect(self.window.chk_adv_mc.toggled, self._toggle_mc_spin)
        _qt_safe_connect(self.window.btn_adv_export_kpi.clicked, lambda: self._run_export_action('kpi'))
        _qt_safe_connect(self.window.btn_adv_export_graph.clicked, lambda: self._run_export_action('run_graph'))
        _qt_safe_connect(self.window.btn_adv_export_speed.clicked, lambda: self._run_export_action('speed'))
        _qt_safe_connect(self.window.btn_adv_export_forecast.clicked, lambda: self._run_export_action('forecast'))
        _qt_safe_connect(self.window.btn_adv_refresh_prediction.clicked, self._refresh_prediction_action)
        if hasattr(self.window, 'btn_adv_dist_refresh'):
            _qt_safe_connect(self.window.btn_adv_dist_refresh.clicked, self._refresh_disturbance_train_options)
        if hasattr(self.window, 'btn_adv_dist_apply'):
            _qt_safe_connect(self.window.btn_adv_dist_apply.clicked, self._apply_train_disturbance_action)
        if hasattr(self.window, 'btn_adv_dist_clear'):
            _qt_safe_connect(self.window.btn_adv_dist_clear.clicked, self._clear_train_disturbance_action)
        _qt_safe_connect(self.window.btn_adv_start_experiment.clicked, self._start_experiment_action)
        _qt_safe_connect(self.window.btn_adv_cancel_experiment.clicked, self._cancel_experiment_action)
        _qt_safe_connect(self.window.btn_adv_build_experiment_summary.clicked, self._build_experiment_summary_action)

        try:
            self._refresh_advanced_caps()
        except Exception:
            pass
        try:
            self._refresh_disturbance_train_options()
        except Exception:
            pass
        try:
            self._refresh_prediction_panel()
        except Exception:
            pass
        try:
            self._refresh_experiment_panel()
        except Exception:
            pass
        try:
            self._recent_message('Qt 高级导出/预测/实验按钮连接已恢复。')
        except Exception:
            pass
        self.refresh_ui_from_runtime(force_table=True)
        self.render()
        self.timer.start(33)

    def _qt_step14_refresh_train_table(self, select_canvas_id: Optional[int] = None):
        rows = self.runtime.iter_train_rows()
        sig = (select_canvas_id, _qt_step14_rows_signature(rows), _qt_final_lang(self.window))
        if sig == self._table_cache.get('train'):
            return
        table = self.window.train_table
        lang = _qt_final_lang(self.window)
        selected_id = int(select_canvas_id) if select_canvas_id is not None else None
        self._suspend_table_signal = True
        try:
            table.setRowCount(len(rows))
            for r, row in enumerate(rows):
                row_id = int(row.get('item_id', 0) or 0)
                is_selected = selected_id is not None and row_id == selected_id
                values = [
                    str(row.get('name', '')),
                    f"K{float(row.get('km', 0.0) or 0.0):.2f}",
                    f"{float(row.get('speed_kmh', 0.0) or 0.0):.1f}",
                    _qt_final_train_state_text(str(row.get('state', '') or ''), lang),
                    _qt_final_train_state_text(str(row.get('slot', '') or ''), lang),
                ]
                for c, value in enumerate(values):
                    item = table.item(r, c)
                    if item is None:
                        item = QTableWidgetItem()
                        table.setItem(r, c, item)
                    item.setText(value)
                    if c == 0:
                        item.setData(Qt.ItemDataRole.UserRole, row_id)
                    item.setBackground(QColor('#dbeafe') if is_selected else QColor('#ffffff'))
                    item.setForeground(QColor('#0f172a'))
            table.clearSelection()
            try:
                table.setCurrentCell(-1, -1)
            except Exception:
                pass
            try:
                table.setCurrentItem(None)
            except Exception:
                pass
            try:
                table.clearFocus()
            except Exception:
                pass
            table.resizeRowsToContents()
        finally:
            self._suspend_table_signal = False
        self._table_cache['train'] = sig

    def _qt_step14_refresh_schedule_table(self):
        rows = self.runtime.selected_train_schedule_rows(self.selected_train_id)
        lang = _qt_final_lang(self.window)
        sig = (self.selected_train_id, _qt_step14_rows_signature(rows), lang)
        if sig == self._table_cache.get('schedule'):
            return
        table = self.window.schedule_table
        table.setRowCount(len(rows))
        status_colors = {
            "Planned": ("#e2e8f0", "#475569"),
            "Running": ("#dbeafe", "#1d4ed8"),
            "Dwelling": ("#fef3c7", "#b45309"),
            "Passed": ("#dcfce7", "#166534"),
            "Arrived": ("#ede9fe", "#6d28d9"),
        }
        for r, row in enumerate(rows):
            raw_status = str(row.get("status", "") or '')
            values = [
                str(row.get("station", "")),
                str(row.get("arr", "—")),
                str(row.get("dep", "—")),
                _qt_final_schedule_status_text(raw_status, lang),
            ]
            for c, value in enumerate(values):
                item = table.item(r, c)
                if item is None:
                    item = QTableWidgetItem()
                    table.setItem(r, c, item)
                item.setText(value)
                item.setBackground(QColor("#ffffff"))
                item.setForeground(QColor("#0f172a"))
                if c == 3:
                    bg, fg = status_colors.get(raw_status, ("#ffffff", "#0f172a"))
                    item.setBackground(QColor(bg))
                    item.setForeground(QColor(fg))
        table.resizeRowsToContents()
        self._table_cache['schedule'] = sig

    def _qt_step14_refresh_event_table(self):
        now = time.perf_counter()
        if now < float(getattr(self, '_next_event_refresh_at', 0.0) or 0.0):
            return
        rows = _qt_runtime_event_rows(self.runtime, limit=80)
        sig = _qt_step14_rows_signature(rows)
        evt_summary = len(rows)
        if sig == self._table_cache.get('events') and evt_summary == self._table_cache.get('event_summary'):
            self._next_event_refresh_at = now + 0.45
            return
        _qt_step14_old_refresh_event_table(self)
        self._table_cache['events'] = sig
        self._table_cache['event_summary'] = evt_summary
        self._next_event_refresh_at = now + 0.45

    def _qt_step14_refresh_log_table(self):
        now = time.perf_counter()
        if now < float(getattr(self, '_next_log_refresh_at', 0.0) or 0.0):
            return
        rows = _qt_runtime_log_rows(self.runtime, limit=18)
        sig = _qt_step14_rows_signature(rows)
        if sig == self._table_cache.get('log'):
            self._next_log_refresh_at = now + 0.60
            return
        _qt_step14_old_refresh_log_table(self)
        self._table_cache['log'] = sig
        self._next_log_refresh_at = now + 0.60

    def _qt_step14_refresh_ui_from_runtime(self, force_table: bool = False):
        metrics = self.runtime.build_metrics(self.selected_train_id)
        lang = _qt_final_lang(self.window)
        tr = getattr(self.window, 'qt_tr', lambda key, **kwargs: key)
        self.window.lbl_mode_value.setText(_qt_step8_mode_text(bool(self.follow_mode), lang))
        self.window.lbl_running_value.setText(_qt_step8_running_text(bool(metrics.running), lang))
        self.window.lbl_speed_value.setText(f"x{metrics.speed_factor:.1f}")
        self.window.lbl_time_value.setText(self.runtime.format_sim_time(metrics.sim_t))
        self.window.lbl_train_count_value.setText(str(metrics.train_count))
        line_raw = str(metrics.line_preset_name or '')
        self.window.lbl_line_value.setText(_qt_step8_line_summary_text(line_raw, lang))
        self.window.lbl_line_value.setToolTip(_qt_step7_line_disp(line_raw, lang))
        runtime_raw = _qt_step7_runtime_mode_raw(self.runtime.runtime_label())
        self.window.lbl_runtime_value.setText(_qt_step7_runtime_mode_disp(runtime_raw, lang))
        self.window.lbl_dataset_value.setText(os.path.basename(self.runtime.loaded_timetable_path()) if self.runtime.loaded_timetable_path() else '—')
        selected_name = metrics.selected_train_name or '—'
        self.window.lbl_selected_value.setText(selected_name)
        self.window.lbl_runtime_detail.setText(_qt_step8_runtime_detail_text(self.runtime, lang) or '—')
        ref = None
        try:
            ref = self.runtime.get_train_ref(self.selected_train_id) if self.selected_train_id is not None else None
        except Exception:
            ref = None
        if metrics.selected_train_name:
            target_clock = ref.get('target_clock_s') if isinstance(ref, dict) else None
            target = self.runtime.format_sim_time(float(target_clock)) if target_clock is not None else '—'
            self.window.lbl_train_detail.setText(tr(
                'detail_train',
                name=metrics.selected_train_name,
                km=float(metrics.selected_train_km or 0.0),
                speed=float(metrics.selected_train_speed_kmh or 0.0),
                state=_qt_final_train_state_text(str(metrics.selected_train_state or ''), lang),
                slot=_qt_final_train_state_text(str((ref or {}).get('slot', 'MAIN') if isinstance(ref, dict) else 'MAIN'), lang),
                next_station=str((ref or {}).get('next_station', '—') if isinstance(ref, dict) else '—'),
                target=target,
            ))
        else:
            self.window.lbl_train_detail.setText(tr('no_train_selected'))
        self.window.btn_start.setEnabled(not bool(metrics.running))
        self.window.btn_pause.setEnabled(bool(metrics.running))
        self.window.btn_follow.setEnabled(self.selected_train_id is not None)
        self.window.btn_jump_selected.setEnabled(bool(self.runtime.can_seek() and self.selected_train_id is not None))
        if hasattr(self.window, 'btn_clear_selection'):
            self.window.btn_clear_selection.setEnabled(self.selected_train_id is not None)
        if hasattr(self.window, '_qt_apply_runtime_combo'):
            self.window._qt_apply_runtime_combo()
        if hasattr(self.window, '_qt_apply_line_combo'):
            self.window._qt_apply_line_combo()
        self._refresh_timeline_controls(metrics)
        self._refresh_train_table(select_canvas_id=self.selected_train_id)
        self._refresh_schedule_table()
        if hasattr(self.window, 'lbl_event_summary'):
            cached_evt_n = self._table_cache.get('event_summary')
            if cached_evt_n is None or force_table:
                cached_evt_n = len(_qt_runtime_event_rows(self.runtime, limit=18))
                self._table_cache['event_summary'] = cached_evt_n
            self.window.lbl_event_summary.setText(tr('nearby_events', n=int(cached_evt_n or 0)))
        if force_table:
            self._next_event_refresh_at = 0.0
            self._next_log_refresh_at = 0.0
            self._table_cache['events'] = None
            self._table_cache['log'] = None
        self._refresh_event_table()
        self._refresh_log_table()

    QtPrototypeController.__init__ = _qt_step14_controller_init
    QtPrototypeController.refresh_ui_from_runtime = _qt_step14_refresh_ui_from_runtime
    QtPrototypeController._refresh_train_table = _qt_step14_refresh_train_table
    QtPrototypeController._refresh_schedule_table = _qt_step14_refresh_schedule_table
    QtPrototypeController._refresh_event_table = _qt_step14_refresh_event_table
    QtPrototypeController._refresh_log_table = _qt_step14_refresh_log_table



# =============================
# Qt 去 Tk 化继续收口版（v0.2.5.4.9）
# - 为 headless root 补齐 after/update 事件队列
# - 为 HeadlessPanoramaBackend 补齐无 Tk 对话框的实验批次链路
# - 让 QtEngineRuntimeSession 直接驱动 headless backend，不再依赖 Tk messagebox/filedialog
# =============================

def _headless_root_init(self):
    self._pending_callbacks = []
    self._destroyed = False

def _headless_root_after(self, delay_ms, callback=None, *args):
    if getattr(self, '_destroyed', False):
        return None
    if callback is None:
        return None
    queue_ref = getattr(self, '_pending_callbacks', None)
    if queue_ref is None:
        self._pending_callbacks = []
        queue_ref = self._pending_callbacks
    queue_ref.append((callback, tuple(args or ())))
    return len(queue_ref)

def _headless_root_after_idle(self, callback=None, *args):
    return _headless_root_after(self, 0, callback, *args)

def _headless_root_flush(self, max_callbacks: int = 256):
    if getattr(self, '_destroyed', False):
        return 0
    queue_ref = getattr(self, '_pending_callbacks', None)
    if not queue_ref:
        return 0
    ran = 0
    while queue_ref and ran < max(1, int(max_callbacks or 0)):
        callback, args = queue_ref.pop(0)
        try:
            callback(*(tuple(args or ())))
        except Exception:
            pass
        ran += 1
    return ran

def _headless_root_update_idletasks(self):
    return _headless_root_flush(self, max_callbacks=128)

def _headless_root_update(self):
    return _headless_root_flush(self, max_callbacks=256)

def _headless_root_destroy(self):
    self._destroyed = True
    self._pending_callbacks = []
    return None

_HeadlessRoot.__init__ = _headless_root_init
_HeadlessRoot.after = _headless_root_after
_HeadlessRoot.after_idle = _headless_root_after_idle
_HeadlessRoot.update_idletasks = _headless_root_update_idletasks
_HeadlessRoot.update = _headless_root_update
_HeadlessRoot.destroy = _headless_root_destroy

def _headless_backend_notice(self, level: str, message: str, *, payload: Optional[dict] = None):
    notice = {
        'ts': utc_now_iso(),
        'level': str(level or 'info'),
        'message': str(message or ''),
        'payload': dict(payload or {}),
    }
    try:
        self._headless_notice_log = list(getattr(self, '_headless_notice_log', []) or [])
        self._headless_notice_log.append(notice)
        if len(self._headless_notice_log) > 200:
            self._headless_notice_log = self._headless_notice_log[-200:]
    except Exception:
        self._headless_notice_log = [notice]
    self._headless_last_notice = notice
    return notice

def _headless_backend_pop_notice(self):
    notice = getattr(self, '_headless_last_notice', None)
    self._headless_last_notice = None
    return dict(notice) if isinstance(notice, dict) else None

def _headless_backend_flush_events(self, max_callbacks: int = 256):
    root = getattr(self, 'root', None)
    if root is None:
        return 0
    flusher = getattr(root, 'update', None)
    if callable(flusher):
        try:
            return int(flusher() or 0)
        except Exception:
            return 0
    return 0

def _headless_backend_start_experiment_batch(self, out_root: str, suite_cn: str) -> Tuple[bool, str]:
    if not getattr(self, 'timetable_loaded', False):
        return False, '请先加载时刻表后再启动实验批次。'
    if isinstance(getattr(self, '_batch_experiment_state', None), dict):
        return False, '已有实验批次正在运行。'
    if self._is_export_job_running():
        return False, '当前有导出任务正在运行，请稍后再试。'
    suite_cn = self._normalize_loaded_preset_cn(
        'experiment_suite',
        suite_cn or (self.experiment_suite_var.get() if hasattr(self, 'experiment_suite_var') else getattr(self, '_current_experiment_suite_cn', '1. 策略对比实验')),
        default_cn=getattr(self, '_current_experiment_suite_cn', '1. 策略对比实验'),
    )
    cases = self._build_experiment_suite_cases(suite_cn)
    if not cases:
        return False, '当前实验套件没有可运行的 case。'
    out_root = str(out_root or '').strip()
    if not out_root:
        return False, '请选择实验输出目录。'
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    suite_slug = self._slugify_text(suite_cn)
    root_dir = os.path.join(self._normalize_run_parent_dir(out_root), f'experiment_{stamp}_{suite_slug}')
    os.makedirs(root_dir, exist_ok=True)
    self._current_experiment_suite_cn = str(suite_cn)
    try:
        base_seed = int(self.seed_var.get()) if hasattr(self, 'seed_var') else int(getattr(self.cfg, 'random_seed', 0) or 0)
    except Exception:
        base_seed = int(getattr(self.cfg, 'random_seed', 0) or 0)
    suite_payload = self._experiment_suite_to_payload(suite_cn)
    safe_write_json(os.path.join(root_dir, 'experiment_suite_definition.json'), {'suite': suite_payload, 'cases': cases})
    self._batch_experiment_state = {
        'suite_key': str(suite_cn),
        'root_dir': root_dir,
        'cases': cases,
        'results': [],
        'current_idx': -1,
        'status': 'running',
        'cancel_requested': False,
        'started_at': utc_now_iso(),
        'base_seed': base_seed,
        'original_scenario': self._current_scenario_definition(),
    }
    self._batch_progress_win, self._batch_progress_lbl, self._batch_progress_pb = self._create_batch_progress_window(self.tr('title_experiment_progress'))
    self._update_batch_progress(0, self.tr('progress_experiment_prepare'))
    self._update_experiment_suite_summary()
    self._refresh_buttons()
    try:
        self.root.after(20, self._begin_next_experiment_case)
    except Exception:
        try:
            self._begin_next_experiment_case()
        except Exception:
            pass
    self._headless_last_batch_result = {
        'status': 'running',
        'root_dir': root_dir,
        'paths': [os.path.join(root_dir, 'experiment_suite_definition.json')],
        'error': '',
    }
    self._headless_notice('info', f'实验批次已启动：{os.path.basename(root_dir)}', payload={'root_dir': root_dir})
    return True, f'实验批次已启动：{os.path.basename(root_dir)}'

def _headless_backend_finalize_experiment_batch(self, cancelled: bool = False, err: Optional[str] = None):
    state = getattr(self, '_batch_experiment_state', None)
    if not isinstance(state, dict):
        return None
    root_dir = str(state.get('root_dir', '') or '')
    state['status'] = 'failed' if err else ('cancelled' if cancelled else 'done')
    self._update_batch_progress(100, self.tr('progress_experiment_finalize'))
    paths: List[str] = []
    try:
        batch_manifest = {
            'suite_key': str(state.get('suite_key', '')),
            'started_at': state.get('started_at'),
            'finished_at': utc_now_iso(),
            'status': str(state.get('status', 'done')),
            'base_seed': state.get('base_seed'),
            'cases': list(state.get('cases', []) or []),
            'results': list(state.get('results', []) or []),
        }
        manifest_path = os.path.join(root_dir, 'experiment_batch_manifest.json')
        safe_write_json(manifest_path, batch_manifest)
        paths.append(manifest_path)
        case_rows = list(state.get('results', []) or [])
        case_csv = os.path.join(root_dir, 'experiment_case_index.csv')
        case_json = os.path.join(root_dir, 'experiment_case_index.json')
        self._write_rows_csv_generic(case_csv, case_rows)
        safe_write_json(case_json, case_rows)
        paths.extend([case_csv, case_json])
        try:
            summary_payload = self._build_experiment_summary_payload(root_dir, output_dir=root_dir, progress_cb=lambda _p, _m: None, is_cancelled=lambda: False)
            paths.extend(list((summary_payload or {}).get('paths', []) or []))
        except Exception:
            pass
    except Exception as e:
        err = str(err or e)
    try:
        original = state.get('original_scenario')
        if isinstance(original, dict):
            self._apply_scenario_definition_payload(original)
            self.on_reset()
    except Exception:
        pass
    self._finish_batch_progress_window()
    self._batch_experiment_state = None
    self._update_experiment_suite_summary()
    self._refresh_buttons()

    uniq_paths = []
    seen = set()
    for p in paths:
        if p and p not in seen:
            seen.add(p)
            uniq_paths.append(str(p))

    result = {
        'status': 'failed' if err else ('cancelled' if cancelled else 'done'),
        'root_dir': root_dir,
        'paths': uniq_paths,
        'error': str(err or ''),
    }
    self._headless_last_batch_result = result
    if err:
        self._headless_notice('error', self.tr('msg_experiment_batch_failed', err=str(err)), payload=result)
    elif cancelled:
        self._headless_notice('info', self.tr('msg_experiment_batch_cancelled', root=root_dir), payload=result)
    else:
        self._headless_notice('info', self.tr('msg_experiment_batch_done', root=root_dir, files='\n'.join(uniq_paths)), payload=result)
    return result

def _headless_backend_export_active_experiment_case(self):
    state = getattr(self, '_batch_experiment_state', None)
    if not isinstance(state, dict):
        return
    case = dict(state.get('active_case') or {})
    cases = list(state.get('cases', []) or [])
    idx = int(state.get('current_idx', 0) or 0)
    total = max(1, len(cases))
    self._set_running(False)
    try:
        self.btn_pause.config(text=self.tr('btn_pause'))
    except Exception:
        pass
    self._update_batch_progress(int(100 * (idx + 0.5) / total), self.tr('progress_experiment_export', idx=idx + 1, total=total, case=str(case.get('case_name', ''))))
    case_slug = self._slugify_text(case.get('case_name') or f'case_{idx+1:02d}')
    out_dir = os.path.join(str(state.get('root_dir', '') or ''), f'run_{idx+1:02d}_{case_slug}_{self.run_id}')
    os.makedirs(out_dir, exist_ok=True)
    result_row = dict(case)
    result_row['run_id'] = str(self.run_id or '')
    result_row['run_dir'] = os.path.basename(out_dir)
    result_row['out_dir'] = out_dir
    try:
        csv_path, json_path = self._export_kpi_reports(out_dir)
        result_row.update({
            'status': 'done',
            'csv_path': csv_path,
            'json_path': json_path,
            'manifest_path': str(getattr(self, '_last_manifest_path', '') or ''),
            'readable_report': str(getattr(self, '_last_readable_report_path', '') or ''),
        })
        safe_write_json(os.path.join(out_dir, 'snapshots', 'experiment_case.json'), {
            'suite_key': str(state.get('suite_key', '')),
            'case': result_row,
            'scenario_definition': self._current_scenario_definition(),
        })
    except Exception as e:
        result_row.update({'status': 'failed', 'error': str(e)})
        try:
            self._write_export_error_log(out_dir, 'experiment_case_export', err=e, tb_text=traceback.format_exc())
        except Exception:
            pass
    state.setdefault('results', []).append(result_row)
    self.on_reset()
    try:
        self.root.after(10, self._begin_next_experiment_case)
    except Exception:
        try:
            self._begin_next_experiment_case()
        except Exception:
            pass

HeadlessPanoramaBackend._headless_notice = _headless_backend_notice
HeadlessPanoramaBackend.pop_headless_notice = _headless_backend_pop_notice
HeadlessPanoramaBackend.flush_headless_events = _headless_backend_flush_events
HeadlessPanoramaBackend.start_experiment_batch_headless = _headless_backend_start_experiment_batch
HeadlessPanoramaBackend._finalize_experiment_batch = _headless_backend_finalize_experiment_batch
HeadlessPanoramaBackend._export_active_experiment_case = _headless_backend_export_active_experiment_case

if PYSIDE6_AVAILABLE:
    def _qt_engine_runtime_tick_native_final(self, dt_real: float):
        ui = getattr(self, 'ui', None)
        eng = getattr(ui, 'engine', None) if ui is not None else None
        if eng is not None:
            try:
                eng.step_frame(float(dt_real or 0.0))
            except Exception:
                pass
        if ui is not None:
            try:
                if isinstance(getattr(ui, '_batch_experiment_state', None), dict):
                    ui._batch_experiment_tick()
            except Exception:
                pass
            try:
                ui.flush_headless_events()
            except Exception:
                pass

    def _qt_engine_runtime_start_experiment_batch_native_final(self, out_root: str, suite_name: str) -> Tuple[bool, str]:
        ui = getattr(self, 'ui', None)
        if ui is None:
            return False, 'Qt native backend is not ready.'
        mapping = dict(getattr(ui, '_experiment_suite_cn_to_disp', {}) or {})
        disp_to_cn = {str(v): str(k) for k, v in mapping.items()}
        suite_cn = disp_to_cn.get(str(suite_name), str(suite_name))
        try:
            if hasattr(ui, 'experiment_suite_var'):
                ui.experiment_suite_var.set(str(mapping.get(suite_cn, suite_cn)))
        except Exception:
            pass
        try:
            ui._current_experiment_suite_cn = str(suite_cn)
        except Exception:
            pass
        try:
            if hasattr(ui, '_update_experiment_suite_summary'):
                ui._update_experiment_suite_summary()
        except Exception:
            pass
        starter = getattr(ui, 'start_experiment_batch_headless', None)
        if callable(starter):
            ok, msg = starter(out_root, suite_cn)
            if ok:
                self._advanced_last_output_dir = str(getattr(ui, '_headless_last_batch_result', {}) .get('root_dir', out_root) or out_root)
            return bool(ok), str(msg)
        return False, 'Headless experiment starter is unavailable.'

    def _qt_engine_runtime_experiment_status_final(self) -> str:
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
        last_result = getattr(ui, '_headless_last_batch_result', None)
        if isinstance(last_result, dict) and str(last_result.get('root_dir', '') or ''):
            return f"status={last_result.get('status', 'idle')}\n{last_result.get('root_dir', '')}"
        suite_cn = getattr(ui, '_current_experiment_suite_cn', '') or (list(EXPERIMENT_SUITE_PRESETS.keys())[0] if EXPERIMENT_SUITE_PRESETS else '')
        suite_disp = str(mapping.get(str(suite_cn), suite_cn))
        try:
            cases = len(ui._build_experiment_suite_cases(str(suite_cn)) or [])
        except Exception:
            cases = 0
        return f'suite={suite_disp} · cases={cases} · idle'

    def _qt_controller_create_runtime_final(self, mode_name: str) -> QtRuntimeSessionBase:
        key = str(mode_name or 'Engine native').strip().lower()
        if 'engine' in key or 'native' in key or 'real' in key:
            return QtEngineRuntimeSession()
        if 'timetable' in key or 'replay' in key:
            return QtTimetableRuntimeSession()
        return QtPrototypeRuntimeSession()

    QtEngineRuntimeSession.tick = _qt_engine_runtime_tick_native_final
    QtEngineRuntimeSession.start_experiment_batch_qt = _qt_engine_runtime_start_experiment_batch_native_final
    QtEngineRuntimeSession.experiment_status_text = _qt_engine_runtime_experiment_status_final
    QtPrototypeController._create_runtime = _qt_controller_create_runtime_final

def _headless_backend_build_experiment_summary(self, selected_dir: str, output_dir: Optional[str] = None) -> Tuple[bool, str, List[str]]:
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
        payload = self._build_experiment_summary_payload(selected_dir, output_dir=output_dir, progress_cb=lambda _p, _m: None, is_cancelled=lambda: False)
    except Exception as exc:
        self._headless_notice('error', f'构建实验汇总失败：{exc}')
        return False, f'构建实验汇总失败：{exc}', []
    paths = [str(p) for p in list((payload or {}).get('paths', []) or []) if p]
    diag = (payload or {}).get('diag', {}) or {}
    diag_text = self._format_compare_diag(diag) if hasattr(self, '_format_compare_diag') else ''
    self._headless_notice('info', '实验汇总已生成。')
    return True, ('实验汇总已生成。' + (f'\n{diag_text}' if diag_text else '')), paths

HeadlessPanoramaBackend.build_experiment_summary_headless = _headless_backend_build_experiment_summary

if PYSIDE6_AVAILABLE:
    _qt_native_prev_set_line_preset = QtEngineRuntimeSession.set_line_preset

    def _qt_engine_runtime_build_experiment_summary_native_final(self, selected_dir: str, output_dir: Optional[str] = None) -> Tuple[bool, str, List[str]]:
        ui = getattr(self, 'ui', None)
        if ui is None:
            return False, 'Qt native backend is not ready.', []
        builder = getattr(ui, 'build_experiment_summary_headless', None)
        if callable(builder):
            ok, msg, paths = builder(selected_dir, output_dir=output_dir)
            try:
                if paths:
                    self._advanced_last_output_dir = str(output_dir or selected_dir)
            except Exception:
                pass
            return bool(ok), str(msg), [str(p) for p in list(paths or []) if p]
        return False, 'Headless experiment summary builder is unavailable.', []

    def _qt_engine_runtime_set_line_preset_native_final(self, preset_name: str):
        result = _qt_native_prev_set_line_preset(self, preset_name)
        ui = getattr(self, 'ui', None)
        if ui is not None:
            try:
                ui.flush_headless_events()
            except Exception:
                pass
        return result

    def _qt_controller_pump_native_backend_final(self):
        ui = getattr(getattr(self, 'runtime', None), 'ui', None)
        if ui is None:
            return
        try:
            ui.flush_headless_events()
        except Exception:
            pass

    def _qt_controller_safe_scene_native_final(self, refresh_backend: bool = True) -> SceneSnapshot:
        if refresh_backend:
            try:
                _qt_controller_pump_native_backend_final(self)
            except Exception:
                pass
        try:
            scene = self.runtime.build_scene(follow_mode=self.follow_mode, follow_train_id=self.follow_train_id)
            self._qt_scene_cache = copy.deepcopy(scene)
            self._qt_last_render_error = ''
            return scene
        except Exception as exc:
            self._qt_last_render_error = str(exc)
            try:
                self.window.set_status(f'视图重建失败，已回退到上一帧：{exc}')
            except Exception:
                pass
            cached = getattr(self, '_qt_scene_cache', None)
            if cached is not None:
                return copy.deepcopy(cached)
            return SceneSnapshot(world_items=[], train_items=[], time_text='', hud=None, hud_visible=False)

    def _qt_step12_safe_scene(self, refresh_backend: bool = True) -> SceneSnapshot:
        return _qt_controller_safe_scene_native_final(self, refresh_backend=refresh_backend)

    def _qt_controller_render_native_final(self):
        scene = _qt_controller_safe_scene_native_final(self, refresh_backend=True)
        try:
            self.renderer.render_scene(scene, self.camera, is_follow_view=self.follow_mode)
        except Exception as exc:
            try:
                self._qt_last_render_error = str(exc)
                self.window.set_status(f'渲染失败，已退回相机重绘：{exc}')
            except Exception:
                pass
            try:
                self.renderer.render_world(self.camera)
            except Exception:
                try:
                    self.window.world_view.update()
                except Exception:
                    pass

    QtEngineRuntimeSession.build_experiment_summary_qt = _qt_engine_runtime_build_experiment_summary_native_final
    QtEngineRuntimeSession.set_line_preset = _qt_engine_runtime_set_line_preset_native_final
    QtPrototypeController.render = _qt_controller_render_native_final



# =============================
# Qt 主界面模块化收口（v0.4.1）
# - 将 Qt 主界面后段收成更清晰的模块边界：i18n / layout / controls / runtime / window
# - 不再继续扩散 final_round / v40 风格的临时命名
# - 在保持现有行为稳定的前提下，继续降低迁移残留的阅读噪音
# =============================

def _qt_i18n_runtime_lang(runtime) -> str:
    ui = getattr(runtime, 'ui', None)
    if ui is not None:
        return 'zh' if str(getattr(ui, 'lang_code', 'en')) == 'zh' else 'en'
    return 'en'


def _qt_i18n_runtime_detail_text(runtime, lang: str = 'en') -> str:
    try:
        label = _qt_step7_runtime_mode_raw(runtime.runtime_label())
    except Exception:
        label = ''
    path = ''
    try:
        path = str(runtime.loaded_timetable_path() or '')
    except Exception:
        path = ''
    base = os.path.basename(path) if path else ''
    state_running = False
    try:
        state_running = bool(getattr(runtime.build_metrics(), 'running', False))
    except Exception:
        state_running = False
    if label == 'Engine native':
        if base:
            state_txt = ('运行中' if state_running else '就绪') if lang == 'zh' else ('running' if state_running else 'ready')
            return f"引擎原生后端 · {base} · {state_txt}" if lang == 'zh' else f"Engine native backend · {base} · {state_txt}"
        return '引擎原生后端 · 请先加载时刻表' if lang == 'zh' else 'Engine native backend · load timetable to run'
    if label == 'Timetable replay':
        if base:
            return f"时刻表回放 · {base} · 支持时间轴回放" if lang == 'zh' else f"Timetable replay · {base} · seek-enabled"
        return '时刻表回放 · 可加载 Excel 并进行时间轴回放' if lang == 'zh' else 'Timetable replay · load an Excel timetable to inspect seek/timeline'
    if label == 'Prototype':
        return '原型模式 · 内置演示运行时' if lang == 'zh' else 'Prototype · built-in demo runtime'
    try:
        raw = str(runtime.runtime_subtitle() or '')
    except Exception:
        raw = ''
    return raw


def _qt_i18n_runtime_hint_text(runtime, lang: str = 'en') -> str:
    try:
        label = _qt_step7_runtime_mode_raw(runtime.runtime_label())
    except Exception:
        label = ''
    can_seek = False
    try:
        can_seek = bool(runtime.can_seek())
    except Exception:
        can_seek = False
    if label == 'Engine native':
        return '引擎原生为默认正式运行时；加载时刻表后可直接驱动真实仿真。' if lang == 'zh' else 'Engine native is the default production runtime. Load a timetable to drive the real simulation.'
    if label == 'Timetable replay':
        return '时刻表回放可加载 Excel，并支持时间轴跳转与事件检查。' if lang == 'zh' else 'Timetable replay can load Excel data and supports seek/event inspection.'
    if label == 'Prototype':
        return '原型模式使用内置演示数据，适合检查视图与交互。' if lang == 'zh' else 'Prototype uses built-in demo data and is useful for view/interaction checks.'
    if can_seek:
        return '当前运行时支持时间轴跳转。' if lang == 'zh' else 'The current runtime supports timeline seek.'
    return '当前运行时提示不可用。' if lang == 'zh' else 'Runtime hint unavailable.'


def _qt_layout_find_groupbox(window, *titles):
    wanted = {str(t).strip() for t in titles if str(t).strip()}
    for box in getattr(window, 'findChildren', lambda *_a, **_k: [])(QGroupBox):
        try:
            title = str(box.title() or '').strip()
        except Exception:
            title = ''
        if title in wanted:
            return box
    return None


def _qt_layout_polish_window(window):
    try:
        if hasattr(window, 'main_splitter'):
            left = window.main_splitter.widget(0)
            if left is not None:
                left.setMinimumWidth(590)
                try:
                    left.setMaximumWidth(760)
                except Exception:
                    pass
            window.main_splitter.setSizes([660, 1220])
    except Exception:
        pass
    try:
        if hasattr(window, 'side_splitter'):
            window.side_splitter.setStretchFactor(0, 2)
            window.side_splitter.setStretchFactor(1, 5)
            window.side_splitter.setSizes([300, 720])
    except Exception:
        pass
    try:
        if hasattr(window, 'right_splitter'):
            window.right_splitter.setSizes([620, 400])
    except Exception:
        pass
    try:
        if hasattr(window, 'selected_summary_splitter'):
            window.selected_summary_splitter.setStretchFactor(0, 1)
            window.selected_summary_splitter.setStretchFactor(1, 1)
            window.selected_summary_splitter.setSizes([320, 320])
    except Exception:
        pass
    try:
        box = getattr(window, 'gb_runtime_summary', None) or _qt_layout_find_groupbox(window, 'Runtime summary', '运行摘要')
        if box is not None and box.layout() is not None:
            lay = box.layout()
            try:
                lay.setContentsMargins(10, 10, 10, 10)
                lay.setSpacing(12)
                lay.setStretch(0, 1)
                lay.setStretch(1, 1)
            except Exception:
                pass
            for i in range(getattr(lay, 'count', lambda: 0)()):
                item = lay.itemAt(i)
                w = item.widget() if item is not None else None
                if w is not None:
                    try:
                        w.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
                        w.setMinimumWidth(0)
                    except Exception:
                        pass
    except Exception:
        pass
    try:
        if hasattr(window, 'lbl_runtime_value'):
            window.lbl_runtime_value.setMinimumWidth(0)
        if hasattr(window, 'lbl_line_value'):
            window.lbl_line_value.setMinimumWidth(0)
    except Exception:
        pass
    try:
        for combo_attr in _QT_BASIC_CONTROL_COMBO_ATTRS:
            combo = getattr(window, combo_attr, None)
            if combo is not None:
                combo.setMinimumContentsLength(20)
                combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
                combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
    except Exception:
        pass
    try:
        if hasattr(window, 'schedule_table'):
            window.schedule_table.setMinimumHeight(320)
    except Exception:
        pass
    try:
        if hasattr(window, 'workbench_tabs'):
            window.workbench_tabs.setMinimumHeight(360)
    except Exception:
        pass


_QT_BASIC_CONTROL_COMBO_ATTRS = (
    'basic_profile_combo',
    'basic_speed_profile_combo',
    'basic_tsr_combo',
    'basic_dwell_combo',
    'basic_recovery_combo',
    'basic_variant_combo',
)

