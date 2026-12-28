"""Đo khởi tạo, đọc ghi tệp và tính toán giải nén RLE."""
import json
import math
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
from datetime import datetime
from itertools import product

sys.path.append(str(Path(__file__).resolve().parents[2] / "encode/scripts"))
from benchmark import SIZES_MIB, THREADS, save_csv, summarize
from balance import FACTORS, rank, selected
from generate import temporary_path
from plots import plot_decode_threads, plot_distribution

SEED = 4364
MODES = ("seq", "dynamic")
DISTRIBUTIONS = ("uniform", "random", "skewed")
TIMES = ("init_ms", "io_ms", "compute_ms", "total_ms")


def selected_factor(out):
    return selected(out, DISTRIBUTIONS, default=4)


def measure_size(exe, size, repeat, configs, distribution="random"):
    n = size * 2**20
    order = configs.copy()
    rng = random.Random(SEED)
    schedule = []
    for trial in range(1, repeat + 1):
        rng.shuffle(order)
        schedule.extend((trial, mode, p, k) for mode, p, k in order)
    request = f"{n} {SEED} {distribution}\n" + "".join(f"{mode} {p} {k}\n" for _, mode, p, k in schedule)
    with temporary_path(exe) as source, temporary_path(exe) as target:
        lines = subprocess.check_output([exe, source, target], input=request, text=True).splitlines()
        if target.stat().st_size < n:
            raise ValueError("Tệp giải nén thiếu dữ liệu")
    if len(lines) != len(schedule):
        raise ValueError("Thiếu hoặc thừa kết quả giải nén")
    rows = []
    for (trial, mode, p, k), line in zip(schedule, lines):
        algorithm, count, run_bytes, factor, *values = line.split()
        init, io, compute = map(float, values)
        total = init + io + compute
        if (algorithm, int(count), int(factor)) != (mode, p, k) or not math.isfinite(total) or min(init, io, compute) <= 0:
            raise ValueError(f"Kết quả đo không hợp lệ {line}")
        rows.append(dict(trial=trial, mode=mode, threads=p, n=n, m=n // 16,
                         run_bytes=int(run_bytes), seed=SEED, distribution=distribution,
                         factor=k or None,
                         init_ms=init, io_ms=io, compute_ms=compute, total_ms=total))
    summary = []
    for mode, p, k in configs:
        samples = [r for r in rows if (r["mode"], r["threads"], r["factor"]) == (mode, p, k or None)]
        row = summarize(samples, times=TIMES)
        summary.append(row)
    if configs[0][0] == "seq":
        baseline = summary[0]["compute_median_ms"]
        for row in summary:
            ms = row["compute_median_ms"]
            speedup = baseline / ms
            row.update(speedup=speedup, efficiency=speedup / row["threads"] if row["mode"] != "seq" else None,
                       throughput_MB_s=n / (ms * 1000))
    return rows, summary


def experiment(exe, out, repeat, flags, section="threads"):
    raw, summary = [], []
    compare = section != "threads"
    sizes = (32,) if compare else SIZES_MIB
    threads = (6,) if compare else THREADS
    distributions = DISTRIBUTIONS if compare else ("random",)
    if section == "factor":
        configs = [("dynamic", 6, k) for k in FACTORS]
    else:
        factor = selected_factor(out)
        configs = [("seq", 1, 0)] + [("dynamic", p, factor) for p in threads]
    for size, dist in product(sizes, distributions):
        print(f"[{section}] {size} MiB, {dist}, {repeat} vòng × {len(configs)} cấu hình", flush=True)
        measurements, groups = measure_size(exe, size, repeat, configs, dist)
        raw.extend(measurements)
        summary.extend(groups)
    if section == "factor":
        scores = rank(summary, DISTRIBUTIONS)
        for row in summary:
            row["worst_slowdown"] = scores[row["factor"]]
        factor = min(scores, key=scores.get)
        print(f"Đã chọn k = {factor}", flush=True)
    data = out / "data"
    save_csv(data / f"{section}_raw.csv", raw)
    save_csv(data / f"{section}_summary.csv", summary)
    info = dict(date=datetime.now().astimezone().isoformat(), os=platform.platform(),
                cpu=platform.processor(), logical_cpus=os.cpu_count(), flags=flags,
                compiler=subprocess.check_output(["g++", "--version"], text=True).splitlines()[0],
                seed=SEED, repeat=repeat, sizes_MiB=sizes, threads=threads,
                modes=MODES, distribution=distributions if compare else "random",
                density=1/16, run_bytes=raw[0]["run_bytes"], warmup_per_sample=1,
                clock="std::chrono::steady_clock", init_ms="Parse RLE and prepare output container",
                io_ms="Read RLE text and write restored text", compute_ms="Decode including output allocation",
                total_ms="init_ms + io_ms + compute_ms")
    if compare:
        info["skewed"] = "First 1/8 of runs have length 121, all others have length 1"
    if section == "factor":
        info.update(modes=["dynamic"], factors=FACTORS, selected_factor=factor)
    else:
        info["factor"] = factor
    env = f"{section}_environment.json" if compare else "environment.json"
    (data / env).write_text(json.dumps(info, indent=2), encoding="utf-8")
    if section == "distribution":
        plot_distribution(summary, out / "plots", decode=True)
    elif section == "threads":
        plot_decode_threads(summary, out / "plots")
    print(f"{len(raw)} lượt đo, {len(summary)} cấu hình. Dữ liệu lưu tại {data}")
