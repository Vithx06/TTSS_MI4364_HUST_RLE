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
COLORS = {"seq": "#254f79", "static": "#bd481b"}
NAMES = {"seq": "Tuần tự", "static": "Static"}
PARTS = [("compute", "Tính toán", "#21598a"), ("init", "Khởi tạo", "#85c8cb"),
         ("io", "Đọc và ghi", "#edaa50")]
LINES = {"seq": dict(ls="--", lw=2.8, marker="s", ms=8),
         "static": dict(lw=3, marker="D", ms=8)}


def line_legend():
    return [Line2D([], [], color=COLORS[m], label=NAMES[m], **opts) for m, opts in LINES.items()]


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


def plot_threads(rows, out):
    fig, ax = plt.subplots(figsize=(11, 7.5))
    fig.subplots_adjust(left=.11, right=.97, top=.74, bottom=.14)
    style(ax)
    colors = ["#0065ad", "#008066", "#c24a00", "#7540a6", "#b21651"]
    for (size, group), color, marker in zip(by_size(rows), colors, "osD^v"):
        data = [r for r in group if r["mode"] == "static"]
        threads = [r["threads"] for r in data]
        ax.plot(threads, [r["speedup"] for r in data], marker=marker, color=color,
                lw=2.6, ms=9, markeredgecolor="white", markeredgewidth=.8, label=f"{size} MiB")
    ax.plot(threads, threads, "--", color=MUTED, lw=2, label="S = p", zorder=1)
    report_header(fig, "Hệ số tăng tốc của Static theo số luồng",
                  f"Trung vị {rows[0]['repeat']} lượt, không tính I/O, đường đứt là mức lý tưởng",
                  ax.get_lines())
    ax.set_xticks(threads)
    ax.set_xlabel("Số luồng", color=INK, fontsize=15, labelpad=9)
    ax.set_ylabel("Hệ số tăng tốc (lần)", color=INK, fontsize=15, labelpad=9)
    ax.set_ylim(0, max(r["speedup"] for r in rows) * 1.12)
    ax.yaxis.set_major_locator(MaxNLocator(8))
    save(fig, out / "performance.png")


def plot_times(rows, out):
    groups = list(by_size(rows))
    # Giữ cùng số luồng trên mọi kích thước. Ưu tiên cấu hình chuẩn 6 luồng.
    common = set.intersection(*[{r["threads"] for r in group if r["mode"] == "static"}
                                for _, group in groups])
    reference = min(common, key=lambda p: (abs(p - 6), p))
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.8))
    fig.subplots_adjust(left=.072, right=.968, top=.695, bottom=.16, wspace=.21)
    header(fig, "Thời gian nén theo kích thước dữ liệu",
           f"Tuần tự 1 luồng, tĩnh {reference} luồng, {rows[0]['repeat']} lượt mỗi cấu hình, thang logarit",
           line_legend())
    sizes = [size for size, _ in groups]
    for ax, (key, title) in zip(axes, [("compute_median_ms", "Trung vị thời gian tính (ms)"),
                                       ("total_mean_ms", "Tổng trung bình, gồm cả I/O (ms)")]):
        style(ax)
        ax.set_title(title, fontsize=14, color=INK, weight="bold", pad=15)
        for mode, opts in LINES.items():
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
        labels.append(NAMES[mode] if mode == "seq" else f"Tĩnh {r['threads']} luồng")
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
           f"{size} MiB, tuần tự 1 luồng, tĩnh {threads} luồng, {rows[0]['repeat']} lượt mỗi cấu hình",
           [Patch(color=c, label=NAMES[m]) for m, c in COLORS.items()])
    for ax, (key, title) in zip(axes, [("compute_median_ms", "Trung vị và min–max (ms)"),
                                     ("speedup", "Tăng tốc (lần)"), ("core_efficiency", "Hiệu suất theo lõi")]):
        style(ax)
        timing = key == "compute_median_ms"
        modes = ("seq", "static") if timing else ("static",)
        width = .40 if timing else .55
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
                            textcoords="offset points", ha="center", color=INK, fontsize=10 if timing else 12,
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
        for x, r in enumerate(group):
            ax.annotate(decimal(r["compute_median_ms"], ".1f"), (x, r["compute_median_ms"]),
                        xytext=(9 if mode == "seq" and x in (1, 2) else 0, 12 if mode == "seq" else -19), textcoords="offset points",
                        fontsize=13, weight="bold", ha="center", color=COLORS[mode],
                        bbox=dict(facecolor="white", edgecolor="none", pad=.35))
    ax.set_ylim(0, max(r["compute_median_ms"] for r in rows)*1.15)
    ax.tick_params(axis="x", pad=16)
    ax.set_xticks(range(len(lengths)), lengths)
    ax.set_xlabel("Độ dài run trung bình (ký tự)", color=INK, fontsize=15, labelpad=9)
    ax.set_ylabel("Thời gian tính toán (ms)", color=INK, fontsize=15, labelpad=9)
    save(fig, out / "density.png")


