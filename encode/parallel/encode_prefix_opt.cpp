#include "encode.hpp"
#include <algorithm>
#include <omp.h>

using namespace std;

vector<Run> encodeParallelPrefixOpt(const string& input) {
    const int n = input.size();
    if (n == 0) return {};

    const int maxThreads = omp_get_max_threads();
    vector<int> BlockSum(maxThreads);
    vector<int> Offset(maxThreads);
    vector<int> FirstStart(maxThreads);
    vector<int> NextStart(maxThreads);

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

            // 2.4. Cấp phát mảng kết quả
            runs.resize(m);
        }
        // Barrier ngầm ở cuối omp single

        // PHA 3: Scan cục bộ song song + Scatter.
        // Chỉ khối có chứa đầu run mới có trách nhiệm ghi kết quả vào mảng runs.
        if (BlockSum[k] > 0) {
            
            int j = Offset[k]; //Chỉ số trên vector đầu ra runs
            int prevStart = FirstStart[k]; // Vị trí đầu run đầu tiên ở khối hiện tại

            // Tìm các đầu run tiếp theo trong khối
            for (int i = prevStart + 1; i < R; i++) {

                if (input[i] != input[i - 1]) {

                    // Hoàn thành run trước đó
                    runs[j].value = input[prevStart];
                    runs[j].length = i - prevStart;

                    // Cập nhật vị trí đầu run tiếp theo
                    prevStart = i;
                    j++;
                }
            }

            // Hoàn thành run cuối cùng bắt đầu trong khối
            // Đúng cả 3 TH: 1.Run kết thúc đúng tại ranh giới khối, 2.Run kéo dài qua một hoặc nhiều khối, 3.Run cuối cùng của toàn bộ chuỗi.
            runs[j].value = input[prevStart];
            runs[j].length = NextStart[k] - prevStart;
        }
    }

    return runs;
}
