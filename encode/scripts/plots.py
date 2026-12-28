"""Vẽ từ kết quả đo RLE. Có thể chạy riêng để cập nhật ảnh từ CSV."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import LogLocator, MaxNLocator, NullLocator, PercentFormatter

INK = "#142f47"
MUTED = "#344e64"
GRID = "#dce6ee"
COLORS = {"seq": "#254f79", "static": "#bd481b", "dynamic": "#008071"}
NAMES = {"seq": "Tuần tự", "static": "Static", "dynamic": "Dynamic"}
PARTS = [("compute", "Tính toán", "#21598a"), ("init", "Khởi tạo", "#85c8cb"),
         ("io", "Đọc và ghi", "#edaa50")]
LINES = {"seq": dict(ls="--", lw=2.8, marker="s", ms=8),
         "static": dict(lw=3, marker="D", ms=8)}


def line_legend(lines=LINES):
    return [Line2D([], [], color=COLORS[m], label=NAMES[m], **opts) for m, opts in lines.items()]


def header(fig, title, subtitle, handles):
    height = fig.get_figheight()
    fig.text(.034, 1-.22/height, title, va="top", fontsize=21, weight="bold", color=INK)
    fig.text(.035, 1-.69/height, subtitle, va="top", fontsize=12, color=MUTED)
    if not handles:
        return
    fig.legend(handles=handles, loc="upper right", bbox_to_anchor=(.98, 1-.19/height),
               ncol=len(handles), frameon=False, fontsize=12, columnspacing=1.35, labelcolor=INK)


def decimal(value, fmt="g"):
    return format(value, fmt).replace(".", ",")


def tick(value, position):
    return decimal(value)


def style(ax, axis="y"):
    getattr(ax, axis + "axis").set_major_formatter(tick)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6, colors=MUTED, labelsize=14)
    ax.grid(axis=axis, color=GRID, lw=.9)
    ax.set_axisbelow(True)


def save(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=320, facecolor="white")
    plt.close(fig)
    print(f"Đã lưu biểu đồ  {path.resolve()}")


def by_size(rows):
    for n in sorted({r["n"] for r in rows}):
        group = sorted((r for r in rows if r["n"] == n),
                       key=lambda r: (r["mode"] != "seq", r["threads"]))
        yield n // 2**20, group


def report_header(fig, title, subtitle, handles):
    fig.suptitle(title, y=.97, fontsize=21, weight="bold", color=INK)
    fig.text(.5, .898, subtitle, ha="center", va="top", fontsize=14, color=MUTED)
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(.5, .85),
               ncol=len(handles), frameon=False, fontsize=14, columnspacing=1.1,
               handletextpad=.45, handlelength=1.7, labelcolor=INK)


def plot_scaling(panels, out):
    """Mỗi hình chỉ dùng một chỉ số. Các ô trong hình dùng chung thang đo."""
    colors = ["#0065ad", "#008066", "#c24a00", "#7540a6", "#b21651"]
    count = len(panels)
    for key, title, ylabel in [("speedup", "Hệ số tăng tốc theo số luồng", "Tăng tốc (lần)"),
                               ("efficiency", "Hiệu suất song song theo số luồng", "Hiệu suất")]:
        fig, axes = plt.subplots(1, count, figsize=(8 + 3 * count, 7.4), sharey=True, squeeze=False)
        fig.subplots_adjust(left=.105 if count == 1 else .078, right=.978, top=.68, bottom=.13, wspace=.12)
        for ax, (label, rows, mode) in zip(axes[0], panels):
            style(ax)
            ax.set_title(label, color=INK, fontsize=16, weight="bold", pad=14)
            data = [r for r in rows if r["mode"] == mode and r["distribution"] == "random"]
            threads = sorted({r["threads"] for r in data})
            if not threads:
                raise ValueError(f"Thiếu kết quả {label}")
            for (size, group), color, marker in zip(by_size(data), colors, "osD^v"):
                if [r["threads"] for r in group] != threads:
                    raise ValueError(f"Thiếu hoặc trùng cấu hình {label}, {size} MiB")
                ax.plot(threads, [r[key] for r in group], marker=marker, color=color,
                        lw=2.5, ms=8, markeredgecolor="white", markeredgewidth=.75, label=f"{size} MiB")
            ax.axhline(1, ls="--", color=MUTED, lw=1.6, zorder=1)
            ax.set_xticks(threads)
            ax.set_xlabel("Số luồng", color=INK, fontsize=14, labelpad=10)
        first = axes[0, 0]
        first.set_ylabel(ylabel, color=INK, fontsize=14, labelpad=9)
        # Cùng thang đo cho hai báo cáo, tự mở rộng nếu lần đo sau vượt khung.
        limit = 5 if key == "speedup" else 1.2
        first.set_ylim(0, max(limit, first.dataLim.ymax * 1.04))
        first.yaxis.set_major_locator(MaxNLocator(7, steps=[1, 2, 5, 10]))
        if key == "efficiency":
            first.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        note = "mốc tuần tự (1×)" if key == "speedup" else "mốc 100%"
        report_header(fig, title, f"Độ dài run ngẫu nhiên, đường nét đứt biểu thị {note}", first.get_lines()[:-1])
        save(fig, out / f"{key}.png")


def plot_threads(rows, out):
    panels = [("Nén với lịch tĩnh", rows, "static")]
    plot_scaling(panels, out)
    plot_time_components(rows, out, "static")


def plot_decode_threads(rows, out):
    plot_scaling([("Giải nén với lịch động", rows, "dynamic")], out)
    plot_time_components(rows, out, "dynamic")


def plot_time_components(rows, out, mode):
    operation, dimension = ("nén", "đầu vào") if mode == "static" else ("giải nén", "đầu ra")
    sizes = sorted({r["n"] // 2**20 for r in rows})
    data = {(r["n"], r["mode"], r["threads"]): r for r in rows}
    samples = [data[size * 2**20, algorithm, p] for size in sizes
               for algorithm, p in (("seq", 1), (mode, 6))]
    positions = [i + shift for i in range(len(sizes)) for shift in (-.18, .18)]
    fig, ax = plt.subplots(figsize=(12, 7))
    fig.subplots_adjust(left=.095, right=.98, top=.73, bottom=.14)
    style(ax)
    totals = [0.0] * len(samples)
    for field, label, color in PARTS:
        values = [r[f"{field}_mean_ms"] for r in samples]
        ax.bar(positions, values, width=.33, bottom=totals, color=color, label=label)
        totals = [t + v for t, v in zip(totals, values)]
    for x, total in zip(positions, totals):
        ax.annotate(decimal(total, ".1f"), (x, total), xytext=(0, 6),
                    textcoords="offset points", ha="center", fontsize=12, color=INK)
    ax.set_ylim(0, max(550, max(totals) * 1.12))
    ax.set_xticks(range(len(sizes)), sizes)
    ax.set_xlabel(f"Kích thước {dimension} (MiB)", fontsize=14, color=INK, labelpad=10)
    ax.set_ylabel("Thời gian trung bình (ms)", fontsize=14, color=INK)
    report_header(fig, f"Thành phần thời gian {operation}",
                  f"Mỗi cặp gồm tuần tự bên trái và {NAMES[mode]} 6 luồng bên phải, trung bình {rows[0]['repeat']} lượt",
                  ax.get_legend_handles_labels()[0])
    save(fig, out / "time_components.png")


def plot_times(rows, out):
    groups = list(by_size([r for r in rows if r["mode"] in LINES]))
    lines = LINES
    # Giữ cùng số luồng trên mọi kích thước. Ưu tiên cấu hình chuẩn 6 luồng.
    common = set.intersection(*[{r["threads"] for r in group if r["mode"] == "static"}
                                for _, group in groups])
    reference = min(common, key=lambda p: (abs(p - 6), p))
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.8))
    fig.subplots_adjust(left=.072, right=.968, top=.695, bottom=.16, wspace=.21)
    header(fig, "Thời gian nén theo kích thước dữ liệu",
           f"Tuần tự 1 luồng, song song {reference} luồng, {rows[0]['repeat']} lượt mỗi cấu hình, thang logarit",
           line_legend(lines))
    sizes = [size for size, _ in groups]
    for ax, (key, title) in zip(axes, [("compute_median_ms", "Trung vị thời gian tính (ms)"),
                                       ("total_mean_ms", "Tổng trung bình, gồm cả I/O (ms)")]):
        style(ax)
        ax.set_title(title, fontsize=14, color=INK, weight="bold", pad=15)
        for mode, opts in lines.items():
            data = [next(r for r in group if r["mode"] == mode and
                         (mode == "seq" or r["threads"] == reference)) for _, group in groups]
            values = [r[key] for r in data]
            ax.plot(range(len(sizes)), values, color=COLORS[mode], **opts)
        ax.set_xticks(range(len(sizes)), sizes)
        ax.set_xlabel("Kích thước đầu vào (MiB)", color=MUTED, labelpad=10, fontsize=12)
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(LogLocator(subs=(1, 3)))
        ax.yaxis.set_major_formatter(tick)
        ax.yaxis.set_minor_locator(NullLocator())
        ax.margins(y=.09)
    save(fig, out / "time.png")
    details = out / "details"
    details.mkdir(exist_ok=True)
    for size, group in groups:
        plot_detail(size, group, details / f"time_{size}MiB.png")


def plot_detail(size, rows, path):
    height = 3.25 + .34 * len(rows)
    fig, (left, right) = plt.subplots(1, 2, figsize=(14, height), sharey=True)
    fig.subplots_adjust(left=.135, right=.925, top=1-1.58/height, bottom=.5/height, wspace=.29)
    header(fig, f"Thời gian nén RLE ({size} MiB)",
           f"{rows[0]['repeat']} lượt mỗi cấu hình, nét đứt biểu thị thời gian tuần tự",
           [Patch(color=c, label=name) for _, name, c in PARTS])
    left.set_title("Trung vị thời gian tính và min–max (ms)", loc="left",
                         fontsize=14, weight="bold", color=INK, pad=16)
    right.set_title("Tổng thời gian trung bình (ms)", loc="left",
                         fontsize=14, weight="bold", color=INK, pad=16)
    draw_time_pair(left, right, rows)
    save(fig, path)


def draw_time_pair(left, right, rows):
    left.axvline(rows[0]["compute_median_ms"], color=COLORS["seq"], ls="--", lw=1.5)
    labels = []
    for y, r in enumerate(rows):
        mode = r["mode"]
        labels.append(NAMES[mode] if mode == "seq" else f"{NAMES[mode]} {r['threads']} luồng")
        mid = r["compute_median_ms"]
        left.errorbar(mid, y, xerr=[[mid-r["compute_min_ms"]], [r["compute_max_ms"]-mid]],
                      fmt="o", ms=7, capsize=5, color=COLORS[mode], lw=2)
        start = 0
        for part, _, color in PARTS:
            value = r[f"{part}_mean_ms"]
            right.barh(y, value, left=start, color=color, height=.61)
            start += value
        for ax, value in ((left, mid), (right, start)):
            ax.text(1.12, y, decimal(value, ".2f"), transform=ax.get_yaxis_transform(), ha="right",
                    va="center", fontsize=11, color=INK)
            if mode == "seq":
                ax.axhline(y+.5, color=GRID, lw=1)
    left.set_yticks(range(len(rows)), labels)
    for ax in (left, right):
        ax.set_xlim(0, ax.dataLim.xmax * 1.07)
        ax.set_ylim(len(rows)-.5, -.5)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
        style(ax, "x")
    for tick, r in zip(left.get_yticklabels(), rows):
        tick.set_color(COLORS[r["mode"]])
        tick.set_weight("bold")


def plot_cores(rows, out):
    fig, axes = plt.subplots(1, 3, figsize=(15, 6.3))
    fig.subplots_adjust(left=.05, right=.976, top=.70, bottom=.12, wspace=.24)
    counts = sorted({r["cores"] for r in rows})
    size = rows[0]["n"] // 2**20
    threads = next(r["threads"] for r in rows if r["mode"] != "seq")
    header(fig, "Hiệu năng theo số lõi vật lý",
           f"{size} MiB, tuần tự 1 luồng, Static {threads} luồng, {rows[0]['repeat']} lượt mỗi cấu hình",
           [Patch(color=COLORS[m], label=NAMES[m]) for m in LINES])
    for ax, (key, title) in zip(axes, [("compute_median_ms", "Trung vị và min–max (ms)"),
                                     ("speedup", "Tăng tốc (lần)"), ("core_efficiency", "Hiệu suất theo lõi")]):
        style(ax)
        timing = key == "compute_median_ms"
        modes = tuple(LINES) if timing else ("static",)
        width = .84 / len(modes)
        for j, mode in enumerate(modes):
            group = sorted((r for r in rows if r["mode"] == mode), key=lambda r: r["cores"])
            x = [i + (j-(len(modes)-1)/2)*width for i in range(len(counts))]
            values = [r[key] for r in group]
            ax.bar(x, values, width*.88, color=COLORS[mode])
            if timing:
                errors = [[r[key]-r["compute_min_ms"] for r in group], [r["compute_max_ms"]-r[key] for r in group]]
                ax.errorbar(x, values, yerr=errors, fmt="none", capsize=4, color=INK, lw=1.6)
            for pos, r in zip(x, group):
                v = r[key]
                text = f"{v:.1f}" if timing else f"{v:.2f}×" if key == "speedup" else f"{v:.1%}"
                ax.annotate(text.replace(".", ","), (pos, r["compute_max_ms"] if timing else v), xytext=(0, 5),
                            textcoords="offset points", ha="center", color=INK, fontsize=11 if key == "speedup" else 9,
                            bbox=dict(facecolor="white", edgecolor="none", pad=.25))
        ax.set_title(title, color=INK, weight="bold", fontsize=14, pad=14)
        ax.set_xticks(range(len(counts)), [f"{k} lõi" for k in counts])
        ax.set_ylim(0, ax.get_ylim()[1]*1.13)
        ax.yaxis.set_major_locator(MaxNLocator(5))
    axes[1].set_ylim(0, max(1.15, axes[1].get_ylim()[1]))
    axes[1].axhline(1, color=COLORS["seq"], ls="--", lw=1.5)
    axes[2].yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    save(fig, out / "cores.png")


def plot_density(rows, out):
    fig, ax = plt.subplots(figsize=(11, 7))
    fig.subplots_adjust(left=.11, right=.97, top=.74, bottom=.17)
    style(ax)
    report_header(fig, "Thời gian nén theo độ dài run trung bình",
           f"32 MiB, đầu run cách đều, Static 6 luồng, trung vị {rows[0]['repeat']} lượt", line_legend())
    for mode in LINES:
        group = sorted((r for r in rows if r["mode"] == mode), key=lambda r: r["mean_run_length"])
        lengths = [int(r["mean_run_length"]) for r in group]
        ax.plot(range(len(group)), [r["compute_median_ms"] for r in group],
                color=COLORS[mode], **LINES[mode])
    ax.set_yscale("log")
    ax.yaxis.set_major_locator(LogLocator(subs=(1, 2, 5)))
    ax.yaxis.set_major_formatter(tick)
    ax.yaxis.set_minor_locator(NullLocator())
    ax.margins(y=.14)
    ax.tick_params(axis="x", pad=16)
    ax.set_xticks(range(len(lengths)), lengths)
    ax.set_xlabel("Độ dài run trung bình (ký tự)", color=INK, fontsize=15, labelpad=9)
    ax.set_ylabel("Thời gian tính toán (ms, thang logarit)", color=INK, fontsize=15, labelpad=9)
    save(fig, out / "density.png")


def plot_distribution(rows, out, *, decode=False):
    names = {"uniform": "Đều", "random": "Ngẫu nhiên"}
    if decode:
        names["skewed"] = "Lệch"
        modes = ("seq", "dynamic")
        operation, dimension, xlabel = "Giải nén", "Đầu ra", "Phân bố độ dài run"
    else:
        names.update(half="Nửa đầu", third="1/3 đầu", sixth="1/6 đầu")
        modes = ("seq", "static", "dynamic")
        operation, dimension, xlabel = "Nén", "Đầu vào", "Phân bố vị trí đầu run"

    data = {(r["distribution"], r["mode"]): r for r in rows}
    factor = data["uniform", "dynamic"]["factor"]
    subtitle = (f"{dimension} 32 MiB, 2 097 152 run, Dynamic k = {factor}, "
                f"trung vị {rows[0]['repeat']} lượt đo")
    fig, ax = plt.subplots(figsize=(13, 7))
    fig.subplots_adjust(left=.10, right=.97, top=.73, bottom=.15)
    style(ax)
    width = .82 / len(modes)
    for i, mode in enumerate(modes):
        values = [data[d, mode]["compute_median_ms"] for d in names]
        x = [j + (i - (len(modes) - 1) / 2) * width for j in range(len(names))]
        threads = data["uniform", mode]["threads"]
        bars = ax.bar(x, values, width=.92 * width, color=COLORS[mode],
                      label=f"{NAMES[mode]} ({threads} luồng)")
        ax.bar_label(bars, labels=[decimal(v, ".2f") for v in values], padding=5,
                     color=INK, fontsize=12)
    ax.set_xticks(range(len(names)), names.values())
    ax.set_ylim(0, max(50, ax.dataLim.ymax * 1.14))
    ax.set_xlabel(xlabel, fontsize=14, color=INK, labelpad=10)
    ax.set_ylabel("Thời gian tính toán (ms)", fontsize=14, color=INK)
    report_header(fig, f"{operation} theo {xlabel.lower()} (thời gian tính toán)", subtitle,
                  ax.get_legend_handles_labels()[0])
    save(fig, out / "distribution.png")


def plot_balance(rows, out):
    names = {"uniform": "Đều", "random": "Ngẫu nhiên", "half": "Nửa đầu",
             "third": "1/3 đầu", "sixth": "1/6 đầu"}
    data = {(r["distribution"], r["mode"]): r for r in rows}
    factor = data["uniform", "dynamic"]["factor"]
    fig, ax = plt.subplots(figsize=(13, 7))
    fig.subplots_adjust(left=.10, right=.97, top=.73, bottom=.15)
    style(ax)
    for mode, shift in [("static", -.18), ("dynamic", .18)]:
        values = [data[d, mode]["balance_median"] for d in names]
        bars = ax.bar([i + shift for i in range(len(names))], values, width=.33,
                      color=COLORS[mode], label=NAMES[mode])
        ax.bar_label(bars, labels=[decimal(v, ".1%") for v in values], padding=5,
                     color=INK, fontsize=12)
    ax.set_xticks(range(len(names)), names.values())
    ax.set_ylim(0, 1.12)
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_xlabel("Phân bố vị trí đầu run", fontsize=14, color=INK, labelpad=10)
    ax.set_ylabel("Mức cân bằng tải", fontsize=14, color=INK)
    report_header(fig, "Cân bằng tải ở pha 3 khi nén",
                  f"Đầu vào 32 MiB, 6 luồng, Dynamic k = {factor}, trung vị {rows[0]['repeat']} lượt đo",
                  ax.get_legend_handles_labels()[0])
    save(fig, out / "balance.png")


def plot_design(rows, out):
    groups = list(by_size(rows))
    fig, ax = plt.subplots(figsize=(11, 8.8))
    fig.subplots_adjust(left=.135, right=.97, top=.76, bottom=.115)
    colors = {"seq": COLORS["seq"], "base": "#007e72", "static": COLORS["static"]}
    labels = ["Tuần tự", "Base", "Static"]
    report_header(fig, "Thời gian nén theo kích thước dữ liệu",
                  f"Mật độ 6,25%, song song 6 luồng, trung vị {rows[0]['repeat']} lượt, không tính I/O",
                  [Patch(color=c, label=name) for c, name in zip(colors.values(), labels)])
    style(ax, "x")
    for j, (mode, color) in enumerate(colors.items()):
        values = [next(r["compute_median_ms"] for r in group if r["mode"] == mode)
                  for _, group in groups]
        bars = ax.barh([i + (j-1)*.27 for i in range(len(groups))], values, height=.21, color=color)
        ax.bar_label(bars, labels=[decimal(v, ".2f") for v in values], padding=6,
                     color=color, fontsize=13, weight="bold")
    for i in range(1, len(groups)):
        ax.axhline(i-.5, color=GRID)
    ax.set_yticks(range(len(groups)), [f"{size} MiB" for size, _ in groups])
    ax.set_ylim(len(groups)-.5, -.5)
    ax.set_xlabel("Thời gian tính toán (ms)", color=INK, fontsize=15, labelpad=9)
    ax.set_xlim(0, ax.dataLim.xmax*1.16)
    ax.xaxis.set_major_locator(MaxNLocator(7))
    save(fig, out / "design.png")


PLOTS = {"factor": (), "design": (plot_design,), "threads": (plot_threads,), "cores": (plot_cores,),
         "density": (plot_density,), "distribution": (plot_distribution, plot_balance), "memory": ()}
EXTRA_PLOTS = {"threads": (plot_times,)}


def redraw(out, details=False, design=False):
    drawn = False
    for name, functions in PLOTS.items():
        if design and name != "design":
            continue
        if details:
            functions += EXTRA_PLOTS.get(name, ())
        path = out / "data" / f"{name}_summary.csv"
        if not functions or not path.exists():
            continue
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        for row in rows:
            for key, value in row.items():
                if key in ("n", "m", "repeat", "threads", "cores", "buffer_bytes") or key.startswith("block_"):
                    row[key] = int(value)
                elif key.endswith("_ms") or key in ("speedup", "efficiency", "core_efficiency", "throughput_MB_s",
                                                          "mean_run_length", "compression_ratio", "base_over_static", "balance_median"):
                    row[key] = float(value) if value else None
        for plot in functions:
            plot(rows, out / "plots")
        drawn = True
    return drawn


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", action="store_true", help="Dùng kết quả chạy thử")
    root = Path(__file__).resolve().parents[1]
    parser.add_argument("--design", action="store_true", help="Chỉ vẽ đối chiếu ba phiên bản")
    parser.add_argument("--details", action="store_true", help="Vẽ thêm chi tiết thời gian")
    args = parser.parse_args()
    directory = root / ("build/pilot" if args.pilot else "experiments/results")
    if not redraw(directory, args.details, args.design):
        parser.error(f"Chưa có CSV tổng hợp ở {directory / 'data'}")