def plot_distribution(rows, out):
    names = {"uniform": "Đều", "random": "Ngẫu nhiên", "half": "Nửa đầu",
             "third": "1/3 đầu", "sixth": "1/6 đầu"}
    modes = {"static": COLORS["static"], "dynamic": "#008071"}
    factor = next(r["factor"] for r in rows if r["mode"] == "dynamic")
    data = {(r["distribution"], r["mode"]): r for r in rows}
    fig, axes = plt.subplots(1, 2, figsize=(12, 8.5), sharey=True)
    fig.subplots_adjust(left=.17, right=.975, top=.70, bottom=.085, wspace=.1)
    report_header(fig, "Cân bằng tải theo phân bố đầu run",
           f"32 MiB, mật độ 6,25%, 6 luồng, k = {factor}, trung vị {rows[0]['repeat']} lượt",
           [Patch(color=c, label=m.capitalize()) for m, c in modes.items()])
    for ax, key, title in zip(axes, ("compute_median_ms", "balance_median"),
                              ("Thời gian nén (ms)", "Cân bằng tải ở pha 3 (%)")):
        style(ax, "x")
        ax.set_title(title, color=INK, fontsize=16, weight="bold", pad=14)
        for j, (mode, color) in enumerate(modes.items()):
            values = [data[name, mode][key] for name in names]
            y = [i + (j - .5)*.35 for i in range(len(names))]
            bars = ax.barh(y, values, height=.29, color=color)
            fmt = ".1%" if key == "balance_median" else ".2f"
            ax.bar_label(bars, labels=[decimal(v, fmt) for v in values],
                         padding=5, color=INK, fontsize=13, weight="bold")
        for i in range(1, len(names)):
            ax.axhline(i-.5, color=GRID, lw=.8)
    axes[0].set_yticks(range(len(names)), names.values())
    axes[0].set_ylim(len(names)-.5, -.5)
    axes[0].set_xlim(0, axes[0].dataLim.xmax*1.28)
    axes[0].xaxis.set_major_locator(MaxNLocator(5))
    axes[1].set_xlim(0, 1.27)
    axes[1].set_xticks([0, .25, .5, .75, 1])
    axes[1].xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    save(fig, out / "distribution.png")


def pair_figure(title, subtitle, labels):
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    fig.subplots_adjust(left=.075, right=.965, top=.68, bottom=.16, wspace=.23)
    header(fig, title, subtitle, line_legend())
    for ax, label in zip(axes, labels):
        style(ax)
        ax.set_title(label, fontsize=14, color=INK, weight="bold", pad=15)
    return fig, axes


def plot_memory(rows, out):
    details = out / "details"
    details.mkdir(exist_ok=True)
    for series in ("size", "density"):
        by_size = series == "size"
        condition = "Mật độ 6,25%, phân bố ngẫu nhiên" if by_size else "32 MiB, đầu run cách đều"
        fig, (space, cost) = pair_figure(
            "Bộ nhớ và chi phí cấp phát",
            f"{condition}, tĩnh 6 luồng, {rows[0]['repeat']} lượt mỗi cấu hình",
            ("Dung lượng các vùng dữ liệu (MiB)", "Trung vị thời gian cấp phát và khởi tạo (ms)"))
        key = "n" if by_size else "mean_run_length"
        for mode in LINES:
            group = sorted((r for r in rows if r["series"] == series and r["mode"] == mode),
                           key=lambda r: r[key])
            labels = [int(r[key] / (2**20 if by_size else 1)) for r in group]
            x = range(len(group))
            # Khi size = capacity, tuần tự và tĩnh chỉ chênh vài byte.
            # Hình vuông rỗng vẫn nhìn thấy khi hai đường trùng nhau.
            marker = dict(LINES[mode])
            if mode == "seq":
                marker.update(ms=10, mfc="none", mew=1.5)
            space.plot(x, [r["buffer_bytes"]/2**20 for r in group], color=COLORS[mode], **marker)
            cost.plot(x, [r["allocation_median_ms"] for r in group], color=COLORS[mode], **LINES[mode])
        for ax in (space, cost):
            ax.set_yscale("log")
            ax.yaxis.set_major_locator(LogLocator(subs=(1, 3)))
            ax.yaxis.set_major_formatter(tick)
            ax.yaxis.set_minor_locator(NullLocator())
            ax.margins(y=.12)
            ax.set_xticks(x, labels)
            ax.set_xlabel("Kích thước đầu vào (MiB)" if by_size else "Độ dài run trung bình (ký tự)",
                          color=MUTED, labelpad=9, fontsize=12)
        save(fig, out / "memory.png" if by_size else details / "memory_density.png")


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


PLOTS = {"factor": (), "design": (plot_design,), "threads": (plot_threads,), "cores": (),
         "density": (plot_density,), "distribution": (plot_distribution,), "memory": ()}
EXTRA_PLOTS = {"threads": (plot_times,), "cores": (plot_cores,), "memory": (plot_memory,)}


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
    parser.add_argument("--details", action="store_true", help="Vẽ thêm thời gian, số lõi và bộ nhớ")
    args = parser.parse_args()
    directory = root / ("build/pilot" if args.pilot else "experiments/results")
    if not redraw(directory, args.details, args.design):
        parser.error(f"Chưa có CSV tổng hợp ở {directory / 'data'}")
