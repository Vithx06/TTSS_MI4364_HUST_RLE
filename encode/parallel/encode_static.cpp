#include "encode.hpp"
#if defined(RLE_PROFILE_BALANCE) || defined(RLE_PROFILE_MEMORY)
#include "measurement.hpp"
#endif
#include <algorithm>
#include <omp.h>

using namespace std;

vector<Run> encodeParallelPrefixStatic(const string& input) {
    const int n = input.size();
    if (n == 0) return {};

    const int maxThreads = omp_get_max_threads();
#ifdef RLE_PROFILE_MEMORY
    const auto beginAux = MemoryStats::Clock::now();
#endif
    vector<int> BlockSum(maxThreads);
    vector<int> Offset(maxThreads);
    vector<int> FirstStart(maxThreads);
    vector<int> NextStart(maxThreads);
#ifdef RLE_PROFILE_MEMORY
    memoryStats.auxiliary(beginAux, BlockSum.capacity() + Offset.capacity() + FirstStart.capacity() + NextStart.capacity());
#endif

    // Mảng kết quả
    vector<Run> runs;

    #pragma omp parallel
    {
        const int p = omp_get_num_threads();
        const int k = omp_get_thread_num();
        const int q = min(p, n);

        // Xác định phạm vi khối [L, R)
        int L = n;
        int R = n;

        if (k < q) {
            L = 1LL * k * n / q;
            R = 1LL * (k + 1) * n / q;
        }

        // PHA 1. Reduce song song + tìm đầu run đầu tiên trong khối
        // 1.1 Tìm đầu run đầu tiên trong khối
        int first = L;
        while (first < R && first > 0 && input[first] == input[first - 1]) {
            first++;
        }
        FirstStart[k] = first;

        // 1.2 Đếm số đầu run trong khối
        int sum = 0;
        if (first < R) {
            sum = 1;
            for (int i = first + 1; i < R; i++) {
                sum += (input[i] != input[i - 1]);
            }
        }
        BlockSum[k] = sum;

        #pragma omp barrier

        // PHA 2: Tính thông tin giữa các khối (Offset, NextStart) và cấp phát mảng kết quả runs
        #pragma omp single
        {
            // 2.1. Exclusive Prefix Sum trên BlockSum: xác định mỗi luồng bắt đầu ghi kết quả từ đâu
            Offset[0] = 0;
            for (int t = 1; t < q; t++) {
                Offset[t] = Offset[t - 1] + BlockSum[t - 1];
            }

            // 2.2. Xác định tổng số run
            const int m = Offset[q - 1] + BlockSum[q - 1];

            // 2.3. Duyệt ngược để xác định NextStart: vị trí đầu run gần nhất nằm ở các khối phía sau khối hiện tại
            int next = n;
            for (int t = q - 1; t >= 0; t--) {
                NextStart[t] = next;

                if (BlockSum[t] > 0) {
                    next = FirstStart[t];
                }
            }

            // 2.4. Tạo đủ m phần tử, để pha 3 ghi giá trị lần đầu.
#ifdef RLE_PROFILE_MEMORY
            const auto beginOutput = MemoryStats::Clock::now();
#endif
            runs.resize(m);
#ifdef RLE_PROFILE_MEMORY
            memoryStats.output(beginOutput);
#endif
        }
        // Barrier ngầm ở cuối omp single

        // PHA 3: Scan cục bộ song song + Scatter.
        // Khối k ghi đủ cả hai trường cho từng run trong đoạn
        // [Offset[k], Offset[k] + BlockSum[k]). Các đoạn ghép lại phủ kín [0, m).
        if (BlockSum[k] > 0) {
#ifdef RLE_PROFILE_BALANCE
            ScanTimer timer(BlockSum[k]);
#endif

            int j = Offset[k]; //Chỉ số trên vector đầu ra runs
            int prevStart = FirstStart[k]; // Vị trí đầu run đầu tiên ở khối hiện tại

            // Tìm các đầu run tiếp theo trong khối
            for (int i = prevStart + 1; i < R; i++) {

                if (input[i] != input[i - 1]) {

                    // Hoàn thành run trước đó
                    runs[j] = {input[prevStart], i - prevStart};

                    // Cập nhật vị trí đầu run tiếp theo
                    prevStart = i;
                    j++;
                }
            }

            // Hoàn thành run cuối cùng bắt đầu trong khối
            // Đúng cả 3 TH: 1.Run kết thúc đúng tại ranh giới khối, 2.Run kéo dài qua một hoặc nhiều khối, 3.Run cuối cùng của toàn bộ chuỗi.
            runs[j] = {input[prevStart], NextStart[k] - prevStart};
        }
    }

    return runs;
}
