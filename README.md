# ĐỀ TÀI RIÊNG: XÂY DỰNG CHƯƠNG TRÌNH NÉN VÀ GIẢI NÉN RUN-LENGTH ENCODING SONG SONG SỬ DỤNG PREFIX SUM

**Dự án cuối kỳ môn: Tính toán song song - MI4364**  
**Nhóm: 22**  
**Mã lớp học: 174400**  
**Học kỳ: 20261**

## Mục lục

1. [Tổng quan bài toán](#1-tổng-quan-bài-toán)
2. [Môi trường phát triển](#2-môi-trường-phát-triển)
3. [Cấu trúc chương trình](#3-cấu-trúc-chương-trình)
4. [Hướng dẫn chạy chương trình](#4-hướng-dẫn-chạy-chương-trình)
5. [Kiểm thử chương trình](#5-kiểm-thử-chương-trình)
6. [Đánh giá hiệu năng](#6-đánh-giá-hiệu-năng)
7. [Khai báo sử dụng AI](#7-khai-báo-sử-dụng-ai)
8. [Kết quả đạt được](#8-kết-quả-đạt-được)

## 1. Tổng quan bài toán

### 1.1. Giới thiệu

Chương trình xây dựng thuật toán nén và giải nén dữ liệu Run-Length Encoding (RLE) song song bằng C++, OpenMP và Prefix Sum, nhằm tối ưu thời gian xử lý dữ liệu.

### 1.2. Các khái niệm cơ bản

- **Run-Length Encoding (RLE):** Thuật toán nén dữ liệu bằng cách biểu diễn các phần tử liên tiếp giống nhau thành giá trị và số lần lặp.
- **Prefix Sum:** Phép tính tổng tiền tố, hỗ trợ xác định vị trí ghi dữ liệu đầu ra.
- **OpenMP:** Thư viện hỗ trợ lập trình song song trên CPU bằng nhiều luồng xử lý.

### 1.3. Mục tiêu

- Xây dựng thuật toán nén và giải nén RLE song song sử dụng Prefix Sum.
- Đảm bảo dữ liệu sau giải nén khớp với dữ liệu ban đầu.
- Đánh giá hiệu năng thông qua thời gian thực thi, tỷ lệ nén và thông lượng xử lý.

## 2. Môi trường phát triển

| Thành phần | Công cụ / Thông số |
| :--- | :--- |
| **Ngôn ngữ lập trình** | C++ |
| **Môi trường phát triển** | Visual Studio Code |
| **Thư viện tính toán song song** | OpenMP |
| **Trình biên dịch** | GCC |
| **Quản lý mã nguồn** | Git & GitHub |
| **Hệ điều hành** | Windows |

## 3. Cấu trúc chương trình

```text
common/               # Đọc/ghi file dùng chung cho tuần tự và song song
sequential/           # Thuật toán tuần tự, encode và decode chạy riêng
parallel/             # Nén RLE bằng OpenMP và Prefix Sum
data/
├── test_encode/      # TC1.txt đến TC10.txt cho nén
├── test_decode/      # TC1.txt đến TC10.txt cho giải nén
├── output/           # Kết quả chạy
└── README.md         # Bảng test và kết quả mong đợi
docs/                 # Báo cáo
```

Mỗi dòng được xử lý riêng, không nén ký tự xuống dòng.
Thuật toán nén trả về `vector<Run>`; giải nén nhận `vector<Run>`.
Mỗi `Run` chứa ký tự `value` và độ dài `length`. Phần đọc/ghi chuyển giữa vector và file.
Nén theo dạng số lần lặp rồi đến ký tự: `BAAA` → `1B3A`.
Giải nén theo chiều ngược lại. Bản hiện tại dùng chữ và dấu cách;
chữ số dành để biểu diễn số lần lặp.

## 4. Hướng dẫn chạy chương trình

Yêu cầu: đã cài trình biên dịch GCC và dùng được lệnh `g++` trong Terminal.

1. Mở Terminal ở thư mục gốc dự án, nơi chứa `common`, `sequential` và `data`.
2. Mở file `encode.cpp` hoặc `decode.cpp`. Trong `main()`, đổi tên file
   test trong `inputPath` thành test muốn chạy (`TC1.txt` đến `TC10.txt`).
   Giữ nguyên `outputPath`.
3. Biên dịch và chạy chương trình theo các lệnh dưới đây.
4. Mở file kết quả để xem và đối chiếu với kết quả mong đợi trong test.

| Chương trình | Thư mục đầu vào | File kết quả |
| --- | --- | --- |
| Encode tuần tự | `data/test_encode/` | `data/output/encoded.txt` |
| Encode song song | `data/test_encode/` | `data/output/encoded_parallel.txt` |
| Decode | `data/test_decode/` | `data/output/decoded.txt` |

**Nén tuần tự**

```powershell
g++ sequential/encode.cpp common/file_io.cpp -o sequential/encode.exe
.\sequential\encode.exe
```

Mở `data/output/encoded.txt` để xem kết quả nén.

**Nén song song với 4 luồng**

```powershell
g++ -O2 -fopenmp -static parallel/encode.cpp common/file_io.cpp -o parallel/encode.exe
$env:OMP_NUM_THREADS = "4"
.\parallel\encode.exe
```

Đổi số luồng bằng `OMP_NUM_THREADS` rồi chạy lại file `.exe` mà không cần biên dịch lại.
Chọn cùng test ở hai bản nén để so sánh `encoded_parallel.txt` với `encoded.txt`.

**Chạy decode:**

```powershell
g++ sequential/decode.cpp common/file_io.cpp -o sequential/decode.exe
.\sequential\decode.exe
```

Mở `data/output/decoded.txt` để xem kết quả giải nén.

Dòng `g++` biên dịch code thành `.exe`; dòng tiếp theo chạy file vừa tạo.
Sau mỗi lần sửa code hoặc đổi test, chạy lại cả hai dòng. Nếu chưa sửa gì,
chỉ cần dòng chạy `.exe`.

Chương trình không nhập/in trên console. Kết quả được ghi đè vào cùng file
đầu ra sau mỗi lần chạy. Encode và decode chạy độc lập.

Các lệnh trên dùng cho PowerShell trên Windows. Trình biên dịch và thư viện
chạy của GCC cần có trong `PATH`.

## 5. Kiểm thử chương trình

Xem [bảng test](data/README.md). Mỗi file test có kết quả mong đợi ở cuối,
bắt đầu bằng `# Ket qua mong doi:`. Phần đọc file dừng ở dòng này.

## 6. Đánh giá hiệu năng

Chưa thực hiện.

## 7. Khai báo sử dụng AI

Sử dụng Codex hỗ trợ viết mã, kiểm thử và tài liệu.

## 8. Kết quả đạt được

Đã có nén và giải nén RLE tuần tự theo từng dòng.
Đã triển khai [nén song song theo PCAM](docs/report.md). Giải nén hiện dùng bản tuần tự.
