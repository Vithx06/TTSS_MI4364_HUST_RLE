"""Vẽ riêng hệ số tăng tốc và hiệu suất cho từng phần từ CSV có sẵn."""
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "encode/scripts"))
from plots import plot_scaling


if __name__ == "__main__":
    for task, label, mode in [("encode", "Nén với lịch tĩnh", "static"),
                              ("decode", "Giải nén với lịch động", "dynamic")]:
        folder = ROOT / task / "experiments/results"
        path = folder / "data/threads_summary.csv"
        if not path.exists():
            print(f"Bỏ qua {task} vì thiếu {path}")
            continue
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            row["n"] = int(row["n"])
            row["threads"] = int(row["threads"])
            for key in ("speedup", "efficiency"):
                row[key] = float(row[key]) if row[key] else None
        plot_scaling([(label, rows, mode)], folder / "plots")
