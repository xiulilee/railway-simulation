from __future__ import annotations
from . import qt_adv as _prev
def _merge_module(namespace):
    globals().update({k: v for k, v in namespace.items() if k not in {'__name__', '__package__', '__loader__', '__spec__', '__file__', '__cached__'}})

_merge_module(_prev.__dict__)

if PYSIDE6_AVAILABLE:
    def _qt_step5_combo_current_raw(combo) -> str:
        if combo is None:
            return ''
        idx = combo.currentIndex() if hasattr(combo, 'currentIndex') else -1
        if idx is not None and int(idx) >= 0:
            try:
                data = combo.currentData()
            except Exception:
                data = None
            if data not in (None, ''):
                return str(data)
        try:
            return str(combo.currentText() or '')
        except Exception:
            return ''

    def _qt_controller_collect_basic_control_state_step5(self) -> Dict[str, str]:
        return {
            'railway_profile': _qt_step5_combo_current_raw(getattr(self.window, 'basic_profile_combo', None)),
            'speed_profile': _qt_step5_combo_current_raw(getattr(self.window, 'basic_speed_profile_combo', None)),
            'tsr': _qt_step5_combo_current_raw(getattr(self.window, 'basic_tsr_combo', None)),
            'dwell': _qt_step5_combo_current_raw(getattr(self.window, 'basic_dwell_combo', None)),
            'recovery_policy': _qt_step5_combo_current_raw(getattr(self.window, 'basic_recovery_combo', None)),
            'paper_variant': _qt_step5_combo_current_raw(getattr(self.window, 'basic_variant_combo', None)),
        }

    def _qt_controller_load_basic_controls_step5(self):
        path, _ = QFileDialog.getOpenFileName(self.window, 'Load Qt basic config', '', 'JSON Files (*.json)')
        if not path:
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                payload = json.load(f)
        except Exception as exc:
            msg = f'Failed to read Qt basic config: {exc}'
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
            ('railway_profile', 'basic_profile_combo'),
            ('speed_profile', 'basic_speed_profile_combo'),
            ('tsr', 'basic_tsr_combo'),
            ('dwell', 'basic_dwell_combo'),
            ('recovery_policy', 'basic_recovery_combo'),
            ('paper_variant', 'basic_variant_combo'),
        ]:
            combo = getattr(self.window, combo_attr, None)
            if combo is None:
                continue
            value = str(basic.get(key, '') or '').strip()
            if not value:
                continue
            matched = False
            for i in range(combo.count()):
                try:
                    raw = combo.itemData(i)
                except Exception:
                    raw = None
                if str(raw if raw not in (None, '') else combo.itemText(i)) == value:
                    combo.setCurrentIndex(i)
                    matched = True
                    break
            if not matched:
                for i in range(combo.count()):
                    if combo.itemText(i) == value:
                        combo.setCurrentIndex(i)
                        break
        self.window.chk_auto_follow.setChecked(bool(payload.get('auto_follow', False)))
        self._apply_basic_controls()
        msg = f'Loaded Qt basic config: {os.path.basename(path)}'
        self._recent_message(msg)
        self.window.set_status(msg)

    def _qt_step5_window_build_ui(self):
        toolbar = QToolBar('Main')
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        self.btn_start = QPushButton('Run')
        self.btn_pause = QPushButton('Pause')
        self.btn_reset = QPushButton('Reset')
        self.btn_global = QPushButton('Global')
        self.btn_follow = QPushButton('Follow selected')
        self.btn_refit = QPushButton('Refit')
        self.btn_clear_selection = QPushButton('Clear selected')
        self.line_combo = QComboBox()
        self.line_combo.addItems(list(LINE_PRESET_PRESETS.keys()))
        self.line_combo.setMinimumWidth(220)
        self.speed_combo = QComboBox()
        self.speed_combo.addItems(['0.5x', '1x', '2x', '4x', '8x'])
        self.speed_combo.setCurrentText('1x')
        self.speed_combo.setMinimumWidth(82)
        self.runtime_combo = QComboBox()
        self.runtime_combo.addItems(['Engine native', 'Timetable replay', 'Prototype'])
        self.runtime_combo.setCurrentText('Engine native')
        self.runtime_combo.setMinimumWidth(150)
        self.btn_load_timetable = QPushButton('Load timetable')

        toolbar.addWidget(QLabel('Runtime:'))
        toolbar.addWidget(self.runtime_combo)
        toolbar.addSeparator()
        toolbar.addWidget(QLabel('Line:'))
        toolbar.addWidget(self.line_combo)
        toolbar.addSeparator()
        toolbar.addWidget(self.btn_load_timetable)
        toolbar.addSeparator()
        toolbar.addWidget(QLabel('Speed:'))
        toolbar.addWidget(self.speed_combo)
        toolbar.addSeparator()
        toolbar.addWidget(self.btn_start)
        toolbar.addWidget(self.btn_pause)
        toolbar.addWidget(self.btn_reset)
        toolbar.addSeparator()
        toolbar.addWidget(self.btn_global)
        toolbar.addWidget(self.btn_follow)
        toolbar.addWidget(self.btn_refit)
        toolbar.addWidget(self.btn_clear_selection)

        info_action = QAction('About Qt main host', self)
        self.action_about_qt = info_action
        info_action.triggered.connect(
            lambda: self.set_status('Qt is now the default entry; Tk remains available as a compatibility fallback.')
        )
        toolbar.addAction(info_action)

        self.setWindowTitle(f'Lightweight Mainline Rail Simulation {APP_VERSION} - Qt')
        try:
            self.resize(1820, 1040)
            self.setMinimumSize(1480, 900)
        except Exception:
            pass

        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(8, 8, 8, 8)
        root_layout.setSpacing(8)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setObjectName('qt_main_splitter')
        splitter.setChildrenCollapsible(False)
        self.main_splitter = splitter
        root_layout.addWidget(splitter, 1)

        side = QWidget()
        side.setMinimumWidth(500)
        side.setMaximumWidth(720)
        side_layout = QVBoxLayout(side)
        side_layout.setContentsMargins(0, 0, 0, 0)
        side_layout.setSpacing(8)

        side_splitter = QSplitter(Qt.Orientation.Vertical)
        side_splitter.setObjectName('qt_side_splitter')
        side_splitter.setChildrenCollapsible(False)
        self.side_splitter = side_splitter
        side_layout.addWidget(side_splitter, 1)

        top_tabs = QTabWidget()
        top_tabs.setObjectName('qt_left_control_tabs')
        top_tabs.setDocumentMode(True)
        top_tabs.setMinimumHeight(320)
        self.left_control_tabs = top_tabs

        overview_page = QWidget()
        overview_layout = QVBoxLayout(overview_page)
        overview_layout.setContentsMargins(0, 0, 0, 0)
        overview_layout.setSpacing(8)

        box_runtime = QGroupBox('Runtime summary')
        runtime_layout = QHBoxLayout(box_runtime)
        runtime_layout.setContentsMargins(10, 10, 10, 10)
        runtime_layout.setSpacing(12)

        left_summary_col = QWidget()
        left_summary_form = QFormLayout(left_summary_col)
        left_summary_form.setContentsMargins(0, 0, 0, 0)
        left_summary_form.setHorizontalSpacing(10)
        left_summary_form.setVerticalSpacing(6)
        left_summary_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        right_summary_col = QWidget()
        right_summary_form = QFormLayout(right_summary_col)
        right_summary_form.setContentsMargins(0, 0, 0, 0)
        right_summary_form.setHorizontalSpacing(10)
        right_summary_form.setVerticalSpacing(6)
        right_summary_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        def _add_runtime_summary_row(form, title, attr, title_attr):
            title_lb = QLabel(title)
            title_lb.setStyleSheet('color: #6b7280;')
            setattr(self, title_attr, title_lb)
            value_label = self._make_value_label()
            value_label.setMinimumWidth(0)
            value_label.setWordWrap(True)
            setattr(self, attr, value_label)
            form.addRow(title_lb, value_label)

        for title, attr, title_attr in [
            ('Mode', 'lbl_mode_value', 'lbl_title_mode'),
            ('Running', 'lbl_running_value', 'lbl_title_running'),
            ('Sim time', 'lbl_time_value', 'lbl_title_sim_time'),
            ('Line', 'lbl_line_value', 'lbl_title_line'),
            ('Selected', 'lbl_selected_value', 'lbl_title_selected'),
        ]:
            _add_runtime_summary_row(left_summary_form, title, attr, title_attr)

        for title, attr, title_attr in [
            ('Runtime', 'lbl_runtime_value', 'lbl_title_runtime'),
            ('Speed', 'lbl_speed_value', 'lbl_title_speed'),
            ('Trains', 'lbl_train_count_value', 'lbl_title_trains'),
            ('Dataset', 'lbl_dataset_value', 'lbl_title_dataset'),
        ]:
            _add_runtime_summary_row(right_summary_form, title, attr, title_attr)

        runtime_layout.addWidget(left_summary_col, 1)
        runtime_layout.addWidget(right_summary_col, 1)
        overview_layout.addWidget(box_runtime)

        box_view = QGroupBox('Quick view')
        view_layout = QVBoxLayout(box_view)
        view_layout.setContentsMargins(10, 10, 10, 10)
        view_layout.setSpacing(6)
        self.chk_auto_follow = QCheckBox('Auto follow selected train')
        self.chk_auto_follow.setChecked(False)
        self.lbl_runtime_hint = QLabel('Engine native is the default runtime. Use Timetable replay / Prototype for comparison and diagnosis.')
        self.lbl_runtime_hint.setWordWrap(True)
        self.lbl_runtime_hint.setStyleSheet('color: #6b7280;')
        lbl_interact = QLabel('Tip: left-click selects; double-click follows; double-click blank refits the view.')
        self.lbl_interact_hint = lbl_interact
        lbl_interact.setWordWrap(True)
        lbl_interact.setStyleSheet('color: #6b7280;')
        view_layout.addWidget(self.chk_auto_follow)
        view_layout.addWidget(self.lbl_runtime_hint)
        view_layout.addWidget(lbl_interact)
        overview_layout.addWidget(box_view)
        overview_layout.addStretch(1)
        top_tabs.addTab(overview_page, 'Overview')

        control_page = QWidget()
        control_layout = QVBoxLayout(control_page)
        control_layout.setContentsMargins(0, 0, 0, 0)
        control_layout.setSpacing(8)

        box_console = QGroupBox('Basic controls')
        console_layout = QVBoxLayout(box_console)
        console_layout.setContentsMargins(10, 10, 10, 10)
        console_layout.setSpacing(8)
        self.basic_profile_combo = QComboBox()
        self.basic_speed_profile_combo = QComboBox()
        self.basic_tsr_combo = QComboBox()
        self.basic_dwell_combo = QComboBox()
        self.basic_recovery_combo = QComboBox()
        self.basic_variant_combo = QComboBox()
        for field_name, combo in [
            ('railway_profile', self.basic_profile_combo),
            ('speed_profile', self.basic_speed_profile_combo),
            ('tsr', self.basic_tsr_combo),
            ('dwell', self.basic_dwell_combo),
            ('recovery_policy', self.basic_recovery_combo),
            ('paper_variant', self.basic_variant_combo),
        ]:
            combo.setProperty('qt_basic_field', field_name)
            combo.setMinimumContentsLength(18)
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumWidth(0)
            combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        field_grid = QGridLayout()
        field_grid.setContentsMargins(0, 0, 0, 0)
        field_grid.setHorizontalSpacing(12)
        field_grid.setVerticalSpacing(8)
        field_grid.setColumnStretch(0, 1)
        field_grid.setColumnStretch(1, 1)
        field_grid.setColumnMinimumWidth(0, 220)
        field_grid.setColumnMinimumWidth(1, 220)
        console_pairs = [
            ('Profile', self.basic_profile_combo, 'lbl_title_profile'),
            ('Speed', self.basic_speed_profile_combo, 'lbl_title_ctrl_speed'),
            ('TSR', self.basic_tsr_combo, 'lbl_title_ctrl_tsr'),
            ('Dwell', self.basic_dwell_combo, 'lbl_title_ctrl_dwell'),
            ('Recovery', self.basic_recovery_combo, 'lbl_title_ctrl_recovery'),
            ('Strategy', self.basic_variant_combo, 'lbl_title_ctrl_strategy'),
        ]
        for i, (title, combo, title_attr) in enumerate(console_pairs):
            cell = QWidget()
            cell_layout = QVBoxLayout(cell)
            cell_layout.setContentsMargins(0, 0, 0, 0)
            cell_layout.setSpacing(3)
            title_lb = QLabel(title)
            title_lb.setStyleSheet('color: #6b7280; font-size: 11px;')
            setattr(self, title_attr, title_lb)
            cell_layout.addWidget(title_lb)
            cell_layout.addWidget(combo)
            field_grid.addWidget(cell, i // 2, i % 2)
        console_layout.addLayout(field_grid)
        console_btn_row = QHBoxLayout()
        self.btn_apply_basic = QPushButton('Apply')
        self.btn_save_basic = QPushButton('Save')
        self.btn_load_basic = QPushButton('Load')
        self.btn_apply_basic.setToolTip('Apply basic control settings to the current runtime')
        self.btn_save_basic.setToolTip('Save the current Qt basic-control state')
        self.btn_load_basic.setToolTip('Load a saved Qt basic-control state')
        console_btn_row.addWidget(self.btn_apply_basic)
        console_btn_row.addWidget(self.btn_save_basic)
        console_btn_row.addWidget(self.btn_load_basic)
        console_btn_row.addStretch(1)
        console_layout.addLayout(console_btn_row)
        self.lbl_config_summary = QLabel('—')
        self.lbl_config_summary.setWordWrap(True)
        self.lbl_config_summary.setMinimumHeight(56)
        self.lbl_config_summary.setMaximumHeight(92)
        self.lbl_config_summary.setStyleSheet('background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px;')
        console_layout.addWidget(self.lbl_config_summary)
        control_layout.addWidget(box_console)
        control_layout.addStretch(1)
        top_tabs.addTab(control_page, 'Controls')

        side_splitter.addWidget(top_tabs)

        self.info_tabs = QTabWidget()
        self.info_tabs.setDocumentMode(True)

        selected_page = QWidget()
        selected_layout = QVBoxLayout(selected_page)
        selected_layout.setContentsMargins(0, 0, 0, 0)
        selected_layout.setSpacing(8)

        selected_summary_splitter = QSplitter(Qt.Orientation.Horizontal)
        selected_summary_splitter.setObjectName('qt_selected_summary_splitter')
        selected_summary_splitter.setChildrenCollapsible(False)
        self.selected_summary_splitter = selected_summary_splitter

        box_detail = QGroupBox('Selected train')
        detail_layout = QVBoxLayout(box_detail)
        detail_layout.setContentsMargins(10, 10, 10, 10)
        detail_layout.setSpacing(6)
        self.lbl_train_detail = QLabel('No train selected')
        self.lbl_train_detail.setWordWrap(True)
        self.lbl_train_detail.setMinimumHeight(128)
        self.lbl_train_detail.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        detail_layout.addWidget(self.lbl_train_detail, 1)
        selected_summary_splitter.addWidget(box_detail)

        box_runtime_detail = QGroupBox('Runtime detail')
        runtime_detail_layout = QVBoxLayout(box_runtime_detail)
        runtime_detail_layout.setContentsMargins(10, 10, 10, 10)
        runtime_detail_layout.setSpacing(6)
        self.lbl_runtime_detail = QLabel('—')
        self.lbl_runtime_detail.setWordWrap(True)
        self.lbl_runtime_detail.setMinimumHeight(128)
        self.lbl_runtime_detail.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        runtime_detail_layout.addWidget(self.lbl_runtime_detail, 1)
        selected_summary_splitter.addWidget(box_runtime_detail)
        selected_summary_splitter.setStretchFactor(0, 1)
        selected_summary_splitter.setStretchFactor(1, 1)
        selected_summary_splitter.setSizes([280, 280])
        selected_layout.addWidget(selected_summary_splitter, 1)

        box_timeline = QGroupBox('Replay timeline')
        timeline_layout = QVBoxLayout(box_timeline)
        timeline_layout.setContentsMargins(10, 10, 10, 10)
        timeline_layout.setSpacing(6)
        self.lbl_timeline_current = QLabel('—')
        self.lbl_timeline_range = QLabel('—')
        self.timeline_slider = QSlider(Qt.Orientation.Horizontal)
        self.timeline_slider.setMinimum(0)
        self.timeline_slider.setMaximum(100)
        self.timeline_slider.setValue(0)
        self.timeline_slider.setEnabled(False)
        timeline_header = QHBoxLayout()
        timeline_header.setSpacing(8)
        timeline_header.addWidget(self.lbl_timeline_current, 1)
        timeline_header.addStretch(1)
        timeline_header.addWidget(self.lbl_timeline_range)
        seek_row = QHBoxLayout()
        seek_row.setSpacing(6)
        self.btn_seek_start = QPushButton('|<')
        self.btn_seek_back = QPushButton('-60s')
        self.btn_seek_forward = QPushButton('+60s')
        self.btn_seek_end = QPushButton('>|')
        self.btn_jump_selected = QPushButton('Jump to selected')
        for btn in (self.btn_seek_start, self.btn_seek_back, self.btn_seek_forward, self.btn_seek_end):
            btn.setMinimumWidth(64)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            seek_row.addWidget(btn)
        self.btn_jump_selected.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.btn_jump_selected.setMinimumWidth(180)
        jump_row = QHBoxLayout()
        jump_row.setSpacing(6)
        jump_row.addStretch(1)
        jump_row.addWidget(self.btn_jump_selected)
        jump_row.addStretch(1)
        timeline_layout.addLayout(timeline_header)
        timeline_layout.addWidget(self.timeline_slider)
        timeline_layout.addLayout(seek_row)
        timeline_layout.addLayout(jump_row)
        box_timeline.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        box_timeline.setMinimumHeight(150)
        selected_layout.addWidget(box_timeline, 0)

        self.info_tabs.addTab(selected_page, 'Selected')

        trains_page = QWidget()
        trains_layout = QVBoxLayout(trains_page)
        trains_layout.setContentsMargins(0, 0, 0, 0)
        trains_layout.setSpacing(0)
        box_table = QGroupBox('Live train table')
        table_layout = QVBoxLayout(box_table)
        table_layout.setContentsMargins(10, 10, 10, 10)
        self.train_table = QTableWidget(0, 5)
        self.train_table.setHorizontalHeaderLabels(['Train', 'KM', 'Speed', 'State', 'Slot'])
        self.train_table.verticalHeader().setVisible(False)
        self.train_table.horizontalHeader().setStretchLastSection(True)
        self.train_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.train_table.setAlternatingRowColors(True)
        self.train_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.train_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.train_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        try:
            self.train_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        except Exception:
            pass
        self.train_table.setStyleSheet("QTableWidget::item:selected { background: #dbeafe; color: #0f172a; } QTableWidget::item:selected:active { background: #bfdbfe; color: #0f172a; } QTableWidget::item:selected:!active { background: #dbeafe; color: #0f172a; } QTableWidget::item:focus { outline: none; }")
        table_layout.addWidget(self.train_table)
        trains_layout.addWidget(box_table, 1)
        self.info_tabs.addTab(trains_page, 'Trains')

        side_splitter.addWidget(self.info_tabs)
        side_splitter.setStretchFactor(0, 2)
        side_splitter.setStretchFactor(1, 5)
        side_splitter.setSizes([320, 660])

        splitter.addWidget(side)

        right_splitter = QSplitter(Qt.Orientation.Vertical)
        right_splitter.setObjectName('qt_right_splitter')
        right_splitter.setChildrenCollapsible(False)
        self.right_splitter = right_splitter

        view_wrap = QWidget()
        view_layout = QVBoxLayout(view_wrap)
        view_layout.setContentsMargins(0, 0, 0, 0)
        view_layout.setSpacing(8)
        self.world_view = QtWorldView()
        self.world_view.setMinimumSize(980, 580)
        view_layout.addWidget(self.world_view, 1)
        right_splitter.addWidget(view_wrap)

        workbench = QTabWidget()
        workbench.setObjectName('qt_workbench_tabs')
        workbench.setDocumentMode(True)
        self.workbench_tabs = workbench

        schedule_page = QWidget()
        schedule_page_layout = QVBoxLayout(schedule_page)
        schedule_page_layout.setContentsMargins(10, 10, 10, 10)
        schedule_page_layout.setSpacing(8)
        box_schedule = QGroupBox('Selected train schedule')
        schedule_layout = QVBoxLayout(box_schedule)
        schedule_layout.setContentsMargins(10, 10, 10, 10)
        schedule_layout.setSpacing(8)
        self.schedule_table = QTableWidget(0, 4)
        self.schedule_table.setHorizontalHeaderLabels(['Station', 'Arr', 'Dep', 'Status'])
        self.schedule_table.verticalHeader().setVisible(False)
        self.schedule_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.schedule_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.schedule_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.schedule_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.schedule_table.setAlternatingRowColors(True)
        self.schedule_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.schedule_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.schedule_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.schedule_table.setMinimumHeight(300)
        schedule_layout.addWidget(self.schedule_table, 1)
        schedule_page_layout.addWidget(box_schedule, 1)
        workbench.addTab(schedule_page, 'Selected schedule')

        events_page = QWidget()
        events_layout = QVBoxLayout(events_page)
        events_layout.setContentsMargins(10, 10, 10, 10)
        events_layout.setSpacing(8)
        header_row = QHBoxLayout()
        header_row.addWidget(QLabel('Current window'))
        self.lbl_event_summary = QLabel('nearby events: 0')
        self.lbl_event_summary.setStyleSheet('font-weight: 600; color: #1d4ed8;')
        header_row.addStretch(1)
        header_row.addWidget(self.lbl_event_summary)
        events_layout.addLayout(header_row)
        self.event_table = QTableWidget(0, 6)
        self.event_table.setHorizontalHeaderLabels(['Time', 'Train', 'Location', 'Event', 'Offset', 'Note'])
        self.event_table.verticalHeader().setVisible(False)
        self.event_table.horizontalHeader().setStretchLastSection(True)
        self.event_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.event_table.setAlternatingRowColors(True)
        self.event_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        events_layout.addWidget(self.event_table, 1)
        workbench.addTab(events_page, 'Events')

        log_page = QWidget()
        log_layout = QVBoxLayout(log_page)
        log_layout.setContentsMargins(10, 10, 10, 10)
        self.log_table = QTableWidget(0, 2)
        self.log_table.setHorizontalHeaderLabels(['Time', 'Message'])
        self.log_table.verticalHeader().setVisible(False)
        self.log_table.horizontalHeader().setStretchLastSection(True)
        self.log_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.log_table.setAlternatingRowColors(True)
        self.log_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        log_layout.addWidget(self.log_table, 1)
        workbench.addTab(log_page, 'Runtime log')

        msg_page = QWidget()
        self.page_message_center = msg_page
        msg_layout = QVBoxLayout(msg_page)
        msg_layout.setContentsMargins(10, 10, 10, 10)
        msg_layout.setSpacing(8)
        self.gb_dispatcher_prompt = QGroupBox('Decision center')
        dispatch_layout = QVBoxLayout(self.gb_dispatcher_prompt)
        dispatch_layout.setContentsMargins(10, 10, 10, 10)
        dispatch_layout.setSpacing(8)
        self.lbl_dispatcher_prompt = QTextEdit()
        self.lbl_dispatcher_prompt.setReadOnly(True)
        self.lbl_dispatcher_prompt.setAcceptRichText(False)
        self.lbl_dispatcher_prompt.setPlaceholderText('—')
        self.lbl_dispatcher_prompt.setMinimumHeight(120)
        self.lbl_dispatcher_prompt.setStyleSheet('background: #ffffff; border: 1px solid #dbe2ea; border-radius: 8px; padding: 4px;')
        dispatch_layout.addWidget(self.lbl_dispatcher_prompt)
        dispatch_btn_row = QHBoxLayout()
        self.btn_dispatch_recover_qt = QPushButton('Recover (increase effort)')
        self.btn_dispatch_normal_qt = QPushButton('Keep normal')
        self.btn_dispatch_keep_paused_qt = QPushButton('Keep paused')
        dispatch_btn_row.addWidget(self.btn_dispatch_recover_qt)
        dispatch_btn_row.addWidget(self.btn_dispatch_normal_qt)
        dispatch_btn_row.addStretch(1)
        dispatch_btn_row.addWidget(self.btn_dispatch_keep_paused_qt)
        dispatch_layout.addLayout(dispatch_btn_row)
        for _btn in (self.btn_dispatch_recover_qt, self.btn_dispatch_normal_qt, self.btn_dispatch_keep_paused_qt):
            _btn.setEnabled(False)
        self.gb_dispatcher_prompt.setVisible(True)
        msg_layout.addWidget(self.gb_dispatcher_prompt, 0)
        self.lbl_message_center = QLabel('Ready')
        self.lbl_message_center.setWordWrap(True)
        self.lbl_message_center.setStyleSheet('background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px;')
        msg_layout.addWidget(self.lbl_message_center, 1)
        workbench.addTab(msg_page, 'Message center')

        tab_export = QWidget()
        export_layout = QVBoxLayout(tab_export)
        export_layout.setContentsMargins(10, 10, 10, 10)
        export_layout.setSpacing(8)
        export_dir_row = QHBoxLayout()
        self.ed_adv_export_dir = QLineEdit()
        self.ed_adv_export_dir.setPlaceholderText('Choose run/export output directory')
        self.btn_adv_browse_export_dir = QPushButton('Browse…')
        export_dir_row.addWidget(self.ed_adv_export_dir, 1)
        export_dir_row.addWidget(self.btn_adv_browse_export_dir)
        export_layout.addLayout(export_dir_row)
        export_flags_row = QHBoxLayout()
        self.chk_adv_mc = QCheckBox('Include MC in forecast export')
        self.chk_adv_mc.setChecked(False)
        self.spn_adv_mc = QSpinBox()
        self.spn_adv_mc.setRange(0, 2000)
        self.spn_adv_mc.setValue(50)
        self.spn_adv_mc.setEnabled(False)
        export_flags_row.addWidget(self.chk_adv_mc)
        export_flags_row.addWidget(QLabel('MC samples'))
        export_flags_row.addWidget(self.spn_adv_mc)
        export_flags_row.addStretch(1)
        export_layout.addLayout(export_flags_row)
        export_btn_grid = QGridLayout()
        self.btn_adv_export_kpi = QPushButton('Export KPI')
        self.btn_adv_export_graph = QPushButton('Export run graph')
        self.btn_adv_export_speed = QPushButton('Export speed')
        self.btn_adv_export_forecast = QPushButton('Export forecast')
        export_btn_grid.addWidget(self.btn_adv_export_kpi, 0, 0)
        export_btn_grid.addWidget(self.btn_adv_export_graph, 0, 1)
        export_btn_grid.addWidget(self.btn_adv_export_speed, 1, 0)
        export_btn_grid.addWidget(self.btn_adv_export_forecast, 1, 1)
        export_layout.addLayout(export_btn_grid)
        self.lbl_adv_export_status = QLabel('—')
        self.lbl_adv_export_status.setWordWrap(True)
        self.lbl_adv_export_status.setStyleSheet('background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px;')
        export_layout.addWidget(self.lbl_adv_export_status)
        self.txt_adv_export_paths = QTextEdit()
        self.txt_adv_export_paths.setReadOnly(True)
        self.txt_adv_export_paths.setMinimumHeight(140)
        export_layout.addWidget(self.txt_adv_export_paths, 1)
        workbench.addTab(tab_export, 'Export')

        tab_prediction = QWidget()
        pred_layout = QVBoxLayout(tab_prediction)
        pred_layout.setContentsMargins(10, 10, 10, 10)
        pred_layout.setSpacing(8)
        pred_toolbar = QHBoxLayout()
        self.btn_adv_refresh_prediction = QPushButton('Refresh prediction summary')
        pred_toolbar.addWidget(self.btn_adv_refresh_prediction)
        pred_toolbar.addStretch(1)
        pred_layout.addLayout(pred_toolbar)
        pred_form = QFormLayout()
        pred_form.setContentsMargins(0, 0, 0, 0)
        self.lbl_adv_prediction_overview = QLabel('—')
        self.lbl_adv_prediction_train = QLabel('—')
        self.lbl_adv_prediction_station = QLabel('—')
        self.lbl_adv_prediction_point = QLabel('—')
        for lb in [self.lbl_adv_prediction_overview, self.lbl_adv_prediction_train, self.lbl_adv_prediction_station, self.lbl_adv_prediction_point]:
            lb.setWordWrap(True)
        pred_form.addRow('Overview', self.lbl_adv_prediction_overview)
        pred_form.addRow('Top train', self.lbl_adv_prediction_train)
        pred_form.addRow('Top station', self.lbl_adv_prediction_station)
        pred_form.addRow('Top point', self.lbl_adv_prediction_point)
        pred_layout.addLayout(pred_form)
        self.txt_adv_prediction_diag = QTextEdit()
        self.txt_adv_prediction_diag.setReadOnly(True)
        self.txt_adv_prediction_diag.setMinimumHeight(160)
        pred_layout.addWidget(self.txt_adv_prediction_diag, 1)
        workbench.addTab(tab_prediction, 'Prediction')

        tab_disturbance = QWidget()
        dist_layout = QVBoxLayout(tab_disturbance)
        dist_layout.setContentsMargins(10, 10, 10, 10)
        dist_layout.setSpacing(8)
        dist_form = QFormLayout()
        self.combo_adv_dist_train = QComboBox()
        self.combo_adv_dist_type = QComboBox()
        self.combo_adv_dist_type.addItems(['Speed cap (km/h)', 'Extra dwell (s)'])
        self.spn_adv_dist_value = QSpinBox()
        self.spn_adv_dist_value.setRange(0, 600)
        self.spn_adv_dist_value.setValue(60)
        dist_form.addRow('Train', self.combo_adv_dist_train)
        dist_form.addRow('Type', self.combo_adv_dist_type)
        dist_form.addRow('Value', self.spn_adv_dist_value)
        dist_layout.addLayout(dist_form)
        dist_btn_row = QHBoxLayout()
        self.btn_adv_dist_refresh = QPushButton('Refresh trains')
        self.btn_adv_dist_apply = QPushButton('Apply disturbance')
        self.btn_adv_dist_clear = QPushButton('Clear disturbance')
        dist_btn_row.addWidget(self.btn_adv_dist_refresh)
        dist_btn_row.addWidget(self.btn_adv_dist_apply)
        dist_btn_row.addWidget(self.btn_adv_dist_clear)
        dist_btn_row.addStretch(1)
        dist_layout.addLayout(dist_btn_row)
        self.lbl_adv_dist_status = QLabel('Select a train and apply speed cap or extra dwell.')
        self.lbl_adv_dist_status.setWordWrap(True)
        self.lbl_adv_dist_status.setStyleSheet('background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px;')
        dist_layout.addWidget(self.lbl_adv_dist_status)
        dist_layout.addStretch(1)
        workbench.addTab(tab_disturbance, 'Disturbance')

        tab_experiment = QWidget()
        exp_layout = QVBoxLayout(tab_experiment)
        exp_layout.setContentsMargins(10, 10, 10, 10)
        exp_layout.setSpacing(8)
        exp_form = QFormLayout()
        self.combo_adv_experiment_suite = QComboBox()
        self.ed_adv_experiment_root = QLineEdit()
        self.ed_adv_experiment_root.setPlaceholderText('Choose experiment root directory')
        exp_root_row = QWidget()
        exp_root_layout = QHBoxLayout(exp_root_row)
        exp_root_layout.setContentsMargins(0, 0, 0, 0)
        exp_root_layout.setSpacing(6)
        exp_root_layout.addWidget(self.ed_adv_experiment_root, 1)
        self.btn_adv_browse_experiment_root = QPushButton('Browse…')
        exp_root_layout.addWidget(self.btn_adv_browse_experiment_root)
        self.ed_adv_experiment_summary_dir = QLineEdit()
        self.ed_adv_experiment_summary_dir.setPlaceholderText('Choose experiment/run directory for summary build')
        exp_summary_row = QWidget()
        exp_summary_layout = QHBoxLayout(exp_summary_row)
        exp_summary_layout.setContentsMargins(0, 0, 0, 0)
        exp_summary_layout.setSpacing(6)
        exp_summary_layout.addWidget(self.ed_adv_experiment_summary_dir, 1)
        self.btn_adv_browse_experiment_summary = QPushButton('Browse…')
        exp_summary_layout.addWidget(self.btn_adv_browse_experiment_summary)
        exp_form.addRow('Suite', self.combo_adv_experiment_suite)
        exp_form.addRow('Batch root', exp_root_row)
        exp_form.addRow('Summary source', exp_summary_row)
        exp_layout.addLayout(exp_form)
        exp_btn_row = QHBoxLayout()
        self.btn_adv_start_experiment = QPushButton('Start suite')
        self.btn_adv_cancel_experiment = QPushButton('Cancel suite')
        self.btn_adv_build_experiment_summary = QPushButton('Build summary')
        exp_btn_row.addWidget(self.btn_adv_start_experiment)
        exp_btn_row.addWidget(self.btn_adv_cancel_experiment)
        exp_btn_row.addWidget(self.btn_adv_build_experiment_summary)
        exp_btn_row.addStretch(1)
        exp_layout.addLayout(exp_btn_row)
        self.lbl_adv_experiment_status = QLabel('—')
        self.lbl_adv_experiment_status.setWordWrap(True)
        self.lbl_adv_experiment_status.setStyleSheet('background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 8px;')
        exp_layout.addWidget(self.lbl_adv_experiment_status)
        self.txt_adv_experiment_paths = QTextEdit()
        self.txt_adv_experiment_paths.setReadOnly(True)
        self.txt_adv_experiment_paths.setMinimumHeight(140)
        exp_layout.addWidget(self.txt_adv_experiment_paths, 1)
        workbench.addTab(tab_experiment, 'Experiment')

        right_splitter.addWidget(workbench)
        right_splitter.setStretchFactor(0, 5)
        right_splitter.setStretchFactor(1, 2)
        right_splitter.setSizes([680, 320])

        splitter.addWidget(right_splitter)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([600, 1220])

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.set_status('Qt compact-control layout initialized')

    QtPrototypeController._collect_basic_control_state = _qt_controller_collect_basic_control_state_step5
    QtPrototypeController._load_basic_controls = _qt_controller_load_basic_controls_step5

if PYSIDE6_AVAILABLE:
    def _qt_step6_install_application_style(app) -> None:
        if app is None:
            return
        try:
            app.setStyle('Fusion')
        except Exception:
            pass
        style = """
        QMainWindow, QWidget {
            background-color: #f4f7fb;
            color: #0f172a;
        }
        QToolBar {
            background: #e9eef4;
            border-bottom: 1px solid #cbd5e1;
            spacing: 4px;
        }
        QToolBar QLabel {
            background: transparent;
            color: #475569;
            border: none;
            padding: 0 2px;
        }
        QStatusBar {
            background: #eef2f7;
            color: #334155;
            border-top: 1px solid #cbd5e1;
        }
        QLabel {
            color: #0f172a;
        }
        QGroupBox {
            background: #ffffff;
            color: #0f172a;
            border: 1px solid #dbe2ea;
            border-radius: 8px;
            margin-top: 16px;
            padding-top: 4px;
            font-weight: 600;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 10px;
            top: -1px;
            padding: 0 6px;
            color: #334155;
            background: #f4f7fb;
        }
        QPushButton {
            background: #ffffff;
            color: #0f172a;
            border: 1px solid #cbd5e1;
            border-radius: 7px;
            padding: 6px 10px;
        }
        QPushButton:hover {
            background: #f8fafc;
        }
        QPushButton:pressed {
            background: #e2e8f0;
        }
        QComboBox, QLineEdit, QSpinBox, QTextEdit, QTableWidget {
            background: #ffffff;
            color: #0f172a;
            border: 1px solid #cbd5e1;
            border-radius: 6px;
            selection-background-color: #dbeafe;
            selection-color: #0f172a;
        }
        QComboBox QAbstractItemView {
            background: #ffffff;
            color: #0f172a;
            selection-background-color: #dbeafe;
            selection-color: #0f172a;
        }
        QHeaderView::section {
            background: #eef2f7;
            color: #334155;
            border: 1px solid #dbe2ea;
            padding: 4px 6px;
        }
        QTabWidget::pane {
            border: 1px solid #dbe2ea;
            background: #ffffff;
        }
        QTabBar::tab {
            background: #e9eef4;
            color: #334155;
            border: 1px solid #dbe2ea;
            border-bottom: none;
            padding: 6px 10px;
            margin-right: 2px;
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
        }
        QTabBar::tab:selected {
            background: #ffffff;
            color: #0f172a;
        }
        QCheckBox {
            color: #0f172a;
        }
        QScrollArea, QAbstractScrollArea {
            background: #f4f7fb;
            border: none;
        }
        QScrollBar:vertical {
            background: #eef2f7;
            width: 10px;
            margin: 0;
        }
        QScrollBar::handle:vertical {
            background: #cbd5e1;
            min-height: 24px;
            border-radius: 5px;
        }
        QScrollBar:horizontal {
            background: #eef2f7;
            height: 10px;
            margin: 0;
        }
        QScrollBar::handle:horizontal {
            background: #cbd5e1;
            min-width: 24px;
            border-radius: 5px;
        }
        QSplitter::handle {
            background: #dbe2ea;
        }
        """
        try:
            app.setStyleSheet(style)
        except Exception:
            pass

    def _qt_step6_refresh_theme(self) -> None:
        muted = '#475569'
        accent = '#1d4ed8'
        panel_bg = '#f8fafc'
        panel_border = '#dbe2ea'
        for attr in ('lbl_runtime_hint',):
            lb = getattr(self, attr, None)
            if lb is not None:
                lb.setStyleSheet(f'color: {muted};')
        for attr in ('lbl_event_summary',):
            lb = getattr(self, attr, None)
            if lb is not None:
                lb.setStyleSheet(f'color: {accent}; font-weight: 600;')
        panel_style = f'background: {panel_bg}; border: 1px solid {panel_border}; border-radius: 8px; padding: 8px; color: #0f172a;'
        for attr in ('lbl_config_summary', 'lbl_message_center', 'lbl_adv_export_status', 'lbl_adv_experiment_status'):
            lb = getattr(self, attr, None)
            if lb is not None:
                lb.setStyleSheet(panel_style)
        for attr in ('txt_adv_export_paths', 'txt_adv_prediction_diag', 'txt_adv_experiment_paths'):
            ed = getattr(self, attr, None)
            if ed is not None:
                ed.setStyleSheet(f'background: #ffffff; color: #0f172a; border: 1px solid {panel_border}; border-radius: 6px;')

    QtSkeletonWindow._qt_step6_refresh_theme = _qt_step6_refresh_theme

if PYSIDE6_AVAILABLE:
    QT_UI_I18N = {
        "en": {
            "window_title": "Lightweight Mainline Rail Simulation {version} - Qt Main Switch",
            "toolbar_runtime": "Runtime:",
            "toolbar_line": "Line:",
            "toolbar_speed": "Speed:",
            "toolbar_language": "Language:",
            "btn_load_timetable": "Load timetable",
            "btn_run": "Run",
            "btn_pause": "Pause",
            "btn_reset": "Reset",
            "btn_global": "Global",
            "btn_follow_selected": "Follow selected",
            "btn_refit": "Refit",
            "btn_clear_selected": "Clear selected",
            "about_action": "About Qt main host",
            "about_status": "Qt is the default entry. Tk remains available as a compatibility fallback.",
            "tab_overview": "Overview",
            "tab_controls": "Controls",
            "tab_selected": "Selected",
            "tab_trains": "Trains",
            "tab_selected_schedule": "Selected schedule",
            "tab_events": "Events",
            "tab_runtime_log": "Runtime log",
            "tab_message_center": "Message center",
            "tab_export": "Export",
            "tab_prediction": "Prediction",
            "tab_disturbance": "Disturbance",
            "tab_experiment": "Experiment",
            "gb_runtime_summary": "Runtime summary",
            "gb_quick_view": "Quick view",
            "gb_basic_controls": "Basic controls",
            "gb_selected_train": "Selected train",
            "gb_runtime_detail": "Runtime detail",
            "gb_replay_timeline": "Replay timeline",
            "gb_selected_train_schedule": "Selected train schedule",
            "gb_live_train_table": "Live train table",
            "gb_recent_events": "Recent station / run events",
            "gb_runtime_log": "Runtime log",
            "summary_mode": "Mode",
            "summary_runtime": "Runtime",
            "summary_running": "Running",
            "summary_speed": "Speed",
            "summary_sim_time": "Sim time",
            "summary_trains": "Trains",
            "summary_line": "Line",
            "summary_dataset": "Dataset",
            "summary_selected": "Selected",
            "quick_auto_follow": "Auto follow selected train",
            "quick_runtime_hint": "Engine native is the default runtime. Use Timetable replay / Prototype for comparison and diagnosis.",
            "quick_interact_hint": "Tip: left-click selects; double-click follows; double-click blank refits the view.",
            "control_profile": "Profile",
            "control_speed": "Speed",
            "control_tsr": "TSR",
            "control_dwell": "Dwell",
            "control_recovery": "Recovery",
            "control_strategy": "Strategy",
            "btn_apply": "Apply",
            "btn_save": "Save",
            "btn_load": "Load",
            "tooltip_apply": "Apply basic control settings to the current runtime",
            "tooltip_save": "Save the current Qt basic-control state",
            "tooltip_load": "Load a saved Qt basic-control state",
            "no_train_selected": "No train selected",
            "detail_train": "Train: {name}\nPosition: K{km:.2f}\nSpeed: {speed:.1f} km/h\nState: {state} · {slot}\nNext: {next_station}\nTarget: {target}",
            "current_window": "Current window",
            "nearby_events": "nearby events: {n}",
            "timeline_jump_selected": "Jump to selected",
            "schedule_station": "Station",
            "schedule_arr": "Arr",
            "schedule_dep": "Dep",
            "schedule_status": "Status",
            "train_col_train": "Train",
            "train_col_km": "KM",
            "train_col_speed": "Speed",
            "train_col_state": "State",
            "train_col_slot": "Slot",
            "event_col_time": "Time",
            "event_col_train": "Train",
            "event_col_location": "Location",
            "event_col_event": "Event",
            "event_col_offset": "Offset",
            "event_col_note": "Note",
            "log_col_time": "Time",
            "log_col_message": "Message",
            "message_ready": "Ready",
            "gb_dispatcher_prompt": "Decision center",
            "btn_dispatch_recover": "Recover (increase effort)",
            "btn_dispatch_normal": "Keep normal",
            "btn_dispatch_keep_paused": "Keep paused",
            "placeholder_export_dir": "Choose run/export output directory",
            "btn_browse": "Browse…",
            "chk_include_mc": "Include MC in forecast export",
            "label_mc_samples": "MC samples",
            "btn_export_kpi": "Export KPI",
            "btn_export_run_graph": "Export run graph",
            "btn_export_speed": "Export speed",
            "btn_export_forecast": "Export forecast",
            "btn_refresh_prediction": "Refresh prediction summary",
            "pred_overview": "Overview",
            "pred_top_train": "Top train",
            "pred_top_station": "Top station",
            "pred_top_point": "Top point",
            "prediction_unavailable": "Prediction summary not available in current runtime",
            "prediction_switch_runtime": "Switch to Engine native runtime to use prediction summary.",
            "prediction_press_refresh": "Press \"Refresh prediction summary\" to update.",
            "prediction_ready": "Ready",
            "dist_train": "Train",
            "dist_type": "Type",
            "dist_value": "Value",
            "dist_type_speedcap": "Speed cap (km/h)",
            "dist_type_extradwell": "Extra dwell (s)",
            "btn_dist_refresh": "Refresh trains",
            "btn_dist_apply": "Apply disturbance",
            "btn_dist_clear": "Clear disturbance",
            "dist_status_ready": "Select a train and apply speed cap or extra dwell.",
            "exp_suite": "Suite",
            "exp_batch_root": "Batch root",
            "exp_summary_source": "Summary source",
            "placeholder_experiment_root": "Choose experiment root directory",
            "placeholder_experiment_summary": "Choose experiment/run directory for summary build",
            "btn_start_suite": "Start suite",
            "btn_cancel_suite": "Cancel suite",
            "btn_build_summary": "Build summary",
            "status_layout_initialized": "Qt bilingual main layout initialized",
        },
        "zh": {
            "window_title": "轻量化主线铁路仿真 {version} - Qt 主切换版",
            "toolbar_runtime": "运行时：",
            "toolbar_line": "线路：",
            "toolbar_speed": "倍率：",
            "toolbar_language": "语言：",
            "btn_load_timetable": "加载时刻表",
            "btn_run": "运行",
            "btn_pause": "暂停",
            "btn_reset": "重置",
            "btn_global": "全局视图",
            "btn_follow_selected": "跟踪所选列车",
            "btn_refit": "重适配",
            "btn_clear_selected": "清除选中",
            "about_action": "关于 Qt 主界面",
            "about_status": "Qt 已是默认主入口；Tk 仍保留为兼容后备入口。",
            "tab_overview": "概览",
            "tab_controls": "控制",
            "tab_selected": "所选列车",
            "tab_trains": "列车表",
            "tab_selected_schedule": "所选时刻表",
            "tab_events": "事件",
            "tab_runtime_log": "运行日志",
            "tab_message_center": "消息中心",
            "tab_export": "导出",
            "tab_prediction": "预测",
            "tab_disturbance": "扰动",
            "tab_experiment": "实验",
            "gb_runtime_summary": "运行摘要",
            "gb_quick_view": "快速视图",
            "gb_basic_controls": "基础控制",
            "gb_selected_train": "所选列车",
            "gb_runtime_detail": "运行时详情",
            "gb_replay_timeline": "回放时间轴",
            "gb_selected_train_schedule": "所选列车时刻表",
            "gb_live_train_table": "实时列车表",
            "gb_recent_events": "近期车站/运行事件",
            "gb_runtime_log": "运行日志",
            "summary_mode": "模式",
            "summary_runtime": "运行时",
            "summary_running": "状态",
            "summary_speed": "倍率",
            "summary_sim_time": "仿真时刻",
            "summary_trains": "列车数",
            "summary_line": "线路",
            "summary_dataset": "数据集",
            "summary_selected": "当前选中",
            "quick_auto_follow": "自动跟踪所选列车",
            "quick_runtime_hint": "Engine native 为默认正式运行时；Timetable replay / Prototype 主要用于对照与诊断。",
            "quick_interact_hint": "提示：单击选中，双击进入跟踪；双击空白可重适配视图。",
            "control_profile": "线路类型",
            "control_speed": "速度方案",
            "control_tsr": "TSR",
            "control_dwell": "停站延长",
            "control_recovery": "恢复策略",
            "control_strategy": "策略",
            "btn_apply": "应用",
            "btn_save": "保存",
            "btn_load": "加载",
            "tooltip_apply": "将基础控制配置应用到当前运行时",
            "tooltip_save": "保存当前 Qt 基础控制配置",
            "tooltip_load": "读取已保存的 Qt 基础控制配置",
            "no_train_selected": "尚未选中列车",
            "detail_train": "车次：{name}\n位置：K{km:.2f}\n速度：{speed:.1f} km/h\n状态：{state} · {slot}\n下一站：{next_station}\n目标时刻：{target}",
            "current_window": "当前窗口",
            "nearby_events": "附近事件：{n}",
            "timeline_jump_selected": "跳到所选列车",
            "schedule_station": "车站",
            "schedule_arr": "到达",
            "schedule_dep": "发车",
            "schedule_status": "状态",
            "train_col_train": "车次",
            "train_col_km": "公里标",
            "train_col_speed": "速度",
            "train_col_state": "状态",
            "train_col_slot": "股道",
            "event_col_time": "时间",
            "event_col_train": "车次",
            "event_col_location": "位置",
            "event_col_event": "事件",
            "event_col_offset": "偏差",
            "event_col_note": "备注",
            "log_col_time": "时间",
            "log_col_message": "消息",
            "message_ready": "就绪",
            "gb_dispatcher_prompt": "决策中心",
            "btn_dispatch_recover": "追点（加大力度）",
            "btn_dispatch_normal": "正常运行（不追点）",
            "btn_dispatch_keep_paused": "保持暂停",
            "placeholder_export_dir": "选择运行/导出输出目录",
            "btn_browse": "浏览…",
            "chk_include_mc": "导出预测时包含 MC 区间",
            "label_mc_samples": "MC 样本数",
            "btn_export_kpi": "导出 KPI",
            "btn_export_run_graph": "导出时空图",
            "btn_export_speed": "导出速度",
            "btn_export_forecast": "导出预测",
            "btn_refresh_prediction": "刷新预测摘要",
            "pred_overview": "总览",
            "pred_top_train": "最高风险列车",
            "pred_top_station": "最高风险车站",
            "pred_top_point": "最高风险点",
            "prediction_unavailable": "当前运行时不支持预测摘要",
            "prediction_switch_runtime": "请切换到 Engine native 运行时以使用预测摘要。",
            "prediction_press_refresh": "点击“刷新预测摘要”以更新。",
            "prediction_ready": "就绪",
            "dist_train": "车次",
            "dist_type": "类型",
            "dist_value": "数值",
            "dist_type_speedcap": "单车限速（km/h）",
            "dist_type_extradwell": "异常长停（秒）",
            "btn_dist_refresh": "刷新车次",
            "btn_dist_apply": "应用扰动",
            "btn_dist_clear": "清除扰动",
            "dist_status_ready": "选择车次后可注入单车限速或异常长停。",
            "exp_suite": "实验套件",
            "exp_batch_root": "批次根目录",
            "exp_summary_source": "汇总源目录",
            "placeholder_experiment_root": "选择实验批次根目录",
            "placeholder_experiment_summary": "选择实验/运行目录用于生成汇总",
            "btn_start_suite": "启动实验",
            "btn_cancel_suite": "取消实验",
            "btn_build_summary": "生成汇总",
            "status_layout_initialized": "Qt 双语主界面已初始化",
        },
    }

    def _qt_step7_ui_lang(self) -> str:
        return 'zh' if str(getattr(self, 'qt_lang_code', 'en')) == 'zh' else 'en'

    def _qt_step7_tr(self, key: str, **kwargs) -> str:
        lang = _qt_step7_ui_lang(self)
        s = (QT_UI_I18N.get(lang, {}) or {}).get(str(key))
        if s is None:
            s = (QT_UI_I18N.get('en', {}) or {}).get(str(key), str(key))
        try:
            return str(s).format(**kwargs)
        except Exception:
            return str(s)

    def _qt_step7_runtime_mode_disp(mode_raw: str, lang: str = 'en') -> str:
        raw = str(mode_raw or '').strip()
        if raw == 'Engine native':
            return '引擎原生' if lang == 'zh' else 'Engine native'
        if raw == 'Timetable replay':
            return '时刻表回放' if lang == 'zh' else 'Timetable replay'
        if raw == 'Prototype':
            return '原型模式' if lang == 'zh' else 'Prototype'
        return raw

    def _qt_step7_runtime_mode_raw(mode_disp: str) -> str:
        disp = str(mode_disp or '').strip()
        mapping = {
            'Engine native': 'Engine native',
            '引擎桥接': 'Engine native',
            '引擎原生': 'Engine native',
            'Timetable replay': 'Timetable replay',
            '时刻表回放': 'Timetable replay',
            'Prototype': 'Prototype',
            '原型模式': 'Prototype',
        }
        return mapping.get(disp, disp)

    def _qt_step7_line_disp(raw_value: str, lang: str = 'en') -> str:
        raw = str(raw_value or '').strip()
        if not raw:
            return ''
        if lang == 'zh':
            return raw
        try:
            return str((((PRESET_DISPLAY.get('line', {}) or {}).get(raw, {}) or {}).get('en')) or raw)
        except Exception:
            return raw

    def _qt_step7_capture_refs(self):
        toolbar = None
        try:
            bars = list(self.findChildren(QToolBar) or [])
            toolbar = bars[0] if bars else None
        except Exception:
            toolbar = None
        self._qt_main_toolbar = toolbar
        if toolbar is not None:
            for lb in toolbar.findChildren(QLabel):
                txt = str(lb.text() or '').strip()
                if txt in ('Runtime:', '运行时：'):
                    self.lbl_toolbar_runtime = lb
                elif txt in ('Line:', '线路：'):
                    self.lbl_toolbar_line = lb
                elif txt in ('Speed:', '倍率：'):
                    self.lbl_toolbar_speed = lb
        group_map = {
            'Runtime summary': 'gb_runtime_summary', '运行摘要': 'gb_runtime_summary',
            'Quick view': 'gb_quick_view', '快速视图': 'gb_quick_view',
            'Basic controls': 'gb_basic_controls', '基础控制': 'gb_basic_controls',
            'Selected train': 'gb_selected_train', '所选列车': 'gb_selected_train',
            'Runtime detail': 'gb_runtime_detail', '运行时详情': 'gb_runtime_detail',
            'Replay timeline': 'gb_replay_timeline', '回放时间轴': 'gb_replay_timeline',
            'Selected train schedule': 'gb_selected_train_schedule', '所选列车时刻表': 'gb_selected_train_schedule',
            'Live train table': 'gb_live_train_table', '实时列车表': 'gb_live_train_table',
        }
        for box in self.findChildren(QGroupBox):
            attr = group_map.get(str(box.title() or '').strip())
            if attr:
                setattr(self, attr, box)
        try:
            rt_box = getattr(self, 'gb_runtime_summary', None)
            if rt_box is not None:
                title_map = {
                    'Mode': 'lbl_title_mode', '模式': 'lbl_title_mode',
                    'Runtime': 'lbl_title_runtime', '运行时': 'lbl_title_runtime',
                    'Running': 'lbl_title_running', '状态': 'lbl_title_running',
                    'Speed': 'lbl_title_speed', '倍率': 'lbl_title_speed',
                    'Sim time': 'lbl_title_sim_time', '仿真时刻': 'lbl_title_sim_time',
                    'Trains': 'lbl_title_trains', '列车数': 'lbl_title_trains',
                    'Line': 'lbl_title_line', '线路': 'lbl_title_line',
                    'Dataset': 'lbl_title_dataset', '数据集': 'lbl_title_dataset',
                    'Selected': 'lbl_title_selected', '当前选中': 'lbl_title_selected',
                }
                for lb in rt_box.findChildren(QLabel):
                    attr = title_map.get(str(lb.text() or '').strip())
                    if attr:
                        setattr(self, attr, lb)
        except Exception:
            pass
        try:
            bc_box = getattr(self, 'gb_basic_controls', None)
            if bc_box is not None:
                title_map = {
                    'Profile': 'lbl_title_profile', '线路类型': 'lbl_title_profile',
                    'Speed': 'lbl_title_ctrl_speed', '速度方案': 'lbl_title_ctrl_speed',
                    'TSR': 'lbl_title_ctrl_tsr',
                    'Dwell': 'lbl_title_ctrl_dwell', '停站延长': 'lbl_title_ctrl_dwell',
                    'Recovery': 'lbl_title_ctrl_recovery', '恢复策略': 'lbl_title_ctrl_recovery',
                    'Strategy': 'lbl_title_ctrl_strategy', '策略': 'lbl_title_ctrl_strategy',
                    'MC samples': 'lbl_title_mc_samples', 'MC 样本数': 'lbl_title_mc_samples',
                }
                for lb in bc_box.findChildren(QLabel):
                    attr = title_map.get(str(lb.text() or '').strip())
                    if attr:
                        setattr(self, attr, lb)
        except Exception:
            pass
        try:
            for lb in self.findChildren(QLabel):
                txt = str(lb.text() or '').strip()
                if txt in ('Current window', '当前窗口'):
                    self.lbl_current_window_title = lb
                elif txt in ('Overview', '总览'):
                    self.lbl_pred_overview_title = lb
                elif txt in ('Top train', '最高风险列车'):
                    self.lbl_pred_top_train_title = lb
                elif txt in ('Top station', '最高风险车站'):
                    self.lbl_pred_top_station_title = lb
                elif txt in ('Top point', '最高风险点'):
                    self.lbl_pred_top_point_title = lb
                elif txt in ('Train', '车次'):
                    self.lbl_dist_train_title = lb
                elif txt in ('Type', '类型'):
                    self.lbl_dist_type_title = lb
                elif txt in ('Value', '数值'):
                    self.lbl_dist_value_title = lb
                elif txt in ('Suite', '实验套件'):
                    self.lbl_exp_suite_title = lb
                elif txt in ('Batch root', '批次根目录'):
                    self.lbl_exp_batch_root_title = lb
                elif txt in ('Summary source', '汇总源目录'):
                    self.lbl_exp_summary_source_title = lb
        except Exception:
            pass

    def _qt_step7_apply_language_state(self, controller=None, after_refresh: bool = False):
        if hasattr(self, 'qt_tr'):
            tr = self.qt_tr
        else:
            tr = lambda key, **kwargs: key
        self.setWindowTitle(tr('window_title', version=APP_VERSION))
        if hasattr(self, 'lbl_toolbar_runtime'):
            self.lbl_toolbar_runtime.setText(tr('toolbar_runtime'))
        if hasattr(self, 'lbl_toolbar_line'):
            self.lbl_toolbar_line.setText(tr('toolbar_line'))
        if hasattr(self, 'lbl_toolbar_speed'):
            self.lbl_toolbar_speed.setText(tr('toolbar_speed'))
        if hasattr(self, 'lbl_qt_lang'):
            self.lbl_qt_lang.setText(tr('toolbar_language'))
        if hasattr(self, 'btn_load_timetable'):
            self.btn_load_timetable.setText(tr('btn_load_timetable'))
        for attr, key in [
            ('btn_start', 'btn_run'), ('btn_pause', 'btn_pause'), ('btn_reset', 'btn_reset'),
            ('btn_global', 'btn_global'), ('btn_follow', 'btn_follow_selected'), ('btn_refit', 'btn_refit'),
            ('btn_clear_selection', 'btn_clear_selected'),
        ]:
            btn = getattr(self, attr, None)
            if btn is not None:
                btn.setText(tr(key))
        action_about = getattr(self, 'action_about_qt', None)
        if action_about is not None:
            try:
                action_about.setText(tr('about_action'))
            except Exception:
                pass
        else:
            try:
                for action in list(getattr(self._qt_main_toolbar, 'actions', lambda: [])()):
                    if str(action.text() or '').strip() in ('About Qt main host', '关于 Qt 主界面'):
                        action.setText(tr('about_action'))
            except Exception:
                pass
        for attr, key in [
            ('gb_runtime_summary', 'gb_runtime_summary'), ('gb_quick_view', 'gb_quick_view'), ('gb_basic_controls', 'gb_basic_controls'),
            ('gb_selected_train', 'gb_selected_train'), ('gb_runtime_detail', 'gb_runtime_detail'), ('gb_replay_timeline', 'gb_replay_timeline'),
            ('gb_selected_train_schedule', 'gb_selected_train_schedule'), ('gb_live_train_table', 'gb_live_train_table'),
            ('gb_recent_events', 'gb_recent_events'), ('gb_runtime_log', 'gb_runtime_log'), ('gb_dispatcher_prompt', 'gb_dispatcher_prompt'),
        ]:
            box = getattr(self, attr, None)
            if box is not None:
                box.setTitle(tr(key))
        for attr, key in [
            ('lbl_title_mode', 'summary_mode'), ('lbl_title_runtime', 'summary_runtime'), ('lbl_title_running', 'summary_running'),
            ('lbl_title_speed', 'summary_speed'), ('lbl_title_sim_time', 'summary_sim_time'), ('lbl_title_trains', 'summary_trains'),
            ('lbl_title_line', 'summary_line'), ('lbl_title_dataset', 'summary_dataset'), ('lbl_title_selected', 'summary_selected'),
            ('lbl_title_profile', 'control_profile'), ('lbl_title_ctrl_speed', 'control_speed'), ('lbl_title_ctrl_tsr', 'control_tsr'),
            ('lbl_title_ctrl_dwell', 'control_dwell'), ('lbl_title_ctrl_recovery', 'control_recovery'), ('lbl_title_ctrl_strategy', 'control_strategy'),
            ('lbl_current_window_title', 'current_window'), ('lbl_pred_overview_title', 'pred_overview'), ('lbl_pred_top_train_title', 'pred_top_train'),
            ('lbl_pred_top_station_title', 'pred_top_station'), ('lbl_pred_top_point_title', 'pred_top_point'),
            ('lbl_exp_suite_title', 'exp_suite'), ('lbl_exp_batch_root_title', 'exp_batch_root'), ('lbl_exp_summary_source_title', 'exp_summary_source'),
        ]:
            lb = getattr(self, attr, None)
            if lb is not None:
                lb.setText(tr(key))
        if hasattr(self, 'chk_auto_follow'):
            self.chk_auto_follow.setText(tr('quick_auto_follow'))
        if hasattr(self, 'lbl_runtime_hint'):
            self.lbl_runtime_hint.setText(tr('quick_runtime_hint'))
        if hasattr(self, 'lbl_interact_hint'):
            self.lbl_interact_hint.setText(tr('quick_interact_hint'))
        else:
            try:
                for lb in self.findChildren(QLabel):
                    txt = str(lb.text() or '').strip()
                    if txt in (
                        'Tip: left-click selects; double-click follows; double-click blank refits the view.',
                        '提示：单击选中，双击进入跟踪；双击空白可重适配视图。',
                    ):
                        lb.setText(tr('quick_interact_hint'))
            except Exception:
                pass
        if hasattr(self, 'left_control_tabs'):
            self.left_control_tabs.setTabText(0, tr('tab_overview'))
            self.left_control_tabs.setTabText(1, tr('tab_controls'))
        if hasattr(self, 'info_tabs'):
            self.info_tabs.setTabText(0, tr('tab_selected'))
            self.info_tabs.setTabText(1, tr('tab_trains'))
        if hasattr(self, 'workbench_tabs'):
            titles = ['tab_selected_schedule', 'tab_events', 'tab_runtime_log', 'tab_message_center', 'tab_export', 'tab_prediction', 'tab_disturbance', 'tab_experiment']
            for i, key in enumerate(titles):
                if i < self.workbench_tabs.count():
                    self.workbench_tabs.setTabText(i, tr(key))
        if hasattr(self, 'btn_apply_basic'):
            self.btn_apply_basic.setText(tr('btn_apply'))
            self.btn_apply_basic.setToolTip(tr('tooltip_apply'))
        if hasattr(self, 'btn_save_basic'):
            self.btn_save_basic.setText(tr('btn_save'))
            self.btn_save_basic.setToolTip(tr('tooltip_save'))
        if hasattr(self, 'btn_load_basic'):
            self.btn_load_basic.setText(tr('btn_load'))
            self.btn_load_basic.setToolTip(tr('tooltip_load'))
        if hasattr(self, 'btn_jump_selected'):
            self.btn_jump_selected.setText(tr('timeline_jump_selected'))
        for attr, key in [
            ('btn_dispatch_recover_qt', 'btn_dispatch_recover'),
            ('btn_dispatch_normal_qt', 'btn_dispatch_normal'),
            ('btn_dispatch_keep_paused_qt', 'btn_dispatch_keep_paused'),
        ]:
            btn = getattr(self, attr, None)
            if btn is not None:
                btn.setText(tr(key))
        if hasattr(self, 'schedule_table'):
            self.schedule_table.setHorizontalHeaderLabels([tr('schedule_station'), tr('schedule_arr'), tr('schedule_dep'), tr('schedule_status')])
        if hasattr(self, 'train_table'):
            self.train_table.setHorizontalHeaderLabels([tr('train_col_train'), tr('train_col_km'), tr('train_col_speed'), tr('train_col_state'), tr('train_col_slot')])
        if hasattr(self, 'event_table'):
            self.event_table.setHorizontalHeaderLabels([tr('event_col_time'), tr('event_col_train'), tr('event_col_location'), tr('event_col_event'), tr('event_col_offset'), tr('event_col_note')])
        if hasattr(self, 'log_table'):
            self.log_table.setHorizontalHeaderLabels([tr('log_col_time'), tr('log_col_message')])
        if hasattr(self, 'lbl_message_center') and str(self.lbl_message_center.text() or '').strip() in ('Ready', '就绪', '—'):
            self.lbl_message_center.setText(tr('message_ready'))
        if hasattr(self, 'ed_adv_export_dir'):
            self.ed_adv_export_dir.setPlaceholderText(tr('placeholder_export_dir'))
        if hasattr(self, 'btn_adv_browse_export_dir'):
            self.btn_adv_browse_export_dir.setText(tr('btn_browse'))
        if hasattr(self, 'chk_adv_mc'):
            self.chk_adv_mc.setText(tr('chk_include_mc'))
        try:
            if hasattr(self, 'lbl_title_mc_samples'):
                self.lbl_title_mc_samples.setText(tr('label_mc_samples'))
            else:
                for lb in self.findChildren(QLabel):
                    if str(lb.text() or '').strip() in ('MC samples', 'MC 样本数'):
                        lb.setText(tr('label_mc_samples'))
        except Exception:
            pass
        for attr, key in [
            ('btn_adv_export_kpi', 'btn_export_kpi'), ('btn_adv_export_graph', 'btn_export_run_graph'), ('btn_adv_export_speed', 'btn_export_speed'),
            ('btn_adv_export_forecast', 'btn_export_forecast'), ('btn_adv_refresh_prediction', 'btn_refresh_prediction'),
            ('btn_adv_browse_experiment_root', 'btn_browse'), ('btn_adv_browse_experiment_summary', 'btn_browse'),
            ('btn_adv_start_experiment', 'btn_start_suite'), ('btn_adv_cancel_experiment', 'btn_cancel_suite'), ('btn_adv_build_experiment_summary', 'btn_build_summary'),
        ]:
            btn = getattr(self, attr, None)
            if btn is not None:
                btn.setText(tr(key))
        for attr, key in [
            ('lbl_dist_train_title', 'dist_train'), ('lbl_dist_type_title', 'dist_type'), ('lbl_dist_value_title', 'dist_value'),
        ]:
            lb = getattr(self, attr, None)
            if lb is not None:
                lb.setText(tr(key))
        if hasattr(self, 'combo_adv_dist_type'):
            old_block = self.combo_adv_dist_type.blockSignals(True)
            try:
                cur = str(self.combo_adv_dist_type.currentText() or '')
                idx = 1 if ('dwell' in cur.lower() or '长停' in cur) else 0
                self.combo_adv_dist_type.clear()
                self.combo_adv_dist_type.addItems([tr('dist_type_speedcap'), tr('dist_type_extradwell')])
                self.combo_adv_dist_type.setCurrentIndex(idx)
            finally:
                self.combo_adv_dist_type.blockSignals(old_block)
        for attr, key in [
            ('btn_adv_dist_refresh', 'btn_dist_refresh'), ('btn_adv_dist_apply', 'btn_dist_apply'), ('btn_adv_dist_clear', 'btn_dist_clear'),
        ]:
            btn = getattr(self, attr, None)
            if btn is not None:
                btn.setText(tr(key))
        if hasattr(self, 'lbl_adv_dist_status') and str(self.lbl_adv_dist_status.text() or '').strip() in ('Select a train and apply speed cap or extra dwell.', '选择车次后可注入单车限速或异常长停。', '—'):
            self.lbl_adv_dist_status.setText(tr('dist_status_ready'))
        if hasattr(self, 'ed_adv_experiment_root'):
            self.ed_adv_experiment_root.setPlaceholderText(tr('placeholder_experiment_root'))
        if hasattr(self, 'ed_adv_experiment_summary_dir'):
            self.ed_adv_experiment_summary_dir.setPlaceholderText(tr('placeholder_experiment_summary'))
        if hasattr(self, 'txt_adv_prediction_diag'):
            txt = str(self.txt_adv_prediction_diag.toPlainText() or '').strip()
            if txt in ('Switch to Engine native runtime to use prediction summary.', '请切换到 Engine native 运行时以使用预测摘要。'):
                self.txt_adv_prediction_diag.setPlainText(tr('prediction_switch_runtime'))
            elif txt in ('Press "Refresh prediction summary" to update.', '点击“刷新预测摘要”以更新。'):
                self.txt_adv_prediction_diag.setPlainText(tr('prediction_press_refresh'))
        if hasattr(self, 'lbl_adv_prediction_overview') and str(self.lbl_adv_prediction_overview.text() or '').strip() in ('Prediction summary not available in current runtime', '当前运行时不支持预测摘要'):
            self.lbl_adv_prediction_overview.setText(tr('prediction_unavailable'))
        if hasattr(self, 'cmb_qt_lang'):
            want = self._qt_lang_code_to_disp.get(_qt_step7_ui_lang(self), 'English')
            old_block = self.cmb_qt_lang.blockSignals(True)
            try:
                self.cmb_qt_lang.setCurrentText(want)
            finally:
                self.cmb_qt_lang.blockSignals(old_block)
        try:
            if controller is not None and hasattr(controller, '_sync_basic_controls_from_runtime'):
                controller._sync_basic_controls_from_runtime()
        except Exception:
            pass
        self._qt_apply_runtime_combo()
        self._qt_apply_line_combo()
        # Refresh value labels with current language if possible.
        if hasattr(self, 'lbl_runtime_value'):
            raw = ''
            try:
                if controller is not None and getattr(controller, 'runtime', None) is not None:
                    raw = _qt_step7_runtime_mode_raw(controller.runtime.runtime_label())
            except Exception:
                raw = ''
            if not raw:
                raw = _qt_step7_runtime_mode_raw(str(self.lbl_runtime_value.text() or '').strip())
            self.lbl_runtime_value.setText(_qt_step7_runtime_mode_disp(raw, _qt_step7_ui_lang(self)))
        if hasattr(self, 'lbl_line_value'):
            raw_line = ''
            try:
                if controller is not None and getattr(controller, 'runtime', None) is not None:
                    raw_line = str(controller.runtime.current_line_preset() or '')
            except Exception:
                raw_line = ''
            if not raw_line:
                raw_line = str(self.lbl_line_value.text() or '').strip()
                raw_line = getattr(self, '_qt_line_disp_to_raw', {}).get(raw_line, raw_line)
            self.lbl_line_value.setText(getattr(self, '_qt_line_raw_to_disp', {}).get(raw_line, _qt_step7_line_disp(raw_line, _qt_step7_ui_lang(self))))
        if hasattr(self, 'lbl_event_summary'):
            text = str(self.lbl_event_summary.text() or '').strip()
            try:
                import re as _re
                m = _re.search(r'(\d+)', text)
                n = int(m.group(1)) if m else 0
            except Exception:
                n = 0
            self.lbl_event_summary.setText(tr('nearby_events', n=n))
        if hasattr(self, 'status'):
            current_msg = str(self.status.currentMessage() or '').strip()
            if current_msg:
                self.status.showMessage(self._qt_translate_status_text(current_msg))
        if after_refresh and controller is not None:
            try:
                ref = controller.runtime.get_train_ref(controller.selected_train_id) if getattr(controller, 'selected_train_id', None) is not None else None
            except Exception:
                ref = None
            if hasattr(self, 'lbl_train_detail'):
                if ref:
                    target_clock = ref.get('target_clock_s')
                    target = controller.runtime.format_sim_time(float(target_clock)) if target_clock is not None else '—'
                    self.lbl_train_detail.setText(tr(
                        'detail_train',
                        name=ref.get('name', ''),
                        km=float(ref.get('km', 0.0) or 0.0),
                        speed=float(ref.get('speed_kmh', 0.0) or 0.0),
                        state=ref.get('state', '—'),
                        slot=ref.get('slot', 'MAIN'),
                        next_station=ref.get('next_station', '—'),
                        target=target,
                    ))
                else:
                    self.lbl_train_detail.setText(tr('no_train_selected'))

    def _qt_step7_window_build_ui(self):
        _qt_step5_window_build_ui(self)
        self.qt_lang_code = 'en'
        self._qt_lang_disp_to_code = {'English': 'en', '中文': 'zh'}
        self._qt_lang_code_to_disp = {'en': 'English', 'zh': '中文'}
        _qt_step7_capture_refs(self)
        try:
            if getattr(self, '_qt_main_toolbar', None) is not None and not hasattr(self, 'cmb_qt_lang'):
                self._qt_main_toolbar.addSeparator()
                self.lbl_qt_lang = QLabel()
                self.cmb_qt_lang = QComboBox()
                self.cmb_qt_lang.addItems(['English', '中文'])
                self.cmb_qt_lang.setMinimumWidth(96)
                self._qt_main_toolbar.addWidget(self.lbl_qt_lang)
                self._qt_main_toolbar.addWidget(self.cmb_qt_lang)
                self.cmb_qt_lang.currentTextChanged.connect(self._qt_on_language_changed)
        except Exception:
            pass
        self._qt_apply_language_state()
        try:
            if hasattr(self, '_qt_step6_refresh_theme'):
                self._qt_step6_refresh_theme()
        except Exception:
            pass
        self.set_status(self.qt_tr('status_layout_initialized'))

    def _qt_controller_set_combo_items_step7(self, combo, values: List[str], current: str):
        if combo is None:
            return
        vals = [str(v) for v in (values or []) if str(v).strip()]
        old_block = combo.blockSignals(True)
        try:
            combo.clear()
            for raw in vals:
                # Runtime basic_control_options() already returns language-appropriate display text.
                # Keep the display text intact instead of running it through heuristic compact rules,
                # otherwise distinct options such as “基线：不允许越行 / 基线：按计划推断越行” collapse
                # into the same visible label “基线”.
                combo.addItem(raw, raw)
            target_index = -1
            current_raw = str(current or '')
            for i, raw in enumerate(vals):
                if raw == current_raw:
                    target_index = i
                    break
            if target_index < 0 and vals:
                target_index = 0
            if target_index >= 0:
                combo.setCurrentIndex(target_index)
            combo.setEnabled(bool(vals))
        finally:
            combo.blockSignals(old_block)

    _qt_step7_old_line_changed = QtPrototypeController.on_line_preset_changed
    def _qt_controller_on_line_changed_step7(self, preset_name: str):
        raw = getattr(self.window, '_qt_line_disp_to_raw', {}).get(str(preset_name or ''), str(preset_name or ''))
        return _qt_step7_old_line_changed(self, raw)

    _qt_step7_old_runtime_changed = QtPrototypeController.on_runtime_mode_changed
    def _qt_controller_on_runtime_mode_changed_step7(self, mode_name: str):
        raw = getattr(self.window, '_qt_runtime_disp_to_raw', {}).get(str(mode_name or ''), _qt_step7_runtime_mode_raw(mode_name))
        return _qt_step7_old_runtime_changed(self, raw)

    _qt_step7_old_refresh_ui = QtPrototypeController.refresh_ui_from_runtime
    def _qt_controller_refresh_ui_step7(self, force_table: bool = False):
        try:
            if hasattr(self, '_sync_runtime_language_to_backend'):
                self._sync_runtime_language_to_backend()
        except Exception:
            pass
        _qt_step7_old_refresh_ui(self, force_table=force_table)
        try:
            if hasattr(self.window, '_qt_apply_language_state'):
                self.window._qt_apply_language_state(controller=self, after_refresh=True)
        except Exception:
            pass

    def _qt_controller_recent_message_step7(self, text: str):
        msg = self.window._qt_translate_status_text(text) if hasattr(self.window, '_qt_translate_status_text') else str(text or '').strip()
        msg = str(msg or '').strip()
        if not msg:
            return
        self._recent_messages = [msg] + list(getattr(self, '_recent_messages', []) or [])[:9]
        if hasattr(self.window, 'lbl_message_center'):
            self.window.lbl_message_center.setText('\n'.join(list(getattr(self, '_recent_messages', []) or [])[:4]))

    def _qt_controller_load_basic_controls_step7(self):
        title = '加载 Qt 基础配置' if getattr(self.window, 'qt_lang_code', 'en') == 'zh' else 'Load Qt basic config'
        path, _ = QFileDialog.getOpenFileName(self.window, title, '', 'JSON Files (*.json)')
        if not path:
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                payload = json.load(f)
        except Exception as exc:
            msg = f'读取 Qt 基础配置失败：{exc}' if getattr(self.window, 'qt_lang_code', 'en') == 'zh' else f'Failed to read Qt basic config: {exc}'
            self._recent_message(msg)
            self.window.set_status(msg)
            return
        runtime_mode = str(payload.get('runtime_mode', '') or '').strip()
        if runtime_mode:
            target_disp = getattr(self.window, '_qt_runtime_raw_to_disp', {}).get(runtime_mode, getattr(self.window, '_qt_runtime_raw_to_disp', {}).get(_qt_step7_runtime_mode_raw(runtime_mode), runtime_mode))
            self.window.runtime_combo.setCurrentText(target_disp)
            self._switch_runtime(_qt_step7_runtime_mode_raw(runtime_mode), announce=False)
        line_preset = str(payload.get('line_preset', '') or '').strip()
        if line_preset:
            raw_line = getattr(self.window, '_qt_line_disp_to_raw', {}).get(line_preset, line_preset)
            target_disp = getattr(self.window, '_qt_line_raw_to_disp', {}).get(raw_line, _qt_step7_line_disp(raw_line, getattr(self.window, 'qt_lang_code', 'en')))
            if target_disp:
                self.window.line_combo.setCurrentText(target_disp)
                self.on_line_preset_changed(raw_line)
        speed_text = str(payload.get('speed_factor_text', '') or '').strip()
        if speed_text and speed_text in [self.window.speed_combo.itemText(i) for i in range(self.window.speed_combo.count())]:
            self.window.speed_combo.setCurrentText(speed_text)
            try:
                self.on_speed_changed(speed_text)
            except Exception:
                pass
        basic = dict(payload.get('basic_controls', {}) or {})
        for key, combo_attr in [
            ('railway_profile', 'basic_profile_combo'), ('speed_profile', 'basic_speed_profile_combo'), ('tsr', 'basic_tsr_combo'),
            ('dwell', 'basic_dwell_combo'), ('recovery_policy', 'basic_recovery_combo'), ('paper_variant', 'basic_variant_combo'),
        ]:
            combo = getattr(self.window, combo_attr, None)
            if combo is None:
                continue
            value = str(basic.get(key, '') or '').strip()
            if not value:
                continue
            matched = False
            for i in range(combo.count()):
                raw = combo.itemData(i)
                if str(raw if raw not in (None, '') else combo.itemText(i)) == value:
                    combo.setCurrentIndex(i)
                    matched = True
                    break
            if not matched:
                for i in range(combo.count()):
                    if combo.itemText(i) == value:
                        combo.setCurrentIndex(i)
                        break
        self.window.chk_auto_follow.setChecked(bool(payload.get('auto_follow', False)))
        self._apply_basic_controls()
        msg = f'已加载 Qt 基础配置：{os.path.basename(path)}' if getattr(self.window, 'qt_lang_code', 'en') == 'zh' else f'Loaded Qt basic config: {os.path.basename(path)}'
        self._recent_message(msg)
        self.window.set_status(msg)

    def _qt_controller_save_basic_controls_step7(self):
        title = '保存 Qt 基础配置' if getattr(self.window, 'qt_lang_code', 'en') == 'zh' else 'Save Qt basic config'
        path, _ = QFileDialog.getSaveFileName(self.window, title, '', 'JSON Files (*.json)')
        if not path:
            return
        line_raw = ''
        try:
            line_raw = str(self.window.line_combo.currentData() if self.window.line_combo.currentData() not in (None, '') else self.window.line_combo.currentText() or '')
            line_raw = getattr(self.window, '_qt_line_disp_to_raw', {}).get(line_raw, line_raw)
        except Exception:
            line_raw = str(getattr(self.window.line_combo, 'currentText', lambda: '')() or '')
        runtime_raw = ''
        try:
            runtime_raw = str(self.window.runtime_combo.currentData() if self.window.runtime_combo.currentData() not in (None, '') else self.window.runtime_combo.currentText() or '')
            runtime_raw = _qt_step7_runtime_mode_raw(runtime_raw)
        except Exception:
            runtime_raw = str(getattr(self.window.runtime_combo, 'currentText', lambda: '')() or '')
        payload = {
            'version': APP_VERSION,
            'runtime_mode': runtime_raw,
            'line_preset': line_raw,
            'speed_factor_text': str(self.window.speed_combo.currentText() or ''),
            'basic_controls': self._collect_basic_control_state(),
            'auto_follow': bool(self.window.chk_auto_follow.isChecked()),
        }
        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(payload, f, ensure_ascii=False, indent=2)
            msg = f'已保存 Qt 基础配置：{os.path.basename(path)}' if getattr(self.window, 'qt_lang_code', 'en') == 'zh' else f'Saved Qt basic config: {os.path.basename(path)}'
        except Exception as exc:
            msg = f'保存 Qt 基础配置失败：{exc}' if getattr(self.window, 'qt_lang_code', 'en') == 'zh' else f'Failed to save Qt basic config: {exc}'
        self._recent_message(msg)
        self.window.set_status(msg)

    def _qt_step7_window_set_status(self, text: str):
        try:
            msg = self._qt_translate_status_text(text) if hasattr(self, '_qt_translate_status_text') else str(text or '')
            self.status.showMessage(str(msg or ''))
        except Exception:
            pass

    QtSkeletonWindow.set_status = _qt_step7_window_set_status
    QtPrototypeController._set_combo_items = _qt_controller_set_combo_items_step7
    QtPrototypeController.on_line_preset_changed = _qt_controller_on_line_changed_step7
    QtPrototypeController.on_runtime_mode_changed = _qt_controller_on_runtime_mode_changed_step7
    QtPrototypeController.refresh_ui_from_runtime = _qt_controller_refresh_ui_step7
    QtPrototypeController._recent_message = _qt_controller_recent_message_step7
    QtPrototypeController._load_basic_controls = _qt_controller_load_basic_controls_step7
    QtPrototypeController._save_basic_controls = _qt_controller_save_basic_controls_step7

if PYSIDE6_AVAILABLE:
    try:
        QT_UI_I18N['en']['gb_replay_timeline'] = 'Timeline'
        QT_UI_I18N['zh']['gb_replay_timeline'] = '回放时间轴'
        QT_UI_I18N['zh']['quick_runtime_hint'] = '引擎原生是默认运行时；时刻表回放 / 原型模式主要用于对照与诊断。'
        QT_UI_I18N['zh']['time_not_loaded'] = '时间：--:--:--（未加载时刻表）'
        QT_UI_I18N['en']['time_not_loaded'] = 'Time: --:--:-- (timetable not loaded)'
    except Exception:
        pass

    def _qt_step8_line_summary_text(raw_value: str, lang: str = 'en') -> str:
        raw = str(raw_value or '').strip()
        if not raw:
            return ''
        full = _qt_step7_line_disp(raw, lang)
        if lang == 'zh':
            return str(full or raw)
        text = str(full or raw)
        text = text.replace(' stations', ' stn').replace(' station', ' stn')
        text = text.replace(': ', ' · ', 1)
        return text

    def _qt_step8_mode_text(follow_mode: bool, lang: str = 'en') -> str:
        return ('跟踪' if follow_mode else '全局') if lang == 'zh' else ('Follow' if follow_mode else 'Global')

    def _qt_step8_running_text(running: bool, lang: str = 'en') -> str:
        return ('运行中' if running else '已暂停') if lang == 'zh' else ('Running' if running else 'Paused')

    def _qt_step8_runtime_detail_text(runtime, lang: str = 'en') -> str:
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
                return f"SimulationEngine · {base} · {state_txt}"
            return '引擎原生后端 · 请先加载时刻表' if lang == 'zh' else 'SimulationEngine native backend · load timetable to run'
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

    def _qt_step8_runtime_hint_text(runtime, lang: str = 'en') -> str:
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
            return '引擎原生是默认运行时；可加载时刻表并直接驱动真实仿真。' if lang == 'zh' else 'Engine native is the default runtime. Load a timetable to drive the real simulation.'
        if label == 'Timetable replay':
            return '时刻表回放可加载 Excel，并支持时间轴跳转与事件检查。' if lang == 'zh' else 'Timetable replay can load Excel data and supports seek/event inspection.'
        if label == 'Prototype':
            return '原型模式使用内置演示数据，适合检查视图与交互。' if lang == 'zh' else 'Prototype uses built-in demo data and is useful for view/interaction checks.'
        if can_seek:
            return '当前运行时支持时间轴跳转。' if lang == 'zh' else 'The current runtime supports timeline seek.'
        return '当前运行时提示不可用。' if lang == 'zh' else 'Runtime hint unavailable.'

    def _qt_step8_translate_status_text(self, text: str) -> str:
        msg = str(text or '').strip()
        if not msg:
            return ''
        lang = _qt_step7_ui_lang(self)
        import re as _re
        exact_en = {
            '已取消列车选中': 'Selection cleared',
            '当前运行时不支持时间轴 seek': 'Current runtime does not support timeline seek',
            '已跳到回放起点': 'Jumped to replay start',
            '已跳到回放终点': 'Jumped to replay end',
            '当前没有可跳转的已选列车': 'No selected train to jump to',
            '当前运行时无法根据该列车跳转时间': 'Current runtime cannot jump by the selected train',
            'Qt 主切换版已就绪；Qt 为默认主入口，Tk 保留为兼容/备用入口。': 'Qt main-switch host is ready. Qt is the default entry and Tk remains as a compatibility fallback.',
            'Qt 基础控制台已就绪': 'Qt basic-control console is ready',
            'Qt compact-control layout initialized': 'Qt compact-control layout initialized',
            'Qt 双语主界面已初始化': 'Qt bilingual main layout initialized',
            'Qt 已是默认主入口；Tk 仍保留为兼容后备入口。': 'Qt is the default entry. Tk remains available as a compatibility fallback.',
        }
        exact_zh = {v: k for k, v in exact_en.items()}
        exact_zh.update({
            'Qt is the default entry. Tk remains available as a compatibility fallback.': 'Qt 已是默认主入口；Tk 仍保留为兼容后备入口。',
            'Qt bilingual main layout initialized': 'Qt 双语主界面已初始化',
            'Qt compact-control layout initialized': 'Qt 紧凑控制布局已初始化',
            'Qt basic-control console is ready': 'Qt 基础控制台已就绪',
            'Qt main-switch host is ready. Qt is the default entry and Tk remains as a compatibility fallback.': 'Qt 主切换版已就绪；Qt 为默认主入口，Tk 保留为兼容/备用入口。',
        })
        if lang == 'en':
            if msg in exact_en:
                return exact_en[msg]
            patterns = [
                (r'^已切换运行时：(.+)$', lambda m: f"Switched runtime: {_qt_step7_runtime_mode_disp(_qt_step7_runtime_mode_raw(m.group(1)), 'en')}"),
                (r'^线路预设已切换：(.+)$', lambda m: f"Line preset changed: {_qt_step7_line_disp(m.group(1), 'en')}"),
                (r'^仿真倍率已切换为 x([0-9.]+)$', lambda m: f"Speed factor set to x{m.group(1)}"),
                (r'^时间轴已跳转 ([+-]?\d+)s$', lambda m: f"Timeline moved {m.group(1)}s"),
                (r'^已跳转到 (.+) 的关键时刻$', lambda m: f"Jumped to a key time of {m.group(1)}"),
                (r'^已进入跟踪视角：(.+)$', lambda m: f"Entered follow view: {m.group(1)}"),
                (r'^已选中列车：(.+)$', lambda m: f"Selected train: {m.group(1)}"),
                (r'^已切换为全局视角$', lambda m: 'Switched to global view'),
                (r'^已重新适配画布范围$', lambda m: 'View refit complete'),
                (r'^已保存 Qt 基础配置：(.+)$', lambda m: f"Saved Qt basic config: {m.group(1)}"),
                (r'^已加载 Qt 基础配置：(.+)$', lambda m: f"Loaded Qt basic config: {m.group(1)}"),
                (r'^保存 Qt 基础配置失败：(.+)$', lambda m: f"Failed to save Qt basic config: {m.group(1)}"),
                (r'^读取 Qt 基础配置失败：(.+)$', lambda m: f"Failed to read Qt basic config: {m.group(1)}"),
            ]
            for pat, fn in patterns:
                m = _re.match(pat, msg)
                if m:
                    return fn(m)
            return msg
        if msg in exact_zh:
            return exact_zh[msg]
        patterns = [
            (r'^Switched runtime: (.+)$', lambda m: f"已切换运行时：{_qt_step7_runtime_mode_disp(_qt_step7_runtime_mode_raw(m.group(1)), 'zh')}"),
            (r'^Line preset changed: (.+)$', lambda m: f"线路预设已切换：{getattr(self, '_qt_line_disp_to_raw', {}).get(m.group(1), m.group(1))}"),
            (r'^Speed factor set to x([0-9.]+)$', lambda m: f"仿真倍率已切换为 x{m.group(1)}"),
            (r'^Timeline moved ([+-]?\d+)s$', lambda m: f"时间轴已跳转 {m.group(1)}s"),
            (r'^Jumped to a key time of (.+)$', lambda m: f"已跳转到 {m.group(1)} 的关键时刻"),
            (r'^Entered follow view: (.+)$', lambda m: f"已进入跟踪视角：{m.group(1)}"),
            (r'^Selected train: (.+)$', lambda m: f"已选中列车：{m.group(1)}"),
            (r'^Switched to global view$', lambda m: '已切换为全局视角'),
            (r'^View refit complete$', lambda m: '已重新适配画布范围'),
            (r'^Saved Qt basic config: (.+)$', lambda m: f"已保存 Qt 基础配置：{m.group(1)}"),
            (r'^Loaded Qt basic config: (.+)$', lambda m: f"已加载 Qt 基础配置：{m.group(1)}"),
            (r'^Failed to save Qt basic config: (.+)$', lambda m: f"保存 Qt 基础配置失败：{m.group(1)}"),
            (r'^Failed to read Qt basic config: (.+)$', lambda m: f"读取 Qt 基础配置失败：{m.group(1)}"),
        ]
        for pat, fn in patterns:
            m = _re.match(pat, msg)
            if m:
                return fn(m)
        return msg

    _qt_step8_old_apply_language_state = _qt_step7_apply_language_state
    def _qt_step8_apply_language_state(self, controller=None, after_refresh: bool = False):
        _qt_step8_old_apply_language_state(self, controller=controller, after_refresh=after_refresh)
        self._qt_translate_status_text = lambda text: _qt_step8_translate_status_text(self, text)
        lang = _qt_step7_ui_lang(self)
        if hasattr(self, 'lbl_line_value'):
            raw_line = str(self.lbl_line_value.text() or '').strip()
            raw_line = getattr(self, '_qt_line_disp_to_raw', {}).get(raw_line, raw_line)
            compact = _qt_step8_line_summary_text(raw_line, lang)
            full = getattr(self, '_qt_line_raw_to_disp', {}).get(raw_line, _qt_step7_line_disp(raw_line, lang))
            self.lbl_line_value.setWordWrap(False)
            try:
                self.lbl_line_value.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            except Exception:
                pass
            self.lbl_line_value.setText(compact)
            self.lbl_line_value.setToolTip(str(full or raw_line))
        if hasattr(self, 'lbl_runtime_detail') and controller is not None:
            self.lbl_runtime_detail.setText(_qt_step8_runtime_detail_text(controller.runtime, lang))
        if hasattr(self, 'lbl_runtime_hint') and controller is not None:
            self.lbl_runtime_hint.setText(_qt_step8_runtime_hint_text(controller.runtime, lang))
        if hasattr(self, 'gb_replay_timeline'):
            try:
                self.gb_replay_timeline.setTitle('回放时间轴' if lang == 'zh' else 'Timeline')
            except Exception:
                pass
        if after_refresh and controller is not None:
            try:
                metrics = controller.runtime.build_metrics(getattr(controller, 'selected_train_id', None))
            except Exception:
                metrics = None
            if metrics is not None:
                if hasattr(self, 'lbl_mode_value'):
                    self.lbl_mode_value.setText(_qt_step8_mode_text(bool(getattr(controller, 'follow_mode', False)), lang))
                if hasattr(self, 'lbl_running_value'):
                    self.lbl_running_value.setText(_qt_step8_running_text(bool(getattr(metrics, 'running', False)), lang))
                if hasattr(self, 'lbl_runtime_value'):
                    self.lbl_runtime_value.setText(_qt_step7_runtime_mode_disp(_qt_step7_runtime_mode_raw(controller.runtime.runtime_label()), lang))
                if hasattr(self, 'lbl_line_value'):
                    raw_line = str(getattr(metrics, 'line_preset_name', '') or '')
                    self.lbl_line_value.setText(_qt_step8_line_summary_text(raw_line, lang))
                    self.lbl_line_value.setToolTip(_qt_step7_line_disp(raw_line, lang))
        if hasattr(self, 'status'):
            msg = str(self.status.currentMessage() or '').strip()
            if msg:
                self.status.showMessage(_qt_step8_translate_status_text(self, msg))

    _qt_step8_old_render = QtPrototypeController.render
