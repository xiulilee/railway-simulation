from __future__ import annotations
from . import qt_controls as _prev
def _merge_module(namespace):
    globals().update({k: v for k, v in namespace.items() if k not in {'__name__', '__package__', '__loader__', '__spec__', '__file__', '__cached__'}})

_merge_module(_prev.__dict__)

if PYSIDE6_AVAILABLE:
    _QT_V51_CONTROL_COMBO_ATTRS = tuple(_QT_MAIN_CONTROL_COMBO_ATTRS)

    # ---------- i18n 模块 ----------
    def _qt_i18n_window_lang_v51(window) -> str:
        return _qt_final_lang(window)

    def _qt_i18n_apply_window_language_v51(window, controller=None, after_refresh: bool = False):
        return _qt_window_main_apply_language(window, controller=controller, after_refresh=after_refresh)

    def _qt_i18n_refresh_window_language_v51(window, controller=None, *, force_table: bool = False, render: bool = False):
        return _qt_window_main_refresh_language(window, controller=controller, force_table=force_table, render=render)

    def _qt_i18n_window_on_language_changed_v51(self, _text: str = ''):
        return _qt_window_main_on_language_changed(self, _text)

    # ---------- controls 模块 ----------
    def _qt_controls_widget_map_v51(window) -> Dict[str, Any]:
        return {attr: getattr(window, attr, None) for attr in _QT_V51_CONTROL_COMBO_ATTRS}

    def _qt_controls_polish_window_v51(window) -> None:
        _qt_layout_polish_window(window)
        for combo in _qt_controls_widget_map_v51(window).values():
            if combo is None:
                continue
            try:
                combo.setMinimumWidth(210)
                combo.setMinimumContentsLength(20)
                combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            except Exception:
                pass
        try:
            if hasattr(window, 'lbl_config_summary'):
                window.lbl_config_summary.setWordWrap(True)
        except Exception:
            pass
        try:
            if hasattr(window, 'speed_combo'):
                window.speed_combo.setMinimumWidth(132)
        except Exception:
            pass

    def _qt_controls_refresh_summary_v51(self):
        return _qt_controls_refresh_basic_config_summary(self)

    def _qt_controls_save_state_v51(self):
        return _qt_controls_save_basic_state(self)

    def _qt_controls_load_state_v51(self):
        return _qt_controls_load_basic_state(self)

    # ---------- runtime panel 模块 ----------
    def _qt_runtime_panel_refresh_v51(self, metrics=None) -> None:
        if metrics is None:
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
        self.window.lbl_runtime_detail.setText(_qt_i18n_runtime_detail_text(self.runtime, lang) or '—')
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
        has_pending_decision = False
        try:
            runtime_req = self.runtime.current_decision_request() if hasattr(self.runtime, 'current_decision_request') else None
            has_pending_decision = isinstance(runtime_req, dict) and bool(str(runtime_req.get('message') or '').strip())
        except Exception:
            has_pending_decision = False
        self.window.btn_start.setEnabled((not bool(metrics.running)) and (not bool(has_pending_decision)))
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

    # ---------- workbench 模块 ----------
    def _qt_workbench_refresh_tables_v51(self, force_table: bool = False) -> None:
        self._refresh_train_table(select_canvas_id=self.selected_train_id)
        self._refresh_schedule_table()
        if hasattr(self.window, 'lbl_event_summary'):
            tr = getattr(self.window, 'qt_tr', lambda key, **kwargs: key)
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

    def _qt_workbench_refresh_panels_v51(self) -> None:
        for attr in ('_refresh_advanced_caps', '_refresh_prediction_panel', '_refresh_experiment_panel'):
            try:
                getattr(self, attr)()
            except Exception:
                pass

    # ---------- controller runtime 主链 ----------
    def _qt_controller_pull_dispatcher_prompt_v51(self):
        runtime = getattr(self, 'runtime', None)
        try:
            if runtime is not None and hasattr(runtime, 'current_decision_request'):
                prompt = runtime.current_decision_request()
            else:
                prompt = runtime.current_dispatcher_request() if runtime is not None and hasattr(runtime, 'current_dispatcher_request') else None
        except Exception:
            prompt = None
        ui = getattr(runtime, 'ui', None) if runtime is not None else None
        if isinstance(prompt, dict) and ui is not None and hasattr(ui, '_normalize_decision_request'):
            try:
                prompt = ui._normalize_decision_request(prompt)
            except Exception:
                pass
        self._dispatcher_prompt_payload = prompt if isinstance(prompt, dict) else None
        return self._dispatcher_prompt_payload

    def _qt_controller_sync_dispatcher_prompt_panel_v51(self):
        window = getattr(self, 'window', None)
        if window is None or not hasattr(window, 'gb_dispatcher_prompt'):
            return
        prompt = _qt_controller_pull_dispatcher_prompt_v51(self)
        ui = getattr(getattr(self, 'runtime', None), 'ui', None)
        idle_text = str(ui.tr('dispatch_panel_idle') if ui is not None else ('当前没有待处理的决策请求。触发调度员决策或越行决策后，请在此处选择处置动作。' if str(getattr(window, 'qt_lang_code', 'en')) == 'zh' else 'No pending decision request. When a dispatcher or pass-by decision is triggered, the request will appear here.'))
        if hasattr(window, 'qt_tr'):
            try:
                idle_title = str(window.qt_tr('gb_dispatcher_prompt'))
            except Exception:
                idle_title = str(ui.tr('gb_dispatcher_prompt') if ui is not None else ('决策中心' if str(getattr(window, 'qt_lang_code', 'en')) == 'zh' else 'Decision center'))
        else:
            idle_title = str(ui.tr('gb_dispatcher_prompt') if ui is not None else ('决策中心' if str(getattr(window, 'qt_lang_code', 'en')) == 'zh' else 'Decision center'))
        has_prompt = isinstance(prompt, dict) and bool(str(prompt.get('message') or '').strip())
        buttons = list((prompt or {}).get('buttons') or []) if has_prompt else []
        try:
            window.gb_dispatcher_prompt.setVisible(True)
            window.gb_dispatcher_prompt.setTitle(str((prompt or {}).get('title') or idle_title) if has_prompt else idle_title)
        except Exception:
            pass
        btn_attrs = ('btn_dispatch_recover_qt', 'btn_dispatch_normal_qt', 'btn_dispatch_keep_paused_qt')
        default_btn_keys = ('btn_dispatch_recover', 'btn_dispatch_normal', 'btn_dispatch_keep_paused')
        for idx, attr in enumerate(btn_attrs):
            btn = getattr(window, attr, None)
            if btn is None:
                continue
            if has_prompt and idx < len(buttons):
                meta = dict(buttons[idx] or {})
                btn.setText(str(meta.get('label') or btn.text() or ''))
                btn.setVisible(True)
                btn.setEnabled(True)
            else:
                try:
                    if ui is not None:
                        btn.setText(str(ui.tr(default_btn_keys[idx])))
                except Exception:
                    pass
                btn.setVisible(True)
                btn.setEnabled(False)
        try:
            prompt_text = str(prompt.get('message') or '') if has_prompt else idle_text
        except Exception:
            prompt_text = idle_text
        prompt_key = None
        if has_prompt:
            try:
                prompt_key = (
                    str((prompt or {}).get("kind") or "dispatcher"),
                    str((prompt or {}).get("train_no") or ""),
                    str((prompt or {}).get("front_no") or ""),
                    str((prompt or {}).get("rear_no") or ""),
                    int((prompt or {}).get("sim_clock_s") or 0),
                    str((prompt or {}).get("message") or ""),
                )
            except Exception:
                prompt_key = (id(prompt),)
        try:
            last_prompt_key = getattr(self, '_qt_last_prompt_autofocus_key', None)
        except Exception:
            last_prompt_key = None
        try:
            render_key = (
                bool(has_prompt),
                str((prompt or {}).get('title') or idle_title) if has_prompt else idle_title,
                prompt_text,
                tuple(str((meta or {}).get('label') or '') for meta in buttons),
            )
        except Exception:
            render_key = (bool(has_prompt), prompt_text)
        try:
            last_render_key = getattr(self, '_qt_last_prompt_render_key', None)
        except Exception:
            last_render_key = None
        if render_key != last_render_key:
            try:
                if hasattr(window.lbl_dispatcher_prompt, 'toPlainText'):
                    window.lbl_dispatcher_prompt.setPlainText(prompt_text)
                else:
                    window.lbl_dispatcher_prompt.setText(prompt_text)
            except Exception:
                pass
            try:
                self._qt_last_prompt_render_key = render_key
            except Exception:
                pass
        if has_prompt and prompt_key != last_prompt_key:
            try:
                if hasattr(window, 'workbench_tabs') and hasattr(window, 'page_message_center'):
                    window.workbench_tabs.setCurrentWidget(window.page_message_center)
            except Exception:
                pass
        try:
            self._qt_last_prompt_autofocus_key = prompt_key if has_prompt else None
        except Exception:
            pass
        if not has_prompt:
            try:
                self._qt_last_prompt_render_key = render_key
            except Exception:
                pass

    def _qt_controller_apply_dispatcher_prompt_v51(self, slot_index: int):
        runtime = getattr(self, 'runtime', None)
        window = getattr(self, 'window', None)
        lang = 'zh' if str(getattr(window, 'qt_lang_code', 'en')) == 'zh' else 'en'
        prompt = _qt_controller_pull_dispatcher_prompt_v51(self)
        ok = False
        err = ''
        result = None
        if runtime is not None and hasattr(runtime, 'apply_decision_request'):
            try:
                ok, result = runtime.apply_decision_request(int(slot_index))
                if not ok:
                    err = str(result or '')
            except Exception as exc:
                ok = False
                err = str(exc)
        elif runtime is not None and hasattr(runtime, 'apply_dispatcher_request'):
            try:
                fallback = [("recover", True), ("normal", True), ("normal", False)]
                choice, resume = fallback[int(slot_index)] if int(slot_index) in (0, 1, 2) else ("normal", False)
                ok, result = runtime.apply_dispatcher_request(str(choice), bool(resume))
                if not ok:
                    err = str(result or '')
            except Exception as exc:
                ok = False
                err = str(exc)
        if not ok:
            msg = (f'决策应用失败：{err}' if lang == 'zh' else f'Failed to apply decision: {err}') if str(err).strip() else ('当前没有待处理的决策请求。' if lang == 'zh' else 'No pending decision request.')
            self._recent_message(msg)
            if window is not None:
                window.set_status(msg)
        else:
            ui = getattr(runtime, 'ui', None) if runtime is not None else None
            note = ''
            if ui is not None:
                try:
                    info = result if isinstance(result, dict) else {}
                    kind = str(info.get('kind') or (prompt or {}).get('kind') or 'dispatcher')
                    choice_s = str(info.get('choice') or '')
                    if kind == 'passby':
                        note = ui.tr('msg_passby_set', front_no=str(info.get('front_no') or (prompt or {}).get('front_no') or ''), rear_no=str(info.get('rear_no') or (prompt or {}).get('rear_no') or ''), choice=str(choice_s or info.get('button_label') or ''))
                    else:
                        note = ui.tr('msg_dispatch_set', train_no=str(info.get('train_no') or (prompt or {}).get('train_no') or ''), choice=str(choice_s))
                except Exception:
                    note = ''
                if str(note).strip():
                    self._recent_message(note)
                    if window is not None:
                        window.set_status(note)
        self._dispatcher_prompt_payload = None
        self.refresh_ui_from_runtime(force_table=True)
        self.render()

    def _qt_controller_refresh_ui_v51(self, force_table: bool = False):
        _qt_runtime_sync_backend_language(self)
        metrics = self.runtime.build_metrics(self.selected_train_id)
        _qt_runtime_panel_refresh_v51(self, metrics=metrics)
        _qt_workbench_refresh_tables_v51(self, force_table=force_table)
        _qt_workbench_refresh_panels_v51(self)
        _qt_controller_sync_dispatcher_prompt_panel_v51(self)
        _qt_controls_refresh_summary_v51(self)

    def _qt_controller_switch_runtime_v51(self, runtime_mode: str, announce: bool = True):
        self._dispatcher_prompt_payload = None
        _qt_old_switch_runtime(self, runtime_mode, announce=announce)
        self.refresh_ui_from_runtime(force_table=True)

    # ---------- window 主链 ----------
    def _qt_window_build_ui_v51(self):
        _qt_window_main_build_ui(self)
        _qt_controls_polish_window_v51(self)

    def _qt_window_bind_signals_v51(self):
        return _qt_window_main_bind_signals(self)

    def _qt_window_init_v51(self, initial_qt_timetable: Optional[str] = None):
        QMainWindow.__init__(self)
        self.initial_qt_timetable = initial_qt_timetable
        self.qt_lang_code = getattr(self, 'qt_lang_code', 'en') or 'en'
        self._qt_ignore_runtime_index_change = False
        self._qt_ignore_line_index_change = False
        for stale_attr in (
            'qt_tr', '_qt_translate_status_text', '_qt_apply_runtime_combo', '_qt_apply_line_combo',
            '_qt_apply_language_state', '_qt_on_language_changed'
        ):
            self.__dict__.pop(stale_attr, None)
        self.setWindowTitle(f'Lightweight Mainline Rail Simulation {APP_VERSION} - Qt')
        try:
            self.resize(1820, 1040)
            self.setMinimumSize(1480, 900)
        except Exception:
            pass
        self._build_ui()
        self.controller = QtPrototypeController(self, initial_qt_timetable=self.initial_qt_timetable)
        self._qt_bind_window_signals()
        try:
            self._qt_apply_runtime_combo()
            self._qt_apply_line_combo()
        except Exception:
            pass
        _qt_controls_polish_window_v51(self)
        _qt_i18n_refresh_window_language_v51(self, getattr(self, 'controller', None), force_table=True, render=False)
        try:
            self.controller.render()
        except Exception:
            pass

    # v0.5.1 模块主链绑定（替代 installer 包装层）
    # window
    QtSkeletonWindow._build_ui = _qt_window_build_ui_v51
    QtSkeletonWindow.qt_tr = _qt_window_main_tr
    QtSkeletonWindow._qt_translate_status_text = _qt_window_main_translate_status
    QtSkeletonWindow._qt_apply_runtime_combo = _qt_window_main_apply_runtime_combo
    QtSkeletonWindow._qt_apply_line_combo = _qt_window_main_apply_line_combo
    QtSkeletonWindow._qt_apply_language_state = _qt_i18n_apply_window_language_v51
    QtSkeletonWindow._qt_refresh_language_state = _qt_i18n_refresh_window_language_v51
    QtSkeletonWindow._qt_on_language_changed = _qt_i18n_window_on_language_changed_v51
    QtSkeletonWindow._qt_bind_window_signals = _qt_window_bind_signals_v51
    QtSkeletonWindow.__init__ = _qt_window_init_v51

    # controller
    QtPrototypeController.refresh_ui_from_runtime = _qt_controller_refresh_ui_v51
    QtPrototypeController._switch_runtime = _qt_controller_switch_runtime_v51
    QtPrototypeController._refresh_runtime_panel = _qt_runtime_panel_refresh_v51
    QtPrototypeController._refresh_workbench_tables = _qt_workbench_refresh_tables_v51
    QtPrototypeController._refresh_workbench_panels = _qt_workbench_refresh_panels_v51
    QtPrototypeController._refresh_basic_config_summary = _qt_controls_refresh_summary_v51
    QtPrototypeController._load_basic_controls = _qt_controls_load_state_v51
    QtPrototypeController._save_basic_controls = _qt_controls_save_state_v51
    QtPrototypeController._sync_dispatcher_prompt_panel = _qt_controller_sync_dispatcher_prompt_panel_v51
    QtPrototypeController._apply_dispatcher_prompt = _qt_controller_apply_dispatcher_prompt_v51

