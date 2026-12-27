"""Biên dịch, kiểm thử và so sánh RLE từ thư mục gốc dự án."""

# Mở PowerShell ở thư mục chứa run.py. Sao chép lệnh từ chữ python.
#
# python run.py build                   # Biên dịch tất cả thuật toán
# python run.py test sequential encode  # Kiểm thử nén tuần tự
# python run.py test sequential decode  # Kiểm thử giải nén tuần tự
# python run.py test parallel encode    # Kiểm thử nén song song
# python run.py test opt encode         # Kiểm thử nén song song tối ưu
#
# python run.py compare                 # So sánh thời gian nén trên tất cả test
# python run.py compare large           # Đo TC11 đến TC15
# python run.py compare TC5             # Chỉ so sánh TC5
# python run.py compare TC5 --threads 8 # Chạy TC5 với 8 luồng thay vì 4 luồng mặc định

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
EXE = BUILD / "rle.exe"
DATA = ROOT / "data"
SOURCES = ["common/main.cpp", "common/file_io.cpp", "sequential/encode.cpp",
           "sequential/decode.cpp", "parallel/encode.cpp",
           "parallel/encode_prefix_opt.cpp"]
OUTPUT = {"sequential-encode": "encode_sequential.txt",
          "parallel-encode": "encode_parallel.txt",
          "parallel-prefix-encode": "encode_parallel_prefix_opt.txt",
          "sequential-decode": "decode_sequential.txt"}


def build(force=False):
    files = [ROOT / name for name in SOURCES] + list(ROOT.glob("*/*.hpp")) + [Path(__file__)]
    if not force and EXE.exists() and all(f.stat().st_mtime <= EXE.stat().st_mtime for f in files):
        return
    compiler = shutil.which("g++")
    if not compiler:
        raise ValueError("Không tìm thấy g++ trong PATH.")
    env = os.environ.copy()
    env["PATH"] = str(Path(compiler).parent) + os.pathsep + env["PATH"]
    BUILD.mkdir(exist_ok=True)
    flags = ["-std=c++17", "-O2", "-Wall", "-Wextra", "-fopenmp"]
    if os.name == "nt":
        flags.append("-static")
    subprocess.run([compiler, *flags, *SOURCES, "-o", EXE], cwd=ROOT, env=env, check=True)
    print("Đã biên dịch build/rle.exe")


def case_id(path):
    return path.stem.split("_")[-1]


def cases(operation, selected=None):
    folder = DATA / ("test_" + operation)
    tests = [p for p in folder.glob(f"{operation}_TC*.txt") if p.stem[len(operation)+3:].isdigit()]
    if selected and selected.lower() == "large":
        tests = [folder / f"{operation}_TC{i}.txt" for i in range(11, 16)]
    elif selected:
        tests = [p for p in tests if case_id(p) == selected.upper()]
    if not tests:
        raise ValueError(f"Không tìm thấy {selected or 'test'} trong {folder.name}")
    return sorted(tests, key=lambda p: int(case_id(p)[2:]))


def expected(path):
    lines = path.read_bytes().replace(b"\r\n", b"\n").split(b"\n")
    marker = b"# Ket qua mong doi:"
    if marker not in lines:
        raise ValueError(f"{path.name} thiếu chú thích kết quả mong đợi")
    comments = lines[lines.index(marker) + 1:]
    if comments and comments[-1] == b"":
        comments.pop()
    if not comments or any(not line.startswith(b"# ") for line in comments):
        raise ValueError(f"{path.name} có chú thích sai định dạng")
    if comments == [b"# (rong)"]:
        return b""
    return b"".join(line[2:] + b"\n" for line in comments)


def run(algorithm, path, threads, timed=False):
    output = DATA / "output" / OUTPUT[algorithm]
    output.parent.mkdir(exist_ok=True)
    cmd = [EXE, algorithm, path, output]
    if timed:
        cmd.append("--time")
    env = dict(os.environ, OMP_NUM_THREADS=str(threads), OMP_DYNAMIC="FALSE")
    result = subprocess.run(cmd, env=env, check=True, stdout=subprocess.PIPE)
    actual = output.read_bytes().replace(b"\r\n", b"\n")
    return actual, float(result.stdout) if result.stdout else None


def test(algorithm, threads):
    tests = cases(algorithm.split("-")[-1])
    passed = 0
    for path in tests:
        actual, _ = run(algorithm, path, threads)
        ok = actual == expected(path)
        print(case_id(path), "PASS" if ok else "FAIL")
        passed += ok
    print(f"{algorithm} đạt {passed}/{len(tests)} test")
    return passed == len(tests)


def compare(selected, threads):
    print(f"Nén RLE với {threads} luồng OpenMP. Đơn vị µs mỗi lượt.")
    print(f"{'Test':<7}{'Tuần tự':>11}{'Gốc':>12}{'Opt':>12}  {'Speedup (Gốc / Opt)':>20}")
    for path in cases("encode", selected):
        raw, seq = run("sequential-encode", path, threads, timed=True)
        par_orig, t_orig = run("parallel-encode", path, threads, timed=True)
        par_pref, t_pref = run("parallel-prefix-encode", path, threads, timed=True)
        if raw != par_orig or raw != par_pref or raw != expected(path):
            raise ValueError(f"{path.name} sai kết quả nén")
        if seq is None or t_orig is None or t_pref is None:
            print(f"{case_id(path):<7}File rỗng, bỏ qua đo thời gian")
        else:
            s_orig = f"{seq/t_orig:.2f}x"
            s_pref = f"{seq/t_pref:.2f}x"
            print(f"{case_id(path):<7}{seq:11.1f}{t_orig:12.1f}{t_pref:12.1f}  {s_orig:>8} / {s_pref:>8}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build", help="Biên dịch tất cả thuật toán")
    check = commands.add_parser("test", help="Chạy tất cả test của một thuật toán")
    check.add_argument("version", choices=["sequential", "parallel", "opt", "parallel-prefix"])
    check.add_argument("operation", choices=["encode", "decode"])
    bench = commands.add_parser("compare", help="So sánh thời gian nén")
    bench.add_argument("case", nargs="?", help="TC5, large hoặc bỏ trống để chạy tất cả")
    for sub in (check, bench):
        sub.add_argument("--threads", type=int, default=4, help="Số luồng OpenMP, mặc định 4")

    args = parser.parse_args()
    if args.command == "build":
        build(force=True)
        return 0
    if args.threads < 1:
        parser.error("Số luồng phải lớn hơn 0")
    if args.command == "test":
        version = "parallel-prefix" if args.version == "opt" else args.version
        algorithm = version + "-" + args.operation
        if algorithm not in OUTPUT:
            parser.error("Chưa có giải nén song song")
        build()
        return 0 if test(algorithm, args.threads) else 1
    build()
    compare(args.case, args.threads)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
