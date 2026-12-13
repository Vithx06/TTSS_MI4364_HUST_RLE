# Báo cáo dự án RLE

Mỗi dòng được nén độc lập thành `vector<Run>`. Bản tuần tự đếm các ký tự
liên tiếp. Bản song song tìm vị trí đầu mỗi run. Cả hai dùng `value` và
`length` để lưu ký tự và độ dài. Giải nén tuần tự lặp lại ký tự theo độ dài.

## Nén song song theo PCAM

Một dòng không rỗng dùng một vùng OpenMP với `p` luồng. Chia tĩnh `N` phần tử
thành `q = min(p, N)` khối. Luồng `k < q` xử lý đoạn `[k*N/q, (k+1)*N/q)`
theo phép chia nguyên. Ba bước đầu chia theo số ký tự `n`, bước cuối chia
theo số run `m`. Dòng rỗng trả về vector rỗng.

| Bước | Cách thực hiện | Ví dụ `AABBBC` với hai khối `AAB` và `BBC` |
| --- | --- | --- |
| Đánh dấu biên | So sánh từng ký tự với ký tự trước, kể cả ở đầu khối. Chỉ mặc định `B[0] = 1`. | `B = [1,0,1,0,0,1]` |
| Inclusive Scan | Tính tổng khối, tính phần bù rồi cộng dồn trong từng khối. | `BlockSum = [2,1]`, `Offset = [0,2]`, `P = [1,1,2,2,2,3]` |
| Scatter | Mỗi đầu run ghi ký tự và vị trí vào chỉ số `j = P[i] - 1`. Đặt `Start[m] = n`. | `Start = [0,2,5,6]` |
| Tính độ dài | `runs[j].length = Start[j+1] - Start[j]` | `2A3B1C` |

Các luồng chia sẻ mảng và đồng bộ bằng `barrier`. Hai đoạn `single` tính
phần bù và chuẩn bị đầu ra đều có hàng rào ngầm ở cuối. Mỗi đầu run có vị trí
ghi riêng, nên các luồng không cần khóa khi ghi kết quả.

Chưa đo hiệu năng.
