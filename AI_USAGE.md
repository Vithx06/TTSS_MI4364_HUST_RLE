# AI Usage

Người sử dụng: Đinh Thế Vinh, nhóm 22.

## Lịch sử

### **1. Phân tích và chuyển đổi thuật toán RLE tuần tự sang song song**

- **Thời gian:** 12/12/2026
- **Công cụ/mô hình:** ChatGPT
- **Vấn đề:** Thuật toán nén tuần tự phụ thuộc vào quá trình duyệt và đếm các ký tự liên tiếp, khó song song hóa trực tiếp.
- **Tóm tắt prompt:** Phân tích các thành phần của thuật toán tuần tự và đề xuất cách tổ chức lại thuật toán để có thể song song hóa.
- **Kết quả:** AI đề xuất đánh dấu đầu Run, dùng Prefix Sum để xác định vị trí rồi ghi kết quả bằng Scatter.
- **Quyết định của nhóm:** Lựa chọn phương án dựa trên Prefix Sum làm hướng thiết kế chính.
- **Kiểm chứng:** Phân tích từng bước biến đổi dữ liệu trên các chuỗi đầu vào mẫu và đối chiếu với thuật toán tuần tự.
- **Commit liên quan:** Bổ sung thuật toán nén RLE song song.

### **2. Thiết kế thuật toán song song theo quy trình PCAM**

- **Thời gian:** 12–14/12/2026
- **Công cụ/mô hình:** ChatGPT
- **Vấn đề:** Cần xác định cách phân chia công việc, phụ thuộc dữ liệu, đồng bộ và ánh xạ tác vụ lên các luồng.
- **Tóm tắt prompt:** Phân tích các giai đoạn của thuật toán nén RLE theo quy trình PCAM, bám sát giáo trình của giảng viên.
- **Kết quả:** AI chỉ ra các tác vụ có thể chạy đồng thời và những bước cần đồng bộ.
- **Quyết định của nhóm:** Áp dụng PCAM chi tiết cho từng giai đoạn của thuật toán nén.
- **Kiểm chứng:** Đối chiếu với giáo trình và phân tích sự phụ thuộc dữ liệu giữa các tác vụ.
- **Commit liên quan:** Hoàn thiện thiết kế thuật toán nén RLE song song.

### **3. Cài đặt Prefix Sum song song theo khối**

- **Thời gian:** 14/12/2026
- **Công cụ/mô hình:** ChatGPT
- **Vấn đề:** Prefix Sum có sự phụ thuộc giữa các phần tử liên tiếp, không thể song song hóa trực tiếp bằng cách phân chia vòng lặp thông thường.
- **Tóm tắt prompt:** Phân tích và cài đặt Inclusive Prefix Sum song song theo phương pháp Reduce-then-Scan bằng C++ và OpenMP.
- **Kết quả:** AI gợi ý tính tổng từng khối trước để xác định phần bù cho tổng tiền tố cục bộ.
- **Quyết định của nhóm:** Sử dụng Prefix Sum theo khối phù hợp với mô hình bộ nhớ chia sẻ của OpenMP.
- **Kiểm chứng:** Đối chiếu kết quả Prefix Sum song song với Prefix Sum tuần tự trên cùng dữ liệu đầu vào.
- **Commit liên quan:** Cài đặt Prefix Sum song song theo khối.

### **4. Tối ưu bộ nhớ trung gian trong thuật toán nén**

- **Thời gian:** 14/12/2026
- **Công cụ/mô hình:** ChatGPT
- **Vấn đề:** Việc sử dụng các mảng trung gian `B`, `P` và `Start` làm tăng dung lượng bộ nhớ và chi phí truy cập dữ liệu.
- **Tóm tắt prompt:** Phân tích phương án loại bỏ các mảng trung gian trong thuật toán nén song song mà vẫn bảo đảm kết quả chính xác.
- **Kết quả:** AI chỉ ra cách dùng vị trí đầu Run kế tiếp để tính độ dài Run mà không cần lưu toàn bộ mảng `Start`.
- **Quyết định của nhóm:** Sử dụng phiên bản tối ưu không lưu các mảng trung gian `B`, `P` và `Start`.
- **Kiểm chứng:** Đối chiếu số lượng, thứ tự, ký tự và độ dài các Run; đặc biệt với những Run kéo dài qua nhiều khối.
- **Commit liên quan:** Tối ưu bộ nhớ thuật toán nén song song sử dụng Prefix Sum.

