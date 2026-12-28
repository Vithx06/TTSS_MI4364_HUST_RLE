"""Chạy từng tiến trình đo, kiểm tra JSON và tổng hợp các lượt cùng cấu hình."""
import csv
import json
import math
import random
import statistics
import subprocess

from generate import Dataset, generate_file, temporary_path

MODES = ("seq", "static")
TIMES = ("init_ms", "io_ms", "warmup_ms", "compute_ms", "total_ms", "elapsed_ms")


def validate(row, mode, threads, source, data):
    if (row["mode"], row["threads"], row["source"]) != (mode, threads, source):
        raise ValueError("Sai cấu hình đo")
    if (row["n"], row["m"]) != (data.n, data.m):
        raise ValueError("Sai kích thước hoặc số run")
    if row["input_bytes"] != data.n or row["output_bytes"] != data.m * row["run_bytes"]:
        raise ValueError("Sai dung lượng dữ liệu")
    if not math.isclose(row["compression_ratio"], data.n / row["output_bytes"]):
        raise ValueError("Sai tỷ lệ nén theo RAM")
    if not all(math.isfinite(row[k]) and row[k] >= 0 for k in TIMES):
        raise ValueError("Thời gian không hợp lệ")
    if (row["io_ms"] > 0) != (source == "file"):
        raise ValueError("Sai phạm vi đo I/O")
    total = row["init_ms"] + row["io_ms"] + row["compute_ms"]
    if not math.isclose(total, row["total_ms"], abs_tol=1e-9):
        raise ValueError("Sai tổng thời gian")
    if row["elapsed_ms"] + 1e-6 < total + row["warmup_ms"]:
        raise ValueError("Thời gian thực tế thiếu lượt làm nóng")


def measure(exe, mode, threads, data, path=None, blocks=0, factor=None):
    source = "file" if path is not None else "gen"
    with temporary_path(exe) as output:
        args = [path, output] if path is not None else data.arguments()
        if blocks:
            args.append(str(blocks))
        opts = ["--factor", str(factor)] if factor is not None and mode == "dynamic" else []
        result = subprocess.run([exe, *opts, "measure", mode, str(threads), source, *args],
                                check=True, stdout=subprocess.PIPE)
        row = json.loads(result.stdout)
        validate(row, mode, threads, source, data)
        if path is not None and not output.stat().st_size:
            raise ValueError("Thiếu dữ liệu nén trong tệp đầu ra")
    return dict(row, seed=data.seed, distribution=data.distribution, density=data.m / data.n)


def trials(exe, configs, data, path=None, repeat=10, blocks=0, factor=None):
    # Mỗi vòng dùng chung dữ liệu, chỉ thay đổi thứ tự cấu hình.
    order = list(configs)
    rng = random.Random(data.seed)
    if path is not None:
        with path.open("rb") as stream:
            while stream.read(1024**2):
                pass
    for trial in range(1, repeat + 1):
        rng.shuffle(order)
        for mode, threads in order:
            yield dict(trial=trial, **measure(exe, mode, threads, data, path, blocks, factor))


def summarize(rows, times=TIMES):
    first = rows[0]
    summary = {key: value for key, value in first.items() if key not in (*times, "trial")}
    if any(row[key] != value for row in rows for key, value in summary.items()):
        raise ValueError("Không thể gộp các cấu hình khác nhau")
    summary["repeat"] = len(rows)
    for field in times:
        values = [row[field] for row in rows]
        for name, stat in (("median", statistics.median), ("min", min),
                           ("max", max), ("mean", statistics.mean)):
            summary[f"{field[:-3]}_{name}_ms"] = stat(values)
    return summary


def save_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


SIZES_MIB = (1, 8, 32, 64, 128)
THREADS = (1, 2, 4, 6, 8, 12)


