from __future__ import annotations
from . import core as _prev
def _merge_module(namespace):
    globals().update({k: v for k, v in namespace.items() if k not in {'__name__', '__package__', '__loader__', '__spec__', '__file__', '__cached__'}})

_merge_module(_prev.__dict__)

from .legacy_panorama import HeadlessPanoramaBackend


def _qt_runtime_lang(runtime: Any = None) -> str:
    try:
        if runtime is not None:
            ui = getattr(runtime, 'ui', None)
            lang = getattr(ui, 'lang_code', None)
            if str(lang or '') in ('zh', 'en'):
                return 'zh' if str(lang) == 'zh' else 'en'
    except Exception:
        pass
    try:
        return 'zh' if str(qt_active_language_code()) == 'zh' else 'en'
    except Exception:
        return 'en'


def _qt_runtime_event_name(name: str, lang: str) -> str:
    key = str(name or '').strip().lower()
    if lang == 'zh':
        return {
            'arrival': '到达',
            'departure': '发车',
            'run': '运行',
            'running': '运行',
            'dwell': '停站',
            'dwelling': '停站',
            'passed': '通过',
            'hold': '扣停',
        }.get(key, str(name or ''))
    return str(name or '')


def _qt_runtime_event_note(note: str, lang: str) -> str:
    key = str(note or '').strip().lower()
    if lang == 'zh':
        return {
            'actual': '实际',
            'upcoming': '即将发生',
            'current': '当前',
            'passed': '已发生',
            'timeline': '时间轴',
        }.get(key, str(note or ''))
    return str(note or '')


def _qt_runtime_state_word(running: bool, lang: str) -> str:
    return ('运行中' if bool(running) else '已暂停') if lang == 'zh' else ('running' if bool(running) else 'paused')


def _qt_runtime_log_header(label: str, running: bool, train_count: int, speed_factor: float, lang: str) -> str:
    if lang == 'zh':
        return f"{label} · {_qt_runtime_state_word(running, lang)} · {int(train_count)} 列车 · x{float(speed_factor):.1f}"
    return f"{label} · {_qt_runtime_state_word(running, lang)} · {int(train_count)} trains · x{float(speed_factor):.1f}"


def _qt_runtime_event_log_message(train: str, event_name: str, location: str, offset: str, lang: str) -> str:
    if lang == 'zh':
        return f"{train} {_qt_runtime_event_name(event_name, lang)} @ {location}（{offset}）"
    return f"{train} {event_name} @ {location} ({offset})"

if PYSIDE6_AVAILABLE:
    from PySide6.QtCore import Qt, QTimer, QPoint, QPointF, QRectF
    from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen, QAction
    from PySide6.QtWidgets import (
        QApplication, QFileDialog, QCheckBox, QComboBox, QFrame, QGridLayout,
        QGroupBox, QHBoxLayout, QHeaderView, QLabel, QMainWindow, QMessageBox,
        QPushButton, QSizePolicy, QSlider, QSplitter, QStatusBar, QTableWidget,
        QTableWidgetItem, QToolBar, QVBoxLayout, QWidget
    )

