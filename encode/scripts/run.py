"""Biên dịch, kiểm thử và so sánh các thuật toán nén RLE."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "common"))
from test_cases import cases, expected, run, run_tests

BUILD = ROOT / "build"
EXE = BUILD / "encode.exe"
DATA = ROOT / "experiments"
SOURCES = ["common/main.cpp", "../common/file_io.cpp", "sequential/encode.cpp",
           "parallel/encode_base.cpp", "parallel/encode_static.cpp",
           "parallel/encode_dynamic.cpp"]

THREADS = {"seq": (1,), "base": (1, 3, 8), "static": (1, 3, 8), "dynamic": (1, 3, 8)}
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
    "Run đi qua nhiều biên phân hoạch",  # TC11
    "8 ký tự cho 8 luồng",  # TC12
    "Đầu run trùng biên khi chia 3 khối",  # TC13
    "Chia 3 dư 1 và ít ký tự hơn 8 luồng",  # TC14
    "Chia 3 dư 2",  # TC15
    "Một run phủ toàn bộ 24 ký tự",  # TC16
    "Đầu run tập trung ở cuối",  # TC17
    "Đầu run tập trung ở đầu",  # TC18
    "Run ở giữa đi qua nhiều khối",  # TC19
    "Độ dài có 3, 2 và 1 chữ số",  # TC20
]


def build(force=False):
    files = [ROOT / name for name in SOURCES] + list(ROOT.glob("common/*.hpp"))
    files += list((ROOT.parent / "common").glob("*.hpp")) + [Path(__file__)]
    if not force and EXE.exists() and all(f.stat().st_mtime <= EXE.stat().st_mtime for f in files):
        return
    compiler = shutil.which("g++")
    if not compiler:
        raise ValueError("Không tìm thấy g++ trong PATH.")
    env = os.environ.copy()
    env["PATH"] = str(Path(compiler).parent) + os.pathsep + env["PATH"]
    BUILD.mkdir(exist_ok=True)
    flags = ["-std=c++17", "-Icommon", "-I../common", "-O2", "-Wall", "-Wextra", "-fopenmp"]
    if os.name == "nt":
        flags.append("-static")
    subprocess.run([compiler, *flags, *SOURCES, "-o", EXE], cwd=ROOT, env=env, check=True)
    print("Đã biên dịch build/encode.exe")


def compare(selected, threads):
    print(f"Nén RLE với {threads} luồng OpenMP. Đơn vị µs mỗi lượt.")
    print(f"{'Test':<7}{'Tuần tự':>11}{'Gốc':>12}{'Static':>12}  {'Speedup (Gốc / Static)':>20}")
    for path in cases(DATA, DESCRIPTIONS, selected):
        raw, seq = run([EXE, "seq", "1"], path, timed=True)
        par_orig, t_orig = run([EXE, "base", str(threads)], path, timed=True)
        par_pref, t_pref = run([EXE, "static", str(threads)], path, timed=True)
        if raw != par_orig or raw != par_pref or raw != expected(path):
            raise ValueError(f"{path.name} sai kết quả nén")
        if seq is None or t_orig is None or t_pref is None:
            print(f"{path.stem:<7}File rỗng, bỏ qua đo thời gian")
        else:
            s_orig = f"{seq/t_orig:.2f}x"
            s_pref = f"{seq/t_pref:.2f}x"
            print(f"{path.stem:<7}{seq:11.1f}{t_orig:12.1f}{t_pref:12.1f}  {s_orig:>8} / {s_pref:>8}")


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

    args = parser.parse_args()
    if args.command == "build":
        build(force=True)
        return 0
    if args.threads is not None and args.threads < 1:
        parser.error("Số luồng phải lớn hơn 0")
    if args.command == "test":
        build()
        modes = THREADS if args.version == "all" else [args.version]
        configs = []
        for mode in modes:
            counts = (args.threads,) if args.threads and mode != "seq" else THREADS[mode]
            for count in counts:
                configs.append((mode, count, [EXE, mode, str(count)]))
        return 0 if run_tests(DATA, DESCRIPTIONS, configs) else 1
    build()
    compare(args.case, args.threads)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