def benchmark_threads(exe, repeat):
    configs = [("seq", 1)] + [("static", p) for p in THREADS]
    rows = []
    for size in SIZES_MIB:
        print(f"[bench] {size} MiB, {repeat} vòng × {len(configs)} cấu hình", flush=True)
        n = size * 2**20
        data = Dataset(n, n // 16)
        with temporary_path(exe) as path:
            generate_file(exe, data, path)
            rows.extend(trials(exe, configs, data, path, repeat))
    return rows


def summarize_experiment(rows, repeat):
    from collections import defaultdict

    groups = defaultdict(list)
    for r in rows:
        groups[r["n"], r.get("cores"), r["mode"], r["threads"]].append(r)
    summaries = {}
    for key, samples in groups.items():
        if sorted(r["trial"] for r in samples) != list(range(1, repeat + 1)):
            raise ValueError(f"Thiếu hoặc trùng lượt đo {key}")
        if min(r["compute_ms"] for r in samples) <= 0:
            raise ValueError(f"Không đủ độ phân giải thời gian {key}")
        summaries[key] = summarize(samples)

    # Mốc tuần tự cùng kích thước và cùng tập lõi. Hiệu suất là tỷ số 0..1
    # trong trường hợp tăng tốc không vượt tuyến tính.
    result = []
    for n, cores, mode, threads in sorted(summaries, key=lambda k: (k[:2], k[2] != "seq", k[3], k[2])):
        row = summaries[n, cores, mode, threads]
        baseline = summaries[n, cores, "seq", 1]
        if any(row.get(k) != baseline.get(k) for k in ("mask", "seed", "distribution", "m", "source")):
            raise ValueError("Mốc tuần tự khác điều kiện đo")
        mid = row["compute_median_ms"]
        speedup = baseline["compute_median_ms"] / mid
        row.update(speedup=speedup, efficiency=speedup / threads if mode != "seq" else None,
                   throughput_MB_s=n / (mid * 1000))
        if row["source"] == "file":
            samples = groups[n, cores, mode, threads]
            q1, _, q3 = statistics.quantiles([r["compute_ms"] for r in samples], method="inclusive")
            row.update(compute_iqr_ms=q3 - q1,
                       total_speedup=baseline["total_median_ms"] / row["total_median_ms"])
        if cores:
            row["core_efficiency"] = speedup / cores if mode != "seq" else None
        result.append(row)
    return result


def environment(flags, repeat, pilot):
    from datetime import datetime
    import os
    import platform
    from importlib.metadata import version

    info = dict(date=datetime.now().astimezone().isoformat(), os=platform.platform(),
                python=platform.python_version(), matplotlib=version("matplotlib"),
                compiler=subprocess.check_output(["g++", "--version"], text=True).splitlines()[0],
                flags=flags, cpu=platform.processor(), logical_cpus=os.cpu_count(),
                omp_env={k: v for k, v in os.environ.items() if k.startswith("OMP_")},
                omp_dynamic=False, modes=MODES, pilot=pilot, repeat=repeat, warmup=1, seed=4364,
                static_output="resize without zero fill; parallel scatter writes both Run fields",
                distribution="random", density=1/16, clock="std::chrono::steady_clock",
                total_ms="init_ms + io_ms + compute_ms", compression_ratio="n / (m * sizeof(Run))")
    if os.name == "nt":
        from cores import windows_hardware
        info.update(windows_hardware())
    return info


DENSITY_SIZE = 32 * 2**20
LENGTHS = (1, 2, 4, 8, 16, 32, 64, 128)


def density_cases():
    return [("density", Dataset(DENSITY_SIZE, DENSITY_SIZE // length, "uniform")) for length in LENGTHS]


def memory_cases():
    sizes = [("size", Dataset(size * 2**20, size * 2**16)) for size in SIZES_MIB]
    return sizes + density_cases()


def summarize_memory(rows, repeat):
    times = (*TIMES, "allocation_ms", "aux_init_ms", "output_init_ms")
    for r in rows:
        p = r["threads"]
        elements = {"seq": 0, "static": 4*p}
        r["aux_theory_bytes"] = elements[r["mode"]] * r["int_bytes"]
        if r["aux_bytes"] < r["aux_theory_bytes"] or r["output_capacity_bytes"] < r["output_bytes"]:
            raise ValueError("Dung lượng cấp phát nhỏ hơn số phần tử cần lưu")
        if r["output_allocations"] < 1 or (r["mode"] != "seq" and r["output_allocations"] != 1):
            raise ValueError("Số lần cấp phát đầu ra không hợp lệ")
        if not math.isclose(r["allocation_ms"], r["aux_init_ms"] + r["output_init_ms"]):
            raise ValueError("Sai tổng thời gian cấp phát")
        if not 0 <= r["allocation_ms"] <= r["compute_ms"] + 1e-6:
            raise ValueError("Thời gian cấp phát nằm ngoài thời gian nén")
        r["buffer_bytes"] = r["input_bytes"] + r["output_capacity_bytes"] + r["aux_bytes"]

    result = []
    for mode in MODES:
        samples = [r for r in rows if r["mode"] == mode]
        if sorted(r["trial"] for r in samples) != list(range(1, repeat + 1)):
            raise ValueError(f"Thiếu hoặc trùng lượt đo bộ nhớ {mode}")
        result.append(summarize(samples, times))
    return result


def benchmark_datasets(exe, section, repeat, info):
    from balance import PARALLEL, distribution_cases, check_blocks

    configs = [("seq", 1), ("static", 6)]
    cases = {"density": density_cases, "distribution": distribution_cases,
             "memory": memory_cases}[section]()
    blocks = 6 if section == "distribution" else 0
    if section == "distribution":
        configs = [("seq", 1), *PARALLEL]
        info["modes"] = [mode for mode, _ in configs]
    info.update(threads=[1, 6], io="Generated in RAM during init_ms, io_ms = 0",
                distribution=sorted({data.distribution for _, data in cases}),
                density=sorted({data.m/data.n for _, data in cases}),
                datasets=[dict(series=series, **vars(data)) for series, data in cases])
    if section == "memory":
        info.update(allocation_ms="Auxiliary vector initialization + output vector growth, including relocation",
                    memory_scope="Input payload + output capacity + auxiliary vector capacities, not process peak")
    raw, summary = [], []
    for index, (series, data) in enumerate(cases, 1):
        print(f"[{section}] {index}/{len(cases)} · {data.n // 2**20} MiB · "
              f"{data.m:,} run · {data.distribution}", flush=True)
        # Tính mốc tuần tự riêng cho từng bộ, kể cả khi n và m trùng nhau.
        batch = list(trials(exe, configs, data, repeat=repeat, blocks=blocks, factor=info.get("factor")))
        for row in batch:
            row.update(series=series, mean_run_length=data.n / data.m)
        if blocks:
            for row in batch:
                row["factor"] = info["factor"] if row["mode"] == "dynamic" else None
            check_blocks(batch, blocks)
        if section == "memory":
            summary.extend(summarize_memory(batch, repeat))
        else:
            summary.extend(summarize_experiment(batch, repeat))
        raw.extend(batch)
    return raw, summary


def experiment(exe, flags, section, out, pilot, profile=None):
    from plots import PLOTS

    repeat = 30 if section == "factor" else 10
    if pilot:
        repeat = 2
    info = environment(flags, repeat, pilot)
    if section == "factor":
        from balance import benchmark_factor
        rows, summary = benchmark_factor(exe, repeat, info)
    elif section == "threads":
        rows = benchmark_threads(exe, repeat)
        info.update(sizes_MiB=SIZES_MIB, threads=THREADS,
                    io="Shared input file pre-read once per size, timed read and text output per trial")
    elif section == "design":
        configs = [("seq", 1), ("base", 6), ("static", 6)]
        info.update(sizes_MiB=SIZES_MIB, modes=[mode for mode, _ in configs],
                    threads=[1, 6], io="Generated in RAM during init_ms, io_ms = 0")
        rows = []
        for size in SIZES_MIB:
            print(f"[Tuần tự, Base, Static] {size} MiB, {repeat} vòng × 3 phiên bản", flush=True)
            n = size * 2**20
            rows.extend(trials(exe, configs, Dataset(n, n // 16), repeat=repeat))
        summary = summarize_experiment(rows, repeat)
        base = {r["n"]: r["compute_median_ms"] for r in summary if r["mode"] == "base"}
        for row in summary:
            row["base_over_static"] = (base[row["n"]] / row["compute_median_ms"]
                                    if row["mode"] == "static" else None)
    elif section == "cores":
        from cores import benchmark_cores
        rows = benchmark_cores(exe, repeat)
        info.update(sizes_MiB=[32], cores=[2, 4, 6], threads=[4],
                    io="Generated in RAM during init_ms, io_ms = 0")
    else:
        if section == "distribution":
            from balance import selected
            info["factor"] = selected(out)
        rows, summary = benchmark_datasets(exe, section, repeat, info)
    if section in ("threads", "cores"):
        summary = summarize_experiment(rows, repeat)
    info.update(openmp=rows[0]["openmp"], run_bytes=rows[0]["run_bytes"])
    data_dir = out / "data"
    if section == "distribution":
        from balance import profile_balance
        profile_exe, profile_flags = profile
        samples = profile_balance(profile_exe, repeat, summary, info["factor"])
        info.update(balance_flags=profile_flags, balance_repeat=repeat, dynamic_blocks=6 * info["factor"],
                    balance_clock="std::chrono::steady_clock", balance_scope="active scan blocks in phase 3",
                    balance="mean active scan time / maximum active scan time in phase 3")
        balance_path = data_dir / "balance_raw.csv"
        save_csv(balance_path, samples)
        print(f"Cân bằng tải ({len(samples)} lượt)  {balance_path}")
    raw_path = data_dir / f"{section}_raw.csv"
    summary_path = data_dir / f"{section}_summary.csv"
    save_csv(raw_path, rows)
    save_csv(summary_path, summary)
    print(f"Dữ liệu ({len(rows)} lượt)  {raw_path}")
    print(f"Tổng hợp ({len(summary)} cấu hình)  {summary_path}")
    path = data_dir / "environment.json"
    records = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    records[section] = info
    path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    for plot in PLOTS[section]:
        plot(summary, out / "plots")
