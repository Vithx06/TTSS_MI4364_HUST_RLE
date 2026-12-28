"""Biên dịch, kiểm thử và đo hiệu năng giải nén RLE."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "common"))
from test_cases import run_tests

BUILD = ROOT / "build"
EXE = BUILD / "decode.exe"
DATA = ROOT / "experiments"
DECODERS = ["sequential/decode.cpp", "parallel/decode.cpp"]
SOURCES = ["common/main.cpp", "../common/file_io.cpp", *DECODERS]
BENCH = BUILD / "bench_decode.exe"
BENCH_SOURCES = ["common/benchmark.cpp", "../common/file_io.cpp", "../encode/common/generate.cpp",
                 "../encode/sequential/encode.cpp", *DECODERS]
FLAGS = ["-std=c++17", "-Icommon", "-I../common", "-I../encode/common",
         "-O3", "-march=native", "-Wpedantic", "-Wall", "-Wextra", "-fopenmp"]
if os.name == "nt":
    FLAGS.append("-static")

DESCRIPTIONS = [
    "Tệp rỗng",  # TC01
    "Một ký tự",  # TC02
    "Một run dài 5",  # TC03
    "Hai dòng gồm nhiều run",  # TC04
    "Các ký tự khác nhau",  # TC05
    "Hai ký tự xen kẽ",  # TC06
    "Độ dài có hai chữ số",  # TC07
    "Khoảng trắng giữa hai run",  # TC08
    "Hai dòng độc lập",  # TC09
    "Dòng trống giữa hai dòng cùng ký tự",  # TC10
    "Run dài và run ngắn",  # TC11
    "Các run cùng độ dài",  # TC12
    "Ba run liên tiếp",  # TC13
    "Độ dài lẻ",  # TC14
    "Độ dài chẵn và lẻ",  # TC15
    "Một run dài 24",  # TC16
    "Nhiều run ngắn ở cuối",  # TC17
    "Nhiều run ngắn ở đầu",  # TC18
    "Run dài giữa hai ký tự giống nhau",  # TC19
    "Độ dài có 3, 2 và 1 chữ số",  # TC20
]


def build(force=False, benchmark=False):
    sources, exe = (BENCH_SOURCES, BENCH) if benchmark else (SOURCES, EXE)
    files = [ROOT / name for name in sources] + list(ROOT.glob("common/*.hpp"))
    if benchmark:
        files += list((ROOT.parent / "encode/common").glob("*.hpp"))
    files += list((ROOT.parent / "common").glob("*.hpp")) + [Path(__file__)]
    if not force and exe.exists() and all(f.stat().st_mtime <= exe.stat().st_mtime for f in files):
        return
    compiler = shutil.which("g++")
    if not compiler:
        raise ValueError("Không tìm thấy g++ trong PATH.")
    env = os.environ.copy()
    env["PATH"] = str(Path(compiler).parent) + os.pathsep + env["PATH"]
    BUILD.mkdir(exist_ok=True)
    subprocess.run([compiler, *FLAGS, *sources, "-o", exe], cwd=ROOT, env=env, check=True)
    print(f"Đã biên dịch {exe}", flush=True)


def check(version="all", threads=None):
    build()
    configs = []
    if version in ("all", "seq"):
        configs.append(("seq", 1, [EXE, "seq", "1"]))
    if version in ("all", "dynamic"):
        from bench_decode import selected_factor
        factor = selected_factor(DATA / "results")
        for count in ([threads] if threads else [1, 3, 8]):
            configs.append(("dynamic", count, [EXE, "--factor", str(factor), "dynamic", str(count)]))
    report = DATA / "results/data" if version == "all" and threads is None else BUILD / "test"
    return run_tests(DATA, DESCRIPTIONS, configs, report_dir=report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="Biên dịch chương trình giải nén")
    test = commands.add_parser("test", help="Kiểm thử 20 tệp cố định")
    test.add_argument("version", nargs="?", choices=["all", "seq", "dynamic"], default="all")
    test.add_argument("--threads", type=int)
    commands.add_parser("all", help="Chọn hệ số, kiểm thử, đo hiệu năng và vẽ biểu đồ giải nén")
    factor = commands.add_parser("factor", help="Chọn hệ số chia khối của Dynamic")
    factor.add_argument("--pilot", action="store_true", help="Chạy 2 vòng vào build/pilot")
    bench = commands.add_parser("bench", help="So sánh tuần tự và Dynamic theo kích thước và số luồng")
    bench.add_argument("--pilot", action="store_true", help="Chạy 2 vòng vào build/pilot")
    distribution = commands.add_parser("distribution", help="So sánh ba phân bố độ dài run ở 32 MiB")
    distribution.add_argument("--pilot", action="store_true", help="Chạy 2 vòng vào build/pilot")
    parser.set_defaults(pilot=False)
    args = parser.parse_args()
    if args.command in ("all", "factor", "bench", "distribution"):
        from bench_decode import experiment
        build(benchmark=True)
        out = BUILD / "pilot" if args.pilot else DATA / "results"
        repeat = 2 if args.pilot else 10
        if args.command in ("all", "factor"):
            experiment(BENCH, out, repeat, FLAGS, "factor")
        if args.command == "all" and not check():
            return 1
        if args.command in ("all", "bench"):
            experiment(BENCH, out, repeat, FLAGS)
        if args.command in ("all", "distribution"):
            experiment(BENCH, out, repeat, FLAGS, "distribution")
        return 0
    if args.command == "build":
        build(force=True)
        return 0
    if args.threads is not None and not 1 <= args.threads <= 256:
        parser.error("Số luồng phải thuộc [1, 256]")
    if args.version == "seq" and args.threads not in (None, 1):
        parser.error("Bản tuần tự chỉ dùng 1 luồng")
    return 0 if check(args.version, args.threads) else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, ImportError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
