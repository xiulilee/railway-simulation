from __future__ import annotations
from . import qt_native as _prev
def _merge_module(namespace):
    globals().update({k: v for k, v in namespace.items() if k not in {'__name__', '__package__', '__loader__', '__spec__', '__file__', '__cached__'}})

_merge_module(_prev.__dict__)

if PYSIDE6_AVAILABLE:
    def _qt_controls_refresh_backend_summaries(ui) -> None:
        if ui is None:
            return
        for name in ('_update_restriction_summary', '_update_scenario_definition_summary'):
            try:
                fn = getattr(ui, name, None)
                if callable(fn):
                    fn()
            except Exception:
                pass

    def _qt_controls_runtime_config_summary_text(self) -> str:
        lang = _qt_i18n_runtime_lang(self)
        ui = getattr(self, 'ui', None)
        _qt_controls_refresh_backend_summaries(ui)
        lines = [_qt_i18n_runtime_detail_text(self, lang)]
        # 这里只使用后端在当前语言下重算后的摘要文本，避免从 Qt 当前控件显示值
        # 和后端旧标签文本两处同时取值，导致切语言后出现混语残留。
        for attr in ('lbl_restrict_summary', 'lbl_scenario_definition_summary'):
            try:
                value = str(getattr(getattr(ui, attr, None), 'cget', lambda _k: '')('text') or '').strip()
            except Exception:
                value = ''
            if value:
                lines.append(value)
        return '\n'.join([ln for ln in lines if str(ln).strip()])

    QtEngineRuntimeSession.config_summary_text = _qt_controls_runtime_config_summary_text

    def _qt_runtime_sync_backend_language(controller) -> None:
        if controller is None or not hasattr(controller, '_sync_runtime_language_to_backend'):
            return
        try:
            controller._sync_runtime_language_to_backend()
        except Exception:
            pass
        try:
            runtime = getattr(controller, 'runtime', None)
            ui = getattr(runtime, 'ui', None) if runtime is not None else None
            _qt_controls_refresh_backend_summaries(ui)
        except Exception:
            pass

    def _qt_runtime_refresh_controller_state(controller) -> None:
        if controller is None:
            return
        _qt_runtime_sync_backend_language(controller)
        try:
            if hasattr(controller, '_sync_basic_controls_from_runtime'):
                controller._sync_basic_controls_from_runtime()
        except Exception:
            pass
        try:
            if hasattr(controller, '_refresh_basic_config_summary'):
                controller._refresh_basic_config_summary()
        except Exception:
            pass

    def _qt_controls_refresh_basic_config_summary(self):
        lang = _qt_final_lang(self.window)
        _qt_runtime_sync_backend_language(self)
        summary = ''
        try:
            if hasattr(self.runtime, 'config_summary_text'):
                summary = str(self.runtime.config_summary_text() or '').strip()
        except Exception:
            summary = ''
        if not summary:
            try:
                summary = _qt_i18n_runtime_detail_text(self.runtime, lang)
            except Exception:
                summary = ''
        if not summary:
            summary = '当前运行时未提供基础配置摘要。' if lang == 'zh' else 'No basic-config summary available for the current runtime.'
        self.window.lbl_config_summary.setText(summary)

    QtPrototypeController._refresh_basic_config_summary = _qt_controls_refresh_basic_config_summary

    def _qt_runtime_switch_mode(self, mode_name: str, announce: bool = True):
        _qt_old_switch_runtime(self, mode_name, announce=announce)
        for attr in ('_refresh_advanced_caps', '_refresh_prediction_panel', '_refresh_experiment_panel'):
            try:
                getattr(self, attr)()
            except Exception:
                pass
        _qt_runtime_refresh_controller_state(self)

    QtPrototypeController._switch_runtime = _qt_runtime_switch_mode

    def _qt_controls_save_basic_state(self):
        lang = _qt_final_lang(self.window)
        title = '保存 Qt 基础配置' if lang == 'zh' else 'Save Qt basic config'
        path, _ = QFileDialog.getSaveFileName(self.window, title, '', 'JSON Files (*.json)')
        if not path:
            return
        payload = {
            'version': APP_VERSION,
            'runtime_mode': str(self.window.runtime_combo.currentText() or ''),
            'line_preset': str(self.window.line_combo.currentText() or ''),
            'speed_factor_text': str(self.window.speed_combo.currentText() or ''),
            'basic_controls': self._collect_basic_control_state(),
            'auto_follow': bool(self.window.chk_auto_follow.isChecked()),
        }
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            msg = (f"已保存 Qt 基础配置：{os.path.basename(path)}" if lang == 'zh' else f"Saved Qt basic config: {os.path.basename(path)}")
        except Exception as exc:
            msg = (f"保存 Qt 基础配置失败：{exc}" if lang == 'zh' else f"Failed to save Qt basic config: {exc}")
        self._recent_message(msg)
        self.window.set_status(msg)

    def _qt_controls_load_basic_state(self):
        lang = _qt_final_lang(self.window)
        title = '加载 Qt 基础配置' if lang == 'zh' else 'Load Qt basic config'
        path, _ = QFileDialog.getOpenFileName(self.window, title, '', 'JSON Files (*.json)')
        if not path:
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                payload = json.load(f)
        except Exception as exc:
            msg = (f"读取 Qt 基础配置失败：{exc}" if lang == 'zh' else f"Failed to read Qt basic config: {exc}")
            self._recent_message(msg)
            self.window.set_status(msg)
            return
        runtime_mode = str(payload.get('runtime_mode', '') or '').strip()
        if runtime_mode:
            self.window.runtime_combo.setCurrentText(runtime_mode)
            self._switch_runtime(runtime_mode, announce=False)
        line_preset = str(payload.get('line_preset', '') or '').strip()
        if line_preset and line_preset in [self.window.line_combo.itemText(i) for i in range(self.window.line_combo.count())]:
            self.window.line_combo.setCurrentText(line_preset)
            self.on_line_preset_changed(line_preset)
        speed_text = str(payload.get('speed_factor_text', '') or '').strip()
        if speed_text and speed_text in [self.window.speed_combo.itemText(i) for i in range(self.window.speed_combo.count())]:
            self.window.speed_combo.setCurrentText(speed_text)
            try:
                self.on_speed_changed(speed_text)
            except Exception:
                pass
        basic = dict(payload.get('basic_controls', {}) or {})
        for key, combo_attr in [
            ('railway_profile', 'basic_profile_combo'), ('speed_profile', 'basic_speed_profile_combo'),
            ('tsr', 'basic_tsr_combo'), ('dwell', 'basic_dwell_combo'),
            ('recovery_policy', 'basic_recovery_combo'), ('paper_variant', 'basic_variant_combo'),
        ]:
            combo = getattr(self.window, combo_attr, None)
            if combo is None:
                continue
            value = str(basic.get(key, '') or '').strip()
            if value and value in [combo.itemText(i) for i in range(combo.count())]:
                combo.setCurrentText(value)
        self.window.chk_auto_follow.setChecked(bool(payload.get('auto_follow', False)))
        self._apply_basic_controls()
        msg = (f"已加载 Qt 基础配置：{os.path.basename(path)}" if lang == 'zh' else f"Loaded Qt basic config: {os.path.basename(path)}")
        self._recent_message(msg)
        self.window.set_status(msg)

    QtPrototypeController._save_basic_controls = _qt_controls_save_basic_state
    QtPrototypeController._load_basic_controls = _qt_controls_load_basic_state



