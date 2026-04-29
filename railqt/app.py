from __future__ import annotations

from typing import List, Optional
import sys

from . import qt_mainchain as _stack


PYSIDE6_AVAILABLE = getattr(_stack, "PYSIDE6_AVAILABLE", False)
PYSIDE6_IMPORT_ERROR = getattr(_stack, "PYSIDE6_IMPORT_ERROR", None)
QApplication = getattr(_stack, "QApplication", None) if PYSIDE6_AVAILABLE else None
QtSkeletonWindow = getattr(_stack, "QtSkeletonWindow", object)
_qt_step6_install_application_style = getattr(_stack, "_qt_step6_install_application_style", lambda app: None)


def run_qt_app(initial_qt_timetable: Optional[str] = None) -> int:
    if not PYSIDE6_AVAILABLE:
        msg = (
            "PySide6 is not installed, so the Qt GUI cannot be started.\n"
            f"Import error: {PYSIDE6_IMPORT_ERROR}\n"
            "Install GUI dependencies with: pip install PySide6"
        )
        print(msg, file=sys.stderr)
        return 2
    app = QApplication.instance()
    owns_app = app is None
    if app is None:
        app = QApplication(sys.argv)
    try:
        _qt_step6_install_application_style(app)
    except Exception:
        pass
    win = QtSkeletonWindow(initial_qt_timetable=initial_qt_timetable)
    try:
        win._qt_step6_refresh_theme()
    except Exception:
        pass
    win.show()
    return int(app.exec()) if owns_app else 0


def parse_cli_args(argv: Optional[List[str]] = None):
    import argparse

    parser = argparse.ArgumentParser(description="Lightweight Railway Timetable Execution Simulator")
    parser.add_argument("--qt-timetable", default="", help="Excel timetable path loaded at GUI startup")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_cli_args(argv)
    return run_qt_app(initial_qt_timetable=(getattr(args, "qt_timetable", "") or None))


if __name__ == "__main__":
    raise SystemExit(main())
