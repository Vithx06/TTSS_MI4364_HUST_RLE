"""Biên dịch, kiểm thử và so sánh các thuật toán nén RLE."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

from generate import add_options, from_args, generate_file
from test_encode import THREADS, compare, check_algorithms

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
EXE = BUILD / "encode.exe"
MEMORY_EXE = BUILD / "encode_memory.exe"
BALANCE_EXE = BUILD / "encode_balance.exe"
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
    args = parser.parse_args()
    if args.command == "build":
        build(force=True)
        return 0
    if args.command == "generate":
        build()
        generate_file(EXE, from_args(args), args.output)
        print(f"Đã tạo tệp  {args.output.resolve()}")
        return 0
    if args.threads is not None and not 1 <= args.threads <= 256:
        parser.error("Số luồng phải lớn hơn 0")
    if args.command == "test":
        build()
        return 0 if check_algorithms(EXE, args.version, args.threads) else 1
    build()
    compare(EXE, args.case, args.threads)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
