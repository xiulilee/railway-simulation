from __future__ import annotations

import tkinter as tk


from . import core as _prev

def _merge_module(namespace):
    globals().update({k: v for k, v in namespace.items() if k not in {'__name__', '__package__', '__loader__', '__spec__', '__file__', '__cached__'}})

_merge_module(_prev.__dict__)

# Tk / Panorama legacy compatibility layer.
# 说明：Qt-only 主链已移除 Tk 启动入口；这里仅集中承载尚未完全迁出的历史 Panorama/Tk 兼容实现。


# Qt-only runtime no longer uses the old Tk canvas renderer or standalone PanoramaUI window.
# This module now keeps only the headless backend objects and backend logic mixin still required by Qt.

class _NullRenderer(RendererAdapter):
    def __init__(self):
        self.world_items = []
        self.time_text = ""
        self.hud_visible = True
        self.hud_state = None
        self._next_item_id = 1

    def world_to_screen_xy(self, camera: CameraState, xw: float, yw: float) -> Tuple[float, float]:
        return float(xw) * float(camera.view_scale) + float(camera.off_x), float(yw) * float(camera.view_scale) + float(camera.off_y)

    def clear_world(self):
        self.world_items = []

    def build_world(self, scene: SceneSnapshot, camera: CameraState):
        self.world_items = list(scene.world_items or [])

    def render_world(self, camera: CameraState):
        return None

    def render_scene(self, scene: SceneSnapshot, camera: CameraState, is_follow_view: bool = False):
        self.build_world(scene, camera)

    def set_time_text(self, text: str):
        self.time_text = str(text or "")

    def set_hud_visible(self, visible: bool):
        self.hud_visible = bool(visible)

    def render_train(self, state: TrainRenderState, camera: CameraState, is_follow_view: bool = False):
        return None

    def create_train_item(self):
        item_id = int(self._next_item_id)
        self._next_item_id += 1
        return item_id

    def set_hud_state(self, hud: Optional[HudState], visible: bool = True):
        self.hud_state = hud
        self.hud_visible = bool(visible)
        return None

    def place_hud_avoid_item(self, train_item_id: Optional[int]):
        return None

    def hit_test_train(self, x: float, y: float, train_map: Dict[int, Train]) -> HitResult:
        return HitResult(kind='empty', ref=None)

class _HeadlessVar:
    def __init__(self, value: Any = None):
        self._value = value

    def get(self):
        return self._value

    def set(self, value: Any):
        self._value = value

class _HeadlessWidget:
    def __init__(self):
        self._config: Dict[str, Any] = {}

    def config(self, **kwargs):
        self._config.update(kwargs)

    configure = config

    def pack(self, *args, **kwargs):
        return None

    def bind(self, *args, **kwargs):
        return None

    def insert(self, *args, **kwargs):
        return None

    def delete(self, *args, **kwargs):
        return None

    def see(self, *args, **kwargs):
        return None

    def add(self, *args, **kwargs):
        return None

    def tab(self, *args, **kwargs):
        return None

    def setEnabled(self, *args, **kwargs):
        return None

    def setText(self, *args, **kwargs):
        return None

    def currentText(self):
        return str(self._config.get('text', '') or '')

    def __setitem__(self, key, value):
        self._config[str(key)] = value

    def __getitem__(self, key):
        return self._config.get(str(key))

class _HeadlessMenu(_HeadlessWidget):
    def __init__(self):
        super().__init__()
        self._items: List[dict] = []

    def delete(self, *args, **kwargs):
        self._items = []

    def add_command(self, **kwargs):
        self._items.append(dict(kwargs or {}))

class _HeadlessRoot:
    def minsize(self, *args, **kwargs):
        return None

    def configure(self, *args, **kwargs):
        return None

    config = configure

    def title(self, *args, **kwargs):
        return None

    def after(self, *args, **kwargs):
        return None

    def after_idle(self, *args, **kwargs):
        return None

    def bind(self, *args, **kwargs):
        return None

    def withdraw(self):
        return None

    def destroy(self):
        return None

    def winfo_width(self):
        return 1440

    def winfo_height(self):
        return 900

    def winfo_rootx(self):
        return 0

    def winfo_rooty(self):
        return 0

class _HeadlessCanvas:
    def __init__(self, width: int = 1280, height: int = 720):
        self._width = int(width)
        self._height = int(height)
        self._next_id = 1
        self._items: Dict[int, Dict[str, Any]] = {}
        self._tags: Dict[str, set] = {}

    def pack(self, *args, **kwargs):
        return None

    def bind(self, *args, **kwargs):
        return None

    def after(self, *args, **kwargs):
        return None

    def winfo_width(self):
        return self._width

    def winfo_height(self):
        return self._height

    def _create_item(self, kind: str, coords: Tuple[Any, ...], **kwargs) -> int:
        item_id = self._next_id
        self._next_id += 1
        self._items[item_id] = {
            'kind': str(kind),
            'coords': list(coords or ()),
            'options': dict(kwargs or {}),
            'text': kwargs.get('text', ''),
        }
        return item_id

    def create_text(self, *coords, **kwargs):
        return self._create_item('text', tuple(coords), **kwargs)

    def create_line(self, *coords, **kwargs):
        return self._create_item('line', tuple(coords), **kwargs)

    def create_rectangle(self, *coords, **kwargs):
        return self._create_item('rect', tuple(coords), **kwargs)

    def create_oval(self, *coords, **kwargs):
        return self._create_item('oval', tuple(coords), **kwargs)

    def create_polygon(self, *coords, **kwargs):
        return self._create_item('poly', tuple(coords), **kwargs)

    def delete(self, target):
        if target == 'all':
            self._items.clear()
            self._tags.clear()
            return
        if isinstance(target, str):
            ids = list(self._tags.get(target, set()))
            for item_id in ids:
                self._items.pop(item_id, None)
            self._tags.pop(target, None)
            return
        try:
            item_id = int(target)
        except Exception:
            return
        self._items.pop(item_id, None)
        for ids in self._tags.values():
            ids.discard(item_id)

    def coords(self, item_id, *coords):
        try:
            item_id = int(item_id)
        except Exception:
            return []
        item = self._items.get(item_id)
        if item is None:
            return []
        if coords:
            item['coords'] = list(coords)
        return list(item.get('coords', []) or [])

    def itemconfigure(self, item_id, **kwargs):
        try:
            item_id = int(item_id)
        except Exception:
            return None
        item = self._items.get(item_id)
        if item is None:
            return None
        item.setdefault('options', {}).update(kwargs or {})
        if 'text' in kwargs:
            item['text'] = kwargs.get('text', '')
        return None

    itemconfig = itemconfigure

    def addtag_withtag(self, tag, item_id):
        tag = str(tag)
        try:
            item_id = int(item_id)
        except Exception:
            return None
        self._tags.setdefault(tag, set()).add(item_id)
        return None

    def tag_lower(self, *args, **kwargs):
        return None

    def tag_raise(self, *args, **kwargs):
        return None

    def bbox(self, item_id):
        try:
            item_id = int(item_id)
        except Exception:
            return None
        item = self._items.get(item_id)
        if item is None:
            return None
        coords = [float(v) for v in list(item.get('coords', []) or []) if isinstance(v, (int, float))]
        if not coords:
            return (0.0, 0.0, 0.0, 0.0)
        if len(coords) == 2:
            x, y = coords
            return (x - 4.0, y - 4.0, x + 4.0, y + 4.0)
        xs = coords[0::2]
        ys = coords[1::2]
        if not xs or not ys:
            return (0.0, 0.0, 0.0, 0.0)
        return (min(xs), min(ys), max(xs), max(ys))

    def find_overlapping(self, x1, y1, x2, y2):
        out: List[int] = []
        rx1, rx2 = sorted((float(x1), float(x2)))
        ry1, ry2 = sorted((float(y1), float(y2)))
        for item_id in list(self._items.keys()):
            bb = self.bbox(item_id)
            if bb is None:
                continue
            ix1, iy1, ix2, iy2 = bb
            if ix2 < rx1 or ix1 > rx2 or iy2 < ry1 or iy1 > ry2:
                continue
            out.append(int(item_id))
        return tuple(out)


class _QtBackendLogicMixin:
    def _refresh_sim_architecture_snapshots(self):
        eng = getattr(self, "engine", None)
        if eng is None:
            return
        try:
            eng.publish_snapshots()
        except Exception:
            pass

    def _rebuild_station_index(self):
        """根据 self.stations 重建线路边界与索引。"""
        if not self.stations:
            self.stations = [StationDef(station_id="A", name="A站（左）", km=0.0),
                             StationDef(station_id="B", name="B站（右）", km=5.0)]

        # 按里程排序，保证单调
        self.stations.sort(key=lambda s: float(s.km))

        self.line_start_km = float(self.stations[0].km)
        self.line_end_km = float(self.stations[-1].km)
        self.line_len_km = max(1e-9, self.line_end_km - self.line_start_km)

        # 站名/ID 到索引映射（后续多站时刻表可用）
        self.station_key_to_idx: Dict[str, int] = {}
        for i, st in enumerate(self.stations):
            self.station_key_to_idx[str(st.station_id).strip()] = i
            self.station_key_to_idx[str(st.name).strip()] = i

        # 将停站延长事件的站点键规范化为 station_id（避免后续扩站时 name/key 歧义）
        self._canonicalize_cfg_dwell_events()
        self._refresh_sim_architecture_snapshots()

    def _canonical_station_id(self, station_key: str) -> Optional[str]:
        """把 station_key（可能是 station_id 或站名）规范化为 station_id；无法映射则返回 None。"""
        k = str(station_key or "").strip()
        if not k:
            return None
        try:
            idx = getattr(self, "station_key_to_idx", {}).get(k)
        except Exception:
            idx = None
        if idx is None:
            return None
        try:
            return str(self.stations[int(idx)].station_id).strip()
        except Exception:
            return None

    def _select_primary_passing_station_id(self) -> Optional[str]:
        candidates: List[StationDef] = []
        try:
            for st in getattr(self, 'stations', []) or []:
                role = str(getattr(st, 'station_role', '') or '')
                if role == 'terminal':
                    continue
                if int(getattr(st, 'passing_tracks', 1) or 1) >= 2:
                    candidates.append(st)
            if candidates:
                candidates.sort(key=lambda s: (0 if str(getattr(s, 'passby_mode', 'none') or 'none') == 'overtake' else 1, float(getattr(s, 'km', 0.0) or 0.0)))
                return str(getattr(candidates[0], 'station_id', '') or '')
        except Exception:
            pass
        return self._select_primary_intermediate_station_id()

    def _select_primary_intermediate_station_id(self) -> Optional[str]:
        try:
            mids = [st for st in (getattr(self, 'stations', []) or []) if str(getattr(st, 'station_role', '') or '') != 'terminal']
            if mids:
                mids.sort(key=lambda s: float(getattr(s, 'km', 0.0) or 0.0))
                return str(getattr(mids[0], 'station_id', '') or '')
        except Exception:
            pass
        try:
            if len(getattr(self, 'stations', []) or []) >= 2:
                return str(getattr(self.stations[min(1, len(self.stations)-1)], 'station_id', '') or '')
        except Exception:
            pass
        return None

    def _resolve_dwell_station_key(self, station_key: str) -> str:
        key = str(station_key or '').strip()
        if key == DWELL_KEY_PRIMARY_PASSING:
            return str(self._select_primary_passing_station_id() or key)
        if key == DWELL_KEY_PRIMARY_INTERMEDIATE:
            return str(self._select_primary_intermediate_station_id() or key)
        return key

    def _canonicalize_cfg_dwell_events(self):
        """强制把 cfg.dwell_events 的 station_key 规范化为 station_id。

        说明：外部输入（预设/Excel/JSON）仍允许使用站名或 station_id，但内部逻辑与匹配一律使用 station_id。
        """
        evs_in = list(getattr(self.cfg, "dwell_events", []) or [])
        if not evs_in:
            return
        evs_out: List[DwellEvent] = []
        for ev in evs_in:
            try:
                raw_station_key = self._resolve_dwell_station_key(getattr(ev, "station_key", ""))
                sid = self._canonical_station_id(raw_station_key)
                if not sid:
                    # 无法映射：保留原值（但会导致该事件无法触发/匹配到站点）
                    sid = str(raw_station_key or "").strip()
                evs_out.append(
                    DwellEvent(
                        int(getattr(ev, "t_start_s", 0) or 0),
                        int(getattr(ev, "t_end_s", 0) or 0),
                        sid,
                        int(getattr(ev, "extra_s", 0) or 0),
                        str(getattr(ev, "reason", "") or ""),
                    )
                )
            except Exception:
                continue
        self.cfg.dwell_events = evs_out

    def _rebuild_track_geometry(self):
        """重建渲染层轨道投影器（不影响仿真内核）。"""
        try:
            self.track_geom = TrackGeometryKMPolyline(self.stations, self.km_to_world_x, self.track_y)
        except Exception:
            # 兜底：保持可运行
            self.track_geom = TrackGeometryKMPolyline(
                [StationDef(station_id="A", name="A站（左）", km=self.line_start_km, y_offset=0.0),
                 StationDef(station_id="B", name="B站（右）", km=self.line_end_km, y_offset=0.0)],
                self.km_to_world_x, self.track_y
            )

                # ---- 线路显示比例（世界坐标）----
        # 参考跨度：两站模式使用全线；多站模式默认把“倒数第二站”对齐到两站模型原终点位置，
        # 从而让末站延伸到更右侧，形成明显的视觉长度差异。
        try:
            if self.use_extended_world and len(self.stations) >= 3:
                ref_span = float(self.stations[-2].km) - float(self.stations[0].km)
            else:
                ref_span = float(self.line_len_km)
            if ref_span <= 1e-6:
                ref_span = float(self.line_len_km) if float(self.line_len_km) > 1e-6 else 5.0
        except Exception:
            ref_span = float(self.line_len_km) if float(self.line_len_km) > 1e-6 else 5.0

        self._ref_span_km = ref_span
        self._px_per_km = float(self.run_x2 - self.run_x1) / float(ref_span)

# 列车绘制长度：
# - 默认按真实车长 train_length_m（m）换算为 km；
# - 同时设置最小像素长度，避免线路很长时列车几乎不可见。
        try:
            dx_per_km = (float(self.run_x2) - float(self.run_x1)) / max(1e-9, float(self.line_len_km))
            real_len_km = float(getattr(self.cfg, "train_length_m", 200.0) or 200.0) / 1000.0
            min_px = 10.0
            min_len_km = float(min_px) / max(1e-9, dx_per_km)
            self.train_draw_len_km = max(real_len_km, min_len_km)
        except Exception:
            self.train_draw_len_km = float(getattr(self.cfg, "train_length_m", 200.0) or 200.0) / 1000.0

    def km_to_world_x(self, km: float) -> float:
        """把线路绝对里程 km 映射到世界坐标 x（不随相机）。

        - 两站模式：与原始逻辑一致（整线适配到可视宽度）
        - 多站模式（use_extended_world=True）：默认把倒数第二站对齐到原终点位置，使末站向右延伸
        """
        try:
            if getattr(self, "use_extended_world", False) and getattr(self, "_px_per_km", None):
                return self.run_x1 + (float(km) - float(self.line_start_km)) * float(self._px_per_km)
        except Exception:
            pass
        t = clamp((float(km) - self.line_start_km) / self.line_len_km, 0.0, 1.0)
        return self.run_x1 + t * (self.run_x2 - self.run_x1)

    def _train_target_station_idx(self, train: Train) -> int:
        if train.route_station_indices and 0 <= train.route_i < len(train.route_station_indices):
            idx = int(train.route_station_indices[train.route_i])
            # Pass-by: if this train is planned to pass through this station, target the next station for control/braking
            try:
                if (
                    str(getattr(train, "passby_role", "")) == "pass"
                    and bool(getattr(train, "passby_skip_stop", False))
                    and int(getattr(train, "passby_station_idx", -1)) == int(idx)
                    and (int(train.route_i) + 1) < len(train.route_station_indices)
                ):
                    return int(train.route_station_indices[int(train.route_i) + 1])
            except Exception:
                pass
            return idx
        return len(self.stations) - 1

    def _train_target_km(self, train: Train) -> float:
        idx = self._train_target_station_idx(train)
        idx = int(clamp(idx, 0, len(self.stations) - 1))
        return float(self.stations[idx].km)

    def tr(self, key: str, **kwargs) -> str:
        """Translate UI string by key, according to current language."""
        lang = "zh" if str(getattr(self, "lang_code", "en")) == "zh" else "en"
        s = (I18N.get(lang, {}) or {}).get(key)
        if s is None:
            s = (I18N.get("zh", {}) or {}).get(key, key)
        try:
            return str(s).format(**kwargs)
        except Exception:
            return str(s)

    def _text_units(self, s: str) -> int:
        """Approximate UI width units, treating CJK full-width glyphs as 2."""
        try:
            import unicodedata
            total = 0
            for ch in str(s):
                total += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
            return int(max(0, total))
        except Exception:
            return len(str(s))

    def _combo_width_for_values(self, values, min_chars: int = 10, max_chars: int = 40, padding: int = 2) -> int:
        """Return a combobox width (in text units) large enough for its longest item."""
        try:
            vals = [str(v) for v in (values or [])]
            if not vals:
                return int(min_chars)
            need = max(self._text_units(v) for v in vals) + int(padding)
            return int(max(min_chars, min(max_chars, need)))
        except Exception:
            return int(min_chars)

    def _apply_combobox_widths(self):
        """Resize comboboxes so the current language/preset texts fit more reliably."""
        try:
            if hasattr(self, "cmb_profile"):
                self.cmb_profile.config(width=self._combo_width_for_values(getattr(self, "_profile_disp_list", []), min_chars=24, max_chars=40, padding=3))
            if hasattr(self, "cmb_speed_profile"):
                self.cmb_speed_profile.config(width=self._combo_width_for_values(getattr(self, "_sp_disp_list", []), min_chars=20, max_chars=40, padding=3))
            if hasattr(self, "cmb_tsr"):
                self.cmb_tsr.config(width=self._combo_width_for_values(getattr(self, "_tsr_disp_list", []), min_chars=16, max_chars=40, padding=3))
            if hasattr(self, "cmb_dwell"):
                self.cmb_dwell.config(width=self._combo_width_for_values(getattr(self, "_dwell_disp_list", []), min_chars=16, max_chars=32, padding=3))
            if hasattr(self, "cmb_line"):
                self.cmb_line.config(width=self._combo_width_for_values(getattr(self, "_line_disp_list", []), min_chars=26, max_chars=48, padding=3))
            if hasattr(self, "cmb_scenario_template"):
                self.cmb_scenario_template.config(width=self._combo_width_for_values(getattr(self, "_scenario_template_disp_list", []), min_chars=24, max_chars=44, padding=3))
            if hasattr(self, "btn_disturbance_script_menu"):
                self.btn_disturbance_script_menu.config(width=self._combo_width_for_values(getattr(self, "_disturbance_script_disp_list", []), min_chars=24, max_chars=44, padding=3))
            if hasattr(self, "cmb_recovery_policy"):
                self.cmb_recovery_policy.config(width=self._combo_width_for_values(getattr(self, "_rp_disp_list", []), min_chars=18, max_chars=34, padding=3))
            if hasattr(self, "cmb_paper_variant"):
                self.cmb_paper_variant.config(width=self._combo_width_for_values(getattr(self, "_variant_disp_list", []), min_chars=26, max_chars=42, padding=3))
            if hasattr(self, "cmb_dist_type"):
                vals = list(getattr(self, "_dist_type_disp_list", []))
                self.cmb_dist_type.config(width=self._combo_width_for_values(vals, min_chars=16, max_chars=28, padding=2))
        except Exception:
            pass

    def _format_delay_cn(self, delay_s: int) -> str:
        """Chinese duration string for small delays/durations.

        Kept separate from `_format_delay` so Chinese UI paths used by dispatcher / pass-by
        prompts do not depend on a missing helper in headless Qt-only mode.
        """
        delay_s = int(max(0, delay_s))
        m = delay_s // 60
        s = delay_s % 60
        if m <= 0:
            return f"{s}秒"
        if s <= 0:
            return f"{m}分"
        return f"{m}分{s:02d}秒"

    def _format_delay(self, delay_s: int) -> str:
        """Localized duration string for small delays/durations."""
        delay_s = int(max(0, delay_s))
        if str(getattr(self, "lang_code", "en")) == "zh":
            return self._format_delay_cn(delay_s)
        m = delay_s // 60
        s = delay_s % 60
        if m <= 0:
            return f"{s}s"
        return f"{m}m{s:02d}s"

    def _rebuild_preset_display_maps(self):
        """Build mapping: displayed text <-> CN key for presets, so logic stays stable."""
        lang = "zh" if str(getattr(self, "lang_code", "en")) == "zh" else "en"

        def _build(kind: str, cn_keys: List[str]):
            disp_to_cn: Dict[str, str] = {}
            cn_to_disp: Dict[str, str] = {}
            disp_list: List[str] = []
            for cn in cn_keys:
                disp = cn
                if lang == "en":
                    disp = (PRESET_DISPLAY.get(kind, {}).get(cn, {}) or {}).get("en", cn)
                disp_to_cn[disp] = cn
                cn_to_disp[cn] = disp
                disp_list.append(disp)
            return disp_list, disp_to_cn, cn_to_disp

        self._profile_disp_list, self._profile_disp_to_cn, self._profile_cn_to_disp = _build(
            "profile", list(RAILWAY_PROFILE_PRESETS.keys())
        )
        self._sp_disp_list, self._sp_disp_to_cn, self._sp_cn_to_disp = _build(
            "speed_profile", list(SPEED_PROFILE_PRESETS.keys())
        )
        self._tsr_disp_list, self._tsr_disp_to_cn, self._tsr_cn_to_disp = _build(
            "tsr", list(TSR_PRESETS.keys())
        )
        self._dwell_disp_list, self._dwell_disp_to_cn, self._dwell_cn_to_disp = _build(
            "dwell", list(DWELL_PRESETS.keys())
        )
        self._line_disp_list, self._line_disp_to_cn, self._line_cn_to_disp = _build(
            "line", list(LINE_PRESET_PRESETS.keys())
        )
        self._scenario_template_disp_list, self._scenario_template_disp_to_cn, self._scenario_template_cn_to_disp = _build(
            "scenario_template", list(SCENARIO_TEMPLATE_PRESETS.keys())
        )
        self._disturbance_script_disp_list, self._disturbance_script_disp_to_cn, self._disturbance_script_cn_to_disp = _build(
            "disturbance_script", list(DISTURBANCE_SCRIPT_PRESETS.keys())
        )
        self._experiment_suite_disp_list, self._experiment_suite_disp_to_cn, self._experiment_suite_cn_to_disp = _build(
            "experiment_suite", list(EXPERIMENT_SUITE_PRESETS.keys())
        )

    def _current_line_capabilities(self) -> dict:
        stations = list(getattr(self, "stations", []) or [])
        station_count = len(stations)
        try:
            line_len_km = float(getattr(self, "line_len_km", 0.0) or 0.0)
        except Exception:
            line_len_km = 0.0
        if line_len_km <= 0.0:
            try:
                kms = [float(getattr(st, "km", 0.0) or 0.0) for st in stations]
                if kms:
                    line_len_km = max(kms) - min(kms)
            except Exception:
                line_len_km = 0.0
        has_intermediate_station = False
        has_passing_station = False
        try:
            non_terminal = [st for st in stations if str(getattr(st, "station_role", "") or "") != "terminal"]
            has_intermediate_station = len(non_terminal) >= 1 and station_count >= 3
            has_passing_station = any(
                str(getattr(st, "station_role", "") or "") != "terminal"
                and int(getattr(st, "passing_tracks", 1) or 1) >= 2
                for st in stations
            )
        except Exception:
            has_intermediate_station = station_count >= 3
            has_passing_station = False
        return {
            "station_count": int(station_count),
            "line_len_km": float(max(0.0, line_len_km)),
            "has_intermediate_station": bool(has_intermediate_station),
            "has_passing_station": bool(has_passing_station),
        }

    def _is_disturbance_script_available(self, script_cn: str) -> bool:
        preset = DISTURBANCE_SCRIPT_PRESETS.get(str(script_cn))
        if preset is None:
            return False
        caps = self._current_line_capabilities()
        if int(caps.get("station_count", 0) or 0) < int(getattr(preset, "min_station_count", 2) or 2):
            return False
        if bool(getattr(preset, "requires_intermediate_station", False)) and not bool(caps.get("has_intermediate_station", False)):
            return False
        if bool(getattr(preset, "requires_passing_station", False)) and not bool(caps.get("has_passing_station", False)):
            return False
        if float(caps.get("line_len_km", 0.0) or 0.0) + 1e-9 < float(getattr(preset, "min_line_length_km", 0.0) or 0.0):
            return False
        return True

    def _available_disturbance_script_keys(self) -> List[str]:
        return [cn for cn in list(DISTURBANCE_SCRIPT_PRESETS.keys()) if self._is_disturbance_script_available(cn)]

    def _first_available_disturbance_script_cn(self) -> str:
        available = self._available_disturbance_script_keys()
        if available:
            return str(available[0])
        return str(next(iter(DISTURBANCE_SCRIPT_PRESETS.keys()), "0. 无扰动脚本"))

    def _on_disturbance_script_menu_selected(self, script_cn: str):
        if not self._is_disturbance_script_available(script_cn):
            return
        disp = str(getattr(self, "_disturbance_script_cn_to_disp", {}).get(str(script_cn), str(script_cn)))
        if hasattr(self, "disturbance_script_var"):
            self.disturbance_script_var.set(disp)

    def _refresh_disturbance_script_selector(self, *, enforce_current: bool = True):
        default_cn = getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本")
        current_value = ""
        try:
            current_value = self.disturbance_script_var.get() if hasattr(self, "disturbance_script_var") else default_cn
        except Exception:
            current_value = default_cn
        current_cn = self._normalize_loaded_preset_cn("disturbance_script", current_value, default_cn=default_cn)
        available = set(self._available_disturbance_script_keys())
        fallback_cn = self._first_available_disturbance_script_cn()
        if enforce_current and current_cn not in available:
            current_cn = str(fallback_cn or default_cn)
            self._apply_disturbance_script_preset(current_cn)
        else:
            self._current_disturbance_script_cn = str(current_cn)
            if hasattr(self, "disturbance_script_var"):
                self.disturbance_script_var.set(str(getattr(self, "_disturbance_script_cn_to_disp", {}).get(current_cn, current_cn)))
        if hasattr(self, "disturbance_script_menu"):
            try:
                self.disturbance_script_menu.delete(0, "end")
            except Exception:
                pass
            for cn in list(DISTURBANCE_SCRIPT_PRESETS.keys()):
                disp = str(getattr(self, "_disturbance_script_cn_to_disp", {}).get(cn, cn))
                state = "normal" if cn in available else "disabled"
                self.disturbance_script_menu.add_command(
                    label=disp,
                    state=state,
                    command=(lambda key=cn: self._on_disturbance_script_menu_selected(key)),
                )
        try:
            if hasattr(self, "btn_disturbance_script_menu"):
                width = self._combo_width_for_values(list(getattr(self, "_disturbance_script_disp_list", [])), min_chars=24, max_chars=44, padding=3)
                self.btn_disturbance_script_menu.config(width=width)
        except Exception:
            pass
        self._update_disturbance_script_summary()

    def _rebuild_recovery_policy_display_maps(self):
        """Build mapping between displayed policy text and internal code (auto/advisory/none)."""
        # Display strings are localized via tr()
        disp_auto = self.tr("policy_auto")
        disp_adv = self.tr("policy_advisory")
        disp_none = self.tr("policy_none")
        self._rp_disp_to_code = {
            str(disp_auto): "auto",
            str(disp_adv): "advisory",
            str(disp_none): "none",
        }
        self._rp_code_to_disp = {v: k for k, v in self._rp_disp_to_code.items()}
        self._rp_disp_list = [disp_auto, disp_adv, disp_none]

    def _rebuild_paper_variant_display_maps(self):
        """Build display maps for paper variants (baseline / ablation / proposed), language-dependent."""
        code_to_disp = {
            "proposed_eta": self.tr("variant_proposed_eta"),
            "baseline_no_passby": self.tr("variant_baseline_no_passby"),
            "baseline_sched": self.tr("variant_baseline_sched"),
            "ablation_eta_no_score": self.tr("variant_ablation_eta_no_score"),
            "ablation_single_rear": self.tr("variant_ablation_single_rear"),
        }
        self._variant_code_to_disp = code_to_disp
        self._variant_disp_to_code = {v: k for k, v in code_to_disp.items()}
        self._variant_disp_list = [
            code_to_disp["proposed_eta"],
            code_to_disp["baseline_no_passby"],
            code_to_disp["baseline_sched"],
            code_to_disp["ablation_eta_no_score"],
            code_to_disp["ablation_single_rear"],
        ]

    def _rebuild_disturbance_type_maps(self):
        """Build mapping between displayed disturbance type text and internal code."""
        disp_speedcap = self.tr("dist_type_speedcap")
        disp_dwell = self.tr("dist_type_extradwell")
        self._dist_type_disp_to_code = {
            str(disp_speedcap): "speedcap",
            str(disp_dwell): "extradwell",
        }
        self._dist_type_code_to_disp = {v: k for k, v in self._dist_type_disp_to_code.items()}
        self._dist_type_disp_list = [disp_speedcap, disp_dwell]

    def on_railway_profile_changed(self, _e=None):
        disp = ""
        try:
            disp = str(self.railway_profile_var.get()).strip()
        except Exception:
            disp = ""
        profile_cn = str(getattr(self, "_profile_disp_to_cn", {}).get(disp, self.railway_profile_key))
        self._apply_railway_profile(profile_cn, sync_widgets=True, update_summary=True)

    def _apply_railway_profile(self, profile_cn: str, *, sync_widgets: bool = True, update_summary: bool = True):
        pf = RAILWAY_PROFILE_PRESETS.get(str(profile_cn))
        if pf is None:
            profile_cn = next(iter(RAILWAY_PROFILE_PRESETS.keys()))
            pf = RAILWAY_PROFILE_PRESETS[profile_cn]
        self.railway_profile_key = str(profile_cn)
        try:
            self.cfg.railway_profile_code = str(pf.code)
        except Exception:
            pass
        self.cfg.line_speed_limit_kmh = float(pf.line_speed_limit_kmh)
        self.cfg.min_dispatch_headway_s = int(pf.min_dispatch_headway_s)
        self.cfg.dwell_base_s = int(pf.dwell_base_s)
        self.cfg.forecast_horizon_min = int(pf.forecast_horizon_min)
        self.cfg.forecast_reset_period_s = int(pf.forecast_reset_period_s)
        self.cfg.passby_hold_max_s = int(pf.passby_hold_max_s)
        self.cfg.passby_approach_km = float(pf.passby_approach_km)
        self.cfg.passby_eta_min_saving_s = int(pf.passby_eta_min_saving_s)
        self.cfg.catchup_alpha = float(pf.catchup_alpha)
        self.cfg.catchup_late_threshold_s = int(pf.catchup_late_threshold_s)
        self.cfg.speed_restriction_lookahead_km = float(pf.speed_restriction_lookahead_km)
        self.cfg.passby_score_priority_E = float(pf.passby_score_priority_E)
        self.cfg.passby_score_priority_S = float(pf.passby_score_priority_S)
        self.cfg.passby_score_priority_L = float(pf.passby_score_priority_L)
        self._speed_limit_cache_clock_s = None
        self._speed_limit_cache_table = None
        if sync_widgets and hasattr(self, "railway_profile_var"):
            try:
                self.railway_profile_var.set(getattr(self, "_profile_cn_to_disp", {}).get(self.railway_profile_key, self.railway_profile_key))
            except Exception:
                pass
        if update_summary:
            try:
                self._update_restriction_summary()
            except Exception:
                pass
        self._refresh_sim_architecture_snapshots()

    def on_recovery_policy_changed(self, _e=None):
        disp = ""
        try:
            disp = str(self.recovery_policy_disp_var.get()).strip()
        except Exception:
            disp = ""
        code = str(getattr(self, "_rp_disp_to_code", {}).get(disp, "auto"))
        self.recovery_policy_code = code
        try:
            self._update_scenario_definition_summary()
        except Exception:
            pass
        self._refresh_sim_architecture_snapshots()

    def on_paper_variant_changed(self, _e=None):
        """Apply paper variant selection (baseline/proposed) to config."""
        disp = ""
        try:
            disp = str(self.paper_variant_disp_var.get()).strip()
        except Exception:
            disp = ""
        code = str(getattr(self, "_variant_disp_to_code", {}).get(disp, "proposed_eta") or "proposed_eta")
        self.paper_variant_code = code
        try:
            self._apply_paper_variant_to_cfg()
        except Exception:
            pass
        try:
            self._update_restriction_summary()
        except Exception:
            pass
        self._refresh_sim_architecture_snapshots()

    def _apply_paper_variant_to_cfg(self):
        """Map paper variant code to pass-by config switches.

        Make the experiment variants deterministic and comparison-friendly.
        Switching variants now resets all related pass-by knobs to a known baseline
        before applying the selected baseline / ablation overrides.
        """
        code = str(getattr(self, "paper_variant_code", "proposed_eta") or "proposed_eta").strip().lower()
        try:
            self.cfg.paper_variant = code
        except Exception:
            pass

        dv = SignallingConfig()
        self.cfg.enable_passby = bool(getattr(dv, "enable_passby", True))
        self.cfg.passby_trigger_mode = str(getattr(dv, "passby_trigger_mode", "eta"))
        self.cfg.passby_use_scoring = bool(getattr(dv, "passby_use_scoring", True))
        self.cfg.passby_multi_rear_depth = int(getattr(dv, "passby_multi_rear_depth", 3) or 3)
        self.cfg.passby_chain_priority_bonus = float(getattr(dv, "passby_chain_priority_bonus", 40.0) or 40.0)
        self.cfg.passby_score_min_improve = float(getattr(dv, "passby_score_min_improve", 20.0) or 20.0)

        if code == "baseline_no_passby":
            self.cfg.enable_passby = False
        elif code == "baseline_sched":
            self.cfg.enable_passby = True
            self.cfg.passby_trigger_mode = "sched"
            self.cfg.passby_use_scoring = False
            self.cfg.passby_multi_rear_depth = 1
            self.cfg.passby_chain_priority_bonus = 0.0
        elif code == "ablation_eta_no_score":
            self.cfg.enable_passby = True
            self.cfg.passby_trigger_mode = "eta"
            self.cfg.passby_use_scoring = False
            self.cfg.passby_multi_rear_depth = 1
            self.cfg.passby_chain_priority_bonus = 0.0
        elif code == "ablation_single_rear":
            self.cfg.enable_passby = True
            self.cfg.passby_trigger_mode = "eta"
            self.cfg.passby_use_scoring = True
            self.cfg.passby_multi_rear_depth = 1
            self.cfg.passby_chain_priority_bonus = 0.0
        else:
            self.cfg.enable_passby = True
            self.cfg.passby_trigger_mode = "eta"
            self.cfg.passby_use_scoring = True
            self.cfg.passby_multi_rear_depth = max(2, int(getattr(dv, "passby_multi_rear_depth", 3) or 3))
            self.cfg.passby_chain_priority_bonus = float(getattr(dv, "passby_chain_priority_bonus", 40.0) or 40.0)

    def _normalize_loaded_preset_cn(self, kind: str, value: Any, default_cn: str = "") -> str:
        v = str(value or "").strip()
        if not v:
            return str(default_cn or "")
        alias_map = (PRESET_CN_ALIASES.get(kind, {}) or {})
        if v in alias_map:
            return str(alias_map.get(v, v))
        valid_by_kind = {
            "profile": set(RAILWAY_PROFILE_PRESETS.keys()),
            "speed_profile": set(SPEED_PROFILE_PRESETS.keys()),
            "tsr": set(TSR_SCENARIO_PRESETS.keys()),
            "dwell": set(DWELL_SCENARIO_PRESETS.keys()),
            "line": set(LINE_PRESET_PRESETS.keys()),
            "scenario_template": set(SCENARIO_TEMPLATE_PRESETS.keys()),
            "disturbance_script": set(DISTURBANCE_SCRIPT_PRESETS.keys()),
            "experiment_suite": set(EXPERIMENT_SUITE_PRESETS.keys()),
        }.get(kind, set())
        if v in valid_by_kind:
            return v
        disp_map = {
            "profile": getattr(self, "_profile_disp_to_cn", {}),
            "speed_profile": getattr(self, "_sp_disp_to_cn", {}),
            "tsr": getattr(self, "_tsr_disp_to_cn", {}),
            "dwell": getattr(self, "_dwell_disp_to_cn", {}),
            "line": getattr(self, "_line_disp_to_cn", {}),
            "scenario_template": getattr(self, "_scenario_template_disp_to_cn", {}),
            "disturbance_script": getattr(self, "_disturbance_script_disp_to_cn", {}),
            "experiment_suite": getattr(self, "_experiment_suite_disp_to_cn", {}),
        }.get(kind, {}) or {}
        if v in disp_map:
            return str(disp_map.get(v, v))
        for cn, langs in (PRESET_DISPLAY.get(kind, {}) or {}).items():
            cand = {str(cn).strip(), str((langs or {}).get("en", "")).strip(), str((langs or {}).get("zh", "")).strip()}
            cand.update({str(k).strip() for k, vv in alias_map.items() if str(vv).strip() == str(cn).strip()})
            if v in cand:
                return str(cn)
        return str(default_cn or alias_map.get(v, v))

    def _station_def_to_dict(self, st: StationDef) -> dict:
        return {
            "station_id": str(getattr(st, "station_id", "") or ""),
            "name": str(getattr(st, "name", "") or ""),
            "km": float(getattr(st, "km", 0.0) or 0.0),
            "y_offset": float(getattr(st, "y_offset", 0.0) or 0.0),
            "passing_tracks": int(getattr(st, "passing_tracks", 0) or 0),
            "passby_mode": str(getattr(st, "passby_mode", "auto") or "auto"),
            "station_role": str(getattr(st, "station_role", "auto") or "auto"),
        }

    def _current_line_config_snapshot(self) -> dict:
        try:
            line_disp = str(self.line_preset_var.get()) if hasattr(self, "line_preset_var") else ""
        except Exception:
            line_disp = ""
        line_cn = self._normalize_loaded_preset_cn("line", line_disp, default_cn="默认：两站 5.0km")
        stations = [self._station_def_to_dict(st) for st in list(getattr(self, "stations", []) or [])]
        line_len_km = None
        try:
            line_len_km = float(getattr(self, "line_len_km", 0.0) or 0.0)
        except Exception:
            line_len_km = None
        return {
            "line_preset_cn": line_cn,
            "line_preset_display": str(getattr(self, "_line_cn_to_disp", {}).get(line_cn, line_cn)),
            "is_custom": bool(line_cn == "自定义（已导入JSON）"),
            "line_length_km": line_len_km,
            "station_count": len(stations),
            "stations": stations,
            "custom_line_json_path": str(getattr(self, "_custom_line_json_path", "") or ""),
        }

    def _disturbance_script_rules_to_payload(self, rules: Optional[List[DisturbanceScriptRule]] = None) -> List[dict]:
        out: List[dict] = []
        for r in list(rules if rules is not None else (getattr(self, "_disturbance_script_rules", []) or [])):
            try:
                out.append(r.to_payload())
            except Exception:
                continue
        return out

    def _safe_var_get(self, attr_name: str, default: Any = None) -> Any:
        obj = getattr(self, attr_name, None)
        if obj is None:
            return default
        try:
            getter = getattr(obj, "get", None)
            if callable(getter):
                return getter()
        except Exception:
            pass
        return default

    def _safe_var_str(self, attr_name: str, default: str = "") -> str:
        try:
            value = self._safe_var_get(attr_name, default)
        except Exception:
            value = default
        return str(default if value is None else value)

    def _safe_var_int(self, attr_name: str, default: int = 0) -> int:
        try:
            value = self._safe_var_get(attr_name, default)
            return int(str(value).strip() if isinstance(value, str) else value)
        except Exception:
            return int(default)

    def _safe_var_bool(self, attr_name: str, default: bool = False) -> bool:
        try:
            value = self._safe_var_get(attr_name, default)
        except Exception:
            value = default
        return bool(value)

    def _current_disturbance_script_definition(self) -> dict:
        script_cn = self._normalize_loaded_preset_cn(
            "disturbance_script",
            self._safe_var_str("disturbance_script_var", getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本")),
            default_cn=getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本"),
        )
        preset = DISTURBANCE_SCRIPT_PRESETS.get(script_cn)
        rules = self._disturbance_script_rules_to_payload()
        n_tsr = sum(1 for r in rules if str(r.get("rule_type", "")).lower() == "tsr")
        n_dwell = sum(1 for r in rules if str(r.get("rule_type", "")).lower() == "dwell")
        return {
            "schema_version": "p3.2.disturbance_script",
            "app_version": APP_VERSION,
            "updated_utc": utc_now_iso(),
            "script_key": script_cn,
            "script_display": str(getattr(self, "_disturbance_script_cn_to_disp", {}).get(script_cn, script_cn)),
            "notes": str(getattr(preset, "notes", "") or ""),
            "tags": list(getattr(preset, "tags", []) or []),
            "source_script_path": str(getattr(self, "_last_loaded_disturbance_script_path", "") or ""),
            "rule_count": len(rules),
            "tsr_rule_count": int(n_tsr),
            "dwell_rule_count": int(n_dwell),
            "rules": rules,
        }

    def _update_disturbance_script_summary(self):
        if not hasattr(self, "lbl_disturbance_script_summary"):
            return
        definition = self._current_disturbance_script_definition()
        try:
            self.lbl_disturbance_script_summary.config(text=self.tr(
                "disturbance_script_summary",
                script=str(definition.get("script_display") or definition.get("script_key") or ""),
                rules=int(definition.get("rule_count", 0) or 0),
                tsr=int(definition.get("tsr_rule_count", 0) or 0),
                dwell=int(definition.get("dwell_rule_count", 0) or 0),
            ))
        except Exception:
            pass

    def _append_disturbance_audit_row(self, row: dict):
        try:
            item = {
                "run_id": str(getattr(self, "run_id", "") or ""),
                "sim_time_s": int(row.get("sim_time_s", -1) or -1),
                "sim_time": self._format_clock(int(row.get("sim_time_s", 0) or 0)) if int(row.get("sim_time_s", -1) or -1) >= 0 else "--:--:--",
                "script_key": str(getattr(self, "_current_disturbance_script_cn", "") or ""),
                "rule_id": str(row.get("rule_id", "") or ""),
                "rule_type": str(row.get("rule_type", "") or ""),
                "action": str(row.get("action", "") or ""),
                "train_no": str(row.get("train_no", "") or ""),
                "station_key": str(row.get("station_key", "") or ""),
                "x_from_km": row.get("x_from_km", ""),
                "x_to_km": row.get("x_to_km", ""),
                "value": row.get("value", ""),
                "reason": str(row.get("reason", "") or ""),
                "note": str(row.get("note", "") or ""),
            }
            self.disturbance_audit_log.append(item)
        except Exception:
            pass

    def _apply_disturbance_script_rules(self, rules: List[DisturbanceScriptRule], *, script_cn: Optional[str] = None, source_path: Optional[str] = None):
        self._disturbance_script_rules = list(rules or [])
        self._disturbance_rule_state = {}
        self._last_loaded_disturbance_script_path = str(source_path or "")
        if script_cn:
            self._current_disturbance_script_cn = str(script_cn)
        self._speed_limit_cache_clock_s = None
        self._speed_limit_cache_table = None
        self._update_disturbance_script_summary()

    def _apply_disturbance_script_preset(self, script_cn: str):
        preset = DISTURBANCE_SCRIPT_PRESETS.get(str(script_cn))
        if preset is None or not self._is_disturbance_script_available(str(script_cn)):
            script_cn = self._first_available_disturbance_script_cn()
            preset = DISTURBANCE_SCRIPT_PRESETS.get(str(script_cn))
        if preset is None:
            return
        rules = list(getattr(preset, "rules", []) or [])
        self._apply_disturbance_script_rules(rules, script_cn=str(script_cn), source_path=None)
        if hasattr(self, "disturbance_script_var"):
            self.disturbance_script_var.set(getattr(self, "_disturbance_script_cn_to_disp", {}).get(str(script_cn), str(script_cn)))

    def _apply_disturbance_script_payload(self, payload: dict, *, source_path: Optional[str] = None):
        if not isinstance(payload, dict):
            raise ValueError("disturbance script payload must be a JSON object")
        if getattr(self, "running", False) or getattr(self, "has_started", False):
            raise RuntimeError("disturbance script can only be applied before simulation starts")
        script_cn = self._normalize_loaded_preset_cn(
            "disturbance_script",
            payload.get("script_key") or payload.get("disturbance_script_cn") or payload.get("disturbance_script") or getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本"),
            default_cn=getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本"),
        )
        rules_in = payload.get("rules", []) if isinstance(payload.get("rules", []), list) else []
        rules: List[DisturbanceScriptRule] = []
        for obj in rules_in:
            rule = DisturbanceScriptRule.from_payload(obj)
            if rule is not None:
                rules.append(rule)
        if not rules and script_cn in DISTURBANCE_SCRIPT_PRESETS:
            rules = list(getattr(DISTURBANCE_SCRIPT_PRESETS.get(script_cn), "rules", []) or [])
        self._apply_disturbance_script_rules(rules, script_cn=script_cn, source_path=source_path or payload.get("source_script_path") or "")

    def on_apply_disturbance_script_template(self):
        script_cn = self._normalize_loaded_preset_cn(
            "disturbance_script",
            self.disturbance_script_var.get() if hasattr(self, "disturbance_script_var") else getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本"),
            default_cn=getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本"),
        )
        self._apply_disturbance_script_preset(script_cn)

    def _active_script_tsr_rules(self, sim_clock_s: int) -> List[DisturbanceScriptRule]:
        out: List[DisturbanceScriptRule] = []
        for rule in list(getattr(self, "_disturbance_script_rules", []) or []):
            try:
                if str(getattr(rule, "rule_type", "") or "").lower() == "tsr" and rule.is_time_active(int(sim_clock_s)):
                    out.append(rule)
            except Exception:
                continue
        return out

    def _active_script_dwell_rules(self, sim_clock_s: int, station_key: str) -> List[DisturbanceScriptRule]:
        out: List[DisturbanceScriptRule] = []
        for rule in list(getattr(self, "_disturbance_script_rules", []) or []):
            try:
                if str(getattr(rule, "rule_type", "") or "").lower() != "dwell":
                    continue
                if rule.is_time_active(int(sim_clock_s)) and rule.matches_station(str(station_key)):
                    out.append(rule)
            except Exception:
                continue
        return out

    def _update_disturbance_script_runtime(self, sim_clock_s: int):
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._update_disturbance_script_runtime(int(sim_clock_s))
        return None

    def _write_disturbance_audit_files(self, out_dir: str, audit_rows: Optional[List[dict]] = None, script_definition: Optional[dict] = None) -> Tuple[str, str]:
        tree = self._ensure_export_tree(out_dir)
        reports_dir = tree["reports"]
        snapshots_dir = tree["snapshots"]
        rows = list(audit_rows) if audit_rows is not None else list(getattr(self, "disturbance_audit_log", []) or [])
        definition = dict(script_definition) if isinstance(script_definition, dict) else self._current_disturbance_script_definition()
        csv_path = os.path.join(reports_dir, "disturbance_audit_log.csv")
        json_path = os.path.join(snapshots_dir, "disturbance_script_snapshot.json")
        fields = list(rows[0].keys()) if rows else [
            "run_id", "sim_time_s", "sim_time", "script_key", "rule_id", "rule_type", "action", "train_no", "station_key", "x_from_km", "x_to_km", "value", "reason", "note"
        ]
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in rows:
                w.writerow(r)
        safe_write_json(json_path, definition)
        return csv_path, json_path

    def _current_scenario_definition(self) -> dict:
        template_cn = self._normalize_loaded_preset_cn(
            "scenario_template",
            self._safe_var_str("scenario_template_var", getattr(self, "_current_scenario_template_cn", "1. 基线场景")),
            default_cn=getattr(self, "_current_scenario_template_cn", "1. 基线场景"),
        )
        profile_disp = str(self.railway_profile_var.get()) if hasattr(self, "railway_profile_var") else getattr(self, "railway_profile_key", "")
        line_disp = str(self.line_preset_var.get()) if hasattr(self, "line_preset_var") else ""
        speed_disp = str(self.speed_profile_var.get()) if hasattr(self, "speed_profile_var") else ""
        tsr_disp = str(self.tsr_scenario_var.get()) if hasattr(self, "tsr_scenario_var") else ""
        dwell_disp = str(self.dwell_scenario_var.get()) if hasattr(self, "dwell_scenario_var") else ""
        disturbance_script_disp = str(self.disturbance_script_var.get()) if hasattr(self, "disturbance_script_var") else getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本")
        profile_cn = self._normalize_loaded_preset_cn("profile", profile_disp, default_cn=getattr(self, "railway_profile_key", "市域铁路优先（轻量）"))
        line_cn = self._normalize_loaded_preset_cn("line", line_disp, default_cn="默认：两站 5.0km")
        speed_cn = self._normalize_loaded_preset_cn("speed_profile", speed_disp, default_cn="默认（全线使用线路限速）")
        tsr_cn = self._normalize_loaded_preset_cn("tsr", tsr_disp, default_cn="无TSR")
        dwell_cn = self._normalize_loaded_preset_cn("dwell", dwell_disp, default_cn="无停站延长")
        disturbance_script_cn = self._normalize_loaded_preset_cn("disturbance_script", disturbance_script_disp, default_cn=getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本"))
        rp_code = str(getattr(self, "recovery_policy_code", "auto") or "auto")
        rp_disp = self._safe_var_str("recovery_policy_disp_var", rp_code)
        variant_code = str(getattr(self, "paper_variant_code", "proposed_eta") or "proposed_eta")
        variant_disp = self._safe_var_str("paper_variant_disp_var", variant_code)
        try:
            seed = int(str(self._safe_var_str("seed_var", str(int(getattr(self.cfg, "random_seed", 0) or 0)))).strip() or int(getattr(self.cfg, "random_seed", 0) or 0))
        except Exception:
            seed = int(getattr(self.cfg, "random_seed", 0) or 0)
        tpl = SCENARIO_TEMPLATE_PRESETS.get(template_cn)
        return {
            "schema_version": "p3.2.scenario_definition",
            "app_version": APP_VERSION,
            "updated_utc": utc_now_iso(),
            "template_key": template_cn,
            "template_display": str(getattr(self, "_scenario_template_cn_to_disp", {}).get(template_cn, template_cn)),
            "scenario_name": str(getattr(self, "_scenario_template_cn_to_disp", {}).get(template_cn, template_cn)),
            "railway_profile_cn": profile_cn,
            "railway_profile_display": profile_disp,
            "line_preset_cn": line_cn,
            "line_preset_display": line_disp,
            "speed_profile_preset_cn": speed_cn,
            "speed_profile_preset_display": speed_disp,
            "tsr_scenario_cn": tsr_cn,
            "tsr_scenario_display": tsr_disp,
            "dwell_scenario_cn": dwell_cn,
            "dwell_scenario_display": dwell_disp,
            "recovery_policy_code": rp_code,
            "recovery_policy_display": rp_disp,
            "forecast_enabled": self._safe_var_bool("forecast_enabled_var", False),
            "export_mc": self._safe_var_bool("export_mc_var", False),
            "export_mc_n": self._safe_var_int("export_mc_n_var", 0),
            "paper_variant_code": variant_code,
            "paper_variant_display": variant_disp,
            "random_seed": seed,
            "ui_language": str(getattr(self, "lang_code", "en") or "en"),
            "timetable_path": str(getattr(self, "timetable_path", "") or ""),
            "source_scenario_path": str(getattr(self, "_last_loaded_scenario_definition_path", "") or ""),
            "disturbance_script_cn": disturbance_script_cn,
            "disturbance_script_display": str(getattr(self, "_disturbance_script_cn_to_disp", {}).get(disturbance_script_cn, disturbance_script_cn)),
            "disturbance_script": self._current_disturbance_script_definition(),
            "line_config": self._current_line_config_snapshot(),
            "notes": str(getattr(tpl, "notes", "") or ""),
            "tags": list(getattr(tpl, "tags", []) or []),
        }

    def _build_current_scenario_context(self, *, export_async: Optional[bool] = None, export_svg: Optional[bool] = None, export_pdf: Optional[bool] = None, copy_inputs: Optional[bool] = None) -> dict:
        definition = self._current_scenario_definition()
        profile_disp = str(self.railway_profile_var.get()) if hasattr(self, "railway_profile_var") else getattr(self, "railway_profile_key", "")
        line_disp = str(self.line_preset_var.get()) if hasattr(self, "line_preset_var") else ""
        speed_disp = str(self.speed_profile_var.get()) if hasattr(self, "speed_profile_var") else ""
        tsr_disp = str(self.tsr_var.get()) if hasattr(self, "tsr_var") else ""
        dwell_disp = str(self.dwell_var.get()) if hasattr(self, "dwell_var") else ""
        if export_async is None:
            try:
                export_async = bool(self.export_async_var.get()) if hasattr(self, "export_async_var") else True
            except Exception:
                export_async = True
        if export_svg is None:
            try:
                export_svg = bool(self.export_svg_var.get()) if hasattr(self, "export_svg_var") else bool(getattr(self.cfg, "export_svg_graphs", True))
            except Exception:
                export_svg = bool(getattr(self.cfg, "export_svg_graphs", True))
        if export_pdf is None:
            try:
                export_pdf = bool(self.export_pdf_var.get()) if hasattr(self, "export_pdf_var") else bool(getattr(self.cfg, "export_pdf_graphs", True))
            except Exception:
                export_pdf = bool(getattr(self.cfg, "export_pdf_graphs", True))
        if copy_inputs is None:
            try:
                copy_inputs = bool(self.copy_inputs_var.get()) if hasattr(self, "copy_inputs_var") else bool(getattr(self.cfg, "copy_inputs_to_run_dir", False))
            except Exception:
                copy_inputs = bool(getattr(self.cfg, "copy_inputs_to_run_dir", False))
        return {
            "railway_profile": profile_disp,
            "speed_profile": speed_disp,
            "speed_profile_preset": speed_disp,
            "tsr": tsr_disp,
            "tsr_scenario": tsr_disp,
            "dwell": dwell_disp,
            "dwell_scenario": dwell_disp,
            "line": line_disp,
            "line_preset": line_disp,
            "recovery_policy": str(getattr(self, "recovery_policy_code", "") or ""),
            "forecast_enabled": self._safe_var_bool("forecast_enabled_var", False),
            "export_mc": self._safe_var_bool("export_mc_var", False),
            "export_mc_n": self._safe_var_int("export_mc_n_var", 0),
            "export_async": bool(export_async),
            "paper_variant": str(getattr(self, "paper_variant_code", "") or ""),
            "export_svg": bool(export_svg),
            "export_pdf": bool(export_pdf),
            "copy_inputs": bool(copy_inputs),
            "scenario_template": str(definition.get("template_display") or definition.get("template_key") or ""),
            "disturbance_script": str((definition.get("disturbance_script") or {}).get("script_display") or definition.get("disturbance_script_display") or ""),
            "scenario_definition": definition,
            "disturbance_script_definition": definition.get("disturbance_script", {}),
            "line_config": definition.get("line_config", {}),
        }

    def _update_scenario_definition_summary(self):
        if not hasattr(self, "lbl_scenario_definition_summary"):
            return
        try:
            template_disp = str(self.scenario_template_var.get()) if hasattr(self, "scenario_template_var") else str(getattr(self, "_current_scenario_template_cn", "1. 基线场景"))
        except Exception:
            template_disp = str(getattr(self, "_current_scenario_template_cn", "1. 基线场景"))
        try:
            policy_disp = str(self.recovery_policy_disp_var.get()) if hasattr(self, "recovery_policy_disp_var") else str(getattr(self, "recovery_policy_code", "auto"))
        except Exception:
            policy_disp = str(getattr(self, "recovery_policy_code", "auto"))
        try:
            variant_disp = str(self.paper_variant_disp_var.get()) if hasattr(self, "paper_variant_disp_var") else str(getattr(self, "paper_variant_code", "proposed_eta"))
        except Exception:
            variant_disp = str(getattr(self, "paper_variant_code", "proposed_eta"))
        forecast_on = bool(self.forecast_enabled_var.get()) if hasattr(self, "forecast_enabled_var") else False
        mc_on = bool(self.export_mc_var.get()) if hasattr(self, "export_mc_var") else False
        mc_n = int(self.export_mc_n_var.get()) if hasattr(self, "export_mc_n_var") else 0
        forecast_txt = self.tr("scenario_toggle_on") if forecast_on else self.tr("scenario_toggle_off")
        mc_txt = self.tr("scenario_toggle_on") if mc_on else self.tr("scenario_toggle_off")
        if mc_on and mc_n > 0:
            mc_txt = f"{mc_txt}({mc_n})"
        try:
            seed_txt = str(self.seed_var.get()) if hasattr(self, "seed_var") else str(int(getattr(self.cfg, "random_seed", 0) or 0))
        except Exception:
            seed_txt = str(int(getattr(self.cfg, "random_seed", 0) or 0))
        try:
            script_disp = str(self.disturbance_script_var.get()) if hasattr(self, "disturbance_script_var") else str(getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本"))
            self.lbl_scenario_definition_summary.config(text=self.tr("scenario_definition_summary", template=template_disp, script=script_disp, policy=policy_disp, forecast=forecast_txt, variant=variant_disp, mc=mc_txt, seed=seed_txt))
        except Exception:
            pass

    def _load_station_defs_from_payload(self, rows: Any) -> List[StationDef]:
        out: List[StationDef] = []
        for r in list(rows or []):
            if not isinstance(r, dict):
                continue
            sid = str(r.get("station_id") or r.get("id") or "").strip()
            name = str(r.get("name") or sid).strip()
            if not sid:
                continue
            out.append(StationDef(
                station_id=sid,
                name=name,
                km=float(r.get("km", 0.0) or 0.0),
                y_offset=float(r.get("y_offset", 0.0) or 0.0),
                passing_tracks=int(r.get("passing_tracks", 0) or 0),
                passby_mode=str(r.get("passby_mode", "auto") or "auto"),
                station_role=str(r.get("station_role", "auto") or "auto"),
            ))
        return out

    def _apply_scenario_definition_payload(self, payload: dict, *, source_path: Optional[str] = None):
        if not isinstance(payload, dict):
            raise ValueError("scenario payload must be a JSON object")
        if getattr(self, "running", False) or getattr(self, "has_started", False):
            raise RuntimeError("scenario can only be applied before simulation starts")
        template_cn = self._normalize_loaded_preset_cn("scenario_template", payload.get("template_key") or payload.get("scenario_template"), default_cn=getattr(self, "_current_scenario_template_cn", "1. 基线场景"))
        profile_cn = self._normalize_loaded_preset_cn("profile", payload.get("railway_profile_cn") or payload.get("railway_profile"), default_cn=getattr(self, "railway_profile_key", "市域铁路优先（轻量）"))
        line_cn = self._normalize_loaded_preset_cn("line", payload.get("line_preset_cn") or payload.get("line_preset") or payload.get("line"), default_cn="默认：两站 5.0km")
        speed_cn = self._normalize_loaded_preset_cn("speed_profile", payload.get("speed_profile_preset_cn") or payload.get("speed_profile_preset") or payload.get("speed_profile"), default_cn="默认（全线使用线路限速）")
        tsr_cn = self._normalize_loaded_preset_cn("tsr", payload.get("tsr_scenario_cn") or payload.get("tsr_scenario") or payload.get("tsr"), default_cn="无TSR")
        dwell_cn = self._normalize_loaded_preset_cn("dwell", payload.get("dwell_scenario_cn") or payload.get("dwell_scenario") or payload.get("dwell"), default_cn="无停站延长")
        disturbance_script_payload = payload.get("disturbance_script") if isinstance(payload.get("disturbance_script"), dict) else None
        disturbance_script_cn = self._normalize_loaded_preset_cn("disturbance_script", payload.get("disturbance_script_cn") or payload.get("disturbance_script") or getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本"), default_cn=getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本"))
        self._apply_railway_profile(profile_cn, sync_widgets=True, update_summary=False)
        line_cfg = payload.get("line_config", {}) if isinstance(payload.get("line_config", {}), dict) else {}
        custom_stations = self._load_station_defs_from_payload(line_cfg.get("stations", []))
        if custom_stations and (bool(line_cfg.get("is_custom")) or line_cn == "自定义（已导入JSON）"):
            self._custom_line_stations = self._normalize_stations(custom_stations)
            self._custom_line_json_path = str(line_cfg.get("custom_line_json_path") or source_path or "")
            line_cn = "自定义（已导入JSON）"
        if line_cn not in LINE_PRESET_PRESETS:
            line_cn = "默认：两站 5.0km"
        self._apply_line_preset(line_cn, reset_sim=True, rebuild_world=True)
        if hasattr(self, "speed_profile_var"):
            self.speed_profile_var.set(getattr(self, "_sp_cn_to_disp", {}).get(speed_cn, speed_cn))
        if hasattr(self, "tsr_var"):
            self.tsr_var.set(getattr(self, "_tsr_cn_to_disp", {}).get(tsr_cn, tsr_cn))
        if hasattr(self, "dwell_var"):
            self.dwell_var.set(getattr(self, "_dwell_cn_to_disp", {}).get(dwell_cn, dwell_cn))
        self._apply_restriction_presets()
        if disturbance_script_payload is not None:
            self._apply_disturbance_script_payload(disturbance_script_payload, source_path=source_path)
        else:
            self._apply_disturbance_script_preset(disturbance_script_cn)
        self.recovery_policy_code = str(payload.get("recovery_policy_code") or payload.get("recovery_policy") or "auto")
        if self.recovery_policy_code not in ("auto", "advisory", "none"):
            self.recovery_policy_code = "auto"
        if hasattr(self, "recovery_policy_disp_var"):
            self.recovery_policy_disp_var.set(getattr(self, "_rp_code_to_disp", {}).get(self.recovery_policy_code, self.recovery_policy_code))
        self.paper_variant_code = str(payload.get("paper_variant_code") or payload.get("paper_variant") or "proposed_eta")
        if self.paper_variant_code not in getattr(self, "_variant_code_to_disp", {}):
            self.paper_variant_code = "proposed_eta"
        if hasattr(self, "paper_variant_disp_var"):
            self.paper_variant_disp_var.set(getattr(self, "_variant_code_to_disp", {}).get(self.paper_variant_code, self.paper_variant_code))
        self._apply_paper_variant_to_cfg()
        if hasattr(self, "forecast_enabled_var"):
            self.forecast_enabled_var.set(bool(payload.get("forecast_enabled", False)))
        if hasattr(self, "export_mc_var"):
            self.export_mc_var.set(bool(payload.get("export_mc", False)))
        if hasattr(self, "export_mc_n_var"):
            self.export_mc_n_var.set(int(payload.get("export_mc_n", 0) or 0))
        try:
            seed = int(payload.get("random_seed", getattr(self.cfg, "random_seed", 0) or 0) or 0)
        except Exception:
            seed = int(getattr(self.cfg, "random_seed", 0) or 0)
        self.cfg.random_seed = seed
        self.rng = random.Random(seed)
        if hasattr(self, "seed_var"):
            self.seed_var.set(str(seed))
        self._current_scenario_template_cn = template_cn
        if hasattr(self, "scenario_template_var"):
            self.scenario_template_var.set(getattr(self, "_scenario_template_cn_to_disp", {}).get(template_cn, template_cn))
        self._last_loaded_scenario_definition_path = str(source_path or payload.get("source_scenario_path") or "")
        self.on_export_mc_toggle()
        self.on_forecast_toggle()
        self._update_restriction_summary()
        self._update_scenario_definition_summary()
        self._refresh_buttons()

    def on_apply_scenario_template(self):
        template_cn = self._normalize_loaded_preset_cn(
            "scenario_template",
            self.scenario_template_var.get() if hasattr(self, "scenario_template_var") else getattr(self, "_current_scenario_template_cn", "1. 基线场景"),
            default_cn=getattr(self, "_current_scenario_template_cn", "1. 基线场景"),
        )
        tpl = SCENARIO_TEMPLATE_PRESETS.get(template_cn)
        if tpl is None:
            return
        payload = {
            "template_key": template_cn,
            "railway_profile_cn": tpl.railway_profile,
            "line_preset_cn": tpl.line_preset,
            "speed_profile_preset_cn": tpl.speed_profile_preset,
            "tsr_scenario_cn": tpl.tsr_scenario,
            "dwell_scenario_cn": tpl.dwell_scenario,
            "recovery_policy_code": tpl.recovery_policy,
            "forecast_enabled": bool(tpl.forecast_enabled),
            "export_mc": bool(tpl.export_mc),
            "export_mc_n": int(tpl.export_mc_n),
            "paper_variant_code": str(tpl.paper_variant),
            "random_seed": int(getattr(self.cfg, "random_seed", 0) or 0),
            "disturbance_script_cn": str(getattr(tpl, "disturbance_script", "0. 无扰动脚本") or "0. 无扰动脚本"),
        }
        self._apply_scenario_definition_payload(payload)

    def on_apply_disturbance(self):
        """Apply a train-specific disturbance (speed cap / extra dwell)."""
        train_no = ""
        try:
            train_no = self._safe_var_str("dist_train_var", "").strip()
        except Exception:
            train_no = ""
        if not train_no:
            return

        # type
        disp = ""
        try:
            disp = self._safe_var_str("dist_type_disp_var", "").strip()
        except Exception:
            disp = ""
        code = str(getattr(self, "_dist_type_disp_to_code", {}).get(disp, "speedcap"))

        val_s = ""
        try:
            val_s = self._safe_var_str("dist_value_var", "").strip()
        except Exception:
            val_s = ""

        desc = ""
        applied = False

        # locate active train (if already spawned)
        tr_obj: Optional[Train] = None
        try:
            for tr in getattr(self, "trains", []) or []:
                if str(getattr(tr, "train_no", "")) == train_no:
                    tr_obj = tr
                    break
        except Exception:
            tr_obj = None

        pend = getattr(self, "_pending_disturb_by_train", {})
        if not isinstance(pend, dict):
            pend = {}
            self._pending_disturb_by_train = pend

        if code == "speedcap":
            try:
                cap = float(val_s)
            except Exception:
                cap = 0.0
            if cap <= 0:
                # treat as clear
                if tr_obj is not None:
                    try:
                        tr_obj.speed_cap_kmh = None
                    except Exception:
                        pass
                try:
                    if train_no in pend and isinstance(pend.get(train_no), dict):
                        pend[train_no].pop("speed_cap_kmh", None)
                except Exception:
                    pass
                desc = "speed cap cleared" if str(getattr(self, "lang_code", "en")) != "zh" else "已清除限速降级"
                applied = True
            else:
                if tr_obj is not None:
                    try:
                        tr_obj.speed_cap_kmh = float(cap)
                    except Exception:
                        pass
                pend.setdefault(train_no, {})
                try:
                    pend[train_no]["speed_cap_kmh"] = float(cap)
                except Exception:
                    pass
                desc = f"speed cap={cap:.0f} km/h" if str(getattr(self, "lang_code", "en")) != "zh" else f"限速降级={cap:.0f} km/h"
                applied = True

        elif code == "extradwell":
            try:
                extra = int(float(val_s))
            except Exception:
                extra = 0
            if extra <= 0:
                # clear
                if tr_obj is not None:
                    try:
                        tr_obj.extra_dwell_pending_s = 0
                        tr_obj.extra_dwell_station_idx = -1
                    except Exception:
                        pass
                pend.setdefault(train_no, {})
                try:
                    pend[train_no]["extra_dwell_pending_s"] = 0
                    pend[train_no]["extra_dwell_station_idx"] = -1
                except Exception:
                    pass
                desc = "extra dwell cleared" if str(getattr(self, "lang_code", "en")) != "zh" else "已清除异常长停"
                applied = True
            else:
                # active train: if currently DWELL, extend immediately; else set pending for next DWELL
                if tr_obj is not None and str(getattr(tr_obj, "state", "")) == "DWELL":
                    try:
                        tr_obj.dwell_end_clock_s = int(tr_obj.dwell_end_clock_s) + int(extra)
                        tr_obj.dwell_extra_s = int(getattr(tr_obj, "dwell_extra_s", 0) or 0) + int(extra)
                        # record for report (best-effort)
                        si = int(getattr(tr_obj, "dwell_stop_i", -1))
                        if tr_obj.dwell_extra_by_stop_s and 0 <= si < len(tr_obj.dwell_extra_by_stop_s):
                            tr_obj.dwell_extra_by_stop_s[si] = int(getattr(tr_obj, "dwell_extra_by_stop_s", [0])[si] or 0) + int(extra)
                    except Exception:
                        pass
                    desc = f"extra dwell +{extra}s (now)" if str(getattr(self, "lang_code", "en")) != "zh" else f"异常长停 +{extra}秒（立即生效）"
                    applied = True
                else:
                    if tr_obj is not None:
                        try:
                            tr_obj.extra_dwell_pending_s = int(extra)
                            tr_obj.extra_dwell_station_idx = -1
                        except Exception:
                            pass
                    pend.setdefault(train_no, {})
                    try:
                        pend[train_no]["extra_dwell_pending_s"] = int(extra)
                        pend[train_no]["extra_dwell_station_idx"] = -1
                    except Exception:
                        pass
                    desc = f"extra dwell +{extra}s (next stop)" if str(getattr(self, "lang_code", "en")) != "zh" else f"异常长停 +{extra}秒（下一站）"
                    applied = True

        if applied:
            try:
                self._append_log_line(self.tr("msg_dist_applied", train_no=train_no, desc=str(desc)))
            except Exception:
                pass

    def on_clear_disturbance(self):
        """Clear train-specific disturbances."""
        train_no = ""
        try:
            train_no = self._safe_var_str("dist_train_var", "").strip()
        except Exception:
            train_no = ""
        if not train_no:
            return

        # active train
        try:
            for tr in getattr(self, "trains", []) or []:
                if str(getattr(tr, "train_no", "")) == train_no:
                    try:
                        tr.speed_cap_kmh = None
                        tr.extra_dwell_pending_s = 0
                        tr.extra_dwell_station_idx = -1
                    except Exception:
                        pass
        except Exception:
            pass

        try:
            pend = getattr(self, "_pending_disturb_by_train", {})
            if isinstance(pend, dict):
                pend.pop(train_no, None)
        except Exception:
            pass

        try:
            self._append_log_line(self.tr("msg_dist_cleared", train_no=train_no))
        except Exception:
            pass

    def _preset_cn_from_display(self, kind: str, disp_value: str) -> str:
        """Convert displayed preset string to internal CN key (fallback: itself)."""
        disp_value = str(disp_value or "")
        m = {
            "profile": getattr(self, "_profile_disp_to_cn", None),
            "speed_profile": getattr(self, "_sp_disp_to_cn", None),
            "tsr": getattr(self, "_tsr_disp_to_cn", None),
            "dwell": getattr(self, "_dwell_disp_to_cn", None),
            "line": getattr(self, "_line_disp_to_cn", None),
            "scenario_template": getattr(self, "_scenario_template_disp_to_cn", None),
            "disturbance_script": getattr(self, "_disturbance_script_disp_to_cn", None),
            "experiment_suite": getattr(self, "_experiment_suite_disp_to_cn", None),
        }.get(kind)
        if isinstance(m, dict):
            return str(m.get(disp_value, disp_value))
        return disp_value

    def on_language_changed(self, _e=None):
        disp = ""
        try:
            disp = str(self.lang_disp_var.get()).strip()
        except Exception:
            disp = ""
        code = str(getattr(self, "_lang_disp_to_code", {}).get(disp, "en"))
        self.set_language(code)

    def set_language(self, lang_code: str):
        """Switch UI language (en/zh) and refresh all visible UI strings."""
        lang_code = "zh" if str(lang_code) == "zh" else "en"
        old_lang = "zh" if str(getattr(self, "lang_code", "en")) == "zh" else "en"
        if lang_code == old_lang:
            return

        # Preserve current preset selections in CN keys
        profile_cn = self._preset_cn_from_display("profile", self._safe_var_str("railway_profile_var", getattr(self, "railway_profile_key", "")))
        sp_cn = self._preset_cn_from_display("speed_profile", self._safe_var_str("speed_profile_var", ""))
        tsr_cn = self._preset_cn_from_display("tsr", self._safe_var_str("tsr_var", ""))
        dwell_cn = self._preset_cn_from_display("dwell", self._safe_var_str("dwell_var", ""))
        line_cn = self._preset_cn_from_display("line", self._safe_var_str("line_preset_var", ""))
        template_cn = self._preset_cn_from_display("scenario_template", self._safe_var_str("scenario_template_var", getattr(self, "_current_scenario_template_cn", "1. 基线场景")))
        disturbance_script_cn = self._preset_cn_from_display("disturbance_script", self._safe_var_str("disturbance_script_var", getattr(self, "_current_disturbance_script_cn", "0. 无扰动脚本")))
        experiment_suite_cn = self._preset_cn_from_display("experiment_suite", self._safe_var_str("experiment_suite_var", getattr(self, "_current_experiment_suite_cn", "1. 策略对比实验")))
        # Preserve paper variant selection
        variant_code = str(getattr(self, "paper_variant_code", "proposed_eta") or "proposed_eta")
        try:
            if hasattr(self, "paper_variant_disp_var"):
                vdisp = str(self.paper_variant_disp_var.get()).strip()
                variant_code = str(getattr(self, "_variant_disp_to_code", {}).get(vdisp, variant_code))
        except Exception:
            pass

        self.lang_code = lang_code
        try:
            self.root.title(self.tr("app_title"))
        except Exception:
            pass

        self._rebuild_preset_display_maps()

        # Rebuild recovery policy display maps for new language
        try:
            self._rebuild_recovery_policy_display_maps()
        except Exception:
            pass
        try:
            self._rebuild_paper_variant_display_maps()
        except Exception:
            pass

        try:
            self.lang_disp_var.set(self._lang_code_to_disp.get(self.lang_code, "English"))
        except Exception:
            pass

        self._apply_language_to_widgets()

        try:
            if hasattr(self, "cmb_recovery_policy"):
                self.cmb_recovery_policy["values"] = list(getattr(self, "_rp_disp_list", []))
                self.recovery_policy_disp_var.set(self._rp_code_to_disp.get(getattr(self, "recovery_policy_code", "auto"), self.tr("policy_auto")))
        except Exception:
            pass

        try:
            if hasattr(self, "cmb_profile"):
                self.cmb_profile["values"] = list(self._profile_disp_list)
                self.railway_profile_var.set(self._profile_cn_to_disp.get(profile_cn, profile_cn))
            if hasattr(self, "cmb_speed_profile"):
                self.cmb_speed_profile["values"] = list(self._sp_disp_list)
                self.speed_profile_var.set(self._sp_cn_to_disp.get(sp_cn, sp_cn))
            if hasattr(self, "cmb_tsr"):
                self.cmb_tsr["values"] = list(self._tsr_disp_list)
                self.tsr_var.set(self._tsr_cn_to_disp.get(tsr_cn, tsr_cn))
            if hasattr(self, "cmb_dwell"):
                self.cmb_dwell["values"] = list(self._dwell_disp_list)
                self.dwell_var.set(self._dwell_cn_to_disp.get(dwell_cn, dwell_cn))
            if hasattr(self, "cmb_line"):
                self.cmb_line["values"] = list(self._line_disp_list)
                self.line_preset_var.set(self._line_cn_to_disp.get(line_cn, line_cn))
            if hasattr(self, "cmb_scenario_template"):
                self.cmb_scenario_template["values"] = list(self._scenario_template_disp_list)
                self.scenario_template_var.set(self._scenario_template_cn_to_disp.get(template_cn, template_cn))
            if hasattr(self, "disturbance_script_var"):
                self.disturbance_script_var.set(self._disturbance_script_cn_to_disp.get(disturbance_script_cn, disturbance_script_cn))
                self._refresh_disturbance_script_selector(enforce_current=False)
        except Exception:
            pass

        try:
            self._apply_combobox_widths()
        except Exception:
            pass
        try:
            self.railway_profile_key = str(profile_cn or getattr(self, "railway_profile_key", ""))
        except Exception:
            pass

        # Update paper variant dropdown after language switch
        try:
            if hasattr(self, "cmb_paper_variant"):
                self.cmb_paper_variant["values"] = list(getattr(self, "_variant_disp_list", []))
                self.paper_variant_code = str(variant_code)
                self.paper_variant_disp_var.set(getattr(self, "_variant_code_to_disp", {}).get(self.paper_variant_code, (getattr(self, "_variant_disp_list", [""])[0])))
        except Exception:
            pass

        try:
            self._apply_combobox_widths()
        except Exception:
            pass

        try:
            self._update_restriction_summary()
        except Exception:
            pass
        try:
            self._refresh_buttons()
        except Exception:
            pass

        # Refresh canvas time label
        try:
            sc = getattr(self, "_last_sim_clock_s", None)
            if sc is None or self.sim_start_clock_s is None:
                self._set_time_label_text(self.tr("time_not_loaded"))
            else:
                self._set_time_label_text(self.tr("time_value", clock=self._format_clock(int(sc))))
        except Exception:
            pass

        # Refresh HUD (follow view)
        try:
            self.update_info_box()
        except Exception:
            pass

    def _apply_language_to_widgets(self):
        """Update static widget texts after language switch."""
        try:
            self.btn_load.config(text=self.tr("btn_load_timetable"))
        except Exception:
            pass
        try:
            self.btn_start.config(text=self.tr("btn_start"))
        except Exception:
            pass
        try:
            if getattr(self, "running", False):
                self.btn_pause.config(text=self.tr("btn_pause"))
            else:
                self.btn_pause.config(text=self.tr("btn_resume") if getattr(self, "has_started", False) else self.tr("btn_pause"))
        except Exception:
            pass
        try:
            self.btn_reset.config(text=self.tr("btn_reset"))
        except Exception:
            pass

        try:
            self.lbl_plot_train.config(text=self.tr("label_plot_train"))
        except Exception:
            pass
        try:
            self.btn_plot.config(text=self.tr("btn_plot_speed"))
        except Exception:
            pass
        try:
            self.btn_export.config(text=self.tr("btn_export_csv"))
        except Exception:
            pass
        try:
            self.btn_export_kpi.config(text=self.tr("btn_export_kpi"))
        except Exception:
            pass
        try:
            self.btn_view_kpi.config(text=self.tr("btn_view_kpi"))
        except Exception:
            pass

        try:
            self.chk_forecast.config(text=self.tr("chk_forecast"))
        except Exception:
            pass
        try:
            self.btn_export_forecast.config(text=self.tr("btn_export_forecast"))
        except Exception:
            pass
        try:
            self.chk_export_mc.config(text=self.tr("chk_export_mc"))
        except Exception:
            pass
        try:
            self.lbl_mc_samples.config(text=self.tr("label_mc_samples"))
        except Exception:
            pass
        try:
            self.lbl_time_scale.config(text=self.tr("label_time_scale"))
        except Exception:
            pass
        try:
            self.lbl_seed.config(text=self.tr("label_seed"))
        except Exception:
            pass
        try:
            if hasattr(self, "lbl_prediction_train_summary"):
                self.lbl_prediction_train_summary.config(text=f"{self.tr('prediction_train_label')}: {self.tr('prediction_summary_none')}")
            if hasattr(self, "lbl_prediction_station_summary"):
                self.lbl_prediction_station_summary.config(text=f"{self.tr('prediction_station_label')}: {self.tr('prediction_summary_none')}")
            if hasattr(self, "lbl_prediction_point_summary"):
                self.lbl_prediction_point_summary.config(text=f"{self.tr('prediction_point_label')}: {self.tr('prediction_summary_none')}")
            if hasattr(self, "lbl_prediction_overview"):
                self.lbl_prediction_overview.config(text=f"{self.tr('prediction_overview_label')}: {self.tr('prediction_overview_none')}")
            self._refresh_prediction_summary_labels()
        except Exception:
            pass

        try:
            if hasattr(self, "lbl_recovery_policy"):
                self.lbl_recovery_policy.config(text=self.tr("label_recovery_policy"))
        except Exception:
            pass
        try:
            if hasattr(self, "lbl_paper_variant"):
                self.lbl_paper_variant.config(text=self.tr("label_paper_variant"))
        except Exception:
            pass
        try:
            if hasattr(self, "chk_export_async"):
                self.chk_export_async.config(text=self.tr("chk_export_async"))
        except Exception:
            pass
        try:
            if hasattr(self, "chk_export_svg"):
                self.chk_export_svg.config(text=self.tr("chk_export_svg"))
        except Exception:
            pass
        try:
            if hasattr(self, "chk_export_pdf"):
                self.chk_export_pdf.config(text=self.tr("chk_export_pdf"))
        except Exception:
            pass
        try:
            if hasattr(self, "chk_copy_inputs"):
                self.chk_copy_inputs.config(text=self.tr("chk_copy_inputs"))
        except Exception:
            pass
        try:
            if hasattr(self, "btn_export_run_graph"):
                self.btn_export_run_graph.config(text=self.tr("btn_export_run_graph"))
        except Exception:
            pass
        try:
            if hasattr(self, "btn_build_experiment_summary"):
                self.btn_build_experiment_summary.config(text=self.tr("btn_build_experiment_summary"))
        except Exception:
            pass
        try:
            if hasattr(self, "frm_experiment_batch"):
                self.frm_experiment_batch.config(text=self.tr("group_experiment_batch"))
            if hasattr(self, "lbl_experiment_suite"):
                self.lbl_experiment_suite.config(text=self.tr("label_experiment_suite"))
            if hasattr(self, "btn_run_experiment_batch"):
                self.btn_run_experiment_batch.config(text=self.tr("btn_run_experiment_batch"))
            if hasattr(self, "cmb_experiment_suite"):
                self.cmb_experiment_suite.config(values=list(getattr(self, "_experiment_suite_disp_list", [])), width=self._combo_width_for_values(list(getattr(self, "_experiment_suite_disp_list", [])), min_chars=24, max_chars=42, padding=3))
            self._update_experiment_suite_summary()
        except Exception:
            pass

        try:
            if hasattr(self, "lbl_railway_profile"):
                self.lbl_railway_profile.config(text=self.tr("label_railway_profile"))
        except Exception:
            pass
        try:
            self.lbl_speed_profile.config(text=self.tr("label_speed_profile"))
        except Exception:
            pass
        try:
            self.lbl_tsr.config(text=self.tr("label_tsr"))
        except Exception:
            pass
        try:
            self.lbl_dwell.config(text=self.tr("label_dwell"))
        except Exception:
            pass
        try:
            self.lbl_line_preset.config(text=self.tr("label_line_preset"))
        except Exception:
            pass
        try:
            self.btn_load_line_json.config(text=self.tr("btn_import_line_json"))
        except Exception:
            pass
        try:
            if hasattr(self, "lbl_scenario_template"):
                self.lbl_scenario_template.config(text=self.tr("label_scenario_template"))
            if hasattr(self, "btn_apply_template"):
                self.btn_apply_template.config(text=self.tr("btn_apply_template"))
            if hasattr(self, "btn_export_scenario_def"):
                self.btn_export_scenario_def.config(text=self.tr("btn_export_scenario_def"))
            if hasattr(self, "btn_import_scenario_def"):
                self.btn_import_scenario_def.config(text=self.tr("btn_import_scenario_def"))
            self._update_scenario_definition_summary()
        except Exception:
            pass

        try:
            if getattr(self, "timetable_loaded", False) and getattr(self, "timetable_path", None):
                base = os.path.basename(str(self.timetable_path))
                n = len(getattr(self, "plans", []) or [])
                shifted = sum(1 for p in (getattr(self, "plans", []) or []) if int(getattr(p, "dep_actual_s", 0) or 0) != int(getattr(p, "dep_sched_s", 0) or 0))
                self.lbl_file.config(text=self.tr("status_loaded", base=base, n=n, shifted=shifted))
            else:
                self.lbl_file.config(text=self.tr("status_not_loaded"))
        except Exception:
            pass

        try:
            self.lbl_lang.config(text=self.tr("ui_language"))
        except Exception:
            pass

        # Disturbance widgets
        try:
            self.lbl_disturbance.config(text=self.tr("label_disturbance"))
            if hasattr(self, "lbl_disturbance_script"):
                self.lbl_disturbance_script.config(text=self.tr("label_disturbance_script"))
            if hasattr(self, "btn_apply_disturbance_script"):
                self.btn_apply_disturbance_script.config(text=self.tr("btn_apply_disturbance_script"))
            if hasattr(self, "btn_export_disturbance_script"):
                self.btn_export_disturbance_script.config(text=self.tr("btn_export_disturbance_script"))
            if hasattr(self, "btn_import_disturbance_script"):
                self.btn_import_disturbance_script.config(text=self.tr("btn_import_disturbance_script"))
            self._update_disturbance_script_summary()
        except Exception:
            pass
        try:
            self.lbl_dist_train.config(text=self.tr("dist_train"))
        except Exception:
            pass
        try:
            self.lbl_dist_type.config(text=self.tr("dist_type"))
        except Exception:
            pass
        try:
            if hasattr(self, "btn_dist_apply"):
                self.btn_dist_apply.config(text=self.tr("btn_dist_apply"))
            if hasattr(self, "btn_dist_clear"):
                self.btn_dist_clear.config(text=self.tr("btn_dist_clear"))
        except Exception:
            pass
        try:
            self._rebuild_disturbance_type_maps()
            if hasattr(self, "cmb_dist_type"):
                cur_disp = self._safe_var_str("dist_type_disp_var", "")
                code = str(getattr(self, "_dist_type_disp_to_code", {}).get(cur_disp, "speedcap"))
                self.cmb_dist_type["values"] = list(getattr(self, "_dist_type_disp_list", []))
                self.dist_type_disp_var.set(self._dist_type_code_to_disp.get(code, self.tr("dist_type_speedcap")))
        except Exception:
            pass
        # Advanced panel widgets / groups
        try:
            if hasattr(self, "btn_advanced"):
                self.btn_advanced.config(
                    text=self.tr("btn_advanced_hide") if getattr(self, "_advanced_visible", False) else self.tr("btn_advanced_show")
                )
        except Exception:
            pass
        try:
            if hasattr(self, "frm_adv_scenario"):
                self.frm_adv_scenario.config(text=self.tr("group_scenario"))
            if hasattr(self, "frm_scenario_template"):
                self.frm_scenario_template.config(text=self.tr("group_scenario_template"))
            if hasattr(self, "frm_scenario_base"):
                self.frm_scenario_base.config(text=self.tr("group_scenario_base"))
            if hasattr(self, "frm_scenario_limits"):
                self.frm_scenario_limits.config(text=self.tr("group_scenario_limits"))
            if hasattr(self, "frm_scenario_summary"):
                self.frm_scenario_summary.config(text=self.tr("group_scenario_summary"))
            if hasattr(self, "frm_adv_recovery"):
                self.frm_adv_recovery.config(text=self.tr("group_recovery"))
            if hasattr(self, "frm_recovery_strategy"):
                self.frm_recovery_strategy.config(text=self.tr("group_recovery_strategy"))
            if hasattr(self, "frm_recovery_forecast"):
                self.frm_recovery_forecast.config(text=self.tr("group_recovery_forecast"))
            if hasattr(self, "frm_adv_reports"):
                self.frm_adv_reports.config(text=self.tr("group_reports"))
            if hasattr(self, "frm_reports_plot"):
                self.frm_reports_plot.config(text=self.tr("group_reports_plot"))
            if hasattr(self, "frm_reports_export"):
                self.frm_reports_export.config(text=self.tr("group_reports_export"))
            if hasattr(self, "frm_reports_options"):
                self.frm_reports_options.config(text=self.tr("group_reports_options"))
            if hasattr(self, "frm_adv_disturbance"):
                self.frm_adv_disturbance.config(text=self.tr("group_disturbance"))
            if hasattr(self, "frm_disturbance_script"):
                self.frm_disturbance_script.config(text=self.tr("group_disturbance_script"))
            if hasattr(self, "frm_disturbance_control"):
                self.frm_disturbance_control.config(text=self.tr("group_disturbance_control"))
            if hasattr(self, "lbl_pan_hint"):
                self.lbl_pan_hint.config(text=self.tr("msg_pan_hint"))
            if hasattr(self, "advanced_notebook"):
                if hasattr(self, "tab_scenario"):
                    self.advanced_notebook.tab(self.tab_scenario, text=self.tr("tab_scenario"))
                if hasattr(self, "tab_recovery"):
                    self.advanced_notebook.tab(self.tab_recovery, text=self.tr("tab_recovery"))
                if hasattr(self, "tab_reports"):
                    self.advanced_notebook.tab(self.tab_reports, text=self.tr("tab_reports"))
                if hasattr(self, "tab_disturbance"):
                    self.advanced_notebook.tab(self.tab_disturbance, text=self.tr("tab_disturbance"))
        except Exception:
            pass
        try:
            if hasattr(self, "btn_export_run_graph"):
                self.btn_export_run_graph.config(text=self.tr("btn_export_run_graph"))
        except Exception:
            pass

    def _center_panorama_view(self, force: bool = False):
        if self.is_follow_view:
            return
        if (not force) and bool(getattr(self, "_user_has_panned", False)):
            return
        try:
            pts = list(getattr(self, "track_geom", None).polyline_points() or [])
        except Exception:
            pts = []
        if len(pts) < 2:
            pts = [(self.run_x1, self.track_y), (self.run_x2, self.track_y)]

        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        pad_x = 80.0
        pad_y_top = 90.0
        pad_y_bottom = 120.0
        x_mid = (min(xs) + max(xs)) * 0.5
        y_mid = (min(ys) + max(ys) + pad_y_bottom - pad_y_top) * 0.5

        screen_w = max(980, int(self.canvas.winfo_width() or self.world_w))
        screen_h = max(520, int(self.canvas.winfo_height() or 520))
        self.view_scale = 1.0
        self.off_x = screen_w * 0.5 - x_mid * self.view_scale
        self.off_y = screen_h * 0.50 - y_mid * self.view_scale
        try:
            self.render_world()
        except Exception:
            pass

    def _update_restriction_summary(self):
        """更新 UI 上对当前限速/TSR 方案的摘要显示。"""
        try:
            sp_disp = self.speed_profile_var.get()
        except Exception:
            sp_disp = ""
        try:
            tsr_disp = self.tsr_scenario_var.get()
        except Exception:
            tsr_disp = ""
        try:
            dwell_disp = self.dwell_scenario_var.get()
        except Exception:
            dwell_disp = ""

        if hasattr(self, "lbl_restrict_summary"):
            try:
                line_disp = self.line_preset_var.get()
            except Exception:
                line_disp = ""
            st_n = len(getattr(self, "stations", []) or [])
            line_len = getattr(self, "line_len_km", None)
            if isinstance(line_len, (int, float)):
                line_part = self.tr("summary_line_with_len", name=line_disp, st_n=st_n, len_km=float(line_len))
            else:
                line_part = self.tr("summary_line_no_len", name=line_disp, st_n=st_n)

            try:
                profile_disp = self.railway_profile_var.get() if hasattr(self, "railway_profile_var") else getattr(self, "railway_profile_key", "")
            except Exception:
                profile_disp = getattr(self, "railway_profile_key", "")
            self.lbl_restrict_summary.config(
                text=self.tr("summary_template", profile=profile_disp, line_part=line_part, sp=sp_disp, tsr=tsr_disp, dwell=dwell_disp)
            )
        try:
            self._update_scenario_definition_summary()
        except Exception:
            pass

    def _make_speed_profile_depart_arrive(self) -> List["SpeedSegment"]:
        """生成“出站/进站限速”分段限速，并覆盖所有车站（含中间站）。

        口径：按相邻站区间（i -> i+1）自动生成三段：
        - 出站段（靠近站 i）：50 km/h，默认长度 0.6 km
        - 区间段：线路限速（cfg.line_speed_limit_kmh）
        - 进站段（靠近站 i+1）：60 km/h，默认长度 1.2 km

        对于中间站：它既是前一区间的“进站端”，也是后一区间的“出站端”，因此自然具备进/出站限速带。

        边界处理：若区间距离 L < d + a，则按比例缩放 d、a，避免段落重叠；若 L 极短则退化为单段限速。
        """
        v_line = float(getattr(self.cfg, "line_speed_limit_kmh", 120.0) or 120.0)
        v_depart = 50.0
        v_arrive = 60.0
        d0 = 0.60  # km
        a0 = 1.20  # km

        st = getattr(self, "stations", None) or []
        if len(st) < 2:
            return []

        segs: List[SpeedSegment] = []
        # 保证按里程升序
        st_sorted = sorted(st, key=lambda s: float(getattr(s, "km", 0.0)))

        for i in range(len(st_sorted) - 1):
            s0 = st_sorted[i]
            s1 = st_sorted[i + 1]
            try:
                x0 = float(s0.km)
                x1 = float(s1.km)
            except Exception:
                continue
            if x1 <= x0 + 1e-9:
                continue
            L = x1 - x0

            d = d0
            a = a0
            if d + a > L:
                # 缩放并留一点点中间裕度
                scale = max(0.0, (L / (d + a)) * 0.98)
                d *= scale
                a *= scale

            sid0 = str(getattr(s0, "station_id", "") or getattr(s0, "name", "") or f"S{i}")
            sid1 = str(getattr(s1, "station_id", "") or getattr(s1, "name", "") or f"S{i+1}")

            xm0 = x0 + d
            xm1 = x1 - a

            # 若区间极短，直接用线路限速（或取更保守的进出站限速）
            if xm0 >= xm1 - 1e-6:
                # 取更保守的限速（较低值）
                v_safe = min(v_depart, v_arrive, v_line)
                segs.append(SpeedSegment(x0, x1, v_safe, f"{sid0}-{sid1}短区间"))
                continue

            if d > 1e-6:
                segs.append(SpeedSegment(x0, xm0, v_depart, f"{sid0}站出站限速"))
            if xm1 - xm0 > 1e-6:
                segs.append(SpeedSegment(xm0, xm1, v_line, f"{sid0}-{sid1}区间"))
            if a > 1e-6:
                segs.append(SpeedSegment(xm1, x1, v_arrive, f"{sid1}站进站限速"))

        # 合并可能的相邻同速段，减少段数（便于性能与可读性）
        merged: List[SpeedSegment] = []
        for s in segs:
            if not merged:
                merged.append(s)
                continue
            prev = merged[-1]
            if abs(prev.v_limit_kmh - s.v_limit_kmh) < 1e-9 and abs(prev.x_to_km - s.x_from_km) < 1e-9:
                merged[-1] = SpeedSegment(prev.x_from_km, s.x_to_km, prev.v_limit_kmh, str(prev.name))
            else:
                merged.append(s)
        return merged

    def _scale_speed_profile_to_line(self, segs: List["SpeedSegment"]) -> List["SpeedSegment"]:
        """把以 0-5km 为基准的示例分段限速，按当前线路长度缩放到全线。"""
        if not segs:
            return []
        x0 = float(getattr(self, "line_start_km", 0.0) or 0.0)
        x1 = float(getattr(self, "line_end_km", 5.0) or 5.0)
        L = max(1e-9, x1 - x0)

        # 仅在“看起来是 5km 示例”时缩放（避免对用户自定义区间误缩放）
        max_to = max(float(getattr(s, "x_to_km", 0.0) or 0.0) for s in segs)
        min_from = min(float(getattr(s, "x_from_km", 0.0) or 0.0) for s in segs)
        if max_to > 5.0001 or min_from < -1e-6:
            return list(segs)
        if abs(L - 5.0) < 1e-6 and abs(x0) < 1e-6:
            return list(segs)

        scale = L / 5.0
        out: List[SpeedSegment] = []
        for s in segs:
            xf = x0 + float(s.x_from_km) * scale
            xt = x0 + float(s.x_to_km) * scale
            if xt <= xf:
                continue
            out.append(SpeedSegment(xf, xt, float(s.v_limit_kmh), str(getattr(s, "name", "") or "")))
        return out

    def _scale_tsr_to_line(self, evs: List["TSREvent"]) -> List["TSREvent"]:
        """把以 0-5km 为基准的示例 TSR，按当前线路长度缩放到全线。"""
        if not evs:
            return []
        x0 = float(getattr(self, "line_start_km", 0.0) or 0.0)
        x1 = float(getattr(self, "line_end_km", 5.0) or 5.0)
        L = max(1e-9, x1 - x0)

        max_to = max(float(getattr(e, "x_to_km", 0.0) or 0.0) for e in evs)
        min_from = min(float(getattr(e, "x_from_km", 0.0) or 0.0) for e in evs)
        if max_to > 5.0001 or min_from < -1e-6:
            return list(evs)
        if abs(L - 5.0) < 1e-6 and abs(x0) < 1e-6:
            return list(evs)

        scale = L / 5.0
        out: List[TSREvent] = []
        for e in evs:
            xf = x0 + float(e.x_from_km) * scale
            xt = x0 + float(e.x_to_km) * scale
            if xt <= xf:
                continue
            out.append(
                TSREvent(
                    int(e.t_start_s), int(e.t_end_s),
                    float(xf), float(xt),
                    float(e.v_limit_kmh),
                    str(getattr(e, "reason", "TSR") or "TSR")
                )
            )
        return out

    def _apply_restriction_presets(self):
        """在开始仿真时应用 UI 选择的分段限速/TSR 预设。

        注意：UI 可显示英文，但内部逻辑仍使用 CN key（避免破坏既有预设字典与比较逻辑）。
        """
        sp_disp = ""
        tsr_disp = ""
        dwell_disp = ""
        if hasattr(self, "speed_profile_var"):
            sp_disp = self.speed_profile_var.get()
        if hasattr(self, "tsr_scenario_var"):
            tsr_disp = self.tsr_scenario_var.get()
        if hasattr(self, "dwell_scenario_var"):
            dwell_disp = self.dwell_scenario_var.get()

        sp_name = self._preset_cn_from_display("speed_profile", sp_disp)
        tsr_name = self._preset_cn_from_display("tsr", tsr_disp)
        dwell_name = self._preset_cn_from_display("dwell", dwell_disp)

        sp = SPEED_PROFILE_PRESETS.get(sp_name, [])
        # 多站线路下：示例预设按线路自适配，避免把非进出站区间误限速
        if sp_name == "示例：出站/进站限速":
            sp = self._make_speed_profile_depart_arrive()
        else:
            sp = self._scale_speed_profile_to_line(list(sp))

        tsr = TSR_SCENARIO_PRESETS.get(tsr_name, [])
        tsr = self._scale_tsr_to_line(list(tsr))
        dwell_scn = DWELL_SCENARIO_PRESETS.get(dwell_name, DwellScenario())

        # 赋值（使用 list() 防止外部就地修改预设列表）
        self.cfg.speed_profile = list(sp)
        self.cfg.tsr_events = list(tsr)
        self.cfg.dwell_events = list(getattr(dwell_scn, "events", []) or [])
        self.cfg.dwell_rand_max_s = int(getattr(dwell_scn, "rand_max_s", 0) or 0)
        # 规范化停站事件站点键为 station_id
        self._canonicalize_cfg_dwell_events()

        # 清空限速缓存（避免切换方案后使用旧缓存）
        self._speed_limit_cache_clock_s = None
        self._speed_limit_cache_table = None

        self._update_restriction_summary()

    def _normalize_stations(self, stations: List[StationDef]) -> List[StationDef]:
        """校验并规范化站点列表：至少 2 站、里程为数值、按里程升序、station_id 唯一。

        主线铁路化处理口径：
        - passing_tracks=0 表示“自动”：中间站默认 2，首/终站强制 1；
        - passby_mode：auto | none | meet | overtake；其中 meet 表示有会让能力，但不默认组织越行；
        - station_role：auto | terminal | intermediate | junction。
        """
        if not stations or len(stations) < 2:
            raise ValueError("线路至少需要 2 个车站。")

        norm0: List[StationDef] = []
        seen = set()
        for st in stations:
            sid = str(getattr(st, "station_id", "")).strip()
            name = str(getattr(st, "name", sid)).strip()
            try:
                km = float(getattr(st, "km", 0.0))
            except Exception:
                raise ValueError(f"车站 {sid or name} 的里程 km 无法解析为数字。")

            try:
                y_off = float(getattr(st, "y_offset", 0.0) or 0.0)
            except Exception:
                y_off = 0.0

            try:
                pt_raw = int(getattr(st, "passing_tracks", 0) or 0)
            except Exception:
                pt_raw = 0

            pb_raw = str(getattr(st, "passby_mode", "auto") or "auto").strip().lower()
            if pb_raw not in ("auto", "none", "meet", "overtake"):
                pb_raw = "auto"
            role_raw = str(getattr(st, "station_role", "auto") or "auto").strip().lower()
            if role_raw not in ("auto", "terminal", "intermediate", "junction"):
                role_raw = "auto"

            if sid == "":
                raise ValueError("station_id 不能为空。")
            if sid in seen:
                raise ValueError(f"station_id 重复：{sid}")
            seen.add(sid)
            if name == "":
                name = sid

            norm0.append(StationDef(
                station_id=sid, name=name, km=float(km), y_offset=float(y_off),
                passing_tracks=int(pt_raw), passby_mode=pb_raw, station_role=role_raw,
            ))

        norm0.sort(key=lambda s: s.km)

        out: List[StationDef] = []
        n = len(norm0)
        for i, st in enumerate(norm0):
            is_terminal = (i == 0 or i == n - 1)
            role = "terminal" if is_terminal else (str(getattr(st, "station_role", "auto") or "auto").lower())
            if role == "auto":
                role = "intermediate"

            if is_terminal:
                pt = 1
                pb = "none"
            else:
                pt = int(st.passing_tracks) if int(st.passing_tracks) >= 1 else 2
                pb = str(getattr(st, "passby_mode", "auto") or "auto").lower()
                if pb == "auto":
                    pb = "meet" if pt >= 2 else "none"
                if pb in ("meet", "overtake") and pt < 2:
                    pt = 2
            out.append(StationDef(
                station_id=st.station_id,
                name=st.name,
                km=float(st.km),
                y_offset=float(st.y_offset),
                passing_tracks=int(pt),
                passby_mode=str(pb),
                station_role=str(role),
            ))
        return out

    def _apply_line_preset(self, preset_name: str, *, reset_sim: bool = True, rebuild_world: bool = True):
        """应用线路预设（或自定义 JSON），并按需重置仿真运行状态。"""
        try:
            preset_name = str(preset_name or "").strip() or list(LINE_PRESET_PRESETS.keys())[0]
        except Exception:
            preset_name = list(LINE_PRESET_PRESETS.keys())[0]
        if hasattr(self, "line_preset_var"):
            try:
                self.line_preset_var.set(getattr(self, "_line_cn_to_disp", {}).get(preset_name, preset_name))
            except Exception:
                pass
        if preset_name == "自定义（已导入JSON）":
            if not self._custom_line_stations:
                try:
                    self._headless_notice("warning", self.tr("warn_no_line_import_msg"))
                except Exception:
                    pass
                # 回退到默认
                preset_name = list(LINE_PRESET_PRESETS.keys())[0]
                if hasattr(self, "line_preset_var"):
                    self.line_preset_var.set(getattr(self, "_line_cn_to_disp", {}).get(preset_name, preset_name))
            stations = self._custom_line_stations or LINE_PRESET_PRESETS.get(preset_name, [])
        else:
            stations = LINE_PRESET_PRESETS.get(preset_name, [])

        stations = self._normalize_stations(list(stations))

        # 更新站点与索引
        self.stations = stations
        self._rebuild_station_index()
        self._rebuild_track_geometry()
        self._init_station_slots()
        self._canonicalize_cfg_dwell_events()

        # 限速缓存与里程映射相关：切换线路后清空
        self._speed_limit_cache_clock_s = None
        self._speed_limit_cache_table = None

        # 切换线路后，建议重置仿真状态（保持轻量一致性）
        if reset_sim:
            eng = getattr(self, "engine", None)
            if eng is not None:
                eng.reset_for_line_change()
            else:
                for p in getattr(self, "plans", []) or []:
                    try:
                        p.spawned = False
                    except Exception:
                        pass
                self.sim_elapsed_s = 0.0
                self._authority_accum_s = 0.0
                self.speed_log.clear()
                self._log_accum_s = 0.0
                self._has_log_cached = False
                self._clear_all_trains()
                self.exit_follow_view()
                self.passby_decision_log = []
                self._passby_chain_pending = {}
                self._passby_decision_seq = 0
                self._passby_decision_log_index = {}
                self.has_started = False
                self._set_running(False)
            try:
                self.btn_pause.config(text=self.tr("btn_pause"))
            except Exception:
                pass
            self._refresh_buttons()

        if rebuild_world:
            # 重新绘制世界（站点/轨道等）
            try:
                self.canvas.delete("all")
            except Exception:
                pass
            self.world_items = []
            self._build_world()
            try:
                self.render_world()
            except Exception:
                pass

        self._refresh_disturbance_script_selector(enforce_current=True)
        self._update_restriction_summary()

    def _on_line_preset_selected(self):
        """线路下拉选择变化事件（仿真未运行时生效）。"""
        if getattr(self, "running", False) or getattr(self, "has_started", False):
            return
        try:
            disp = self.line_preset_var.get()
        except Exception:
            return
        name_cn = self._preset_cn_from_display("line", disp)
        self._apply_line_preset(name_cn, reset_sim=True, rebuild_world=True)

    def _load_stations_from_json(path: str) -> List[StationDef]:
        """JSON 格式示例：
        {
          "stations": [
            {"id": "A", "name": "A站", "km": 0.0},
            {"id": "B", "name": "B站", "km": 5.0}
          ]
        }
        也支持直接传入 stations 数组（顶层为 list）。
        """
        with open(path, "r", encoding="utf-8") as f:
            obj = json.load(f)

        if isinstance(obj, list):
            stations_obj = obj
        elif isinstance(obj, dict):
            stations_obj = obj.get("stations", None)
        else:
            stations_obj = None

        if not isinstance(stations_obj, list):
            raise ValueError("JSON 中未找到 stations 列表。")

        out: List[StationDef] = []
        for i, it in enumerate(stations_obj):
            if not isinstance(it, dict):
                raise ValueError(f"stations[{i}] 不是对象。")
            sid = it.get("station_id", it.get("id", it.get("sid", "")))
            name = it.get("name", it.get("station_name", sid))
            km = it.get("km", it.get("pos_km", it.get("position_km", None)))
            if km is None:
                raise ValueError(f"stations[{i}] 缺少 km 字段。")
            y_off = it.get("y_offset", it.get("dy", it.get("y", 0.0)))
            try:
                y_off = float(y_off) if y_off is not None else 0.0
            except Exception:
                y_off = 0.0
            pt = it.get('passing_tracks', it.get('tracks', it.get('capacity', it.get('passing', 0))))
            try:
                pt = int(pt) if pt is not None else 0
            except Exception:
                pt = 0
            passby_mode = str(it.get('passby_mode', it.get('overtake_mode', it.get('mode', 'auto'))) or 'auto')
            station_role = str(it.get('station_role', it.get('role', 'auto')) or 'auto')
            out.append(StationDef(
                station_id=str(sid), name=str(name), km=float(km), y_offset=y_off,
                passing_tracks=pt, passby_mode=passby_mode, station_role=station_role,
            ))
        return out

    def on_time_scale_change(self, _):
        try:
            self.time_scale = float(self.time_scale_var.get())
        except Exception:
            self.time_scale = 1.0

    def _camera_state_snapshot(self) -> CameraState:
        return CameraState(
            view_scale=float(getattr(self, "view_scale", 1.0) or 1.0),
            off_x=float(getattr(self, "off_x", 0.0) or 0.0),
            off_y=float(getattr(self, "off_y", 0.0) or 0.0),
        )

    def _sync_renderer_handles(self):
        r = getattr(self, "renderer", None)
        if r is None:
            return
        self.world_items = list(getattr(r, "world_items", []) or [])
        self.time_text_id = getattr(r, "time_text_id", None)
        self.info_bg_id = getattr(r, "info_bg_id", None)
        self.info_text_id = getattr(r, "info_text_id", None)

    def _set_time_label_text(self, text: str):
        try:
            r = getattr(self, "renderer", None)
            if r is not None:
                r.set_time_text(str(text or ""))
                self._sync_renderer_handles()
                return
        except Exception:
            pass
        try:
            self.canvas.itemconfigure(self.time_text_id, text=str(text or ""))
        except Exception:
            pass

    def _make_world_station_scene_items(self, x: float, y: float, station: StationDef, is_terminal: bool = False) -> List[WorldItemState]:
        name = str(getattr(station, "name", "") or "")
        passing_tracks = int(getattr(station, "passing_tracks", 1) or 1)
        passby_mode = str(getattr(station, "passby_mode", "none") or "none").lower()

        items: List[WorldItemState] = []
        platform_w = 104 if is_terminal else 92
        platform_h = 14
        platform_y = y + 26

        if passing_tracks >= 2:
            loop_fill = "#94a3b8" if passby_mode == "overtake" else "#a8b5c2"
            items.append(WorldItemState(
                kind="line",
                data={"x1": x - platform_w * 0.52, "y1": y + 14, "x2": x + platform_w * 0.52, "y2": y + 14},
                style={"width": 6, "fill": loop_fill, "capstyle": "round"},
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
            WorldItemState(kind="text", data={"x": x, "y": y - 34, "text": name, "anchor": "center"}, style={"font": (self.cn_font, 11, "bold"), "fill": "#1e40af"}),
        ])
        return items

    def _current_time_label_text(self) -> str:
        time_text = self.tr("time_not_loaded")
        try:
            sc = getattr(self, "_last_sim_clock_s", None)
            if sc is not None and self.sim_start_clock_s is not None:
                time_text = self.tr("time_value", clock=self._format_clock(int(sc)))
        except Exception:
            pass
        return str(time_text or "")

    def _make_world_scene_snapshot(self) -> SceneSnapshot:
        time_text = self._current_time_label_text()

        pts = []
        try:
            pts = list(getattr(self, "track_geom", None).polyline_points() or [])
        except Exception:
            pts = []
        if len(pts) < 2:
            pts = [(self.run_x1, self.track_y), (self.run_x2, self.track_y)]

        ballast_pts = list(pts)
        rail_pts_1 = self._offset_polyline(pts, -5.5)
        rail_pts_2 = self._offset_polyline(pts, 5.5)
        guide_pts = self._offset_polyline(pts, 0.0)

        world_items: List[WorldItemState] = [
            WorldItemState(kind="polyline", data={"points": ballast_pts}, style={"width": 24, "fill": "#d7dee7", "capstyle": "round", "joinstyle": "round"}),
            WorldItemState(kind="polyline", data={"points": guide_pts}, style={"width": 10, "fill": "#b5c0ce", "capstyle": "round", "joinstyle": "round"}),
            WorldItemState(kind="polyline", data={"points": rail_pts_1}, style={"width": 3.5, "fill": "#475569", "capstyle": "round", "joinstyle": "round"}),
            WorldItemState(kind="polyline", data={"points": rail_pts_2}, style={"width": 3.5, "fill": "#475569", "capstyle": "round", "joinstyle": "round"}),
        ]

        for idx, st in enumerate(self.stations):
            try:
                xw, yw = self.track_geom.station_xy(st)
            except Exception:
                xw, yw = self.km_to_world_x(st.km), self.track_y
            world_items.extend(self._make_world_station_scene_items(
                x=xw, y=yw, station=st,
                is_terminal=(idx == 0 or idx == len(self.stations) - 1),
            ))

        return SceneSnapshot(
            world_items=world_items,
            time_text=str(time_text or ""),
            hud_visible=bool(getattr(self, "is_follow_view", False)),
        )

    def _make_train_render_state(self, train: Train) -> TrainRenderState:
        hxw, hyw = self.train_head_world_xy(train.head_km)
        tail_km = float(train.head_km) - float(getattr(self, "train_draw_len_km", 0.05) or 0.05)
        txw, tyw = self.train_head_world_xy(max(self.line_start_km, tail_km))

        try:
            if str(getattr(train, "track_slot", "MAIN")) == "LOOP" and str(getattr(train, "state", "")) == "DWELL":
                dy = float(getattr(self, "loop_track_world_offset", 18.0) or 18.0)
                hyw += dy
                tyw += dy
        except Exception:
            pass

        return TrainRenderState(
            canvas_id=int(train.canvas_id),
            head_world_xy=(hxw, hyw),
            tail_world_xy=(txw, tyw),
            visual_state=str(getattr(train, "state", "") or ""),
            track_slot=str(getattr(train, "track_slot", "MAIN") or "MAIN"),
            is_follow_target=bool(self.is_follow_view and self.follow_train is train),
        )

    def _make_follow_hud_state(self) -> Optional[HudState]:
        """构造追踪视角 HUD 快照；不直接操作 Canvas。"""
        if not self.is_follow_view or self.follow_train is None:
            return None

        t = self.follow_train
        sim_clock_s = getattr(self, "_last_sim_clock_s", None)

        v_limit_now = float(getattr(self.cfg, "line_speed_limit_kmh", 0.0) or 0.0)
        v_atp_now = float(v_limit_now)
        tsr_note = self.tr("hud_tsr_none")
        cap_str = "--"
        if sim_clock_s is not None:
            try:
                v_limit_now = float(self._speed_limit_at_kmh(t.head_km, int(sim_clock_s)))
            except Exception:
                v_limit_now = float(getattr(self.cfg, "line_speed_limit_kmh", 0.0) or 0.0)

            try:
                eoa_km = float(getattr(t, "_cached_eoa_km", 0.0) or 0.0)
                if eoa_km <= 0:
                    eoa_km = float(self._train_target_km(t))
                v_atp_now = float(self._atp_vmax_kmh(t, eoa_km, int(sim_clock_s)))
            except Exception:
                v_atp_now = float(v_limit_now)

            try:
                cap = getattr(t, "speed_cap_kmh", None)
                if cap is not None and float(cap) > 0:
                    v_limit_now = min(float(v_limit_now), float(cap))
                    v_atp_now = min(float(v_atp_now), float(cap))
                    cap_str = f"{float(cap):.0f} km/h"
            except Exception:
                pass

            try:
                ev = self._tsr_active_here(t.head_km, int(sim_clock_s))
                if ev is not None:
                    tsr_note = self.tr("hud_tsr_active", v=float(ev.v_limit_kmh), reason=str(getattr(ev, "reason", "") or "TSR"))
            except Exception:
                pass

        next_station = "--"
        plan_line = f'{self.tr("hud_plan_arr")}: --:--:--'
        eta_line = f'{self.tr("hud_eta_arr")}: --（--）' if str(getattr(self, "lang_code", "en")) == "zh" else f'{self.tr("hud_eta_arr")}: -- (--)'
        status_line = "--"

        def _station_name_by_idx(idx):
            try:
                return str(self.stations[int(idx)].name)
            except Exception:
                return "--"

        target_sp = None
        target_stop_i = -1
        try:
            target_stop_i = int(t.route_i)
        except Exception:
            target_stop_i = -1

        try:
            if (
                str(getattr(t, "passby_role", "")) == "pass"
                and bool(getattr(t, "passby_skip_stop", False))
                and getattr(t, "route_station_indices", None)
                and target_stop_i >= 0
                and target_stop_i < len(t.route_station_indices)
            ):
                cur_idx = int(t.route_station_indices[target_stop_i])
                if cur_idx == int(getattr(t, "passby_station_idx", -1)) and (target_stop_i + 1) < len(getattr(t, "stop_points", []) or []):
                    target_stop_i += 1
        except Exception:
            pass

        try:
            if getattr(t, "stop_points", None) and 0 <= int(target_stop_i) < len(t.stop_points):
                target_sp = t.stop_points[int(target_stop_i)]
        except Exception:
            target_sp = None

        if sim_clock_s is not None:
            sc = int(sim_clock_s)
            if str(getattr(t, "state", "")) == "DWELL":
                cur_sp = None
                try:
                    if t.stop_points and 0 <= int(t.dwell_stop_i) < len(t.stop_points):
                        cur_sp = t.stop_points[int(t.dwell_stop_i)]
                except Exception:
                    cur_sp = None

                cur_name = _station_name_by_idx(
                    getattr(cur_sp, "station_idx", None) if cur_sp else (getattr(target_sp, "station_idx", None) if target_sp else None)
                )

                dep_sched = getattr(cur_sp, "dep_sched_s", None) if cur_sp else None
                if dep_sched is not None:
                    plan_line = f'{self.tr("hud_plan_dep")}: {self._format_clock(int(dep_sched))}'
                else:
                    plan_line = f'{self.tr("hud_plan_dep")}: --:--:--'

                try:
                    remain = max(0, int(getattr(t, "dwell_end_clock_s", sc)) - sc)
                except Exception:
                    remain = 0
                eta_line = f'{self.tr("hud_dwell_left")}: {self._format_delay(int(remain))}'

                if dep_sched is not None:
                    late = sc - int(dep_sched)
                    if late <= 0:
                        status_line = self.tr("status_hold")
                    else:
                        status_line = self.tr("status_late_dep", d=self._format_delay(int(late)))
                else:
                    status_line = self.tr("status_dwell")

                next_station = f'{self.tr("hud_cur_station")}: {cur_name}'
            else:
                if target_sp is not None:
                    next_station = f'{self.tr("hud_next_station")}: {_station_name_by_idx(getattr(target_sp, "station_idx", None))}'
                    arr_sched = getattr(target_sp, "arr_sched_s", None)
                    if arr_sched is not None:
                        plan_line = f'{self.tr("hud_plan_arr")}: {self._format_clock(int(arr_sched))}'
                    else:
                        plan_line = f'{self.tr("hud_plan_arr")}: {self._format_clock(int(getattr(t, "arr_sched_s", 0) or 0))}'
                else:
                    plan_line = f'{self.tr("hud_plan_arr")}: {self._format_clock(int(getattr(t, "arr_sched_s", 0) or 0))}'

                try:
                    last_calc = int(getattr(t, "_eta_last_calc_sim_s", -10**9) or -10**9)
                    if (sc - last_calc) >= 1:
                        t._eta_pred_s = self._estimate_eta_for_train(t, sc)
                        t._eta_last_calc_sim_s = sc
                except Exception:
                    pass

                try:
                    if getattr(t, "_eta_pred_s", None) is not None:
                        lateness = int(t._eta_pred_s) - int(getattr(t, "arr_sched_s", 0) or 0)
                        if lateness <= 0:
                            status_line = self.tr("status_on_time")
                        else:
                            status_line = self.tr("status_late", d=self._format_delay(int(lateness)))
                        if str(getattr(self, "lang_code", "en")) == "zh":
                            eta_line = f'{self.tr("hud_eta_arr")}: {self._format_clock(int(t._eta_pred_s))}（{status_line}）'
                        else:
                            eta_line = f'{self.tr("hud_eta_arr")}: {self._format_clock(int(t._eta_pred_s))} ({status_line})'
                except Exception:
                    pass

        v_cmd = float(getattr(t, "_ato_v_cmd_kmh", 0.0) or 0.0)
        v_need = float(getattr(t, "_ato_v_need_kmh", 0.0) or 0.0)
        t_eff = int(getattr(t, "_ato_t_eff_s", 0) or 0)
        late_used = int(getattr(t, "_ato_late_used_s", 0) or 0)

        text = chr(10).join([
            f'{self.tr("hud_train")}: {getattr(t, "train_no", "")}',
            f'{self.tr("hud_speed")}: {float(getattr(t, "speed_kmh", 0.0) or 0.0):6.2f} km/h',
            f'{self.tr("hud_speed_limit")}: {float(v_limit_now):6.1f} km/h',
            f'{self.tr("hud_atp_limit")}: {float(v_atp_now):6.1f} km/h',
            f'{self.tr("hud_train_cap")}: {cap_str}',
            f'{tsr_note}',
            f'{self.tr("hud_pos")}: {km_post(float(getattr(t, "head_km", 0.0) or 0.0))}',
            f'{next_station}',
            f'{plan_line}',
            f'{eta_line}',
            f'{self.tr("hud_ato_target")}: {v_cmd:6.1f} km/h  ({self.tr("hud_ato_need")} {v_need:.1f})',
            f'{self.tr("hud_ato_teff")}: {t_eff:4d}s  {self.tr("hud_ato_late_used")}: {late_used:4d}s',
            f'{self.tr("hud_state")}: {str(getattr(t, "state", "") or "")}',
        ])

        anchor_id = None
        try:
            cid = getattr(t, "canvas_id", None)
            anchor_id = int(cid) if cid else None
        except Exception:
            anchor_id = None
        return HudState(text=text, visible=True, anchor_train_canvas_id=anchor_id)

    def _make_frame_scene_snapshot(self) -> SceneSnapshot:
        train_items: List[TrainRenderState] = []
        for t in list(getattr(self, "trains", []) or []):
            try:
                if getattr(t, "canvas_id", None):
                    train_items.append(self._make_train_render_state(t))
            except Exception:
                pass
        hud = self._make_follow_hud_state()
        return SceneSnapshot(
            world_items=[],
            train_items=train_items,
            time_text=self._current_time_label_text(),
            hud=hud,
            hud_visible=bool(hud and hud.visible),
        )

    def _add_world_item(self, kind: str, canvas_id: int, data: dict):
        self.canvas.addtag_withtag("world", canvas_id)
        self.world_items.append({"kind": kind, "id": canvas_id, "data": data})

    def _offset_polyline(self, pts: List[Tuple[float, float]], offset_px: float) -> List[Tuple[float, float]]:
        if len(pts) < 2 or abs(float(offset_px)) < 1e-6:
            return list(pts)

        seg_normals: List[Tuple[float, float]] = []
        for i in range(len(pts) - 1):
            x0, y0 = pts[i]
            x1, y1 = pts[i + 1]
            dx = float(x1) - float(x0)
            dy = float(y1) - float(y0)
            ll = math.hypot(dx, dy)
            if ll <= 1e-9:
                seg_normals.append((0.0, -1.0))
            else:
                seg_normals.append((-dy / ll, dx / ll))

        out: List[Tuple[float, float]] = []
        for i, (x, y) in enumerate(pts):
            if i == 0:
                nx, ny = seg_normals[0]
            elif i == len(pts) - 1:
                nx, ny = seg_normals[-1]
            else:
                nx = seg_normals[i - 1][0] + seg_normals[i][0]
                ny = seg_normals[i - 1][1] + seg_normals[i][1]
                ll = math.hypot(nx, ny)
                if ll <= 1e-9:
                    nx, ny = seg_normals[i]
                else:
                    nx, ny = nx / ll, ny / ll
            out.append((float(x) + nx * float(offset_px), float(y) + ny * float(offset_px)))
        return out

    def _add_world_polyline(self, pts: List[Tuple[float, float]], **kwargs):
        cid = self.canvas.create_line(0, 0, 0, 0, **kwargs)
        self._add_world_item("polyline", cid, {"points": list(pts)})
        return cid

    def _build_world(self):
        scene = self._make_world_scene_snapshot()
        self.renderer.build_world(scene, self._camera_state_snapshot())
        self._sync_renderer_handles()
        if self.is_follow_view:
            try:
                self.update_info_box()
            except Exception:
                pass

    def _create_world_station(self, x: float, y: float, station: StationDef, is_terminal: bool = False):
        """Compatibility hook: the world scene is now built through SceneSnapshot."""
        for item in self._make_world_station_scene_items(x, y, station, is_terminal=is_terminal):
            style = dict(getattr(item, "style", {}) or {})
            data = dict(getattr(item, "data", {}) or {})
            if item.kind == "line":
                cid = self.canvas.create_line(0, 0, 0, 0, **style)
            elif item.kind == "rect":
                cid = self.canvas.create_rectangle(0, 0, 0, 0, **style)
            elif item.kind == "oval":
                cid = self.canvas.create_oval(0, 0, 0, 0, **style)
            elif item.kind == "text":
                cid = self.canvas.create_text(0, 0, text=str(data.get("text", "")), anchor=str(data.get("anchor", "center") or "center"), **style)
            else:
                continue
            self._add_world_item(item.kind, cid, data)

    def world_to_screen_xy(self, xw: float, yw: float) -> Tuple[float, float]:
        return self.renderer.world_to_screen_xy(self._camera_state_snapshot(), xw, yw)

    def render_world(self):
        scene = self._make_frame_scene_snapshot()
        self.renderer.render_scene(
            scene,
            self._camera_state_snapshot(),
            is_follow_view=bool(getattr(self, "is_follow_view", False)),
        )
        self._sync_renderer_handles()

    def train_head_world_xy(self, head_km: float) -> Tuple[float, float]:
        try:
            return self.track_geom.project_km(head_km)
        except Exception:
            return (self.km_to_world_x(head_km), self.track_y)

    def train_head_world_x(self, head_km: float) -> float:
        x, _y = self.train_head_world_xy(head_km)
        return float(x)

    def render_train(self, train: Train):
        self.renderer.render_train(
            self._make_train_render_state(train),
            self._camera_state_snapshot(),
            is_follow_view=bool(getattr(self, "is_follow_view", False)),
        )

    def create_train_shape(self) -> int:
        return self.renderer.create_train_item()

    def enter_follow_view(self, train: Train):

        self.is_follow_view = True
        self.follow_train = train
        self.view_scale = self.follow_zoom
        self.update_follow_camera()
        try:
            self.render_world()
        except Exception:
            pass

    def exit_follow_view(self):
        self.is_follow_view = False
        self.follow_train = None
        self.view_scale = 1.0
        self._center_panorama_view(force=True)
        try:
            self.update_info_box()
            self.render_world()
        except Exception:
            pass

    def update_follow_camera(self):
        """追踪视角：只更新相机，不直接触碰 Canvas。"""
        if not self.is_follow_view or self.follow_train is None:
            return

        train = self.follow_train
        try:
            hxw, hyw = self.train_head_world_xy(float(getattr(train, "head_km", 0.0) or 0.0))
            screen_w = int(self.canvas.winfo_width() or 980)
            screen_h = int(self.canvas.winfo_height() or 520)
            self.off_x = screen_w * 0.5 - hxw * self.view_scale
            self.off_y = screen_h * 0.5 - hyw * self.view_scale
        except Exception:
            pass

    def _place_hud_avoid_train(self, train: "Train"):
        """兼容保留：HUD 避让已迁入 renderer。"""
        try:
            self.renderer.place_hud_avoid_item(int(getattr(train, "canvas_id", 0) or 0) or None)
        except Exception:
            pass

    def update_info_box(self):
        """更新追踪视角信息框内容；实际 HUD 绘制交由 renderer 处理。"""
        hud = self._make_follow_hud_state()
        try:
            self.renderer.set_hud_state(hud, visible=bool(hud and hud.visible))
            self._sync_renderer_handles()
        except Exception:
            pass

    def on_pan_start(self, event):
        if self.is_follow_view:
            return
        self._pan_active = True
        self._pan_last_xy = (int(event.x), int(event.y))

    def on_pan_move(self, event):
        if self.is_follow_view or not getattr(self, "_pan_active", False):
            return
        x, y = int(event.x), int(event.y)
        lx, ly = self._pan_last_xy
        dx, dy = x - lx, y - ly
        self._pan_last_xy = (x, y)

        self._user_has_panned = True
        self.off_x += dx
        self.off_y += dy
        self.render_world()

    def on_pan_end(self, event):
        if self.is_follow_view:
            return
        self._pan_active = False

    def on_click(self, event):
        hit = self.renderer.hit_test_train(float(event.x), float(event.y), self._train_item_to_ref)
        if hit.kind == "train" and hit.ref is not None:
            self.enter_follow_view(hit.ref)
            return
        if self.is_follow_view:
            self.exit_follow_view()

    def _fmt_abs_time_s(sec: Optional[int]) -> str:
        if sec is None:
            return "-"
        try:
            x = int(sec)
        except Exception:
            return str(sec)
        day = x // (24 * 3600)
        rem = x % (24 * 3600)
        hh = rem // 3600
        mm = (rem % 3600) // 60
        ss = rem % 60
        if day > 0:
            return f"D+{day} {hh:02d}:{mm:02d}:{ss:02d}"
        return f"{hh:02d}:{mm:02d}:{ss:02d}"

    def _station_label(self, key: str) -> str:
        k = str(key).strip()
        idx = self.station_key_to_idx.get(k)
        if idx is None:
            return k
        st = self.stations[int(idx)]
        sid = str(st.station_id).strip()
        nm = str(st.name).strip()
        if k == sid:
            return f"{sid} ({nm})"
        if k == nm:
            return f"{nm} [{sid}]"
        return f"{k} -> {sid} ({nm})"

    def _theoretical_min_run_time_s(
        self,
        dist_m: float,
        vmax_kmh: float,
        a_accel_ms2: float,
        a_brake_ms2: float,
        brake_delay_s: float = 0.0,
    ) -> float:
        # Lower bound (seconds) to run dist_m from stop to stop (v0=0, v1=0) with accel/decel limits and vmax.
        dist_m = max(0.0, float(dist_m))
        vmax_ms = max(0.1, float(vmax_kmh) / 3.6)
        a = max(1e-6, float(a_accel_ms2))
        b = max(1e-6, float(a_brake_ms2))

        d_acc = vmax_ms * vmax_ms / (2.0 * a)
        d_dec = vmax_ms * vmax_ms / (2.0 * b)

        if dist_m >= d_acc + d_dec:
            t = (vmax_ms / a) + ((dist_m - d_acc - d_dec) / vmax_ms) + (vmax_ms / b)
        else:
            v_peak = math.sqrt(max(0.0, 2.0 * dist_m * a * b / (a + b)))
            t = (v_peak / a) + (v_peak / b)

        return float(t + max(0.0, float(brake_delay_s)))

    def _timetable_health_check(self, plans: List[TrainPlan]) -> TimetableCheckReport:
        # Static timetable sanity check; returns a structured report (does not modify plans).
        issues: List[TimetableIssue] = []

        min_headway = int(getattr(self.cfg, "min_dispatch_headway_s", 180))
        min_dwell = int(getattr(self.cfg, "tt_check_min_dwell_s", 20))
        run_margin = int(getattr(self.cfg, "tt_check_run_margin_s", 10))
        avg_ratio = float(getattr(self.cfg, "tt_check_avg_speed_warn_ratio", 1.05))

        vmax_kmh = float(getattr(self.cfg, "line_speed_limit_kmh", 120.0))
        a_accel = float(getattr(self.cfg, "a_accel_ms2", 0.8))
        a_brake = float(getattr(self.cfg, "a_service_ms2", 0.6))
        brake_delay = float(getattr(self.cfg, "t_brake_delay_emergency_s", 0.0))

        # 1) Per-train checks
        for p in plans:
            stops = list(getattr(p, "stops", []) or [])
            if not stops:
                continue

            # station mapping and order
            mapped: List[Tuple[int, StopPlan]] = []
            for sp in stops:
                key = str(sp.station).strip()
                idx = self.station_key_to_idx.get(key)
                if idx is None:
                    issues.append(
                        TimetableIssue(
                            severity="FAIL",
                            code="UNKNOWN_STATION",
                            train_no=p.train_no,
                            where=key,
                            msg_key="tt_issue_unknown_station",
                            msg_params={"station": key},
                        )
                    )
                    continue
                mapped.append((int(idx), sp))

            if mapped:
                # duplicates and order (single direction: increasing index)
                for i in range(1, len(mapped)):
                    prev_idx, prev_sp = mapped[i - 1]
                    cur_idx, cur_sp = mapped[i]
                    if cur_idx == prev_idx:
                        issues.append(
                            TimetableIssue(
                                severity="WARN",
                                code="DUP_STOP",
                                train_no=p.train_no,
                                where=self._station_label(cur_sp.station),
                                msg_key="tt_issue_duplicate_stop",
                                msg_params={"station": self._station_label(cur_sp.station)},
                            )
                        )
                    if cur_idx < prev_idx:
                        issues.append(
                            TimetableIssue(
                                severity="FAIL",
                                code="STOP_ORDER",
                                train_no=p.train_no,
                                where=f"{self._station_label(prev_sp.station)} -> {self._station_label(cur_sp.station)}",
                                msg_key="tt_issue_stop_order",
                                msg_params={
                                    "a": self._station_label(prev_sp.station),
                                    "b": self._station_label(cur_sp.station),
                                },
                            )
                        )

            # missing origin/terminal times
            first = stops[0]
            last = stops[-1]
            if first.dep_sched_s is None:
                issues.append(
                    TimetableIssue(
                        severity="FAIL",
                        code="MISSING_DEP",
                        train_no=p.train_no,
                        where=self._station_label(first.station),
                        msg_key="tt_issue_missing_dep",
                        msg_params={"station": self._station_label(first.station)},
                    )
                )
            if last.arr_sched_s is None:
                issues.append(
                    TimetableIssue(
                        severity="FAIL",
                        code="MISSING_ARR",
                        train_no=p.train_no,
                        where=self._station_label(last.station),
                        msg_key="tt_issue_missing_arr",
                        msg_params={"station": self._station_label(last.station)},
                    )
                )

            # station-level dwell and time consistency
            for sp in stops:
                if sp.arr_sched_s is not None and sp.dep_sched_s is not None:
                    if int(sp.dep_sched_s) < int(sp.arr_sched_s):
                        issues.append(
                            TimetableIssue(
                                severity="FAIL",
                                code="DEP_BEFORE_ARR",
                                train_no=p.train_no,
                                where=self._station_label(sp.station),
                                msg_key="tt_issue_dep_before_arr",
                                msg_params={
                                    "station": self._station_label(sp.station),
                                    "arr": self._fmt_abs_time_s(sp.arr_sched_s),
                                    "dep": self._fmt_abs_time_s(sp.dep_sched_s),
                                },
                            )
                        )
                    dwell = int(sp.dep_sched_s) - int(sp.arr_sched_s)
                    if dwell < min_dwell:
                        issues.append(
                            TimetableIssue(
                                severity="WARN",
                                code="DWELL_SHORT",
                                train_no=p.train_no,
                                where=self._station_label(sp.station),
                                msg_key="tt_issue_dwell_short",
                                msg_params={
                                    "station": self._station_label(sp.station),
                                    "dwell_s": dwell,
                                    "min_s": min_dwell,
                                },
                            )
                        )

            # segment runtime feasibility
            for i in range(len(stops) - 1):
                s0 = stops[i]
                s1 = stops[i + 1]
                if s0.dep_sched_s is None or s1.arr_sched_s is None:
                    continue
                t_run = int(s1.arr_sched_s) - int(s0.dep_sched_s)
                from_key = str(s0.station).strip()
                to_key = str(s1.station).strip()
                from_idx = self.station_key_to_idx.get(from_key)
                to_idx = self.station_key_to_idx.get(to_key)
                if from_idx is None or to_idx is None:
                    continue

                km0 = float(self.stations[int(from_idx)].km)
                km1 = float(self.stations[int(to_idx)].km)
                dist_km = abs(km1 - km0)
                dist_m = dist_km * 1000.0

                if t_run <= 0:
                    issues.append(
                        TimetableIssue(
                            severity="FAIL",
                            code="RUN_NONPOSITIVE",
                            train_no=p.train_no,
                            where=f"{self._station_label(from_key)}→{self._station_label(to_key)}",
                            msg_key="tt_issue_run_nonpositive",
                            msg_params={
                                "from_station": self._station_label(from_key),
                                "to_station": self._station_label(to_key),
                                "sched_s": t_run,
                            },
                        )
                    )
                    continue

                t_min = self._theoretical_min_run_time_s(
                    dist_m=dist_m,
                    vmax_kmh=vmax_kmh,
                    a_accel_ms2=a_accel,
                    a_brake_ms2=a_brake,
                    brake_delay_s=brake_delay,
                )
                if float(t_run) + 1e-9 < float(t_min) + float(run_margin):
                    issues.append(
                        TimetableIssue(
                            severity="WARN" if t_run >= int(t_min) else "FAIL",
                            code="RUN_TOO_SHORT",
                            train_no=p.train_no,
                            where=f"{self._station_label(from_key)}→{self._station_label(to_key)}",
                            msg_key="tt_issue_run_too_short",
                            msg_params={
                                "from_station": self._station_label(from_key),
                                "to_station": self._station_label(to_key),
                                "dist_km": f"{dist_km:.1f}",
                                "sched_s": t_run,
                                "min_s": int(math.ceil(t_min)),
                                "vmax": f"{vmax_kmh:.0f}",
                            },
                        )
                    )

                vavg_kmh = (dist_km / (t_run / 3600.0)) if t_run > 0 else 1e9
                if vavg_kmh > vmax_kmh * avg_ratio:
                    issues.append(
                        TimetableIssue(
                            severity="WARN",
                            code="AVG_SPEED_HIGH",
                            train_no=p.train_no,
                            where=f"{self._station_label(from_key)}→{self._station_label(to_key)}",
                            msg_key="tt_issue_avg_speed_high",
                            msg_params={
                                "from_station": self._station_label(from_key),
                                "to_station": self._station_label(to_key),
                                "vavg": f"{vavg_kmh:.1f}",
                                "vmax": f"{vmax_kmh:.1f}",
                            },
                        )
                    )

        # 2) Headway checks at origin stations (scheduled departure)
        dep_items: List[Tuple[str, int, str]] = []
        for p in plans:
            stops = list(getattr(p, "stops", []) or [])
            if not stops:
                continue
            origin = str(stops[0].station).strip()
            dep = stops[0].dep_sched_s
            if dep is None:
                continue
            dep_items.append((origin, int(dep), p.train_no))

        by_station: Dict[str, List[Tuple[int, str]]] = {}
        for st, dep, tr in dep_items:
            by_station.setdefault(st, []).append((dep, tr))

        for st, items in by_station.items():
            items.sort(key=lambda x: x[0])
            for i in range(1, len(items)):
                t_prev, tr_prev = items[i - 1]
                t_cur, tr_cur = items[i]
                delta = t_cur - t_prev
                if delta < min_headway:
                    issues.append(
                        TimetableIssue(
                            severity="WARN",
                            code="HEADWAY_SHORT",
                            train_no=f"{tr_prev},{tr_cur}",
                            where=self._station_label(st),
                            msg_key="tt_issue_headway_short",
                            msg_params={
                                "station": self._station_label(st),
                                "train1": tr_prev,
                                "train2": tr_cur,
                                "t1": self._fmt_abs_time_s(t_prev),
                                "t2": self._fmt_abs_time_s(t_cur),
                                "delta_s": delta,
                                "min_s": min_headway,
                            },
                        )
                    )

        status = "PASS"
        if any(str(it.severity).upper() == "FAIL" for it in issues):
            status = "FAIL"
        elif any(str(it.severity).upper() == "WARN" for it in issues):
            status = "WARN"

        return TimetableCheckReport(status=status, issues=issues)

    def on_start(self):
        eng = getattr(self, "engine", None)
        if eng is None:
            return
        if not eng.start_run():
            return
        self.btn_pause.config(text=self.tr("btn_pause"))
        self._refresh_buttons()

    def on_pause_toggle(self):
        eng = getattr(self, "engine", None)
        if eng is None:
            return
        running = eng.pause_toggle()
        if not self.timetable_loaded or not self.has_started:
            return
        self.btn_pause.config(text=self.tr("btn_pause") if running else self.tr("btn_resume"))
        self._refresh_buttons()

    def on_reset(self):
        eng = getattr(self, "engine", None)
        if eng is None:
            return
        if not eng.reset_runtime():
            return
        self.btn_pause.config(text=self.tr("btn_pause"))
        self._refresh_buttons()

    def _set_running(self, running: bool):
        self.running = bool(running)
        st = getattr(self, "simulation_state", None)
        if st is not None:
            try:
                st.running = bool(running)
            except Exception:
                pass

    def _clear_all_trains(self):
        eng = getattr(self, "engine", None)
        if eng is not None:
            eng.clear_all_trains()
            return
        for t in self.trains:
            try:
                self.canvas.delete(t.canvas_id)
            except Exception:
                pass
        self.trains.clear()
        try:
            self._init_station_slots()
        except Exception:
            pass
        self._train_item_to_ref.clear()

    def _format_clock(self, clock_s: Optional[int]) -> str:
        if clock_s is None:
            return "--:--:--"
        clock_s = int(clock_s) % (24 * 3600)
        hh = clock_s // 3600
        mm = (clock_s % 3600) // 60
        ss = clock_s % 60
        return f"{hh:02d}:{mm:02d}:{ss:02d}"

    def _new_run_id(self) -> str:
        return datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    def _normalize_run_parent_dir(self, path: str) -> str:
        p = os.path.abspath(str(path or ""))
        base = os.path.basename(p.rstrip(os.sep))
        if base.startswith("run_"):
            return os.path.dirname(p)
        return p

    def _ensure_export_tree(self, out_dir: str) -> Dict[str, str]:
        root = os.path.abspath(str(out_dir or ""))
        tree = {
            "root": root,
            "reports": os.path.join(root, "reports"),
            "figures": os.path.join(root, "figures"),
            "snapshots": os.path.join(root, "snapshots"),
            "inputs": os.path.join(root, "inputs"),
            "debug": os.path.join(root, "debug"),
        }
        for p in tree.values():
            os.makedirs(p, exist_ok=True)
        return tree

    def _report_field_label(self, key: str, lang: Optional[str] = None) -> str:
        lang_code = str(lang or getattr(self, "lang_code", "en") or "en")
        return REPORT_FIELD_LABELS.get(lang_code, {}).get(str(key), str(key))

    def _rows_with_localized_headers(self, rows: List[dict], lang: Optional[str] = None) -> List[dict]:
        if not rows:
            return []
        return [
            {self._report_field_label(k, lang=lang): v for k, v in (r or {}).items()}
            for r in rows
        ]

    def _flatten_nested_dict(self, obj: Any, prefix: str = "") -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        if isinstance(obj, dict):
            for k, v in obj.items():
                nk = f"{prefix}.{k}" if prefix else str(k)
                out.update(self._flatten_nested_dict(v, nk))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                nk = f"{prefix}[{i}]"
                out.update(self._flatten_nested_dict(v, nk))
        else:
            out[prefix or "value"] = obj
        return out

    def _style_workbook_sheet(self, ws) -> None:
        head_fill = PatternFill("solid", fgColor="DCE6F1")
        head_font = Font(bold=True, color="203040")
        for row in ws.iter_rows(min_row=1, max_row=1):
            for cell in row:
                cell.fill = head_fill
                cell.font = head_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.freeze_panes = "A2"
        for col_cells in ws.columns:
            max_len = 0
            col_idx = col_cells[0].column
            for cell in col_cells[:80]:
                try:
                    max_len = max(max_len, len(str(cell.value or "")))
                except Exception:
                    pass
            ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 2, 10), 36)

    def _write_sheet_rows(self, ws, rows: List[dict]) -> None:
        if not rows:
            ws.append([self.tr("col_metric"), self.tr("col_value")])
            ws.append(["empty", ""])
            self._style_workbook_sheet(ws)
            return
        headers = list(rows[0].keys())
        ws.append(headers)
        for r in rows:
            ws.append([r.get(h, "") for h in headers])
        self._style_workbook_sheet(ws)

    def _write_localized_readable_workbook(self, out_dir: str, *, rows: List[dict], station_events: List[dict], decision_rows: List[dict], kpi: dict, perf: Optional[dict] = None, scenario: Optional[dict] = None) -> str:
        tree = self._ensure_export_tree(out_dir)
        lang = str(getattr(self, "lang_code", "en") or "en")
        wb = Workbook()
        ws = wb.active
        ws.title = self.tr("sheet_summary")
        self._write_sheet_rows(ws, self._rows_with_localized_headers(rows, lang=lang))

        ws_events = wb.create_sheet(self.tr("sheet_station_events"))
        self._write_sheet_rows(ws_events, self._rows_with_localized_headers(station_events, lang=lang))

        ws_pass = wb.create_sheet(self.tr("sheet_passby"))
        self._write_sheet_rows(ws_pass, self._rows_with_localized_headers(decision_rows, lang=lang))

        ws_kpi = wb.create_sheet(self.tr("sheet_kpi"))
        ws_kpi.append([self.tr("col_metric"), self.tr("col_value")])
        for k, v in self._flatten_nested_dict(kpi or {}).items():
            ws_kpi.append([k, json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v])
        self._style_workbook_sheet(ws_kpi)

        ws_perf = wb.create_sheet(self.tr("sheet_performance"))
        ws_perf.append([self.tr("col_metric"), self.tr("col_value")])
        for k, v in (perf or {}).items():
            ws_perf.append([k, v])
        self._style_workbook_sheet(ws_perf)

        ws_scene = wb.create_sheet(self.tr("sheet_manifest"))
        ws_scene.append([self.tr("col_metric"), self.tr("col_value")])
        for k, v in (scenario or {}).items():
            ws_scene.append([k, json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v])
        self._style_workbook_sheet(ws_scene)

        out_path = os.path.join(tree["reports"], f"report_readable_{lang}.xlsx")
        wb.save(out_path)
        return out_path

    def _write_prediction_readable_workbook(self, out_dir: str, *, snapshot: Optional[Any], summary_rows: List[dict], station_rows: List[dict], point_rows: List[dict], overview: Optional[dict] = None, meta: Optional[dict] = None, diagnostics: Optional[dict] = None, attribution_rows: Optional[List[dict]] = None, mc_summary_rows: Optional[List[dict]] = None, mc_diagnostics: Optional[dict] = None) -> str:
        tree = self._ensure_export_tree(out_dir)
        lang = str(getattr(self, "lang_code", "en") or "en")
        wb = Workbook()
        ws = wb.active
        ws.title = self.tr("sheet_prediction_summary")
        self._write_sheet_rows(ws, self._rows_with_localized_headers(summary_rows, lang=lang))

        ws_overview = wb.create_sheet(self.tr("sheet_risk_overview"))
        self._write_sheet_rows(ws_overview, self._rows_with_localized_headers(([overview] if overview else []), lang=lang))

        ws_station = wb.create_sheet(self.tr("sheet_station_risk"))
        self._write_sheet_rows(ws_station, self._rows_with_localized_headers(station_rows, lang=lang))

        ws_point = wb.create_sheet(self.tr("sheet_point_risk"))
        self._write_sheet_rows(ws_point, self._rows_with_localized_headers(point_rows, lang=lang))

        ws_attr = wb.create_sheet(self.tr("sheet_prediction_attribution"))
        self._write_sheet_rows(ws_attr, self._rows_with_localized_headers((attribution_rows or []), lang=lang))

        ws_mc = wb.create_sheet(self.tr("sheet_prediction_mc_summary"))
        self._write_sheet_rows(ws_mc, self._rows_with_localized_headers((mc_summary_rows or []), lang=lang))

        ws_meta = wb.create_sheet(self.tr("sheet_manifest"))
        ws_meta.append([self.tr("col_metric"), self.tr("col_value")])
        meta_flat = self._flatten_nested_dict(meta or {})
        snap_dict = asdict(snapshot) if hasattr(snapshot, '__dataclass_fields__') else (snapshot or {})
        snap_flat = self._flatten_nested_dict(snap_dict)
        diag_flat = self._flatten_nested_dict(diagnostics or {})
        mc_diag_flat = self._flatten_nested_dict(mc_diagnostics or {})
        for k, v in list(meta_flat.items()) + list(snap_flat.items()) + list(diag_flat.items()) + list(mc_diag_flat.items()):
            ws_meta.append([k, json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v])
        self._style_workbook_sheet(ws_meta)

        out_path = os.path.join(tree["reports"], f"prediction_readable_{lang}.xlsx")
        wb.save(out_path)
        return out_path

    def _refresh_prediction_summary_labels(self):
        train_text = self.tr('prediction_summary_none')
        station_text = self.tr('prediction_summary_none')
        point_text = self.tr('prediction_summary_none')
        overview_text = self.tr('prediction_overview_none')
        try:
            rows = list(getattr(self, '_prediction_cache_summary_rows', []) or [])
            if rows:
                top = rows[0]
                train_text = f"{top.get('train_no', '')} | {top.get('risk_level', '')} | score={top.get('risk_score', '')}"
        except Exception:
            pass
        try:
            rows = list(getattr(self, '_prediction_cache_station_rows', []) or [])
            if rows:
                top = rows[0]
                station_text = f"{top.get('station_name', top.get('station_id', ''))} | {top.get('risk_level', '')} | score={top.get('risk_score', '')}"
        except Exception:
            pass
        try:
            rows = list(getattr(self, '_prediction_cache_point_rows', []) or [])
            if rows:
                top = rows[0]
                point_text = f"{top.get('point_id', '')} | {top.get('risk_level', '')} | score={top.get('risk_score', '')}"
        except Exception:
            pass
        try:
            ov = dict(getattr(self, '_prediction_cache_overview', {}) or {})
            if ov:
                overview_text = self.tr(
                    'prediction_overview_fmt',
                    h_st=int(ov.get('high_risk_station_count', 0) or 0),
                    h_pt=int(ov.get('high_risk_point_count', 0) or 0),
                    h_tr=int(ov.get('high_risk_train_count', 0) or 0),
                    m_st=int(ov.get('medium_risk_station_count', 0) or 0),
                    m_pt=int(ov.get('medium_risk_point_count', 0) or 0),
                    m_tr=int(ov.get('medium_risk_train_count', 0) or 0),
                    horizon=int(ov.get('horizon_min', 0) or 0),
                )
        except Exception:
            pass
        try:
            if hasattr(self, 'lbl_prediction_train_summary'):
                self.lbl_prediction_train_summary.config(text=f"{self.tr('prediction_train_label')}: {train_text}")
            if hasattr(self, 'lbl_prediction_station_summary'):
                self.lbl_prediction_station_summary.config(text=f"{self.tr('prediction_station_label')}: {station_text}")
            if hasattr(self, 'lbl_prediction_point_summary'):
                self.lbl_prediction_point_summary.config(text=f"{self.tr('prediction_point_label')}: {point_text}")
            if hasattr(self, 'lbl_prediction_overview'):
                self.lbl_prediction_overview.config(text=f"{self.tr('prediction_overview_label')}: {overview_text}")
        except Exception:
            pass

    def _dwell_extra_s_for(self, sim_clock_s: int, station_key: str) -> int:
        """Return extra dwell seconds from event, uniform, and statistical components."""
        extra = 0

        # L0：停站延长事件（确定性）
        for ev in getattr(self.cfg, "dwell_events", []) or []:
            try:
                if ev.active(sim_clock_s, station_key):
                    extra += int(ev.extra_s)
            except Exception:
                continue

        # Disturbance script: station-window dwell extensions
        for rule in self._active_script_dwell_rules(int(sim_clock_s), str(station_key)):
            try:
                extra += int(round(float(getattr(rule, "value", 0.0) or 0.0)))
            except Exception:
                continue

        # legacy：uniform(0, rmax)
        rmax = int(getattr(self.cfg, "dwell_rand_max_s", 0) or 0)
        if rmax > 0:
            extra += int(self.rng.uniform(0, float(rmax)))

        mode = str(getattr(self.cfg, "dwell_uncertainty_mode", "deterministic") or "deterministic").strip().lower()
        if mode in ("global", "station_timeband"):
            extra += int(sample_dwell_extra_p0(
                rng=self.rng,
                sim_clock_s=int(sim_clock_s),
                station_id=str(station_key),
                cfg=self.cfg
            ))

        return max(0, int(extra))

    def _start_dwell(self, train: Train, sim_clock_s: int):
        """到达中间站后进入停站状态（DWELL）。"""
        if not train.stop_points or not (0 <= train.route_i < len(train.stop_points)):
            # 没有可用停站信息：退化为终到移除
            train.state = "REMOVED"
            return

        sp = train.stop_points[train.route_i]
        # 钉死位置
        try:
            train.head_km = float(self.stations[int(sp.station_idx)].km)
        except Exception:
            pass
        train.speed_kmh = 0.0
        train.state = "DWELL"
        train.dwell_stop_i = int(train.route_i)

        # Pass-by: assign station slot (MAIN/LOOP) and activate hold if yielding
        try:
            st_idx = int(getattr(sp, "station_idx", -1))
            self._assign_station_slot(train, st_idx)
            if str(getattr(train, "passby_role", "")) == "yield" and int(getattr(train, "passby_station_idx", -1)) == int(st_idx):
                train.passby_hold_active = True
                train.passby_released = False
                train.pending_main_release = False
                train.pending_main_release_time_s = -1
                # Deadline is assigned after dwell_end_clock_s is known below.
                # It must mean "maximum extra waiting after the natural dwell end",
                # not "maximum total time since arriving in LOOP".
                train.passby_release_deadline_s = -1
        except Exception:
            pass

        try:
            _record_stop_semantics(
                train,
                int(train.route_i),
                event_semantics="stop",
                passby_role=(str(getattr(train, "passby_role", "") or "none")),
                passby_skip_stop=False,
                track_role=str(getattr(train, "track_slot", "") or "UNKNOWN"),
                source="runtime_dwell_arrival",
            )
        except Exception:
            pass

        base = int(getattr(self.cfg, "dwell_base_s", 0) or 0)
        extra = self._dwell_extra_s_for(sim_clock_s, sp.station_key)
        for rule in self._active_script_dwell_rules(int(sim_clock_s), str(sp.station_key)):
            try:
                self._append_disturbance_audit_row({
                    "sim_time_s": int(sim_clock_s), "rule_id": str(rule.rule_id), "rule_type": "dwell", "action": "apply",
                    "train_no": str(getattr(train, "train_no", "") or ""), "station_key": str(sp.station_key), "value": int(round(float(rule.value))),
                    "reason": str(rule.reason), "note": str(rule.note),
                })
            except Exception:
                continue

        # Disturbance injection: one-shot extra dwell for this train
        try:
            pend = int(getattr(train, "extra_dwell_pending_s", 0) or 0)
            pend_idx = int(getattr(train, "extra_dwell_station_idx", -1) or -1)
            st_idx0 = int(getattr(sp, "station_idx", -1))
            if pend > 0 and (pend_idx < 0 or pend_idx == st_idx0):
                extra = int(extra) + int(pend)
                train.extra_dwell_pending_s = 0
                train.extra_dwell_station_idx = -1
        except Exception:
            pass

        train.dwell_extra_s = int(extra)

        try:
            if train.dwell_extra_by_stop_s and 0 <= train.route_i < len(train.dwell_extra_by_stop_s):
                train.dwell_extra_by_stop_s[train.route_i] = int(extra)
        except Exception:
            pass

        # 不早于计划发车；若无计划发车，则至少停 base+extra
        min_end = int(sim_clock_s) + base + extra
        dep_sched = sp.dep_sched_s
        if dep_sched is not None:
            train.dwell_end_clock_s = int(max(min_end, int(dep_sched)))
        else:
            train.dwell_end_clock_s = int(min_end)

        # Pass-by hold deadline: use natural departure + allowed extra yielding time.
        # This prevents a yielding train from being released simply because it has
        # occupied LOOP for passby_hold_max_s while its normal dwell is still ongoing.
        try:
            st_idx1 = int(getattr(sp, "station_idx", -1))
            if str(getattr(train, "passby_role", "")) == "yield" and int(getattr(train, "passby_station_idx", -1)) == int(st_idx1):
                raw_extra_hold = getattr(self.cfg, "passby_release_timeout_s", getattr(self.cfg, "passby_decision_max_extra_hold_s", 90))
                extra_hold = 90 if raw_extra_hold in (None, "") else int(raw_extra_hold)
                train.passby_release_deadline_s = int(train.dwell_end_clock_s) + max(0, int(extra_hold))
        except Exception:
            pass

    def _depart_from_dwell(self, train: Train, sim_clock_s: int):
        """停站结束，进入下一站运行。"""
        if train.state != "DWELL":
            return
        try:
            si = int(train.dwell_stop_i)
            if train.actual_dep_s and 0 <= si < len(train.actual_dep_s) and train.actual_dep_s[si] is None:
                train.actual_dep_s[si] = int(sim_clock_s)
            _record_stop_semantics(
                train,
                si,
                event_semantics="stop",
                movement_semantics="stop_departure",
                passby_role=(str(getattr(train, "passby_role", "") or "none")),
                passby_skip_stop=False,
                track_role=str(getattr(train, "track_slot", "") or "UNKNOWN"),
                source="runtime_stop_departure",
            )
        except Exception:
            pass
        # Pass-by: release station slot occupancy
        try:
            self._release_station_slot(train)
        except Exception:
            pass

        # Pass-by: clear plan if leaving the planned pass-by station
        try:
            st_idx = int(getattr(train, "dwell_station_idx", -1))
            if st_idx >= 0 and int(getattr(train, "passby_station_idx", -1)) == int(st_idx):
                self._cancel_active_passby_for_front(train, int(st_idx), int(sim_clock_s), reason="front_departed")
                train.passby_role = None
                train.passby_skip_stop = False
                train.passby_station_idx = -1
                train.passby_partner = None
                train.passby_hold_active = False
                train.passby_released = False
                train.pending_main_release = False
                train.pending_main_release_time_s = -1
                train.passby_release_deadline_s = -1
        except Exception:
            pass

        try:
            train.dwell_station_idx = -1
            train.track_slot = "MAIN"
            train.pending_main_release = False
            train.pending_main_release_time_s = -1
        except Exception:
            pass

        train.speed_kmh = 0.0
        train.state = "RUN"
        train.dwell_stop_i = -1
        train.dwell_extra_s = 0

        train.route_i += 1
        if train.route_i >= len(train.route_station_indices):
            train.state = "REMOVED"
            return

        # 更新下一目标站计划到达
        if train.stop_points and 0 <= train.route_i < len(train.stop_points):
            nxt = train.stop_points[train.route_i]
            if nxt.arr_sched_s is not None:
                train.arr_sched_s = int(nxt.arr_sched_s)
            elif nxt.dep_sched_s is not None:
                train.arr_sched_s = int(nxt.dep_sched_s)

        # Sync EOA cache to the new leg target to avoid transient ATP=0 around DWELL->RUN switch
        try:
            train._cached_eoa_km = float(self._train_target_km(train))
        except Exception:
            pass

        # Reset dispatcher decision for new leg
        try:
            train.dispatch_choice = None
            train.dispatch_choice_stop_i = -1
            train.dispatch_prompted_stop_i = -1
        except Exception:
            pass

    def _update_dwell_trains(self, sim_clock_s: int):
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._update_dwell_trains(int(sim_clock_s))
        return None

    def _spawn_due_trains(self, sim_clock_s: int):
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng.spawn_due_trains(int(sim_clock_s))
        return False

    def _compute_eoa_km_for_train(self, idx_in_sorted: int, sorted_trains: List[Train]) -> float:
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._compute_eoa_km_for_train(int(idx_in_sorted), sorted_trains)
        return 0.0

    def _speed_limit_at_kmh(self, x_km: float, sim_clock_s: int) -> float:
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._speed_limit_at_kmh(float(x_km), int(sim_clock_s))
        return float(self.cfg.line_speed_limit_kmh)

    def _tsr_active_here(self, x_km: float, sim_clock_s: int) -> Optional[TSREvent]:
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._tsr_active_here(float(x_km), int(sim_clock_s))
        return None

    def _get_speed_limit_table(self, sim_clock_s: int) -> Tuple[List[float], List[float]]:
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._get_speed_limit_table(int(sim_clock_s))
        return [float(self.line_start_km), float(self.line_end_km)], [float(self.cfg.line_speed_limit_kmh)]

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
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._speed_limit_supervision_kmh(train, int(sim_clock_s))
        return float(self.cfg.line_speed_limit_kmh)

    def _atp_vmax_kmh(self, train: Train, eoa_km: float, sim_clock_s: int) -> float:
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._atp_vmax_kmh(train, float(eoa_km), int(sim_clock_s))
        return 0.0

    def _ato_vcmd_kmh(self, train: Train, sim_clock_s: int) -> float:
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._ato_vcmd_kmh(train, int(sim_clock_s))
        return 0.0

    def _estimate_eta_for_train(self, train: Train, sim_clock_s: int) -> Optional[int]:
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._estimate_eta_for_train(train, int(sim_clock_s))
        return None

    def _calc_accel_kmhps(self, train: Train, v_cmd_kmh: float, v_atp_max_kmh: float) -> float:
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._calc_accel_kmhps(train, float(v_cmd_kmh), float(v_atp_max_kmh))
        return 0.0

    def _integrate_train(self, train: Train, dt: float, accel_kmhps: float, sim_clock_s: int):
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._integrate_train(train, float(dt), float(accel_kmhps), int(sim_clock_s))
        return None

    def _remove_finished_trains(self):
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng.remove_finished_trains()
        return 0

    def _stash_completed_run(self, t: Train):
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._stash_completed_run(t)
        return None

    def _gather_run_records(self) -> List[TrainRunRecord]:
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng.gather_run_records()
        recs: List[TrainRunRecord] = []
        recs.extend(self.completed_runs.values())
        for t in self.trains:
            if not getattr(t, "stop_points", None):
                continue
            recs.append(
                TrainRunRecord(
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
                )
            )
        uniq: Dict[str, TrainRunRecord] = {}
        for r in recs:
            uniq[r.train_no] = r
        return list(uniq.values())

    def _stats_from_errors(errs: List[int], on_time_threshold_s: int) -> dict:
        """对误差序列（秒）计算统计。errs 可为正负。"""
        if not errs:
            return {
                "n": 0,
                "mae": None,
                "rmse": None,
                "p50_abs": None,
                "p90_abs": None,
                "max_late": None,
                "on_time_rate": None,
            }
        n = len(errs)
        abs_err = sorted([abs(int(x)) for x in errs])
        sq = [float(x) * float(x) for x in errs]
        mae = float(sum(abs_err)) / float(n)
        rmse = float(math.sqrt(sum(sq) / float(n)))
        p50 = abs_err[int((n - 1) * 0.50)]
        p90 = abs_err[int((n - 1) * 0.90)]
        max_late = int(max([0] + [int(x) for x in errs]))
        on_time = sum(1 for x in errs if abs(int(x)) <= int(on_time_threshold_s))
        on_time_rate = float(on_time) / float(n)
        return {
            "n": n,
            "mae": mae,
            "rmse": rmse,
            "p50_abs": int(p50),
            "p90_abs": int(p90),
            "max_late": max_late,
            "on_time_rate": on_time_rate,
        }

    def _build_results_rows(self) -> List[dict]:
        """生成 results_summary.csv 的行集合（每车×每站一行）。"""
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng.build_results_rows()
        return build_results_rows(
            recs=self._gather_run_records(),
            stations=self.stations,
            run_id=self.run_id or "",
            format_clock=self._format_clock,
        )

    def _compute_kpi(self) -> dict:
        """计算 KPI 与 rows（用于导出 kpi.json / results_summary.csv）。"""
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng.compute_kpi_payload()
        rows = self._build_results_rows()
        report = compute_kpi_report(
            rows=rows,
            cfg=self.cfg,
            run_id=self.run_id or "",
            timetable_path=self.timetable_path or "",
            preset_info={
                "line_preset": getattr(self, "line_preset_var", None).get() if hasattr(self, "line_preset_var") else "",
                "speed_profile_preset": getattr(self, "speed_profile_var", None).get() if hasattr(self, "speed_profile_var") else "",
                "tsr_scenario": getattr(self, "tsr_scenario_var", None).get() if hasattr(self, "tsr_scenario_var") else "",
                "dwell_scenario": getattr(self, "dwell_scenario_var", None).get() if hasattr(self, "dwell_scenario_var") else "",
            },
        )
        report["kpi"]["kpi"]["smoothness"] = aggregate_smoothness_from_records(self._gather_run_records())
        return report

    def _export_kpi_reports(self, out_dir: str) -> Tuple[str, str]:
        """导出原始 KPI 报表、审计日志，以及按当前语言生成的阅读版工作簿。"""
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng.export_kpi_reports(out_dir)
        payload = self._compute_kpi()
        rows = payload["rows"]
        self._last_results_rows = rows
        kpi = payload["kpi"]
        self._kpi_cache = kpi

        tree = self._ensure_export_tree(out_dir)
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
                    "run_id": str(self.run_id or ""),
                    "n_records": len(self._gather_run_records()),
                }
                safe_write_json(os.path.join(debug_dir, "kpi_debug.json"), dbg)
            except Exception:
                pass

        self._last_station_event_log_path = ""
        self._last_passby_decision_log_path = ""
        self._last_disturbance_audit_csv_path = ""
        station_events: List[dict] = []
        decision_rows = list(getattr(self, "passby_decision_log", []) or [])
        try:
            station_events = build_station_event_log(rows=rows, format_clock=self._format_clock)
            event_fields = list(station_events[0].keys()) if station_events else [
                "run_id", "train_no", "stop_idx", "station_id", "station_name",
                "event_kind", "sim_time_s", "sim_time", "event_semantics", "movement_semantics",
                "passby_role", "passby_skip_stop", "station_track_role", "semantics_source",
                "has_real_dwell", "arr_sim_s", "dep_sim_s", "dwell_sim_s",
                "station_event_seq", "prev_event_kind", "prev_train_no", "delta_from_prev_s",
            ]
            with open(station_event_csv_path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=event_fields)
                w.writeheader()
                for ev in station_events:
                    w.writerow(ev)
            self._last_station_event_log_path = station_event_csv_path
        except Exception:
            self._last_station_event_log_path = ""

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
            self._last_passby_decision_log_path = passby_decision_csv_path
        except Exception:
            self._last_passby_decision_log_path = ""

        try:
            self._last_disturbance_audit_csv_path, _dist_script_snapshot_path = self._write_disturbance_audit_files(out_dir=out_dir)
        except Exception:
            self._last_disturbance_audit_csv_path = ""
            _dist_script_snapshot_path = ""
        try:
            self._last_run_graph_paths = self._export_run_graph_files(out_dir=out_dir, rows=rows)
        except Exception:
            self._last_run_graph_paths = []
        try:
            self._last_heatmap_paths = self._export_delay_heatmap_files(out_dir=out_dir, rows=rows)
        except Exception:
            self._last_heatmap_paths = []
        try:
            self._last_copied_inputs = self._maybe_copy_inputs(out_dir=out_dir)
        except Exception:
            self._last_copied_inputs = []

        perf = self._get_perf_summary()
        scenario = self._build_current_scenario_context()
        readable_path = ""
        try:
            readable_path = self._write_localized_readable_workbook(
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
                self._write_export_error_log(out_dir, "export_readable_report_sync", err=e, tb_text=traceback.format_exc())
            except Exception:
                pass
            readable_path = ""
        self._last_readable_report_path = readable_path

        self._last_manifest_path = ""
        try:
            extra = []
            extra.extend(list(getattr(self, "_last_run_graph_paths", []) or []))
            extra.extend(list(getattr(self, "_last_heatmap_paths", []) or []))
            if getattr(self, "_last_station_event_log_path", ""):
                extra.append(str(getattr(self, "_last_station_event_log_path", "")))
            if getattr(self, "_last_passby_decision_log_path", ""):
                extra.append(str(getattr(self, "_last_passby_decision_log_path", "")))
            if getattr(self, "_last_disturbance_audit_csv_path", ""):
                extra.append(str(getattr(self, "_last_disturbance_audit_csv_path", "")))
            if str(locals().get("_dist_script_snapshot_path", "") or ""):
                extra.append(str(locals().get("_dist_script_snapshot_path", "") or ""))
            extra.extend(list(getattr(self, "_last_copied_inputs", []) or []))
            if readable_path:
                extra.append(readable_path)
            self._last_manifest_path = self._export_manifest_and_metrics(
                out_dir=out_dir,
                csv_path=csv_path,
                json_path=json_path,
                kpi=kpi,
                extra_artifacts=extra,
                perf_override=perf,
            )
        except Exception as e:
            self._last_manifest_path = ""
            try:
                self._write_export_error_log(out_dir, "export_manifest_sync", err=e, tb_text=traceback.format_exc())
            except Exception:
                pass

        return csv_path, json_path

    def _is_export_job_running(self) -> bool:
        try:
            return bool(getattr(self, "_export_job_active", False))
        except Exception:
            return False

    def _start_export_job(self, title: str, worker_fn, done_fn):
        """Run worker_fn(progress_cb, is_cancelled)->result in background thread."""
        if self._is_export_job_running():
            try:
                self._headless_notice("warning", self.tr("err_export_in_progress_msg"))
            except Exception:
                pass
            return

        self._export_job_active = True
        self._export_cancel_event = threading.Event()
        self._export_queue = queue.Queue()

        win, lbl, pb = self._create_export_progress_window(title)
        self._export_progress_win = win
        self._export_progress_lbl = lbl
        self._export_progress_pb = pb

        def _progress(pct: int, msg: str):
            try:
                self._export_queue.put(("progress", int(pct), str(msg)))
            except Exception:
                pass

        def _is_cancelled() -> bool:
            try:
                return bool(self._export_cancel_event.is_set())
            except Exception:
                return False

        def _runner():
            try:
                # Use non-interactive backend for background export (avoid TkAgg issues)
                try:
                    plt.switch_backend("Agg")
                except Exception:
                    pass
                res = worker_fn(_progress, _is_cancelled)
                self._export_queue.put(("done", res))
            except ExportCancelled:
                self._export_queue.put(("cancel", None))
            except Exception as e:
                tb = traceback.format_exc()
                self._export_queue.put(("error", (str(e), tb)))

        th = threading.Thread(target=_runner, daemon=True)
        th.start()

        def _poll():
            try:
                while True:
                    typ, payload = self._export_queue.get_nowait()
                    if typ == "progress":
                        pct, msg = payload
                        try:
                            self._export_progress_pb["value"] = int(pct)
                        except Exception:
                            pass
                        try:
                            self._export_progress_lbl.config(text=str(msg))
                        except Exception:
                            pass
                    elif typ == "done":
                        self._finish_export_job()
                        try:
                            done_fn(payload)
                        except Exception:
                            pass
                        return
                    elif typ == "cancel":
                        self._finish_export_job()
                        try:
                            self._headless_notice("info", self.tr("msg_export_cancelled"))
                        except Exception:
                            pass
                        return
                    elif typ == "error":
                        self._finish_export_job()
                        msg, tb = payload
                        try:
                            self._headless_notice("error", f"{msg}\n\n{tb}")
                        except Exception:
                            pass
                        return
            except queue.Empty:
                pass
            except Exception:
                pass
            self.root.after(120, _poll)

        self.root.after(120, _poll)

    def _finish_export_job(self):
        try:
            self._export_job_active = False
        except Exception:
            pass
        try:
            if getattr(self, "_export_progress_win", None) is not None:
                self._export_progress_win.destroy()
        except Exception:
            pass
        self._export_progress_win = None
        self._export_progress_lbl = None
        self._export_progress_pb = None
        self._export_queue = None
        self._export_cancel_event = None

    def _export_run_graph_files(self, out_dir: str, rows: List[dict], *, stations_override: Optional[List[StationDef]] = None, export_svg_override: Optional[bool] = None, export_pdf_override: Optional[bool] = None) -> List[str]:
        """
        Generate and save time-distance diagrams (铁路运行图 / 时空图).

        Output:
          - run_graph_actual.png
          - run_graph_plan_overlay.png

        Data source:
          - rows from build_results_rows(): per-train per-stop arrival/departure (plan & actual).
        """
        tree = self._ensure_export_tree(out_dir)
        figures_dir = tree["figures"]

        # Resolve stations list (prefer snapshot override for consistent exports)
        try:
            stations = list(stations_override) if stations_override is not None else list(getattr(self, "stations", []) or [])
        except Exception:
            stations = list(getattr(self, "stations", []) or [])
        try:
            stations.sort(key=lambda s: float(getattr(s, "km", 0.0) or 0.0))
        except Exception:
            pass

        # Station km mapping
        station_km: Dict[str, float] = {}
        station_label: Dict[str, str] = {}
        for s in stations:
            sid = str(getattr(s, "station_id", "") or "")
            station_km[sid] = float(getattr(s, "km", 0.0) or 0.0)
            station_label[sid] = f"{sid} {getattr(s, 'name', sid)}"

        def _sec(v) -> Optional[int]:
            if v is None:
                return None
            if isinstance(v, str):
                v = v.strip()
                if v == "":
                    return None
            try:
                return int(v)
            except Exception:
                return None

        # Group rows by train
        by_train: Dict[str, List[dict]] = {}
        for r in (rows or []):
            tn = str(r.get("train_no", "") or "").strip()
            if not tn:
                continue
            by_train.setdefault(tn, []).append(r)

        trains = sorted(by_train.keys())

        # Consistent color per train (avoid multi-color segments / legend mismatch)
        try:
            cmap = plt.get_cmap("tab20")
            color_map = {tn: cmap(i % getattr(cmap, "N", 20)) for i, tn in enumerate(trains)}
        except Exception:
            color_map = {}

        # Determine time range
        all_times: List[int] = []
        for tn in trains:
            rr = sorted(by_train[tn], key=lambda x: int(x.get("stop_idx", 0) or 0))
            for r in rr:
                for k in ("arr_sim_s", "dep_sim_s", "arr_plan_s", "dep_plan_s"):
                    t = _sec(r.get(k))
                    if t is not None:
                        all_times.append(int(t))

        if not all_times:
            raise RuntimeError("No arrival/departure records found to plot run graph.")

        tmin = min(all_times)
        tmax = max(all_times)
        pad = max(60, int((tmax - tmin) * 0.02))
        xmin = tmin - pad
        xmax = tmax + pad

        # Matplotlib style (CJK font + vector embedding)
        try:
            ensure_mpl_style(prefer_cn_font=getattr(self, "cn_font", None))
        except Exception:
            pass

        def _fmt_tick(v, _pos=None):
            try:
                s = str(self._format_clock(int(v)))
                return s[:5] if len(s) >= 5 else s
            except Exception:
                return ""

        def _plot_one(ax, overlay_plan: bool):
            # Station gridlines
            kms = [float(getattr(s, "km", 0.0) or 0.0) for s in stations]
            for km in kms:
                try:
                    ax.axhline(km, linewidth=0.8, color="0.85")
                except Exception:
                    pass

            for tn in trains:
                rr = sorted(by_train[tn], key=lambda x: int(x.get("stop_idx", 0) or 0))

                def draw_from_times(kind: str, style: dict):
                    n = len(rr)
                    for i in range(n):
                        r = rr[i]
                        sid = str(r.get("station_id", "") or "").strip()
                        km = station_km.get(sid)
                        if km is None:
                            continue

                        arr = _sec(r.get(f"arr_{kind}_s"))
                        dep = _sec(r.get(f"dep_{kind}_s"))
                        # dwell
                        if arr is not None and dep is not None and dep > arr:
                            ax.plot([arr, dep], [km, km], **style)
                        # run to next
                        if i + 1 < n:
                            r2 = rr[i + 1]
                            sid2 = str(r2.get("station_id", "") or "").strip()
                            km2 = station_km.get(sid2)
                            if km2 is None:
                                continue
                            dep_i = dep if dep is not None else arr
                            arr_j = _sec(r2.get(f"arr_{kind}_s"))
                            if dep_i is not None and arr_j is not None:
                                ax.plot([dep_i, arr_j], [km, km2], **style)

                if overlay_plan:
                    draw_from_times(kind="plan", style={"linestyle": "--", "linewidth": 1.0, "alpha": 0.9, "color": "0.6"})

                # actual (no explicit color -> default cycle)
                c = color_map.get(tn)
                st = {"linestyle": "-", "linewidth": 1.6, "alpha": 0.95}
                if c is not None:
                    st["color"] = c
                draw_from_times(kind="sim", style=st)
                # legend handle (explicit color to match segments)
                if c is not None:
                    ax.plot([], [], linestyle="-", linewidth=1.6, alpha=0.95, label=tn, color=c)
                else:
                    ax.plot([], [], linestyle="-", linewidth=1.6, alpha=0.95, label=tn)

            ax.set_xlim(xmin, xmax)
            try:
                if kms:
                    ax.set_ylim(min(kms) - 0.2, max(kms) + 0.2)
            except Exception:
                pass

            try:
                ax.set_yticks(kms)
                ylabels = [
                    station_label.get(str(getattr(s, "station_id", "") or ""), str(getattr(s, "station_id", "")))
                    for s in stations
                ]
                ax.set_yticklabels(ylabels)
            except Exception:
                pass

            ax.xaxis.set_major_formatter(FuncFormatter(_fmt_tick))
            ax.set_xlabel(self.tr("xlabel_time"))
            ax.set_ylabel(self.tr("ylabel_distance"))

            if len(trains) <= 12:
                try:
                    ax.legend(loc="upper left", fontsize=8, ncol=2, frameon=False)
                except Exception:
                    pass

        # Actual-only
        fig = plt.figure(figsize=(12, 6))
        ax = fig.add_subplot(111)
        _plot_one(ax, overlay_plan=False)
        ax.set_title(self.tr("title_run_graph_actual"))
        p1 = os.path.join(figures_dir, "run_graph_actual.png")
        fig.tight_layout()
        fig.savefig(p1, dpi=160)
        p1_svg = ""
        export_svg = False
        if export_svg_override is not None:
            export_svg = bool(export_svg_override)
        else:
            try:
                export_svg = bool(self.export_svg_var.get()) if hasattr(self, "export_svg_var") else bool(getattr(self.cfg, "export_svg_graphs", True))
            except Exception:
                export_svg = False
        if export_svg:
            p1_svg = os.path.join(figures_dir, "run_graph_actual.svg")
            try:
                fig.savefig(p1_svg)
            except Exception:
                p1_svg = ""
        p1_pdf = ""
        export_pdf = False
        if export_pdf_override is not None:
            export_pdf = bool(export_pdf_override)
        else:
            try:
                export_pdf = bool(self.export_pdf_var.get()) if hasattr(self, "export_pdf_var") else bool(getattr(self.cfg, "export_pdf_graphs", True))
            except Exception:
                export_pdf = False
        if export_pdf:
            p1_pdf = os.path.join(figures_dir, "run_graph_actual.pdf")
            try:
                fig.savefig(p1_pdf)
            except Exception:
                p1_pdf = ""
        plt.close(fig)

        # Plan overlay
        fig = plt.figure(figsize=(12, 6))
        ax = fig.add_subplot(111)
        _plot_one(ax, overlay_plan=True)
        ax.set_title(self.tr("title_run_graph_overlay"))
        p2 = os.path.join(figures_dir, "run_graph_plan_overlay.png")
        fig.tight_layout()
        fig.savefig(p2, dpi=160)
        p2_svg = ""
        if export_svg:
            p2_svg = os.path.join(figures_dir, "run_graph_plan_overlay.svg")
            try:
                fig.savefig(p2_svg)
            except Exception:
                p2_svg = ""
        p2_pdf = ""
        if export_pdf:
            p2_pdf = os.path.join(figures_dir, "run_graph_plan_overlay.pdf")
            try:
                fig.savefig(p2_pdf)
            except Exception:
                p2_pdf = ""
        plt.close(fig)

        paths = [p1, p2]
        try:
            if p1_svg:
                paths.append(p1_svg)
            if p2_svg:
                paths.append(p2_svg)
            if p1_pdf:
                paths.append(p1_pdf)
            if p2_pdf:
                paths.append(p2_pdf)
        except Exception:
            pass
        return paths

    def _cfg_to_dict(self) -> dict:
        try:
            fields = getattr(self.cfg, "__dataclass_fields__", {}) or {}
            return {k: getattr(self.cfg, k) for k in fields.keys()}
        except Exception:
            try:
                return dict(getattr(self, "cfg", {}))
            except Exception:
                return {}

    def _get_perf_summary(self) -> dict:
        pr = getattr(self, "_perf_run", None)
        if not isinstance(pr, dict):
            return {}
        ws = pr.get("wall_start", None)
        we = pr.get("wall_end", None)
        try:
            if ws is not None and we is None:
                we = time.perf_counter()
        except Exception:
            pass

        wall = None
        try:
            if ws is not None and we is not None:
                wall = float(we) - float(ws)
        except Exception:
            wall = None

        steps = int(pr.get("steps_running", 0) or 0)
        frames = int(pr.get("frames", 0) or 0)
        dt_real_sum = float(pr.get("dt_real_sum_s", 0.0) or 0.0)
        dt_sim_sum = float(pr.get("dt_sim_sum_s", 0.0) or 0.0)
        avg_ms = None
        if steps > 0:
            avg_ms = (dt_real_sum / steps) * 1000.0

        fps = None
        try:
            if wall and wall > 0 and frames > 0:
                fps = float(frames) / float(wall)
        except Exception:
            fps = None

        peak_rss_mb = get_process_peak_memory_mb()

        return {
            "wall_time_s": wall,
            "frames": frames,
            "steps_running": steps,
            "dt_real_sum_s": dt_real_sum,
            "dt_sim_sum_s": dt_sim_sum,
            "avg_step_real_ms": avg_ms,
            "avg_frame_rate_fps": fps,
            "peak_rss_mb": peak_rss_mb,
        }

    def _paper_key_metrics_from_context(self, kpi: dict, *, run_id: str = "", paper_variant: str = "", recovery_policy: str = "", perf: Optional[dict] = None) -> dict:
        """Extract a compact set of key metrics for quick comparison across runs."""
        out = {
            "run_id": str(run_id or getattr(self, "run_id", "") or ""),
            "paper_variant": str(paper_variant or getattr(self, "paper_variant_code", "") or str(getattr(self.cfg, "paper_variant", "")) or ""),
            "recovery_policy": str(recovery_policy or getattr(self, "recovery_policy_code", "") or ""),
        }
        try:
            kk = (kpi or {}).get("kpi", {}) if isinstance(kpi, dict) else {}
            arr = kk.get("arrival", {}) or {}
            sec = kk.get("section", {}) or {}
            out.update({
                "arrival_mae_s": arr.get("mae", None),
                "arrival_p90_abs_s": arr.get("p90_abs", None),
                "arrival_max_late_s": arr.get("max_late", None),
                "arrival_on_time_rate": arr.get("on_time_rate", None),
                "section_mae_s": sec.get("mae", None),
                "section_p90_abs_s": sec.get("p90_abs", None),
                "section_max_late_s": sec.get("max_late", None),
                "section_on_time_rate": sec.get("on_time_rate", None),
            })
        except Exception:
            pass
        try:
            perf_obj = dict(perf or {}) if isinstance(perf, dict) else self._get_perf_summary()
            out.update({
                "wall_time_s": perf_obj.get("wall_time_s", None),
                "steps_running": perf_obj.get("steps_running", None),
                "avg_step_real_ms": perf_obj.get("avg_step_real_ms", None),
                "avg_frame_rate_fps": perf_obj.get("avg_frame_rate_fps", None),
                "peak_rss_mb": perf_obj.get("peak_rss_mb", None),
            })
        except Exception:
            pass
        return out

    def _paper_key_metrics(self, kpi: dict) -> dict:
        return self._paper_key_metrics_from_context(kpi)

    def _write_paper_metrics_csv(self, csv_path: str, metrics: dict) -> None:
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list((metrics or {}).keys()))
            w.writeheader()
            w.writerow(metrics or {})

    def _write_export_error_log(self, out_dir: str, context: str, *, err: Optional[BaseException] = None, tb_text: str = "") -> str:
        if not out_dir:
            return ""
        try:
            debug_dir = self._ensure_export_tree(out_dir)["debug"]
            path = os.path.join(debug_dir, "export_error_traceback.txt")
            lines = [
                f"context: {context}",
                f"timestamp_utc: {utc_now_iso()}",
                f"app_version: {APP_VERSION}",
            ]
            if err is not None:
                lines.append(f"error: {type(err).__name__}: {err}")
            lines.append("")
            lines.append(tb_text or traceback.format_exc())
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            return path
        except Exception:
            return ""

    def _ensure_run_paper_metrics(self, run_dir: str, manifest: Optional[dict] = None) -> Tuple[Optional[dict], str]:
        paper_metrics_path = os.path.join(run_dir, "paper_metrics.json")
        if os.path.isfile(paper_metrics_path):
            try:
                with open(paper_metrics_path, "r", encoding="utf-8") as f:
                    obj = json.load(f)
                if isinstance(obj, dict):
                    return obj, "exists"
            except Exception:
                pass

        manifest_obj = manifest if isinstance(manifest, dict) else {}
        if not manifest_obj:
            manifest_path = os.path.join(run_dir, "run_manifest.json")
            if os.path.isfile(manifest_path):
                try:
                    with open(manifest_path, "r", encoding="utf-8") as f:
                        manifest_obj = json.load(f)
                except Exception:
                    manifest_obj = {}

        kpi_path = os.path.join(run_dir, "kpi.json")
        if not os.path.isfile(kpi_path):
            return None, "missing_kpi"
        try:
            with open(kpi_path, "r", encoding="utf-8") as f:
                kpi_obj = json.load(f)
        except Exception:
            return None, "invalid_kpi"

        scenario = (manifest_obj.get("scenario", {}) or {}) if isinstance(manifest_obj, dict) else {}
        perf = (manifest_obj.get("performance", {}) or {}) if isinstance(manifest_obj, dict) else {}
        metrics = self._paper_key_metrics_from_context(
            kpi_obj if isinstance(kpi_obj, dict) else {},
            run_id=str((manifest_obj.get("run_id") if isinstance(manifest_obj, dict) else "") or ""),
            paper_variant=str(scenario.get("paper_variant") or ""),
            recovery_policy=str(scenario.get("recovery_policy") or ""),
            perf=perf if isinstance(perf, dict) else None,
        )
        try:
            safe_write_json(paper_metrics_path, metrics)
            os.makedirs(os.path.join(run_dir, "reports"), exist_ok=True)
            self._write_paper_metrics_csv(os.path.join(run_dir, "reports", "paper_metrics.csv"), metrics)
            return metrics, "rebuilt_from_kpi"
        except Exception:
            self._write_export_error_log(run_dir, "rebuild_paper_metrics", tb_text=traceback.format_exc())
            return None, "rebuild_failed"

    def _maybe_copy_inputs(self, out_dir: str, *, enabled_override: Optional[bool] = None) -> List[str]:
        copied: List[str] = []
        enabled = False
        if enabled_override is not None:
            enabled = bool(enabled_override)
        try:
            if enabled_override is None:
                enabled = bool(getattr(self, "copy_inputs_var", None).get()) if hasattr(self, "copy_inputs_var") else bool(getattr(self.cfg, "copy_inputs_to_run_dir", False))
        except Exception:
            enabled = False
        if not enabled:
            return copied

        try:
            inp_dir = os.path.join(out_dir, "inputs")
            os.makedirs(inp_dir, exist_ok=True)

            tt = getattr(self, "timetable_path", None)
            if tt and os.path.isfile(str(tt)):
                dst = os.path.join(inp_dir, os.path.basename(str(tt)))
                shutil.copy2(str(tt), dst)
                copied.append(dst)

            lj = getattr(self, "_custom_line_json_path", None)
            if lj and os.path.isfile(str(lj)):
                dst = os.path.join(inp_dir, os.path.basename(str(lj)))
                shutil.copy2(str(lj), dst)
                copied.append(dst)

            ds = getattr(self, "_last_loaded_disturbance_script_path", None)
            if ds and os.path.isfile(str(ds)):
                dst = os.path.join(inp_dir, os.path.basename(str(ds)))
                shutil.copy2(str(ds), dst)
                copied.append(dst)
        except Exception:
            pass

        return copied

    def _export_delay_heatmap_files(self, out_dir: str, rows: List[dict], *, stations_override: Optional[List[StationDef]] = None, export_svg_override: Optional[bool] = None, export_pdf_override: Optional[bool] = None) -> List[str]:
        """Export delay propagation heatmaps (arrival/departure errors)."""
        tree = self._ensure_export_tree(out_dir)
        figures_dir = tree["figures"]
        stations = list(stations_override) if stations_override is not None else (getattr(self, "stations", []) or [])

        station_ids = [str(getattr(s, "station_id", "") or "") for s in (stations or [])]
        station_labels = [f"{str(getattr(s, 'station_id', '') or '')} {str(getattr(s, 'name', '') or '')}".strip() for s in (stations or [])]
        station_id_set = set(station_ids)

        by_train: Dict[str, List[dict]] = {}
        for r in (rows or []):
            tn = str(r.get("train_no", "") or "").strip()
            sid = str(r.get("station_id", "") or "").strip()
            if not tn or not sid:
                continue
            if station_id_set and sid not in station_id_set:
                continue
            by_train.setdefault(tn, []).append(r)

        trains = list(by_train.keys())

        def _to_int(v):
            if v is None or v == "":
                return None
            try:
                return int(v)
            except Exception:
                try:
                    return int(float(v))
                except Exception:
                    return None

        def _train_sort_key(tn: str) -> int:
            rr = by_train.get(tn, []) or []
            dep = None
            for r in rr:
                if _to_int(r.get("stop_idx")) == 0:
                    dep = _to_int(r.get("dep_plan_s")) or _to_int(r.get("dep_sim_s"))
                    if dep is not None:
                        break
            if dep is None:
                deps = [_to_int(r.get("dep_sim_s")) for r in rr if _to_int(r.get("dep_sim_s")) is not None]
                dep = min(deps) if deps else 0
            return int(dep)

        trains.sort(key=_train_sort_key)

        if not trains or not station_ids:
            return []

        e_arr_map: Dict[Tuple[str, str], float] = {}
        e_dep_map: Dict[Tuple[str, str], float] = {}
        for tn in trains:
            for r in (by_train.get(tn, []) or []):
                sid = str(r.get("station_id", "") or "").strip()
                ea = _to_int(r.get("e_arr_s"))
                ed = _to_int(r.get("e_dep_s"))
                if sid:
                    if ea is not None:
                        e_arr_map[(sid, tn)] = float(ea)
                    if ed is not None:
                        e_dep_map[(sid, tn)] = float(ed)

        def _build_matrix(m: Dict[Tuple[str, str], float]) -> np.ndarray:
            mat = np.full((len(station_ids), len(trains)), np.nan, dtype=float)
            for i, sid in enumerate(station_ids):
                for j, tn in enumerate(trains):
                    if (sid, tn) in m:
                        mat[i, j] = float(m[(sid, tn)])
            return mat

        def _plot(mat: np.ndarray, title: str, fname_base: str) -> List[str]:
            paths: List[str] = []
            w = max(8.0, min(22.0, 0.45 * len(trains) + 4.0))
            h = max(4.5, min(14.0, 0.35 * len(station_ids) + 3.0))
            fig, ax = plt.subplots(figsize=(w, h))
            masked = np.ma.masked_invalid(mat)
            im = ax.imshow(masked, aspect="auto", interpolation="nearest", cmap="RdBu_r")
            ax.set_title(title)
            ax.set_xlabel("Train")
            ax.set_ylabel("Station")

            if len(trains) > 30:
                step = int(math.ceil(len(trains) / 30.0))
                xt = list(range(0, len(trains), step))
                ax.set_xticks(xt)
                ax.set_xticklabels([trains[k] for k in xt], rotation=45, ha="right")
            else:
                ax.set_xticks(list(range(len(trains))))
                ax.set_xticklabels(trains, rotation=45, ha="right")

            ax.set_yticks(list(range(len(station_labels))))
            ax.set_yticklabels(station_labels)

            cbar = fig.colorbar(im, ax=ax, shrink=0.9)
            cbar.set_label("Error (s)  (+late, -early)")
            fig.tight_layout()

            png_path = os.path.join(figures_dir, f"{fname_base}.png")
            fig.savefig(png_path, dpi=180)
            paths.append(png_path)

            export_svg = False
            if export_svg_override is not None:
                export_svg = bool(export_svg_override)
            else:
                try:
                    export_svg = bool(getattr(self, "export_svg_var", None).get()) if hasattr(self, "export_svg_var") else bool(getattr(self.cfg, "export_svg_graphs", True))
                except Exception:
                    export_svg = False
            if export_svg:
                svg_path = os.path.join(figures_dir, f"{fname_base}.svg")
                fig.savefig(svg_path)
                paths.append(svg_path)

            export_pdf = False
            if export_pdf_override is not None:
                export_pdf = bool(export_pdf_override)
            else:
                try:
                    export_pdf = bool(getattr(self, "export_pdf_var", None).get()) if hasattr(self, "export_pdf_var") else bool(getattr(self.cfg, "export_pdf_graphs", True))
                except Exception:
                    export_pdf = False
            if export_pdf:
                pdf_path = os.path.join(figures_dir, f"{fname_base}.pdf")
                fig.savefig(pdf_path)
                paths.append(pdf_path)

            plt.close(fig)
            return paths

        paths: List[str] = []
        try:
            paths.extend(_plot(_build_matrix(e_arr_map), self.tr("title_delay_heatmap_arr"), "delay_heatmap_arr"))
        except Exception:
            pass
        try:
            paths.extend(_plot(_build_matrix(e_dep_map), self.tr("title_delay_heatmap_dep"), "delay_heatmap_dep"))
        except Exception:
            pass
        return paths

    def _export_manifest_and_metrics(self, out_dir: str, csv_path: str, json_path: str, kpi: dict, extra_artifacts: List[str], *, scenario_override: Optional[dict] = None, app_version_tag: str = APP_VERSION, cfg_override: Optional[Any] = None, perf_override: Optional[dict] = None) -> str:
        tree = self._ensure_export_tree(out_dir)
        reports_dir = tree["reports"]
        snapshots_dir = tree["snapshots"]

        tt_path = str(getattr(self, "timetable_path", "") or "")
        line_json_path = str(getattr(self, "_custom_line_json_path", "") or "")

        inputs = {
            "timetable": {
                "path": tt_path or None,
                "sha256": sha256_file(tt_path) if tt_path else None,
                "size_bytes": os.path.getsize(tt_path) if tt_path and os.path.isfile(tt_path) else None,
            },
            "line_json": {
                "path": line_json_path or None,
                "sha256": sha256_file(line_json_path) if line_json_path else None,
                "size_bytes": os.path.getsize(line_json_path) if line_json_path and os.path.isfile(line_json_path) else None,
            },
        }

        scenario = None
        if scenario_override is not None:
            try:
                scenario = dict(scenario_override)
            except Exception:
                scenario = scenario_override
        if scenario is None:
            scenario = self._build_current_scenario_context()

        perf = dict(perf_override or {}) if isinstance(perf_override, dict) else self._get_perf_summary()

        cfg_obj = cfg_override if cfg_override is not None else self.cfg
        try:
            fields = getattr(cfg_obj, "__dataclass_fields__", {}) or {}
            cfg_dict = {k: getattr(cfg_obj, k) for k in fields.keys()}
        except Exception:
            try:
                cfg_dict = dict(cfg_obj)
            except Exception:
                cfg_dict = self._cfg_to_dict()

        def _rel(p: Optional[str]) -> Optional[str]:
            if not p:
                return None
            try:
                return os.path.relpath(str(p), out_dir)
            except Exception:
                return str(p)

        artifacts = {
            "results_csv": _rel(csv_path),
            "kpi_json": _rel(json_path),
            "extra": [_rel(p) for p in (extra_artifacts or [])],
        }

        config_hash = sha256_json_obj(cfg_dict)
        scenario_hash = sha256_json_obj(scenario)
        inputs_hash = sha256_json_obj(inputs)
        source_hash = current_source_sha256()

        manifest = {
            "run_id": str(getattr(self, "run_id", "") or ""),
            "timestamp_utc": utc_now_iso(),
            "app": {"version_tag": str(app_version_tag), "app_version": APP_VERSION, "file_stem": APP_FILE_STEM, "source_sha256": source_hash},
            "platform": {"python": sys.version, "platform": platform.platform()},
            "inputs": inputs,
            "scenario": scenario,
            "config": cfg_dict,
            "reproducibility": {
                "config_sha256": config_hash,
                "scenario_sha256": scenario_hash,
                "inputs_sha256": inputs_hash,
                "source_sha256": source_hash,
            },
            "performance": perf,
            "artifacts": artifacts,
        }

        manifest_path = os.path.join(out_dir, "run_manifest.json")
        safe_write_json(manifest_path, manifest)
        safe_write_json(os.path.join(snapshots_dir, "config_snapshot.json"), cfg_dict)
        safe_write_json(os.path.join(snapshots_dir, "scenario_snapshot.json"), scenario)
        safe_write_json(os.path.join(snapshots_dir, "reproducibility.json"), manifest.get("reproducibility", {}))
        safe_write_json(os.path.join(out_dir, "artifact_index.json"), {
            "results_csv": csv_path,
            "kpi_json": json_path,
            "extra_artifacts": list(extra_artifacts or []),
            "manifest": manifest_path,
            "reports_dir": reports_dir,
            "figures_dir": tree["figures"],
            "snapshots_dir": snapshots_dir,
            "debug_dir": tree["debug"],
            "inputs_dir": tree["inputs"],
        })

        metrics = self._paper_key_metrics_from_context(
            kpi if isinstance(kpi, dict) else {},
            run_id=str(getattr(self, "run_id", "") or ""),
            paper_variant=str((scenario or {}).get("paper_variant") or ""),
            recovery_policy=str((scenario or {}).get("recovery_policy") or ""),
            perf=perf if isinstance(perf, dict) else None,
        )
        safe_write_json(os.path.join(out_dir, "paper_metrics.json"), metrics)
        try:
            csvm = os.path.join(reports_dir, "paper_metrics.csv")
            self._write_paper_metrics_csv(csvm, metrics)
        except Exception:
            pass

        try:
            safe_write_json(os.path.join(out_dir, "performance.json"), perf)
            csvp = os.path.join(reports_dir, "performance.csv")
            with open(csvp, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=list(perf.keys()))
                w.writeheader()
                w.writerow(perf)
        except Exception:
            pass

        return manifest_path

    def _write_rows_csv_generic(self, path: str, rows: List[dict]) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        fields: List[str] = []
        seen = set()
        for r in (rows or []):
            for k in list((r or {}).keys()):
                if k not in seen:
                    seen.add(k)
                    fields.append(k)
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in (rows or []):
                w.writerow(r)

    def _safe_float_value(self, value: Any) -> Optional[float]:
        try:
            if value in (None, ""):
                return None
            return float(value)
        except Exception:
            return None

    def _aggregate_experiment_rows(self, rows: List[dict], group_fields: List[str], metric_keys: List[str], *, summary_kind: str = "group") -> List[dict]:
        grouped: Dict[Tuple[Any, ...], List[dict]] = {}
        for row in list(rows or []):
            key = tuple(row.get(f) for f in group_fields)
            grouped.setdefault(key, []).append(dict(row))
        out: List[dict] = []
        for key, grows in grouped.items():
            row: Dict[str, Any] = {"summary_kind": str(summary_kind)}
            for idx, field in enumerate(group_fields):
                row[field] = key[idx]
            row["run_count"] = int(len(grows))
            seeds = sorted({str(r.get("random_seed")) for r in grows if r.get("random_seed") not in (None, "")})
            row["seed_count"] = int(len(seeds))
            row["random_seeds"] = ";".join(seeds)
            suites = sorted({str(r.get("suite_key")) for r in grows if str(r.get("suite_key") or "").strip()})
            row["suite_count"] = int(len(suites))
            row["suite_keys"] = ";".join(suites)
            row["scenario_signature_count"] = int(len({str(r.get("scenario_signature") or "") for r in grows if str(r.get("scenario_signature") or "").strip()}))
            for field in ["scenario_template", "disturbance_script", "paper_variant", "recovery_policy", "railway_profile", "line"]:
                vals = sorted({str(r.get(field)) for r in grows if str(r.get(field) or "").strip()})
                row[f"{field}_count"] = int(len(vals))
                row[f"{field}s"] = ";".join(vals)
            for mk in list(metric_keys or []):
                vals = [self._safe_float_value(r.get(mk)) for r in grows]
                vals = [v for v in vals if v is not None and np.isfinite(v)]
                if not vals:
                    continue
                arr = np.asarray(vals, dtype=float)
                row[f"{mk}_mean"] = float(np.mean(arr))
                row[f"{mk}_std"] = float(np.std(arr)) if arr.size > 1 else 0.0
                row[f"{mk}_min"] = float(np.min(arr))
                row[f"{mk}_p50"] = float(np.percentile(arr, 50))
                row[f"{mk}_p90"] = float(np.percentile(arr, 90))
                row[f"{mk}_max"] = float(np.max(arr))
            out.append(row)
        out.sort(key=lambda x: tuple(str(x.get(f) or "") for f in group_fields))
        return out

    def _short_metric_text(self, value: Any, digits: int = 2) -> str:
        fv = self._safe_float_value(value)
        if fv is None:
            return "NA"
        try:
            return f"{fv:.{digits}f}"
        except Exception:
            return str(value)

    def _build_experiment_paper_summary(self, *, run_rows: List[dict], strategy_rows: List[dict], disturbance_rows: List[dict], scenario_rows: List[dict], rollup_rows: List[dict], diag: dict) -> Tuple[dict, str]:
        summary: Dict[str, Any] = {
            "generated_utc": utc_now_iso(),
            "valid_run_count": int(len(run_rows or [])),
            "candidate_run_dirs": int((diag or {}).get("candidate_run_dirs", 0) or 0),
            "unique_suite_count": int(len({str(r.get("suite_key") or "") for r in (run_rows or []) if str(r.get("suite_key") or "").strip()})),
            "unique_scenario_template_count": int(len({str(r.get("scenario_template") or "") for r in (run_rows or []) if str(r.get("scenario_template") or "").strip()})),
            "unique_disturbance_script_count": int(len({str(r.get("disturbance_script") or "") for r in (run_rows or []) if str(r.get("disturbance_script") or "").strip()})),
            "unique_strategy_count": int(len({f"{str(r.get('paper_variant') or '')}|{str(r.get('recovery_policy') or '')}" for r in (run_rows or [])})),
            "unique_seed_count": int(len({str(r.get("random_seed") or "") for r in (run_rows or []) if str(r.get("random_seed") or "").strip()})),
        }
        def _pick(rows: List[dict], key: str, *, reverse: bool = False) -> Optional[dict]:
            cand = []
            for r in list(rows or []):
                fv = self._safe_float_value(r.get(key))
                if fv is None:
                    continue
                cand.append((fv, r))
            if not cand:
                return None
            cand.sort(key=lambda x: x[0], reverse=bool(reverse))
            return dict(cand[0][1])
        best_mae = _pick(strategy_rows, "arrival_mae_s_mean", reverse=False)
        best_otp = _pick(strategy_rows, "arrival_on_time_rate_mean", reverse=True)
        worst_dist = _pick(disturbance_rows, "arrival_mae_s_mean", reverse=True)
        costliest = _pick(scenario_rows, "wall_time_s_mean", reverse=True)
        robust_candidates = [r for r in list(rollup_rows or []) if int(r.get("seed_count", 0) or 0) > 1]
        most_unstable = _pick(robust_candidates, "arrival_mae_s_std", reverse=True)
        summary["best_strategy_by_arrival_mae"] = best_mae
        summary["best_strategy_by_on_time_rate"] = best_otp
        summary["worst_disturbance_by_arrival_mae"] = worst_dist
        summary["costliest_scenario_by_wall_time"] = costliest
        summary["most_unstable_rollup"] = most_unstable
        lines = [
            "# 实验汇总摘要",
            "",
            f"- 生成时间(UTC)：{summary['generated_utc']}",
            f"- 有效 run 数：{summary['valid_run_count']}",
            f"- 场景模板数：{summary['unique_scenario_template_count']}",
            f"- 扰动脚本数：{summary['unique_disturbance_script_count']}",
            f"- 策略组合数：{summary['unique_strategy_count']}",
            f"- Seed 数：{summary['unique_seed_count']}",
            "",
            "## 核心结论",
        ]
        if best_mae:
            lines.append(f"- 最优到达 MAE 策略：{best_mae.get('paper_variant')} + {best_mae.get('recovery_policy')}，均值 {self._short_metric_text(best_mae.get('arrival_mae_s_mean'))} s。")
        if best_otp:
            lines.append(f"- 正点率最优策略：{best_otp.get('paper_variant')} + {best_otp.get('recovery_policy')}，均值 {self._short_metric_text(best_otp.get('arrival_on_time_rate_mean'), 4)}。")
        if worst_dist:
            lines.append(f"- 扰动影响最重脚本：{worst_dist.get('disturbance_script')}，到达 MAE 均值 {self._short_metric_text(worst_dist.get('arrival_mae_s_mean'))} s。")
        if costliest:
            lines.append(f"- 计算开销最高场景：{costliest.get('scenario_template')}，wall time 均值 {self._short_metric_text(costliest.get('wall_time_s_mean'))} s。")
        if most_unstable:
            lines.append(f"- 多 Seed 波动最大组合：{most_unstable.get('paper_variant')} + {most_unstable.get('recovery_policy')} | {most_unstable.get('disturbance_script')}，arrival MAE 标准差 {self._short_metric_text(most_unstable.get('arrival_mae_s_std'))} s。")
        if len(lines) <= 10:
            lines.append("- 当前样本不足以形成更强的统计结论，建议继续扩充场景、扰动与 seed 组合。")
        return summary, "\n".join(lines) + "\n"

    def _write_experiment_summary_workbook(self, output_dir: str, *, run_rows: List[dict], compare_rows: List[dict], strategy_rows: List[dict], disturbance_rows: List[dict], scenario_rows: List[dict], rollup_rows: List[dict], dimension_rows: List[dict], diag: dict, paper_summary: dict) -> str:
        wb = Workbook()
        ws = wb.active
        ws.title = "run_index"
        self._write_sheet_rows(ws, run_rows)
        mapping = [
            ("strategy_compare", compare_rows),
            ("strategy_summary", strategy_rows),
            ("disturbance_summary", disturbance_rows),
            ("scenario_summary", scenario_rows),
            ("case_rollup", rollup_rows),
            ("dimension_summary", dimension_rows),
        ]
        for sheet_name, rows in mapping:
            wsx = wb.create_sheet(sheet_name[:31])
            self._write_sheet_rows(wsx, rows)
        ws_diag = wb.create_sheet("diagnostics")
        ws_diag.append(["metric", "value"])
        for k, v in self._flatten_nested_dict(diag or {}).items():
            ws_diag.append([k, json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v])
        self._style_workbook_sheet(ws_diag)
        ws_sum = wb.create_sheet("paper_summary")
        ws_sum.append(["metric", "value"])
        for k, v in self._flatten_nested_dict(paper_summary or {}).items():
            ws_sum.append([k, json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v])
        self._style_workbook_sheet(ws_sum)
        out_path = os.path.join(output_dir, "experiment_summary_readable.xlsx")
        wb.save(out_path)
        return out_path

    def _scenario_signature_from_manifest(self, manifest: dict) -> Tuple[str, dict]:
        manifest = manifest if isinstance(manifest, dict) else {}
        inputs = manifest.get("inputs", {}) or {}
        scenario = manifest.get("scenario", {}) or {}
        core = {
            "railway_profile": scenario.get("railway_profile"),
            "line": scenario.get("line"),
            "speed_profile": scenario.get("speed_profile"),
            "tsr": scenario.get("tsr"),
            "dwell": scenario.get("dwell"),
            "recovery_policy": scenario.get("recovery_policy"),
            "forecast_enabled": scenario.get("forecast_enabled"),
        }
        sign_obj = {
            "timetable_sha256": ((inputs.get("timetable", {}) or {}).get("sha256")),
            "line_json_sha256": ((inputs.get("line_json", {}) or {}).get("sha256")),
            "core": core,
        }
        return sha256_json_obj(sign_obj), sign_obj

    def _find_candidate_run_dirs(self, selected_dir: str) -> List[str]:
        selected_dir = str(selected_dir or "")
        if not selected_dir:
            return []
        try:
            base = os.path.basename(os.path.normpath(selected_dir))
        except Exception:
            base = ""
        if str(base).startswith("run_") and os.path.isdir(selected_dir):
            return [selected_dir]

        found: List[str] = []
        seen = set()
        try:
            for root, dirs, _files in os.walk(selected_dir):
                dirs.sort()
                for d in dirs:
                    if not str(d).startswith("run_"):
                        continue
                    rd = os.path.join(root, d)
                    if rd not in seen:
                        seen.add(rd)
                        found.append(rd)
        except Exception:
            return []
        return sorted(found)

    def _format_compare_diag(self, diag: dict) -> str:
        diag = diag if isinstance(diag, dict) else {}
        lang = "zh" if str(getattr(self, "lang_code", "en")) == "zh" else "en"
        if lang == "zh":
            lines = [
                f"候选 run 目录：{diag.get('candidate_run_dirs', 0)}",
                f"有效 run：{diag.get('valid_runs', 0)}",
                f"从 kpi.json 回补 paper_metrics：{diag.get('rebuilt_paper_metrics', 0)}",
                f"缺少 run_manifest：{diag.get('skipped_missing_manifest', 0)}",
                f"run_manifest 解析失败：{diag.get('skipped_invalid_manifest', 0)}",
                f"缺少 paper_metrics 且无法回补：{diag.get('skipped_missing_paper_metrics', 0)}",
                f"paper_metrics / kpi 解析失败：{diag.get('skipped_invalid_paper_metrics', 0)}",
            ]
        else:
            lines = [
                f"Candidate run folders: {diag.get('candidate_run_dirs', 0)}",
                f"Valid runs: {diag.get('valid_runs', 0)}",
                f"paper_metrics rebuilt from kpi.json: {diag.get('rebuilt_paper_metrics', 0)}",
                f"Missing run_manifest: {diag.get('skipped_missing_manifest', 0)}",
                f"Invalid run_manifest: {diag.get('skipped_invalid_manifest', 0)}",
                f"Missing paper_metrics and rebuild failed: {diag.get('skipped_missing_paper_metrics', 0)}",
                f"Invalid paper_metrics / kpi: {diag.get('skipped_invalid_paper_metrics', 0)}",
            ]
        return "\n".join(lines)

    def _slugify_text(self, value: Any) -> str:
        txt = str(value or "").strip().lower()
        txt = re.sub(r"[^0-9a-zA-Z_-]+", "-", txt)
        txt = re.sub(r"-+", "-", txt).strip("-")
        return txt or "case"

    def _experiment_status_text(self, status_code: str) -> str:
        return self.tr({
            "idle": "experiment_batch_status_idle",
            "running": "experiment_batch_status_running",
            "done": "experiment_batch_status_done",
            "cancelled": "experiment_batch_status_cancelled",
            "failed": "experiment_batch_status_failed",
        }.get(str(status_code or "idle"), "experiment_batch_status_idle"))

    def _update_experiment_suite_summary(self):
        try:
            suite_cn = self._normalize_loaded_preset_cn(
                "experiment_suite",
                self.experiment_suite_var.get() if hasattr(self, "experiment_suite_var") else getattr(self, "_current_experiment_suite_cn", "1. 策略对比实验"),
                default_cn=getattr(self, "_current_experiment_suite_cn", "1. 策略对比实验"),
            )
        except Exception:
            suite_cn = getattr(self, "_current_experiment_suite_cn", "1. 策略对比实验")
        preset = EXPERIMENT_SUITE_PRESETS.get(str(suite_cn))
        cases = 0
        if preset is not None:
            cases = max(1, len(list(getattr(preset, "paper_variants", []) or [""])) * len(list(getattr(preset, "disturbance_scripts", []) or [""])) * len(list(getattr(preset, "recovery_policies", []) or [""])) * len(list(getattr(preset, "seed_offsets", []) or [0])))
        status_code = "idle"
        if isinstance(getattr(self, "_batch_experiment_state", None), dict):
            status_code = str(self._batch_experiment_state.get("status", "running") or "running")
        try:
            disp = str(getattr(self, "_experiment_suite_cn_to_disp", {}).get(str(suite_cn), str(suite_cn)))
            self.lbl_experiment_batch_summary.config(text=self.tr("experiment_batch_summary", suite=disp, cases=cases, status=self._experiment_status_text(status_code)))
        except Exception:
            pass

    def _experiment_suite_to_payload(self, suite_cn: str) -> dict:
        preset = EXPERIMENT_SUITE_PRESETS.get(str(suite_cn))
        if preset is None:
            return {}
        return {
            "suite_key": str(preset.suite_key),
            "scenario_template": str(preset.scenario_template),
            "disturbance_scripts": list(getattr(preset, "disturbance_scripts", []) or []),
            "paper_variants": list(getattr(preset, "paper_variants", []) or []),
            "recovery_policies": list(getattr(preset, "recovery_policies", []) or []),
            "seed_offsets": list(getattr(preset, "seed_offsets", []) or []),
            "forecast_enabled": getattr(preset, "forecast_enabled", None),
            "export_mc": getattr(preset, "export_mc", None),
            "export_mc_n": getattr(preset, "export_mc_n", None),
            "notes": str(getattr(preset, "notes", "") or ""),
            "tags": list(getattr(preset, "tags", []) or []),
        }

    def _build_experiment_suite_cases(self, suite_cn: str) -> List[dict]:
        suite_cn = self._normalize_loaded_preset_cn("experiment_suite", suite_cn, default_cn="1. 策略对比实验")
        preset = EXPERIMENT_SUITE_PRESETS.get(str(suite_cn))
        if preset is None:
            return []
        try:
            base_seed = int(self.seed_var.get()) if hasattr(self, "seed_var") else int(getattr(self.cfg, "random_seed", 0) or 0)
        except Exception:
            base_seed = int(getattr(self.cfg, "random_seed", 0) or 0)
        disturbance_scripts = list(getattr(preset, "disturbance_scripts", []) or ["0. 无扰动脚本"])
        paper_variants = list(getattr(preset, "paper_variants", []) or ["proposed_eta"])
        recovery_policies = [str(x or "auto") for x in list(getattr(preset, "recovery_policies", []) or ["auto"]) if str(x or "auto") != "advisory"]
        seed_offsets = [int(x or 0) for x in list(getattr(preset, "seed_offsets", []) or [0])]
        cases: List[dict] = []
        idx = 0
        for variant in paper_variants:
            for policy in recovery_policies:
                for script_cn in disturbance_scripts:
                    for seed_offset in seed_offsets:
                        idx += 1
                        seed = int(base_seed) + int(seed_offset)
                        case_name = f"{idx:02d}_{variant}_{policy}_{script_cn}_{seed}"
                        cases.append({
                            "case_no": idx,
                            "case_name": case_name,
                            "suite_key": str(suite_cn),
                            "scenario_template": str(getattr(preset, "scenario_template", "2. 市域铁路基础场景") or "2. 市域铁路基础场景"),
                            "disturbance_script": str(script_cn),
                            "paper_variant": str(variant),
                            "recovery_policy": str(policy),
                            "random_seed": int(seed),
                            "seed_offset": int(seed_offset),
                            "forecast_enabled": getattr(preset, "forecast_enabled", None),
                            "export_mc": getattr(preset, "export_mc", None),
                            "export_mc_n": getattr(preset, "export_mc_n", None),
                        })
        return cases

    def _build_experiment_case_payload(self, case: dict) -> dict:
        template_cn = self._normalize_loaded_preset_cn("scenario_template", case.get("scenario_template"), default_cn="2. 市域铁路基础场景")
        tpl = SCENARIO_TEMPLATE_PRESETS.get(template_cn)
        if tpl is None:
            tpl = SCENARIO_TEMPLATE_PRESETS.get("2. 市域铁路基础场景")
            template_cn = "2. 市域铁路基础场景"
        return {
            "template_key": template_cn,
            "railway_profile_cn": str(getattr(tpl, "railway_profile", "市域铁路优先（轻量）") or "市域铁路优先（轻量）"),
            "line_preset_cn": str(getattr(tpl, "line_preset", "默认：两站 5.0km") or "默认：两站 5.0km"),
            "speed_profile_preset_cn": str(getattr(tpl, "speed_profile_preset", "默认（全线使用线路限速）") or "默认（全线使用线路限速）"),
            "tsr_scenario_cn": str(getattr(tpl, "tsr_scenario", "无TSR") or "无TSR"),
            "dwell_scenario_cn": str(getattr(tpl, "dwell_scenario", "无停站延长") or "无停站延长"),
            "recovery_policy_code": str(case.get("recovery_policy") or getattr(tpl, "recovery_policy", "auto") or "auto"),
            "forecast_enabled": bool(getattr(tpl, "forecast_enabled", False) if case.get("forecast_enabled") is None else case.get("forecast_enabled")),
            "export_mc": bool(getattr(tpl, "export_mc", False) if case.get("export_mc") is None else case.get("export_mc")),
            "export_mc_n": int(getattr(tpl, "export_mc_n", 0) if case.get("export_mc_n") is None else case.get("export_mc_n") or 0),
            "paper_variant_code": str(case.get("paper_variant") or getattr(tpl, "paper_variant", "proposed_eta") or "proposed_eta"),
            "random_seed": int(case.get("random_seed", getattr(self.cfg, "random_seed", 0) or 0) or 0),
            "disturbance_script_cn": str(case.get("disturbance_script") or getattr(tpl, "disturbance_script", "0. 无扰动脚本") or "0. 无扰动脚本"),
        }

    def _update_batch_progress(self, pct: int, msg: str):
        try:
            if self._batch_progress_pb is not None:
                self._batch_progress_pb["value"] = max(0, min(100, int(pct)))
            if self._batch_progress_lbl is not None:
                self._batch_progress_lbl.config(text=str(msg))
        except Exception:
            pass

    def _cancel_batch_experiment(self):
        if not isinstance(getattr(self, "_batch_experiment_state", None), dict):
            return
        self._batch_experiment_state["cancel_requested"] = True
        self._batch_experiment_state["status"] = "cancelled"
        try:
            self._set_running(False)
        except Exception:
            pass
        self._update_experiment_suite_summary()

    def _run_completion_ready(self) -> bool:
        try:
            all_spawned = all(bool(getattr(p, "spawned", False)) for p in (getattr(self, "plans", []) or []))
            return bool(getattr(self, "has_started", False)) and all_spawned and len(getattr(self, "trains", []) or []) == 0
        except Exception:
            return False

    def _build_experiment_summary_payload(self, selected_dir: str, output_dir: Optional[str] = None, progress_cb=None, is_cancelled=None):
        def _noop_progress(_pct, _msg):
            return None
        def _noop_cancel():
            return False
        progress_cb = progress_cb or _noop_progress
        is_cancelled = is_cancelled or _noop_cancel
        try:
            selected_name = os.path.basename(os.path.normpath(selected_dir))
        except Exception:
            selected_name = ""
        output_dir = output_dir or (os.path.dirname(os.path.normpath(selected_dir)) if str(selected_name).startswith("run_") else selected_dir)
        progress_cb(5, self.tr("progress_scan_runs"))
        run_dirs = self._find_candidate_run_dirs(selected_dir)
        diag = {
            "selected_dir": selected_dir,
            "output_dir": output_dir,
            "candidate_run_dirs": len(run_dirs),
            "valid_runs": 0,
            "rebuilt_paper_metrics": 0,
            "skipped_missing_manifest": 0,
            "skipped_invalid_manifest": 0,
            "skipped_missing_paper_metrics": 0,
            "skipped_invalid_paper_metrics": 0,
        }
        run_rows: List[dict] = []
        total = max(1, len(run_dirs))
        for i, rd in enumerate(run_dirs):
            if is_cancelled():
                raise ExportCancelled()
            progress_cb(5 + int(45 * (i + 1) / total), self.tr("progress_scan_runs"))
            manifest_path = os.path.join(rd, "run_manifest.json")
            if not os.path.isfile(manifest_path):
                diag["skipped_missing_manifest"] += 1
                continue
            try:
                with open(manifest_path, "r", encoding="utf-8") as f:
                    manifest = json.load(f)
            except Exception:
                diag["skipped_invalid_manifest"] += 1
                continue
            case_meta = {}
            case_meta_path = os.path.join(rd, "snapshots", "experiment_case.json")
            if os.path.isfile(case_meta_path):
                try:
                    with open(case_meta_path, "r", encoding="utf-8") as f:
                        case_meta = json.load(f) or {}
                except Exception:
                    case_meta = {}
            case_info = dict(case_meta.get("case") or {}) if isinstance(case_meta, dict) else {}
            paper_metrics, pm_status = self._ensure_run_paper_metrics(rd, manifest)
            if paper_metrics is None:
                if pm_status in ("missing_kpi",):
                    diag["skipped_missing_paper_metrics"] += 1
                else:
                    diag["skipped_invalid_paper_metrics"] += 1
                continue
            if pm_status == "rebuilt_from_kpi":
                diag["rebuilt_paper_metrics"] += 1
            scenario_sig, scenario_sig_payload = self._scenario_signature_from_manifest(manifest)
            perf = (manifest.get("performance", {}) or {}) if isinstance(manifest, dict) else {}
            scenario = (manifest.get("scenario", {}) or {}) if isinstance(manifest, dict) else {}
            inputs = (manifest.get("inputs", {}) or {}) if isinstance(manifest, dict) else {}
            definition = (scenario.get("scenario_definition", {}) or {}) if isinstance(scenario, dict) else {}
            disturbance_definition = (scenario.get("disturbance_script_definition", {}) or {}) if isinstance(scenario, dict) else {}
            row = {
                "run_dir": os.path.basename(rd),
                "run_id": manifest.get("run_id"),
                "suite_key": case_info.get("suite_key") or case_meta.get("suite_key") or manifest.get("experiment_suite"),
                "case_no": case_info.get("case_no"),
                "case_name": case_info.get("case_name"),
                "scenario_signature": scenario_sig,
                "scenario_template": case_info.get("scenario_template") or scenario.get("scenario_template") or definition.get("template_display") or definition.get("template_key"),
                "disturbance_script": case_info.get("disturbance_script") or scenario.get("disturbance_script") or disturbance_definition.get("script_display") or definition.get("disturbance_script_display"),
                "paper_variant": paper_metrics.get("paper_variant") or case_info.get("paper_variant") or scenario.get("paper_variant"),
                "recovery_policy": paper_metrics.get("recovery_policy") or case_info.get("recovery_policy") or scenario.get("recovery_policy"),
                "random_seed": case_info.get("random_seed") or definition.get("random_seed") or manifest.get("seed"),
                "seed_offset": case_info.get("seed_offset"),
                "railway_profile": scenario.get("railway_profile"),
                "line": scenario.get("line"),
                "speed_profile": scenario.get("speed_profile"),
                "tsr": scenario.get("tsr"),
                "dwell": scenario.get("dwell"),
                "forecast_enabled": scenario.get("forecast_enabled"),
                "timetable_sha256": ((inputs.get("timetable", {}) or {}).get("sha256")),
                "line_json_sha256": ((inputs.get("line_json", {}) or {}).get("sha256")),
                "wall_time_s": perf.get("wall_time_s"),
                "avg_step_real_ms": perf.get("avg_step_real_ms"),
                "avg_frame_rate_fps": perf.get("avg_frame_rate_fps"),
                "peak_rss_mb": perf.get("peak_rss_mb"),
                "paper_metrics_status": pm_status,
            }
            if isinstance(paper_metrics, dict):
                for k, v in paper_metrics.items():
                    if k not in row:
                        row[k] = v
            row["scenario_signature_payload"] = json.dumps(scenario_sig_payload, ensure_ascii=False, sort_keys=True)
            run_rows.append(row)
            diag["valid_runs"] += 1
        progress_cb(60, self.tr("progress_build_compare"))
        metric_keys = ["arrival_mae_s", "arrival_p90_abs_s", "arrival_max_late_s", "arrival_on_time_rate", "section_mae_s", "section_p90_abs_s", "section_max_late_s", "section_on_time_rate", "wall_time_s", "avg_step_real_ms", "avg_frame_rate_fps", "peak_rss_mb"]
        grouped: Dict[str, List[dict]] = {}
        for r in run_rows:
            grouped.setdefault(str(r.get("scenario_signature", "")), []).append(r)
        compare_rows: List[dict] = []
        for sig, group in grouped.items():
            group_sorted = sorted(group, key=lambda x: (str(x.get("paper_variant", "")), str(x.get("recovery_policy", "")), str(x.get("disturbance_script", "")), str(x.get("random_seed", ""))))
            base = None
            for g in group_sorted:
                if str(g.get("paper_variant", "")) == "proposed_eta":
                    base = g
                    break
            if base is None and group_sorted:
                base = group_sorted[0]
            for g in group_sorted:
                row = dict(g)
                row["baseline_variant"] = base.get("paper_variant") if isinstance(base, dict) else None
                row["baseline_recovery_policy"] = base.get("recovery_policy") if isinstance(base, dict) else None
                row["baseline_disturbance_script"] = base.get("disturbance_script") if isinstance(base, dict) else None
                for mk in metric_keys:
                    cur = g.get(mk)
                    ref = (base or {}).get(mk) if isinstance(base, dict) else None
                    try:
                        dv = None if cur in (None, "") or ref in (None, "") else float(cur) - float(ref)
                    except Exception:
                        dv = None
                    row[f"delta_vs_base_{mk}"] = dv
                compare_rows.append(row)
        progress_cb(75, self.tr("progress_build_compare"))
        strategy_rows = self._aggregate_experiment_rows(run_rows, ["paper_variant", "recovery_policy"], metric_keys, summary_kind="strategy")
        disturbance_rows = self._aggregate_experiment_rows(run_rows, ["disturbance_script"], metric_keys, summary_kind="disturbance")
        scenario_rows = self._aggregate_experiment_rows(run_rows, ["scenario_template", "railway_profile", "line", "scenario_signature"], metric_keys, summary_kind="scenario")
        rollup_rows = self._aggregate_experiment_rows(run_rows, ["scenario_signature", "scenario_template", "disturbance_script", "paper_variant", "recovery_policy"], metric_keys, summary_kind="rollup")
        dimension_rows: List[dict] = []
        for rows in (strategy_rows, disturbance_rows, scenario_rows, rollup_rows):
            dimension_rows.extend(list(rows or []))
        paper_summary, paper_summary_md = self._build_experiment_paper_summary(
            run_rows=run_rows,
            strategy_rows=strategy_rows,
            disturbance_rows=disturbance_rows,
            scenario_rows=scenario_rows,
            rollup_rows=rollup_rows,
            diag=diag,
        )
        os.makedirs(output_dir, exist_ok=True)
        run_index_csv = os.path.join(output_dir, "experiment_run_index.csv")
        run_index_json = os.path.join(output_dir, "experiment_run_index.json")
        compare_csv = os.path.join(output_dir, "strategy_compare.csv")
        compare_json = os.path.join(output_dir, "strategy_compare.json")
        diag_json = os.path.join(output_dir, "strategy_compare_diagnostics.json")
        strategy_summary_csv = os.path.join(output_dir, "experiment_strategy_summary.csv")
        strategy_summary_json = os.path.join(output_dir, "experiment_strategy_summary.json")
        disturbance_summary_csv = os.path.join(output_dir, "experiment_disturbance_summary.csv")
        disturbance_summary_json = os.path.join(output_dir, "experiment_disturbance_summary.json")
        scenario_summary_csv = os.path.join(output_dir, "experiment_scenario_summary.csv")
        scenario_summary_json = os.path.join(output_dir, "experiment_scenario_summary.json")
        rollup_csv = os.path.join(output_dir, "experiment_case_rollup.csv")
        rollup_json = os.path.join(output_dir, "experiment_case_rollup.json")
        dimension_csv = os.path.join(output_dir, "experiment_dimension_summary.csv")
        dimension_json = os.path.join(output_dir, "experiment_dimension_summary.json")
        paper_summary_json = os.path.join(output_dir, "experiment_paper_summary.json")
        paper_summary_md_path = os.path.join(output_dir, "experiment_paper_summary.md")
        safe_write_json(diag_json, diag)
        if not run_rows:
            progress_cb(100, self.tr("progress_done"))
            return {"paths": [], "diag": diag, "output_dir": output_dir}
        self._write_rows_csv_generic(run_index_csv, run_rows)
        safe_write_json(run_index_json, run_rows)
        self._write_rows_csv_generic(compare_csv, compare_rows)
        safe_write_json(compare_json, compare_rows)
        self._write_rows_csv_generic(strategy_summary_csv, strategy_rows)
        safe_write_json(strategy_summary_json, strategy_rows)
        self._write_rows_csv_generic(disturbance_summary_csv, disturbance_rows)
        safe_write_json(disturbance_summary_json, disturbance_rows)
        self._write_rows_csv_generic(scenario_summary_csv, scenario_rows)
        safe_write_json(scenario_summary_json, scenario_rows)
        self._write_rows_csv_generic(rollup_csv, rollup_rows)
        safe_write_json(rollup_json, rollup_rows)
        self._write_rows_csv_generic(dimension_csv, dimension_rows)
        safe_write_json(dimension_json, dimension_rows)
        safe_write_json(paper_summary_json, paper_summary)
        with open(paper_summary_md_path, "w", encoding="utf-8") as f:
            f.write(paper_summary_md)
        workbook_path = self._write_experiment_summary_workbook(
            output_dir,
            run_rows=run_rows,
            compare_rows=compare_rows,
            strategy_rows=strategy_rows,
            disturbance_rows=disturbance_rows,
            scenario_rows=scenario_rows,
            rollup_rows=rollup_rows,
            dimension_rows=dimension_rows,
            diag=diag,
            paper_summary=paper_summary,
        )
        progress_cb(100, self.tr("progress_done"))
        return {"paths": [run_index_csv, run_index_json, compare_csv, compare_json, diag_json, strategy_summary_csv, strategy_summary_json, disturbance_summary_csv, disturbance_summary_json, scenario_summary_csv, scenario_summary_json, rollup_csv, rollup_json, dimension_csv, dimension_json, paper_summary_json, paper_summary_md_path, workbook_path], "diag": diag, "output_dir": output_dir}

    def _begin_next_experiment_case(self):
        state = getattr(self, "_batch_experiment_state", None)
        if not isinstance(state, dict):
            return
        if bool(state.get("cancel_requested", False)):
            self._finalize_experiment_batch(cancelled=True)
            return
        cases = list(state.get("cases", []) or [])
        next_idx = int(state.get("current_idx", -1)) + 1
        if next_idx >= len(cases):
            self._finalize_experiment_batch(cancelled=bool(state.get("cancel_requested", False)))
            return
        case = dict(cases[next_idx])
        state["current_idx"] = next_idx
        state["active_case"] = case
        state["status"] = "running"
        total = max(1, len(cases))
        self._update_batch_progress(int(100 * next_idx / total), self.tr("progress_experiment_run", idx=next_idx + 1, total=total, case=str(case.get("case_name", ""))))
        payload = self._build_experiment_case_payload(case)
        self._apply_scenario_definition_payload(payload)
        self.on_reset()
        self.on_start()
        self._update_experiment_suite_summary()
        self._refresh_buttons()

    def _export_active_experiment_case(self):
        state = getattr(self, "_batch_experiment_state", None)
        if not isinstance(state, dict):
            return
        case = dict(state.get("active_case") or {})
        cases = list(state.get("cases", []) or [])
        idx = int(state.get("current_idx", 0) or 0)
        total = max(1, len(cases))
        self._set_running(False)
        self.btn_pause.config(text=self.tr("btn_pause"))
        self._update_batch_progress(int(100 * (idx + 0.5) / total), self.tr("progress_experiment_export", idx=idx + 1, total=total, case=str(case.get("case_name", ""))))
        case_slug = self._slugify_text(case.get("case_name") or f"case_{idx+1:02d}")
        out_dir = os.path.join(str(state.get("root_dir", "")), f"run_{idx+1:02d}_{case_slug}_{self.run_id}")
        os.makedirs(out_dir, exist_ok=True)
        result_row = dict(case)
        result_row["run_id"] = str(self.run_id or "")
        result_row["run_dir"] = os.path.basename(out_dir)
        result_row["out_dir"] = out_dir
        try:
            csv_path, json_path = self._export_kpi_reports(out_dir)
            result_row.update({
                "status": "done",
                "csv_path": csv_path,
                "json_path": json_path,
                "manifest_path": str(getattr(self, "_last_manifest_path", "") or ""),
                "readable_report": str(getattr(self, "_last_readable_report_path", "") or ""),
            })
            safe_write_json(os.path.join(out_dir, "snapshots", "experiment_case.json"), {
                "suite_key": str(state.get("suite_key", "")),
                "case": result_row,
                "scenario_definition": self._current_scenario_definition(),
            })
        except Exception as e:
            result_row.update({"status": "failed", "error": str(e)})
            try:
                self._write_export_error_log(out_dir, "experiment_case_export", err=e, tb_text=traceback.format_exc())
            except Exception:
                pass
        state.setdefault("results", []).append(result_row)
        self.on_reset()
        self.root.after(10, self._begin_next_experiment_case)

    def _finalize_experiment_batch(self, cancelled: bool = False, err: Optional[str] = None):
        state = getattr(self, "_batch_experiment_state", None)
        if not isinstance(state, dict):
            return
        root_dir = str(state.get("root_dir", "") or "")
        state["status"] = "failed" if err else ("cancelled" if cancelled else "done")
        self._update_batch_progress(100, self.tr("progress_experiment_finalize"))
        paths: List[str] = []
        try:
            batch_manifest = {
                "suite_key": str(state.get("suite_key", "")),
                "started_at": state.get("started_at"),
                "finished_at": utc_now_iso(),
                "status": str(state.get("status", "done")),
                "base_seed": state.get("base_seed"),
                "cases": list(state.get("cases", []) or []),
                "results": list(state.get("results", []) or []),
            }
            manifest_path = os.path.join(root_dir, "experiment_batch_manifest.json")
            safe_write_json(manifest_path, batch_manifest)
            paths.append(manifest_path)
            case_rows = list(state.get("results", []) or [])
            case_csv = os.path.join(root_dir, "experiment_case_index.csv")
            case_json = os.path.join(root_dir, "experiment_case_index.json")
            self._write_rows_csv_generic(case_csv, case_rows)
            safe_write_json(case_json, case_rows)
            paths.extend([case_csv, case_json])
            try:
                summary_payload = self._build_experiment_summary_payload(root_dir, output_dir=root_dir, progress_cb=lambda _p, _m: None, is_cancelled=lambda: False)
                paths.extend(list(summary_payload.get("paths", []) or []))
            except Exception:
                pass
        except Exception as e:
            err = str(err or e)
        try:
            original = state.get("original_scenario")
            if isinstance(original, dict):
                self._apply_scenario_definition_payload(original)
                self.on_reset()
        except Exception:
            pass
        self._finish_batch_progress_window()
        self._batch_experiment_state = None
        self._update_experiment_suite_summary()
        self._refresh_buttons()
        if err:
            try:
                self._headless_notice("error", self.tr("msg_experiment_batch_failed", err=str(err)))
            except Exception:
                pass
            return
        if cancelled:
            try:
                self._headless_notice("info", self.tr("msg_experiment_batch_cancelled", root=root_dir))
            except Exception:
                pass
            return
        uniq_paths = []
        seen = set()
        for p in paths:
            if p and p not in seen:
                seen.add(p)
                uniq_paths.append(p)
        try:
            self._headless_notice("info", self.tr("msg_experiment_batch_done", root=root_dir, files="\n".join(uniq_paths)))
        except Exception:
            pass

    def _batch_experiment_tick(self):
        state = getattr(self, "_batch_experiment_state", None)
        if not isinstance(state, dict):
            return
        if bool(state.get("cancel_requested", False)):
            self._finalize_experiment_batch(cancelled=True)
            return
        if str(state.get("status", "")) == "running" and self._run_completion_ready():
            self._export_active_experiment_case()

    def _get_plot_train_selection(self) -> str:
        """返回下拉列表中选择的车次（非追踪视角用）。"""
        try:
            return str(self.plot_train_var.get() or "").strip()
        except Exception:
            return ""

    def _update_plot_train_choices(self, *, keep_current: bool = True):
        """刷新“绘图车次”下拉列表的候选项。

        - 优先使用时刻表中的列车顺序（self.plans）；
        - 并补充 speed_log 中出现但不在 plans 的车次（兜底）。
        """
        if not hasattr(self, "cmb_plot_train") or not hasattr(self, "plot_train_var"):
            return

        cur = self._get_plot_train_selection() if keep_current else ""

        # 1) 按时刻表顺序
        ordered: list[str] = []
        try:
            for p in getattr(self, "plans", []) or []:
                tn = str(getattr(p, "train_no", "") or "").strip()
                if tn and tn not in ordered:
                    ordered.append(tn)
        except Exception:
            pass

        # 2) 补齐 speed_log 中的车次
        try:
            for tn in sorted(getattr(self, "speed_log", {}).keys()):
                if tn and tn not in ordered:
                    ordered.append(tn)
        except Exception:
            pass

        try:
            self.cmb_plot_train["values"] = ordered
        except Exception:
            return

        if not ordered:
            try:
                self.plot_train_var.set("")
            except Exception:
                pass
            return

        if cur and cur in ordered:
            try:
                self.plot_train_var.set(cur)
            except Exception:
                pass
        else:
            # 默认选第一个（便于“一键绘图”）
            try:
                self.plot_train_var.set(ordered[0])
            except Exception:
                pass

    def _update_disturbance_train_choices(self, *, keep_current: bool = True):
        """刷新“扰动注入-车次”下拉列表候选项（优先用时刻表 plans）。"""
        if not hasattr(self, "cmb_dist_train") or not hasattr(self, "dist_train_var"):
            return
        cur = ""
        try:
            cur = str(self.dist_train_var.get()).strip() if keep_current else ""
        except Exception:
            cur = ""

        ordered: list[str] = []
        try:
            for p in getattr(self, "plans", []) or []:
                tn = str(getattr(p, "train_no", "") or "").strip()
                if tn and tn not in ordered:
                    ordered.append(tn)
        except Exception:
            pass
        try:
            for tr in getattr(self, "trains", []) or []:
                tn = str(getattr(tr, "train_no", "") or "").strip()
                if tn and tn not in ordered:
                    ordered.append(tn)
        except Exception:
            pass

        try:
            self.cmb_dist_train["values"] = ordered
        except Exception:
            return

        if not ordered:
            try:
                self.dist_train_var.set("")
            except Exception:
                pass
            return

        if cur and cur in ordered:
            try:
                self.dist_train_var.set(cur)
            except Exception:
                pass
        else:
            try:
                self.dist_train_var.set(ordered[0])
            except Exception:
                pass

    def _pick_train_for_plot(self):
        """一次只绘制一列车：
        - 追踪视角：返回当前追踪列车（即使采样不足，也提示用户继续运行）；
        - 非追踪视角：优先返回下拉列表选中的车次；
        - 兜底：返回第一个出现过采样的车次。
        """
        # 1) 追踪视角：直接返回追踪车次
        try:
            if self.is_follow_view and self.follow_train is not None:
                tn = str(getattr(self.follow_train, "train_no", "") or "").strip()
                if tn:
                    return tn
        except Exception:
            pass

        # 2) 非追踪视角：使用下拉选择
        try:
            tn = self._get_plot_train_selection()
            if tn:
                return tn
        except Exception:
            pass

        # 3) 兜底：任意出现过采样的车次
        try:
            for k in sorted(self.speed_log.keys()):
                if len(self.speed_log.get(k, [])) > 0:
                    return k
        except Exception:
            pass
        return None

    def on_forecast_toggle(self):
        """启用/关闭滚动预测。关闭时清空缓存。"""
        try:
            self._forecast_accum_s = 0.0
        except Exception:
            pass
        if not bool(self.forecast_enabled_var.get()):
            eng = getattr(self, "engine", None)
            if eng is not None:
                eng.clear_prediction_caches()
            else:
                self._forecast_cache_rows = None
                self._forecast_cache_meta = None
                self._forecast_cache_reset_clock_s = None
                self._prediction_cache_summary_rows = None
                self._prediction_cache_station_rows = None
                self._prediction_cache_point_rows = None
                self._prediction_cache_snapshot = None
                self._prediction_cache_overview = None
                self._forecast_mc_cache_rows = None
                self._forecast_mc_cache_meta = None
                self._forecast_mc_cache_reset_clock_s = None
            self._refresh_prediction_summary_labels()
        try:
            self._update_scenario_definition_summary()
        except Exception:
            pass

    def on_export_mc_toggle(self):
        """导出预测时是否同时导出 MC(P50/P90)。仅影响导出，不影响运行时轻量化。"""
        enabled = False
        try:
            enabled = bool(self.export_mc_var.get())
        except Exception:
            enabled = False
        if enabled:
            try:
                n = int(self.export_mc_n_var.get() or 0)
                if n <= 0:
                    self.export_mc_n_var.set(50)
            except Exception:
                pass
        try:
            if hasattr(self, "spn_export_mc"):
                self.spn_export_mc.config(state=("normal" if enabled else "disabled"))
        except Exception:
            pass
        try:
            self._update_scenario_definition_summary()
        except Exception:
            pass

    def _clone_train_for_forecast(self, tr: Train) -> Train:
        """复制列车状态用于预测推演，避免污染主仿真对象。"""
        sp = copy.deepcopy(list(getattr(tr, "stop_points", []) or []))
        route_station_indices = list(getattr(tr, "route_station_indices", []) or [])
        # 预测推演需要用 actual_arr/dep 保存“预测到发时刻”
        n_stop = len(sp)
        return Train(
            train_no=str(tr.train_no),
            canvas_id=-1,
            head_km=float(getattr(tr, "head_km", 0.0) or 0.0),
            speed_kmh=float(getattr(tr, "speed_kmh", 0.0) or 0.0),
            length_m=float(getattr(tr, "length_m", self.cfg.train_length_m) or self.cfg.train_length_m),
            state=str(getattr(tr, "state", "RUN") or "RUN"),
            arr_sched_s=int(getattr(tr, "arr_sched_s", 0) or 0),
            stop_points=sp,
            actual_arr_s=[None] * n_stop,
            actual_dep_s=[None] * n_stop,
            dwell_extra_by_stop_s=[0] * n_stop,
            route_station_indices=route_station_indices,
            route_i=int(getattr(tr, "route_i", 0) or 0),
            dwell_end_clock_s=int(getattr(tr, "dwell_end_clock_s", 0) or 0),
            dwell_stop_i=int(getattr(tr, "dwell_stop_i", -1) or -1),
            dwell_extra_s=int(getattr(tr, "dwell_extra_s", 0) or 0),
            _cached_eoa_km=float(getattr(tr, "_cached_eoa_km", 0.0) or 0.0),
        )

    def _build_pending_train_for_forecast(self, p: TrainPlan) -> Optional[Train]:
        """从时刻表计划构建“待发(PENDING)”列车对象（预测专用，不污染主仿真）。"""
        try:
            # 由时刻表 stops 构建多站停靠点
            stop_points: List[StopPoint] = []
            for sp in getattr(p, "stops", []) or []:
                key = str(getattr(sp, "station", "") or "").strip()
                idx = getattr(self, "station_key_to_idx", {}).get(key) if hasattr(self, "station_key_to_idx") else None
                if idx is None:
                    continue
                station_id = str(self.stations[int(idx)].station_id).strip()
                stop_points.append(
                    StopPoint(
                        station_key=station_id,
                        station_idx=int(idx),
                        arr_sched_s=getattr(sp, "arr_sched_s", None),
                        dep_sched_s=getattr(sp, "dep_sched_s", None),
                    )
                )

            if len(stop_points) < 2:
                # 回退：起点->终点
                stop_points = [
                    StopPoint(station_key=str(self.stations[0].station_id), station_idx=0, arr_sched_s=None,
                              dep_sched_s=int(p.dep_sched_s)),
                    StopPoint(station_key=str(self.stations[-1].station_id), station_idx=len(self.stations) - 1,
                              arr_sched_s=int(p.arr_sched_s), dep_sched_s=None),
                ]

            route_station_indices = [int(x.station_idx) for x in stop_points]
            route_i = 1 if len(route_station_indices) >= 2 else 0

            head_km = float(self.stations[int(route_station_indices[0])].km) if route_station_indices else float(
                self.stations[0].km)

            # 下一目标站计划到达（若缺失，则回退到终到）
            nxt_arr = None
            if 0 <= route_i < len(stop_points):
                nxt_arr = stop_points[route_i].arr_sched_s or stop_points[route_i].dep_sched_s
            if nxt_arr is None:
                nxt_arr = int(p.arr_sched_s)

            tr = Train(
                train_no=str(p.train_no),
                canvas_id=-1,
                head_km=float(head_km),
                speed_kmh=0.0,
                length_m=float(getattr(self.cfg, "train_length_m", 200.0) or 200.0),
                state="PENDING",
                arr_sched_s=int(nxt_arr),
                stop_points=copy.deepcopy(stop_points),
                actual_arr_s=[None] * len(stop_points),
                actual_dep_s=[None] * len(stop_points),
                dwell_extra_by_stop_s=[0] * len(stop_points),
                route_station_indices=list(route_station_indices),
                route_i=int(route_i),
                dwell_end_clock_s=0,
                dwell_stop_i=-1,
                dwell_extra_s=0,
                _cached_eoa_km=float(head_km),
            )
            return tr
        except Exception:
            return None

    def _forecast_rollout(self, reset_clock_s: int, seed_xor: int = 0) -> Tuple[List[dict], dict]:
        """从当前观测状态出发，向前推演 H，并输出每分钟采样的 ETA/晚点曲线（确定性）。"""
        horizon_s = int(max(0, int(getattr(self.cfg, "forecast_horizon_min", 20) or 20) * 60))
        sample_s = int(max(1, int(getattr(self.cfg, "forecast_sample_period_s", 60) or 60)))
        dt_s = float(getattr(self.cfg, "forecast_dt_s", 1.0) or 1.0)
        if dt_s <= 0:
            dt_s = 1.0

        # 仅预测当前在场列车（后续可扩展：把 horizon 内将要发车的计划也纳入）
        init_trains: List[Train] = [self._clone_train_for_forecast(t) for t in self.trains if
                                    getattr(t, "state", "") != "REMOVED"]
        order = [t.train_no for t in init_trains]
        train_map: Dict[str, Train] = {t.train_no: t for t in init_trains}

        # v2：将 horizon 内“待发车次”纳入预测（以 PENDING 状态参与推演，到点再上线 RUN）
        pending_dep_map: Dict[str, int] = {}
        try:
            for p in getattr(self, "plans", []) or []:
                if getattr(p, "spawned", False):
                    continue
                dep_t = int(getattr(p, "dep_actual_s", getattr(p, "dep_sched_s", 0)) or 0)
                if dep_t <= int(reset_clock_s):
                    continue
                if dep_t > int(reset_clock_s + horizon_s):
                    continue
                trp = self._build_pending_train_for_forecast(p)
                if trp is None:
                    continue
                trp.state = "PENDING"
                setattr(trp, "_pending_dep_clock_s", int(dep_t))
                pending_dep_map[str(trp.train_no)] = int(dep_t)
                train_map[str(trp.train_no)] = trp
        except Exception:
            pending_dep_map = {}

        # 输出顺序：当前在场列车在前；未来待发按 dep 时刻排序
        if pending_dep_map:
            base = [t.train_no for t in init_trains]
            pend_sorted = [k for k, _v in sorted(pending_dep_map.items(), key=lambda kv: kv[1])]
            order = base + pend_sorted

        # 采样时刻（包含 t=0）
        n_k = int(horizon_s // sample_s) + 1
        sample_times = {int(reset_clock_s + k * sample_s) for k in range(n_k)}

        def snap(tr: Train) -> dict:
            return {
                "train_no": tr.train_no,
                "state": tr.state,
                "head_km": float(tr.head_km),
                "speed_kmh": float(tr.speed_kmh),
                "route_i": int(tr.route_i),
                "dwell_stop_i": int(tr.dwell_stop_i),
                "dwell_end_clock_s": int(tr.dwell_end_clock_s),
            }

        # 采样快照：sample_clock_s -> {train_no: snapdict}
        snapshots: Dict[int, Dict[str, dict]] = {}

        # 预测 RNG：固定为 seed ^ reset_clock_s（与主仿真 RNG 解耦，确保“同一状态重复预测稳定”）
        seed = int(getattr(self.cfg, "random_seed", 0) or 0) ^ int(reset_clock_s) ^ int(seed_xor)
        rng_local = random.Random((seed & 0xFFFFFFFF) ^ (int(reset_clock_s) & 0xFFFFFFFF))

        # 临时替换 rng，确保 _start_dwell 使用本地 rng；推演结束后恢复
        old_rng = getattr(self, "rng", None)
        try:
            self.rng = rng_local

            # 记录 t=reset 的快照
            if int(reset_clock_s) in sample_times:
                snapshots[int(reset_clock_s)] = {no: snap(train_map[no]) for no in order if no in train_map}

            active: List[Train] = list(train_map.values())

            steps = int(max(0, math.ceil(float(horizon_s) / float(dt_s))))
            for step in range(1, steps + 1):
                sim_clock = int(reset_clock_s + step * dt_s)

                # 待发车次（预测）：到点上线并纳入 RUN 推演
                for tr in active:
                    if getattr(tr, "state", "") == "PENDING":
                        dep_t = int(getattr(tr, "_pending_dep_clock_s", 0) or 0)
                        if dep_t > 0 and sim_clock >= dep_t:
                            tr.state = "RUN"
                            tr.speed_kmh = 0.0
                            tr.dwell_stop_i = -1
                            tr.dwell_end_clock_s = 0
                            tr.dwell_extra_s = 0
                            try:
                                if tr.actual_dep_s and len(tr.actual_dep_s) > 0 and tr.actual_dep_s[0] is None:
                                    tr.actual_dep_s[0] = int(dep_t)
                            except Exception:
                                pass
                            tr._cached_eoa_km = float(self._train_target_km(tr))

                # 停站到点发车
                for tr in active:
                    if tr.state == "DWELL" and sim_clock >= int(tr.dwell_end_clock_s):
                        self._depart_from_dwell(tr, sim_clock)

                # 授权：为轻量，预测中每步刷新一次
                run_trains = [t for t in active if t.state in ("RUN", "DWELL")]
                sorted_trains = sorted(run_trains, key=lambda t: t.head_km, reverse=True)
                for i, tr in enumerate(sorted_trains):
                    tr._cached_eoa_km = self._compute_eoa_km_for_train(i, sorted_trains)

                # 推进
                for i, tr in enumerate(sorted_trains):
                    if tr.state != "RUN":
                        continue
                    eoa = tr._cached_eoa_km
                    v_atp = self._atp_vmax_kmh(tr, eoa, sim_clock)
                    self._last_dt_s = float(dt_s)
                    v_cmd = self._ato_vcmd_kmh(tr, sim_clock)
                    a_kmhps = self._calc_accel_kmhps(tr, v_cmd, v_atp)
                    self._integrate_train(tr, float(dt_s), a_kmhps, sim_clock)

                # 移除终到列车（从 active 列表删除，但保留在 train_map 里用于输出）
                active = [t for t in active if t.state != "REMOVED"]

                if sim_clock in sample_times:
                    snapshots[sim_clock] = {no: snap(train_map[no]) for no in order if no in train_map}

                if not active and sim_clock >= (reset_clock_s + horizon_s):
                    break

        finally:
            # 恢复主 RNG 引用（不污染主仿真随机序列）
            if old_rng is not None:
                self.rng = old_rng

        # 汇总输出行：每个采样时刻、每列车一行
        rows: List[dict] = []
        for sc in sorted(snapshots.keys()):
            for no in order:
                tr = train_map.get(no)
                if tr is None:
                    continue
                s = snapshots[sc].get(no)
                if not s:
                    continue

                state = str(s.get("state", ""))
                head_km = float(s.get("head_km", 0.0) or 0.0)
                speed_kmh = float(s.get("speed_kmh", 0.0) or 0.0)

                # 当前“关注站点”：RUN 看 route_i；DWELL 看 dwell_stop_i
                stop_i = None
                if state in ("RUN", "PENDING"):
                    stop_i = int(s.get("route_i", 0) or 0)
                elif state == "DWELL":
                    stop_i = int(s.get("dwell_stop_i", -1) or -1)

                station_key = ""
                station_name = ""
                plan_arr_s = None
                eta_s = None

                if stop_i is not None and tr.stop_points and 0 <= stop_i < len(tr.stop_points):
                    sp = tr.stop_points[stop_i]
                    station_key = str(getattr(sp, "station_key", "") or "")
                    try:
                        station_name = str(self.stations[int(sp.station_idx)].name)
                    except Exception:
                        station_name = ""

                    plan_arr_s = sp.arr_sched_s if sp.arr_sched_s is not None else sp.dep_sched_s

                    # 预测到达（来自推演过程中写入的 actual_arr_s）
                    try:
                        if tr.actual_arr_s and 0 <= stop_i < len(tr.actual_arr_s):
                            eta_s = tr.actual_arr_s[stop_i]
                    except Exception:
                        eta_s = None

                lateness_s = None
                eta_in_s = None
                if eta_s is not None:
                    eta_in_s = int(eta_s) - int(sc)
                if (eta_s is not None) and (plan_arr_s is not None):
                    lateness_s = int(eta_s) - int(plan_arr_s)

                rows.append({
                    "reset_clock_s": int(reset_clock_s),
                    "reset_clock": self._format_clock(int(reset_clock_s)),
                    "sample_clock_s": int(sc),
                    "sample_clock": self._format_clock(int(sc)),
                    "train_no": str(no),
                    "state": state,
                    "head_km": round(float(head_km), 6),
                    "speed_kmh": round(float(speed_kmh), 3),
                    "target_stop_i": stop_i if stop_i is not None else "",
                    "target_station_key": station_key,
                    "target_station_name": station_name,
                    "plan_arr_s": int(plan_arr_s) if plan_arr_s is not None else "",
                    "plan_arr": self._format_clock(int(plan_arr_s)) if plan_arr_s is not None else "",
                    "eta_s": int(eta_s) if eta_s is not None else "",
                    "eta": self._format_clock(int(eta_s)) if eta_s is not None else "",
                    "eta_in_s": int(eta_in_s) if eta_in_s is not None else "",
                    "lateness_s": int(lateness_s) if lateness_s is not None else "",
                })

        meta = {
            "reset_clock_s": int(reset_clock_s),
            "horizon_s": int(horizon_s),
            "sample_period_s": int(sample_s),
            "dt_s": float(dt_s),
            "seed": int(seed),
            "n_trains": int(len(order)),
            "run_id": str(getattr(self, "run_id", "") or ""),
        }
        return rows, meta

    def _percentile(values: List[float], q: float) -> Optional[float]:
        # 返回分位数（0-100）；values 为空返回 None。
        try:
            if not values:
                return None
            xs = sorted(float(x) for x in values)
            if len(xs) == 1:
                return xs[0]
            q = float(q)
            q = max(0.0, min(100.0, q))
            k = (len(xs) - 1) * (q / 100.0)
            f = math.floor(k)
            c = math.ceil(k)
            if f == c:
                return xs[int(k)]
            d0 = xs[int(f)] * (c - k)
            d1 = xs[int(c)] * (k - f)
            return d0 + d1
        except Exception:
            return None

    def _forecast_rollout_mc(self, reset_clock_s: int, n_samples: int) -> Tuple[List[dict], dict]:
        """
        Monte Carlo rolling prediction summary.
        - 对同一 reset_clock_s 进行 n_samples 次预测推演（通过 seed_xor 扰动停站随机延长等随机源）
        - 汇总每个采样时刻、每列车的 P50/P90（lateness/eta）
        """
        n_samples = int(max(0, n_samples))
        if n_samples <= 0:
            return [], {"reset_clock_s": int(reset_clock_s), "n_samples": 0}

        late_map: Dict[Tuple[str, int], List[float]] = {}
        eta_map: Dict[Tuple[str, int], List[float]] = {}
        base_meta: Optional[dict] = None

        for i in range(n_samples):
            seed_x = (i + 1) * 1315423911
            rows_i, meta_i = self._forecast_rollout(int(reset_clock_s), seed_xor=int(seed_x))
            if base_meta is None:
                base_meta = dict(meta_i)
            for r in rows_i:
                try:
                    no = str(r.get("train_no", ""))
                    sc = int(r.get("sample_clock_s"))
                    late = r.get("lateness_s", "")
                    eta = r.get("eta_s", "")
                    k = (no, sc)
                    if late != "" and late is not None:
                        late_map.setdefault(k, []).append(float(late))
                    if eta != "" and eta is not None:
                        eta_map.setdefault(k, []).append(float(eta))
                except Exception:
                    continue

        ref_rows, _ = self._forecast_rollout(int(reset_clock_s), seed_xor=0)
        out_rows: List[dict] = []
        for r in ref_rows:
            try:
                no = str(r.get("train_no", ""))
                sc = int(r.get("sample_clock_s"))
                k = (no, sc)
                late_vals = late_map.get(k, [])
                eta_vals = eta_map.get(k, [])

                p50_late = self._percentile(late_vals, 50.0)
                p90_late = self._percentile(late_vals, 90.0)
                p50_eta = self._percentile(eta_vals, 50.0)
                p90_eta = self._percentile(eta_vals, 90.0)

                out_rows.append({
                    "reset_clock_s": int(r.get("reset_clock_s")),
                    "reset_clock": str(r.get("reset_clock")),
                    "sample_clock_s": int(sc),
                    "sample_clock": str(r.get("sample_clock")),
                    "train_no": no,
                    "state": str(r.get("state", "")),
                    "target_stop_i": r.get("target_stop_i", ""),
                    "target_station_key": r.get("target_station_key", ""),
                    "target_station_name": r.get("target_station_name", ""),
                    "plan_arr_s": r.get("plan_arr_s", ""),
                    "plan_arr": r.get("plan_arr", ""),
                    "p50_eta_s": int(p50_eta) if p50_eta is not None else "",
                    "p50_eta": self._format_clock(int(p50_eta)) if p50_eta is not None else "",
                    "p90_eta_s": int(p90_eta) if p90_eta is not None else "",
                    "p90_eta": self._format_clock(int(p90_eta)) if p90_eta is not None else "",
                    "p50_lateness_s": int(p50_late) if p50_late is not None else "",
                    "p90_lateness_s": int(p90_late) if p90_late is not None else "",
                })
            except Exception:
                continue

        meta = dict(base_meta or {})
        meta.update({"reset_clock_s": int(reset_clock_s), "n_samples": int(n_samples), "p": [50, 90]})
        return out_rows, meta

    def _p0_update_last_pred(self, reset_clock_s: int, rows: List[dict]):
        if not bool(getattr(self.cfg, "forecast_eval_enabled", True)):
            return
        try:
            for r in rows:
                if int(r.get("sample_clock_s", -1)) != int(reset_clock_s):
                    continue
                no = str(r.get("train_no", ""))
                stop_i = r.get("target_stop_i", "")
                eta_s = r.get("eta_s", "")
                late_s = r.get("lateness_s", "")
                if no == "" or stop_i == "" or eta_s == "":
                    continue
                try:
                    si = int(stop_i)
                except Exception:
                    continue
                self._forecast_last_pred[(no, si)] = {
                    "reset_clock_s": int(reset_clock_s),
                    "pred_eta_s": int(eta_s),
                    "pred_lateness_s": int(late_s) if late_s != "" and late_s is not None else None,
                }
        except Exception:
            pass

    def _p0_on_actual_arrival(self, train: Train, stop_i: int, actual_arr_s: int):
        if not bool(getattr(self.cfg, "forecast_eval_enabled", True)):
            return
        try:
            no = str(train.train_no)
            si = int(stop_i)
            pred = self._forecast_last_pred.get((no, si))
            if not pred:
                return
            pred_eta = pred.get("pred_eta_s", None)
            reset_clock_s = pred.get("reset_clock_s", None)
            if pred_eta is None or reset_clock_s is None:
                return

            st_key = ""
            st_name = ""
            try:
                if train.stop_points and 0 <= si < len(train.stop_points):
                    sp = train.stop_points[si]
                    st_key = str(getattr(sp, "station_key", "") or "")
                    st_idx = int(getattr(sp, "station_idx", -1))
                    if 0 <= st_idx < len(self.stations):
                        st_name = str(self.stations[st_idx].name)
            except Exception:
                pass

            err = int(actual_arr_s) - int(pred_eta)
            lead = int(actual_arr_s) - int(reset_clock_s)

            self._forecast_eval_samples.append({
                "run_id": str(self.run_id or ""),
                "train_no": no,
                "stop_i": int(si),
                "station_key": st_key,
                "station_name": st_name,
                "reset_clock_s": int(reset_clock_s),
                "reset_clock": self._format_clock(int(reset_clock_s)),
                "pred_eta_s": int(pred_eta),
                "pred_eta": self._format_clock(int(pred_eta)),
                "actual_arr_s": int(actual_arr_s),
                "actual_arr": self._format_clock(int(actual_arr_s)),
                "error_s": int(err),
                "abs_error_s": int(abs(err)),
                "lead_s": int(lead),
            })
        except Exception:
            pass

    def _export_forecast_eval(self, out_dir: str) -> Tuple[Optional[str], Optional[str], Optional[str]]:
        if not self._forecast_eval_samples:
            return None, None, None
        tree = self._ensure_export_tree(out_dir)
        reports_dir = tree["reports"]
        figures_dir = tree["figures"]

        csv_path = os.path.join(reports_dir, "forecast_eval_samples.csv")
        json_path = os.path.join(reports_dir, "forecast_eval_summary.json")
        png_path = os.path.join(figures_dir, "forecast_eval_error_vs_lead.png")

        fields = list(self._forecast_eval_samples[0].keys())
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in self._forecast_eval_samples:
                w.writerow(r)

        try:
            errs = [float(r.get("error_s", 0)) for r in self._forecast_eval_samples]
            abs_errs = [abs(e) for e in errs]
            mae = sum(abs_errs) / max(1, len(abs_errs))
            rmse = math.sqrt(sum((e ** 2) for e in errs) / max(1, len(errs)))
            p50 = self._percentile(abs_errs, 50.0)
            p90 = self._percentile(abs_errs, 90.0)
            mx = max(abs_errs) if abs_errs else 0.0
            summary = {
                "n": int(len(errs)),
                "mae_s": float(mae),
                "rmse_s": float(rmse),
                "p50_abs_error_s": float(p50) if p50 is not None else None,
                "p90_abs_error_s": float(p90) if p90 is not None else None,
                "max_abs_error_s": float(mx),
            }
        except Exception:
            summary = {"n": int(len(self._forecast_eval_samples))}

        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        try:
            xs = [float(r.get("lead_s", 0)) for r in self._forecast_eval_samples]
            ys = [float(r.get("error_s", 0)) for r in self._forecast_eval_samples]
            plt.figure()
            plt.scatter(xs, ys, s=10)
            plt.xlabel("lead_s (actual_arr - reset)")
            plt.ylabel("error_s (actual - pred)")
            plt.title("Forecast error vs lead")
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            plt.savefig(png_path, dpi=150)
            plt.close()
        except Exception:
            try:
                plt.close()
            except Exception:
                pass
            png_path = None

        return csv_path, json_path, png_path

    def _save_prediction_figure_variants(self, fig, stem: str, out_dir: str, *, dpi: int = 160) -> List[str]:
        tree = self._ensure_export_tree(out_dir)
        figures_dir = tree["figures"]
        paths: List[str] = []
        png_path = os.path.join(figures_dir, f"{stem}.png")
        fig.tight_layout()
        fig.savefig(png_path, dpi=dpi)
        paths.append(png_path)
        try:
            export_svg = bool(self.export_svg_var.get()) if hasattr(self, "export_svg_var") else bool(getattr(self.cfg, "export_svg_graphs", True))
        except Exception:
            export_svg = False
        if export_svg:
            svg_path = os.path.join(figures_dir, f"{stem}.svg")
            try:
                fig.savefig(svg_path)
                paths.append(svg_path)
            except Exception:
                pass
        try:
            export_pdf = bool(self.export_pdf_var.get()) if hasattr(self, "export_pdf_var") else bool(getattr(self.cfg, "export_pdf_graphs", True))
        except Exception:
            export_pdf = False
        if export_pdf:
            pdf_path = os.path.join(figures_dir, f"{stem}.pdf")
            try:
                fig.savefig(pdf_path)
                paths.append(pdf_path)
            except Exception:
                pass
        plt.close(fig)
        return paths

    def _save_prediction_risk_figures(self, rows: List[dict], summary_rows: List[dict], station_rows: List[dict], point_rows: List[dict], out_dir: str, prefix: str = "prediction") -> List[str]:
        paths: List[str] = []

        if station_rows:
            top = list(station_rows[:10])
            labels = [str(r.get("station_name", r.get("station_id", "")) or r.get("station_id", "")) for r in top]
            vals = [float(r.get("risk_score", 0.0) or 0.0) for r in top]
            fig = plt.figure(figsize=(10.5, 5.0))
            ax = fig.add_subplot(111)
            y = np.arange(len(labels))
            ax.barh(y, vals)
            ax.set_yticks(y)
            ax.set_yticklabels(labels)
            ax.invert_yaxis()
            ax.set_xlabel("risk_score")
            ax.set_title(self.tr("title_prediction_station_risk"))
            ax.grid(True, axis="x", alpha=0.3)
            paths.extend(self._save_prediction_figure_variants(fig, f"{prefix}_station_risk", out_dir))

        if point_rows:
            top = list(point_rows[:10])
            labels = [str(r.get("point_id", "")) for r in top]
            vals = [float(r.get("risk_score", 0.0) or 0.0) for r in top]
            fig = plt.figure(figsize=(10.5, 5.0))
            ax = fig.add_subplot(111)
            y = np.arange(len(labels))
            ax.barh(y, vals)
            ax.set_yticks(y)
            ax.set_yticklabels(labels)
            ax.invert_yaxis()
            ax.set_xlabel("risk_score")
            ax.set_title(self.tr("title_prediction_point_risk"))
            ax.grid(True, axis="x", alpha=0.3)
            paths.extend(self._save_prediction_figure_variants(fig, f"{prefix}_point_risk", out_dir))

        if rows:
            by_clock: Dict[int, List[float]] = {}
            for r in rows:
                try:
                    sc = int(r.get("sample_clock_s", 0) or 0)
                    late = float(r.get("lateness_s", 0.0) or 0.0)
                except Exception:
                    continue
                by_clock.setdefault(sc, []).append(late)
            xs = sorted(by_clock.keys())
            if len(xs) >= 2:
                max_vals, p90_vals, late_counts = [], [], []
                for sc in xs:
                    vals = by_clock.get(sc, [])
                    max_vals.append(max(vals) if vals else 0.0)
                    p90_vals.append(float(self._percentile(vals, 90.0) or 0.0))
                    late_counts.append(sum(1 for v in vals if float(v) >= 60.0))
                fig = plt.figure(figsize=(10.8, 5.2))
                ax = fig.add_subplot(111)
                ax.plot(xs, max_vals, label="max_lateness_s")
                ax.plot(xs, p90_vals, label="p90_lateness_s")
                ax.plot(xs, late_counts, label="late_trains_ge_60s")
                ax.set_xlabel("sample_clock_s")
                ax.set_title(self.tr("title_prediction_risk_timeline"))
                ax.grid(True, alpha=0.3)
                ax.legend(fontsize=8, frameon=False)
                paths.extend(self._save_prediction_figure_variants(fig, f"{prefix}_risk_timeline", out_dir))

        if station_rows:
            top = list(station_rows[:8])
            if top:
                labels = [str(r.get("station_name", r.get("station_id", "")) or r.get("station_id", "")) for r in top]
                metrics = ["delay_risk_s", "conflict_risk_score", "recovery_failure_risk", "propagation_risk_score"]
                data = np.array([[float(r.get(k, 0.0) or 0.0) for k in metrics] for r in top], dtype=float)
                fig = plt.figure(figsize=(9.5, 5.2))
                ax = fig.add_subplot(111)
                im = ax.imshow(data, aspect="auto")
                ax.set_title(self.tr("title_prediction_risk_heatmap"))
                ax.set_xticks(np.arange(len(metrics)))
                ax.set_xticklabels(metrics, rotation=20, ha="right")
                ax.set_yticks(np.arange(len(labels)))
                ax.set_yticklabels(labels)
                fig.colorbar(im, ax=ax)
                paths.extend(self._save_prediction_figure_variants(fig, f"{prefix}_risk_heatmap", out_dir))
        return paths

    def _save_prediction_mc_figures(self, rows: List[dict], mc_rows: List[dict], summary_rows: List[dict], station_rows: List[dict], out_dir: str, prefix: str = "prediction") -> List[str]:
        paths: List[str] = []
        if rows and mc_rows and summary_rows:
            top_trains = [str(r.get('train_no', '') or '') for r in (summary_rows or [])[:4] if str(r.get('train_no', '') or '')]
            if top_trains:
                fig = plt.figure(figsize=(11.0, 5.6))
                ax = fig.add_subplot(111)
                has_any = False
                for no in top_trains:
                    det = [r for r in rows if str(r.get('train_no', '') or '') == no]
                    mc = [r for r in mc_rows if str(r.get('train_no', '') or '') == no]
                    det.sort(key=lambda x: int(x.get('sample_clock_s', 0) or 0))
                    mc.sort(key=lambda x: int(x.get('sample_clock_s', 0) or 0))
                    x_det = [int(r.get('sample_clock_s', 0) or 0) for r in det if r.get('lateness_s', '') not in ('', None)]
                    y_det = [float(r.get('lateness_s', 0.0) or 0.0) for r in det if r.get('lateness_s', '') not in ('', None)]
                    x_mc = [int(r.get('sample_clock_s', 0) or 0) for r in mc if r.get('p50_lateness_s', '') not in ('', None) and r.get('p90_lateness_s', '') not in ('', None)]
                    y_p50 = [float(r.get('p50_lateness_s', 0.0) or 0.0) for r in mc if r.get('p50_lateness_s', '') not in ('', None) and r.get('p90_lateness_s', '') not in ('', None)]
                    y_p90 = [float(r.get('p90_lateness_s', 0.0) or 0.0) for r in mc if r.get('p50_lateness_s', '') not in ('', None) and r.get('p90_lateness_s', '') not in ('', None)]
                    if len(x_mc) >= 2:
                        ax.plot(x_mc, y_p50, label=f'{no} p50', linewidth=1.2)
                        ax.fill_between(x_mc, y_p50, y_p90, alpha=0.15)
                        has_any = True
                    if len(x_det) >= 2:
                        ax.plot(x_det, y_det, linestyle='--', linewidth=1.0, label=f'{no} det')
                        has_any = True
                if has_any:
                    ax.set_xlabel('sample_clock_s')
                    ax.set_ylabel('lateness_s')
                    ax.set_title('Prediction MC fan chart')
                    ax.grid(True, alpha=0.3)
                    ax.legend(fontsize=8, ncol=2, frameon=False)
                    paths.extend(self._save_prediction_figure_variants(fig, f'{prefix}_mc_fan', out_dir))
                else:
                    plt.close(fig)

        if station_rows:
            top = [r for r in station_rows if float(r.get('uncertainty_spread_s', 0.0) or 0.0) > 0.0][:10]
            if top:
                labels = [str(r.get('station_name', r.get('station_id', '')) or r.get('station_id', '')) for r in top]
                vals = [float(r.get('uncertainty_spread_s', 0.0) or 0.0) for r in top]
                fig = plt.figure(figsize=(10.5, 5.0))
                ax = fig.add_subplot(111)
                y = np.arange(len(labels))
                ax.barh(y, vals)
                ax.set_yticks(y)
                ax.set_yticklabels(labels)
                ax.invert_yaxis()
                ax.set_xlabel('uncertainty_spread_s')
                ax.set_title('Prediction station uncertainty')
                ax.grid(True, axis='x', alpha=0.3)
                paths.extend(self._save_prediction_figure_variants(fig, f'{prefix}_station_uncertainty', out_dir))
        return paths

    def _save_forecast_png(self, rows: List[dict], out_dir: str, prefix: str = "forecast") -> List[str]:
        # 从预测 rows 输出 lateness/eta_in 两张 PNG（多车叠加）。
        # 若没有可绘制的有效曲线（例如仅表头/无数据/每车不足2个点），则跳过生成对应 PNG，避免输出空图。
        pngs: List[str] = []
        if not rows:
            return pngs

        series: Dict[str, Dict[str, List[float]]] = {}
        for r in rows:
            try:
                no = str(r.get("train_no", ""))
                sc = float(r.get("sample_clock_s"))
                late = r.get("lateness_s", "")
                eta_in = r.get("eta_in_s", "")
                if no not in series:
                    series[no] = {"x": [], "late": [], "eta_in": []}
                if late != "" and late is not None:
                    series[no]["x"].append(sc)
                    series[no]["late"].append(float(late))
                if eta_in != "" and eta_in is not None:
                    series[no]["eta_in"].append(float(eta_in))
            except Exception:
                continue

        # lateness 曲线
        try:
            plt.figure()
            has_line = False
            for no, s in series.items():
                if len(s["x"]) >= 2 and len(s["late"]) == len(s["x"]):
                    plt.plot(s["x"], s["late"], label=no)
                    has_line = True
            if has_line:
                plt.xlabel("sample_clock_s")
                plt.ylabel("lateness_s")
                plt.title("Forecast lateness")
                plt.grid(True, alpha=0.3)
                plt.legend(fontsize=8)
                plt.tight_layout()
                p = os.path.join(self._ensure_export_tree(out_dir)["figures"], f"{prefix}_lateness.png")
                plt.savefig(p, dpi=150)
                pngs.append(p)
            plt.close()
        except Exception:
            try:
                plt.close()
            except Exception:
                pass

        # eta_in 曲线
        try:
            plt.figure()
            has_line = False
            for no, s in series.items():
                if len(s["x"]) >= 2 and len(s["eta_in"]) == len(s["x"]):
                    plt.plot(s["x"], s["eta_in"], label=no)
                    has_line = True
            if has_line:
                plt.xlabel("sample_clock_s")
                plt.ylabel("eta_in_s")
                plt.title("Forecast ETA in")
                plt.grid(True, alpha=0.3)
                plt.legend(fontsize=8)
                plt.tight_layout()
                p = os.path.join(self._ensure_export_tree(out_dir)["figures"], f"{prefix}_eta_in.png")
                plt.savefig(p, dpi=150)
                pngs.append(p)
            plt.close()
        except Exception:
            try:
                plt.close()
            except Exception:
                pass

        return pngs

    def _update_forecast_cache(self, sim_clock_s: int):
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng.update_forecast_cache(int(sim_clock_s))
        return None

    def _station_name_by_idx(self, idx: Optional[int]) -> str:
        try:
            i = int(idx)
        except Exception:
            return ""
        st = getattr(self, "stations", []) or []
        if 0 <= i < len(st):
            name = getattr(st[i], "name", None) or getattr(st[i], "station_id", None) or f"S{i}"
            return str(name)
        return f"S{i}"

    def _effective_recovery_policy_code(self) -> str:
        """Return a normalized recovery-policy code and heal display/code desync when possible."""
        code = str(getattr(self, "recovery_policy_code", "auto") or "auto").strip().lower()
        if code not in ("auto", "advisory", "none"):
            code = "auto"
        try:
            disp = str(getattr(getattr(self, "recovery_policy_disp_var", None), "get", lambda: "")() or "").strip()
        except Exception:
            disp = ""
        try:
            disp_code = str(getattr(self, "_rp_disp_to_code", {}).get(disp, "") or "").strip().lower()
        except Exception:
            disp_code = ""
        if disp_code in ("auto", "advisory", "none") and disp_code != code:
            code = disp_code
            try:
                self.recovery_policy_code = code
            except Exception:
                pass
        return code

    def _passby_commit_distance_km(self, station_idx: int) -> float:
        """Return a lightweight entry-commit distance for normal pass-by decisions.

        Normal pass-by must be decided before the front train is effectively committed to the station entry.
        This helper keeps the model lightweight: the commit point is derived from the configured approach
        window instead of introducing a full interlocking model.
        """
        try:
            base = float(getattr(self.cfg, "passby_approach_km", 1.0) or 1.0)
        except Exception:
            base = 1.0
        try:
            cfg_v = float(getattr(self.cfg, "passby_commit_km", 0.0) or 0.0)
        except Exception:
            cfg_v = 0.0
        if cfg_v > 1e-6:
            return max(0.05, float(cfg_v))
        # Keep the commit point noticeably ahead of the platform, while remaining profile-light.
        return float(min(0.35, max(0.15, 0.18 * float(base))))

    def _front_passby_decision_state(self, front: Train, station_idx: int) -> dict:
        """Classify whether a front train can still receive a *new normal* pass-by decision.

        Rules:
        - normal pass-by must be decided before the front enters the station commit zone;
        - once the front is dwelling on MAIN, or has effectively reached/passed the station throat,
          only an already LOOP-held yielding front may continue chained re-evaluation.
        """
        state = str(getattr(front, "state", "") or "")
        track_slot = str(getattr(front, "track_slot", "MAIN") or "MAIN")
        try:
            station_km = float(self.stations[int(station_idx)].km)
            head_km = float(getattr(front, "head_km", 0.0) or 0.0)
            dist_to_station = float(station_km - head_km)
        except Exception:
            dist_to_station = 10 ** 9
        commit_km = float(self._passby_commit_distance_km(int(station_idx)))
        dwell_here = bool(state == "DWELL" and int(getattr(front, "dwell_station_idx", -1)) == int(station_idx))
        chainable = bool(self._is_chainable_yield_front(front, int(station_idx)))
        main_dwell_locked = bool(dwell_here and track_slot != "LOOP")
        committed = bool(
            dwell_here
            or dist_to_station <= float(commit_km)
            or int(getattr(front, "passby_station_idx", -1) or -1) == int(station_idx)
        )
        pre_entry_ok = bool(
            state == "RUN"
            and dist_to_station > float(commit_km)
        )
        return {
            "state": state,
            "track_slot": track_slot,
            "dist_to_station": float(dist_to_station),
            "commit_km": float(commit_km),
            "dwell_here": dwell_here,
            "chainable": chainable,
            "main_dwell_locked": main_dwell_locked,
            "committed": committed,
            "pre_entry_ok": pre_entry_ok,
        }

    def _dispatcher_effort_for_train(self, train: Train) -> str:
        """Return effective effort mode for this train: 'recover' or 'normal'."""
        policy = self._effective_recovery_policy_code()

        # Per-train choice applies only to current leg (route_i)
        choice = None
        try:
            if int(getattr(train, "dispatch_choice_stop_i", -1)) == int(getattr(train, "route_i", -999)):
                choice = str(getattr(train, "dispatch_choice", None) or "").strip().lower()
        except Exception:
            choice = None

        if policy == "none":
            return "normal"
        if policy == "auto":
            # Auto mode: default recover unless explicitly forced to normal
            if choice == "normal":
                return "normal"
            return "recover"

        # advisory
        if choice == "recover":
            return "recover"
        return "normal"

    def _pause_sim(self):
        eng = getattr(self, "engine", None)
        if eng is not None and hasattr(eng, "set_running"):
            try:
                eng.set_running(False)
            except Exception:
                self._set_running(False)
        else:
            self._set_running(False)
        try:
            self.btn_pause.config(text=self.tr("btn_resume"))
        except Exception:
            pass
        try:
            self._refresh_buttons()
        except Exception:
            pass

    def _resume_sim(self):
        eng = getattr(self, "engine", None)
        if eng is not None and hasattr(eng, "set_running"):
            try:
                eng.set_running(True)
            except Exception:
                self._set_running(True)
        else:
            self._set_running(True)
        try:
            self.btn_pause.config(text=self.tr("btn_pause"))
        except Exception:
            pass
        try:
            self._refresh_buttons()
        except Exception:
            pass

    def _build_dispatcher_request(
        self,
        train: Train,
        sim_clock_s: int,
        eta_s: int,
        lateness_s: int,
        v_line: float,
        v_atp: float,
    ) -> dict:
        try:
            tgt_idx = self._train_target_station_idx(train)
            station = self._station_name_by_idx(tgt_idx)
        except Exception:
            station = ""

        constrained = (float(v_atp) < float(v_line) - 1e-6)
        rec = self.tr("rec_constrained") if constrained else self.tr("rec_can_recover")
        msg = self.tr(
            "dispatch_msg",
            train_no=str(getattr(train, "train_no", "")),
            station=str(station),
            late=self._format_delay(int(max(0, lateness_s))),
            now=self._format_clock(int(sim_clock_s)),
            sched=self._format_clock(int(getattr(train, "arr_sched_s", 0) or 0)),
            eta=self._format_clock(int(eta_s)),
            v_line=float(v_line),
            v_atp=float(v_atp),
            rec=str(rec),
        )

        route_i_at_prompt = int(getattr(train, "route_i", -1) or -1)

        def _apply(choice: str, resume: bool):
            try:
                train.dispatch_choice = str(choice)
                train.dispatch_choice_stop_i = int(route_i_at_prompt)
                train.dispatch_prompted_stop_i = int(route_i_at_prompt)
            except Exception:
                pass
            return True

        return {
            "kind": "dispatcher",
            "title": self.tr("dlg_dispatch_title"),
            "message": msg,
            "apply": _apply,
            "buttons": [
                {"choice": "recover", "resume": True, "label": self.tr("btn_dispatch_recover")},
                {"choice": "normal", "resume": True, "label": self.tr("btn_dispatch_normal")},
                {"choice": "normal", "resume": False, "label": self.tr("btn_dispatch_keep_paused")},
            ],
            "train_no": str(getattr(train, "train_no", "") or ""),
            "train_ref": train,
            "route_i_at_prompt": int(route_i_at_prompt),
            "sim_clock_s": int(sim_clock_s),
            "eta_s": int(eta_s),
            "lateness_s": int(lateness_s),
            "choice": None,
        }

    def _default_dispatcher_buttons(self) -> List[dict]:
        return [
            {"choice": "recover", "resume": True, "label": self.tr("btn_dispatch_recover")},
            {"choice": "normal", "resume": True, "label": self.tr("btn_dispatch_normal")},
            {"choice": "normal", "resume": False, "label": self.tr("btn_dispatch_keep_paused")},
        ]

    def _default_passby_buttons(self) -> List[dict]:
        return [
            {"choice": "allow_stop", "resume": True, "label": self.tr("btn_passby_allow_stop")},
            {"choice": "allow_skip", "resume": True, "label": self.tr("btn_passby_allow_skip")},
            {"choice": "deny", "resume": True, "label": self.tr("btn_passby_deny")},
        ]

    def _normalize_decision_request(self, payload: Optional[dict]) -> Optional[dict]:
        if not isinstance(payload, dict):
            return None
        req = dict(payload)
        kind = str(req.get("kind") or "dispatcher").strip().lower()
        if kind not in ("dispatcher", "passby"):
            kind = "dispatcher"
        req["kind"] = kind

        if not str(req.get("title") or "").strip():
            req["title"] = self.tr("dlg_passby_title") if kind == "passby" else self.tr("dlg_dispatch_title")

        buttons = list(req.get("buttons") or [])
        if not buttons:
            buttons = self._default_passby_buttons() if kind == "passby" else self._default_dispatcher_buttons()
        req["buttons"] = [dict(btn or {}) for btn in buttons]

        apply_fn = req.get("apply")
        if not callable(apply_fn):
            if kind == "dispatcher":
                train = req.get("train_ref")
                route_i_at_prompt = req.get("route_i_at_prompt", None)
                sim_clock_s = req.get("sim_clock_s", None)

                def _apply(choice: str, resume: bool):
                    choice_s = str(choice or "").strip().lower()
                    if choice_s not in ("recover", "normal"):
                        choice_s = "normal"
                    if train is None:
                        return False
                    try:
                        route_i = int(route_i_at_prompt if route_i_at_prompt is not None else getattr(train, "route_i", -1))
                        train.dispatch_choice = choice_s
                        train.dispatch_choice_stop_i = int(route_i)
                        train.dispatch_prompted_stop_i = int(route_i)
                        if sim_clock_s is not None:
                            try:
                                train.dispatch_last_prompt_clock_s = int(sim_clock_s)
                            except Exception:
                                pass
                        return True
                    except Exception:
                        return False

                req["apply"] = _apply
            else:
                station_idx = int(req.get("station_idx", -1) or -1)
                front = req.get("front_ref")
                rear = req.get("rear_ref")
                sim_clock_s = int(req.get("sim_clock_s", 0) or 0)
                decision_log_id = req.get("decision_log_id")

                def _apply(choice: str, resume: bool):
                    choice_s = str(choice or "").strip().lower()
                    if choice_s == "deny":
                        if decision_log_id:
                            try:
                                self._mark_passby_decision_cancelled(decision_log_id, int(sim_clock_s), reason="dispatcher_denied")
                            except Exception:
                                pass
                        try:
                            if station_idx >= 0 and front is not None and rear is not None:
                                self._set_passby_decision_lock(int(station_idx), front, rear, "denied", int(sim_clock_s), "dispatcher_denied")
                        except Exception:
                            pass
                        return True
                    if station_idx < 0 or front is None or rear is None:
                        if decision_log_id:
                            try:
                                self._mark_passby_decision_cancelled(decision_log_id, int(sim_clock_s), reason="missing_context")
                            except Exception:
                                pass
                        return False
                    skip_stop = bool(choice_s == "allow_skip")
                    try:
                        ok = bool(self._apply_passby_plan(int(station_idx), front, rear, int(sim_clock_s), skip_stop=skip_stop, decision_log_id=decision_log_id))
                    except Exception:
                        ok = False
                    if (not ok) and decision_log_id:
                        try:
                            self._mark_passby_decision_cancelled(decision_log_id, int(sim_clock_s), reason="apply_failed")
                        except Exception:
                            pass
                    try:
                        self._set_passby_decision_lock(int(station_idx), front, rear, "applied" if ok else "failed", int(sim_clock_s), "fallback_apply")
                    except Exception:
                        pass
                    return bool(ok)

                req["apply"] = _apply

        return req

    def _set_dispatcher_request(self, payload: Optional[dict]):
        req = self._normalize_decision_request(payload)
        self._dispatcher_request = req
        self._pending_dispatcher_prompt = req
        return req

    def _clear_dispatcher_request(self):
        self._dispatcher_request = None
        self._pending_dispatcher_prompt = None

    def _build_passby_request(
        self,
        station_idx: int,
        front: Train,
        rear: Train,
        sim_clock_s: int,
        message: str,
        decision_log_id: Optional[str] = None,
    ) -> dict:
        try:
            station = self._station_name_by_idx(int(station_idx))
        except Exception:
            station = ""
        front_no = str(getattr(front, "train_no", "") or "")
        rear_no = str(getattr(rear, "train_no", "") or "")

        def _apply(choice: str, resume: bool):
            choice_s = str(choice or "").strip().lower()
            try:
                if choice_s == "allow_stop":
                    ok = bool(self._apply_passby_plan(int(station_idx), front, rear, int(sim_clock_s), skip_stop=False, decision_log_id=decision_log_id))
                    if (not ok) and decision_log_id:
                        self._mark_passby_decision_cancelled(decision_log_id, int(sim_clock_s), reason="apply_failed")
                    self._set_passby_decision_lock(int(station_idx), front, rear, "applied" if ok else "failed", int(sim_clock_s), "dispatcher_allow_stop")
                    return bool(ok)
                elif choice_s == "allow_skip":
                    ok = bool(self._apply_passby_plan(int(station_idx), front, rear, int(sim_clock_s), skip_stop=True, decision_log_id=decision_log_id))
                    if (not ok) and decision_log_id:
                        self._mark_passby_decision_cancelled(decision_log_id, int(sim_clock_s), reason="apply_failed")
                    self._set_passby_decision_lock(int(station_idx), front, rear, "applied" if ok else "failed", int(sim_clock_s), "dispatcher_allow_skip")
                    return bool(ok)
                else:
                    if decision_log_id:
                        self._mark_passby_decision_cancelled(decision_log_id, int(sim_clock_s), reason="dispatcher_denied")
                    self._set_passby_decision_lock(int(station_idx), front, rear, "denied", int(sim_clock_s), "dispatcher_denied")
                    return True
            except Exception:
                if decision_log_id:
                    try:
                        self._mark_passby_decision_cancelled(decision_log_id, int(sim_clock_s), reason="apply_exception")
                    except Exception:
                        pass
                raise

        return {
            "kind": "passby",
            "title": self.tr("dlg_passby_title"),
            "message": str(message or ""),
            "apply": _apply,
            "buttons": [
                {"choice": "allow_stop", "resume": True, "label": self.tr("btn_passby_allow_stop")},
                {"choice": "allow_skip", "resume": True, "label": self.tr("btn_passby_allow_skip")},
                {"choice": "deny", "resume": True, "label": self.tr("btn_passby_deny")},
            ],
            "station_idx": int(station_idx),
            "station": str(station),
            "front_no": front_no,
            "rear_no": rear_no,
            "front_ref": front,
            "rear_ref": rear,
            "sim_clock_s": int(sim_clock_s),
            "decision_log_id": decision_log_id,
            "choice": None,
        }

    def _show_dispatcher_dialog(
        self,
        train: Train,
        sim_clock_s: int,
        eta_s: int,
        lateness_s: int,
        v_line: float,
        v_atp: float,
    ):
        """Qt-only path: create a dispatcher request object and let Qt consume it."""
        try:
            train.dispatch_prompted_stop_i = int(getattr(train, "route_i", -1))
            train.dispatch_last_prompt_clock_s = int(sim_clock_s)
        except Exception:
            pass
        request = self._build_dispatcher_request(train, int(sim_clock_s), int(eta_s), int(lateness_s), float(v_line), float(v_atp))
        self._set_dispatcher_request(request)
        return

    def _dispatcher_precheck(self, sorted_trains: List[Train], sim_clock_s: int) -> bool:
        """If advisory policy is enabled, check lateness and maybe prompt dispatcher.

        Returns True if paused/prompted.
        """
        if self._effective_recovery_policy_code() != "advisory":
            return False
        if not (getattr(self, "timetable_loaded", False) and getattr(self, "has_started", False)):
            return False
        if not bool(getattr(self, "running", False)):
            return False

        th = int(getattr(self.cfg, "dispatcher_prompt_threshold_s", int(getattr(self.cfg, "kpi_on_time_threshold_s", 60) or 60)) or 60)
        cooldown = int(getattr(self.cfg, "dispatcher_prompt_cooldown_s", 120) or 120)

        best = None  # (lateness, train, eta, v_line, v_atp)
        for i, tr in enumerate(sorted_trains):
            if getattr(tr, "state", None) != "RUN":
                continue

            # Skip if decision already made for this leg
            try:
                if int(getattr(tr, "dispatch_choice_stop_i", -1)) == int(getattr(tr, "route_i", -999)) and str(getattr(tr, "dispatch_choice", "") or "") in ("recover", "normal"):
                    continue
            except Exception:
                pass

            # Skip if already prompted for this leg
            try:
                if int(getattr(tr, "dispatch_prompted_stop_i", -1)) == int(getattr(tr, "route_i", -999)):
                    continue
            except Exception:
                pass

            # Cooldown
            try:
                lastp = int(getattr(tr, "dispatch_last_prompt_clock_s", -10**9) or -10**9)
                if int(sim_clock_s) - lastp < cooldown:
                    continue
            except Exception:
                pass

            # Estimate lateness quickly (upper bound with allowed speed)
            stop_km = float(self._train_target_km(tr))
            dist_km = float(stop_km - float(tr.head_km))
            if dist_km <= 1e-6:
                continue

            # Recompute EOA on the fly to avoid using stale cache around state transitions
            try:
                eoa = float(self._compute_eoa_km_for_train(i, sorted_trains))
                tr._cached_eoa_km = eoa
            except Exception:
                eoa = float(getattr(tr, "_cached_eoa_km", stop_km) or stop_km)

            # If EOA is at/behind the train head, ATP will be 0 (often transient around leg switch/authority refresh)
            if float(eoa) - float(tr.head_km) <= 1e-6:
                continue

            v_atp = float(self._atp_vmax_kmh(tr, eoa, sim_clock_s))
            # Avoid prompting on (near) zero ATP allowed speed; ETA would be meaningless
            if v_atp <= 0.5:
                continue
            v_line = float(self._speed_limit_supervision_kmh(tr, sim_clock_s))
            v_allow = float(min(v_atp, v_line))
            if v_allow <= 1e-3:
                continue
            v_allow = max(1.0, v_allow)

            eta = int(sim_clock_s + int(round((dist_km * 3600.0) / v_allow)) + 5)  # +5s braking/rounding margin
            lateness = int(eta) - int(getattr(tr, "arr_sched_s", 0) or 0)

            if lateness <= th:
                continue

            if (best is None) or (lateness > best[0]):
                best = (lateness, tr, eta, v_line, v_atp)

        if best is None:
            return False

        lateness, tr, eta, v_line, v_atp = best

        # Pause and prompt
        self._pause_sim()
        try:
            tr.dispatch_prompted_stop_i = int(getattr(tr, "route_i", -1))
            tr.dispatch_last_prompt_clock_s = int(sim_clock_s)
        except Exception:
            pass
        try:
            if bool(getattr(self, "_headless_mode", False)):
                request = self._build_dispatcher_request(tr, int(sim_clock_s), int(eta), int(lateness), float(v_line), float(v_atp))
                self._set_dispatcher_request(request)
            else:
                self._show_dispatcher_dialog(tr, int(sim_clock_s), int(eta), int(lateness), float(v_line), float(v_atp))
        except Exception:
            failure_trace = traceback.format_exc(limit=2)
            failure_msg = f"{self.tr('dlg_dispatch_title')}: {failure_trace}"
            try:
                self._set_dispatcher_request({
                    "kind": "dispatcher",
                    "title": self.tr("dlg_dispatch_title"),
                    "message": failure_msg,
                    "train_ref": tr,
                    "train_no": str(getattr(tr, "train_no", "") or ""),
                    "route_i_at_prompt": int(getattr(tr, "route_i", -1) or -1),
                    "sim_clock_s": int(sim_clock_s),
                    "eta_s": int(eta),
                    "lateness_s": int(lateness),
                    "error": failure_trace,
                })
                try:
                    self._append_log_line(f"[DISPATCH][ERROR] request fallback created: {failure_trace.splitlines()[-1] if failure_trace else 'unknown'}")
                except Exception:
                    pass
            except Exception:
                pass
        return True

    def _station_passby_mode(self, station_idx: int) -> str:
        try:
            st = (getattr(self, "stations", []) or [])[int(station_idx)]
            mode = str(getattr(st, "passby_mode", "none") or "none").strip().lower()
            return mode if mode in ("none", "meet", "overtake") else "none"
        except Exception:
            return "none"

    def _station_allows_passby(self, station_idx: int) -> bool:
        return str(self._station_passby_mode(int(station_idx))) == "overtake"

    def _station_has_loop_track(self, station_idx: int) -> bool:
        try:
            slots = getattr(self, "station_slots", {}).get(int(station_idx), {})
            return isinstance(slots, dict) and ("LOOP" in slots)
        except Exception:
            return False

    def _init_station_slots(self):
        """Initialize per-station slot occupancy (MAIN/LOOP) and reset pass-by state."""
        self.station_slots: Dict[int, Dict[str, Optional[str]]] = {}
        for i, st in enumerate(getattr(self, "stations", []) or []):
            cap = int(getattr(st, "passing_tracks", 1) or 1)
            mode = str(getattr(st, "passby_mode", "none") or "none").strip().lower()
            if cap >= 2 or mode in ("meet", "overtake"):
                self.station_slots[i] = {"MAIN": None, "LOOP": None}
            else:
                self.station_slots[i] = {"MAIN": None}
        self.passby_active: Dict[Tuple[int, str, str], Dict[str, object]] = {}
        self._passby_last_prompt_clock_s: Dict[Tuple[int, str, str], int] = {}
        # One decision per (station, front, rear) during a run. This prevents repeated prompts for
        # the same pass-by relation after the dispatcher has already allowed, denied, or the plan failed.
        self._passby_decision_locks: Dict[Tuple[int, str, str], Dict[str, object]] = {}

    def _planned_arrival_s(self, train: Train, station_idx: int) -> Optional[int]:
        try:
            for sp in getattr(train, "stop_points", []) or []:
                if int(getattr(sp, "station_idx", -1)) == int(station_idx):
                    a = getattr(sp, "arr_sched_s", None)
                    if a is not None:
                        return int(a)
                    # fallback: dep schedule if no arr provided
                    d = getattr(sp, "dep_sched_s", None)
                    return int(d) if d is not None else None
        except Exception:
            return None
        return None

    def _next_station_after(self, train: Train, station_idx: int) -> Optional[int]:
        lst = getattr(train, "route_station_indices", []) or []
        for i in range(len(lst) - 1):
            if int(lst[i]) == int(station_idx):
                return int(lst[i + 1])
        return None

    def _release_station_slot(self, train: Train):
        st_idx = int(getattr(train, "dwell_station_idx", -1))
        if st_idx < 0:
            return
        slots = getattr(self, "station_slots", {}).get(st_idx, None)
        if not isinstance(slots, dict):
            return
        tid = str(getattr(train, "train_no", ""))
        for k in list(slots.keys()):
            if slots.get(k) == tid:
                slots[k] = None

    def _assign_station_slot(self, train: Train, station_idx: int):
            slots = getattr(self, "station_slots", {}).get(int(station_idx), {"MAIN": None})
            desired = "MAIN"
            tid = str(getattr(train, "train_no", ""))
            main_occ = str(slots.get("MAIN")) if slots.get("MAIN") is not None else None
            loop_occ = str(slots.get("LOOP")) if slots.get("LOOP") is not None else None

            try:
                # If yielding at this station, keep / move to LOOP when it is free OR already occupied by self.
                if "LOOP" in slots and str(getattr(train, "passby_role", "")) == "yield" and int(getattr(train, "passby_station_idx", -1)) == int(station_idx):
                    if slots.get("LOOP") is None or loop_occ == tid:
                        desired = "LOOP"
                    else:
                        desired = "MAIN"  # fallback if LOOP occupied by another train
                else:
                    # prefer MAIN, fall back to LOOP if MAIN occupied by another train and LOOP is free / self.
                    if "LOOP" in slots and (slots.get("MAIN") is not None and main_occ != tid) and (slots.get("LOOP") is None or loop_occ == tid):
                        desired = "LOOP"
            except Exception:
                desired = "MAIN"

            # release old occupancy
            try:
                self._release_station_slot(train)
            except Exception:
                pass

            # occupy if free; if desired occupied by another train, fallback to MAIN only when available.
            try:
                if desired == "LOOP" and slots.get("LOOP") is not None and str(slots.get("LOOP")) != tid:
                    if slots.get("MAIN") is None or str(slots.get("MAIN")) == tid:
                        desired = "MAIN"
                if desired in slots:
                    slots[desired] = tid
            except Exception:
                pass
            try:
                train.track_slot = desired
                train.dwell_station_idx = int(station_idx)
            except Exception:
                pass

    def _rear_train_within_passby_timeout_grace(self, front: Train, station_idx: int, sim_clock_s: int) -> bool:
        """Return True when a timed-out pass-by should wait briefly for a near rear train.

        The extra-hold deadline limits how long a yield train may wait after its natural
        departure time. If the rear train is already at the station throat or will arrive
        within a short grace window, cancelling the pass-by creates an unrealistic edge
        case where the front departs seconds before the rear clears. This helper protects
        that near-arrival boundary only; it does not extend pass-by holding for distant
        rear trains.
        """
        try:
            station_idx = int(station_idx)
            station_km = float(self.stations[station_idx].km)
        except Exception:
            return False

        try:
            raw_grace_km = getattr(self.cfg, "passby_timeout_grace_km", 0.20)
            grace_km = 0.20 if raw_grace_km in (None, "") else max(0.0, float(raw_grace_km))
        except Exception:
            grace_km = 0.20
        try:
            raw_grace_s = getattr(self.cfg, "passby_timeout_grace_s", 30)
            grace_s = 30 if raw_grace_s in (None, "") else max(0, int(raw_grace_s))
        except Exception:
            grace_s = 30
        if grace_km <= 0.0 and grace_s <= 0:
            return False

        rear_no = ""
        decision_log_id = None
        try:
            for _key, st in list((getattr(self, "passby_active", {}) or {}).items()):
                if int(st.get("station_idx", -1)) != station_idx:
                    continue
                if str(st.get("front", "")) != str(getattr(front, "train_no", "")):
                    continue
                rear_no = str(st.get("rear", ""))
                decision_log_id = st.get("decision_log_id")
                break
        except Exception:
            rear_no = ""
        if not rear_no:
            try:
                rear_no = str(getattr(front, "passby_partner", "") or "")
            except Exception:
                rear_no = ""
        if not rear_no:
            return False

        rear = None
        try:
            for tr in getattr(self, "trains", []) or []:
                if str(getattr(tr, "train_no", "")) == rear_no:
                    rear = tr
                    break
        except Exception:
            rear = None
        if rear is None:
            return False

        try:
            if int(getattr(rear, "passby_station_idx", -1)) != station_idx:
                return False
        except Exception:
            return False

        try:
            dist_km = float(station_km) - float(getattr(rear, "head_km", 0.0) or 0.0)
        except Exception:
            dist_km = 999.0
        if dist_km <= max(1e-6, grace_km):
            try:
                self._update_passby_decision_row(
                    decision_log_id,
                    status="planned",
                    status_reason="timeout_grace_near_rear",
                    timeout_grace_time_s=int(sim_clock_s),
                    timeout_grace_time=self._format_clock(int(sim_clock_s)) if hasattr(self, "_format_clock") else str(sim_clock_s),
                    timeout_grace_dist_km=round(max(0.0, float(dist_km)), 6),
                    rear_train_distance_to_station_at_timeout_km=round(max(0.0, float(dist_km)), 6),
                )
            except Exception:
                pass
            return True

        try:
            eta = int(self._eta_to_station_decision_s(rear, station_idx, int(sim_clock_s)))
        except Exception:
            eta = int(sim_clock_s) + 999999
        if int(eta) - int(sim_clock_s) <= int(grace_s):
            try:
                self._update_passby_decision_row(
                    decision_log_id,
                    status="planned",
                    status_reason="timeout_grace_eta",
                    timeout_grace_time_s=int(sim_clock_s),
                    timeout_grace_time=self._format_clock(int(sim_clock_s)) if hasattr(self, "_format_clock") else str(sim_clock_s),
                    timeout_grace_eta_s=int(eta) - int(sim_clock_s),
                    rear_train_distance_to_station_at_timeout_km=round(max(0.0, float(dist_km)), 6),
                    rear_train_eta_to_station_at_timeout_s=int(eta) - int(sim_clock_s),
                )
            except Exception:
                pass
            return True
        return False

    def _can_depart_from_dwell(self, train: Train, sim_clock_s: int) -> bool:
        # Yield train holds in LOOP until released (or timeout)
        if (
            str(getattr(train, "passby_role", "")) == "yield"
            and int(getattr(train, "passby_station_idx", -1)) == int(getattr(train, "dwell_station_idx", -1))
            and bool(getattr(train, "passby_hold_active", False))
            and not bool(getattr(train, "passby_released", False))
        ):
            ddl = int(getattr(train, "passby_release_deadline_s", -1) or -1)
            if ddl > 0 and int(sim_clock_s) >= ddl:
                try:
                    st_idx = int(getattr(train, "dwell_station_idx", -1) or -1)
                    if self._rear_train_within_passby_timeout_grace(train, st_idx, int(sim_clock_s)):
                        return False
                    self._cancel_active_passby_for_front(train, st_idx, int(sim_clock_s), reason="timeout")
                    self._schedule_yield_front_release(train, st_idx, int(sim_clock_s))
                except Exception:
                    train.pending_main_release = True
                    train.pending_main_release_time_s = int(sim_clock_s)
                return False
            return False
        return True

    def _new_passby_decision_group_id(self) -> str:
        try:
            self._passby_decision_seq = int(getattr(self, "_passby_decision_seq", 0) or 0) + 1
        except Exception:
            self._passby_decision_seq = 1
        return f"PBG{int(self._passby_decision_seq):06d}"

    def _update_passby_decision_row(self, decision_row_id: Optional[str], **updates):
        if not decision_row_id:
            return
        try:
            idx = int((getattr(self, "_passby_decision_log_index", {}) or {}).get(str(decision_row_id), -1))
        except Exception:
            idx = -1
        if idx < 0:
            return
        try:
            row = self.passby_decision_log[idx]
        except Exception:
            return
        if not isinstance(row, dict):
            return
        for k, v in updates.items():
            row[k] = v

    def _mark_passby_decision_planned(self, decision_row_id: Optional[str], sim_clock_s: int):
        self._update_passby_decision_row(
            decision_row_id,
            status="planned",
            status_reason="plan_applied",
            planned_time_s=int(sim_clock_s),
            planned_time=self._format_clock(int(sim_clock_s)) if hasattr(self, "_format_clock") else str(sim_clock_s),
            applied=False,
        )

    def _mark_passby_decision_executed(self, decision_row_id: Optional[str], sim_clock_s: int):
        self._update_passby_decision_row(
            decision_row_id,
            status="executed",
            status_reason="rear_cleared",
            applied=True,
            applied_time_s=int(sim_clock_s),
            applied_time=self._format_clock(int(sim_clock_s)) if hasattr(self, "_format_clock") else str(sim_clock_s),
            release_time_s=int(sim_clock_s),
            release_time=self._format_clock(int(sim_clock_s)) if hasattr(self, "_format_clock") else str(sim_clock_s),
            release_reason="rear_cleared",
        )

    def _mark_passby_decision_cancelled(self, decision_row_id: Optional[str], sim_clock_s: int, reason: str):
        self._update_passby_decision_row(
            decision_row_id,
            status="cancelled",
            status_reason=str(reason or "cancelled"),
            applied=False,
            cancelled_time_s=int(sim_clock_s),
            cancelled_time=self._format_clock(int(sim_clock_s)) if hasattr(self, "_format_clock") else str(sim_clock_s),
            release_time_s=int(sim_clock_s),
            release_time=self._format_clock(int(sim_clock_s)) if hasattr(self, "_format_clock") else str(sim_clock_s),
            release_reason=str(reason or "cancelled"),
        )

    def _schedule_yield_front_release(self, front: Train, station_idx: int, sim_clock_s: int):
        try:
            if str(getattr(front, "passby_role", "")) == "yield" and int(getattr(front, "passby_station_idx", -1)) == int(station_idx):
                front.pending_main_release = True
                front.pending_main_release_time_s = int(sim_clock_s)
                front.passby_hold_active = True
                front.passby_released = False
                front.passby_partner = None
                front.passby_release_deadline_s = -1
        except Exception:
            pass
        self._clear_passby_chain_pending(front, int(station_idx))

    def _process_pending_main_releases(self, sim_clock_s: int):
        for tr in getattr(self, "trains", []) or []:
            try:
                if str(getattr(tr, "state", "")) != "DWELL":
                    continue
                if not bool(getattr(tr, "pending_main_release", False)):
                    continue
                rel_t = int(getattr(tr, "pending_main_release_time_s", -1) or -1)
                if rel_t < 0 or int(sim_clock_s) <= rel_t:
                    continue
                tr.pending_main_release = False
                tr.pending_main_release_time_s = -1
                tr.passby_released = True
                tr.passby_hold_active = False
                # If this release comes from a cancelled/timeout pass-by, clear the
                # pass-by role before the departure event is recorded. Otherwise the
                # station event log would still look like a successful yield/pass move.
                if str(getattr(tr, "passby_cancelled_reason", "") or ""):
                    tr.passby_role = None
                    tr.passby_skip_stop = False
                    tr.passby_station_idx = -1
                    tr.passby_partner = None
                    tr.passby_release_deadline_s = -1
                    tr.passby_cancelled_reason = ""
            except Exception:
                continue

    def _cancel_active_passby_for_front(self, front: Train, station_idx: int, sim_clock_s: int, reason: str = "cancelled"):
        # Cancel an active pass-by plan and synchronise train roles.  In particular,
        # the rear train must not keep pass/pass-through semantics after the front is
        # released by timeout; otherwise reports show a cancelled decision but station
        # events still look like an executed pass-by.
        tmap = {str(getattr(t, "train_no", "")): t for t in (getattr(self, "trains", []) or [])}
        for key, st in list(getattr(self, "passby_active", {}).items() or []):
            try:
                if int(st.get("station_idx", -1)) != int(station_idx):
                    continue
                if str(st.get("front", "")) != str(getattr(front, "train_no", "")):
                    continue
                rear = tmap.get(str(st.get("rear", "")))
                if rear is not None and int(getattr(rear, "passby_station_idx", -1)) == int(station_idx):
                    rear.passby_role = None
                    rear.passby_skip_stop = False
                    rear.passby_station_idx = -1
                    rear.passby_partner = None
                timeout_updates = {}
                if rear is not None:
                    try:
                        station_km = float(self.stations[int(station_idx)].km)
                        dist_km = float(station_km) - float(getattr(rear, "head_km", 0.0) or 0.0)
                        timeout_updates["rear_train_distance_to_station_at_timeout_km"] = round(max(0.0, float(dist_km)), 6)
                    except Exception:
                        pass
                    try:
                        eta = int(self._eta_to_station_decision_s(rear, int(station_idx), int(sim_clock_s)))
                        timeout_updates["rear_train_eta_to_station_at_timeout_s"] = int(eta) - int(sim_clock_s)
                    except Exception:
                        pass
                try:
                    front.passby_cancelled_reason = str(reason or "cancelled")
                except Exception:
                    pass
                self._mark_passby_decision_cancelled(st.get("decision_log_id"), int(sim_clock_s), reason=reason)
                if timeout_updates:
                    self._update_passby_decision_row(st.get("decision_log_id"), **timeout_updates)
                self.passby_active.pop(key, None)
            except Exception:
                continue

    def _mark_passby_chain_pending(self, front: Train, station_idx: int, sim_clock_s: int):
        try:
            if not isinstance(getattr(self, "_passby_chain_pending", None), dict):
                self._passby_chain_pending = {}
            self._passby_chain_pending[(int(station_idx), str(getattr(front, "train_no", "")))] = int(sim_clock_s)
        except Exception:
            pass

    def _clear_passby_chain_pending(self, front: Train, station_idx: int):
        try:
            if isinstance(getattr(self, "_passby_chain_pending", None), dict):
                self._passby_chain_pending.pop((int(station_idx), str(getattr(front, "train_no", ""))), None)
        except Exception:
            pass

    def _get_passby_chain_pending_since(self, front: Train, station_idx: int) -> Optional[int]:
        try:
            if isinstance(getattr(self, "_passby_chain_pending", None), dict):
                v = self._passby_chain_pending.get((int(station_idx), str(getattr(front, "train_no", ""))))
                return None if v is None else int(v)
        except Exception:
            pass
        return None

    def _is_chainable_yield_front(self, front: Train, station_idx: int) -> bool:
        try:
            return (
                str(getattr(front, "state", "")) == "DWELL"
                and str(getattr(front, "passby_role", "")) == "yield"
                and int(getattr(front, "passby_station_idx", -1)) == int(station_idx)
                and int(getattr(front, "dwell_station_idx", -1)) == int(station_idx)
                and str(getattr(front, "track_slot", "MAIN")) == "LOOP"
            )
        except Exception:
            return False

    def _passby_decision_key(self, station_idx: int, front: Train, rear: Train) -> Tuple[int, str, str]:
        return (int(station_idx), str(getattr(front, "train_no", "")), str(getattr(rear, "train_no", "")))

    def _get_passby_decision_lock(self, station_idx: int, front: Train, rear: Train) -> dict:
        try:
            locks = getattr(self, "_passby_decision_locks", None)
            if not isinstance(locks, dict):
                self._passby_decision_locks = {}
                locks = self._passby_decision_locks
            return dict(locks.get(self._passby_decision_key(int(station_idx), front, rear), {}) or {})
        except Exception:
            return {}

    def _set_passby_decision_lock(self, station_idx: int, front: Train, rear: Train, status: str, sim_clock_s: int, reason: str = ""):
        try:
            locks = getattr(self, "_passby_decision_locks", None)
            if not isinstance(locks, dict):
                self._passby_decision_locks = {}
                locks = self._passby_decision_locks
            key = self._passby_decision_key(int(station_idx), front, rear)
            locks[key] = {
                "status": str(status or "").strip().lower(),
                "time_s": int(sim_clock_s),
                "reason": str(reason or ""),
            }
        except Exception:
            pass

    def _passby_decision_blocked(self, station_idx: int, front: Train, rear: Train) -> bool:
        """Return True if this station/front/rear relation was already handled in this run.

        The lock is intentionally coarse-grained. Once a dispatcher has been asked about a specific
        pair at a specific station, or an auto decision has been applied/failed, the model should not
        repeatedly ask the same question while both trains are still in the same local conflict.
        """
        try:
            st = self._get_passby_decision_lock(int(station_idx), front, rear)
            status = str(st.get("status", "") or "").strip().lower()
            return status in ("prompted", "applied", "denied", "failed")
        except Exception:
            return False

    def _release_yield_front(self, front: Train, station_idx: int):
        try:
            self._schedule_yield_front_release(front, int(station_idx), int(getattr(self, "_last_sim_clock_s", -1) or -1))
        except Exception:
            pass
        self._clear_passby_chain_pending(front, int(station_idx))

    def _has_urgent_passby_rear_candidate(self, front_idx: int, station_idx: int, sorted_trains: List[Train], urgent_km: float, clearance_km: float) -> bool:
        """Return True when an immediate unresolved rear for the station is already very close.

        Advisory pass-by prompts should be allowed slightly earlier in this case so the user can decide
        before the rear has effectively occupied the station throat or stopped at the signal.
        """
        try:
            if not self._station_allows_passby(int(station_idx)):
                return False
            station_km = float(self.stations[int(station_idx)].km)
        except Exception:
            return False
        depth = int(getattr(self.cfg, "passby_multi_rear_depth", 3) or 3)
        max_j = min(len(sorted_trains), int(front_idx) + 1 + max(1, depth))
        for j in range(int(front_idx) + 1, max_j):
            rear = sorted_trains[j]
            try:
                if str(getattr(rear, "state", "")) not in ("RUN", "DWELL"):
                    continue
                if int(getattr(rear, "passby_station_idx", -1)) == int(station_idx):
                    continue
            except Exception:
                continue
            blocked = False
            for k in range(int(front_idx) + 1, j):
                mid = sorted_trains[k]
                try:
                    if float(getattr(mid, "head_km", 0.0) or 0.0) >= float(station_km) + float(clearance_km):
                        continue
                    if str(getattr(mid, "passby_role", "")) == "pass" and int(getattr(mid, "passby_station_idx", -1)) == int(station_idx):
                        continue
                except Exception:
                    pass
                blocked = True
                break
            if blocked:
                break
            try:
                rear_st = int(rear.route_station_indices[int(rear.route_i)]) if (rear.route_station_indices and 0 <= int(rear.route_i) < len(rear.route_station_indices)) else -1
            except Exception:
                rear_st = -1
            if int(rear_st) != int(station_idx):
                break
            try:
                d_rear = float(station_km) - float(getattr(rear, "head_km", 0.0) or 0.0)
            except Exception:
                continue
            if float(d_rear) > float(urgent_km):
                break
            if float(d_rear) <= -float(clearance_km):
                continue
            return True
        return False

    def _choose_passby_candidate_for_front(self, front_idx: int, station_idx: int, sorted_trains: List[Train], sim_clock_s: int) -> dict:
        if not self._station_allows_passby(int(station_idx)):
            return {"best": None, "entries": []}
        station_km = float(self.stations[int(station_idx)].km)
        rear_h_cfg = float(getattr(self.cfg, "passby_eta_rear_horizon_km", 1.5) or 1.5)
        try:
            approach_for_static = float(getattr(self.cfg, "passby_approach_km", 1.5) or 1.5)
        except Exception:
            approach_for_static = 1.5
        # v0.6.5.28: timetable/ETA pass-by candidates need a wider rear look-ahead while the
        # front is still in its pre-entry decision window.  Otherwise a rear train that is
        # still several kilometres behind can miss the only valid station-entry decision
        # window and later be forced into hard hold.
        rear_h = max(float(rear_h_cfg), float(max(3.0, min(8.0, approach_for_static * 3.5 + 0.5))))
        clearance = float(getattr(self.cfg, "passby_clearance_km", 0.05) or 0.05)
        depth = int(getattr(self.cfg, "passby_multi_rear_depth", 3) or 3)
        min_save = int(getattr(self.cfg, "passby_eta_min_saving_s", 60) or 60)
        route_margin = int(getattr(self.cfg, "passby_eta_route_set_margin_s", 20) or 20)
        prio_bonus = float(getattr(self.cfg, "passby_chain_priority_bonus", 40.0) or 40.0)

        front = sorted_trains[int(front_idx)]
        entries = []
        best_entry = None
        best_key = None

        max_j = min(len(sorted_trains), int(front_idx) + 1 + max(1, depth))
        for j in range(int(front_idx) + 1, max_j):
            rear = sorted_trains[j]
            try:
                if str(getattr(rear, "state", "")) not in ("RUN", "DWELL"):
                    continue
                if int(getattr(rear, "passby_station_idx", -1)) == int(station_idx):
                    continue
            except Exception:
                continue

            # Any unresolved train between front and this rear blocks selecting farther trains.
            blocked = False
            for k in range(int(front_idx) + 1, j):
                mid = sorted_trains[k]
                try:
                    if float(getattr(mid, "head_km", 0.0) or 0.0) >= float(station_km) + float(clearance):
                        continue
                    if str(getattr(mid, "passby_role", "")) == "pass" and int(getattr(mid, "passby_station_idx", -1)) == int(station_idx):
                        continue
                except Exception:
                    pass
                blocked = True
                break
            if blocked:
                break

            try:
                rear_st = int(rear.route_station_indices[int(rear.route_i)]) if (rear.route_station_indices and 0 <= int(rear.route_i) < len(rear.route_station_indices)) else -1
            except Exception:
                rear_st = -1
            if int(rear_st) != int(station_idx):
                break

            try:
                d_rear = float(station_km) - float(getattr(rear, "head_km", 0.0) or 0.0)
            except Exception:
                continue
            if float(d_rear) > float(rear_h):
                break
            if float(d_rear) <= -float(clearance):
                continue

            try:
                eta_front_arr = int(sim_clock_s) if (str(getattr(front, "state", "")) == "DWELL" and int(getattr(front, "dwell_station_idx", -1)) == int(station_idx)) else int(self._eta_to_station_s(front, int(station_idx), sorted_trains, int(sim_clock_s), purpose="decision"))
                if str(getattr(front, "state", "")) == "DWELL" and int(getattr(front, "dwell_station_idx", -1)) == int(station_idx):
                    eta_front_dep = int(max(int(getattr(front, "dwell_end_clock_s", eta_front_arr) or eta_front_arr), int(eta_front_arr)))
                else:
                    dwell_f = int(getattr(self.cfg, "dwell_base_s", 0) or 0)
                    try:
                        if front.stop_points and 0 <= int(front.route_i) < len(front.stop_points):
                            dwell_f = self._planned_dwell_s_for_stop(front.stop_points[int(front.route_i)])
                    except Exception:
                        pass
                    dwell_f = int(dwell_f) + int(self._pending_extra_dwell_s_for_station(front, int(station_idx)))
                    eta_front_dep = int(eta_front_arr) + int(dwell_f)
                eta_rear_arr = int(self._eta_to_station_s(rear, int(station_idx), sorted_trains, int(sim_clock_s), purpose="decision"))
                wait_s = max(0, int(eta_front_dep) + int(route_margin) - int(eta_rear_arr))
            except Exception:
                wait_s = 0
            if int(wait_s) < int(min_save):
                # Immediate rear does not warrant pass-by yet; farther rears are even less actionable now.
                break

            score_pack = self._score_passby_actions(int(station_idx), front, rear, sorted_trains, int(sim_clock_s))
            best_action = str(score_pack.get("best_action") or "none")
            best_row = dict(score_pack.get("best_row") or {})
            eff = float(best_row.get("total_score", float("inf")) or float("inf"))
            try:
                eff = float(eff) - float(prio_bonus) * max(0.0, float(self._priority_weight_for_train(rear)) - 1.0)
            except Exception:
                pass
            entry = {
                "rear": rear,
                "rear_idx": int(j),
                "score_pack": score_pack,
                "best_action": best_action,
                "effective_score": float(eff),
                "wait_s": int(wait_s),
            }
            entries.append(entry)
            key = (float(entry["effective_score"]), -float(self._priority_weight_for_train(rear)), int(j))
            if best_entry is None or key < best_key:
                best_entry = entry
                best_key = key
            # A nearer unresolved rear blocks farther ones for the current decision cycle.
            break

        return {"best": best_entry, "entries": entries}

    def _apply_passby_plan(self, station_idx: int, front: Train, rear: Train, sim_clock_s: int, skip_stop: bool = False, decision_log_id: Optional[str] = None) -> bool:
            """Set a station pass-by plan before the front is committed to station entry.

            Normal pass-by sequence:
            1) validate with the original front state;
            2) freeze the plan: front -> LOOP, rear -> MAIN;
            3) execute the slot assignment only when the front actually starts dwell.
            """
            try:
                station_idx = int(station_idx)
            except Exception:
                return False
            if not self._station_allows_passby(int(station_idx)):
                self._set_passby_decision_lock(station_idx, front, rear, "failed", int(sim_clock_s), "station_not_overtake")
                return False
            slots = getattr(self, "station_slots", {}).get(int(station_idx), {})
            if not ("LOOP" in slots and "MAIN" in slots):
                self._set_passby_decision_lock(station_idx, front, rear, "failed", int(sim_clock_s), "no_loop_track")
                return False

            front_no = str(getattr(front, "train_no", ""))
            if slots.get("LOOP") is not None and str(slots.get("LOOP")) != front_no:
                self._set_passby_decision_lock(station_idx, front, rear, "failed", int(sim_clock_s), "loop_occupied")
                return False
            if slots.get("MAIN") is not None and str(slots.get("MAIN")) != front_no:
                self._set_passby_decision_lock(station_idx, front, rear, "failed", int(sim_clock_s), "main_occupied_by_other")
                return False

            # Validate BEFORE mutating front.passby_* fields.
            try:
                front_state = dict(self._front_passby_decision_state(front, int(station_idx)))
            except Exception:
                front_state = {}
            is_chainable = bool(front_state.get("dwell_here", False) and front_state.get("chainable", False))
            if bool(front_state.get("dwell_here", False)):
                if not is_chainable or str(getattr(front, "track_slot", "MAIN")) != "LOOP":
                    self._set_passby_decision_lock(station_idx, front, rear, "failed", int(sim_clock_s), "front_already_dwell_not_loop")
                    return False
            else:
                if bool(front_state.get("committed", False)) or not bool(front_state.get("pre_entry_ok", False)):
                    self._set_passby_decision_lock(station_idx, front, rear, "failed", int(sim_clock_s), "front_committed_or_outside_pre_entry")
                    return False

            self._clear_passby_chain_pending(front, int(station_idx))

            try:
                front.passby_role = "yield"
                front.passby_station_idx = int(station_idx)
                front.passby_partner = str(getattr(rear, "train_no", ""))
                front.pending_main_release = False
                front.pending_main_release_time_s = -1

                rear.passby_role = "pass"
                rear.passby_station_idx = int(station_idx)
                rear.passby_partner = str(getattr(front, "train_no", ""))
                rear.passby_skip_stop = bool(skip_stop)

                if is_chainable:
                    front.passby_hold_active = True
                    front.passby_released = False
                    try:
                        natural_dep = int(max(int(sim_clock_s), int(getattr(front, "dwell_end_clock_s", sim_clock_s) or sim_clock_s)))
                    except Exception:
                        natural_dep = int(sim_clock_s)
                    raw_extra_hold = getattr(self.cfg, "passby_release_timeout_s", getattr(self.cfg, "passby_decision_max_extra_hold_s", 90))
                    extra_hold = 90 if raw_extra_hold in (None, "") else int(raw_extra_hold)
                    front.passby_release_deadline_s = int(natural_dep) + max(0, int(extra_hold))
                else:
                    # Pre-arrival planning. The front runs normally into LOOP and stops there;
                    # do not activate a station-outside hold at planning time.
                    front.passby_hold_active = False
                    front.passby_released = False
                    front.passby_release_deadline_s = -1
                    try:
                        front.dispatch_choice = "recover"
                        front.dispatch_choice_stop_i = int(getattr(front, "route_i", -1) or -1)
                    except Exception:
                        pass

                if bool(skip_stop):
                    try:
                        si = int(getattr(rear, "route_i", 0))
                        nxt_i = int(si) + 1
                        if rear.stop_points and 0 <= nxt_i < len(rear.stop_points):
                            nxt = rear.stop_points[nxt_i]
                            if nxt.arr_sched_s is not None:
                                rear.arr_sched_s = int(nxt.arr_sched_s)
                            elif nxt.dep_sched_s is not None:
                                rear.arr_sched_s = int(nxt.dep_sched_s)
                    except Exception:
                        pass

                key = (int(station_idx), str(getattr(front, "train_no", "")), str(getattr(rear, "train_no", "")))
                self.passby_active[key] = {
                    "station_idx": int(station_idx),
                    "front": front.train_no,
                    "rear": rear.train_no,
                    "released": False,
                    "decision_log_id": decision_log_id,
                }
                if decision_log_id:
                    self._mark_passby_decision_planned(decision_log_id, int(sim_clock_s))
                self._set_passby_decision_lock(station_idx, front, rear, "applied", int(sim_clock_s), "plan_applied")
                return True
            except Exception:
                self._set_passby_decision_lock(station_idx, front, rear, "failed", int(sim_clock_s), "apply_exception")
                return False

    def _update_passby_releases(self, sim_clock_s: int):
        eng = getattr(self, "engine", None)
        if eng is not None:
            return eng._update_passby_releases(int(sim_clock_s))
        return None

    def _show_passby_dialog(self, station_idx: int, front: Train, rear: Train, down_idx: int, front_arr: int, rear_arr: int, lead_s: int, sim_clock_s: int, decision_log_id: Optional[str] = None):
        # Qt path: create a unified decision request and let the UI consume it.
        try:
            st_name = self._station_name_by_idx(int(station_idx))
        except Exception:
            st_name = ""
        try:
            down_name = self._station_name_by_idx(int(down_idx))
        except Exception:
            down_name = ""

        rec = self.tr("rec_passby_yes") if int(lead_s) >= int(getattr(self.cfg, "passby_sched_lead_s", 60) or 60) else self.tr("rec_passby_no")
        msg = self.tr(
            "passby_msg",
            station=str(st_name),
            front=str(getattr(front, "train_no", "")),
            rear=str(getattr(rear, "train_no", "")),
            down=str(down_name),
            front_arr=str(self._format_clock(int(front_arr))),
            rear_arr=str(self._format_clock(int(rear_arr))),
            lead=str(self._format_delay(int(abs(lead_s)))),
            rec=str(rec),
        )
        request = self._build_passby_request(int(station_idx), front, rear, int(sim_clock_s), str(msg), decision_log_id=decision_log_id)
        self._set_dispatcher_request(request)
        return

    def _show_passby_dialog_eta(
        self,
        station_idx: int,
        front: Train,
        rear: Train,
        front_eta_arr: int,
        front_eta_dep: int,
        rear_eta_arr: int,
        wait_s: int,
        saving_s: int,
        sim_clock_s: int,
        decision_log_id: Optional[str] = None,
    ):
        # Qt path: create a unified decision request and let the UI consume it.
        try:
            st_name = self._station_name_by_idx(int(station_idx))
        except Exception:
            st_name = ""

        rec = self.tr("rec_passby_yes") if int(saving_s) >= int(getattr(self.cfg, "passby_eta_min_saving_s", 60) or 60) else self.tr("rec_passby_no")
        msg = self.tr(
            "passby_msg_eta",
            station=str(st_name),
            front=str(getattr(front, "train_no", "")),
            rear=str(getattr(rear, "train_no", "")),
            front_eta_arr=str(self._format_clock(int(front_eta_arr))),
            front_eta_dep=str(self._format_clock(int(front_eta_dep))),
            rear_eta_arr=str(self._format_clock(int(rear_eta_arr))),
            wait=str(self._format_delay(int(wait_s))),
            saving=str(self._format_delay(int(saving_s))),
            rec=str(rec),
        )
        request = self._build_passby_request(int(station_idx), front, rear, int(sim_clock_s), str(msg), decision_log_id=decision_log_id)
        self._set_dispatcher_request(request)
        return

    def _eta_to_station_runtime_s(self, train: Train, station_idx: int, sorted_trains: List[Train], sim_clock_s: int) -> int:
        """Current-state ETA to a station under the train's present ATP / EOA constraints."""
        try:
            if str(getattr(train, "state", "")) == "DWELL" and int(getattr(train, "dwell_station_idx", -1)) == int(station_idx):
                return int(sim_clock_s)
        except Exception:
            pass

        try:
            station_km = float(self.stations[int(station_idx)].km)
        except Exception:
            return int(sim_clock_s)

        dist_km = float(station_km) - float(getattr(train, "head_km", 0.0) or 0.0)
        if dist_km <= 1e-6:
            return int(sim_clock_s)

        try:
            eoa = float(getattr(train, "_cached_eoa_km", 0.0) or 0.0)
            if float(eoa) - float(getattr(train, "head_km", 0.0) or 0.0) <= 1e-6:
                try:
                    ii = sorted_trains.index(train)
                    eoa = float(self._compute_eoa_km_for_train(int(ii), sorted_trains))
                except Exception:
                    eoa = float(self._train_target_km(train))
        except Exception:
            eoa = float(self._train_target_km(train))

        v_atp = float(self._atp_vmax_kmh(train, float(eoa), int(sim_clock_s)))
        v_line = float(self._speed_limit_supervision_kmh(train, int(sim_clock_s)))
        v_allow = max(1.0, min(v_atp, v_line))
        v0 = float(getattr(train, "speed_kmh", 0.0) or 0.0)
        v_est = max(5.0, min(v_allow, max(v0, 0.6 * v_allow)))
        return int(int(sim_clock_s) + (dist_km * 3600.0 / max(1e-6, v_est)))

    def _eta_to_station_decision_s(self, train: Train, station_idx: int, sim_clock_s: int) -> int:
        """Decision ETA to a station for pass-by scoring.

        Unlike the runtime ETA, this estimate intentionally ignores current blocking from the front train.
        It answers the scheduling question "if I set a pass-by plan now, how quickly can this train free-run
        to the candidate station under infrastructure and stopping constraints?".
        """
        try:
            if str(getattr(train, "state", "")) == "DWELL" and int(getattr(train, "dwell_station_idx", -1)) == int(station_idx):
                return int(sim_clock_s)
        except Exception:
            pass

        try:
            station_km = float(self.stations[int(station_idx)].km)
        except Exception:
            return int(sim_clock_s)

        x_km = float(getattr(train, "head_km", 0.0) or 0.0)
        dist_km = float(station_km) - float(x_km)
        if dist_km <= 1e-6:
            return int(sim_clock_s)

        v_kmh = max(0.0, float(getattr(train, "speed_kmh", 0.0) or 0.0))
        a_accel_kmhps = max(0.1, float(getattr(self.cfg, "a_accel_ms2", 0.8) or 0.8) * 3.6)
        a_brake_ms2 = max(0.05, float(getattr(self.cfg, "a_service_ms2", 0.6) or 0.6))
        a_brake_kmhps = float(a_brake_ms2 * 3.6)
        creep_dist_m = max(0.0, float(getattr(self.cfg, "creep_dist_m", 15.0) or 15.0))
        creep_a_ms2 = max(0.05, float(getattr(self.cfg, "creep_a_ms2", 0.30) or 0.30))
        creep_vmax_kmh = max(1.0, float(getattr(self.cfg, "creep_vmax_kmh", 12.0) or 12.0))
        dt_s = 0.5

        # A generous but bounded horizon keeps the estimate lightweight and deterministic.
        max_runtime_s = int(max(60.0, min(3600.0, dist_km * 3600.0 / max(5.0, max(v_kmh, 40.0)) + 600.0)))
        steps = int(max_runtime_s / dt_s) + 2

        elapsed_s = 0.0
        for _ in range(max(1, steps)):
            remain_km = float(station_km) - float(x_km)
            if remain_km <= 1e-6:
                return int(sim_clock_s + math.ceil(elapsed_s))

            remain_m = max(0.0, remain_km * 1000.0)
            v_line_kmh = max(1.0, float(self._speed_limit_at_kmh(float(x_km), int(sim_clock_s + elapsed_s))))
            # Decision ETA must absorb train-specific speed-cap disturbances as well as
            # infrastructure limits. Without this, pass-by scoring can remain over-optimistic after
            # a dispatcher injects a single-train degraded-speed disturbance.
            try:
                _cap = getattr(train, "speed_cap_kmh", None)
                if _cap is not None and float(_cap) > 0:
                    v_line_kmh = min(float(v_line_kmh), float(_cap))
            except Exception:
                pass
            v_stop_kmh = float(math.sqrt(max(0.0, 2.0 * float(a_brake_ms2) * remain_m)) * 3.6)
            if remain_m <= creep_dist_m:
                v_creep_kmh = float(math.sqrt(max(0.0, 2.0 * float(creep_a_ms2) * remain_m)) * 3.6)
                v_stop_kmh = min(v_stop_kmh, min(creep_vmax_kmh, v_creep_kmh))
            v_allow_kmh = max(0.5, min(v_line_kmh, v_stop_kmh))

            if v_kmh < v_allow_kmh - 0.25:
                v_next = min(v_allow_kmh, v_kmh + a_accel_kmhps * dt_s)
            elif v_kmh > v_allow_kmh + 0.25:
                v_next = max(v_allow_kmh, v_kmh - a_brake_kmhps * dt_s)
            else:
                v_next = v_allow_kmh

            v_avg_kmh = max(0.5, 0.5 * (v_kmh + v_next))
            x_km += v_avg_kmh * dt_s / 3600.0
            v_kmh = max(0.0, v_next)
            elapsed_s += dt_s

        return int(sim_clock_s + max_runtime_s)

    def _eta_to_station_raw_s(self, train: Train, station_idx: int, sim_clock_s: int) -> int:
        """Lightweight free-running ETA used by no-constrained-ETA ablations."""
        try:
            if str(getattr(train, "state", "")) == "DWELL" and int(getattr(train, "dwell_station_idx", -1)) == int(station_idx):
                return int(sim_clock_s)
        except Exception:
            pass
        try:
            station_km = float(self.stations[int(station_idx)].km)
            dist_km = float(station_km) - float(getattr(train, "head_km", 0.0) or 0.0)
        except Exception:
            return int(sim_clock_s)
        if dist_km <= 1e-6:
            return int(sim_clock_s)
        try:
            line_v = float(getattr(self.cfg, "line_speed_limit_kmh", 120.0) or 120.0)
        except Exception:
            line_v = 120.0
        try:
            cur_v = float(getattr(train, "speed_kmh", 0.0) or 0.0)
        except Exception:
            cur_v = 0.0
        v_est = max(10.0, min(float(line_v), max(float(cur_v), 0.75 * float(line_v))))
        return int(int(sim_clock_s) + math.ceil(float(dist_km) * 3600.0 / max(1e-6, float(v_est))))

    def _eta_to_station_s(self, train: Train, station_idx: int, sorted_trains: List[Train], sim_clock_s: int, *, purpose: str = "decision") -> int:
        purpose_norm = str(purpose or "decision").strip().lower()
        if purpose_norm == "runtime":
            return int(self._eta_to_station_runtime_s(train, int(station_idx), sorted_trains, int(sim_clock_s)))
        eta_mode = str(getattr(self.cfg, "passby_eta_mode", "constrained") or "constrained").strip().lower()
        if eta_mode in {"raw", "unconstrained", "simplified"}:
            return int(self._eta_to_station_raw_s(train, int(station_idx), int(sim_clock_s)))
        return int(self._eta_to_station_decision_s(train, int(station_idx), int(sim_clock_s)))

    def _planned_dwell_s_for_stop(self, sp: StopPoint) -> int:
        base = int(getattr(self.cfg, "dwell_base_s", 0) or 0)
        try:
            if sp.arr_sched_s is not None and sp.dep_sched_s is not None:
                return int(max(0, int(sp.dep_sched_s) - int(sp.arr_sched_s)))
        except Exception:
            pass
        return int(base)

    def _pending_extra_dwell_s_for_station(self, train: Train, station_idx: int) -> int:
        try:
            pend = int(getattr(train, "extra_dwell_pending_s", 0) or 0)
            if pend <= 0:
                return 0
            pend_idx = int(getattr(train, "extra_dwell_station_idx", -1) or -1)
            if pend_idx < 0 or int(pend_idx) == int(station_idx):
                return int(pend)
        except Exception:
            pass
        return 0

    def _planned_departure_s(self, train: Train, station_idx: int) -> Optional[int]:
        try:
            for sp in getattr(train, "stop_points", []) or []:
                if int(getattr(sp, "station_idx", -1)) == int(station_idx):
                    d = getattr(sp, "dep_sched_s", None)
                    if d is not None:
                        return int(d)
                    a = getattr(sp, "arr_sched_s", None)
                    return int(a) if a is not None else None
        except Exception:
            return None
        return None

    def _terminal_station_idx(self, train: Train) -> Optional[int]:
        try:
            lst = list(getattr(train, "route_station_indices", []) or [])
            if lst:
                return int(lst[-1])
        except Exception:
            pass
        try:
            sps = list(getattr(train, "stop_points", []) or [])
            if sps:
                return int(getattr(sps[-1], "station_idx", -1))
        except Exception:
            pass
        return None

    def _priority_weight_for_train(self, train: Train) -> float:
        try:
            no = str(getattr(train, "train_no", "") or "").strip().upper()
            if no.startswith("E"):
                return float(getattr(self.cfg, "passby_score_priority_E", 3.0) or 3.0)
            if no.startswith("S"):
                return float(getattr(self.cfg, "passby_score_priority_S", 2.0) or 2.0)
            if no.startswith("L"):
                return float(getattr(self.cfg, "passby_score_priority_L", 1.0) or 1.0)
        except Exception:
            pass
        return 1.0

    @staticmethod
    def _late_piecewise_cost(late_s: int) -> float:
        late = int(max(0, int(late_s)))
        if late <= 0:
            return 0.0
        if late <= 60:
            return float(late)
        if late <= 180:
            return float(60 + 2 * (late - 60))
        return float(300 + 4 * (late - 180))

    def _remaining_sched_runtime_to_station_s(self, train: Train, from_station_idx: int, to_station_idx: int, marker_kind: str = "dep") -> int:
        if int(to_station_idx) == int(from_station_idx):
            return 0
        try:
            target_arr = self._planned_arrival_s(train, int(to_station_idx))
            if target_arr is None:
                target_arr = self._planned_departure_s(train, int(to_station_idx))
            if marker_kind == "arr":
                base_t = self._planned_arrival_s(train, int(from_station_idx))
                if base_t is None:
                    base_t = self._planned_departure_s(train, int(from_station_idx))
            else:
                base_t = self._planned_departure_s(train, int(from_station_idx))
                if base_t is None:
                    base_t = self._planned_arrival_s(train, int(from_station_idx))
            if target_arr is None or base_t is None:
                return 0
            return int(max(0, int(target_arr) - int(base_t)))
        except Exception:
            return 0

    def _remaining_sched_runtime_to_terminal_s(self, train: Train, from_station_idx: int, marker_kind: str = "dep") -> int:
        term_idx = self._terminal_station_idx(train)
        if term_idx is None:
            return 0
        return int(self._remaining_sched_runtime_to_station_s(train, int(from_station_idx), int(term_idx), marker_kind=marker_kind))

    def _score_passby_actions(self, station_idx: int, front: Train, rear: Train, sorted_trains: List[Train], sim_clock_s: int) -> dict:
        route_margin = int(getattr(self.cfg, "passby_eta_route_set_margin_s", 20) or 20)
        ontime_thr = int(getattr(self.cfg, "kpi_on_time_threshold_s", 60) or 60)
        tp_miss_penalty = float(getattr(self.cfg, "passby_score_tp_miss_penalty", 120.0) or 120.0)
        headway_w = float(getattr(self.cfg, "passby_score_headway_weight", 0.20) or 0.20)
        front_w = float(getattr(self.cfg, "passby_score_front_sacrifice_weight", 0.90) or 0.90)
        improve_min = float(getattr(self.cfg, "passby_score_min_improve", 20.0) or 20.0)
        front_sac_limit = int(getattr(self.cfg, "passby_score_front_sacrifice_max_s", getattr(self.cfg, "passby_hold_max_s", 300)) or 240)

        front_dwell_here = bool(str(getattr(front, "state", "")) == "DWELL" and int(getattr(front, "dwell_station_idx", -1)) == int(station_idx))
        eta_mode = str(getattr(self.cfg, "passby_eta_mode", "constrained") or "constrained").strip().lower()
        eta_front_arr = int(sim_clock_s) if front_dwell_here else int(self._eta_to_station_s(front, int(station_idx), sorted_trains, int(sim_clock_s), purpose="decision"))
        eta_rear_arr = int(self._eta_to_station_s(rear, int(station_idx), sorted_trains, int(sim_clock_s), purpose="decision"))

        if front_dwell_here:
            try:
                eta_front_dep = int(max(int(getattr(front, "dwell_end_clock_s", eta_front_arr) or eta_front_arr), int(eta_front_arr)))
            except Exception:
                eta_front_dep = int(eta_front_arr)
        else:
            dwell_f = int(getattr(self.cfg, "dwell_base_s", 0) or 0)
            try:
                if front.stop_points and 0 <= int(front.route_i) < len(front.stop_points):
                    dwell_f = self._planned_dwell_s_for_stop(front.stop_points[int(front.route_i)])
            except Exception:
                pass
            dwell_f = int(dwell_f) + int(self._pending_extra_dwell_s_for_station(front, int(station_idx)))
            eta_front_dep = int(eta_front_arr) + int(dwell_f)

        dwell_r = int(getattr(self.cfg, "dwell_base_s", 0) or 0)
        try:
            if rear.stop_points and 0 <= int(rear.route_i) < len(rear.stop_points):
                dwell_r = self._planned_dwell_s_for_stop(rear.stop_points[int(rear.route_i)])
        except Exception:
            pass
        dwell_r = int(dwell_r) + int(self._pending_extra_dwell_s_for_station(rear, int(station_idx)))

        no_wait = int(max(0, int(eta_front_dep) + int(route_margin) - int(eta_rear_arr)))
        # v0.6.5.31: benefit gate. A pass-by should not be proposed merely because a fast train
        # exists somewhere behind the front train. It must be close enough, under constrained ETA,
        # to create a real wait/conflict at this station.
        try:
            min_saved_wait_s = int(getattr(self.cfg, "passby_decision_min_saved_wait_s", 20) or 20)
        except Exception:
            min_saved_wait_s = 20
        try:
            rear_late_tol_s = int(getattr(self.cfg, "passby_decision_rear_late_tolerance_s", 30) or 30)
        except Exception:
            rear_late_tol_s = 30
        try:
            raw_extra_hold_limit_s = getattr(self.cfg, "passby_decision_max_extra_hold_s", 90)
            extra_hold_limit_s = 90 if raw_extra_hold_limit_s in (None, "") else int(raw_extra_hold_limit_s)
        except Exception:
            extra_hold_limit_s = 90
        try:
            front_sac_limit = int(min(int(front_sac_limit), int(extra_hold_limit_s)))
        except Exception:
            pass
        decision_filter_reason = "ok"
        decision_benefit_possible = True
        if int(no_wait) < int(min_saved_wait_s):
            decision_benefit_possible = False
            decision_filter_reason = "rear_wait_too_small"
        if int(eta_rear_arr) > int(eta_front_dep) + int(rear_late_tol_s):
            decision_benefit_possible = False
            decision_filter_reason = "rear_arrives_after_front_natural_departure"
        rear_arr_no = int(max(int(eta_rear_arr), int(eta_front_dep) + int(route_margin)))
        rear_dep_no = int(rear_arr_no + int(dwell_r))

        front_dep_pass_stop = int(max(int(eta_front_dep), int(eta_rear_arr) + int(dwell_r) + int(route_margin)))
        front_dep_pass_skip = int(max(int(eta_front_dep), int(eta_rear_arr) + int(route_margin)))
        front_extra_stop = int(max(0, int(front_dep_pass_stop) - int(eta_front_dep)))
        front_extra_skip = int(max(0, int(front_dep_pass_skip) - int(eta_front_dep)))

        down_front = self._next_station_after(front, int(station_idx))
        down_rear = self._next_station_after(rear, int(station_idx))
        term_front = self._terminal_station_idx(front)
        term_rear = self._terminal_station_idx(rear)

        plan_front_term_arr = self._planned_arrival_s(front, int(term_front)) if term_front is not None else None
        plan_rear_term_arr = self._planned_arrival_s(rear, int(term_rear)) if term_rear is not None else None
        plan_front_down_arr = self._planned_arrival_s(front, int(down_front)) if down_front is not None else None
        plan_rear_down_arr = self._planned_arrival_s(rear, int(down_rear)) if down_rear is not None else None
        plan_headway = None
        if plan_front_term_arr is not None and plan_rear_term_arr is not None:
            plan_headway = int(plan_rear_term_arr) - int(plan_front_term_arr)

        baseline_front_term = int(eta_front_dep) + int(self._remaining_sched_runtime_to_terminal_s(front, int(station_idx), marker_kind="dep"))
        baseline_rear_term = int(rear_dep_no) + int(self._remaining_sched_runtime_to_terminal_s(rear, int(station_idx), marker_kind="dep"))
        baseline_front_late = int(baseline_front_term - int(plan_front_term_arr)) if plan_front_term_arr is not None else 0
        baseline_rear_late = int(baseline_rear_term - int(plan_rear_term_arr)) if plan_rear_term_arr is not None else 0

        def build_row(action_name: str) -> dict:
            if action_name == "none":
                front_dep_pred = int(eta_front_dep)
                rear_arr_pred = int(rear_arr_no)
                rear_marker_pred = int(rear_dep_no)
                rear_marker_kind = "dep"
                front_extra = 0
                control_cost = 0.0
            elif action_name == "pass_stop":
                front_dep_pred = int(front_dep_pass_stop)
                rear_arr_pred = int(eta_rear_arr)
                rear_marker_pred = int(eta_rear_arr + dwell_r)
                rear_marker_kind = "dep"
                front_extra = int(front_extra_stop)
                control_cost = float(getattr(self.cfg, "passby_score_control_penalty_stop", 10.0) or 10.0)
            else:
                front_dep_pred = int(front_dep_pass_skip)
                rear_arr_pred = int(eta_rear_arr)
                rear_marker_pred = int(eta_rear_arr)
                rear_marker_kind = "arr"
                front_extra = int(front_extra_skip)
                control_cost = float(getattr(self.cfg, "passby_score_control_penalty_skip", 25.0) or 25.0)

            infeasible = bool(front_extra > int(front_sac_limit))
            if action_name != "none" and not bool(decision_benefit_possible):
                infeasible = True

            front_term_pred = int(front_dep_pred) + int(self._remaining_sched_runtime_to_terminal_s(front, int(station_idx), marker_kind="dep"))
            rear_term_pred = int(rear_marker_pred) + int(self._remaining_sched_runtime_to_terminal_s(rear, int(station_idx), marker_kind=rear_marker_kind))
            front_term_late = int(front_term_pred - int(plan_front_term_arr)) if plan_front_term_arr is not None else 0
            rear_term_late = int(rear_term_pred - int(plan_rear_term_arr)) if plan_rear_term_arr is not None else 0

            if down_front is not None:
                front_down_pred = int(front_dep_pred) + int(self._remaining_sched_runtime_to_station_s(front, int(station_idx), int(down_front), marker_kind="dep"))
                front_down_late = int(front_down_pred - int(plan_front_down_arr)) if plan_front_down_arr is not None else 0
            else:
                front_down_pred = front_term_pred
                front_down_late = front_term_late
            if down_rear is not None:
                rear_down_pred = int(rear_marker_pred) + int(self._remaining_sched_runtime_to_station_s(rear, int(station_idx), int(down_rear), marker_kind=rear_marker_kind))
                rear_down_late = int(rear_down_pred - int(plan_rear_down_arr)) if plan_rear_down_arr is not None else 0
            else:
                rear_down_pred = rear_term_pred
                rear_down_late = rear_term_late

            front_wt = float(self._priority_weight_for_train(front))
            rear_wt = float(self._priority_weight_for_train(rear))
            term_cost = float(self._late_piecewise_cost(front_term_late) + self._late_piecewise_cost(rear_term_late))
            priority_cost = float((max(0.0, front_wt - 1.0) * self._late_piecewise_cost(front_term_late)) + (max(0.0, rear_wt - 1.0) * self._late_piecewise_cost(rear_term_late)))
            tp_cost = 0.0
            for late_val, wt in ((front_down_late, front_wt), (rear_down_late, rear_wt)):
                if int(late_val) > int(ontime_thr):
                    tp_cost += float(wt) * (float(tp_miss_penalty) + float(max(0, int(late_val) - int(ontime_thr))))
            headway_cost = 0.0
            pred_headway = None
            if plan_headway is not None:
                pred_headway = int(rear_term_pred) - int(front_term_pred)
                headway_cost = float(abs(int(pred_headway) - int(plan_headway)))
            front_sac_cost = float(max(0, int(front_term_late) - int(baseline_front_late)))
            total = float(term_cost + priority_cost + tp_cost + front_w * front_sac_cost + headway_w * headway_cost + control_cost)
            if infeasible:
                total = float("inf")
            return {
                "action": action_name,
                "front_eta_arr_s": int(eta_front_arr),
                "front_eta_dep_s": int(eta_front_dep),
                "rear_eta_arr_s": int(eta_rear_arr),
                "rear_arr_pred_s": int(rear_arr_pred),
                "rear_marker_pred_s": int(rear_marker_pred),
                "front_dep_pred_s": int(front_dep_pred),
                "front_term_pred_s": int(front_term_pred),
                "rear_term_pred_s": int(rear_term_pred),
                "front_term_late_s": int(front_term_late),
                "rear_term_late_s": int(rear_term_late),
                "front_down_late_s": int(front_down_late),
                "rear_down_late_s": int(rear_down_late),
                "term_cost": float(term_cost),
                "priority_cost": float(priority_cost),
                "tp_cost": float(tp_cost),
                "front_sacrifice_cost": float(front_sac_cost),
                "headway_cost": float(headway_cost),
                "control_cost": float(control_cost),
                "total_score": float(total),
                "pred_headway_terminal_s": pred_headway,
                "planned_headway_terminal_s": plan_headway,
                "front_extra_hold_s": int(front_extra),
                "rear_wait_no_passby_s": int(no_wait),
                "decision_benefit_possible": bool(decision_benefit_possible),
                "decision_filter_reason": str(decision_filter_reason),
                "decision_min_saved_wait_s": int(min_saved_wait_s),
                "decision_rear_late_tolerance_s": int(rear_late_tol_s),
                "decision_max_extra_hold_s": int(front_sac_limit),
                "eta_mode": str(eta_mode),
                "infeasible": bool(infeasible),
            }

        scored = [build_row("none"), build_row("pass_stop"), build_row("pass_skip")]
        finite_rows = [r for r in scored if math.isfinite(float(r.get("total_score", float("inf"))))]
        best = min(finite_rows, key=lambda r: float(r.get("total_score", float("inf")))) if finite_rows else scored[0]
        base_none = next((r for r in scored if r.get("action") == "none"), best)
        improve = float(base_none.get("total_score", 0.0)) - float(best.get("total_score", 0.0))
        if str(best.get("action")) != "none" and improve < float(improve_min):
            best = dict(base_none)
            improve = 0.0
        return {
            "best_action": str(best.get("action") or "none"),
            "best_row": best,
            "baseline_row": base_none,
            "score_improve": float(improve),
            "rows": scored,
        }

    def _append_passby_decision_log(self, station_idx: int, front: Train, rear: Train, sim_clock_s: int, score_pack: dict, selected_action: str, applied: bool, decision_group_id: Optional[str] = None) -> Optional[str]:
        try:
            rows = list(score_pack.get("rows", []) or [])
        except Exception:
            rows = []
        best_action = str(score_pack.get("best_action") or "none")
        improve = float(score_pack.get("score_improve", 0.0) or 0.0)
        if not decision_group_id:
            decision_group_id = self._new_passby_decision_group_id()
        selected_row_id = None
        for row in rows:
            try:
                candidate_action = str(row.get("action") or "none")
                is_selected = bool(candidate_action == str(selected_action or "") and str(selected_action or "") not in ("", "none", "not_selected"))
                try:
                    self._passby_decision_seq = int(getattr(self, "_passby_decision_seq", 0) or 0) + 1
                except Exception:
                    self._passby_decision_seq = 1
                decision_row_id = f"PBR{int(self._passby_decision_seq):06d}"
                item = {
                    "run_id": str(getattr(self, "run_id", "") or ""),
                    "decision_group_id": str(decision_group_id),
                    "decision_row_id": str(decision_row_id),
                    "decision_time_s": int(sim_clock_s),
                    "decision_time": self._format_clock(int(sim_clock_s)) if hasattr(self, "_format_clock") else str(sim_clock_s),
                    "station_idx": int(station_idx),
                    "station_id": str(getattr(self.stations[int(station_idx)], "station_id", "")),
                    "station_name": str(getattr(self.stations[int(station_idx)], "name", "")),
                    "front_train": str(getattr(front, "train_no", "")),
                    "rear_train": str(getattr(rear, "train_no", "")),
                    "candidate_action": candidate_action,
                    "best_action": best_action,
                    "selected_action": str(selected_action or "none"),
                    "selected": bool(is_selected),
                    "status": "selected" if is_selected else "candidate",
                    "status_reason": "selected_by_scoring" if is_selected else "candidate_only",
                    "applied": bool(applied and is_selected),
                    "planned_time_s": None,
                    "planned_time": None,
                    "applied_time_s": int(sim_clock_s) if bool(applied and is_selected) else None,
                    "applied_time": self._format_clock(int(sim_clock_s)) if bool(applied and is_selected and hasattr(self, "_format_clock")) else None,
                    "cancelled_time_s": None,
                    "cancelled_time": None,
                    "release_time_s": None,
                    "release_time": None,
                    "release_reason": None,
                    "timeout_grace_time_s": None,
                    "timeout_grace_time": None,
                    "timeout_grace_dist_km": None,
                    "timeout_grace_eta_s": None,
                    "rear_train_distance_to_station_at_timeout_km": None,
                    "rear_train_eta_to_station_at_timeout_s": None,
                    "score_improve_vs_none": float(improve),
                    "total_score": float(row.get("total_score", 0.0) or 0.0),
                    "term_cost": float(row.get("term_cost", 0.0) or 0.0),
                    "priority_cost": float(row.get("priority_cost", 0.0) or 0.0),
                    "tp_cost": float(row.get("tp_cost", 0.0) or 0.0),
                    "front_sacrifice_cost": float(row.get("front_sacrifice_cost", 0.0) or 0.0),
                    "headway_cost": float(row.get("headway_cost", 0.0) or 0.0),
                    "control_cost": float(row.get("control_cost", 0.0) or 0.0),
                    "front_term_late_s": int(row.get("front_term_late_s", 0) or 0),
                    "rear_term_late_s": int(row.get("rear_term_late_s", 0) or 0),
                    "front_down_late_s": int(row.get("front_down_late_s", 0) or 0),
                    "rear_down_late_s": int(row.get("rear_down_late_s", 0) or 0),
                    "front_extra_hold_s": int(row.get("front_extra_hold_s", 0) or 0),
                    "yield_extra_wait_s": int(row.get("front_extra_hold_s", 0) or 0),
                    "rear_wait_no_passby_s": int(row.get("rear_wait_no_passby_s", 0) or 0),
                    "decision_filter_reason": str(row.get("decision_filter_reason", "") or ""),
                    "decision_benefit_possible": bool(row.get("decision_benefit_possible", True)),
                    "decision_max_extra_hold_s": int(row.get("decision_max_extra_hold_s", 0) or 0),
                    "eta_mode": str(row.get("eta_mode") or getattr(self.cfg, "passby_eta_mode", "constrained") or "constrained"),
                    "planned_headway_terminal_s": row.get("planned_headway_terminal_s", None),
                    "pred_headway_terminal_s": row.get("pred_headway_terminal_s", None),
                    "infeasible": bool(row.get("infeasible", False)),
                }
                self.passby_decision_log.append(item)
                try:
                    self._passby_decision_log_index[str(decision_row_id)] = len(self.passby_decision_log) - 1
                except Exception:
                    pass
                if is_selected:
                    selected_row_id = str(decision_row_id)
            except Exception:
                continue
        return selected_row_id

    def _maybe_handle_passby_eta(self, sorted_trains: List[Train], sim_clock_s: int) -> bool:
        """ETA-based pass-by trigger with v30 chained local reordering.

        v30 extends v29 in two lightweight ways:
          1) a yielding front may stay in LOOP and be re-evaluated for another rear after the previous pass clears;
          2) the local station decision chooses the best currently-unblocked rear candidate instead of assuming
             that the first front/rear pair is always the only useful option.
        """
        if not bool(getattr(self.cfg, "enable_passby", True)):
            return False
        policy = self._effective_recovery_policy_code()
        if policy == "none":
            return False

        can_prompt = True
        try:
            last = int(getattr(self, "_passby_last_prompt_clock_s", -10 ** 9) or -10 ** 9)
            if int(sim_clock_s) - int(last) < int(getattr(self.cfg, "passby_prompt_cooldown_s", 120) or 120):
                can_prompt = False
        except Exception:
            can_prompt = True

        if not getattr(self, "station_slots", None):
            return False

        approach_base = float(getattr(self.cfg, "passby_approach_km", 1.0) or 1.0)
        rear_h = float(getattr(self.cfg, "passby_eta_rear_horizon_km", 1.5) or 1.5)
        clearance = float(getattr(self.cfg, "passby_clearance_km", 0.05) or 0.05)
        grace_s = int(getattr(self.cfg, "passby_chain_release_grace_s", 20) or 20)
        advisory_extend = max(0.4, min(1.2, 0.5 * float(rear_h) + 0.15))
        advisory_approach = max(float(approach_base), min(float(approach_base) + advisory_extend, max(float(approach_base) * 1.35, float(rear_h) + 0.25)))
        urgent_rear_km = min(float(rear_h), max(0.35, float(clearance) * 4.0))

        handled_pending = set()
        pending_map = dict(getattr(self, "_passby_chain_pending", {}) or {})

        for i in range(max(0, len(sorted_trains) - 1)):
            front = sorted_trains[i]
            if str(getattr(front, "state", "")) not in ("RUN", "DWELL"):
                continue

            front_decision = None
            chainable = False
            try:
                if str(getattr(front, "state", "")) == "DWELL":
                    st_idx = int(getattr(front, "dwell_station_idx", -1))
                else:
                    if not (front.route_station_indices and 0 <= int(front.route_i) < len(front.route_station_indices)):
                        continue
                    st_idx = int(front.route_station_indices[int(front.route_i)])
                front_decision = dict(self._front_passby_decision_state(front, int(st_idx)))
                chainable = bool(front_decision.get("chainable", False))
            except Exception:
                continue

            if st_idx <= 0 or st_idx >= (len(self.stations) - 1):
                continue

            slots = getattr(self, "station_slots", {}).get(int(st_idx), {})
            if not ("LOOP" in slots and "MAIN" in slots):
                continue

            station_km = float(self.stations[int(st_idx)].km)
            front_no = str(getattr(front, "train_no", ""))
            if not chainable:
                # Normal pass-by must be decided in the pre-entry window, before the front commits to MAIN/LOOP.
                if not bool((front_decision or {}).get("pre_entry_ok", False)):
                    continue
                if slots.get("LOOP") is not None and str(slots.get("LOOP")) != front_no:
                    continue
                if slots.get("MAIN") is not None and str(slots.get("MAIN")) != front_no:
                    continue
                d_front = float((front_decision or {}).get("dist_to_station", station_km - float(getattr(front, "head_km", 0.0) or 0.0)))
                commit_km = float((front_decision or {}).get("commit_km", self._passby_commit_distance_km(int(st_idx))))
                urgent_rear = False
                try:
                    urgent_rear = self._has_urgent_passby_rear_candidate(int(i), int(st_idx), sorted_trains, float(urgent_rear_km), float(clearance))
                except Exception:
                    urgent_rear = False
                allowed_front_window = float(advisory_approach) if bool(urgent_rear) else float(approach_base)
                if not (float(commit_km) < float(d_front) <= float(allowed_front_window)):
                    continue
                try:
                    if int(getattr(front, "passby_station_idx", -1)) == int(st_idx):
                        continue
                except Exception:
                    pass
            else:
                handled_pending.add((int(st_idx), str(front_no)))
                if slots.get("LOOP") is not None and str(slots.get("LOOP")) != front_no:
                    continue
                if slots.get("MAIN") is not None and str(slots.get("MAIN")) not in ("", front_no):
                    continue

            pick = self._choose_passby_candidate_for_front(int(i), int(st_idx), sorted_trains, int(sim_clock_s))
            best_entry = dict(pick.get("best") or {}) if isinstance(pick, dict) else {}
            entries = list(pick.get("entries", []) or []) if isinstance(pick, dict) else []

            if not best_entry:
                if chainable:
                    since = self._get_passby_chain_pending_since(front, int(st_idx))
                    if since is not None and int(sim_clock_s) - int(since) >= int(grace_s):
                        self._release_yield_front(front, int(st_idx))
                continue

            rear = best_entry.get("rear")
            if rear is None:
                continue
            score_pack = dict(best_entry.get("score_pack") or {})
            best_action = str(best_entry.get("best_action") or "none")
            score_gain = float(score_pack.get("score_improve", 0.0) or 0.0)

            if best_action == "none":
                decision_group_id = self._new_passby_decision_group_id()
                for ent in entries:
                    r = ent.get("rear")
                    if r is None:
                        continue
                    self._append_passby_decision_log(int(st_idx), front, r, int(sim_clock_s), dict(ent.get("score_pack") or {}), selected_action="none", applied=False, decision_group_id=decision_group_id)
                if chainable:
                    since = self._get_passby_chain_pending_since(front, int(st_idx))
                    if since is not None and int(sim_clock_s) - int(since) >= int(grace_s):
                        self._release_yield_front(front, int(st_idx))
                continue

            selected_rear_no = str(getattr(rear, "train_no", ""))
            if self._passby_decision_blocked(int(st_idx), front, rear):
                continue
            decision_group_id = self._new_passby_decision_group_id()
            selected_log_id = None
            if policy == "advisory":
                if not can_prompt:
                    continue
                try:
                    self._passby_last_prompt_clock_s = int(sim_clock_s)
                except Exception:
                    pass
                self._set_passby_decision_lock(int(st_idx), front, rear, "prompted", int(sim_clock_s), "advisory_prompt")
                self._set_running(False)
                for ent in entries:
                    r = ent.get("rear")
                    if r is None:
                        continue
                    sel = best_action if str(getattr(r, "train_no", "")) == selected_rear_no else "not_selected"
                    row_id = self._append_passby_decision_log(int(st_idx), front, r, int(sim_clock_s), dict(ent.get("score_pack") or {}), selected_action=sel, applied=False, decision_group_id=decision_group_id)
                    if str(getattr(r, "train_no", "")) == selected_rear_no and row_id:
                        selected_log_id = row_id
                try:
                    best_row = dict(score_pack.get("best_row") or {})
                    self._show_passby_dialog_eta(int(st_idx), front, rear, int(best_row.get("front_eta_arr_s", sim_clock_s) or sim_clock_s), int(best_row.get("front_eta_dep_s", sim_clock_s) or sim_clock_s), int(best_row.get("rear_eta_arr_s", sim_clock_s) or sim_clock_s), int(best_entry.get("wait_s", 0) or 0), int(max(0, int(score_gain))), int(sim_clock_s), decision_log_id=selected_log_id)
                finally:
                    pass
                return True

            for ent in entries:
                r = ent.get("rear")
                if r is None:
                    continue
                sel = best_action if str(getattr(r, "train_no", "")) == selected_rear_no else "not_selected"
                row_id = self._append_passby_decision_log(int(st_idx), front, r, int(sim_clock_s), dict(ent.get("score_pack") or {}), selected_action=sel, applied=False, decision_group_id=decision_group_id)
                if str(getattr(r, "train_no", "")) == selected_rear_no and row_id:
                    selected_log_id = row_id

            ok = False
            skip_stop = bool(best_action == "pass_skip")
            try:
                ok = bool(self._apply_passby_plan(int(st_idx), front, rear, int(sim_clock_s), skip_stop=bool(skip_stop), decision_log_id=selected_log_id))
            except Exception:
                ok = False

            if not ok and selected_log_id:
                self._mark_passby_decision_cancelled(selected_log_id, int(sim_clock_s), reason="apply_failed")

            if ok:
                self._clear_passby_chain_pending(front, int(st_idx))
                try:
                    self._passby_last_prompt_clock_s = int(sim_clock_s)
                except Exception:
                    pass
                try:
                    self._append_log_line(
                        f"[PASS-BY][V30] {str(getattr(front, 'train_no',''))} -> {str(getattr(rear,'train_no',''))} at {self._station_name_by_idx(int(st_idx))} action={best_action} gain~{score_gain:.1f}"
                    )
                except Exception:
                    pass
                return True

        # Release any stale pending yield fronts that were not reselected in this cycle.
        try:
            tmap = {str(getattr(t, "train_no", "")): t for t in sorted_trains}
            for (sidx, front_no), since in list(pending_map.items()):
                if (int(sidx), str(front_no)) in handled_pending:
                    continue
                fr = tmap.get(str(front_no))
                if fr is None:
                    continue
                if int(sim_clock_s) - int(since) >= int(grace_s):
                    self._release_yield_front(fr, int(sidx))
        except Exception:
            pass

        return False

    def _maybe_prompt_passby_schedfirst(self, sorted_trains: List[Train], sim_clock_s: int) -> bool:
            """Schedule-first pass-by prompt.

            More realistic trigger: decide in the approach section (between stations), not after front already dwells.
            We infer 'fast rear' primarily from timetable: rear scheduled earlier than front at downstream station by threshold.
            """
            if self._effective_recovery_policy_code() != "advisory":
                return False
            if not (getattr(self, "timetable_loaded", False) and getattr(self, "has_started", False)):
                return False
            if not bool(getattr(self, "running", False)):
                return False
            if not bool(getattr(self.cfg, "enable_passby", True)):
                return False

            lead_th = int(getattr(self.cfg, "passby_sched_lead_s", 60) or 60)
            cooldown = int(getattr(self.cfg, "passby_prompt_cooldown_s", 120) or 120)
            approach_km = float(getattr(self.cfg, "passby_approach_km", 0.5) or 0.5)
            commit_km = float(self._passby_commit_distance_km(-1))

            stations = getattr(self, "stations", []) or []
            if len(stations) < 3:
                return False

            for i in range(1, len(sorted_trains)):
                rear = sorted_trains[i]
                front = sorted_trains[i - 1]

                # Decide BEFORE front enters DWELL (realistic route setting window)
                if str(getattr(front, "state", "")) != "RUN":
                    continue

                # Candidate pass-by station: the front's current target station
                try:
                    st_idx = int(self._train_target_station_idx(front))
                except Exception:
                    continue

                if st_idx <= 0 or st_idx >= len(stations) - 1:
                    continue

                # Station must have LOOP and LOOP must be free at decision time
                slots = getattr(self, "station_slots", {}).get(st_idx, {})
                if not ("LOOP" in slots and slots.get("LOOP") is None):
                    continue

                # Front must be in the pre-entry decision window, not already committed to the station throat.
                try:
                    station_km = float(getattr(stations[st_idx], "km", 0.0))
                    dist_to_station = station_km - float(getattr(front, "head_km", 0.0))
                    commit_km = float(self._passby_commit_distance_km(int(st_idx)))
                except Exception:
                    continue
                if not (float(commit_km) < dist_to_station <= approach_km):
                    continue

                # Rear must also be targeting this station (otherwise it is not the immediate conflict)
                try:
                    if int(self._train_target_station_idx(rear)) != int(st_idx):
                        continue
                except Exception:
                    continue

                # Determine downstream station index for timetable comparison
                down_idx = self._next_station_after(rear, st_idx)
                if down_idx is None:
                    continue

                front_arr = self._planned_arrival_s(front, down_idx)
                rear_arr = self._planned_arrival_s(rear, down_idx)
                if front_arr is None or rear_arr is None:
                    continue

                lead = int(front_arr) - int(rear_arr)  # >0 means rear scheduled earlier at downstream
                if lead < lead_th:
                    continue

                key = (int(st_idx), str(getattr(front, "train_no", "")), str(getattr(rear, "train_no", "")))
                if self._passby_decision_blocked(int(st_idx), front, rear):
                    continue
                last = int(getattr(self, "_passby_last_prompt_clock_s", {}).get(key, -10**9) or -10**9)
                if int(sim_clock_s) - last < cooldown:
                    continue
                self._passby_last_prompt_clock_s[key] = int(sim_clock_s)
                self._set_passby_decision_lock(int(st_idx), front, rear, "prompted", int(sim_clock_s), "schedule_first_prompt")

                # Pause and prompt
                self._pause_sim()
                decision_group_id = self._new_passby_decision_group_id()
                score_pack = {"best_action": "pass_stop", "score_improve": float(lead), "rows": [
                    {"action": "none", "total_score": float(lead)},
                    {"action": "pass_stop", "total_score": 0.0},
                    {"action": "pass_skip", "total_score": 5.0},
                ]}
                selected_log_id = self._append_passby_decision_log(int(st_idx), front, rear, int(sim_clock_s), score_pack, selected_action="pass_stop", applied=False, decision_group_id=decision_group_id)
                try:
                    self._show_passby_dialog(st_idx, front, rear, int(down_idx), int(front_arr), int(rear_arr), int(lead), int(sim_clock_s), decision_log_id=selected_log_id)
                except Exception:
                    try:
                        if selected_log_id:
                            self._mark_passby_decision_cancelled(selected_log_id, int(sim_clock_s), reason="dialog_failed")
                        self._resume_sim()
                    except Exception:
                        pass
                return True

            return False

    def loop(self):
        now = time.perf_counter()
        dt_real = now - self._last_perf
        self._last_perf = now

        eng = getattr(self, "engine", None)
        if eng is None:
            delay_ms = 33
        else:
            delay_ms = eng.step_frame(dt_real)

        if self.is_follow_view:
            self.update_follow_camera()

        try:
            self.render_world()
        except Exception:
            pass

        try:
            self._batch_experiment_tick()
        except Exception:
            pass
        self.canvas.after(delay_ms, self.loop)

class HeadlessPanoramaBackend(_QtBackendLogicMixin):
    """Qt 第一阶段去 Tk 化后端。

    目标不是一次性移除 PanoramaUI 的全部业务方法，而是先把 Qt 真实运行链
    从隐藏 Tk root / widget tree 中剥离出来，仅保留轻量 headless 占位对象。
    """

    def __init__(self):
        self.root = _HeadlessRoot()
        self._headless_mode = True
        self._pending_dispatcher_prompt = None
        self._dispatcher_request = None
        self._advanced_visible = False
        self._pending_layout_refresh = False
        self._user_has_panned = False
        self._layout_signature = None
        self._advanced_panel_default_h = 250
        self._advanced_panel_min_h = 130
        self._advanced_panel_max_ratio = 0.55
        self._advanced_panel_last_height = self._advanced_panel_default_h
        self._canvas_pane_min_h = 280

        self.lang_code = 'en'
        self._lang_disp_to_code = {'English': 'en', '中文': 'zh'}
        self._lang_code_to_disp = {v: k for k, v in self._lang_disp_to_code.items()}
        self.recovery_policy_code = 'auto'
        self._pending_disturb_by_train: Dict[str, dict] = {}
        self._dist_type_disp_to_code: Dict[str, str] = {}
        self._dist_type_code_to_disp: Dict[str, str] = {}
        self._rp_disp_list = []
        self._rp_disp_to_code = {}
        self._rp_code_to_disp = {}

        self.simulation_config: Optional[SimulationConfig] = None
        self.simulation_state: Optional[SimulationState] = None
        self.engine: Optional[SimulationEngine] = None

        self.cn_font = 'Arial'
        try:
            ensure_mpl_style(prefer_cn_font=self.cn_font)
        except Exception:
            pass
        self.cfg = SignallingConfig()
        self.railway_profile_key = '市域铁路优先（轻量）'
        self._apply_railway_profile(self.railway_profile_key, sync_widgets=False, update_summary=False)
        self.paper_variant_code = str(getattr(self.cfg, 'paper_variant', 'proposed_eta') or 'proposed_eta')

        self._custom_line_json_path: Optional[str] = None
        self._last_loaded_scenario_definition_path: Optional[str] = None
        self._current_scenario_template_cn: str = '1. 基线场景'
        self._last_loaded_disturbance_script_path: Optional[str] = None
        self._current_disturbance_script_cn: str = '0. 无扰动脚本'
        self._disturbance_script_rules: List[DisturbanceScriptRule] = []
        self._disturbance_rule_state: Dict[str, bool] = {}
        self.disturbance_audit_log: List[dict] = []
        self._last_disturbance_audit_csv_path: str = ''
        self._current_experiment_suite_cn: str = '1. 策略对比实验'
        self._batch_experiment_state: Optional[dict] = None
        self._batch_progress_win = None
        self._batch_progress_lbl = None
        self._batch_progress_pb = None

        self._perf_run: Dict[str, Any] = {
            'wall_start': None,
            'wall_end': None,
            'frames': 0,
            'steps_running': 0,
            'dt_real_sum_s': 0.0,
            'dt_sim_sum_s': 0.0,
        }

        self.rng = random.Random(int(getattr(self.cfg, 'random_seed', 0) or 0))
        self.prediction_service = PredictionService(self)

        self.run_id: str = ''
        self.timetable_path: Optional[str] = None
        self.completed_runs: Dict[str, TrainRunRecord] = {}
        self._kpi_cache: Optional[dict] = None
        self._last_results_rows: Optional[List[dict]] = None
        self._forecast_cache_rows: Optional[List[dict]] = None
        self._last_readable_report_path: str = ''
        self._forecast_cache_meta: Optional[dict] = None
        self._forecast_cache_reset_clock_s: Optional[int] = None
        self._forecast_accum_s: float = 0.0
        self._prediction_cache_summary_rows: Optional[List[dict]] = None
        self._prediction_cache_station_rows: Optional[List[dict]] = None
        self._prediction_cache_point_rows: Optional[List[dict]] = None
        self._prediction_cache_snapshot: Optional[dict] = None
        self._prediction_cache_overview: Optional[dict] = None
        self._forecast_last_pred: Dict[Tuple[str, int], dict] = {}
        self._forecast_eval_samples: List[dict] = []
        self._forecast_mc_cache_rows: Optional[List[dict]] = None
        self._forecast_mc_cache_meta: Optional[dict] = None
        self._forecast_mc_cache_reset_clock_s: Optional[int] = None

        self.passby_decision_log: List[dict] = []
        self._last_passby_decision_log_path: str = ''
        self._passby_chain_pending: Dict[Tuple[int, str], int] = {}
        self._passby_decision_seq: int = 0
        self._passby_decision_log_index: Dict[str, int] = {}
        self._speed_limit_cache_clock_s: Optional[int] = None
        self._speed_limit_cache_table: Optional[Tuple[List[float], List[float]]] = None

        self.stations: List[StationDef] = [
            StationDef(station_id='A', name='A站（左）', km=0.0, passing_tracks=1, passby_mode='none', station_role='terminal'),
            StationDef(station_id='B', name='B站（右）', km=5.0, passing_tracks=1, passby_mode='none', station_role='terminal'),
        ]
        self._custom_line_stations: Optional[List[StationDef]] = None
        self._rebuild_station_index()

        self.track_y = 290
        self.world_w = 1360
        self.margin = 128
        self.run_x1 = self.margin
        self.run_x2 = self.world_w - self.margin
        self.use_extended_world = True
        self._ref_span_km = None
        self._px_per_km = None
        self._pan_active = False
        self._pan_last_xy = (0, 0)
        self._rebuild_track_geometry()

        self.loop_track_world_offset = 18.0
        self._init_station_slots()

        self.view_scale = 1.0
        self.off_x = 0.0
        self.off_y = 0.0
        self.is_follow_view = False
        self.follow_zoom = 2.7
        self.follow_train: Optional[Train] = None
        self.world_items: List[dict] = []

        self.time_scale = 1.0
        self.sim_elapsed_s = 0.0
        self.sim_start_clock_s: Optional[int] = None
        self._last_perf = time.perf_counter()
        self._last_sim_clock_s: Optional[int] = None
        self.running = False
        self.has_started = False
        self.timetable_loaded = False
        self.plans: List[TrainPlan] = []
        self.trains: List[Train] = []
        self._train_item_to_ref: Dict[int, Train] = {}
        self._authority_accum_s = 0.0
        self.speed_log: Dict[str, List[Tuple[float, float]]] = {}
        self._log_accum_s = 0.0
        self.log_period_s = 1.0
        self._has_log_cached = False
        self.completed_runs.clear()
        self._kpi_cache = None

        self._build_ui()
        self.renderer: RendererAdapter = _NullRenderer()
        self._build_world()
        self.engine = SimulationEngine(self)
        self._refresh_sim_architecture_snapshots()
        self._set_running(False)

    def _build_ui(self):
        self._rebuild_preset_display_maps()
        try:
            self._rebuild_recovery_policy_display_maps()
        except Exception:
            pass
        try:
            self._rebuild_paper_variant_display_maps()
        except Exception:
            pass
        try:
            self._rebuild_disturbance_type_maps()
        except Exception:
            pass

        self.canvas = _HeadlessCanvas(width=1280, height=720)
        self.main_paned = _HeadlessWidget()
        self.canvas_holder = _HeadlessWidget()
        self.advanced_outer = _HeadlessWidget()
        self.advanced_notebook = _HeadlessWidget()
        self.disturbance_script_menu = _HeadlessMenu()

        def _disp(kind: str, cn: str) -> str:
            mp = {
                'profile': getattr(self, '_profile_cn_to_disp', {}),
                'speed_profile': getattr(self, '_sp_cn_to_disp', {}),
                'tsr': getattr(self, '_tsr_cn_to_disp', {}),
                'dwell': getattr(self, '_dwell_cn_to_disp', {}),
                'line': getattr(self, '_line_cn_to_disp', {}),
                'scenario_template': getattr(self, '_scenario_template_cn_to_disp', {}),
                'disturbance_script': getattr(self, '_disturbance_script_cn_to_disp', {}),
                'experiment_suite': getattr(self, '_experiment_suite_cn_to_disp', {}),
            }.get(kind, {})
            return str(mp.get(cn, cn))

        self.lang_disp_var = _HeadlessVar(self._lang_code_to_disp.get(getattr(self, 'lang_code', 'en'), 'English'))
        self.railway_profile_var = _HeadlessVar(_disp('profile', self.railway_profile_key))
        self.speed_profile_var = _HeadlessVar(_disp('speed_profile', list(SPEED_PROFILE_PRESETS.keys())[0]))
        self.tsr_var = _HeadlessVar(_disp('tsr', list(TSR_PRESETS.keys())[0]))
        self.tsr_scenario_var = self.tsr_var
        self.dwell_var = _HeadlessVar(_disp('dwell', list(DWELL_PRESETS.keys())[0]))
        self.dwell_scenario_var = self.dwell_var
        default_line = qt_default_line_preset()
        self.line_preset_var = _HeadlessVar(_disp('line', default_line))
        self.scenario_template_var = _HeadlessVar(_disp('scenario_template', getattr(self, '_current_scenario_template_cn', '1. 基线场景')))
        self.disturbance_script_var = _HeadlessVar(_disp('disturbance_script', getattr(self, '_current_disturbance_script_cn', '0. 无扰动脚本')))
        self.experiment_suite_var = _HeadlessVar(_disp('experiment_suite', getattr(self, '_current_experiment_suite_cn', '1. 策略对比实验')))
        self.recovery_policy_disp_var = _HeadlessVar(str(getattr(self, '_rp_code_to_disp', {}).get(self.recovery_policy_code, self.recovery_policy_code)))
        self.paper_variant_disp_var = _HeadlessVar(str(getattr(self, '_variant_code_to_disp', {}).get(self.paper_variant_code, self.paper_variant_code)))
        self.time_scale_var = _HeadlessVar(float(self.time_scale))
        self.seed_var = _HeadlessVar(int(getattr(self.cfg, 'random_seed', 0) or 0))
        self.forecast_enabled_var = _HeadlessVar(False)
        self.export_async_var = _HeadlessVar(True)
        self.export_svg_var = _HeadlessVar(True)
        self.export_pdf_var = _HeadlessVar(True)
        self.copy_inputs_var = _HeadlessVar(True)
        self.export_mc_var = _HeadlessVar(False)
        self.export_mc_n_var = _HeadlessVar(50)
        self.plot_train_var = _HeadlessVar('')
        self.dist_train_var = _HeadlessVar('')
        self.dist_type_disp_var = _HeadlessVar('')
        self.dist_value_var = _HeadlessVar('')

        for name in [
            'btn_load', 'btn_start', 'btn_pause', 'btn_plot', 'btn_export', 'btn_export_kpi', 'btn_export_run_graph',
            'btn_build_experiment_summary', 'btn_run_experiment_batch', 'btn_export_forecast', 'btn_export_speed',
            'btn_export_readable', 'btn_dist_apply', 'btn_dist_clear', 'lbl_file', 'lbl_pan_hint', 'cmb_plot_train',
            'cmb_dist_train', 'txt_log', 'lbl_pred_summary_1', 'lbl_pred_summary_2', 'lbl_pred_summary_3', 'lbl_pred_summary_4',
            'lbl_restrictions', 'lbl_scenario_summary', 'lbl_runtime_hint', 'lbl_runtime_value', 'lbl_dataset_value'
        ]:
            setattr(self, name, _HeadlessWidget())

    def _refresh_buttons(self):
        return None

    def _schedule_layout_refresh(self):
        return None

    def _on_window_configure(self, *_args, **_kwargs):
        return None

    def _create_export_progress_window(self, title: str):
        return _HeadlessWidget(), _HeadlessWidget(), _HeadlessWidget()

    def _create_batch_progress_window(self, title: str):
        lbl = _HeadlessWidget()
        pb = _HeadlessWidget()
        try:
            lbl.config(text=str(title))
        except Exception:
            pass
        try:
            pb.config(value=0)
        except Exception:
            pass
        return _HeadlessWidget(), lbl, pb

    def _finish_batch_progress_window(self):
        self._batch_progress_win = None
        self._batch_progress_lbl = None
        self._batch_progress_pb = None
