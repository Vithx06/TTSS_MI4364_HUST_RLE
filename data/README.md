# Test RLE

Xử lý riêng từng dòng. Không nén ký tự xuống dòng.
Trong bảng, `\n` là xuống dòng. Dữ liệu dùng chữ và dấu cách, không dùng chữ số.

## Encode

| Test | Đầu vào | Kết quả |
| --- | --- | --- |
| TC1 | Rỗng | Rỗng |
| TC2 | A | 1A |
| TC3 | AAAAA | 5A |
| TC4 | BAAA\nRRRWW | 1B3A\n3R2W |
| TC5 | ABCD | 1A1B1C1D |
| TC6 | ABABAB | 1A1B1A1B1A1B |
| TC7 | 12 ký tự A | 12A |
| TC8 | AA + 2 dấu cách + BB | `2A2 2B` |
| TC9 | AA\nBB | 2A\n2B |
| TC10 | BAAA\nRRRWW | 1B3A\n3R2W |

## Decode

| Test | Đầu vào | Kết quả |
| --- | --- | --- |
| TC1 | Rỗng | Rỗng |
| TC2 | 1A | A |
| TC3 | 5A | AAAAA |
| TC4 | 1B3A\n3R2W | BAAA\nRRRWW |
| TC5 | 1A1B1C1D | ABCD |
| TC6 | 1A1B1A1B1A1B | ABABAB |
| TC7 | 12A | 12 ký tự A |
| TC8 | `2A2 2B` | AA + 2 dấu cách + BB |
| TC9 | 2A\n2B | AA\nBB |
| TC10 | 1B3A\n3R2W | BAAA\nRRRWW |

Kết quả mong đợi cũng có ở cuối mỗi file test.
Hai bản nén dùng chung `test_encode/`. Kết quả nằm trong `output/encoded.txt`
(tuần tự) và `output/encoded_parallel.txt` (song song). Giải nén ghi vào `output/decoded.txt`.
