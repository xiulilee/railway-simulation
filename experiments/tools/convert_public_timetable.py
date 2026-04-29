from __future__ import annotations

from pathlib import Path
import argparse
import csv
import sys


def convert_csv_to_xlsx(input_csv: str, output_xlsx: str) -> None:
    try:
        from openpyxl import Workbook
    except Exception as exc:
        raise RuntimeError("openpyxl is required to create Excel timetables") from exc

    src = Path(input_csv)
    if not src.exists():
        raise FileNotFoundError(str(src))
    with src.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    wb = Workbook()
    ws = wb.active
    ws.title = "timetable"
    # Keep the simulator's Chinese header convention.
    ws.append(["车次", "车站", "到达时间", "发车时间"])
    for row in rows:
        ws.append([
            row.get("train_id", ""),
            row.get("station_name", ""),
            row.get("scheduled_arrival", ""),
            row.get("scheduled_departure", ""),
        ])
    Path(output_xlsx).parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_xlsx)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Convert a manually prepared public timetable CSV to simulator Excel format")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    try:
        convert_csv_to_xlsx(args.input, args.output)
        print(f"已生成: {args.output}")
        return 0
    except Exception as exc:
        print(f"转换失败: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
