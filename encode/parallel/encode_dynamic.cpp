#include "encode.hpp"
#if defined(RLE_PROFILE_BALANCE) || defined(RLE_PROFILE_MEMORY)
#include "measurement.hpp"
#endif
#include <algorithm>
#include <omp.h>

using namespace std;

vector<Run> encodeParallelPrefixDynamic(const string& input, size_t blocksPerThread) {
    const size_t n = input.size();
    if (n == 0) return {};

    const size_t maxThreads = omp_get_max_threads();
    const size_t maxBlocks = min(n, maxThreads * blocksPerThread);
#ifdef RLE_PROFILE_MEMORY
    const auto beginAux = MemoryStats::Clock::now();
#endif
    vector<size_t> BlockSum(maxBlocks);
    vector<size_t> Offset(maxBlocks);
    vector<size_t> FirstStart(maxBlocks);
    vector<size_t> NextStart(maxBlocks);
#ifdef RLE_PROFILE_MEMORY
    memoryStats.auxiliary(beginAux, BlockSum.capacity() + Offset.capacity() + FirstStart.capacity() + NextStart.capacity());
#endif

    // Mảng kết quả
    vector<Run> runs;

    #pragma omp parallel
    {
        const size_t p = omp_get_num_threads();
        const size_t q = min(n, p * blocksPerThread);

        // PHA 1. Reduce song song + tìm đầu run đầu tiên trong khối
        #pragma omp for schedule(static)
        for (size_t k = 0; k < q; k++) {
            // Xác định phạm vi khối [L, R)
            const size_t L = k * n / q;
            const size_t R = (k + 1) * n / q;

            // 1.1 Tìm đầu run đầu tiên trong khối
            size_t first = L;
            while (first < R && first > 0 && input[first] == input[first - 1]) {
                first++;
            }
            FirstStart[k] = first;

            // 1.2 Đếm số đầu run trong khối
            size_t sum = 0;
            if (first < R) {
                sum = 1;
                for (size_t i = first + 1; i < R; i++) {
                    sum += (input[i] != input[i - 1]);
                }
            }
            BlockSum[k] = sum;
        }
        // Barrier ngầm ở cuối omp for

        // PHA 2: Tính thông tin giữa các khối (Offset, NextStart) và cấp phát mảng kết quả runs
        #pragma omp single
        {
            // 2.1. Exclusive Prefix Sum trên BlockSum: xác định mỗi khối bắt đầu ghi kết quả từ đâu
            Offset[0] = 0;
            for (size_t t = 1; t < q; t++) {
                Offset[t] = Offset[t - 1] + BlockSum[t - 1];
            }

            // 2.2. Xác định tổng số run
            const size_t m = Offset[q - 1] + BlockSum[q - 1];

            // 2.3. Duyệt ngược để xác định NextStart: vị trí đầu run gần nhất nằm ở các khối phía sau khối hiện tại
            size_t next = n;
            for (size_t t = q; t > 0;) {
                --t;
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
        // Ở đây dùng dynamic để cân bằng tải, vì các khối có thể có số run khác nhau.
        #pragma omp for schedule(dynamic, 1) nowait
        for (size_t k = 0; k < q; k++) {
            if (BlockSum[k] == 0) continue;
#ifdef RLE_PROFILE_BALANCE
            ScanTimer timer(BlockSum[k]);
#endif

            const size_t R = (k + 1) * n / q;

            size_t j = Offset[k]; //Chỉ số trên vector đầu ra runs
            size_t prevStart = FirstStart[k]; // Vị trí đầu run đầu tiên ở khối hiện tại

            // Tìm các đầu run tiếp theo trong khối
            for (size_t i = prevStart + 1; i < R; i++) {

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