### **5. Tổ chức mã nguồn nén và giải nén**

- **Thời gian:** 27/12/2026
- **Công cụ/mô hình:** OpenAI Codex
- **Vấn đề:** Hai chương trình cần chạy độc lập nhưng dùng chung định dạng dữ liệu.
- **Tóm tắt prompt:** Tách mã nguồn nén và giải nén như thế nào?
- **Kết quả:** AI đề xuất tách hai chương trình và hỗ trợ gom các hàm đọc ghi dùng chung.
- **Quyết định của nhóm:** Dùng chung cấu trúc `Run` và thư mục `common/`.
- **Kiểm chứng:** Dùng đầu ra của chương trình nén làm đầu vào giải nén.

### **6. Xây dựng bộ kiểm thử**

- **Thời gian:** 27–28/12/2026
- **Công cụ/mô hình:** OpenAI Codex
- **Vấn đề:** Cần đối chiếu hai chiều trên cùng dữ liệu.
- **Tóm tắt prompt:** Ghép 20 ca kiểm thử nén với 20 ca giải nén tương ứng.
- **Kết quả:** AI hỗ trợ viết script đối chiếu đáp án cho từng cặp kiểm thử và lưu kết quả vào CSV.
- **Quyết định của nhóm:** Dùng chung mã ca kiểm thử từ TC01 đến TC20.
- **Kiểm chứng:** Cả 200 lượt nén và 80 lượt giải nén đều khớp đáp án.

### **7. Lập lịch động và cân bằng tải khi nén**

- **Thời gian:** 27–28/12/2026
- **Công cụ/mô hình:** OpenAI Codex
- **Vấn đề:** Các khối cùng kích thước có thể chứa số Run khác nhau.
- **Tóm tắt prompt:** So sánh Static và Dynamic khi đầu Run tập trung ở một vùng.
- **Kết quả:** AI hỗ trợ cài đặt Dynamic và đo thời gian từng luồng để xác định mức độ lệch tải.
- **Quyết định của nhóm:** Dùng Static cho phép đo chính và Dynamic để khảo sát cân bằng tải.
- **Kiểm chứng:** Đối chiếu đầu ra và thời gian làm việc giữa các luồng.
- **Commit liên quan:** Bổ sung thuật toán nén song song sử dụng Prefix Sum và lập lịch động.

### **8. Thống nhất kiểu dữ liệu và cách chia khối**

- **Thời gian:** 28/12/2026
- **Công cụ/mô hình:** OpenAI Codex
- **Vấn đề:** Cách tính biên khối ở hai chương trình chưa thống nhất.
- **Tóm tắt prompt:** Dùng `size_t` cho kích thước và viết rõ công thức tính biên.
- **Kết quả:** AI hỗ trợ chuyển kích thước và chỉ số sang `size_t`, đồng thời viết rõ cách tính biên khối.
- **Quyết định của nhóm:** Tính biên trực tiếp trong mã, bỏ hàm `blockBoundary`.
- **Kiểm chứng:** Thử trường hợp chia dư và chuỗi ngắn hơn số luồng.

### **9. Đánh giá hiệu năng nén**

- **Thời gian:** 27–28/12/2026
- **Công cụ/mô hình:** OpenAI Codex
- **Vấn đề:** Số luồng và số lõi vật lý đều ảnh hưởng đến thời gian nén.
- **Tóm tắt prompt:** Đo hệ số tăng tốc, hiệu suất và khảo sát riêng số lõi.
- **Kết quả:** AI hỗ trợ chạy thực nghiệm và tính hệ số tăng tốc từ trung vị thời gian tính toán.
- **Quyết định của nhóm:** Dùng trung vị 10 lượt đo, giữ 4 luồng khi thay đổi số lõi.
- **Kiểm chứng:** Đối chiếu với bản tuần tự trên cùng dữ liệu và tập lõi.

### **10. Khảo sát mật độ Run và tỷ lệ nén**

- **Thời gian:** 28/12/2026
- **Công cụ/mô hình:** OpenAI Codex
- **Vấn đề:** Dung lượng đầu ra phụ thuộc vào số Run.
- **Tóm tắt prompt:** Thay đổi độ dài Run khi giữ nguyên kích thước đầu vào.
- **Kết quả:** AI hỗ trợ viết bộ sinh dữ liệu cho phép thay đổi số Run trên cùng kích thước đầu vào.
- **Quyết định của nhóm:** Giữ đầu vào 32 MiB và tính tỷ lệ nén trong RAM.
- **Kiểm chứng:** Đối chiếu số Run với dung lượng đầu ra.