# =============================
# Qt 主链脱 patch 化（v0.5.0）
# - 历史 step/slim/final/v40 名称仍保留为兼容 helper，但不再作为 Qt 主路径入口
# - QtSkeletonWindow / QtPrototypeController / QtEngineRuntimeSession 统一切到单一主链
# - 从这一版开始，Qt 主窗口、控制器、原生运行时都只通过本节的 clean main-chain 绑定生效
# =============================

if PYSIDE6_AVAILABLE:
    _QT_MAIN_CONTROL_COMBO_ATTRS = tuple(_QT_BASIC_CONTROL_COMBO_ATTRS)

    def _qt_window_main_tr(self, key: str, **kwargs) -> str:
        return _qt_step7_tr(self, key, **kwargs)

    def _qt_window_main_translate_status(self, text: str) -> str:
        return _qt_step8_translate_status_text(self, text)

    def _qt_window_main_apply_runtime_combo(self):
        return _qt_slim_apply_runtime_combo(self)

    def _qt_window_main_apply_line_combo(self):
        return _qt_slim_apply_line_combo(self)

    def _qt_window_main_build_ui(self):
        _qt_step7_window_build_ui(self)
        try:
            if hasattr(self, 'lbl_line_value'):
                self.lbl_line_value.setWordWrap(False)
                self.lbl_line_value.setMinimumWidth(0)
            if hasattr(self, 'line_combo'):
                self.line_combo.setMinimumWidth(260)
            if hasattr(self, 'runtime_combo'):
                self.runtime_combo.setMinimumWidth(168)
            for combo_attr in _QT_MAIN_CONTROL_COMBO_ATTRS:
                combo = getattr(self, combo_attr, None)
                if combo is not None:
                    combo.setMinimumWidth(200)
                    combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            if hasattr(self, 'main_splitter'):
                left = self.main_splitter.widget(0)
                if left is not None:
                    left.setMinimumWidth(560)
                    try:
                        left.setMaximumWidth(760)
                    except Exception:
                        pass
                self.main_splitter.setSizes([660, 1160])
            if hasattr(self, 'side_splitter'):
                self.side_splitter.setSizes([320, 660])
            if hasattr(self, 'selected_tab_splitter'):
                self.selected_tab_splitter.setSizes([280, 380])
            if hasattr(self, 'selected_summary_splitter'):
                self.selected_summary_splitter.setSizes([1, 1])
        except Exception:
            pass
        _qt_layout_polish_window(self)

    def _qt_window_main_disconnect_signal(signal):
        try:
            signal.disconnect()
        except Exception:
            pass
        try:
            signal[int].disconnect()
        except Exception:
            pass

    def _qt_window_main_connect_signal(signal, slot):
        try:
            signal.connect(slot)
            return
        except Exception:
            pass
        try:
            signal[int].connect(slot)
        except Exception:
            pass

    def _qt_window_main_apply_language(self, controller=None, after_refresh: bool = False):
        tr = getattr(self, 'qt_tr', lambda key, **kwargs: key)
        lang = _qt_final_lang(self)
        # 先刷新 step7/step8 已沉淀下来的静态文本与控件映射，再补 Qt 主窗口最终状态
        _qt_step8_apply_language_state(self, controller=controller, after_refresh=after_refresh)
        action_about = getattr(self, 'action_about_qt', None)
        if action_about is not None:
            try:
                action_about.setText(tr('about_action'))
                action_about.setStatusTip(tr('about_status'))
                action_about.setToolTip(tr('about_status'))
            except Exception:
                pass
        if hasattr(self, 'gb_replay_timeline'):
            try:
                self.gb_replay_timeline.setTitle(tr('gb_replay_timeline'))
            except Exception:
                pass
        if controller is not None:
            try:
                self.lbl_runtime_hint.setText(_qt_i18n_runtime_hint_text(controller.runtime, lang))
            except Exception:
                pass
            try:
                self.lbl_runtime_detail.setText(_qt_i18n_runtime_detail_text(controller.runtime, lang) or '—')
            except Exception:
                pass
            _qt_runtime_refresh_controller_state(controller)
        if hasattr(self, 'lbl_train_detail'):
            cur = str(self.lbl_train_detail.text() or '').strip()
            if cur in ('No train selected', '尚未选中列车'):
                self.lbl_train_detail.setText(tr('no_train_selected'))
        if hasattr(self, 'lbl_message_center'):
            cur = str(self.lbl_message_center.text() or '').strip()
            if cur in ('Ready', '就绪', '—'):
                self.lbl_message_center.setText(tr('message_ready'))
        if hasattr(self, 'status'):
            msg = str(self.status.currentMessage() or '').strip()
            if msg:
                self.status.showMessage(self._qt_translate_status_text(msg))

    def _qt_window_main_refresh_language(self, controller=None, *, force_table: bool = False, render: bool = False):
        _qt_runtime_sync_backend_language(controller)
        if controller is not None:
            try:
                controller.refresh_ui_from_runtime(force_table=force_table)
            except Exception:
                pass
        _qt_window_main_apply_language(self, controller=controller, after_refresh=bool(controller is not None))
        if render and controller is not None:
            try:
                controller.render()
            except Exception:
                pass

    def _qt_window_main_on_language_changed(self, _text: str = ''):
        combo = getattr(self, 'cmb_qt_lang', None)
        disp = str(combo.currentText() if combo is not None else '').strip()
        self.qt_lang_code = 'zh' if disp == '中文' else 'en'
        _qt_window_main_refresh_language(self, getattr(self, 'controller', None), force_table=True, render=True)

    def _qt_window_main_bind_signals(self):
        ctl = getattr(self, 'controller', None)
        if ctl is None:
            return
        bindings = [
            (getattr(self, 'btn_start', None), lambda: ctl.set_running(True)),
            (getattr(self, 'btn_pause', None), lambda: ctl.set_running(False)),
            (getattr(self, 'btn_reset', None), ctl.reset_demo),
            (getattr(self, 'btn_global', None), ctl.set_global_view),
            (getattr(self, 'btn_follow', None), ctl.follow_selected),
            (getattr(self, 'btn_refit', None), ctl.refit_world),
            (getattr(self, 'btn_clear_selection', None), lambda: ctl.clear_selection(announce=True)),
            (getattr(self, 'btn_seek_start', None), ctl.on_seek_start),
            (getattr(self, 'btn_seek_back', None), lambda: ctl.on_seek_step(-60.0)),
            (getattr(self, 'btn_seek_forward', None), lambda: ctl.on_seek_step(60.0)),
            (getattr(self, 'btn_seek_end', None), ctl.on_seek_end),
            (getattr(self, 'btn_jump_selected', None), ctl.on_jump_to_selected),
            (getattr(self, 'btn_load_timetable', None), ctl.load_timetable_dialog),
            (getattr(self, 'btn_apply_basic', None), ctl._apply_basic_controls),
            (getattr(self, 'btn_save_basic', None), ctl._save_basic_controls),
            (getattr(self, 'btn_load_basic', None), ctl._load_basic_controls),
            (getattr(self, 'btn_dispatch_recover_qt', None), lambda: ctl._apply_dispatcher_prompt(0)),
            (getattr(self, 'btn_dispatch_normal_qt', None), lambda: ctl._apply_dispatcher_prompt(1)),
            (getattr(self, 'btn_dispatch_keep_paused_qt', None), lambda: ctl._apply_dispatcher_prompt(2)),
        ]
        for btn, slot in bindings:
            if btn is None:
                continue
            _qt_window_main_disconnect_signal(btn.clicked)
            _qt_window_main_connect_signal(btn.clicked, slot)
        if hasattr(self, 'train_table'):
            _qt_window_main_disconnect_signal(self.train_table.itemSelectionChanged)
            _qt_window_main_connect_signal(self.train_table.itemSelectionChanged, ctl.on_train_table_selection_changed)
        if hasattr(self, 'chk_auto_follow'):
            _qt_window_main_disconnect_signal(self.chk_auto_follow.toggled)
            _qt_window_main_connect_signal(self.chk_auto_follow.toggled, ctl.on_auto_follow_changed)
        if hasattr(self, 'timeline_slider'):
            _qt_window_main_disconnect_signal(self.timeline_slider.valueChanged)
            _qt_window_main_connect_signal(self.timeline_slider.valueChanged, ctl.on_timeline_slider_changed)
        if hasattr(self, 'speed_combo'):
            _qt_window_main_disconnect_signal(self.speed_combo.currentTextChanged)
            _qt_window_main_connect_signal(self.speed_combo.currentTextChanged, ctl.on_speed_changed)
        if hasattr(self, 'runtime_combo'):
            _qt_window_main_disconnect_signal(self.runtime_combo.currentTextChanged)
            _qt_window_main_disconnect_signal(self.runtime_combo.currentIndexChanged)
            _qt_window_main_disconnect_signal(self.runtime_combo.activated)
            _qt_window_main_connect_signal(self.runtime_combo.currentIndexChanged, lambda index: _qt_slim_on_runtime_index_changed(self, index))
        if hasattr(self, 'line_combo'):
            _qt_window_main_disconnect_signal(self.line_combo.currentTextChanged)
            _qt_window_main_disconnect_signal(self.line_combo.currentIndexChanged)
            _qt_window_main_disconnect_signal(self.line_combo.activated)
            _qt_window_main_connect_signal(self.line_combo.currentIndexChanged, lambda index: _qt_slim_on_line_index_changed(self, index))
        if hasattr(self, 'cmb_qt_lang'):
            _qt_window_main_disconnect_signal(self.cmb_qt_lang.currentTextChanged)
            _qt_window_main_connect_signal(self.cmb_qt_lang.currentTextChanged, self._qt_on_language_changed)

    def _qt_window_main_init(self, initial_qt_timetable: Optional[str] = None):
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
        _qt_window_main_bind_signals(self)
        try:
            self._qt_apply_runtime_combo()
            self._qt_apply_line_combo()
        except Exception:
            pass
        _qt_layout_polish_window(self)
        _qt_window_main_refresh_language(self, getattr(self, 'controller', None), force_table=True, render=False)
        try:
            self.controller.render()
        except Exception:
            pass

    def _qt_controller_main_create_runtime(self, mode_name: str) -> QtRuntimeSessionBase:
        return _qt_controller_create_runtime_final(self, mode_name)

    def _qt_controller_main_init(self, window: "QtSkeletonWindow", initial_qt_timetable: Optional[str] = None):
        return _qt_step14_controller_init(self, window, initial_qt_timetable=initial_qt_timetable)

    def _qt_controller_main_tick(self):
        return _qt_step12_tick(self)

    def _qt_controller_main_render(self):
        return _qt_controller_render_native_final(self)

    def _qt_controller_main_refresh_ui(self, force_table: bool = False):
        return _qt_step14_refresh_ui_from_runtime(self, force_table=force_table)

    def _qt_controller_main_on_line_preset_changed(self, preset_name: str):
        return _qt_step12_on_line_changed(self, preset_name)

    def _qt_controller_main_pan_camera(self, dx: float, dy: float):
        return _qt_step12_pan_camera(self, dx, dy)

    def _qt_controller_main_zoom_at(self, sx: float, sy: float, delta_y: float):
        return _qt_step12_zoom_at(self, sx, sy, delta_y)

    def _qt_controller_main_refit_world(self):
        return _qt_step12_refit_world(self)

    def _qt_controller_main_set_global_view(self):
        return _qt_step12_set_global_view(self)

    def _qt_controller_main_on_view_resized(self):
        return _qt_step12_on_view_resized(self)

    def _qt_controller_main_refresh_train_table(self, select_canvas_id: Optional[int] = None):
        return _qt_step14_refresh_train_table(self, select_canvas_id)

    def _qt_controller_main_refresh_schedule_table(self):
        return _qt_step14_refresh_schedule_table(self)

    def _qt_controller_main_refresh_event_table(self):
        return _qt_step14_refresh_event_table(self)

    def _qt_controller_main_refresh_log_table(self):
        return _qt_step14_refresh_log_table(self)

    def _qt_controller_main_recent_message(self, text: str):
        return _qt_controller_recent_message_step7(self, text)

    def _qt_controller_main_set_combo_items(self, combo, values: List[str], current: str):
        return _qt_controller_set_combo_items_step7(self, combo, values, current)

    def _qt_controller_main_refresh_basic_summary(self):
        return _qt_controls_refresh_basic_config_summary(self)

    def _qt_controller_main_load_basic_state(self):
        return _qt_controls_load_basic_state(self)

    def _qt_controller_main_save_basic_state(self):
        return _qt_controls_save_basic_state(self)

    def _qt_controller_main_switch_runtime(self, runtime_mode: str, announce: bool = True):
        return _qt_runtime_switch_mode(self, runtime_mode, announce=announce)

    def _qt_engine_runtime_main_tick(self, dt_real: float):
        return _qt_engine_runtime_tick_native_final(self, dt_real)

    def _qt_engine_runtime_main_start_experiment_batch(self, out_root: str, suite_name: str) -> Tuple[bool, str]:
        return _qt_engine_runtime_start_experiment_batch_native_final(self, out_root, suite_name)

    def _qt_engine_runtime_main_build_experiment_summary(self, selected_dir: str, output_dir: Optional[str] = None) -> Tuple[bool, str, List[str]]:
        return _qt_engine_runtime_build_experiment_summary_native_final(self, selected_dir, output_dir=output_dir)

    def _qt_engine_runtime_main_set_line_preset(self, preset_name: str):
        return _qt_engine_runtime_set_line_preset_native_final(self, preset_name)

    def _qt_engine_runtime_main_experiment_status(self) -> str:
        return _qt_engine_runtime_experiment_status_final(self)

    # v0.5.0 直驱主链绑定（替代 installer 包装层）
    # Window main chain
    QtSkeletonWindow._build_ui = _qt_window_main_build_ui
    QtSkeletonWindow.qt_tr = _qt_window_main_tr
    QtSkeletonWindow._qt_translate_status_text = _qt_window_main_translate_status
    QtSkeletonWindow._qt_apply_runtime_combo = _qt_window_main_apply_runtime_combo
    QtSkeletonWindow._qt_apply_line_combo = _qt_window_main_apply_line_combo
    QtSkeletonWindow._qt_apply_language_state = _qt_window_main_apply_language
    QtSkeletonWindow._qt_on_language_changed = _qt_window_main_on_language_changed
    QtSkeletonWindow.__init__ = _qt_window_main_init

    # Controller main chain
    QtPrototypeController.__init__ = _qt_controller_main_init
    QtPrototypeController._create_runtime = _qt_controller_main_create_runtime
    QtPrototypeController._switch_runtime = _qt_controller_main_switch_runtime
    QtPrototypeController.tick = _qt_controller_main_tick
    QtPrototypeController.render = _qt_controller_main_render
    QtPrototypeController.refresh_ui_from_runtime = _qt_controller_main_refresh_ui
    QtPrototypeController.on_line_preset_changed = _qt_controller_main_on_line_preset_changed
    QtPrototypeController.pan_camera = _qt_controller_main_pan_camera
    QtPrototypeController.zoom_at = _qt_controller_main_zoom_at
    QtPrototypeController.refit_world = _qt_controller_main_refit_world
    QtPrototypeController.set_global_view = _qt_controller_main_set_global_view
    QtPrototypeController.on_view_resized = _qt_controller_main_on_view_resized
    QtPrototypeController._refresh_train_table = _qt_controller_main_refresh_train_table
    QtPrototypeController._refresh_schedule_table = _qt_controller_main_refresh_schedule_table
    QtPrototypeController._refresh_event_table = _qt_controller_main_refresh_event_table
    QtPrototypeController._refresh_log_table = _qt_controller_main_refresh_log_table
    QtPrototypeController._recent_message = _qt_controller_main_recent_message
    QtPrototypeController._set_combo_items = _qt_controller_main_set_combo_items
    QtPrototypeController._refresh_basic_config_summary = _qt_controller_main_refresh_basic_summary
    QtPrototypeController._load_basic_controls = _qt_controller_main_load_basic_state
    QtPrototypeController._save_basic_controls = _qt_controller_main_save_basic_state

    # Native runtime main chain
    QtEngineRuntimeSession.tick = _qt_engine_runtime_main_tick
    QtEngineRuntimeSession.start_experiment_batch_qt = _qt_engine_runtime_main_start_experiment_batch
    QtEngineRuntimeSession.build_experiment_summary_qt = _qt_engine_runtime_main_build_experiment_summary
    QtEngineRuntimeSession.set_line_preset = _qt_engine_runtime_main_set_line_preset
    QtEngineRuntimeSession.experiment_status_text = _qt_engine_runtime_main_experiment_status



# =============================
# Qt 主界面模块重组（v0.5.1）
# - 在保持单文件交付的前提下，将 Qt 主界面后段显式划分为：i18n / controls / runtime panel / workbench / window
# - 不再让 refresh_ui_from_runtime 继续作为“什么都做”的黑盒，而是拆成面板刷新与工作台刷新两条主线
# - 这一步仍未拆成多个 .py 文件，但 Qt 主界面模块边界已在源码层显式建立
# =============================

