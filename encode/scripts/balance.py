"""Chọn hệ số chia khối và so sánh cân bằng tải của Static, Dynamic."""
import csv
import random
from math import isfinite
from statistics import median

from generate import Dataset, DISTRIBUTIONS

PARALLEL = (("static", 6), ("dynamic", 6))
FACTORS = (1, 2, 4, 6, 8, 12, 16, 32)


def distribution_cases():
    return [("distribution", Dataset(32 * 2**20, 2 * 2**20, name))
            for name in DISTRIBUTIONS]


def check_blocks(rows, blocks):
    # Các khối là thuộc tính dữ liệu. Bản tuần tự cũng được đối chiếu trên cùng sáu khối.
    reference = None
    for row in rows:
        counts = tuple(row[f"block_{i}_runs"] for i in range(blocks))
        if sum(counts) != row["m"] or min(counts) < 0:
            raise ValueError("Sai số đầu run theo khối")
        if reference is not None and counts != reference:
            raise ValueError("Phân bố đầu run thay đổi giữa các lượt đo")
        reference = counts
        divisor = {"uniform": 1, "half": 2, "third": 3, "sixth": 6}.get(row["distribution"])
        if divisor:
            # Đầu run thứ j ở floor(j * width / m). Đếm số đầu run trước từng biên.
            width = row["n"] // divisor
            prefix = [min(row["m"], ((i * row["n"] // blocks) * row["m"] + width - 1) // width)
                      for i in range(blocks + 1)]
            if counts != tuple(b - a for a, b in zip(prefix, prefix[1:])):
                raise ValueError("Vị trí đầu run không khớp cách chia khối")
        row["max_to_mean_runs"] = max(counts) * blocks / row["m"]


def balance_sample(row):
    p = row["threads"]
    scan = [row[f"scan_{t}_ms"] for t in range(p)]
    counts = [row[f"thread_{t}_runs"] for t in range(p)]
    if sum(counts) != row["m"] or min(counts) < 0:
        raise ValueError("Sai số đầu run theo luồng")
    if row["mode"] != "dynamic" and counts != [row[f"block_{t}_runs"] for t in range(p)]:
        raise ValueError("Phân hoạch tĩnh không khớp số run theo khối")
    if not all(isfinite(x) and x >= 0 for x in scan) or max(scan) == 0:
        raise ValueError("Thời gian của luồng không hợp lệ")
    if any((count > 0) != (ms > 0) for count, ms in zip(counts, scan)):
        raise ValueError("Thời gian pha 3 không khớp với số run đã xử lý")
    return sum(scan) / (p * max(scan))


def profile_balance(exe, repeat, summary, factor):
    from benchmark import trials

    raw = []
    for _, data in distribution_cases():
        print(f"[balance] {data.distribution} · {repeat} vòng × {len(PARALLEL)} phiên bản", flush=True)
        batch = list(trials(exe, PARALLEL, data, repeat=repeat, blocks=6, factor=factor))
        check_blocks(batch, 6)
        for row in batch:
            row["factor"] = factor if row["mode"] == "dynamic" else None
            row["balance"] = balance_sample(row)
        raw.extend(batch)
    for row in summary:
        row["balance_median"] = None
        if row["mode"] == "seq":
            continue
        samples = [r for r in raw if (r["distribution"], r["mode"]) ==
                   (row["distribution"], row["mode"])]
        if len(samples) != repeat or any(r["mask"] != row["mask"] for r in samples):
            raise ValueError("Thiếu lượt đo cân bằng tải hoặc khác tập lõi")
        row["balance_median"] = median(r["balance"] for r in samples)
    return raw


def rank(rows, distributions=DISTRIBUTIONS):
    times = {(int(r["factor"]), r["distribution"]): float(r["compute_median_ms"]) for r in rows}
    if (len(rows) != len(FACTORS) * len(distributions)
            or set(times) != {(k, d) for k in FACTORS for d in distributions}
            or not all(isfinite(t) and t > 0 for t in times.values())):
        raise ValueError("Thiếu hoặc sai dữ liệu khảo sát k")
    best = {d: min(times[k, d] for k in FACTORS) for d in distributions}
    return {k: max(times[k, d] / best[d] - 1 for d in distributions) for k in FACTORS}


def selected(out, distributions=DISTRIBUTIONS, default=8):
    path = out / "data/factor_summary.csv"
    if not path.exists():
        return default
    with path.open(encoding="utf-8-sig", newline="") as stream:
        scores = rank(list(csv.DictReader(stream)), distributions)
    return min(scores, key=scores.get)


def benchmark_factor(exe, repeat, info):
    from benchmark import measure, summarize

    raw, summary = [], []
    rng = random.Random(info["seed"])
    for _, data in distribution_cases():
        print(f"[factor] {data.distribution}, {repeat} vòng × {len(FACTORS)} hệ số", flush=True)
        samples = {k: [] for k in FACTORS}
        for trial in range(1, repeat + 1):
            for k in rng.sample(FACTORS, len(FACTORS)):
                row = measure(exe, "dynamic", 6, data, factor=k)
                row.update(trial=trial, factor=k)
                samples[k].append(row)
                raw.append(row)
        summary.extend(summarize(group) for group in samples.values())
    if len({r["mask"] for r in raw}) != 1:
        raise ValueError("Tập lõi đã thay đổi khi khảo sát k")
    scores = rank(summary)
    for row in summary:
        row["worst_slowdown"] = scores[row["factor"]]
    info.update(modes=["dynamic"], threads=[6], factors=FACTORS, distribution=DISTRIBUTIONS,
                selected_factor=min(scores, key=scores.get), sizes_MiB=[32])
    print(f"Đã chọn k = {info['selected_factor']}")
    return raw, summary
