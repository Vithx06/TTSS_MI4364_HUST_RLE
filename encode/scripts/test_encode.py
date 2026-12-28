"""Kiểm thử và so sánh các bản nén trên 20 test cố định."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "common"))
from test_cases import cases, expected, run, run_tests

DATA = ROOT / "experiments"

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


def check_algorithms(exe, version, threads, out=DATA / "results"):
    from balance import selected
    factor = selected(out)
    report = out / "data" if version == "all" and threads is None else ROOT / "build/test"
    modes = THREADS if version == "all" else [version]
    configs = []
    for mode in modes:
        counts = (threads,) if threads and mode != "seq" else THREADS[mode]
        for count in counts:
            opts = ["--factor", str(factor)] if mode == "dynamic" else []
            configs.append((mode, count, [exe, *opts, mode, str(count)]))
    passed = run_tests(DATA, DESCRIPTIONS, configs, report_dir=report)
    (report / "correctness_factor.txt").write_text(str(factor), encoding="utf-8")
    return passed


def compare(exe, selected, threads):
    print(f"Nén RLE với {threads} luồng OpenMP. Đơn vị µs mỗi lượt.")
    print(f"{'Test':<7}{'Tuần tự':>11}{'Tĩnh':>12}{'Speedup':>12}")
    for path in cases(DATA, DESCRIPTIONS, selected):
        raw, seq = run([exe, "seq", "1"], path, timed=True)
        static_result, static_time = run([exe, "static", str(threads)], path, timed=True)
        if raw != static_result or raw != expected(path):
            raise ValueError(f"{path.name} sai kết quả nén")
        if seq is None or static_time is None:
            print(f"{path.stem:<7}File rỗng, bỏ qua đo thời gian")
        else:
            speedup = f"{seq/static_time:.3g}x"
            print(f"{path.stem:<7}{seq:11.1f}{static_time:12.1f}{speedup:>12}")
