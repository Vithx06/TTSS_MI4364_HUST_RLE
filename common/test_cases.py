"""Đọc test RLE và ghi kết quả kiểm thử cho cả nén và giải nén."""

import csv
from hashlib import sha256
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile


def cases(data, descriptions, selected=None):
    paths = [data / "testcases" / f"TC{i:02}.txt" for i in range(1, len(descriptions) + 1)]
    if selected:
        name = selected.upper()
        if name.startswith("TC") and name[2:].isdigit():
            paths = [p for p in paths if p.stem == f"TC{int(name[2:]):02}"]
        else:
            paths = []
    if not paths:
        raise ValueError(f"Không tìm thấy test {selected}")
    return paths


def expected(path):
    marker = b"# Expected:"
    answers = []
    count = 0
    with path.open("rb") as stream:
        for line in stream:
            line = line.rstrip(b"\r\n")
            if line.startswith(marker):
                value = line[len(marker):]
                if value and not value.startswith(b" "):
                    raise ValueError(f"{path.name} thiếu dấu cách sau # Expected:")
                answers.append(value[1:])
            elif answers:
                raise ValueError(f"{path.name} có dữ liệu sau đáp án")
            else:
                count += 1
    if count == 0 and answers == [b""]:
        return b""
    if not answers or len(answers) != count:
        raise ValueError(f"{path.name} cần một dòng # Expected: cho mỗi dòng đầu vào")
    return b"\n".join(answers) + b"\n"


def run(command, path, timed=False):
    with NamedTemporaryFile(dir=Path(command[0]).parent, delete=False) as temp:
        output = Path(temp.name)
    try:
        args = [*command, path, output]
        if timed:
            args.append("--time")
        result = subprocess.run(args, check=True, stdout=subprocess.PIPE)
        actual = output.read_bytes().replace(b"\r\n", b"\n")
        return actual, float(result.stdout) if result.stdout else None
    finally:
        output.unlink(missing_ok=True)


def display(value):
    if len(value) > 120:
        return f"{len(value)} bytes, sha256={sha256(value).hexdigest()}"
    return value.removesuffix(b"\n").decode("ascii", errors="backslashreplace").replace("\n", r"\n")


def run_tests(data, descriptions, configurations, *, report_dir=None):
    rows = []
    for path, label in zip(cases(data, descriptions), descriptions):
        answer = expected(path)
        summary = display(answer)
        for mode, threads, command in configurations:
            try:
                actual, _ = run(command, path)
                ok = actual == answer
                value = display(actual)
                detail = "" if ok else "Kết quả khác đáp án"
            except subprocess.CalledProcessError as error:
                ok, value, detail = False, "", f"Mã thoát {error.returncode}"
            status = "PASS" if ok else "FAIL"
            rows.append([path.stem, mode, threads, summary, value, status, label, detail])
            print(path.stem, mode, threads, status, detail)

    report = (report_dir or data / "results") / "correctness.csv"
    report.parent.mkdir(parents=True, exist_ok=True)
    with report.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["case", "mode", "threads", "expected", "actual", "status", "description", "detail"])
        writer.writerows(rows)
    passed = sum(row[5] == "PASS" for row in rows)
    print(f"Đạt {passed}/{len(rows)} lượt kiểm thử. Kết quả lưu tại {report}")
    return passed == len(rows)
