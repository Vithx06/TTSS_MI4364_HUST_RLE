"""Biên dịch và kiểm thử giải nén RLE tuần tự."""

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
SOURCES = ["common/main.cpp", "../common/file_io.cpp", "sequential/decode.cpp", "parallel/decode.cpp"]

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
    print("Đã biên dịch build/decode.exe")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["build", "test"])
    args = parser.parse_args()
    build(force=args.command == "build")
    if args.command == "test" and not run_tests(DATA, DESCRIPTIONS, [("seq", 1, [EXE])]):
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
