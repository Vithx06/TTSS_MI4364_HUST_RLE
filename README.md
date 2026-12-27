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
run.py                # Biên dịch, kiểm thử và so sánh thời gian
common/               # main.cpp điều phối thuật toán và file_io.cpp đọc ghi file
sequential/           # Thuật toán tuần tự, encode và decode chạy riêng
parallel/             # Nén RLE bằng OpenMP và Prefix Sum
data/
├── test_encode/      # encode_TC1.txt đến encode_TC15.txt cho nén
├── test_decode/      # decode_TC1.txt đến decode_TC10.txt cho giải nén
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

Mở Terminal ở gốc dự án. Cần Python 3.9 trở lên và GCC hỗ trợ OpenMP.
Lệnh sau biên dịch ba bản nén và bản giải nén tuần tự thành `build/rle.exe`.

```powershell
python run.py build
```

Các lệnh dưới đây tự biên dịch khi chưa có file chạy hoặc khi mã nguồn thay đổi.

## 5. Kiểm thử chương trình

Chọn một lệnh để chạy toàn bộ test của thuật toán tương ứng.

| Thuật toán | Lệnh | File kết quả trong `data/output/` |
| --- | --- | --- |
| Nén tuần tự | `python run.py test sequential encode` | `encode_sequential.txt` |
| Giải nén tuần tự | `python run.py test sequential decode` | `decode_sequential.txt` |
| Nén song song | `python run.py test parallel encode` | `encode_parallel.txt` |
| Nén song song tối ưu | `python run.py test opt encode` | `encode_parallel_prefix_opt.txt` |

Script tìm các file `encode_TC*.txt` hoặc `decode_TC*.txt` theo số thứ tự trong `data/test_encode/` hoặc
`data/test_decode/`, rồi đối chiếu với chú thích cuối file. Xem [bảng test](data/README.md).
Terminal báo PASS hoặc FAIL từng test. File kết quả giữ đầu ra của test cuối cùng.

## 6. Đánh giá hiệu năng

So sánh ba bản nén (tuần tự, song song gốc và Opt) trên tất cả test,
năm test lớn (TC11–TC15) hoặc riêng TC5.

```powershell
python run.py compare
python run.py compare large
python run.py compare TC5
```

Mặc định dùng 4 luồng. Thêm `--threads 8` vào cuối lệnh để dùng 8 luồng.

C++ chạy khởi động một lần, sau đó đo 5 đợt bằng `omp_get_wtime()`.
Mỗi đợt lặp ít nhất 2 ms. Bảng hiển thị trung vị của 5 thời gian trung bình
cho một lượt nén toàn bộ các dòng (µs), không tính đọc ghi file hay khởi động chương trình.
Script kiểm tra kết quả trước khi báo thời gian. File rỗng được bỏ qua khi đo.

`Speedup = thời gian tuần tự / thời gian song song`. Giá trị lớn hơn 1 nghĩa là
bản song song nhanh hơn. TC1–TC10 rất ngắn, chủ yếu dùng để kiểm tra tính đúng.

## 7. Khai báo sử dụng AI

Sử dụng Codex hỗ trợ viết mã, kiểm thử và tài liệu.

## 8. Kết quả đạt được

Đã có nén và giải nén RLE tuần tự theo từng dòng.
Đã triển khai [nén song song theo PCAM](docs/report.md). Giải nén hiện dùng bản tuần tự.