if PYSIDE6_AVAILABLE:
    @dataclass
    class QtRuntimeMetrics:
        line_preset_name: str = ""
        sim_t: float = 0.0
        running: bool = False
        speed_factor: float = 1.0
        train_count: int = 0
        selected_train_name: str = ""
        selected_train_state: str = ""
        selected_train_speed_kmh: float = 0.0
        selected_train_km: float = 0.0

    class QtRuntimeSessionBase(ABC):
        """Qt 侧运行时会话边界。

        这不是正式的现实接口层，而是 Tk->Qt 迁移过程中的过渡边界：
        Qt 控制器只依赖 session，后续可把样机 runtime 换成真实 engine bridge。
        """

        @abstractmethod
        def available_line_presets(self) -> List[str]:
            raise NotImplementedError

        @abstractmethod
        def current_line_preset(self) -> str:
            raise NotImplementedError

        @abstractmethod
        def set_line_preset(self, preset_name: str):
            raise NotImplementedError

        def last_timetable_check_payload(self) -> Dict[str, Any]:
            return {
                'report': self._last_timetable_check_report,
                'detail': str(self._last_timetable_check_detail or ''),
                'lang': str(self._last_timetable_check_lang or 'en'),
                'decision': str(self._last_timetable_check_decision or 'continue'),
                'fix_notes': list(self._last_timetable_check_fix_notes or []),
                'path': str(self._last_timetable_check_path or ''),
            }

        def reset_runtime(self):
            raise NotImplementedError

        @abstractmethod
        def set_running(self, running: bool):
            raise NotImplementedError

        @abstractmethod
        def set_speed_factor(self, speed_factor: float):
            raise NotImplementedError

        @abstractmethod
        def tick(self, dt_real: float):
            raise NotImplementedError

        @abstractmethod
        def build_scene(self, follow_mode: bool = False, follow_train_id: Optional[int] = None) -> SceneSnapshot:
            raise NotImplementedError

        @abstractmethod
        def build_metrics(self, selected_train_id: Optional[int] = None) -> QtRuntimeMetrics:
            raise NotImplementedError

        @abstractmethod
        def get_train_ref(self, canvas_id: Optional[int]) -> Optional[Dict[str, Any]]:
            raise NotImplementedError

        @abstractmethod
        def iter_train_rows(self) -> List[Dict[str, Any]]:
            raise NotImplementedError

        @abstractmethod
        def train_item_to_ref_map(self) -> Dict[int, Dict[str, Any]]:
            raise NotImplementedError

        @abstractmethod
        def fit_world_bounds(self) -> Tuple[float, float, float, float]:
            raise NotImplementedError

        @abstractmethod
        def project_train_head_world(self, canvas_id: Optional[int]) -> Optional[Tuple[float, float]]:
            raise NotImplementedError

        def runtime_label(self) -> str:
            return "Runtime"

        def runtime_subtitle(self) -> str:
            return ""

        def supports_timetable_loading(self) -> bool:
            return False

        def load_timetable(self, path: str) -> Tuple[bool, str]:
            return False, "当前运行时不支持时刻表加载。"

        def loaded_timetable_path(self) -> str:
            return ""

        def can_seek(self) -> bool:
            return False

        def time_bounds(self) -> Tuple[float, float]:
            metrics = self.build_metrics()
            current = float(getattr(metrics, "sim_t", 0.0) or 0.0)
            return current, current

        def seek_to(self, sim_t: float):
            return None

        def format_sim_time(self, sim_t: float) -> str:
            return f"{float(sim_t or 0.0):6.1f} s"

        def selected_train_schedule_rows(self, canvas_id: Optional[int]) -> List[Dict[str, Any]]:
            return []

        def close(self):
            return None

    class QtPrototypeRuntimeSession(QtRuntimeSessionBase):
        def __init__(self):
            self.train_draw_len_km = 0.55
            self.speed_factor = 1.0
            self.running = True
            self.sim_t = 0.0
            self._next_item_id = 4000
            self.train_item_to_ref: Dict[int, Dict[str, Any]] = {}
            self.mock_trains: List[Dict[str, Any]] = []
            default_name = qt_default_line_preset()
            self.line_preset_name = default_name
            self.stations: List[StationDef] = []
            self.geometry: Optional[TrackGeometry] = None
            self.world_items: List[WorldItemState] = []
            self.world_bounds: Tuple[float, float, float, float] = (0.0, 0.0, 1200.0, 720.0)
            self.set_line_preset(default_name)
            self.reset_runtime()

        def _new_train_item_id(self) -> int:
            self._next_item_id += 1
            return int(self._next_item_id)

        def _km_to_world_x(self, km: float) -> float:
            return 140.0 + float(km) * 70.0

        def available_line_presets(self) -> List[str]:
            return list(LINE_PRESET_PRESETS.keys())

        def current_line_preset(self) -> str:
            return str(self.line_preset_name or "")

        def set_line_preset(self, preset_name: str):
            raw = list(copy.deepcopy(LINE_PRESET_PRESETS.get(str(preset_name)) or []))
            if not raw:
                raw = list(copy.deepcopy(LINE_PRESET_PRESETS[list(LINE_PRESET_PRESETS.keys())[0]]))
                preset_name = list(LINE_PRESET_PRESETS.keys())[0]
            raw.sort(key=lambda s: float(getattr(s, "km", 0.0)))
            self.stations = raw
            self.geometry = TrackGeometryKMPolyline(self.stations, self._km_to_world_x, base_y=320.0)
            self.world_items = _qt_demo_world_items(self.stations, self.geometry)
            pts = list(self.geometry.polyline_points() or [])
            xs = [float(x) for x, _ in pts] or [0.0, 100.0]
            ys = [float(y) for _, y in pts] or [320.0]
            self.world_bounds = (min(xs) - 140.0, min(ys) - 160.0, max(xs) + 160.0, max(ys) + 180.0)
            self.line_preset_name = str(preset_name)

        def reset_runtime(self):
            self.sim_t = 0.0
            self.train_item_to_ref = {}
            self.mock_trains = []
            base = [
                ("C101", 1.0, 110.0, "RUN", "MAIN"),
                ("L103", 6.3, 0.0, "DWELL", "LOOP"),
                ("E203", 10.4, 92.0, "RUN", "MAIN"),
            ]
            for name, km, speed_kmh, state, slot in base:
                item_id = self._new_train_item_id()
                ref = {
                    "name": str(name),
                    "item_id": int(item_id),
                    "km": float(km),
                    "speed_kmh": float(speed_kmh),
                    "state": str(state),
                    "slot": str(slot),
                }
                self.train_item_to_ref[int(item_id)] = ref
                self.mock_trains.append(ref)

        def set_running(self, running: bool):
            self.running = bool(running)

        def set_speed_factor(self, speed_factor: float):
            try:
                self.speed_factor = float(speed_factor)
            except Exception:
                self.speed_factor = 1.0
            self.speed_factor = float(clamp(self.speed_factor, 0.1, 16.0))

        def tick(self, dt_real: float):
            if not self.running:
                return
            dt = max(0.0, min(0.25, float(dt_real or 0.0))) * float(self.speed_factor)
            if dt <= 0.0:
                return
            self.sim_t += dt
            line_end = float(max(getattr(s, "km", 0.0) for s in self.stations)) if self.stations else 0.0
            for ref in self.mock_trains:
                name = str(ref.get("name", ""))
                if name == "L103":
                    cycle = self.sim_t % 16.0
                    if cycle < 6.0:
                        ref["state"] = "DWELL"
                        ref["speed_kmh"] = 0.0
                        ref["slot"] = "LOOP"
                        ref["km"] = 6.3
                    else:
                        ref["state"] = "RUN"
                        ref["slot"] = "MAIN"
                        ref["speed_kmh"] = 78.0
                        ref["km"] = 6.3 + (cycle - 6.0) * 78.0 / 3600.0
                else:
                    v = float(ref.get("speed_kmh", 0.0) or 0.0)
                    ref["km"] = float(ref.get("km", 0.0) or 0.0) + v * dt / 3600.0
                    if ref["km"] > line_end:
                        ref["km"] = 0.5
                ref["km"] = float(clamp(float(ref["km"]), 0.0, line_end))

        def _make_train_state(self, ref: Dict[str, Any], follow_train_id: Optional[int] = None) -> TrainRenderState:
            km = float(ref.get("km", 0.0) or 0.0)
            geometry = self.geometry or TrackGeometryKMPolyline([], self._km_to_world_x)
            hxw, hyw = geometry.project_km(km)
            tail_km = max(0.0, km - self.train_draw_len_km)
            txw, tyw = geometry.project_km(tail_km)
            if str(ref.get("slot", "MAIN")) == "LOOP" and str(ref.get("state", "")) == "DWELL":
                hyw += 18.0
                tyw += 18.0
            return TrainRenderState(
                canvas_id=int(ref["item_id"]),
                head_world_xy=(hxw, hyw),
                tail_world_xy=(txw, tyw),
                visual_state=str(ref.get("state", "RUN") or "RUN"),
                track_slot=str(ref.get("slot", "MAIN") or "MAIN"),
                is_follow_target=bool(follow_train_id is not None and int(ref["item_id"]) == int(follow_train_id)),
            )

        def _make_hud(self, follow_train_id: Optional[int] = None) -> Optional[HudState]:
            if follow_train_id is None:
                return None
            ref = self.get_train_ref(follow_train_id)
            if not ref:
                return None
            text = (
                f"{ref['name']}\n"
                f"km={float(ref['km']):.2f}  v={float(ref['speed_kmh']):.1f} km/h\n"
                f"state={ref['state']}  slot={ref['slot']}"
            )
            return HudState(text=text, visible=True, anchor_train_canvas_id=int(follow_train_id))

        def _current_time_text(self) -> str:
            return (
                f"Qt prototype | preset={self.line_preset_name} | "
                f"t={self.sim_t:6.1f}s | trains={len(self.mock_trains)} | x{self.speed_factor:.1f}"
            )

        def build_scene(self, follow_mode: bool = False, follow_train_id: Optional[int] = None) -> SceneSnapshot:
            return SceneSnapshot(
                world_items=list(self.world_items),
                train_items=[self._make_train_state(ref, follow_train_id=follow_train_id if follow_mode else None) for ref in self.mock_trains],
                time_text=self._current_time_text(),
                hud=self._make_hud(follow_train_id if follow_mode else None),
                hud_visible=bool(follow_mode and follow_train_id is not None),
            )

        def build_metrics(self, selected_train_id: Optional[int] = None) -> QtRuntimeMetrics:
            ref = self.get_train_ref(selected_train_id)
            return QtRuntimeMetrics(
                line_preset_name=self.line_preset_name,
                sim_t=float(self.sim_t),
                running=bool(self.running),
                speed_factor=float(self.speed_factor),
                train_count=len(self.mock_trains),
                selected_train_name=str(ref.get("name", "")) if ref else "",
                selected_train_state=str(ref.get("state", "")) if ref else "",
                selected_train_speed_kmh=float(ref.get("speed_kmh", 0.0) or 0.0) if ref else 0.0,
                selected_train_km=float(ref.get("km", 0.0) or 0.0) if ref else 0.0,
            )

        def get_train_ref(self, canvas_id: Optional[int]) -> Optional[Dict[str, Any]]:
            if canvas_id is None:
                return None
            return self.train_item_to_ref.get(int(canvas_id))

        def iter_train_rows(self) -> List[Dict[str, Any]]:
            rows = []
            for ref in list(self.mock_trains or []):
                rows.append({
                    "item_id": int(ref["item_id"]),
                    "name": str(ref.get("name", "")),
                    "km": float(ref.get("km", 0.0) or 0.0),
                    "speed_kmh": float(ref.get("speed_kmh", 0.0) or 0.0),
                    "state": str(ref.get("state", "")),
                    "slot": str(ref.get("slot", "")),
                })
            rows.sort(key=lambda r: (r["km"], r["name"]), reverse=True)
            return rows

        def train_item_to_ref_map(self) -> Dict[int, Dict[str, Any]]:
            return dict(self.train_item_to_ref)

        def fit_world_bounds(self) -> Tuple[float, float, float, float]:
            return tuple(self.world_bounds)

        def project_train_head_world(self, canvas_id: Optional[int]) -> Optional[Tuple[float, float]]:
            ref = self.get_train_ref(canvas_id)
            if not ref or self.geometry is None:
                return None
            hxw, hyw = self.geometry.project_km(float(ref.get("km", 0.0) or 0.0))
            if str(ref.get("slot", "MAIN")) == "LOOP" and str(ref.get("state", "")) == "DWELL":
                hyw += 18.0
            return float(hxw), float(hyw)

        def runtime_label(self) -> str:
            return "Prototype"

        def runtime_subtitle(self) -> str:
            return f"内置示意场景 · {len(self.mock_trains)} 列车"

        def can_seek(self) -> bool:
            return True

        def time_bounds(self) -> Tuple[float, float]:
            if self.mock_trains:
                t0 = min(float(t.get("spawn_t", 0.0) or 0.0) for t in self.mock_trains)
                t1 = max(float(t.get("spawn_t", 0.0) or 0.0) + float(t.get("cycle_t", 0.0) or 0.0) for t in self.mock_trains)
                return float(t0), float(max(t0 + 1.0, t1))
            return 0.0, 600.0

        def seek_to(self, sim_t: float):
            t0, t1 = self.time_bounds()
            self.sim_t = float(clamp(float(sim_t or 0.0), float(t0), float(t1)))

        def format_sim_time(self, sim_t: float) -> str:
            return f"{float(sim_t or 0.0):6.1f} s"

        def selected_train_schedule_rows(self, canvas_id: Optional[int]) -> List[Dict[str, Any]]:
            ref = self.get_train_ref(canvas_id)
            if not ref:
                return []
            return [{
                "station": str(ref.get("next_station", "Route")),
                "arr": "—",
                "dep": "—",
                "status": str(ref.get("state", "RUN")),
            }]

    class QtTimetableRuntimeSession(QtRuntimeSessionBase):
        """Qt 侧时刻表回放运行时。"""

        def __init__(self):
            self.train_draw_len_km = 0.46
            self.speed_factor = 1.0
            self.running = False
            self._next_item_id = 6000
            self.train_item_to_ref: Dict[int, Dict[str, Any]] = {}
            self._plan_runtime: List[Dict[str, Any]] = []
            self._item_id_by_train_no: Dict[str, int] = {}
            self.timetable_path: str = ""
            self.start_clock_s: int = 8 * 3600
            self.sim_clock_s: float = float(self.start_clock_s)
            self.line_preset_name = ""
            self.stations: List[StationDef] = []
            self.geometry: Optional[TrackGeometry] = None
            self.world_items: List[WorldItemState] = []
            self.world_bounds: Tuple[float, float, float, float] = (0.0, 0.0, 1200.0, 720.0)
            default_name = qt_default_line_preset()
            self.set_line_preset(default_name)
            self.reset_runtime()

        def _new_train_item_id(self) -> int:
            self._next_item_id += 1
            return int(self._next_item_id)

        def _km_to_world_x(self, km: float) -> float:
            return 140.0 + float(km) * 70.0

        def _station_lookup(self) -> Dict[str, int]:
            mp: Dict[str, int] = {}
            for i, st in enumerate(self.stations or []):
                try:
                    mp[str(getattr(st, "station_id", "") or "").strip()] = int(i)
                except Exception:
                    pass
                try:
                    mp[str(getattr(st, "name", "") or "").strip()] = int(i)
                except Exception:
                    pass
            return mp

        def _fmt_clock(self, clock_s: Optional[float]) -> str:
            if clock_s is None:
                return "--:--:--"
            try:
                total = int(round(float(clock_s)))
            except Exception:
                return "--:--:--"
            sign = "-" if total < 0 else ""
            total = abs(total)
            hh = total // 3600
            mm = (total % 3600) // 60
            ss = total % 60
            return f"{sign}{hh:02d}:{mm:02d}:{ss:02d}"

        def available_line_presets(self) -> List[str]:
            return list(LINE_PRESET_PRESETS.keys())

        def current_line_preset(self) -> str:
            return str(self.line_preset_name or "")

        def set_line_preset(self, preset_name: str):
            raw = list(copy.deepcopy(LINE_PRESET_PRESETS.get(str(preset_name)) or []))
            if not raw:
                raw = list(copy.deepcopy(LINE_PRESET_PRESETS[list(LINE_PRESET_PRESETS.keys())[0]]))
                preset_name = list(LINE_PRESET_PRESETS.keys())[0]
            raw.sort(key=lambda s: float(getattr(s, "km", 0.0)))
            self.stations = raw
            self.geometry = TrackGeometryKMPolyline(self.stations, self._km_to_world_x, base_y=320.0)
            self.world_items = _qt_demo_world_items(self.stations, self.geometry)
            pts = list(self.geometry.polyline_points() or [])
            xs = [float(x) for x, _ in pts] or [0.0, 100.0]
            ys = [float(y) for _, y in pts] or [320.0]
            self.world_bounds = (min(xs) - 140.0, min(ys) - 160.0, max(xs) + 160.0, max(ys) + 180.0)
            self.line_preset_name = str(preset_name)
            if self._plan_runtime:
                self._rebind_runtime_plans()
                self.reset_runtime()

        def runtime_label(self) -> str:
            return "Timetable replay"

        def runtime_subtitle(self) -> str:
            loaded = len(self._plan_runtime)
            if self.timetable_path:
                return f"{os.path.basename(self.timetable_path)} · {loaded} trains"
            return "尚未加载时刻表"

        def supports_timetable_loading(self) -> bool:
            return True

        def loaded_timetable_path(self) -> str:
            return str(self.timetable_path or "")

        def _rebind_runtime_plans(self):
            lookup = self._station_lookup()
            rebound: List[Dict[str, Any]] = []
            for rt in list(self._plan_runtime or []):
                bound_stops: List[Dict[str, Any]] = []
                for stop in list(rt.get("raw_stops", []) or []):
                    key = str(stop.get("station", "") or "").strip()
                    idx = lookup.get(key)
                    if idx is None:
                        continue
                    st = self.stations[int(idx)]
                    bound_stops.append({
                        "station": key,
                        "station_idx": int(idx),
                        "station_name": str(getattr(st, "name", key)),
                        "station_km": float(getattr(st, "km", 0.0) or 0.0),
                        "arr_s": stop.get("arr_s"),
                        "dep_s": stop.get("dep_s"),
                    })
                if len(bound_stops) < 2:
                    continue
                rt = dict(rt)
                rt["stops"] = bound_stops
                rt["start_s"] = int(bound_stops[0].get("dep_s") if bound_stops[0].get("dep_s") is not None else bound_stops[0].get("arr_s") or 0)
                rt["end_s"] = int(bound_stops[-1].get("arr_s") if bound_stops[-1].get("arr_s") is not None else bound_stops[-1].get("dep_s") or rt["start_s"])
                rebound.append(rt)
            self._plan_runtime = rebound

        def load_timetable(self, path: str) -> Tuple[bool, str]:
            try:
                plans = load_timetable_xlsx(path)
            except Exception as exc:
                return False, f"读取时刻表失败：{exc}"
            if not plans:
                return False, "时刻表中未读取到可用列车计划。"

            auto_line_msg = ''
            current_line = self.current_line_preset()
            inferred_line = infer_line_preset_from_plans(plans, prefer_current=current_line)
            if inferred_line and inferred_line != current_line:
                current_keys = _line_preset_station_keys(current_line) if current_line else set()
                plan_keys = _collect_plan_station_keys(plans)
                if current_keys and not all(key in current_keys for key in plan_keys):
                    self.set_line_preset(inferred_line)
                    auto_line_msg = f"，已自动匹配线路：{inferred_line}"

            lookup = self._station_lookup()
            runtimes: List[Dict[str, Any]] = []
            skipped: List[str] = []
            for plan in plans:
                raw_stops: List[Dict[str, Any]] = []
                bound_stops: List[Dict[str, Any]] = []
                for sp in list(getattr(plan, "stops", []) or []):
                    station_key = str(getattr(sp, "station", "") or "").strip()
                    raw_stops.append({
                        "station": station_key,
                        "arr_s": getattr(sp, "arr_sched_s", None),
                        "dep_s": getattr(sp, "dep_sched_s", None),
                    })
                    idx = lookup.get(station_key)
                    if idx is None:
                        continue
                    st = self.stations[int(idx)]
                    bound_stops.append({
                        "station": station_key,
                        "station_idx": int(idx),
                        "station_name": str(getattr(st, "name", station_key)),
                        "station_km": float(getattr(st, "km", 0.0) or 0.0),
                        "arr_s": getattr(sp, "arr_sched_s", None),
                        "dep_s": getattr(sp, "dep_sched_s", None),
                    })
                if len(bound_stops) < 2:
                    skipped.append(str(getattr(plan, "train_no", "")))
                    continue
                train_no = str(getattr(plan, "train_no", "") or "")
                item_id = self._item_id_by_train_no.get(train_no)
                if item_id is None:
                    item_id = self._new_train_item_id()
                    self._item_id_by_train_no[train_no] = int(item_id)
                start_s = bound_stops[0].get("dep_s")
                if start_s is None:
                    start_s = bound_stops[0].get("arr_s")
                end_s = bound_stops[-1].get("arr_s")
                if end_s is None:
                    end_s = bound_stops[-1].get("dep_s")
                if start_s is None or end_s is None:
                    skipped.append(train_no)
                    continue
                runtimes.append({
                    "item_id": int(item_id),
                    "train_no": train_no,
                    "raw_stops": raw_stops,
                    "stops": bound_stops,
                    "start_s": int(start_s),
                    "end_s": int(max(end_s, start_s)),
                })
            self._plan_runtime = sorted(runtimes, key=lambda x: (int(x.get("start_s", 0)), str(x.get("train_no", ""))))
            self.timetable_path = str(path or "")
            self.reset_runtime()
            loaded = len(self._plan_runtime)
            msg = f"已加载 {loaded} 列车{auto_line_msg}"
            if skipped:
                msg += f"，跳过 {len(skipped)} 列（站点无法映射到当前线路）"
            return (loaded > 0), msg if loaded > 0 else "当前线路下无可映射列车。"

        def reset_runtime(self):
            if self._plan_runtime:
                self.start_clock_s = int(min(int(rt.get("start_s", 0) or 0) for rt in self._plan_runtime))
            else:
                self.start_clock_s = 8 * 3600
            self.sim_clock_s = float(self.start_clock_s)
            self.train_item_to_ref = self._active_refs_at(self.sim_clock_s)

        def set_running(self, running: bool):
            self.running = bool(running)

        def set_speed_factor(self, speed_factor: float):
            try:
                self.speed_factor = float(speed_factor)
            except Exception:
                self.speed_factor = 1.0
            self.speed_factor = float(clamp(self.speed_factor, 0.1, 16.0))

        def tick(self, dt_real: float):
            if not self.running:
                return
            dt = max(0.0, min(0.25, float(dt_real or 0.0))) * float(self.speed_factor)
            if dt <= 0.0:
                return
            self.sim_clock_s += dt
            self.train_item_to_ref = self._active_refs_at(self.sim_clock_s)

        def _active_refs_at(self, clock_s: float) -> Dict[int, Dict[str, Any]]:
            refs: Dict[int, Dict[str, Any]] = {}
            for rt in list(self._plan_runtime or []):
                ref = self._eval_runtime_train(rt, clock_s)
                if ref is not None:
                    refs[int(ref["item_id"])] = ref
            return refs

        def _eval_runtime_train(self, rt: Dict[str, Any], clock_s: float) -> Optional[Dict[str, Any]]:
            item_id = int(rt.get("item_id", 0) or 0)
            name = str(rt.get("train_no", "") or "")
            stops = list(rt.get("stops", []) or [])
            if len(stops) < 2:
                return None
            start_s = float(rt.get("start_s", 0) or 0)
            end_s = float(rt.get("end_s", 0) or 0)
            if clock_s < start_s or clock_s > (end_s + 25.0):
                return None

            for i, sp in enumerate(stops):
                arr_s = sp.get("arr_s")
                dep_s = sp.get("dep_s")
                km = float(sp.get("station_km", 0.0) or 0.0)
                if arr_s is not None and dep_s is not None and float(arr_s) <= clock_s < float(dep_s):
                    next_name = str(stops[i + 1].get("station_name", "终点")) if (i + 1) < len(stops) else str(sp.get("station_name", "终点"))
                    return {
                        "item_id": item_id,
                        "name": name,
                        "km": km,
                        "speed_kmh": 0.0,
                        "state": "DWELL",
                        "slot": "MAIN",
                        "next_station": next_name,
                        "target_clock_s": float(dep_s),
                    }

            for i in range(len(stops) - 1):
                cur = stops[i]
                nxt = stops[i + 1]
                dep_t = cur.get("dep_s") if cur.get("dep_s") is not None else cur.get("arr_s")
                arr_t = nxt.get("arr_s") if nxt.get("arr_s") is not None else nxt.get("dep_s")
                if dep_t is None or arr_t is None:
                    continue
                dep_t = float(dep_t)
                arr_t = float(arr_t)
                if arr_t <= dep_t:
                    continue
                if dep_t <= clock_s < arr_t:
                    ratio = float(clamp((clock_s - dep_t) / max(1e-9, arr_t - dep_t), 0.0, 1.0))
                    km0 = float(cur.get("station_km", 0.0) or 0.0)
                    km1 = float(nxt.get("station_km", km0) or km0)
                    km = km0 + (km1 - km0) * ratio
                    speed = abs(km1 - km0) / max(1e-9, arr_t - dep_t) * 3600.0
                    return {
                        "item_id": item_id,
                        "name": name,
                        "km": float(km),
                        "speed_kmh": float(speed),
                        "state": "RUN",
                        "slot": "MAIN",
                        "next_station": str(nxt.get("station_name", "")),
                        "target_clock_s": float(arr_t),
                    }

            last = stops[-1]
            last_arr = last.get("arr_s") if last.get("arr_s") is not None else last.get("dep_s")
            if last_arr is not None and float(last_arr) <= clock_s <= float(last_arr) + 25.0:
                return {
                    "item_id": item_id,
                    "name": name,
                    "km": float(last.get("station_km", 0.0) or 0.0),
                    "speed_kmh": 0.0,
                    "state": "ARRIVED",
                    "slot": "MAIN",
                    "next_station": "终点",
                    "target_clock_s": float(last_arr),
                }
            return None

        def _make_train_state(self, ref: Dict[str, Any], follow_train_id: Optional[int] = None) -> TrainRenderState:
            km = float(ref.get("km", 0.0) or 0.0)
            geometry = self.geometry or TrackGeometryKMPolyline([], self._km_to_world_x)
            hxw, hyw = geometry.project_km(km)
            tail_km = max(0.0, km - self.train_draw_len_km)
            txw, tyw = geometry.project_km(tail_km)
            return TrainRenderState(
                canvas_id=int(ref["item_id"]),
                head_world_xy=(hxw, hyw),
                tail_world_xy=(txw, tyw),
                visual_state=str(ref.get("state", "RUN") or "RUN"),
                track_slot=str(ref.get("slot", "MAIN") or "MAIN"),
                is_follow_target=bool(follow_train_id is not None and int(ref["item_id"]) == int(follow_train_id)),
            )

        def _make_hud(self, follow_train_id: Optional[int] = None) -> Optional[HudState]:
            if follow_train_id is None:
                return None
            ref = self.get_train_ref(follow_train_id)
            if not ref:
                return None
            target_clock = ref.get("target_clock_s")
            text = (
                f"{ref.get('name', '')}\\n"
                f"km={float(ref.get('km', 0.0) or 0.0):.2f}  v={float(ref.get('speed_kmh', 0.0) or 0.0):.1f} km/h\\n"
                f"state={ref.get('state', '')}  next={ref.get('next_station', '--')}\\n"
                f"target={self._fmt_clock(target_clock)}"
            )
            return HudState(text=text, visible=True, anchor_train_canvas_id=int(follow_train_id))

        def _current_time_text(self) -> str:
            return (
                f"Qt replay | preset={self.line_preset_name} | "
                f"clock={self._fmt_clock(self.sim_clock_s)} | trains={len(self.train_item_to_ref)} | x{self.speed_factor:.1f}"
            )

        def build_scene(self, follow_mode: bool = False, follow_train_id: Optional[int] = None) -> SceneSnapshot:
            self.train_item_to_ref = self._active_refs_at(self.sim_clock_s)
            return SceneSnapshot(
                world_items=list(self.world_items),
                train_items=[self._make_train_state(ref, follow_train_id=follow_train_id if follow_mode else None) for ref in self.train_item_to_ref.values()],
                time_text=self._current_time_text(),
                hud=self._make_hud(follow_train_id if follow_mode else None),
                hud_visible=bool(follow_mode and follow_train_id is not None),
            )

        def build_metrics(self, selected_train_id: Optional[int] = None) -> QtRuntimeMetrics:
            self.train_item_to_ref = self._active_refs_at(self.sim_clock_s)
            ref = self.train_item_to_ref.get(int(selected_train_id)) if selected_train_id is not None else None
            return QtRuntimeMetrics(
                line_preset_name=self.line_preset_name,
                sim_t=float(self.sim_clock_s),
                running=bool(self.running),
                speed_factor=float(self.speed_factor),
                train_count=len(self.train_item_to_ref),
                selected_train_name=str(ref.get("name", "")) if ref else "",
                selected_train_state=str(ref.get("state", "")) if ref else "",
                selected_train_speed_kmh=float(ref.get("speed_kmh", 0.0) or 0.0) if ref else 0.0,
                selected_train_km=float(ref.get("km", 0.0) or 0.0) if ref else 0.0,
            )

        def get_train_ref(self, canvas_id: Optional[int]) -> Optional[Dict[str, Any]]:
            if canvas_id is None:
                return None
            self.train_item_to_ref = self._active_refs_at(self.sim_clock_s)
            return self.train_item_to_ref.get(int(canvas_id))

        def iter_train_rows(self) -> List[Dict[str, Any]]:
            self.train_item_to_ref = self._active_refs_at(self.sim_clock_s)
            rows: List[Dict[str, Any]] = []
            for ref in self.train_item_to_ref.values():
                rows.append({
                    "item_id": int(ref["item_id"]),
                    "name": str(ref.get("name", "")),
                    "km": float(ref.get("km", 0.0) or 0.0),
                    "speed_kmh": float(ref.get("speed_kmh", 0.0) or 0.0),
                    "state": str(ref.get("state", "")),
                    "slot": str(ref.get("slot", "")),
                })
            rows.sort(key=lambda r: (r["km"], r["name"]), reverse=True)
            return rows

        def train_item_to_ref_map(self) -> Dict[int, Dict[str, Any]]:
            self.train_item_to_ref = self._active_refs_at(self.sim_clock_s)
            return dict(self.train_item_to_ref)

        def fit_world_bounds(self) -> Tuple[float, float, float, float]:
            return tuple(self.world_bounds)

        def project_train_head_world(self, canvas_id: Optional[int]) -> Optional[Tuple[float, float]]:
            ref = self.get_train_ref(canvas_id)
            if not ref or self.geometry is None:
                return None
            hxw, hyw = self.geometry.project_km(float(ref.get("km", 0.0) or 0.0))
            return float(hxw), float(hyw)

        def can_seek(self) -> bool:
            return True

        def time_bounds(self) -> Tuple[float, float]:
            if self._plan_runtime:
                t0 = min(float(rt.get("start_s", self.start_clock_s) or self.start_clock_s) for rt in self._plan_runtime)
                t1 = max(float(rt.get("end_s", self.start_clock_s) or self.start_clock_s) for rt in self._plan_runtime)
                return float(t0), float(max(t0 + 60.0, t1))
            return float(self.start_clock_s), float(self.start_clock_s + 3600)

        def seek_to(self, sim_t: float):
            t0, t1 = self.time_bounds()
            self.sim_clock_s = float(clamp(float(sim_t or 0.0), float(t0), float(t1)))
            self.train_item_to_ref = self._active_refs_at(self.sim_clock_s)

        def format_sim_time(self, sim_t: float) -> str:
            return self._fmt_clock(float(sim_t or 0.0))

        def selected_train_schedule_rows(self, canvas_id: Optional[int]) -> List[Dict[str, Any]]:
            ref = self.get_train_ref(canvas_id)
            if not ref:
                return []
            train_no = str(ref.get("name", "") or "")
            target = None
            for rt in list(self._plan_runtime or []):
                if str(rt.get("train_no", "") or "") == train_no:
                    target = rt
                    break
            if target is None:
                return []
            rows: List[Dict[str, Any]] = []
            clock_s = float(self.sim_clock_s)
            for stop in list(target.get("stops", []) or []):
                arr_s = stop.get("arr_s")
                dep_s = stop.get("dep_s")
                station_name = str(stop.get("station_name", stop.get("station", "")) or "")
                if dep_s is not None and clock_s >= float(dep_s):
                    status = "Passed"
                elif arr_s is not None and dep_s is not None and float(arr_s) <= clock_s < float(dep_s):
                    status = "Dwelling"
                elif arr_s is not None and clock_s < float(arr_s):
                    status = "Planned"
                elif arr_s is not None and dep_s is None and clock_s >= float(arr_s):
                    status = "Arrived"
                else:
                    status = "Running"
                rows.append({
                    "station": station_name,
                    "arr": self._fmt_clock(arr_s) if arr_s is not None else "—",
                    "dep": self._fmt_clock(dep_s) if dep_s is not None else "—",
                    "status": status,
                })
            return rows

    class QtEngineRuntimeSession(QtRuntimeSessionBase):
        """Qt 侧真实引擎原生运行时。"""

        def __init__(self):
            self.speed_factor = 1.0
            self.line_preset_name = ""
            self._loaded_timetable_path = ""
            self._last_timetable_check_report = None
            self._last_timetable_check_detail = ""
            self._last_timetable_check_lang = "en"
            self._last_timetable_check_decision = "continue"
            self._last_timetable_check_fix_notes = []
            self._last_timetable_check_path = ""
            self.ui = HeadlessPanoramaBackend()
            try:
                self.ui.set_language(qt_active_language_code())
            except Exception:
                pass
            try:
                self.ui._set_running(False)
            except Exception:
                pass
            self.line_preset_name = self._detect_line_preset()
            self.set_speed_factor(1.0)

        def close(self):
            try:
                if getattr(self, 'ui', None) is not None:
                    try:
                        eng = getattr(self.ui, 'engine', None)
                        if eng is not None:
                            eng.set_running(False)
                    except Exception:
                        pass
            finally:
                self.ui = None

        def _default_line_preset(self) -> str:
            return qt_default_line_preset()

        def _detect_line_preset(self) -> str:
            ui = getattr(self, 'ui', None)
            if ui is None:
                return self._default_line_preset()
            try:
                raw = ui.line_preset_var.get() if hasattr(ui, 'line_preset_var') else self.line_preset_name
                return str(ui._normalize_loaded_preset_cn('line', raw, default_cn=self._default_line_preset()))
            except Exception:
                return str(self.line_preset_name or self._default_line_preset())

        def _current_sim_clock(self) -> int:
            ui = self.ui
            try:
                if getattr(ui, '_last_sim_clock_s', None) is not None:
                    return int(ui._last_sim_clock_s)
            except Exception:
                pass
            try:
                if getattr(ui, 'sim_start_clock_s', None) is not None:
                    return int((ui.sim_start_clock_s or 0) + float(getattr(ui, 'sim_elapsed_s', 0.0) or 0.0))
            except Exception:
                pass
            return 0

        def _train_by_canvas(self, canvas_id: Optional[int]):
            if canvas_id is None:
                return None
            try:
                return getattr(self.ui, '_train_item_to_ref', {}).get(int(canvas_id))
            except Exception:
                return None

        def _station_name_by_idx(self, idx: Optional[int]) -> str:
            try:
                return str(self.ui.stations[int(idx)].name)
            except Exception:
                return "—"

        def _train_target_stop(self, train: Any):
            if train is None:
                return None, -1
            stops = list(getattr(train, 'stop_points', []) or [])
            if not stops:
                return None, -1
            idx = int(getattr(train, 'route_i', -1) or -1)
            if str(getattr(train, 'state', '') or '') == 'DWELL':
                try:
                    idx = int(getattr(train, 'dwell_stop_i', idx) or idx)
                except Exception:
                    pass
            if idx < 0:
                idx = 0
            if idx >= len(stops):
                idx = len(stops) - 1
            try:
                if (
                    str(getattr(train, 'passby_role', '') or '') == 'pass'
                    and bool(getattr(train, 'passby_skip_stop', False))
                    and 0 <= idx < len(getattr(train, 'route_station_indices', []) or [])
                ):
                    cur_idx = int(getattr(train, 'route_station_indices', [])[idx])
                    if cur_idx == int(getattr(train, 'passby_station_idx', -1)) and (idx + 1) < len(stops):
                        idx += 1
                pass
            except Exception:
                pass
            return stops[idx], int(idx)

        def _train_target_clock(self, train: Any) -> Optional[int]:
            if train is None:
                return None
            try:
                if str(getattr(train, 'state', '') or '') == 'DWELL':
                    dwell_end = getattr(train, 'dwell_end_clock_s', None)
                    if dwell_end is not None:
                        return int(dwell_end)
            except Exception:
                pass
            stop, _idx = self._train_target_stop(train)
            if stop is None:
                return None
            for attr in ('arr_sched_s', 'dep_sched_s'):
                try:
                    val = getattr(stop, attr, None)
                    if val is not None:
                        return int(val)
                except Exception:
                    pass
            return None

        def _train_next_station_name(self, train: Any) -> str:
            stop, _idx = self._train_target_stop(train)
            if stop is None:
                return '—'
            try:
                station_idx = getattr(stop, 'station_idx', None)
                if station_idx is not None:
                    return self._station_name_by_idx(station_idx)
            except Exception:
                pass
            try:
                return str(getattr(stop, 'station_key', '') or '—')
            except Exception:
                return '—'

        def _train_ref_from_obj(self, train: Any) -> Dict[str, Any]:
            clock = self._current_sim_clock()
            target_clock = self._train_target_clock(train)
            return {
                'item_id': int(getattr(train, 'canvas_id', 0) or 0),
                'name': str(getattr(train, 'train_no', '') or ''),
                'state': str(getattr(train, 'state', '') or ''),
                'slot': str(getattr(train, 'track_slot', 'MAIN') or 'MAIN'),
                'km': float(getattr(train, 'head_km', 0.0) or 0.0),
                'speed_kmh': float(getattr(train, 'speed_kmh', 0.0) or 0.0),
                'next_station': self._train_next_station_name(train),
                'target_clock_s': target_clock,
                'clock_s': int(clock),
                'lateness_s': (int(clock) - int(target_clock)) if target_clock is not None else None,
            }

        def available_line_presets(self) -> List[str]:
            return list(LINE_PRESET_PRESETS.keys())

        def current_line_preset(self) -> str:
            return str(self.line_preset_name or self._detect_line_preset())

        def set_line_preset(self, preset_name: str):
            ui = self.ui
            preset = str(preset_name or self._default_line_preset())
            if preset not in LINE_PRESET_PRESETS:
                preset = self._default_line_preset()
            try:
                ui._apply_line_preset(preset, reset_sim=True, rebuild_world=True)
            except Exception:
                pass
            self.line_preset_name = str(preset)
            if getattr(ui, 'timetable_loaded', False):
                try:
                    ui.plans = []
                    ui.timetable_loaded = False
                    ui.timetable_path = None
                    if getattr(ui, 'engine', None) is not None:
                        ui.engine.reset_for_line_change()
                    ui._update_plot_train_choices(keep_current=False)
                    ui._update_disturbance_train_choices(keep_current=False)
                except Exception:
                    pass
                self._loaded_timetable_path = ''

        def runtime_label(self) -> str:
            return 'Engine native'

        def runtime_subtitle(self) -> str:
            ui = self.ui
            state = 'running' if bool(getattr(ui, 'running', False)) else ('ready' if bool(getattr(ui, 'timetable_loaded', False)) else 'idle')
            if getattr(ui, 'timetable_loaded', False) and getattr(ui, 'timetable_path', None):
                return f"SimulationEngine · {os.path.basename(str(ui.timetable_path))} · {state}"
            return 'SimulationEngine headless backend · load timetable to run'

        def supports_timetable_loading(self) -> bool:
            return True

        def loaded_timetable_path(self) -> str:
            ui = self.ui
            return str(self._loaded_timetable_path or getattr(ui, 'timetable_path', '') or '')

        def load_timetable(self, path: str, *, parent: Optional[Any] = None, lang: Optional[str] = None) -> Tuple[bool, str]:
            ui = self.ui
            parent_win = parent
            if parent_win is None:
                parent_win = QApplication.instance().activeWindow() if QApplication.instance() is not None else None
            lang = 'zh' if str(lang or qt_language_code_from_context(parent_win)) == 'zh' else 'en'
            tx = qt_timetable_dialog_texts(lang)
            self._last_timetable_check_report = None
            self._last_timetable_check_detail = ""
            self._last_timetable_check_lang = str(lang)
            self._last_timetable_check_decision = "continue"
            self._last_timetable_check_fix_notes = []
            self._last_timetable_check_path = str(path or "")
            try:
                plans = load_timetable_xlsx(path)
            except Exception as exc:
                return False, tx['read_failed'].format(exc=exc)
            if not plans:
                return False, tx['no_usable_plans']

            auto_line_msg = ''
            try:
                current_line = self.current_line_preset()
            except Exception:
                current_line = ''
            inferred_line = infer_line_preset_from_plans(plans, prefer_current=current_line)
            if inferred_line and inferred_line != current_line:
                current_keys = _line_preset_station_keys(current_line) if current_line else set()
                plan_keys = _collect_plan_station_keys(plans)
                if current_keys and not all(key in current_keys for key in plan_keys):
                    try:
                        self.set_line_preset(inferred_line)
                        auto_line_msg = tx['auto_line_matched'].format(line=inferred_line)
                    except Exception:
                        auto_line_msg = ''

            timetable_check_exc = None
            try:
                report = ui._timetable_health_check(plans)
            except Exception as exc:
                report = None
                timetable_check_exc = exc

            detail = qt_localize_timetable_detail_text(report, lang)
            if report is None and timetable_check_exc is not None:
                detail = (f"时刻表体检内部错误：{timetable_check_exc}" if lang == 'zh' else f"Internal timetable-check error: {timetable_check_exc}")
            self._last_timetable_check_report = report
            self._last_timetable_check_detail = str(detail or "")
            fatal = timetable_report_has_fatal_issues(report)
            needs_prompt = False
            if report is not None:
                needs_prompt = bool(int(getattr(report, 'n_fail', 0) or 0) > 0 or int(getattr(report, 'n_warn', 0) or 0) > 0)

            decision = 'continue'
            if needs_prompt:
                unknowns = unknown_station_keys_from_report(report)
                if fatal and unknowns:
                    matched_line = infer_line_preset_from_plans(plans, prefer_current=self.current_line_preset())
                    if matched_line and matched_line != self.current_line_preset():
                        return False, tx['line_station_mismatch'].format(
                            n_fail=int(report.n_fail),
                            n_warn=int(report.n_warn),
                            unknowns=', '.join(unknowns[:4]),
                            matched_line=matched_line,
                        )
                decision = qt_prompt_timetable_load_decision(report, parent=parent_win, detail_text=detail, lang=lang)
                self._last_timetable_check_decision = str(decision or 'continue')
                if decision == 'cancel':
                    return False, TIMETABLE_CANCELLED_SENTINEL
                if fatal:
                    summary = summarize_timetable_report(report, max_items=4)
                    example = ''
                    if summary:
                        example = (' 例如：' + summary) if lang == 'zh' else (' Example: ' + summary)
                    return False, tx['fatal_need_fix'].format(
                        n_fail=int(report.n_fail),
                        n_warn=int(report.n_warn),
                        example=example,
                    )

            fix_notes: List[str] = []
            if decision == 'autofix':
                try:
                    cfg = getattr(ui, 'cfg', None)
                    plans, fix_notes = autofix_timetable_plans(
                        plans,
                        station_key_to_idx=dict(getattr(ui, 'station_key_to_idx', {}) or {}),
                        stations=list(getattr(ui, 'stations', []) or []),
                        min_headway_s=int(getattr(cfg, 'min_dispatch_headway_s', 180) or 180),
                        min_dwell_s=int(getattr(cfg, 'tt_check_min_dwell_s', 20) or 20),
                        run_margin_s=int(getattr(cfg, 'tt_check_run_margin_s', 10) or 10),
                        vmax_kmh=float(getattr(cfg, 'line_speed_limit_kmh', 120.0) or 120.0),
                        a_accel_ms2=float(getattr(cfg, 'a_accel_ms2', 0.8) or 0.8),
                        a_brake_ms2=float(getattr(cfg, 'a_service_ms2', 0.6) or 0.6),
                        brake_delay_s=float(getattr(cfg, 't_brake_delay_emergency_s', 0.0) or 0.0),
                    )
                    report = ui._timetable_health_check(plans)
                    detail = qt_localize_timetable_detail_text(report, lang)
                    self._last_timetable_check_report = report
                    self._last_timetable_check_detail = str(detail or "")
                    self._last_timetable_check_fix_notes = list(fix_notes or [])
                except Exception as exc:
                    return False, tx['autofix_failed'].format(exc=exc)
                if timetable_report_has_fatal_issues(report):
                    summary = summarize_timetable_report(report, max_items=4)
                    example = ''
                    if summary:
                        example = ('例如：' + summary) if lang == 'zh' else (' Example: ' + summary)
                    return False, tx['fatal_after_autofix'].format(
                        n_fail=int(report.n_fail),
                        n_warn=int(report.n_warn),
                        example=example,
                    )

            try:
                start_clock = min(int(getattr(p, 'dep_sched_s', 0) or 0) for p in plans)
            except Exception:
                start_clock = 0
            eng = getattr(ui, 'engine', None)
            if eng is None:
                return False, tx['backend_unavailable']
            ok = bool(eng.load_timetable(str(path or ''), plans, int(start_clock)))
            self._last_timetable_check_report = report
            self._last_timetable_check_detail = str(detail or "")
            self._last_timetable_check_decision = str(decision or 'continue')
            if decision != 'autofix':
                self._last_timetable_check_fix_notes = []
            if ok:
                self._loaded_timetable_path = str(path or '')
                base = os.path.basename(str(path))
                if decision == 'autofix':
                    if int(getattr(report, 'n_warn', 0) or 0) > 0:
                        return True, tx['loaded_fixed_warn'].format(base=base, n=len(plans), n_fix=len(fix_notes), n_warn=int(getattr(report, 'n_warn', 0) or 0)) + auto_line_msg
                    return True, tx['loaded_fixed'].format(base=base, n=len(plans), n_fix=len(fix_notes)) + auto_line_msg
                if report is not None and int(getattr(report, 'n_warn', 0) or 0) > 0:
                    return True, tx['loaded_warn'].format(base=base, n=len(plans), n_warn=int(getattr(report, 'n_warn', 0) or 0)) + auto_line_msg
                return True, tx['loaded_ok'].format(base=base, n=len(plans), extra=auto_line_msg)
            return False, tx['load_failed']

        def reset_runtime(self):
            ui = self.ui
            eng = getattr(ui, 'engine', None)
            if eng is None:
                return
            if getattr(ui, 'timetable_loaded', False):
                eng.reset_runtime()
            else:
                eng.reset_for_line_change()
            try:
                ui._clear_dispatcher_request()
            except Exception:
                ui._dispatcher_request = None
                ui._pending_dispatcher_prompt = None
            try:
                ui._set_running(False)
            except Exception:
                pass

        def set_running(self, running: bool):
            ui = self.ui
            eng = getattr(ui, 'engine', None)
            if eng is None:
                return
            if bool(running):
                try:
                    req = self.current_decision_request()
                except Exception:
                    req = None
                if isinstance(req, dict) and bool(str(req.get('message') or '').strip()):
                    return
                if not bool(getattr(ui, 'timetable_loaded', False)):
                    return
                if not bool(getattr(ui, 'has_started', False)):
                    eng.start_run()
                else:
                    eng.set_running(True)
            else:
                eng.set_running(False)

        def set_speed_factor(self, speed_factor: float):
            try:
                self.speed_factor = float(speed_factor)
            except Exception:
                self.speed_factor = 1.0
            self.speed_factor = float(clamp(self.speed_factor, 0.1, 16.0))
            ui = self.ui
            try:
                ui.time_scale = float(self.speed_factor)
            except Exception:
                pass
            try:
                if hasattr(ui, 'time_scale_var'):
                    ui.time_scale_var.set(float(self.speed_factor))
            except Exception:
                pass

        def current_dispatcher_request(self) -> Optional[Dict[str, Any]]:
            ui = self.ui
            req = getattr(ui, '_dispatcher_request', None)
            if hasattr(ui, '_normalize_decision_request'):
                try:
                    req = ui._normalize_decision_request(req)
                    if isinstance(req, dict):
                        ui._dispatcher_request = req
                        ui._pending_dispatcher_prompt = req
                except Exception:
                    pass
            return req if isinstance(req, dict) else None

        def current_decision_request(self) -> Optional[Dict[str, Any]]:
            return self.current_dispatcher_request()

        def apply_decision_request(self, slot_index: int) -> Tuple[bool, Any]:
            ui = self.ui
            req = self.current_decision_request()
            if not isinstance(req, dict):
                return False, ''

            buttons = list(req.get('buttons') or [])
            try:
                idx = int(slot_index)
            except Exception:
                idx = -1
            if idx < 0 or idx >= len(buttons):
                return False, 'invalid_slot'

            btn = buttons[idx] if idx < len(buttons) else {}
            choice_s = str(btn.get('choice') or '').strip().lower()
            resume_b = bool(btn.get('resume', True))
            train_no = str(req.get('train_no') or '')
            applied = False
            err = ''

            try:
                apply_fn = req.get('apply')
                if callable(apply_fn):
                    apply_result = apply_fn(choice_s, resume_b)
                    applied = False if apply_result is False else True
                    if apply_result is False and not err:
                        err = 'apply_failed'
                else:
                    train = req.get('train_ref')
                    route_i_at_prompt = req.get('route_i_at_prompt', None)
                    if train is not None:
                        route_i = int(route_i_at_prompt if route_i_at_prompt is not None else getattr(train, 'route_i', -1))
                        if choice_s not in ('recover', 'normal'):
                            choice_s = 'normal'
                        train.dispatch_choice = choice_s
                        train.dispatch_choice_stop_i = int(route_i)
                        train.dispatch_prompted_stop_i = int(route_i)
                        try:
                            train.dispatch_last_prompt_clock_s = int(req.get('sim_clock_s') or getattr(train, 'dispatch_last_prompt_clock_s', 0) or 0)
                        except Exception:
                            pass
                        applied = True
            except Exception as exc:
                err = str(exc)
                applied = False

            try:
                req['choice'] = choice_s
                req['resume'] = resume_b
            except Exception:
                pass

            try:
                ui._clear_dispatcher_request()
            except Exception:
                ui._dispatcher_request = None
                ui._pending_dispatcher_prompt = None

            try:
                self.set_running(resume_b)
            except Exception as exc:
                if not err:
                    err = str(exc)

            result = {
                'kind': str(req.get('kind') or 'dispatcher'),
                'choice': choice_s,
                'resume': resume_b,
                'button_label': str(btn.get('label') or ''),
                'train_no': train_no,
                'front_no': str(req.get('front_no') or ''),
                'rear_no': str(req.get('rear_no') or ''),
            }
            return applied, (err or result)

        def apply_dispatcher_request(self, choice: str, resume: bool) -> Tuple[bool, str]:
            req = self.current_dispatcher_request()
            buttons = list((req or {}).get('buttons') or [])
            idx = None
            choice_s = str(choice or '').strip().lower()
            resume_b = bool(resume)
            for i, btn in enumerate(buttons):
                if str(btn.get('choice') or '').strip().lower() == choice_s and bool(btn.get('resume', True)) == resume_b:
                    idx = i
                    break
            if idx is None:
                if choice_s == 'recover':
                    idx = 0
                elif choice_s == 'normal' and resume_b:
                    idx = 1
                else:
                    idx = 2
            ok, result = self.apply_decision_request(int(idx))
            if ok and isinstance(result, dict):
                return True, str(result.get('train_no') or result.get('front_no') or '')
            return ok, str(result or '')

        def tick(self, dt_real: float):
            ui = self.ui
            eng = getattr(ui, 'engine', None)
            if eng is None:
                return
            try:
                eng.step_frame(float(dt_real or 0.0))
            except Exception:
                pass

        def build_scene(self, follow_mode: bool = False, follow_train_id: Optional[int] = None) -> SceneSnapshot:
            ui = self.ui
            prev_follow = bool(getattr(ui, 'is_follow_view', False))
            prev_train = getattr(ui, 'follow_train', None)
            follow_train = self._train_by_canvas(follow_train_id)
            try:
                ui.is_follow_view = bool(follow_mode and follow_train is not None)
                ui.follow_train = follow_train
                world_scene = ui._make_world_scene_snapshot()
                frame_scene = ui._make_frame_scene_snapshot()
                return SceneSnapshot(
                    world_items=copy.deepcopy(list(world_scene.world_items or [])),
                    train_items=copy.deepcopy(list(frame_scene.train_items or [])),
                    time_text=str(frame_scene.time_text or world_scene.time_text or ''),
                    hud=copy.deepcopy(frame_scene.hud),
                    hud_visible=bool(frame_scene.hud_visible),
                )
            finally:
                ui.is_follow_view = bool(prev_follow)
                ui.follow_train = prev_train

        def build_metrics(self, selected_train_id: Optional[int] = None) -> QtRuntimeMetrics:
            ui = self.ui
            train = self._train_by_canvas(selected_train_id)
            return QtRuntimeMetrics(
                line_preset_name=self.current_line_preset(),
                sim_t=float(self._current_sim_clock()),
                running=bool(getattr(ui, 'running', False)),
                speed_factor=float(getattr(ui, 'time_scale', self.speed_factor) or self.speed_factor),
                train_count=int(len(getattr(ui, 'trains', []) or [])),
                selected_train_name=str(getattr(train, 'train_no', '') or '') if train is not None else '',
                selected_train_state=str(getattr(train, 'state', '') or '') if train is not None else '',
                selected_train_speed_kmh=float(getattr(train, 'speed_kmh', 0.0) or 0.0) if train is not None else 0.0,
                selected_train_km=float(getattr(train, 'head_km', 0.0) or 0.0) if train is not None else 0.0,
            )

        def get_train_ref(self, canvas_id: Optional[int]) -> Optional[Dict[str, Any]]:
            train = self._train_by_canvas(canvas_id)
            return self._train_ref_from_obj(train) if train is not None else None

        def iter_train_rows(self) -> List[Dict[str, Any]]:
            rows: List[Dict[str, Any]] = []
            trains = sorted(list(getattr(self.ui, 'trains', []) or []), key=lambda t: (-float(getattr(t, 'head_km', 0.0) or 0.0), str(getattr(t, 'train_no', '') or '')))
            for train in trains:
                ref = self._train_ref_from_obj(train)
                rows.append({
                    'item_id': int(getattr(train, 'canvas_id', 0) or 0),
                    'name': str(ref.get('name', '') or ''),
                    'km': float(ref.get('km', 0.0) or 0.0),
                    'speed_kmh': float(ref.get('speed_kmh', 0.0) or 0.0),
                    'state': str(ref.get('state', '') or ''),
                    'slot': str(ref.get('slot', 'MAIN') or 'MAIN'),
                    'next_station': str(ref.get('next_station', '—') or '—'),
                })
            return rows

        def train_item_to_ref_map(self) -> Dict[int, Dict[str, Any]]:
            mp: Dict[int, Dict[str, Any]] = {}
            for train in list(getattr(self.ui, 'trains', []) or []):
                try:
                    mp[int(getattr(train, 'canvas_id', 0) or 0)] = self._train_ref_from_obj(train)
                except Exception:
                    pass
            return mp

        def fit_world_bounds(self) -> Tuple[float, float, float, float]:
            ui = self.ui
            pts: List[Tuple[float, float]] = []
            try:
                pts = list(getattr(ui, 'track_geom', None).polyline_points() or [])
            except Exception:
                pts = []
            if not pts:
                pts = [(float(getattr(ui, 'run_x1', 0.0) or 0.0), float(getattr(ui, 'track_y', 320.0) or 320.0)),
                       (float(getattr(ui, 'run_x2', 1200.0) or 1200.0), float(getattr(ui, 'track_y', 320.0) or 320.0))]
            xs = [float(x) for x, _y in pts]
            ys = [float(y) for _x, y in pts]
            margin_x = 160.0
            margin_y = 180.0
            return (min(xs) - margin_x, min(ys) - margin_y, max(xs) + margin_x, max(ys) + margin_y)

        def project_train_head_world(self, canvas_id: Optional[int]) -> Optional[Tuple[float, float]]:
            train = self._train_by_canvas(canvas_id)
            if train is None:
                return None
            try:
                return tuple(self.ui.train_head_world_xy(float(getattr(train, 'head_km', 0.0) or 0.0)))
            except Exception:
                return None

        def format_sim_time(self, sim_t: float) -> str:
            try:
                return str(self.ui._format_clock(int(round(float(sim_t or 0.0)))))
            except Exception:
                return f"{float(sim_t or 0.0):6.1f} s"

        def selected_train_schedule_rows(self, canvas_id: Optional[int]) -> List[Dict[str, Any]]:
            train = self._train_by_canvas(canvas_id)
            if train is None:
                return []
            rows: List[Dict[str, Any]] = []
            sim_clock = int(self._current_sim_clock())
            stop_points = list(getattr(train, 'stop_points', []) or [])
            actual_arr = list(getattr(train, 'actual_arr_s', []) or [])
            actual_dep = list(getattr(train, 'actual_dep_s', []) or [])
            for i, sp in enumerate(stop_points):
                arr_s = getattr(sp, 'arr_sched_s', None)
                dep_s = getattr(sp, 'dep_sched_s', None)
                arr_act = actual_arr[i] if i < len(actual_arr) else None
                dep_act = actual_dep[i] if i < len(actual_dep) else None
                if dep_act is not None:
                    status = 'Departed'
                elif arr_act is not None and str(getattr(train, 'state', '') or '') == 'DWELL' and int(getattr(train, 'dwell_stop_i', -1) or -1) == int(i):
                    status = 'Dwelling'
                elif arr_act is not None:
                    status = 'Arrived'
                elif arr_s is not None and sim_clock < int(arr_s):
                    status = 'Planned'
                elif dep_s is not None and sim_clock > int(dep_s):
                    status = 'Late / pending'
                else:
                    status = 'Running'
                rows.append({
                    'station': self._station_name_by_idx(getattr(sp, 'station_idx', None)),
                    'arr': self.format_sim_time(float(arr_s)) if arr_s is not None else '—',
                    'dep': self.format_sim_time(float(dep_s)) if dep_s is not None else '—',
                    'status': status,
                })
            return rows

        def recent_event_rows(self, limit: int = 80) -> List[Dict[str, Any]]:
            ui = self.ui
            clock = float(self._current_sim_clock())
            rows: List[Dict[str, Any]] = []
            try:
                recs = list(ui._gather_run_records() or [])
            except Exception:
                recs = []
            for rec in recs:
                stops = list(getattr(rec, 'stop_points', []) or [])
                arrs = list(getattr(rec, 'actual_arr_s', []) or [])
                deps = list(getattr(rec, 'actual_dep_s', []) or [])
                for i, sp in enumerate(stops):
                    station_name = self._station_name_by_idx(getattr(sp, 'station_idx', None))
                    for event_name, evt_s in (('Arrival', arrs[i] if i < len(arrs) else None), ('Departure', deps[i] if i < len(deps) else None)):
                        if evt_s is None:
                            continue
                        try:
                            evt = float(evt_s)
                        except Exception:
                            continue
                        delta = evt - clock
                        if abs(delta) > 1800.0:
                            continue
                        rows.append({
                            '_delta': float(delta),
                            '_clock': float(evt),
                            'time': self.format_sim_time(evt),
                            'train': str(getattr(rec, 'train_no', '') or ''),
                            'location': station_name,
                            'event': _qt_runtime_event_name(event_name, _qt_runtime_lang(self)),
                            'offset': _qt_format_delta(delta),
                            'note': _qt_runtime_event_note('actual', _qt_runtime_lang(self)),
                        })
            rows.sort(key=lambda r: (abs(float(r.get('_delta', 0.0) or 0.0)), float(r.get('_clock', 0.0) or 0.0), str(r.get('train', ''))))
            trimmed = rows[:max(1, int(limit or 1))]
            if trimmed:
                for row in trimmed:
                    row.pop('_delta', None)
                    row.pop('_clock', None)
                return trimmed
            # fallback to active train states
            out: List[Dict[str, Any]] = []
            for row in self.iter_train_rows()[:max(1, int(limit or 1))]:
                out.append({
                    'time': self.format_sim_time(clock),
                    'train': str(row.get('name', '') or ''),
                    'location': str(row.get('next_station', '—') or '—'),
                    'event': _qt_runtime_event_name(str(row.get('state', '') or 'RUN'), _qt_runtime_lang(self)),
                    'offset': '+00:00:00',
                    'note': (f"股道={row.get('slot', 'MAIN')} · K{float(row.get('km', 0.0) or 0.0):.2f}" if _qt_runtime_lang(self) == 'zh' else f"slot={row.get('slot', 'MAIN')} · K{float(row.get('km', 0.0) or 0.0):.2f}"),
                })
            return out

        def runtime_log_rows(self, limit: int = 20) -> List[Dict[str, str]]:
            limit = max(1, int(limit or 1))
            metrics = self.build_metrics()
            lang = _qt_runtime_lang(self)
            rows: List[Dict[str, str]] = [{
                'time': self.format_sim_time(float(getattr(metrics, 'sim_t', 0.0) or 0.0)),
                'message': _qt_runtime_log_header('SimulationEngine native' if lang != 'zh' else '引擎原生', bool(getattr(metrics, 'running', False)), int(getattr(metrics, 'train_count', 0) or 0), float(getattr(metrics, 'speed_factor', 1.0) or 1.0), lang),
            }]
            for evt in self.recent_event_rows(limit=min(6, limit - 1)):
                rows.append({
                    'time': str(evt.get('time', '—') or '—'),
                    'message': _qt_runtime_event_log_message(str(evt.get('train', '') or ''), str(evt.get('event', '') or ''), str(evt.get('location', '') or ''), str(evt.get('offset', '') or ''), lang),
                })
            for dec in list(getattr(self.ui, 'passby_decision_log', []) or [])[-2:]:
                try:
                    rows.append({
                        'time': str(dec.get('decision_time', self.format_sim_time(float(getattr(metrics, 'sim_t', 0.0) or 0.0))) or '—'),
                        'message': (f"越行 {dec.get('front_train', '')} / {dec.get('rear_train', '')} -> {dec.get('best_action', '')}" if lang == 'zh' else f"passby {dec.get('front_train', '')} / {dec.get('rear_train', '')} -> {dec.get('best_action', '')}"),
                    })
                except Exception:
                    pass
            return rows[:limit]

    class QtPainterRenderer(RendererAdapter):
        """Qt 原型渲染器。"""

        def __init__(self, view: QWidget, font_name: str = "Microsoft YaHei"):
            self.view = view
            self.font_name = font_name
            self.world_items: List[WorldItemState] = []
            self.train_states: Dict[int, TrainRenderState] = {}
            self.time_text: str = ""
            self.hud_state: Optional[HudState] = None
            self.hud_visible: bool = False
            self._train_hit_paths: Dict[int, QPainterPath] = {}
            self._last_camera = CameraState()

        def clear_world(self):
            self.world_items = []
            self.train_states = {}
            self._train_hit_paths = {}
            self.time_text = ""
            self.hud_state = None
            self.hud_visible = False
            try:
                self.view.update()
            except Exception:
                pass

        def build_world(self, scene: SceneSnapshot, camera: CameraState):
            self.world_items = list(scene.world_items or [])
            self.time_text = str(scene.time_text or "")
            self.hud_state = scene.hud
            self.hud_visible = bool(scene.hud_visible)
            self._last_camera = copy.deepcopy(camera)
            self.train_states = {int(st.canvas_id): copy.deepcopy(st) for st in list(scene.train_items or [])}
            try:
                self.view.update()
            except Exception:
                pass

        def render_world(self, camera: CameraState):
            self._last_camera = copy.deepcopy(camera)
            try:
                self.view.update()
            except Exception:
                pass

        def render_scene(self, scene: SceneSnapshot, camera: CameraState, is_follow_view: bool = False):
            self.world_items = list(scene.world_items or self.world_items or [])
            self._last_camera = copy.deepcopy(camera)
            self.time_text = str(scene.time_text or "")
            self.hud_state = scene.hud
            self.hud_visible = bool(scene.hud_visible or (scene.hud is not None and scene.hud.visible))
            self.train_states = {}
            for st in list(scene.train_items or []):
                self.render_train(st, camera, is_follow_view=is_follow_view)
            try:
                self.view.update()
            except Exception:
                pass

        def world_to_screen_xy(self, camera: CameraState, xw: float, yw: float) -> Tuple[float, float]:
            return float(xw) * float(camera.view_scale) + float(camera.off_x), float(yw) * float(camera.view_scale) + float(camera.off_y)

        def set_time_text(self, text: str):
            self.time_text = str(text or "")

        def set_hud_visible(self, visible: bool):
            self.hud_visible = bool(visible)

        def set_hud_state(self, hud: Optional[HudState], visible: bool = True):
            self.hud_state = copy.deepcopy(hud) if hud is not None else None
            self.hud_visible = bool(visible and hud is not None)

        def place_hud_avoid_item(self, canvas_id: Optional[int]):
            return None

        def create_train_item(self) -> int:
            # Qt 原型 runtime 自管 item_id，此处保留接口兼容。
            base = list(self.train_states.keys())
            return int((max(base) if base else 1000) + 1)

        def render_train(self, state: TrainRenderState, camera: CameraState, is_follow_view: bool = False):
            self._last_camera = copy.deepcopy(camera)
            self.train_states[int(state.canvas_id)] = copy.deepcopy(state)

        def hit_test_train(self, x: float, y: float, train_item_to_ref: Dict[int, Any]) -> HitResult:
            pt = QPointF(float(x), float(y))
            for item_id, path in reversed(list(self._train_hit_paths.items())):
                try:
                    if path.contains(pt):
                        return HitResult(kind="train", canvas_id=int(item_id), ref=train_item_to_ref.get(int(item_id)))
                except Exception:
                    pass
            return HitResult()

        def _qt_color(self, value: Any, default: str = "#000000") -> QColor:
            raw = str(default if value in (None, "") else value)
            c = QColor(raw)
            return c if c.isValid() else QColor(default)

        def _qt_font(self, spec: Any, default_size: int = 10) -> QFont:
            if isinstance(spec, (tuple, list)) and len(spec) >= 1:
                name = str(spec[0] or self.font_name)
                size = default_size
                if len(spec) >= 2:
                    try:
                        size = int(spec[1])
                    except Exception:
                        size = default_size
                weight = QFont.Weight.Bold if any(str(x).lower() == "bold" for x in spec[2:]) else QFont.Weight.Normal
                f = QFont(name, max(1, int(size)))
                f.setWeight(weight)
                return f
            return QFont(self.font_name, max(1, int(default_size)))

        def _draw_world_item(self, painter: QPainter, camera: CameraState, item: WorldItemState):
            kind = str(item.kind)
            data = item.data or {}
            style = item.style or {}
            width = float(style.get("width", 1.0) or 1.0)
            fill = style.get("fill", "#334155")
            outline = style.get("outline", fill)
            pen = QPen(self._qt_color(fill if kind in {"line", "polyline"} else outline, "#334155"))
            pen.setWidthF(max(0.5, width))
            if str(style.get("capstyle", "")) == "round":
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            if str(style.get("joinstyle", "")) == "round":
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)

            if kind in {"line", "polyline"}:
                painter.setPen(pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
            else:
                if str(outline) in {"", "none", "None"}:
                    painter.setPen(Qt.PenStyle.NoPen)
                else:
                    painter.setPen(pen)
                if kind in {"rect", "oval"}:
                    painter.setBrush(self._qt_color(fill, "#ffffff"))

            if kind == "line":
                x1, y1 = self.world_to_screen_xy(camera, float(data.get("x1", 0.0)), float(data.get("y1", 0.0)))
                x2, y2 = self.world_to_screen_xy(camera, float(data.get("x2", 0.0)), float(data.get("y2", 0.0)))
                painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
            elif kind == "polyline":
                pts = list(data.get("points", []) or [])
                if len(pts) >= 2:
                    x0, y0 = self.world_to_screen_xy(camera, float(pts[0][0]), float(pts[0][1]))
                    path = QPainterPath(QPointF(x0, y0))
                    for x, y in pts[1:]:
                        sx, sy = self.world_to_screen_xy(camera, float(x), float(y))
                        path.lineTo(float(sx), float(sy))
                    painter.drawPath(path)
            elif kind == "rect":
                x = float(data.get("x", 0.0)); y = float(data.get("y", 0.0)); w = float(data.get("w", 0.0)); h = float(data.get("h", 0.0))
                sx1, sy1 = self.world_to_screen_xy(camera, x - w / 2.0, y - h / 2.0)
                sx2, sy2 = self.world_to_screen_xy(camera, x + w / 2.0, y + h / 2.0)
                painter.drawRoundedRect(QRectF(min(sx1, sx2), min(sy1, sy2), abs(sx2 - sx1), abs(sy2 - sy1)), 4.0, 4.0)
            elif kind == "oval":
                x = float(data.get("x", 0.0)); y = float(data.get("y", 0.0)); w = float(data.get("w", 0.0)); h = float(data.get("h", 0.0))
                sx1, sy1 = self.world_to_screen_xy(camera, x - w / 2.0, y - h / 2.0)
                sx2, sy2 = self.world_to_screen_xy(camera, x + w / 2.0, y + h / 2.0)
                painter.drawEllipse(QRectF(min(sx1, sx2), min(sy1, sy2), abs(sx2 - sx1), abs(sy2 - sy1)))
            elif kind == "text":
                painter.setPen(self._qt_color(style.get("fill", "#334155"), "#334155"))
                painter.setFont(self._qt_font(style.get("font"), 10))
                sx, sy = self.world_to_screen_xy(camera, float(data.get("x", 0.0)), float(data.get("y", 0.0)))
                text = str(data.get("text", "") or "")
                anchor = str(data.get("anchor", "center") or "center")
                if anchor == "nw":
                    painter.drawText(QPointF(sx, sy), text)
                else:
                    rect = QRectF(float(sx) - 120.0, float(sy) - 14.0, 240.0, 28.0)
                    painter.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), text)

        def _train_polygon_path(self, state: TrainRenderState, camera: CameraState, is_follow_view: bool = False) -> Tuple[QPainterPath, Tuple[str, str, float]]:
            hxw, hyw = state.head_world_xy
            txw, tyw = state.tail_world_xy
            sx1, sy1 = self.world_to_screen_xy(camera, txw, tyw)
            sx2, sy2 = self.world_to_screen_xy(camera, hxw, hyw)
            dx = sx2 - sx1
            dy = sy2 - sy1
            ll = math.hypot(dx, dy)
            if ll <= 1e-6:
                ll = 1.0
                dx = 1.0
                dy = 0.0
            ux, uy = dx / ll, dy / ll
            nx, ny = -uy, ux
            half_w = 8.0 if not is_follow_view else 10.0
            nose_len = min(16.0, max(9.0, ll * 0.35))
            rear_inset = 2.5
            pts = [
                QPointF(sx1 + nx * half_w + ux * rear_inset, sy1 + ny * half_w + uy * rear_inset),
                QPointF(sx2 - ux * nose_len + nx * half_w, sy2 - uy * nose_len + ny * half_w),
                QPointF(sx2, sy2),
                QPointF(sx2 - ux * nose_len - nx * half_w, sy2 - uy * nose_len - ny * half_w),
                QPointF(sx1 - nx * half_w + ux * rear_inset, sy1 - ny * half_w + uy * rear_inset),
            ]
            path = QPainterPath(pts[0])
            for pt in pts[1:]:
                path.lineTo(pt)
            path.closeSubpath()
            fill = "#dc2626"
            outline = "#7f1d1d"
            visual_state = str(state.visual_state or "").upper()
            if visual_state == "DWELL":
                fill, outline = "#f59e0b", "#92400e"
            elif visual_state in {"HOLD", "HOLDING"}:
                fill, outline = "#64748b", "#334155"
            elif str(state.track_slot or "MAIN") == "LOOP":
                fill, outline = "#8b5cf6", "#5b21b6"
            width = 2.3 if bool(state.is_follow_target) else 1.25
            if bool(state.is_follow_target):
                outline = "#ffffff"
            return path, (fill, outline, width)

        def paint(self, painter: QPainter, camera: CameraState, is_follow_view: bool = False):
            self._last_camera = copy.deepcopy(camera)
            self._train_hit_paths = {}
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.fillRect(self.view.rect(), QColor("#f8fafc"))

            grid_pen = QPen(QColor("#e5edf5"), 1.0)
            painter.setPen(grid_pen)
            step = 120.0
            w = float(self.view.width())
            h = float(self.view.height())
            gx = camera.off_x % step
            while gx < w:
                painter.drawLine(QPointF(gx, 0.0), QPointF(gx, h))
                gx += step
            gy = camera.off_y % step
            while gy < h:
                painter.drawLine(QPointF(0.0, gy), QPointF(w, gy))
                gy += step

            for item in list(self.world_items or []):
                self._draw_world_item(painter, camera, item)

            for state in list(self.train_states.values()):
                path, (fill, outline, width) = self._train_polygon_path(state, camera, is_follow_view=is_follow_view)
                self._train_hit_paths[int(state.canvas_id)] = path
                painter.setPen(QPen(self._qt_color(outline, "#334155"), float(width)))
                painter.setBrush(self._qt_color(fill, "#dc2626"))
                painter.drawPath(path)

            top_rect = QRectF(12.0, 10.0, max(240.0, float(self.view.width()) - 24.0), 36.0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 228))
            painter.drawRoundedRect(top_rect, 10.0, 10.0)
            painter.setPen(self._qt_color("#22303c", "#22303c"))
            painter.setFont(QFont(self.font_name, 11, QFont.Weight.Bold))
            painter.drawText(top_rect.adjusted(12.0, 0.0, -12.0, 0.0), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), str(self.time_text or ""))

            if self.hud_visible and self.hud_state is not None and str(self.hud_state.text or "").strip():
                hx = 18.0
                hy = 56.0
                if self.hud_state.anchor_train_canvas_id in self._train_hit_paths:
                    br = self._train_hit_paths[self.hud_state.anchor_train_canvas_id].boundingRect()
                    hy = max(56.0, br.top() - 84.0)
                    hx = min(max(18.0, br.left() - 12.0), max(18.0, float(self.view.width()) - 286.0))
                hud_rect = QRectF(float(hx), float(hy), 268.0, 68.0)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#0f172a"))
                painter.drawRoundedRect(hud_rect, 10.0, 10.0)
                painter.setPen(QColor("#f8fafc"))
                painter.setFont(QFont(self.font_name, 10))
                painter.drawText(hud_rect.adjusted(12.0, 10.0, -12.0, -10.0), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap), str(self.hud_state.text or ""))

    class QtWorldView(QWidget):
        def __init__(self, controller=None, renderer=None):
            super().__init__()
            self.controller = controller
            self.renderer = renderer
            self.setMouseTracking(True)
            self.setMinimumSize(980, 560)
            self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            self._pan_active = False
            self._pan_last = QPoint()
            self._left_press_point = QPoint()

        def paintEvent(self, event):
            if self.controller is None or self.renderer is None:
                return
            painter = QPainter(self)
            self.renderer.paint(painter, self.controller.camera, is_follow_view=self.controller.follow_mode)
            painter.end()

        def resizeEvent(self, event):
            super().resizeEvent(event)
            if self.controller is not None:
                self.controller.on_view_resized()

        def mouseDoubleClickEvent(self, event):
            if self.controller is None:
                return
            if event.button() == Qt.MouseButton.LeftButton:
                hit = self.controller.hit_test(event.position().x(), event.position().y())
                if hit.kind == "train":
                    self.controller.select_train_by_hit(hit, enter_follow=True)
                    self.update()
                    return
            super().mouseDoubleClickEvent(event)

        def mousePressEvent(self, event):
            if self.controller is None:
                return
            if event.button() == Qt.MouseButton.LeftButton:
                hit = self.controller.hit_test(event.position().x(), event.position().y())
                if hit.kind == "train":
                    self.controller.select_train_by_hit(hit, enter_follow=False)
                    self.update()
                    return
                self._left_press_point = event.position().toPoint()
            if event.button() in {Qt.MouseButton.MiddleButton, Qt.MouseButton.RightButton}:
                self._pan_active = True
                self._pan_last = event.position().toPoint()
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
                return
            super().mousePressEvent(event)

        def mouseMoveEvent(self, event):
            if self.controller is None:
                return
            if self._pan_active:
                now = event.position().toPoint()
                dx = float(now.x() - self._pan_last.x())
                dy = float(now.y() - self._pan_last.y())
                self._pan_last = now
                self.controller.pan_camera(dx, dy)
                self.update()
            else:
                super().mouseMoveEvent(event)

        def mouseReleaseEvent(self, event):
            self._pan_active = False
            self.setCursor(Qt.CursorShape.ArrowCursor)
            super().mouseReleaseEvent(event)

        def wheelEvent(self, event):
            if self.controller is None:
                return
            pos = event.position()
            self.controller.zoom_at(pos.x(), pos.y(), event.angleDelta().y())
            self.update()

    class QtPrototypeController:
        def __init__(self, window: "QtSkeletonWindow", initial_qt_timetable: Optional[str] = None):
            self.window = window
            self.runtime: QtRuntimeSessionBase
            self.renderer = QtPainterRenderer(window.world_view, font_name="Microsoft YaHei")
            window.world_view.renderer = self.renderer
            window.world_view.controller = self
            self.camera = CameraState(view_scale=1.0, off_x=0.0, off_y=0.0)
            self.follow_mode = False
            self.follow_train_id: Optional[int] = None
            self.selected_train_id: Optional[int] = None
            self._last_perf = time.perf_counter()
            self._suspend_table_signal = False
            self._suspend_timeline_signal = False
            self.timer = QTimer(window)
            self.timer.timeout.connect(self.tick)
            self.timer.start(33)
            self._switch_runtime(self.window.runtime_combo.currentText() or "Engine native", announce=False)
            if initial_qt_timetable:
                self.load_timetable(str(initial_qt_timetable), announce=False)
            self.refresh_ui_from_runtime(force_table=True)
            self.render()

        def _create_runtime(self, mode_name: str) -> QtRuntimeSessionBase:
            key = str(mode_name or "Engine bridge").strip().lower()
            if "engine" in key or "bridge" in key or "real" in key:
                return QtEngineRuntimeSession()
            if "timetable" in key or "replay" in key:
                return QtTimetableRuntimeSession()
            return QtPrototypeRuntimeSession()

        def _switch_runtime(self, mode_name: str, announce: bool = True):
            prev_runtime = self.runtime if hasattr(self, "runtime") else None
            current_line = prev_runtime.current_line_preset() if prev_runtime is not None else None
            current_speed = prev_runtime.build_metrics().speed_factor if prev_runtime is not None else 1.0
            current_dataset = prev_runtime.loaded_timetable_path() if prev_runtime is not None else ""
            self.runtime = self._create_runtime(mode_name)
            if current_line and current_line in self.runtime.available_line_presets():
                try:
                    self.runtime.set_line_preset(current_line)
                except Exception:
                    pass
            try:
                self.runtime.set_speed_factor(float(current_speed))
            except Exception:
                pass
            if current_dataset and self.runtime.supports_timetable_loading():
                try:
                    self.runtime.load_timetable(str(current_dataset))
                except Exception:
                    pass
            if prev_runtime is not None:
                try:
                    prev_runtime.close()
                except Exception:
                    pass
            self.follow_mode = False
            self.follow_train_id = None
            self.selected_train_id = None
            self.fit_camera_to_world()
            self._sync_runtime_toolbar_state()
            self.refresh_ui_from_runtime(force_table=True)
            self.render()
            if announce:
                self.window.set_status(f"已切换运行时：{self.runtime.runtime_label()}")

        def _sync_runtime_toolbar_state(self):
            self.window.btn_load_timetable.setEnabled(bool(self.runtime.supports_timetable_loading()))
            self.window.lbl_runtime_hint.setText(
                "可直接加载 Excel 时刻表" if self.runtime.supports_timetable_loading() else "当前为内置 prototype session"
            )
            loaded_path = self.runtime.loaded_timetable_path()
            self.window.lbl_dataset_value.setText(os.path.basename(loaded_path) if loaded_path else "—")
            self.window.lbl_runtime_value.setText(self.runtime.runtime_label())

        def current_train_map(self) -> Dict[int, Dict[str, Any]]:
            return self.runtime.train_item_to_ref_map()

        def fit_camera_to_world(self):
            x0, y0, x1, y1 = self.runtime.fit_world_bounds()
            vw = max(1.0, float(self.window.world_view.width() or 1))
            vh = max(1.0, float(self.window.world_view.height() or 1))
            bw = max(1.0, x1 - x0)
            bh = max(1.0, y1 - y0)
            sx = max(0.2, (vw - 140.0) / bw)
            sy = max(0.2, (vh - 140.0) / bh)
            self.camera.view_scale = float(clamp(min(sx, sy), 0.25, 3.2))
            self.camera.off_x = (vw - bw * self.camera.view_scale) * 0.5 - x0 * self.camera.view_scale
            self.camera.off_y = (vh - bh * self.camera.view_scale) * 0.5 - y0 * self.camera.view_scale

        def on_view_resized(self):
            if self.follow_mode and self.follow_train_id is not None:
                self._apply_follow_camera()
            else:
                self.fit_camera_to_world()
            self.render()

        def set_running(self, running: bool):
            lang = 'zh' if str(getattr(self.window, 'qt_lang_code', 'en')) == 'zh' else 'en'
            has_pending_decision = False
            try:
                req = self.runtime.current_decision_request() if hasattr(self.runtime, 'current_decision_request') else None
                has_pending_decision = isinstance(req, dict) and bool(str(req.get('message') or '').strip())
            except Exception:
                has_pending_decision = False
            if bool(running) and has_pending_decision:
                msg = '请先处理当前决策请求，再继续运行。' if lang == 'zh' else 'Resolve the pending decision request before resuming the simulation.'
                self.refresh_ui_from_runtime()
                self.window.set_status(msg)
                return
            self.runtime.set_running(bool(running))
            self.refresh_ui_from_runtime()
            actually_running = bool(getattr(self.runtime.build_metrics(), 'running', False))
            if running and not actually_running and not self.runtime.loaded_timetable_path():
                self.window.set_status(f"{self.runtime.runtime_label()}：请先加载时刻表" if lang == 'zh' else f"{self.runtime.runtime_label()}: load a timetable first")
                return
            self.window.set_status(f"{self.runtime.runtime_label()} {'运行中' if actually_running else '已暂停'}" if lang == 'zh' else f"{self.runtime.runtime_label()} {'running' if actually_running else 'paused'}")

        def reset_demo(self):
            self.runtime.reset_runtime()
            self.follow_mode = False
            self.follow_train_id = None
            self.selected_train_id = None
            self.fit_camera_to_world()
            self.refresh_ui_from_runtime(force_table=True)
            self.render()
            self.window.set_status(f"已重置：{self.runtime.runtime_label()} · {self.runtime.current_line_preset()}")

        def set_speed_factor(self, speed_factor: float):
            self.runtime.set_speed_factor(speed_factor)
            self.refresh_ui_from_runtime()
            self.window.set_status(f"仿真倍率已切换为 x{float(self.runtime.build_metrics().speed_factor):.1f}")

        def tick(self):
            now = time.perf_counter()
            dt = max(0.0, min(0.25, now - self._last_perf))
            self._last_perf = now
            self.runtime.tick(dt)
            if self.follow_mode and self.follow_train_id is not None:
                self._apply_follow_camera()
            if self.selected_train_id is not None and self.runtime.get_train_ref(self.selected_train_id) is None:
                self.selected_train_id = None
                if self.follow_train_id is not None and self.runtime.get_train_ref(self.follow_train_id) is None:
                    self.follow_train_id = None
                    self.follow_mode = False
            self.refresh_ui_from_runtime(force_table=False)
            self.render()

        def render(self):
            scene = self.runtime.build_scene(follow_mode=self.follow_mode, follow_train_id=self.follow_train_id)
            self.renderer.render_scene(scene, self.camera, is_follow_view=self.follow_mode)
            self.window.world_view.update()

        def hit_test(self, x: float, y: float) -> HitResult:
            return self.renderer.hit_test_train(float(x), float(y), self.current_train_map())

        def select_train_by_hit(self, hit: HitResult, enter_follow: bool = False):
            if hit.kind != "train" or hit.canvas_id is None:
                return
            self.select_train(int(hit.canvas_id), enter_follow=enter_follow)

        def select_train(self, canvas_id: int, enter_follow: bool = False):
            self.selected_train_id = int(canvas_id)
            ref = self.runtime.get_train_ref(self.selected_train_id) or {}
            if enter_follow:
                self.follow_train_id = int(canvas_id)
                self.follow_mode = True
                self._apply_follow_camera()
                self.window.set_status(f"已进入跟踪视角：{ref.get('name', self.selected_train_id)}")
            else:
                self.window.set_status(f"已选中列车：{ref.get('name', self.selected_train_id)}")
            self.refresh_ui_from_runtime(force_table=True)
            self.render()

        def follow_selected(self):
            if self.selected_train_id is None:
                self.window.set_status("请先在列车表格或画布中选中列车")
                return
            self.select_train(int(self.selected_train_id), enter_follow=True)

        def set_global_view(self):
            self.follow_mode = False
            self.follow_train_id = None
            self.fit_camera_to_world()
            self.refresh_ui_from_runtime()
            self.render()
            self.window.set_status("已切换为全局视角")

        def pan_camera(self, dx: float, dy: float):
            self.follow_mode = False
            self.camera.off_x += float(dx)
            self.camera.off_y += float(dy)
            self.refresh_ui_from_runtime()
            self.render()

        def zoom_at(self, sx: float, sy: float, delta_y: float):
            old = float(self.camera.view_scale)
            factor = 1.08 if delta_y > 0 else 1.0 / 1.08
            new = float(clamp(old * factor, 0.2, 5.0))
            if abs(new - old) < 1e-9:
                return
            wx = (float(sx) - self.camera.off_x) / old
            wy = (float(sy) - self.camera.off_y) / old
            self.camera.view_scale = new
            self.camera.off_x = float(sx) - wx * new
            self.camera.off_y = float(sy) - wy * new
            self.follow_mode = False
            self.refresh_ui_from_runtime()
            self.render()

        def refit_world(self):
            self.follow_mode = False
            self.follow_train_id = None
            self.fit_camera_to_world()
            self.refresh_ui_from_runtime()
            self.render()
            self.window.set_status("已重新适配画布范围")

        def on_runtime_mode_changed(self, mode_name: str):
            self._switch_runtime(str(mode_name or "Prototype"), announce=True)

        def on_line_preset_changed(self, preset_name: str):
            self.runtime.set_line_preset(str(preset_name))
            self.runtime.reset_runtime()
            self.follow_mode = False
            self.follow_train_id = None
            self.selected_train_id = None
            self.fit_camera_to_world()
            self.refresh_ui_from_runtime(force_table=True)
            self.render()
            self.window.set_status(f"线路预设已切换：{preset_name}")

        def on_speed_changed(self, text: str):
            raw = str(text or "1x").lower().replace("x", "").strip()
            try:
                factor = float(raw)
            except Exception:
                factor = 1.0
            self.set_speed_factor(factor)

        def on_train_table_selection_changed(self):
            if self._suspend_table_signal:
                return
            table = getattr(self.window, 'train_table', None)
            if table is None:
                return
            try:
                sel_model = table.selectionModel()
                selected_rows = sel_model.selectedRows() if sel_model is not None else []
            except Exception:
                selected_rows = []
            if not selected_rows:
                return
            try:
                row = int(selected_rows[0].row())
            except Exception:
                return
            meta = table.item(row, 0)
            if meta is None:
                return
            try:
                canvas_id = int(meta.data(Qt.ItemDataRole.UserRole))
            except Exception:
                return
            self.selected_train_id = int(canvas_id)
            self.refresh_ui_from_runtime(force_table=False)
            self.render()


        def _show_timetable_check_summary(self):
            runtime = getattr(self, 'runtime', None)
            payload = None
            try:
                getter = getattr(runtime, 'last_timetable_check_payload', None)
                if callable(getter):
                    payload = getter()
            except Exception:
                payload = None
            if not isinstance(payload, dict):
                return
            report = payload.get('report')
            if report is None:
                return
            lang = 'zh' if str(payload.get('lang') or getattr(self.window, 'qt_lang_code', 'en')) == 'zh' else 'en'
            status_raw = str(getattr(report, 'status', '') or '').upper() or 'PASS'
            status_map = {
                'zh': {'PASS': '通过', 'WARN': '警告', 'FAIL': '不通过'},
                'en': {'PASS': 'PASS', 'WARN': 'WARNING', 'FAIL': 'FAIL'},
            }
            brief_map = {
                'zh': {
                    'PASS': '未发现明显不合理项，可直接运行。',
                    'WARN': '发现潜在不合理项，建议查看后再运行。',
                    'FAIL': '发现关键不合理项，时刻表可能不可行。',
                },
                'en': {
                    'PASS': 'No obvious issues found. You can run the simulation.',
                    'WARN': 'Potential issues found. Review before running.',
                    'FAIL': 'Critical issues found. The timetable may be infeasible.',
                },
            }
            title = '时刻表体检' if lang == 'zh' else 'Timetable Check'
            base = os.path.basename(str(payload.get('path') or self.runtime.loaded_timetable_path() or ''))
            n_fail = int(getattr(report, 'n_fail', 0) or 0)
            n_warn = int(getattr(report, 'n_warn', 0) or 0)
            n_total = len(list(getattr(report, 'issues', []) or []))
            lines = []
            if base:
                lines.append(base)
            lines.append((f'结果：{status_map[lang].get(status_raw, status_raw)}' if lang == 'zh' else f'Result: {status_map[lang].get(status_raw, status_raw)}'))
            lines.append((f'问题统计：严重 {n_fail} 条，警告 {n_warn} 条（共 {n_total} 条）。' if lang == 'zh' else f'Issues: {n_fail} fail, {n_warn} warn (total {n_total}).'))
            lines.append(brief_map[lang].get(status_raw, ''))
            if str(payload.get('decision') or '') == 'autofix':
                n_fix = len(list(payload.get('fix_notes') or []))
                lines.append((f'已执行自动修复：{n_fix} 项。' if lang == 'zh' else f'Auto-fix applied: {n_fix} item(s).'))
            text = '\n'.join([ln for ln in lines if str(ln).strip()])
            box = QMessageBox(self.window)
            box.setWindowTitle(title)
            if status_raw == 'FAIL':
                box.setIcon(QMessageBox.Icon.Critical)
            elif status_raw == 'WARN':
                box.setIcon(QMessageBox.Icon.Warning)
            else:
                box.setIcon(QMessageBox.Icon.Information)
            box.setText(text)
            detail = str(payload.get('detail') or '')
            if detail:
                box.setDetailedText(detail)
            box.exec()

        def load_timetable_dialog(self):
            if not self.runtime.supports_timetable_loading():
                self.on_runtime_mode_changed("Timetable replay")
            tx = qt_timetable_dialog_texts(getattr(self.window, 'qt_lang_code', 'en'))
            filter_text = "Excel 文件 (*.xlsx *.xlsm);;所有文件 (*)" if getattr(self.window, 'qt_lang_code', 'en') == 'zh' else "Excel Files (*.xlsx *.xlsm);;All Files (*)"
            path, _ = QFileDialog.getOpenFileName(
                self.window,
                tx.get('file_dialog_title', 'Choose timetable Excel file'),
                os.getcwd(),
                filter_text,
            )
            if not path:
                return
            self.load_timetable(path)

        def load_timetable(self, path: str, announce: bool = True):
            if not self.runtime.supports_timetable_loading():
                self.on_runtime_mode_changed("Timetable replay")
            runtime_lang = getattr(self.window, 'qt_lang_code', 'en')
            try:
                ok, msg = self.runtime.load_timetable(str(path or ""), parent=self.window, lang=runtime_lang)
            except TypeError:
                ok, msg = self.runtime.load_timetable(str(path or ""))
            self.follow_mode = False
            self.follow_train_id = None
            self.selected_train_id = None
            self.fit_camera_to_world()
            self._sync_runtime_toolbar_state()
            self.refresh_ui_from_runtime(force_table=True)
            self.render()
            if ok:
                if announce:
                    self.window.set_status(msg)
            else:
                if str(msg or '') == TIMETABLE_CANCELLED_SENTINEL:
                    self.window.set_status(qt_timetable_dialog_texts(getattr(self.window, 'qt_lang_code', 'en')).get('cancelled', 'Timetable loading cancelled.'))
                    return
                self.window.set_status(msg)
                QMessageBox.warning(self.window, qt_timetable_dialog_texts(getattr(self.window, 'qt_lang_code', 'en')).get('warning_title', 'Load timetable'), msg)

        def _apply_follow_camera(self):
            head = self.runtime.project_train_head_world(self.follow_train_id)
            if head is None:
                return
            hxw, hyw = head
            vw = max(1.0, float(self.window.world_view.width() or 1))
            vh = max(1.0, float(self.window.world_view.height() or 1))
            self.camera.view_scale = max(1.12, float(self.camera.view_scale))
            self.camera.off_x = vw * 0.46 - hxw * self.camera.view_scale
            self.camera.off_y = vh * 0.56 - hyw * self.camera.view_scale

        def refresh_ui_from_runtime(self, force_table: bool = False):
            metrics = self.runtime.build_metrics(self.selected_train_id)
            self.window.lbl_mode_value.setText("Follow" if self.follow_mode else "Global")
            self.window.lbl_running_value.setText("Running" if metrics.running else "Paused")
            self.window.lbl_speed_value.setText(f"x{metrics.speed_factor:.1f}")
            self.window.lbl_time_value.setText(self.runtime.format_sim_time(metrics.sim_t))
            self.window.lbl_train_count_value.setText(str(metrics.train_count))
            self.window.lbl_line_value.setText(metrics.line_preset_name)
            self.window.lbl_runtime_value.setText(self.runtime.runtime_label())
            self.window.lbl_dataset_value.setText(os.path.basename(self.runtime.loaded_timetable_path()) if self.runtime.loaded_timetable_path() else "—")
            selected_name = metrics.selected_train_name or "—"
            self.window.lbl_selected_value.setText(selected_name)
            self.window.lbl_runtime_detail.setText(self.runtime.runtime_subtitle() or "—")
            if metrics.selected_train_name:
                detail = (
                    f"车次：{metrics.selected_train_name}\n"
                    f"位置：K{metrics.selected_train_km:.2f}\n"
                    f"速度：{metrics.selected_train_speed_kmh:.1f} km/h\n"
                    f"状态：{metrics.selected_train_state}"
                )
            else:
                detail = "尚未选中列车"
            self.window.lbl_train_detail.setText(detail)
            self.window.chk_auto_follow.setChecked(self.follow_mode and self.follow_train_id is not None)
            self._refresh_timeline_controls(metrics)
            self._refresh_train_table(select_canvas_id=self.selected_train_id)
            self._refresh_schedule_table()

        def _refresh_train_table(self, select_canvas_id: Optional[int] = None):
            rows = self.runtime.iter_train_rows()
            table = self.window.train_table
            selected_id = int(select_canvas_id) if select_canvas_id is not None else None
            self._suspend_table_signal = True
            try:
                table.setRowCount(len(rows))
                for r, row in enumerate(rows):
                    row_id = int(row["item_id"])
                    is_selected = selected_id is not None and row_id == selected_id
                    values = [
                        str(row["name"]),
                        f"K{row['km']:.2f}",
                        f"{row['speed_kmh']:.1f}",
                        str(row["state"]),
                        str(row["slot"]),
                    ]
                    for c, value in enumerate(values):
                        item = table.item(r, c)
                        if item is None:
                            item = QTableWidgetItem()
                            table.setItem(r, c, item)
                        item.setText(value)
                        if c == 0:
                            item.setData(Qt.ItemDataRole.UserRole, row_id)
                        item.setBackground(QColor("#dbeafe") if is_selected else QColor("#ffffff"))
                        item.setForeground(QColor("#0f172a"))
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

        def on_timeline_slider_changed(self, value: int):
            if self._suspend_timeline_signal or not self.runtime.can_seek():
                return
            self.runtime.seek_to(float(value))
            if self.follow_mode and self.follow_train_id is not None:
                self._apply_follow_camera()
            self.refresh_ui_from_runtime(force_table=True)
            self.render()

        def on_jump_to_selected(self):
            ref = self.runtime.get_train_ref(self.selected_train_id) if self.selected_train_id is not None else None
            if not ref:
                self.window.set_status("当前没有可跳转的已选列车")
                return
            target = ref.get("target_clock_s")
            if target is None:
                self.window.set_status("当前运行时无法根据该列车跳转时间")
                return
            self.runtime.seek_to(float(target))
            if self.follow_mode and self.follow_train_id is not None:
                self._apply_follow_camera()
            self.refresh_ui_from_runtime(force_table=True)
            self.render()
            self.window.set_status(f"已跳转到 {ref.get('name', 'selected')} 的关键时刻")

        def _refresh_timeline_controls(self, metrics: QtRuntimeMetrics):
            t0, t1 = self.runtime.time_bounds()
            enable = bool(self.runtime.can_seek() and t1 > t0)
            self.window.timeline_slider.setEnabled(enable)
            self.window.btn_jump_selected.setEnabled(enable and self.selected_train_id is not None)
            self.window.lbl_timeline_range.setText(f"{self.runtime.format_sim_time(t0)} → {self.runtime.format_sim_time(t1)}")
            self.window.lbl_timeline_current.setText(self.runtime.format_sim_time(metrics.sim_t))
            self._suspend_timeline_signal = True
            try:
                self.window.timeline_slider.setMinimum(int(math.floor(t0)))
                self.window.timeline_slider.setMaximum(int(math.ceil(t1)))
                self.window.timeline_slider.setValue(int(round(float(metrics.sim_t))))
            finally:
                self._suspend_timeline_signal = False

        def _refresh_schedule_table(self):
            rows = self.runtime.selected_train_schedule_rows(self.selected_train_id)
            table = self.window.schedule_table
            table.setRowCount(len(rows))
            for r, row in enumerate(rows):
                values = [
                    str(row.get("station", "")),
                    str(row.get("arr", "—")),
                    str(row.get("dep", "—")),
                    str(row.get("status", "")),
                ]
                for c, value in enumerate(values):
                    item = table.item(r, c)
                    if item is None:
                        item = QTableWidgetItem()
                        table.setItem(r, c, item)
                    item.setText(value)
            table.resizeRowsToContents()

        def on_auto_follow_changed(self, checked: bool):
            if checked:
                self.follow_selected()
            else:
                self.follow_mode = False
                self.follow_train_id = None
                self.refresh_ui_from_runtime()
                self.render()

    class QtSkeletonWindow(QMainWindow):
        def __init__(self, initial_qt_timetable: Optional[str] = None):
            super().__init__()
            self.initial_qt_timetable = initial_qt_timetable
            self.setWindowTitle(f"Lightweight Mainline Rail Simulation {APP_VERSION} - Qt Main Host")
            self.resize(1600, 960)
            self._build_ui()
            self.controller = QtPrototypeController(self, initial_qt_timetable=self.initial_qt_timetable)
            self.btn_start.clicked.connect(lambda: self.controller.set_running(True))
            self.btn_pause.clicked.connect(lambda: self.controller.set_running(False))
            self.btn_reset.clicked.connect(self.controller.reset_demo)
            self.btn_global.clicked.connect(self.controller.set_global_view)
            self.btn_follow.clicked.connect(self.controller.follow_selected)
            self.btn_refit.clicked.connect(self.controller.refit_world)
            self.line_combo.currentTextChanged.connect(self.controller.on_line_preset_changed)
            self.speed_combo.currentTextChanged.connect(self.controller.on_speed_changed)
            self.runtime_combo.currentTextChanged.connect(self.controller.on_runtime_mode_changed)
            self.btn_load_timetable.clicked.connect(self.controller.load_timetable_dialog)
            self.train_table.itemSelectionChanged.connect(self.controller.on_train_table_selection_changed)
            self.chk_auto_follow.toggled.connect(self.controller.on_auto_follow_changed)
            self.timeline_slider.valueChanged.connect(self.controller.on_timeline_slider_changed)
            self.btn_jump_selected.clicked.connect(self.controller.on_jump_to_selected)

        def _make_value_label(self) -> QLabel:
            lb = QLabel("—")
            lb.setMinimumWidth(92)
            lb.setStyleSheet("font-weight: 600; color: #0f172a;")
            return lb

        def _build_ui(self):
            toolbar = QToolBar("Main")
            toolbar.setMovable(False)
            self.addToolBar(toolbar)

            self.btn_start = QPushButton("Start")
            self.btn_pause = QPushButton("Pause")
            self.btn_reset = QPushButton("Reset")
            self.btn_global = QPushButton("Global")
            self.btn_follow = QPushButton("Follow selected")
            self.btn_refit = QPushButton("Refit")
            self.line_combo = QComboBox()
            self.line_combo.addItems(list(LINE_PRESET_PRESETS.keys()))
            self.speed_combo = QComboBox()
            self.speed_combo.addItems(["0.5x", "1x", "2x", "4x", "8x"])
            self.speed_combo.setCurrentText("1x")
            self.runtime_combo = QComboBox()
            self.runtime_combo.addItems(["Engine native", "Timetable replay", "Prototype"])
            self.runtime_combo.setCurrentText("Engine native")
            self.btn_load_timetable = QPushButton("Load timetable")

            toolbar.addWidget(QLabel("Runtime:"))
            toolbar.addWidget(self.runtime_combo)
            toolbar.addSeparator()
            toolbar.addWidget(QLabel("Line:"))
            toolbar.addWidget(self.line_combo)
            toolbar.addSeparator()
            toolbar.addWidget(self.btn_load_timetable)
            toolbar.addSeparator()
            toolbar.addWidget(QLabel("Speed:"))
            toolbar.addWidget(self.speed_combo)
            toolbar.addSeparator()
            toolbar.addWidget(self.btn_start)
            toolbar.addWidget(self.btn_pause)
            toolbar.addWidget(self.btn_reset)
            toolbar.addSeparator()
            toolbar.addWidget(self.btn_global)
            toolbar.addWidget(self.btn_follow)
            toolbar.addWidget(self.btn_refit)

            info_action = QAction("About prototype", self)
            info_action.triggered.connect(lambda: self.set_status("Qt 原型版：已具备 session 切换、时刻表回放 runtime、自绘世界视图与基础侧边栏。"))
            toolbar.addAction(info_action)

            central = QWidget()
            self.setCentralWidget(central)
            root_layout = QVBoxLayout(central)
            root_layout.setContentsMargins(10, 10, 10, 10)
            root_layout.setSpacing(10)

            banner = QFrame()
            banner.setFrameShape(QFrame.Shape.StyledPanel)
            banner.setStyleSheet("QFrame { background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 10px; }")
            banner_layout = QHBoxLayout(banner)
            banner_layout.setContentsMargins(14, 10, 14, 10)
            banner_layout.addWidget(QLabel("Qt 并行原型：本阶段仍不替代 Tk 正式版，但已支持 Prototype / Timetable replay 双 runtime。"), 1)
            root_layout.addWidget(banner)

            splitter = QSplitter()
            splitter.setChildrenCollapsible(False)
            root_layout.addWidget(splitter, 1)

            side = QWidget()
            side_layout = QVBoxLayout(side)
            side_layout.setContentsMargins(0, 0, 0, 0)
            side_layout.setSpacing(10)

            box_runtime = QGroupBox("Runtime overview")
            grid = QGridLayout(box_runtime)
            grid.setContentsMargins(12, 12, 12, 12)
            grid.setHorizontalSpacing(14)
            grid.setVerticalSpacing(8)
            labels = [
                ("Mode", "lbl_mode_value"),
                ("Runtime", "lbl_runtime_value"),
                ("Running", "lbl_running_value"),
                ("Speed", "lbl_speed_value"),
                ("Sim time", "lbl_time_value"),
                ("Trains", "lbl_train_count_value"),
                ("Line", "lbl_line_value"),
                ("Dataset", "lbl_dataset_value"),
                ("Selected", "lbl_selected_value"),
            ]
            for i, (title, attr) in enumerate(labels):
                r = i // 2
                c = (i % 2) * 2
                grid.addWidget(QLabel(title), r, c)
                value_label = self._make_value_label()
                setattr(self, attr, value_label)
                grid.addWidget(value_label, r, c + 1)

            box_actions = QGroupBox("View options")
            actions_layout = QVBoxLayout(box_actions)
            actions_layout.setContentsMargins(12, 12, 12, 12)
            actions_layout.setSpacing(8)
            self.chk_auto_follow = QCheckBox("Auto follow selected train")
            self.chk_auto_follow.setChecked(False)
            self.lbl_runtime_hint = QLabel("当前为 Qt 主界面；Engine native 为默认正式运行时。")
            self.lbl_runtime_hint.setWordWrap(True)
            actions_layout.addWidget(self.chk_auto_follow)
            actions_layout.addWidget(self.lbl_runtime_hint)
            actions_layout.addWidget(QLabel("交互：左键选车，双击进入跟踪；滚轮缩放；右键/中键拖动画布。"))

            box_detail = QGroupBox("Selected train")
            detail_layout = QVBoxLayout(box_detail)
            detail_layout.setContentsMargins(12, 12, 12, 12)
            self.lbl_train_detail = QLabel("尚未选中列车")
            self.lbl_train_detail.setWordWrap(True)
            self.lbl_train_detail.setMinimumHeight(88)
            detail_layout.addWidget(self.lbl_train_detail)

            box_runtime_detail = QGroupBox("Runtime detail")
            runtime_detail_layout = QVBoxLayout(box_runtime_detail)
            runtime_detail_layout.setContentsMargins(12, 12, 12, 12)
            self.lbl_runtime_detail = QLabel("—")
            self.lbl_runtime_detail.setWordWrap(True)
            runtime_detail_layout.addWidget(self.lbl_runtime_detail)
            side_layout.addWidget(box_runtime_detail)

            box_timeline = QGroupBox("Replay timeline")
            timeline_layout = QVBoxLayout(box_timeline)
            timeline_layout.setContentsMargins(12, 12, 12, 12)
            self.lbl_timeline_current = QLabel("—")
            self.lbl_timeline_range = QLabel("—")
            self.timeline_slider = QSlider(Qt.Orientation.Horizontal)
            self.timeline_slider.setMinimum(0)
            self.timeline_slider.setMaximum(100)
            self.timeline_slider.setValue(0)
            self.timeline_slider.setEnabled(False)
            self.btn_jump_selected = QPushButton("Jump to selected")
            self.btn_jump_selected.setEnabled(False)
            timeline_layout.addWidget(self.lbl_timeline_current)
            timeline_layout.addWidget(self.timeline_slider)
            timeline_layout.addWidget(self.lbl_timeline_range)
            timeline_layout.addWidget(self.btn_jump_selected)

            box_schedule = QGroupBox("Selected train schedule")
            schedule_layout = QVBoxLayout(box_schedule)
            schedule_layout.setContentsMargins(12, 12, 12, 12)
            self.schedule_table = QTableWidget(0, 4)
            self.schedule_table.setHorizontalHeaderLabels(["Station", "Arr", "Dep", "Status"])
            self.schedule_table.verticalHeader().setVisible(False)
            self.schedule_table.horizontalHeader().setStretchLastSection(True)
            self.schedule_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            self.schedule_table.setAlternatingRowColors(True)
            self.schedule_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            schedule_layout.addWidget(self.schedule_table)
            side_layout.addWidget(box_schedule)

            box_table = QGroupBox("Live train table")
            table_layout = QVBoxLayout(box_table)
            table_layout.setContentsMargins(12, 12, 12, 12)
            self.train_table = QTableWidget(0, 5)
            self.train_table.setHorizontalHeaderLabels(["Train", "KM", "Speed", "State", "Slot"])
            self.train_table.verticalHeader().setVisible(False)
            self.train_table.horizontalHeader().setStretchLastSection(True)
            self.train_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            self.train_table.setAlternatingRowColors(True)
            self.train_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            self.train_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
            self.train_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
            self.train_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.train_table.setStyleSheet("QTableWidget { selection-background-color: #dbeafe; selection-color: #0f172a; } QTableWidget::item:selected { background: #dbeafe; color: #0f172a; } QTableWidget::item:selected:active { background: #dbeafe; color: #0f172a; } QTableWidget::item:selected:!active { background: #dbeafe; color: #0f172a; }")
            table_layout.addWidget(self.train_table)
            side_layout.addWidget(box_table, 1)

            splitter.addWidget(side)

            view_wrap = QWidget()
            view_layout = QVBoxLayout(view_wrap)
            view_layout.setContentsMargins(0, 0, 0, 0)
            view_layout.setSpacing(8)
            self.world_view = QtWorldView()
            view_layout.addWidget(self.world_view, 1)
            splitter.addWidget(view_wrap)
            splitter.setSizes([380, 1180])

            self.status = QStatusBar()
            self.setStatusBar(self.status)
            self.set_status("Qt 视图版初始化中")

        def set_status(self, text: str):
            try:
                self.status.showMessage(str(text or ""))
            except Exception:
                pass

    def _qt_format_delta(delta_s: float) -> str:
        try:
            total = int(round(float(delta_s or 0.0)))
        except Exception:
            total = 0
        sign = "+" if total >= 0 else "-"
        total = abs(total)
        hh = total // 3600
        mm = (total % 3600) // 60
        ss = total % 60
        return f"{sign}{hh:02d}:{mm:02d}:{ss:02d}"

    def _qt_nearest_station_name(stations: List[StationDef], km: float) -> str:
        best_name = "Route"
        best_gap = 1e18
        for st in list(stations or []):
            try:
                gap = abs(float(getattr(st, "km", 0.0) or 0.0) - float(km))
            except Exception:
                continue
            if gap < best_gap:
                best_gap = gap
                best_name = str(getattr(st, "name", "") or getattr(st, "station_id", "") or "Route")
        return best_name

    def _qt_runtime_event_rows(runtime: QtRuntimeSessionBase, limit: int = 80) -> List[Dict[str, Any]]:
        limit = max(1, int(limit or 1))
        if hasattr(runtime, 'recent_event_rows'):
            try:
                rows = list(runtime.recent_event_rows(limit=limit) or [])
                if rows:
                    return rows[:limit]
            except Exception:
                pass
        if isinstance(runtime, QtTimetableRuntimeSession):
            clock = float(getattr(runtime, "sim_clock_s", 0.0) or 0.0)
            horizon = 1800.0
            rows: List[Dict[str, Any]] = []
            for rt in list(getattr(runtime, "_plan_runtime", []) or []):
                train_no = str(rt.get("train_no", "") or "")
                for stop in list(rt.get("stops", []) or []):
                    station_name = str(stop.get("station_name", stop.get("station", "")) or "")
                    for event_name, evt_s in (("Arrival", stop.get("arr_s")), ("Departure", stop.get("dep_s"))):
                        if evt_s is None:
                            continue
                        try:
                            evt_s = float(evt_s)
                        except Exception:
                            continue
                        delta = evt_s - clock
                        if abs(delta) > horizon:
                            continue
                        rows.append({
                            "_delta": float(delta),
                            "_clock": float(evt_s),
                            "time": runtime.format_sim_time(evt_s),
                            "train": train_no,
                            "location": station_name,
                            "event": _qt_runtime_event_name(event_name, _qt_runtime_lang(runtime)),
                            "offset": _qt_format_delta(delta),
                            "note": _qt_runtime_event_note("upcoming" if delta > 1.0 else ("current" if abs(delta) <= 1.0 else "passed"), _qt_runtime_lang(runtime)),
                        })
            if not rows:
                pool: List[Tuple[float, Dict[str, Any]]] = []
                for rt in list(getattr(runtime, "_plan_runtime", []) or []):
                    train_no = str(rt.get("train_no", "") or "")
                    for stop in list(rt.get("stops", []) or []):
                        station_name = str(stop.get("station_name", stop.get("station", "")) or "")
                        for event_name, evt_s in (("Arrival", stop.get("arr_s")), ("Departure", stop.get("dep_s"))):
                            if evt_s is None:
                                continue
                            try:
                                evt_s = float(evt_s)
                            except Exception:
                                continue
                            delta = evt_s - clock
                            row = {
                                "_delta": float(delta),
                                "_clock": float(evt_s),
                                "time": runtime.format_sim_time(evt_s),
                                "train": train_no,
                                "location": station_name,
                                "event": _qt_runtime_event_name(event_name, _qt_runtime_lang(runtime)),
                                "offset": _qt_format_delta(delta),
                                "note": _qt_runtime_event_note("timeline", _qt_runtime_lang(runtime)),
                            }
                            pool.append((abs(delta), row))
                pool.sort(key=lambda x: (x[0], x[1]["_clock"], x[1]["train"]))
                rows = [row for _, row in pool[:limit]]
            rows.sort(key=lambda r: (abs(float(r.get("_delta", 0.0) or 0.0)), float(r.get("_clock", 0.0) or 0.0), str(r.get("train", ""))))
            trimmed = rows[:limit]
            for row in trimmed:
                row.pop("_delta", None)
                row.pop("_clock", None)
            return trimmed

        active = list(runtime.iter_train_rows() or [])
        if isinstance(runtime, QtPrototypeRuntimeSession):
            rows: List[Dict[str, Any]] = []
            sim_t = float(getattr(runtime, "sim_t", 0.0) or 0.0)
            for row in active:
                km = float(row.get("km", 0.0) or 0.0)
                location = _qt_nearest_station_name(getattr(runtime, "stations", []) or [], km)
                state = str(row.get("state", "") or "RUN")
                slot = str(row.get("slot", "") or "MAIN")
                note = (f"股道={slot} · K{km:.2f}" if _qt_runtime_lang(runtime) == 'zh' else f"slot={slot} · K{km:.2f}")
                rows.append({
                    "time": runtime.format_sim_time(sim_t),
                    "train": str(row.get("name", "")),
                    "location": location,
                    "event": _qt_runtime_event_name(state.title(), _qt_runtime_lang(runtime)),
                    "offset": "+00:00:00",
                    "note": note,
                })
            return rows[:limit]

        metrics = runtime.build_metrics()
        fallback_time = runtime.format_sim_time(float(getattr(metrics, "sim_t", 0.0) or 0.0))
        rows = []
        for row in active[:limit]:
            rows.append({
                "time": fallback_time,
                "train": str(row.get("name", "")),
                "location": f"K{float(row.get('km', 0.0) or 0.0):.2f}",
                "event": _qt_runtime_event_name(str(row.get("state", "") or "RUN"), _qt_runtime_lang(runtime)),
                "offset": "+00:00:00",
                "note": (f"股道={str(row.get("slot", "") or "")}" if _qt_runtime_lang(runtime) == "zh" else str(row.get("slot", "") or "")),
            })
        return rows

    def _qt_runtime_log_rows(runtime: QtRuntimeSessionBase, limit: int = 20) -> List[Dict[str, str]]:
        limit = max(1, int(limit or 1))
        if hasattr(runtime, 'runtime_log_rows'):
            try:
                rows = list(runtime.runtime_log_rows(limit=limit) or [])
                if rows:
                    return rows[:limit]
            except Exception:
                pass
        metrics = runtime.build_metrics()
        lang = _qt_runtime_lang(runtime)
        rows: List[Dict[str, str]] = [{
            "time": runtime.format_sim_time(float(getattr(metrics, "sim_t", 0.0) or 0.0)),
            "message": _qt_runtime_log_header(str(runtime.runtime_label() or ''), bool(getattr(metrics, 'running', False)), int(getattr(metrics, 'train_count', 0) or 0), float(getattr(metrics, 'speed_factor', 1.0) or 1.0), lang),
        }]
        if isinstance(runtime, QtTimetableRuntimeSession):
            active = list(runtime.iter_train_rows() or [])
            for row in active[:6]:
                rows.append({
                    "time": runtime.format_sim_time(float(getattr(runtime, "sim_clock_s", 0.0) or 0.0)),
                    "message": (f"{row['name']} {_qt_runtime_event_name(row['state'], lang)} @ K{row['km']:.2f} · {row['speed_kmh']:.1f} km/h" if lang != "zh" else f"{row['name']} {_qt_runtime_event_name(row['state'], lang)} @ K{row['km']:.2f} · {row['speed_kmh']:.1f} km/h"),
                })
            for evt in _qt_runtime_event_rows(runtime, limit=4):
                rows.append({
                    "time": evt.get("time", "—"),
                    "message": _qt_runtime_event_log_message(str(evt.get('train', '') or ''), str(evt.get('event', '') or ''), str(evt.get('location', '') or ''), str(evt.get('offset', '') or ''), lang),
                })
        else:
            active = list(runtime.iter_train_rows() or [])
            for row in active[:8]:
                rows.append({
                    "time": runtime.format_sim_time(float(getattr(metrics, "sim_t", 0.0) or 0.0)),
                    "message": (f"{row['name']} {_qt_runtime_event_name(row['state'], lang)} · K{row['km']:.2f} · {row['slot']}" if lang != "zh" else f"{row['name']} {_qt_runtime_event_name(row['state'], lang)} · K{row['km']:.2f} · {row['slot']}"),
                })
        return rows[:limit]

    _QtPainterRendererBase = QtPainterRenderer
    _QtWorldViewBase = QtWorldView
    _QtPrototypeControllerBase = QtPrototypeController
    _QtSkeletonWindowBase = QtSkeletonWindow

    class QtPainterRenderer(_QtPainterRendererBase):
        def _train_polygon_path(self, state: TrainRenderState, camera: CameraState, is_follow_view: bool = False) -> Tuple[QPainterPath, Tuple[str, str, float]]:
            path, (fill, outline, width) = super()._train_polygon_path(state, camera, is_follow_view=is_follow_view)
            if bool(getattr(state, "is_selected", False)) and not bool(getattr(state, "is_follow_target", False)):
                outline = "#f8fafc"
                width = max(float(width), 2.8)
            if bool(getattr(state, "is_follow_target", False)):
                outline = "#ffffff"
                width = max(float(width), 3.1)
            return path, (fill, outline, width)

        def paint(self, painter: QPainter, camera: CameraState, is_follow_view: bool = False):
            self._last_camera = copy.deepcopy(camera)
            self._train_hit_paths = {}
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            rect = self.view.rect()
            painter.fillRect(rect, QColor("#f3f7fb"))
            painter.fillRect(QRectF(0.0, 0.0, float(rect.width()), float(rect.height()) * 0.28), QColor(233, 244, 255, 235))

            w = float(self.view.width())
            h = float(self.view.height())
            major_step = max(90.0, 180.0 * float(camera.view_scale))
            minor_step = major_step / 2.0
            for step, color in ((minor_step, "#edf2f7"), (major_step, "#dde6f0")):
                pen = QPen(QColor(color), 1.0)
                painter.setPen(pen)
                gx = camera.off_x % step
                while gx < w:
                    painter.drawLine(QPointF(gx, 0.0), QPointF(gx, h))
                    gx += step
                gy = camera.off_y % step
                while gy < h:
                    painter.drawLine(QPointF(0.0, gy), QPointF(w, gy))
                    gy += step

            for item in list(self.world_items or []):
                self._draw_world_item(painter, camera, item)

            draw_labels: List[Tuple[float, float, str, bool]] = []
            painter.setPen(Qt.PenStyle.NoPen)
            for state in list(self.train_states.values()):
                path, (fill, outline, width) = self._train_polygon_path(state, camera, is_follow_view=is_follow_view)
                self._train_hit_paths[int(state.canvas_id)] = path
                br = path.boundingRect()
                shadow_path = QPainterPath(path)
                shadow_path.translate(0.0, 2.0)
                painter.setBrush(QColor(15, 23, 42, 44))
                painter.drawPath(shadow_path)
                painter.setPen(QPen(self._qt_color(outline, "#334155"), float(width)))
                painter.setBrush(self._qt_color(fill, "#dc2626"))
                painter.drawPath(path)
                label = str(getattr(state, "label", "") or "")
                if label and (bool(getattr(state, "is_selected", False)) or bool(getattr(state, "is_follow_target", False)) or float(camera.view_scale) >= 0.85):
                    draw_labels.append((float(br.center().x()), float(br.top()) - 18.0, label, bool(getattr(state, "is_follow_target", False))))

            for sx, sy, label, emph in draw_labels:
                bubble = QRectF(float(sx) - 46.0, float(sy) - 12.0, 92.0, 24.0)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#0f172a") if emph else QColor(255, 255, 255, 232))
                painter.drawRoundedRect(bubble, 10.0, 10.0)
                painter.setPen(QColor("#f8fafc") if emph else QColor("#0f172a"))
                painter.setFont(QFont(self.font_name, 9, QFont.Weight.Bold))
                painter.drawText(bubble, int(Qt.AlignmentFlag.AlignCenter), label)

            top_rect = QRectF(14.0, 12.0, max(320.0, float(self.view.width()) - 28.0), 40.0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 232))
            painter.drawRoundedRect(top_rect, 12.0, 12.0)
            painter.setPen(self._qt_color("#1f2937", "#1f2937"))
            painter.setFont(QFont(self.font_name, 11, QFont.Weight.Bold))
            painter.drawText(top_rect.adjusted(14.0, 0.0, -14.0, 0.0), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), str(self.time_text or ""))

            hint_rect = QRectF(max(14.0, float(self.view.width()) - 292.0), max(58.0, float(self.view.height()) - 52.0), 278.0, 30.0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, 220))
            painter.drawRoundedRect(hint_rect, 10.0, 10.0)
            painter.setPen(QColor("#475569"))
            painter.setFont(QFont(self.font_name, 9))
            hint_text = "L-click select · double-click follow · wheel zoom · RMB/MMB pan"
            painter.drawText(hint_rect.adjusted(12.0, 0.0, -12.0, 0.0), int(Qt.AlignmentFlag.AlignCenter), hint_text)

            # scale bar: 1 km
            bar_world = 1.0
            if float(camera.view_scale) <= 0.45:
                bar_world = 2.0
            bar_px = bar_world * 70.0 * float(camera.view_scale)
            bar_x = 24.0
            bar_y = max(74.0, float(self.view.height()) - 34.0)
            painter.setPen(QPen(QColor("#1e293b"), 2.2))
            painter.drawLine(QPointF(bar_x, bar_y), QPointF(bar_x + bar_px, bar_y))
            painter.drawLine(QPointF(bar_x, bar_y - 5.0), QPointF(bar_x, bar_y + 5.0))
            painter.drawLine(QPointF(bar_x + bar_px, bar_y - 5.0), QPointF(bar_x + bar_px, bar_y + 5.0))
            painter.setFont(QFont(self.font_name, 9, QFont.Weight.Bold))
            painter.drawText(QRectF(bar_x, bar_y - 22.0, max(60.0, bar_px), 18.0), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), f"{bar_world:.0f} km")


    class QtWorldView(_QtWorldViewBase):
        def mouseDoubleClickEvent(self, event):
            if self.controller is None:
                return
            if event.button() == Qt.MouseButton.LeftButton:
                hit = self.controller.hit_test(event.position().x(), event.position().y())
                if hit.kind == "train":
                    self.controller.select_train_by_hit(hit, enter_follow=True)
                    self.update()
                    return
                self.controller.refit_world()
                self.update()
                return
            super().mouseDoubleClickEvent(event)

        def mousePressEvent(self, event):
            if self.controller is None:
                return
            if event.button() == Qt.MouseButton.LeftButton:
                hit = self.controller.hit_test(event.position().x(), event.position().y())
                if hit.kind == "train":
                    self.controller.select_train_by_hit(hit, enter_follow=False)
                    self.update()
                    return
                self.controller.clear_selection(announce=False)
                self._left_press_point = event.position().toPoint()
                self.update()
                return
            super().mousePressEvent(event)

    class QtPrototypeController(_QtPrototypeControllerBase):
        def _sync_runtime_toolbar_state(self):
            super()._sync_runtime_toolbar_state()
            can_seek = bool(self.runtime.can_seek())
            for btn in [
                getattr(self.window, "btn_seek_start", None),
                getattr(self.window, "btn_seek_back", None),
                getattr(self.window, "btn_seek_forward", None),
                getattr(self.window, "btn_seek_end", None),
            ]:
                if btn is not None:
                    btn.setEnabled(can_seek)
            if hasattr(self.window, "lbl_runtime_hint"):
                label = str(self.runtime.runtime_label() or "")
                if can_seek:
                    hint = "可加载 Excel，并支持时间轴 seek / 事件检查。"
                elif "Engine" in label or "bridge" in label.lower():
                    hint = "真实引擎桥接：可加载时刻表并直接运行仿真。"
                else:
                    hint = "内置 prototype session，适合检查视图与交互。"
                self.window.lbl_runtime_hint.setText(hint)

        def render(self):
            scene = self.runtime.build_scene(follow_mode=self.follow_mode, follow_train_id=self.follow_train_id)
            for st in list(scene.train_items or []):
                ref = self.runtime.get_train_ref(st.canvas_id) or {}
                setattr(st, "is_selected", bool(self.selected_train_id is not None and int(st.canvas_id) == int(self.selected_train_id)))
                setattr(st, "label", str(ref.get("name", "") or st.canvas_id))
            self.renderer.render_scene(scene, self.camera, is_follow_view=self.follow_mode)
            self.window.world_view.update()

        def select_train_by_hit(self, hit: HitResult, enter_follow: bool = False):
            if hit.kind != "train" or hit.canvas_id is None:
                self.clear_selection(announce=False)
                return
            self.select_train(int(hit.canvas_id), enter_follow=enter_follow)

        def clear_selection(self, announce: bool = True):
            changed = self.selected_train_id is not None or (self.follow_mode and self.follow_train_id is not None)
            self.selected_train_id = None
            if not self.window.chk_auto_follow.isChecked():
                self.follow_mode = False
                self.follow_train_id = None
            self.refresh_ui_from_runtime(force_table=True)
            self.render()
            if announce and changed:
                self.window.set_status("已取消列车选中")

        def _seek_to(self, target_t: float, status_text: str):
            if not self.runtime.can_seek():
                self.window.set_status("当前运行时不支持时间轴 seek")
                return
            self.runtime.seek_to(float(target_t))
            if self.follow_mode and self.follow_train_id is not None:
                self._apply_follow_camera()
            self.refresh_ui_from_runtime(force_table=True)
            self.render()
            self.window.set_status(status_text)

        def on_seek_start(self):
            t0, _ = self.runtime.time_bounds()
            self._seek_to(float(t0), "已跳到回放起点")

        def on_seek_end(self):
            _, t1 = self.runtime.time_bounds()
            self._seek_to(float(t1), "已跳到回放终点")

        def on_seek_step(self, delta_s: float):
            metrics = self.runtime.build_metrics(self.selected_train_id)
            self._seek_to(float(getattr(metrics, "sim_t", 0.0) or 0.0) + float(delta_s), f"时间轴已跳转 {int(delta_s):+d}s")

        def refresh_ui_from_runtime(self, force_table: bool = False):
            super().refresh_ui_from_runtime(force_table=force_table)
            metrics = self.runtime.build_metrics(self.selected_train_id)
            ref = self.runtime.get_train_ref(self.selected_train_id) if self.selected_train_id is not None else None
            if ref:
                target_clock = ref.get("target_clock_s")
                lang = 'zh' if str(getattr(self.window, 'qt_lang_code', 'en')) == 'zh' else 'en'
                if lang == 'zh':
                    detail = (
                        f"车次：{ref.get('name', '')}\n"
                        f"位置：K{float(ref.get('km', 0.0) or 0.0):.2f}\n"
                        f"速度：{float(ref.get('speed_kmh', 0.0) or 0.0):.1f} km/h\n"
                        f"状态：{ref.get('state', '—')} · {ref.get('slot', 'MAIN')}\n"
                        f"下一站：{ref.get('next_station', '—')}\n"
                        f"目标时刻：{self.runtime.format_sim_time(float(target_clock)) if target_clock is not None else '—'}"
                    )
                else:
                    detail = (
                        f"Train: {ref.get('name', '')}\n"
                        f"Position: K{float(ref.get('km', 0.0) or 0.0):.2f}\n"
                        f"Speed: {float(ref.get('speed_kmh', 0.0) or 0.0):.1f} km/h\n"
                        f"State: {ref.get('state', '—')} · {ref.get('slot', 'MAIN')}\n"
                        f"Next: {ref.get('next_station', '—')}\n"
                        f"Target time: {self.runtime.format_sim_time(float(target_clock)) if target_clock is not None else '—'}"
                    )
            else:
                detail = "尚未选中列车" if str(getattr(self.window, 'qt_lang_code', 'en')) == 'zh' else "No train selected"
            self.window.lbl_train_detail.setText(detail)
            self.window.btn_start.setEnabled(not bool(metrics.running))
            self.window.btn_pause.setEnabled(bool(metrics.running))
            self.window.btn_follow.setEnabled(self.selected_train_id is not None)
            self.window.btn_jump_selected.setEnabled(bool(self.runtime.can_seek() and self.selected_train_id is not None))
            if hasattr(self.window, "btn_clear_selection"):
                self.window.btn_clear_selection.setEnabled(self.selected_train_id is not None)
            if hasattr(self.window, "lbl_event_summary"):
                evt_n = len(_qt_runtime_event_rows(self.runtime, limit=18))
                tr = getattr(self.window, 'qt_tr', None)
                if callable(tr):
                    self.window.lbl_event_summary.setText(tr('nearby_events', n=evt_n))
                else:
                    tr = getattr(self.window, 'qt_tr', None)
                    if callable(tr):
                        self.window.lbl_event_summary.setText(tr('nearby_events', n=evt_n))
                    else:
                        self.window.lbl_event_summary.setText(f"nearby events: {evt_n}")
            self._refresh_event_table()
            self._refresh_log_table()

        def _refresh_timeline_controls(self, metrics: QtRuntimeMetrics):
            super()._refresh_timeline_controls(metrics)
            can_seek = bool(self.runtime.can_seek())
            for btn in [
                getattr(self.window, "btn_seek_start", None),
                getattr(self.window, "btn_seek_back", None),
                getattr(self.window, "btn_seek_forward", None),
                getattr(self.window, "btn_seek_end", None),
            ]:
                if btn is not None:
                    btn.setEnabled(can_seek)
            if hasattr(self.window, "timeline_slider"):
                try:
                    self.window.timeline_slider.setPageStep(60)
                    self.window.timeline_slider.setSingleStep(10)
                except Exception:
                    pass

        def _refresh_schedule_table(self):
            rows = self.runtime.selected_train_schedule_rows(self.selected_train_id)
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
                values = [
                    str(row.get("station", "")),
                    str(row.get("arr", "—")),
                    str(row.get("dep", "—")),
                    str(row.get("status", "")),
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
                        bg, fg = status_colors.get(str(value), ("#ffffff", "#0f172a"))
                        item.setBackground(QColor(bg))
                        item.setForeground(QColor(fg))
            table.resizeRowsToContents()

        def _refresh_event_table(self):
            table = self.window.event_table
            rows = _qt_runtime_event_rows(self.runtime, limit=80)
            table.setRowCount(len(rows))
            for r, row in enumerate(rows):
                values = [
                    str(row.get("time", "")),
                    str(row.get("train", "")),
                    str(row.get("location", "")),
                    str(row.get("event", "")),
                    str(row.get("offset", "")),
                    str(row.get("note", "")),
                ]
                for c, value in enumerate(values):
                    item = table.item(r, c)
                    if item is None:
                        item = QTableWidgetItem()
                        table.setItem(r, c, item)
                    item.setText(value)
                    item.setBackground(QColor("#ffffff"))
                    item.setForeground(QColor("#0f172a"))
                    if c == 4:
                        if value.startswith("-"):
                            item.setBackground(QColor("#ecfdf5"))
                            item.setForeground(QColor("#166534"))
                        elif value.startswith("+"):
                            item.setBackground(QColor("#eff6ff"))
                            item.setForeground(QColor("#1d4ed8"))
            table.resizeRowsToContents()

        def _refresh_log_table(self):
            table = self.window.log_table
            rows = _qt_runtime_log_rows(self.runtime, limit=18)
            table.setRowCount(len(rows))
            for r, row in enumerate(rows):
                for c, key in enumerate(("time", "message")):
                    item = table.item(r, c)
                    if item is None:
                        item = QTableWidgetItem()
                        table.setItem(r, c, item)
                    item.setText(str(row.get(key, "")))
                    item.setBackground(QColor("#ffffff"))
                    item.setForeground(QColor("#0f172a"))
            table.resizeRowsToContents()

    class QtSkeletonWindow(_QtSkeletonWindowBase):
        def __init__(self, initial_qt_timetable: Optional[str] = None):
            QMainWindow.__init__(self)
            self.initial_qt_timetable = initial_qt_timetable
            self.setWindowTitle(f"Lightweight Mainline Rail Simulation {APP_VERSION} - Qt Main Host")
            self.resize(1680, 980)
            self._build_ui()
            self.controller = QtPrototypeController(self, initial_qt_timetable=self.initial_qt_timetable)
            self.btn_start.clicked.connect(lambda: self.controller.set_running(True))
            self.btn_pause.clicked.connect(lambda: self.controller.set_running(False))
            self.btn_reset.clicked.connect(self.controller.reset_demo)
            self.btn_global.clicked.connect(self.controller.set_global_view)
            self.btn_follow.clicked.connect(self.controller.follow_selected)
            self.btn_refit.clicked.connect(self.controller.refit_world)
            self.btn_clear_selection.clicked.connect(lambda: self.controller.clear_selection(announce=True))
            self.btn_seek_start.clicked.connect(self.controller.on_seek_start)
            self.btn_seek_back.clicked.connect(lambda: self.controller.on_seek_step(-60.0))
            self.btn_seek_forward.clicked.connect(lambda: self.controller.on_seek_step(60.0))
            self.btn_seek_end.clicked.connect(self.controller.on_seek_end)
            self.line_combo.currentTextChanged.connect(self.controller.on_line_preset_changed)
            self.speed_combo.currentTextChanged.connect(self.controller.on_speed_changed)
            self.runtime_combo.currentTextChanged.connect(self.controller.on_runtime_mode_changed)
            self.btn_load_timetable.clicked.connect(self.controller.load_timetable_dialog)
            self.train_table.itemSelectionChanged.connect(self.controller.on_train_table_selection_changed)
            self.chk_auto_follow.toggled.connect(self.controller.on_auto_follow_changed)
            self.timeline_slider.valueChanged.connect(self.controller.on_timeline_slider_changed)
            self.btn_jump_selected.clicked.connect(self.controller.on_jump_to_selected)

        def _build_ui(self):
            toolbar = QToolBar("Main")
            toolbar.setMovable(False)
            self.addToolBar(toolbar)

            self.btn_start = QPushButton("Run")
            self.btn_pause = QPushButton("Pause")
            self.btn_reset = QPushButton("Reset")
            self.btn_global = QPushButton("Global")
            self.btn_follow = QPushButton("Follow selected")
            self.btn_refit = QPushButton("Refit")
            self.btn_clear_selection = QPushButton("Clear selected")
            self.line_combo = QComboBox()
            self.line_combo.addItems(list(LINE_PRESET_PRESETS.keys()))
            self.speed_combo = QComboBox()
            self.speed_combo.addItems(["0.5x", "1x", "2x", "4x", "8x"])
            self.speed_combo.setCurrentText("1x")
            self.runtime_combo = QComboBox()
            self.runtime_combo.addItems(["Engine native", "Timetable replay", "Prototype"])
            self.runtime_combo.setCurrentText("Engine native")
            self.btn_load_timetable = QPushButton("Load timetable")

            toolbar.addWidget(QLabel("Runtime:"))
            toolbar.addWidget(self.runtime_combo)
            toolbar.addSeparator()
            toolbar.addWidget(QLabel("Line:"))
            toolbar.addWidget(self.line_combo)
            toolbar.addSeparator()
            toolbar.addWidget(self.btn_load_timetable)
            toolbar.addSeparator()
            toolbar.addWidget(QLabel("Speed:"))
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

            info_action = QAction("About Qt view stage", self)
            info_action.triggered.connect(
                lambda: self.set_status("Qt 真实引擎原生版：Qt 已可加载真实时刻表并直接驱动引擎。")
            )
            toolbar.addAction(info_action)

            central = QWidget()
            self.setCentralWidget(central)
            root_layout = QVBoxLayout(central)
            root_layout.setContentsMargins(10, 10, 10, 10)
            root_layout.setSpacing(10)

            banner = QFrame()
            banner.setFrameShape(QFrame.Shape.StyledPanel)
            banner.setStyleSheet("QFrame { background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 10px; }")
            banner_layout = QHBoxLayout(banner)
            banner_layout.setContentsMargins(14, 10, 14, 10)
            banner_layout.addWidget(QLabel("Qt 真实引擎原生版：Qt 已直接接入 HeadlessPanoramaBackend / 引擎核心，Timetable replay / Prototype 主要用于对照与诊断。"), 1)
            root_layout.addWidget(banner)

            splitter = QSplitter()
            splitter.setChildrenCollapsible(False)
            root_layout.addWidget(splitter, 1)

            side = QWidget()
            side_layout = QVBoxLayout(side)
            side_layout.setContentsMargins(0, 0, 0, 0)
            side_layout.setSpacing(10)

            box_runtime = QGroupBox("Runtime overview")
            grid = QGridLayout(box_runtime)
            grid.setContentsMargins(12, 12, 12, 12)
            grid.setHorizontalSpacing(14)
            grid.setVerticalSpacing(8)
            labels = [
                ("Mode", "lbl_mode_value"),
                ("Runtime", "lbl_runtime_value"),
                ("Running", "lbl_running_value"),
                ("Speed", "lbl_speed_value"),
                ("Sim time", "lbl_time_value"),
                ("Trains", "lbl_train_count_value"),
                ("Line", "lbl_line_value"),
                ("Dataset", "lbl_dataset_value"),
                ("Selected", "lbl_selected_value"),
            ]
            for i, (title, attr) in enumerate(labels):
                r = i // 2
                c = (i % 2) * 2
                grid.addWidget(QLabel(title), r, c)
                value_label = self._make_value_label()
                setattr(self, attr, value_label)
                grid.addWidget(value_label, r, c + 1)

            box_actions = QGroupBox("View options")
            actions_layout = QVBoxLayout(box_actions)
            actions_layout.setContentsMargins(12, 12, 12, 12)
            actions_layout.setSpacing(8)
            self.chk_auto_follow = QCheckBox("Auto follow selected train")
            self.chk_auto_follow.setChecked(False)
            self.lbl_runtime_hint = QLabel("当前为内置 prototype session")
            self.lbl_runtime_hint.setWordWrap(True)
            actions_layout.addWidget(self.chk_auto_follow)
            actions_layout.addWidget(self.lbl_runtime_hint)
            actions_layout.addWidget(QLabel("交互：左键选车，双击进入跟踪；空白左键取消选中；双击空白重适配；滚轮缩放；右键/中键拖动画布。"))

            box_detail = QGroupBox("Selected train")
            detail_layout = QVBoxLayout(box_detail)
            detail_layout.setContentsMargins(12, 12, 12, 12)
            self.lbl_train_detail = QLabel("尚未选中列车")
            self.lbl_train_detail.setWordWrap(True)
            self.lbl_train_detail.setMinimumHeight(118)
            detail_layout.addWidget(self.lbl_train_detail)

            box_runtime_detail = QGroupBox("Runtime detail")
            runtime_detail_layout = QVBoxLayout(box_runtime_detail)
            runtime_detail_layout.setContentsMargins(12, 12, 12, 12)
            self.lbl_runtime_detail = QLabel("—")
            self.lbl_runtime_detail.setWordWrap(True)
            runtime_detail_layout.addWidget(self.lbl_runtime_detail)

            box_timeline = QGroupBox("Replay timeline")
            timeline_layout = QVBoxLayout(box_timeline)
            timeline_layout.setContentsMargins(12, 12, 12, 12)
            timeline_layout.setSpacing(8)
            self.lbl_timeline_current = QLabel("—")
            self.lbl_timeline_range = QLabel("—")
            self.timeline_slider = QSlider(Qt.Orientation.Horizontal)
            self.timeline_slider.setMinimum(0)
            self.timeline_slider.setMaximum(100)
            self.timeline_slider.setValue(0)
            self.timeline_slider.setEnabled(False)
            seek_row = QHBoxLayout()
            self.btn_seek_start = QPushButton("|<")
            self.btn_seek_back = QPushButton("-60s")
            self.btn_seek_forward = QPushButton("+60s")
            self.btn_seek_end = QPushButton(">|")
            self.btn_jump_selected = QPushButton("Jump to selected")
            for btn in (self.btn_seek_start, self.btn_seek_back, self.btn_seek_forward, self.btn_seek_end, self.btn_jump_selected):
                seek_row.addWidget(btn)
            timeline_layout.addWidget(self.lbl_timeline_current)
            timeline_layout.addWidget(self.timeline_slider)
            timeline_layout.addLayout(seek_row)
            timeline_layout.addWidget(self.lbl_timeline_range)

            side_splitter = QSplitter(Qt.Orientation.Vertical)
            side_splitter.setChildrenCollapsible(False)

            top_panel = QWidget()
            top_layout = QVBoxLayout(top_panel)
            top_layout.setContentsMargins(0, 0, 0, 0)
            top_layout.setSpacing(10)
            top_layout.addWidget(box_runtime)
            top_layout.addWidget(box_actions)
            top_layout.addWidget(box_detail)
            top_layout.addWidget(box_runtime_detail)
            top_layout.addWidget(box_timeline)
            top_layout.addStretch(1)
            side_splitter.addWidget(top_panel)

            box_schedule = QGroupBox("Selected train schedule")
            schedule_layout = QVBoxLayout(box_schedule)
            schedule_layout.setContentsMargins(12, 12, 12, 12)
            self.schedule_table = QTableWidget(0, 4)
            self.schedule_table.setHorizontalHeaderLabels(["Station", "Arr", "Dep", "Status"])
            self.schedule_table.verticalHeader().setVisible(False)
            self.schedule_table.horizontalHeader().setStretchLastSection(True)
            self.schedule_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            self.schedule_table.setAlternatingRowColors(True)
            self.schedule_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            schedule_layout.addWidget(self.schedule_table)
            side_splitter.addWidget(box_schedule)

            box_table = QGroupBox("Live train table")
            table_layout = QVBoxLayout(box_table)
            table_layout.setContentsMargins(12, 12, 12, 12)
            self.train_table = QTableWidget(0, 5)
            self.train_table.setHorizontalHeaderLabels(["Train", "KM", "Speed", "State", "Slot"])
            self.train_table.verticalHeader().setVisible(False)
            self.train_table.horizontalHeader().setStretchLastSection(True)
            self.train_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            self.train_table.setAlternatingRowColors(True)
            self.train_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            self.train_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
            self.train_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
            self.train_table.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.train_table.setStyleSheet("QTableWidget { selection-background-color: #dbeafe; selection-color: #0f172a; } QTableWidget::item:selected { background: #dbeafe; color: #0f172a; } QTableWidget::item:selected:active { background: #dbeafe; color: #0f172a; } QTableWidget::item:selected:!active { background: #dbeafe; color: #0f172a; }")
            table_layout.addWidget(self.train_table)
            side_splitter.addWidget(box_table)
            side_splitter.setSizes([380, 230, 250])

            side_layout.addWidget(side_splitter, 1)
            splitter.addWidget(side)

            right_splitter = QSplitter(Qt.Orientation.Vertical)
            right_splitter.setChildrenCollapsible(False)

            view_wrap = QWidget()
            view_layout = QVBoxLayout(view_wrap)
            view_layout.setContentsMargins(0, 0, 0, 0)
            view_layout.setSpacing(8)
            self.world_view = QtWorldView()
            view_layout.addWidget(self.world_view, 1)
            right_splitter.addWidget(view_wrap)

            lower_wrap = QWidget()
            lower_layout = QHBoxLayout(lower_wrap)
            lower_layout.setContentsMargins(0, 0, 0, 0)
            lower_layout.setSpacing(10)

            box_events = QGroupBox("Recent station / run events")
            self.gb_recent_events = box_events
            events_layout = QVBoxLayout(box_events)
            events_layout.setContentsMargins(12, 12, 12, 12)
            header_row = QHBoxLayout()
            self.lbl_current_window_title = QLabel("Current window")
            header_row.addWidget(self.lbl_current_window_title)
            self.lbl_event_summary = QLabel("nearby events: 0")
            self.lbl_event_summary.setStyleSheet("font-weight: 600; color: #1d4ed8;")
            header_row.addStretch(1)
            header_row.addWidget(self.lbl_event_summary)
            events_layout.addLayout(header_row)
            self.event_table = QTableWidget(0, 6)
            self.event_table.setHorizontalHeaderLabels(["Time", "Train", "Location", "Event", "Offset", "Note"])
            self.event_table.verticalHeader().setVisible(False)
            self.event_table.horizontalHeader().setStretchLastSection(True)
            self.event_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            self.event_table.setAlternatingRowColors(True)
            self.event_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            events_layout.addWidget(self.event_table)
            lower_layout.addWidget(box_events, 3)

            box_log = QGroupBox("Runtime log")
            self.gb_runtime_log = box_log
            log_layout = QVBoxLayout(box_log)
            log_layout.setContentsMargins(12, 12, 12, 12)
            self.log_table = QTableWidget(0, 2)
            self.log_table.setHorizontalHeaderLabels(["Time", "Message"])
            self.log_table.verticalHeader().setVisible(False)
            self.log_table.horizontalHeader().setStretchLastSection(True)
            self.log_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            self.log_table.setAlternatingRowColors(True)
            self.log_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            log_layout.addWidget(self.log_table)
            lower_layout.addWidget(box_log, 2)

            right_splitter.addWidget(lower_wrap)
            right_splitter.setSizes([660, 260])

            splitter.addWidget(right_splitter)
            splitter.setSizes([420, 1220])

            self.status = QStatusBar()
            self.setStatusBar(self.status)
            self.set_status("Qt 真实引擎原生版初始化中")

    def _qt_runtime_basic_control_options_base(self) -> Dict[str, List[str]]:
        return {
            'railway_profile': [],
            'speed_profile': [],
            'tsr': [],
            'dwell': [],
            'recovery_policy': [],
            'paper_variant': [],
        }

    def _qt_runtime_basic_control_state_base(self) -> Dict[str, str]:
        return {
            'railway_profile': '',
            'speed_profile': '',
            'tsr': '',
            'dwell': '',
            'recovery_policy': '',
            'paper_variant': '',
        }

    def _qt_runtime_apply_basic_control_state_base(self, state: Dict[str, str]) -> Tuple[bool, str]:
        return False, '当前运行时不支持基础控制台参数应用。'

    def _qt_runtime_config_summary_text_base(self) -> str:
        return self.runtime_subtitle() or self.runtime_label()

    QtRuntimeSessionBase.basic_control_options = _qt_runtime_basic_control_options_base
    QtRuntimeSessionBase.basic_control_state = _qt_runtime_basic_control_state_base
    QtRuntimeSessionBase.apply_basic_control_state = _qt_runtime_apply_basic_control_state_base
    QtRuntimeSessionBase.config_summary_text = _qt_runtime_config_summary_text_base

    def _qt_proto_basic_control_options(self) -> Dict[str, List[str]]:
        return {
            'railway_profile': [],
            'speed_profile': [],
            'tsr': [],
            'dwell': [],
            'recovery_policy': [],
            'paper_variant': [],
        }

    def _qt_proto_basic_control_state(self) -> Dict[str, str]:
        return {
            'railway_profile': '',
            'speed_profile': '',
            'tsr': '',
            'dwell': '',
            'recovery_policy': '',
            'paper_variant': '',
        }

    QtPrototypeRuntimeSession.basic_control_options = _qt_proto_basic_control_options
    QtPrototypeRuntimeSession.basic_control_state = _qt_proto_basic_control_state
    QtTimetableRuntimeSession.basic_control_options = _qt_proto_basic_control_options
    QtTimetableRuntimeSession.basic_control_state = _qt_proto_basic_control_state

    def _qt_engine_basic_control_options(self) -> Dict[str, List[str]]:
        ui = self.ui
        return {
            'railway_profile': list(getattr(ui, '_profile_disp_list', []) or []),
            'speed_profile': list(getattr(ui, '_sp_disp_list', []) or []),
            'tsr': list(getattr(ui, '_tsr_disp_list', []) or []),
            'dwell': list(getattr(ui, '_dwell_disp_list', []) or []),
            'recovery_policy': list(getattr(ui, '_rp_disp_list', []) or []),
            'paper_variant': list(getattr(ui, '_variant_disp_list', []) or []),
        }

    def _qt_engine_basic_control_state(self) -> Dict[str, str]:
        ui = self.ui
        return {
            'railway_profile': str(getattr(getattr(ui, 'railway_profile_var', None), 'get', lambda: '')() or ''),
            'speed_profile': str(getattr(getattr(ui, 'speed_profile_var', None), 'get', lambda: '')() or ''),
            'tsr': str(getattr(getattr(ui, 'tsr_var', None), 'get', lambda: '')() or ''),
            'dwell': str(getattr(getattr(ui, 'dwell_var', None), 'get', lambda: '')() or ''),
            'recovery_policy': str(getattr(getattr(ui, 'recovery_policy_disp_var', None), 'get', lambda: '')() or ''),
            'paper_variant': str(getattr(getattr(ui, 'paper_variant_disp_var', None), 'get', lambda: '')() or ''),
        }

    def _qt_engine_apply_basic_control_state(self, state: Dict[str, str]) -> Tuple[bool, str]:
        ui = self.ui
        try:
            options = self.basic_control_options()
            current = self.basic_control_state()
            updates = {}
            for key in ('railway_profile', 'speed_profile', 'tsr', 'dwell', 'recovery_policy', 'paper_variant'):
                val = str((state or {}).get(key, '') or '').strip()
                if not val:
                    continue
                allowed = list(options.get(key, []) or [])
                if allowed and val not in allowed:
                    continue
                updates[key] = val

            if not updates:
                return True, '基础控制台配置无变化。'

            if 'railway_profile' in updates and updates['railway_profile'] != current.get('railway_profile', ''):
                if hasattr(ui, 'railway_profile_var'):
                    ui.railway_profile_var.set(updates['railway_profile'])
                try:
                    ui.on_railway_profile_changed()
                except Exception:
                    pass
            if 'paper_variant' in updates and updates['paper_variant'] != current.get('paper_variant', ''):
                if hasattr(ui, 'paper_variant_disp_var'):
                    ui.paper_variant_disp_var.set(updates['paper_variant'])
                try:
                    ui.on_paper_variant_changed()
                except Exception:
                    pass
            if 'recovery_policy' in updates and updates['recovery_policy'] != current.get('recovery_policy', ''):
                if hasattr(ui, 'recovery_policy_disp_var'):
                    ui.recovery_policy_disp_var.set(updates['recovery_policy'])
                try:
                    ui.on_recovery_policy_changed()
                except Exception:
                    pass
            if 'speed_profile' in updates and hasattr(ui, 'speed_profile_var'):
                ui.speed_profile_var.set(updates['speed_profile'])
            if 'tsr' in updates and hasattr(ui, 'tsr_var'):
                ui.tsr_var.set(updates['tsr'])
            if 'dwell' in updates and hasattr(ui, 'dwell_var'):
                ui.dwell_var.set(updates['dwell'])

            try:
                ui._apply_restriction_presets()
            except Exception:
                pass
            try:
                ui._update_restriction_summary()
            except Exception:
                pass
            try:
                ui._update_scenario_definition_summary()
            except Exception:
                pass
            try:
                ui._refresh_sim_architecture_snapshots()
            except Exception:
                pass
            # Do not reset the whole simulation for pure strategy hot-switches.
            # Recovery policy changes (Dispatcher decision <-> Auto/No recover) only affect
            # future decisions and should be applied in-place during a timetable run.
            reset_required_keys = {"railway_profile", "speed_profile", "tsr", "dwell"}
            changed_keys = {k for k in updates.keys() if updates.get(k) != current.get(k, "")}
            reset_required = bool(changed_keys & reset_required_keys)
            if reset_required:
                try:
                    self.reset_runtime()
                except Exception:
                    pass

            parts = []
            label_map = {
                'railway_profile': '线路类型',
                'speed_profile': '限速方案',
                'tsr': 'TSR',
                'dwell': '停站扰动',
                'recovery_policy': '晚点处置',
                'paper_variant': '越行策略',
            }
            for key in ('railway_profile', 'speed_profile', 'tsr', 'dwell', 'recovery_policy', 'paper_variant'):
                if key in updates and updates.get(key) != current.get(key, ''):
                    parts.append(f"{label_map.get(key, key)}={updates.get(key)}")
            msg = '已应用基础控制台配置'
            if parts:
                msg += '：' + '；'.join(parts)
            if changed_keys and not reset_required:
                msg += '（已热切换，未重置仿真）'
            elif reset_required:
                msg += '（相关基础场景参数变化，已重置仿真）'
            return True, msg
        except Exception as exc:
            return False, f'应用基础控制台配置失败：{exc}'

    def _qt_engine_config_summary_text(self) -> str:
        ui = self.ui
        lines = [str(self.runtime_subtitle() or self.runtime_label())]
        try:
            restrict = str(getattr(getattr(ui, 'lbl_restrict_summary', None), 'cget', lambda _k: '')('text') or '').strip()
        except Exception:
            restrict = ''
        try:
            scenario = str(getattr(getattr(ui, 'lbl_scenario_definition_summary', None), 'cget', lambda _k: '')('text') or '').strip()
        except Exception:
            scenario = ''
        state = self.basic_control_state()
        extras = []
        if state.get('railway_profile'):
            extras.append(f"类型：{state['railway_profile']}")
        if state.get('recovery_policy'):
            extras.append(f"处置：{state['recovery_policy']}")
        if state.get('paper_variant'):
            extras.append(f"策略：{state['paper_variant']}")
        if extras:
            lines.append(' | '.join(extras))
        if restrict:
            lines.append(restrict)
        if scenario:
            lines.append(scenario)
        return '\n'.join([ln for ln in lines if str(ln).strip()])

    QtEngineRuntimeSession.basic_control_options = _qt_engine_basic_control_options
    QtEngineRuntimeSession.basic_control_state = _qt_engine_basic_control_state
    QtEngineRuntimeSession.apply_basic_control_state = _qt_engine_apply_basic_control_state
    QtEngineRuntimeSession.config_summary_text = _qt_engine_config_summary_text

    _qt_old_controller_init = QtPrototypeController.__init__
    _qt_old_switch_runtime = QtPrototypeController._switch_runtime
    _qt_old_refresh_ui = QtPrototypeController.refresh_ui_from_runtime
    _qt_old_on_line_changed = QtPrototypeController.on_line_preset_changed
    _qt_old_set_speed_factor = QtPrototypeController.set_speed_factor

    def _qt_controller_recent_message(self, text: str):
        msg = str(text or '').strip()
        if not msg:
            return
        self._recent_messages = [msg] + list(getattr(self, '_recent_messages', []) or [])[:9]
        if hasattr(self.window, 'lbl_message_center'):
            self.window.lbl_message_center.setText('\n'.join(list(getattr(self, '_recent_messages', []) or [])[:4]))

    def _qt_controller_set_combo_items(self, combo, values: List[str], current: str):
        if combo is None:
            return
        vals = [str(v) for v in (values or []) if str(v).strip()]
        old_block = combo.blockSignals(True)
        try:
            combo.clear()
            combo.addItems(vals)
            if current and current in vals:
                combo.setCurrentText(str(current))
            elif vals:
                combo.setCurrentIndex(0)
            combo.setEnabled(bool(vals))
        finally:
            combo.blockSignals(old_block)

    def _qt_controller_collect_basic_control_state(self) -> Dict[str, str]:
        return {
            'railway_profile': str(getattr(self.window.basic_profile_combo, 'currentText', lambda: '')() or ''),
            'speed_profile': str(getattr(self.window.basic_speed_profile_combo, 'currentText', lambda: '')() or ''),
            'tsr': str(getattr(self.window.basic_tsr_combo, 'currentText', lambda: '')() or ''),
            'dwell': str(getattr(self.window.basic_dwell_combo, 'currentText', lambda: '')() or ''),
            'recovery_policy': str(getattr(self.window.basic_recovery_combo, 'currentText', lambda: '')() or ''),
            'paper_variant': str(getattr(self.window.basic_variant_combo, 'currentText', lambda: '')() or ''),
        }

    def _qt_controller_sync_runtime_language_to_backend(self):
        lang = 'zh' if str(getattr(self.window, 'qt_lang_code', 'en')) == 'zh' else 'en'
        runtime = getattr(self, 'runtime', None)
        ui = getattr(runtime, 'ui', None) if runtime is not None else None
        if ui is None or not hasattr(ui, 'set_language'):
            return
        try:
            cur = 'zh' if str(getattr(ui, 'lang_code', 'en')) == 'zh' else 'en'
        except Exception:
            cur = 'en'
        if cur == lang:
            return
        try:
            ui.set_language(lang)
        except Exception:
            pass

    def _qt_controller_sync_basic_controls_from_runtime(self):
        try:
            self._sync_runtime_language_to_backend()
        except Exception:
            pass
        options = self.runtime.basic_control_options() if hasattr(self.runtime, 'basic_control_options') else {}
        state = self.runtime.basic_control_state() if hasattr(self.runtime, 'basic_control_state') else {}
        self._set_combo_items(self.window.basic_profile_combo, options.get('railway_profile', []), state.get('railway_profile', ''))
        self._set_combo_items(self.window.basic_speed_profile_combo, options.get('speed_profile', []), state.get('speed_profile', ''))
        self._set_combo_items(self.window.basic_tsr_combo, options.get('tsr', []), state.get('tsr', ''))
        self._set_combo_items(self.window.basic_dwell_combo, options.get('dwell', []), state.get('dwell', ''))
        self._set_combo_items(self.window.basic_recovery_combo, options.get('recovery_policy', []), state.get('recovery_policy', ''))
        self._set_combo_items(self.window.basic_variant_combo, options.get('paper_variant', []), state.get('paper_variant', ''))
        self._refresh_basic_config_summary()

    def _qt_controller_refresh_basic_config_summary(self):
        summary = ''
        try:
            summary = str(self.runtime.config_summary_text() or '').strip()
        except Exception:
            summary = ''
        if not summary:
            try:
                lang = _qt_final_lang(self.window)
            except Exception:
                lang = 'zh' if str(getattr(self.window, 'qt_lang_code', 'en')) == 'zh' else 'en'
            summary = '当前运行时未提供基础配置摘要。' if lang == 'zh' else 'No basic-config summary available for the current runtime.'
        self.window.lbl_config_summary.setText(summary)

    def _qt_controller_apply_basic_controls(self):
        payload = self._collect_basic_control_state()
        ok, msg = self.runtime.apply_basic_control_state(payload) if hasattr(self.runtime, 'apply_basic_control_state') else (False, '当前运行时不支持基础控制台参数应用。')
        self._recent_message(msg)
        self._sync_basic_controls_from_runtime()
        self.refresh_ui_from_runtime(force_table=True)
        self.render()
        self.window.set_status(msg)
        if ok:
            self.window.set_status(msg)

    def _qt_controller_save_basic_controls(self):
        path, _ = QFileDialog.getSaveFileName(self.window, '保存 Qt 基础配置', '', 'JSON Files (*.json)')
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
            msg = f"已保存 Qt 基础配置：{os.path.basename(path)}"
        except Exception as exc:
            msg = f"保存 Qt 基础配置失败：{exc}"
        self._recent_message(msg)
        self.window.set_status(msg)

    def _qt_controller_load_basic_controls(self):
        path, _ = QFileDialog.getOpenFileName(self.window, '加载 Qt 基础配置', '', 'JSON Files (*.json)')
        if not path:
            return
        try:
            with open(path, 'r', encoding='utf-8') as f:
                payload = json.load(f)
        except Exception as exc:
            msg = f"读取 Qt 基础配置失败：{exc}"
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
            if value and value in [combo.itemText(i) for i in range(combo.count())]:
                combo.setCurrentText(value)
        self.window.chk_auto_follow.setChecked(bool(payload.get('auto_follow', False)))
        self._apply_basic_controls()
        msg = f"已加载 Qt 基础配置：{os.path.basename(path)}"
        self._recent_message(msg)
        self.window.set_status(msg)

    def _qt_controller_set_speed_factor_step3(self, speed_factor: float):
        _qt_old_set_speed_factor(self, speed_factor)
        self._refresh_basic_config_summary()

    QtPrototypeController._recent_message = _qt_controller_recent_message
    QtPrototypeController._set_combo_items = _qt_controller_set_combo_items
    QtPrototypeController._collect_basic_control_state = _qt_controller_collect_basic_control_state
    QtPrototypeController._sync_runtime_language_to_backend = _qt_controller_sync_runtime_language_to_backend
    QtPrototypeController._sync_basic_controls_from_runtime = _qt_controller_sync_basic_controls_from_runtime
    QtPrototypeController._refresh_basic_config_summary = _qt_controller_refresh_basic_config_summary
    QtPrototypeController._apply_basic_controls = _qt_controller_apply_basic_controls
    QtPrototypeController._save_basic_controls = _qt_controller_save_basic_controls
    QtPrototypeController._load_basic_controls = _qt_controller_load_basic_controls
    QtPrototypeController.set_speed_factor = _qt_controller_set_speed_factor_step3

else:
    class QtSkeletonWindow:  # pragma: no cover - import fallback only
        pass

