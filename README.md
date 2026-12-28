# ĐỀ TÀI RIÊNG: XÂY DỰNG CHƯƠNG TRÌNH NÉN VÀ GIẢI NÉN RUN-LENGTH ENCODING SONG SONG SỬ DỤNG PREFIX SUM

**Dự án cuối kỳ môn: Tính toán song song - MI4364**  
**Nhóm: 22**  
**Mã lớp học: 174400**  
**Học kỳ: 20261**

## Mục lục

1. [Tổng quan bài toán](#1-tổng-quan-bài-toán)
2. [Môi trường phát triển](#2-môi-trường-phát-triển)
3. [Cấu trúc dự án](#3-cấu-trúc-dự-án)
4. [Hướng dẫn chạy](#4-hướng-dẫn-chạy)
5. [Kết quả đạt được](#5-kết-quả-đạt-được)
6. [Giấy phép](#6-giấy-phép)

## 1. Tổng quan bài toán

Run-Length Encoding (RLE) là phương pháp nén không mất dữ liệu. Mỗi dãy ký tự giống nhau liên tiếp được gọi là một *run*. Chương trình lưu số lần lặp và ký tự của từng run. Ví dụ, chuỗi `AAAABBC` được nén thành `4A2B1C`. Khi giải nén, chương trình đọc lần lượt các cặp này để khôi phục chuỗi ban đầu.

Dự án triển khai RLE bằng C++ và OpenMP để so sánh thời gian xử lý tuần tự và song song. Khi chia dữ liệu thành nhiều khối, mỗi khối có thể tạo ra lượng dữ liệu đầu ra khác nhau. Chương trình dùng Prefix Sum để cộng dồn kích thước đầu ra của các khối trước đó, từ đó xác định vị trí ghi của từng khối và giữ đúng thứ tự dữ liệu.

Phần nén gồm bản tuần tự và ba bản song song Base, Static, Dynamic. Phần giải nén gồm bản tuần tự và bản song song Dynamic. Với Static, công việc được phân trước cho từng luồng. Với Dynamic, luồng xử lý xong một khối có thể nhận tiếp khối khác.

## 2. Môi trường phát triển

Nhóm dùng cùng một máy để đo hiệu năng nén và giải nén RLE.

| Thành phần | Công cụ / Thông số |
| :--- | :--- |
| Hệ điều hành | Windows 11 64 bit |
| Bộ xử lý | AMD Ryzen 5 7535HS, 6 lõi vật lý, 12 luồng logic |
| Bộ nhớ RAM | 16 GB |
| Môi trường phát triển | Visual Studio Code |
| Ngôn ngữ lập trình | C++17, Python 3.14.3 |
| Trình biên dịch | GCC 16.2.0 (MSYS2) |
| Cờ biên dịch chính | `-std=c++17 -O3 -march=native -fopenmp -static` |
| Thư viện tính toán song song | OpenMP 5.2 (`_OPENMP = 202111`), GNU libgomp |
| Đo thời gian | `std::chrono::steady_clock` |
| Thư viện vẽ biểu đồ | Matplotlib 3.10.8 |
| Quản lý mã nguồn | Git và GitHub |

Cấu hình chi tiết được lưu trong tệp `environment.json` của từng phần [nén](encode/experiments/results/data/environment.json) và [giải nén](decode/experiments/results/data/environment.json).

## 3. Cấu trúc dự án

```text
TTSS_MI4364_HUST_RLE/     # Thư mục gốc của dự án
├── common/               # Cấu trúc Run, đọc ghi tệp và tiện ích dùng chung
├── encode/               # Nén RLE
│   ├── common/           # Mã dùng chung cho các phiên bản nén
│   ├── sequential/       # Nén tuần tự
│   ├── parallel/         # Nén song song Base, Static và Dynamic
│   ├── scripts/          # Các script kiểm thử và đo hiệu năng nén
│   │   └── run.py        # Biên dịch và chạy phần nén
│   └── experiments/      # Thực nghiệm nén
│       ├── testcases/    # Dữ liệu kiểm thử nén
│       └── results/      # Số liệu và biểu đồ nén
├── decode/               # Giải nén RLE
│   ├── common/           # Mã dùng chung cho các phiên bản giải nén
│   ├── sequential/       # Giải nén tuần tự
│   ├── parallel/         # Giải nén song song Dynamic
│   ├── scripts/          # Các script kiểm thử và đo hiệu năng giải nén
│   │   └── run.py        # Biên dịch và chạy phần giải nén
│   └── experiments/      # Thực nghiệm giải nén
│       ├── testcases/    # Dữ liệu kiểm thử giải nén
│       └── results/      # Số liệu và biểu đồ giải nén
├── AI_USAGE.md           # Khai báo sử dụng AI
├── LICENSE               # Giấy phép MIT
└── README.md             # Giới thiệu dự án và hướng dẫn chạy
```

## 4. Hướng dẫn chạy

Mở PowerShell tại thư mục gốc của dự án. Cài Matplotlib nếu chưa có bằng lệnh `python -m pip install matplotlib`.

Chạy lần lượt hai lệnh sau để kiểm thử, đo hiệu năng và vẽ biểu đồ cho phần nén và giải nén.

```powershell
python -X utf8 encode/scripts/run.py all
python -X utf8 decode/scripts/run.py all
```

Để chạy riêng từng nhóm, thay `all` bằng tên nhóm tương ứng.

| Nhóm | Nội dung | Áp dụng |
|---|---|---|
| `test` | Kiểm thử | Nén và giải nén |
| `bench` | Thời gian, hệ số tăng tốc và hiệu suất | Nén và giải nén |
| `factor` | Hệ số chia khối | Nén và giải nén |
| `distribution` | Phân bố dữ liệu | Nén và giải nén |
| `design` | So sánh các phiên bản thuật toán | Nén |
| `cores` | Số lõi vật lý | Nén |
| `density` | Mật độ run và tỷ lệ nén | Nén |
| `memory` | Bộ nhớ và thời gian cấp phát | Nén |

Nhóm `cores` cần Windows và Python 64 bit cùng ít nhất 6 lõi vật lý. Chạy lại một nhóm sẽ ghi đè kết quả cũ của nhóm đó.

## 5. Kết quả đạt được

- Nén đạt 200/200 lượt kiểm thử, giải nén đạt 80/80 lượt kiểm thử.
- Với dữ liệu 32 MiB và 6 luồng, tốc độ tính toán của bản nén Static đạt 3,93 lần và bản giải nén Dynamic đạt 2,32 lần so với bản tuần tự tương ứng.

## 6. Giấy phép

Mã nguồn do nhóm viết được phát hành theo [giấy phép MIT](LICENSE). Các thư viện sử dụng trong dự án có giấy phép riêng.

| Thư viện | Mục đích sử dụng | Giấy phép |
|---|---|---|
| GNU libgomp | Chạy các vùng song song OpenMP | [GPL phiên bản 3 trở lên](https://gcc.gnu.org/onlinedocs/libgomp/Copying.html) kèm [GCC Runtime Library Exception 3.1](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html) |
| GNU libstdc++ | Cung cấp thư viện chuẩn C++ | [GPL phiên bản 3 kèm GCC Runtime Library Exception 3.1](https://gcc.gnu.org/onlinedocs/libstdc++/manual/license.html) |
| Thư viện chuẩn Python 3.14 | Chạy kiểm thử, đo thời gian và tổng hợp số liệu | [PSF License Version 2](https://docs.python.org/3.14/license.html) |
| Matplotlib 3.10.8 | Vẽ biểu đồ thực nghiệm | [Matplotlib License](https://matplotlib.org/3.10.8/project/license.html) |
