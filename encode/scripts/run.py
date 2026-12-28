"""Biên dịch, kiểm thử và so sánh các thuật toán nén RLE."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from test_encode import THREADS, compare, check_algorithms
from benchmark import MODES, experiment, trials, summarize, save_csv
from generate import add_options, from_args, generate_file, temporary_path


ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
EXE = BUILD / "encode.exe"
MEMORY_EXE = BUILD / "encode_memory.exe"
BALANCE_EXE = BUILD / "encode_balance.exe"
EXPERIMENTS = {"factor": "factor", "design": "design", "bench": "threads", "cores": "cores", "density": "density",
               "distribution": "distribution", "memory": "memory"}
SOURCES = ["common/main.cpp", "common/generate.cpp", "common/measurement.cpp",
           "../common/file_io.cpp", "sequential/encode.cpp",
           "parallel/encode_base.cpp", "parallel/encode_static.cpp",
           "parallel/encode_dynamic.cpp"]


FLAGS = ["-std=c++17", "-Icommon", "-I../common", "-O3", "-march=native",
         "-Wpedantic", "-Wall", "-Wextra", "-fopenmp"]
if os.name == "nt":
    FLAGS.append("-static")


def build(force=False, exe=EXE, flags=FLAGS, *, quiet=False):
    files = [ROOT / name for name in SOURCES] + list(ROOT.glob("common/*.hpp"))
    files += list((ROOT.parent / "common").glob("*.hpp")) + [Path(__file__)]
    if not force and exe.exists() and all(f.stat().st_mtime <= exe.stat().st_mtime for f in files):
        return
    compiler = shutil.which("g++")
    if not compiler:
        raise ValueError("Không tìm thấy g++ trong PATH.")
    env = os.environ.copy()
    env["PATH"] = str(Path(compiler).parent) + os.pathsep + env["PATH"]
    BUILD.mkdir(exist_ok=True)
    subprocess.run([compiler, *flags, *SOURCES, "-o", exe], cwd=ROOT, env=env, check=True)
    if not quiet:
        print(f"Đã biên dịch  {exe.resolve()}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="Biên dịch tất cả thuật toán")
    check = commands.add_parser("test", help="Chạy tất cả test của một thuật toán")
    check.add_argument("version", nargs="?", default="all", choices=["all", *THREADS])
    bench = commands.add_parser("compare", help="So sánh thời gian nén")
    bench.add_argument("case", nargs="?", help="TC05 hoặc bỏ trống để chạy tất cả")
    check.add_argument("--threads", type=int, help="Chỉ kiểm thử song song với số luồng này")
    bench.add_argument("--threads", type=int, default=4, help="Số luồng OpenMP, mặc định 4")

    create = commands.add_parser("generate", help="Sinh tệp đầu vào A-Z, không ghi đè")
    create.add_argument("output", type=Path)
    add_options(create)
    measure = commands.add_parser("measure", help="Đo thử một cấu hình, trả JSON")
    measure.add_argument("mode", choices=[*MODES, "dynamic"])
    measure.add_argument("--threads", type=int)
    measure.add_argument("--source", choices=["gen", "file"], default="gen")
    measure.add_argument("--repeat", type=int, default=10, help="Số tiến trình độc lập")
    measure.add_argument("--csv", type=Path, help="Lưu từng lượt đo")
    add_options(measure)
    for name, help_text in [("bench", "Đo theo kích thước và số luồng"),
                            ("design", "Đối chiếu riêng seq, base và static trên dữ liệu trong RAM"),
                            ("cores", "Đo trên 2, 4 và 6 lõi vật lý Windows"),
                            ("density", "Đo theo 8 mức mật độ đầu run"),
                            ("factor", "Chọn hệ số chia nhỏ cho Dynamic"),
                            ("distribution", "Đo thời gian và cân bằng tải theo 5 phân bố đầu run"),
                            ("memory", "Đo dung lượng và chi phí cấp phát bằng bản biên dịch riêng"),
                            ("all", "Khảo sát k, kiểm thử, lưu dữ liệu và vẽ biểu đồ")]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--pilot", action="store_true", help=f"Chạy thử 2 vòng, lưu ở {BUILD / 'pilot'}")

    measure.add_argument("--factor", type=int, help="Hệ số chia khối của Dynamic")
    args = parser.parse_args()
    if args.command == "build":
        build(force=True)
        return 0
    if args.command != "memory":
        # Giữ stdout của measure chỉ chứa JSON.
        build(quiet=args.command == "measure")
    if args.command in EXPERIMENTS or args.command == "all":
        out = BUILD / "pilot" if args.pilot else ROOT / "experiments/results"
        for name, section in EXPERIMENTS.items():
            if args.command not in (name, "all"):
                continue
            exe, flags = EXE, FLAGS
            profile = None
            if name == "distribution":
                balance_flags = [*FLAGS, "-DRLE_PROFILE_BALANCE"]
                build(exe=BALANCE_EXE, flags=balance_flags)
                profile = BALANCE_EXE, balance_flags
            if name == "memory":
                exe, flags = MEMORY_EXE, [*FLAGS, "-DRLE_PROFILE_MEMORY"]
                build(exe=exe, flags=flags)
            experiment(exe, flags, section, out, args.pilot, profile)
            if name == "factor" and args.command == "all":
                if not check_algorithms(EXE, "all", None, out):
                    return 1
        print(f"Thông tin môi trường đo  {out / 'data' / 'environment.json'}")
        if args.command == "all":
            print(f"Dữ liệu  {out / 'data'}")
            print(f"Biểu đồ  {out / 'plots'}")
        return 0
    if args.command == "generate":
        generate_file(EXE, from_args(args), args.output)
        print(f"Đã tạo tệp  {args.output.resolve()}")
        return 0
    if args.threads is not None and not 1 <= args.threads <= 256:
        parser.error("Số luồng phải thuộc [1, 256]")
    if args.command == "test":
        return 0 if check_algorithms(EXE, args.version, args.threads) else 1
    if args.command == "compare":
        compare(EXE, args.case, args.threads)
        return 0

    if args.repeat < 1 or (args.mode == "seq" and args.threads not in (None, 1)):
        parser.error("Cần ít nhất một lượt đo và đúng một luồng cho seq")
    threads = args.threads or (1 if args.mode == "seq" else 6)
    if args.factor is not None and (args.mode != "dynamic" or not 1 <= args.factor <= 256):
        parser.error("--factor từ 1 đến 256 chỉ dùng cho Dynamic")
    from balance import selected
    factor = None
    if args.mode == "dynamic":
        factor = args.factor or selected(ROOT / "experiments/results")
    data = from_args(args)
    with temporary_path(EXE) as temp:
        path = temp if args.source == "file" else None
        if path:
            generate_file(EXE, data, path)
        rows = list(trials(EXE, [(args.mode, threads)], data, path, args.repeat, factor=factor))
        if factor:
            for row in rows:
                row["factor"] = factor
    if args.csv:
        save_csv(args.csv, rows)
        print(f"Đã lưu CSV  {args.csv.resolve()}", file=sys.stderr)
    print(json.dumps({"summary": summarize(rows), "samples": rows}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, ImportError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