### **11. Đo bộ nhớ và thời gian cấp phát**

- **Thời gian:** 28/12/2026
- **Công cụ/mô hình:** OpenAI Codex
- **Vấn đề:** Thời gian cấp phát dễ bị tính lẫn với thời gian ghi dữ liệu.
- **Tóm tắt prompt:** Làm thế nào để đo riêng chi phí cấp phát?
- **Kết quả:** AI chỉ ra cần đo riêng thời gian cấp phát và thời gian ghi dữ liệu lần đầu.
- **Quyết định của nhóm:** Dùng bản biên dịch riêng cho phép đo bộ nhớ.
- **Kiểm chứng:** Đối chiếu dung lượng đo được với kích thước các mảng.

### **12. Triển khai giải nén song song**

- **Thời gian:** 28/12/2026
- **Công cụ/mô hình:** OpenAI Codex
- **Vấn đề:** Các Run có độ dài khác nhau nên vị trí ghi cũng khác nhau.
- **Tóm tắt prompt:** Áp dụng Prefix Sum để xác định vị trí ghi của từng khối.
- **Kết quả:** AI hỗ trợ viết hai bản giải nén và giải thích cách dùng Prefix Sum để xác định vị trí ghi từng khối.
- **Quyết định của nhóm:** Chọn Dynamic cho bản song song và dùng bản tuần tự làm mốc.
- **Kiểm chứng:** So sánh chuỗi khôi phục với chuỗi gốc trên 20 ca kiểm thử.
- **Commit liên quan:** Hoàn thiện giải nén tuần tự và xây dựng giải nén song song với Prefix Sum và lập lịch động.

### **13. Chọn hệ số chia khối cho Dynamic**

- **Thời gian:** 28/12/2026
- **Công cụ/mô hình:** OpenAI Codex
- **Vấn đề:** Số khối trên mỗi luồng ảnh hưởng đến cân bằng tải.
- **Tóm tắt prompt:** Khảo sát hệ số chia khối cho cả nén và giải nén.
- **Kết quả:** AI đề xuất so sánh các hệ số theo mức chậm lớn nhất trên các phân bố dữ liệu.
- **Quyết định của nhóm:** Chọn `k = 8` cho nén và `k = 4` cho giải nén.
- **Kiểm chứng:** Tính lại điểm từ 1.200 lượt đo nén và 240 lượt đo giải nén.

### **14. Phân tích thời gian giải nén**

- **Thời gian:** 28/12/2026
- **Công cụ/mô hình:** OpenAI Codex
- **Vấn đề:** Mức tăng tốc thấp khi độ dài Run phân bố lệch.
- **Tóm tắt prompt:** Tách thời gian khởi tạo, đọc ghi và tính toán để so sánh.
- **Kết quả:** AI hỗ trợ tách ba thành phần thời gian và tạo dữ liệu có cùng kích thước đầu ra.
- **Quyết định của nhóm:** So sánh tuần tự và Dynamic trên phân bố đều, ngẫu nhiên và lệch.
- **Kiểm chứng:** Kiểm tra tổng thời gian từng lượt và trung vị thời gian tính toán.

### **15. Trình bày kết quả thực nghiệm**

- **Thời gian:** 28/12/2026
- **Công cụ/mô hình:** OpenAI Codex
- **Vấn đề:** Một số biểu đồ trùng nội dung và khó đối chiếu.
- **Tóm tắt prompt:** Chọn bảng và biểu đồ phù hợp cho từng phép đo.
- **Kết quả:** AI hỗ trợ vẽ biểu đồ, gợi ý cách nhận xét số liệu và chỉnh bố cục LaTeX.
- **Quyết định của nhóm:** Tách hệ số tăng tốc và hiệu suất thành hai hình, trình bày bộ nhớ bằng bảng.
- **Kiểm chứng:** Đối chiếu số liệu trên biểu đồ với các tệp CSV.
- **Commit liên quan:** Chuẩn hóa biểu đồ đánh giá hiệu năng và phân tích thời gian thực thi RLE.

## Tuyên bố

Nhóm chịu trách nhiệm về tính đúng đắn của mã nguồn, số liệu thực nghiệm, bản quyền và toàn bộ nội dung nộp.
