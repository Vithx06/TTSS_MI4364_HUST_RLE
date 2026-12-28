"""Sinh tệp benchmark bằng cùng bộ sinh C++ với chế độ RAM."""
import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import subprocess
from uuid import uuid4

DISTRIBUTIONS = ("uniform", "random", "half", "third", "sixth")


@dataclass(frozen=True)
class Dataset:
    n: int
    m: int
    distribution: str = "random"
    seed: int = 4364

    def arguments(self):
        return [str(self.n), str(self.m), self.distribution, str(self.seed)]


def add_options(parser):
    parser.add_argument("--size", type=int, default=32 * 1024**2, help="Số byte đầu vào")
    parser.add_argument("--runs", type=int, help="Số run, mặc định xấp xỉ n/16")
    parser.add_argument("--distribution", choices=DISTRIBUTIONS, default="random")
    parser.add_argument("--seed", type=int, default=4364)


def from_args(args):
    runs = args.runs if args.runs is not None else max(1, args.size // 16)
    return Dataset(args.size, runs, args.distribution, args.seed)


def generate_file(exe, data, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([exe, "generate", *data.arguments(), path], check=True)
    if path.stat().st_size != data.n:
        raise ValueError("Kích thước tệp sinh ra không đúng")


@contextmanager
def temporary_path(exe):
    path = exe.parent / f"rle-{uuid4().hex}.txt"
    try:
        yield path
    finally:
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    from run import build, EXE

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    add_options(parser)
    args = parser.parse_args()
    build()
    generate_file(EXE, from_args(args), args.output)
    print(f"Đã tạo tệp  {args.output.resolve()}")
